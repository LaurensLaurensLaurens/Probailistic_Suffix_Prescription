"""Kennzahlen und Gruppengrößen zweier RCT-Simulatorvarianten mit denselben Seeds vergleichen.

DLZ-/Event-Kennzahlen: sämtliche Fälle. Conformance: feste, identische Auswahl von Fallnummern je Simulatorlauf;
Aktivitätsprojektion und Alignment-Kosten wie KonformanzPolicy. Die zwei Seeds werden zusätzlich einzeln ausgewiesen.
Kein Training, kein Umbau bestehender Logs. Ergebnisse: JSON, CSV, HTML und eine statische Verteilungsgrafik.
"""
import argparse
from datetime import datetime
import html
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
for _key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_key] = "1"
sys.path.insert(0, str(ROOT))


def read_variant(folder, label, conformance_per_run, selection_seed):
    import numpy as np
    import pandas as pd
    from prescriptive.policies.konformanz_policy import abweichungen

    metadata = json.loads((folder / "rct.json").read_text())
    parts = []
    for run in metadata["runs"]:
        number = run["run"]
        frame = pd.read_pickle(folder / f"run{number}_raw.pkl")
        columns = ["case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp"]
        frame = frame[columns].copy()
        case, act, lifecycle, timestamp = columns
        grouped = frame.groupby(case, sort=False)
        times = grouped[timestamp].agg(["min", "max"])
        part = pd.DataFrame({"dlz_tage": (times["max"] - times["min"]).dt.total_seconds() / 86400,
                             "events": grouped.size()})
        tokens = frame[act].astype(str) + "|" + frame[lifecycle].astype(str)
        for token, name in (("O_Create Offer|complete", "angebote"), ("O_Accepted|complete", "angebot_angenommen")):
            part[name] = tokens.eq(token).groupby(frame[case]).sum().reindex(part.index, fill_value=0)
        closed = frame[act].isin(["A_Pending", "A_Denied", "A_Cancelled"])
        part["fachlich_abgeschlossen"] = closed.groupby(frame[case]).any().reindex(part.index)
        ids = np.sort(part.index.to_numpy(dtype=str))
        rng = np.random.default_rng([selection_seed, number])
        selected = rng.choice(ids, min(conformance_per_run, len(ids)), replace=False)
        # Dieselben Fallnummern in beiden Versionen; V4R / V5R ist nur der äußere Namenspräfix.
        part["fallnummer"] = part.index.to_series().str.split("_", n=1).str[1]
        projected = frame[frame[case].isin(selected) &
                          ((frame[act].str.startswith(("A_", "O_")) & frame[lifecycle].eq("complete")) |
                           (frame[act].str.startswith("W_") & frame[lifecycle].eq("start")))]
        projected = projected.sort_values([case, timestamp], kind="stable")
        traces = projected.groupby(case)[act].agg(tuple)
        costs = {trace: abweichungen(trace) for trace in traces.unique()}
        part["abweichungen"] = traces.map(costs.__getitem__).reindex(part.index)
        part["run"], part["seed"], part["version"] = number, run["seed"], label
        part.index.name = "case"
        parts.append(part.reset_index())
        print(f"{label}, Seed {run['seed']}: {len(part):,} Fälle, {len(traces):,} Alignments ({len(costs):,} Varianten)", flush=True)
    result = pd.concat(parts, ignore_index=True)
    if len(result) != metadata["cases"]:
        raise ValueError(f"{label}: Fallzahl stimmt nicht mit Metadaten überein")
    return result, metadata


def metrics(frame):
    cf = frame.abweichungen.dropna()
    return {"Fälle": len(frame), "Durchlaufzeit Mittel (Tage)": frame.dlz_tage.mean(),
            "Durchlaufzeit Median (Tage)": frame.dlz_tage.median(), "Durchlaufzeit P90 (Tage)": frame.dlz_tage.quantile(.9),
            "Durchlaufzeit P95 (Tage)": frame.dlz_tage.quantile(.95), "Events je Fall Mittel": frame.events.mean(),
            "Events je Fall Median": frame.events.median(), "Events je Fall P90": frame.events.quantile(.9),
            "Angebote je Fall Mittel": frame.angebote.mean(), "Angebot angenommen (%)": 100 * frame.angebot_angenommen.gt(0).mean(),
            "Fachlich abgeschlossen (%)": 100 * frame.fachlich_abgeschlossen.mean(),
            "Conformance-Stichprobe Fälle": len(cf), "Alignment-Abweichungen je Fall": cf.mean(),
            "Vollständig konform (%)": 100 * cf.eq(0).mean()}


def effect_counts(folder, label, seed):
    import numpy as np
    import pandas as pd
    from helpers.training import test_cases
    from prescriptive.estimators.psp_model import VALIDATION_SHARE
    from event_log_loader.new_event_log_loader_v2 import EventLogSplitter

    paths = sorted(folder.glob("run*_effekte.pkl"))
    effects = pd.concat([pd.read_pickle(p) for p in paths], ignore_index=True)
    all_cases = []
    for path in sorted(folder.glob("run*_raw.pkl")):
        all_cases.extend(pd.read_pickle(path)["case:concept:name"].astype(str).unique())
    case = "case:concept:name"
    all_cases = np.sort(np.asarray(all_cases, dtype=object))
    held_out = test_cases(pd.DataFrame({case: all_cases}))
    remaining = all_cases[~np.isin(all_cases, list(held_out))]
    np.random.seed(seed)
    train, val, _ = EventLogSplitter(VALIDATION_SHARE, 0).split(
        SimpleNamespace(df=pd.DataFrame({case: remaining}), case_name=case))
    split = {**dict.fromkeys(train[case], "Training"), **dict.fromkeys(val[case], "Validierung"), **dict.fromkeys(held_out, "Test")}
    f = effects[(effects.point == "annehmen_nach_vervollstaendigung") & (effects.besuch == 1)].copy()
    f["Regel"] = f.regeln.str[0]
    f["split"] = f["case"].map(split)
    result = f.groupby(["Regel", "option", "split"]).size().unstack("split", fill_value=0)
    result["Gesamt"] = result.sum(axis=1)
    result = result.reset_index()
    result.insert(0, "Version", label)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", type=Path, default=ROOT / "prescriptive/data/rct_bpic17_sim_v4_kontext_60k")
    parser.add_argument("--new", type=Path, default=ROOT / "prescriptive/data/rct_bpic17_sim_v5_kontext_60k")
    parser.add_argument("--out", type=Path, default=ROOT / "prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203")
    parser.add_argument("--conformance-per-run", type=int, default=5000)
    parser.add_argument("--selection-seed", type=int, default=911)
    args = parser.parse_args()
    if args.conformance_per_run < 1:
        parser.error("--conformance-per-run muss positiv sein")
    args.out.mkdir(parents=True, exist_ok=True)
    cache = args.out / "matplotlib"
    cache.mkdir(exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(cache.resolve()))
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import numpy as np
    import pandas as pd

    old, old_meta = read_variant(args.old, "v4", args.conformance_per_run, args.selection_seed)
    new, new_meta = read_variant(args.new, "v5", args.conformance_per_run, args.selection_seed)
    if [(r["seed"], r["cases"]) for r in old_meta["runs"]] != [(r["seed"], r["cases"]) for r in new_meta["runs"]]:
        raise ValueError("Simulator-Seeds/Fallzahlen stimmen nicht überein")
    cf_old = set(map(tuple, old.loc[old.abweichungen.notna(), ["run", "fallnummer"]].to_numpy()))
    cf_new = set(map(tuple, new.loc[new.abweichungen.notna(), ["run", "fallnummer"]].to_numpy()))
    if cf_old != cf_new:
        raise ValueError("Conformance-Auswahl stimmt nicht überein")
    comparison = pd.DataFrame({"v4": metrics(old), "v5": metrics(new)})
    comparison["Delta v5−v4"] = comparison.v5 - comparison.v4
    comparison.to_csv(args.out / "vergleich_kennzahlen.csv", index_label="Kennzahl")
    by_seed = pd.DataFrame([{**{"Version": version, "Seed": seed}, **metrics(part)}
                            for version, frame in (("v4", old), ("v5", new)) for seed, part in frame.groupby("seed")])
    by_seed.to_csv(args.out / "vergleich_je_seed.csv", index=False)
    groups = pd.concat([effect_counts(args.old, "v4", 42), effect_counts(args.new, "v5", 42)], ignore_index=True)
    groups.to_csv(args.out / "vergleich_gruppengroessen.csv", index=False)
    old.to_pickle(args.out / "v4_fallkennzahlen.pkl")
    new.to_pickle(args.out / "v5_fallkennzahlen.pkl")
    info = {"time": datetime.now(ZoneInfo("Europe/Vienna")).isoformat(), "old": str(args.old), "new": str(args.new),
            "seeds": [r["seed"] for r in old_meta["runs"]], "conformance_selection_seed": args.selection_seed,
            "conformance_cases_per_version": len(cf_old), "metrics": json.loads(comparison.to_json(orient="index")),
            "method": "Deskriptiver Vergleich gleicher Simulator-Seeds und RCT-Strategie, zwei unabhängige Läufe je Version. "
                      "Zeiten und Eventzahlen auf allen Fällen; Conformance auf derselben zufälligen Auswahl von Fallnummern. "
                      "Keine Aussage zur Lerngeschwindigkeit eines neuen Netzes."}
    (args.out / "vergleich.json").write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), constrained_layout=True)
    for label, frame in (("v4", old), ("v5", new)):
        for column, axis, title in (("dlz_tage", axes[0], "Durchlaufzeit (Tage)"), ("events", axes[1], "Events je Fall"),
                                    ("abweichungen", axes[2], "Alignment-Abweichungen (Stichprobe)")):
            values = np.sort(frame[column].dropna().to_numpy())
            axis.plot(values, np.arange(1, len(values) + 1) / len(values), label=label)
            axis.set_xlabel(title)
            axis.set_ylabel("Kumulierter Anteil")
            axis.grid(alpha=.2)
            axis.legend()
    fig.savefig(args.out / "vergleich_verteilungen.png", dpi=160)
    plt.close(fig)
    page = """<!doctype html><meta charset="utf-8"><title>BPIC17 v4 / v5</title>
<style>body{font:16px system-ui;max-width:1250px;margin:32px auto;padding:0 20px;color:#17233b}
table{border-collapse:collapse;font-size:14px}td,th{padding:7px 12px;border-bottom:1px solid #dfe5ed;text-align:right}
th:first-child,td:first-child{text-align:left}img{max-width:100%}p{line-height:1.55}</style>
<h1>BPIC17: größere Effektgruppen in v5</h1>"""
    page += "<p>" + html.escape(info["method"]) + "</p>"
    page += "<p>Ab einem Tag nach Vervollständigung: Annehmen −1,5 Tage und 35 % A_Complete doppeln; "
    page += "Weiterbearbeiten +2,5 Tage. Alle übrigen Punkte wie v4. Prozentwert-Differenzen sind Prozentpunkte.</p>"
    page += comparison.round(4).to_html() + '<p><img src="vergleich_verteilungen.png"></p>'
    page += "<h2>Gruppengrößen am geänderten Punkt</h2>" + groups.to_html(index=False)
    page += "<h2>Einzelne Simulator-Seeds</h2>" + by_seed.round(4).to_html(index=False)
    (args.out / "vergleich.html").write_text(page)
    print(comparison.round(4).to_string())
    print(groups.to_string(index=False))


if __name__ == "__main__":
    main()
