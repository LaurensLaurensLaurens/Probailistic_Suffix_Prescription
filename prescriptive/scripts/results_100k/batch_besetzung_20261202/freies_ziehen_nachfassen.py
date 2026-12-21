"""Freies Ziehen auf denselben echten Testprefixen wie die TF-Probe (2026-12-02, Nutzer: „Dieselben Testprefixe frei ziehen …“).

Frage: Wie viel vom Nachfass-Effekt, den die Netze unter Teacher Forcing kennen (tf_probe_nachfassen.md), geht beim freien Ziehen
verloren, und an welchem Schritt?

- Fälle: echte Testfälle (test_cases von ZZ-TF1) mit Nachlegen-Entscheidung (erstes O_Created, nächstes Event O_Sent → senden,
  O_Create Offer → extra), OHNE Auswahl nach der Zukunft (anders als die TF-Probe, die nur Fälle mit Nachfass-Phase nimmt): alle
  Extra-Fälle, N_SENDEN zufällige senden-Fälle (Saat 0). Die Fälle der TF-Probe sind darin enthalten (Spalte tf_fall).
- Je Fall und Modell: option_suffixes am Punkt angebot_nachlegen (Prefix bis einschließlich O_Created) mit beiden Optionen, DRAWS
  Ziehungen je Option, gleiche Saat je Fall für alle Modelle.
- Je Verlauf (ab dem Options-Event einschließlich, echt wie gezogen – Korrektur 15:30: zuerst fehlte echt das Options-Event): Phase = erstes W_Call after offers|start bis erstes W_Validate application|start
  danach (wie TF-Probe), erreicht Nachfassen / Validierung, Phasen-Schritte, Phasen-Dauer, O_Sent / O_Create Offer, Ende, Restzeit,
  kumulierte Zeit nach k = 1 … 60 Schritten (nach dem Ende bleibt sie stehen).
- Ausgabe je (Modell, Fall, Option): Mittel über die Ziehungen (freies_ziehen_je_fall.pkl); echte Verläufe je Fall
  (freies_ziehen_echt.pkl); Auswertung freies_ziehen_auswerten.py.

Aufruf im Ordner process-simulation-engine: .venv/bin/python <dieses Skript> [label=pfad ...]
"""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("PSP_CATALOG", str(ROOT/"prescriptive/data/catalog_neue_punkte_zuteilung_random.yaml"))
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

OUT = Path(__file__).resolve().parent
R = ROOT/"prescriptive/scripts/results_100k"
M = ROOT/"prescriptive/models"
N_SENDEN = int(os.environ.get("ZIEH_SENDEN", 1300))
DRAWS = int(os.environ.get("ZIEH_DRAWS", 20))
CHUNKS = int(os.environ.get("ZIEH_CHUNKS", 8))
WORKERS = int(os.environ.get("ZIEH_WORKERS", 12))
K = 60
NAME = os.environ.get("ZIEH_NAME", "freies_ziehen")  # Ausgabedateien <NAME>_echt.pkl / <NAME>_je_fall.pkl
DAY = 86400.0
MODELS = {
    "ZZ-TF1 ep3": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep3.pkl",
    "ZZ-TF1 ep6": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep6.pkl",
    "ZZ-TF1 ep12": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep12.pkl",
    "ZZ-TF1 final": M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl",
    "T-Learner (ZZ-TF1)": M/"psp_model_durchlaufzeit_t_learner_zztf1.pkl",
    "T-Learner Suffix-Verlust + Kalibrierung (tlsvk)": M/"psp_model_durchlaufzeit_t_learner_svk_crn.pkl",
}
if len(sys.argv) > 1:
    MODELS = dict(a.split("=", 1) for a in sys.argv[1:])
OPTIONS = {"O_Sent (mail and online)": "senden", "O_Create Offer": "extra"}
_TRANS = None


def transitions(test=None):
    """2026-12-02: im echten Log (alle Nicht-Testfälle) beobachtete Übergänge – zwischen Events (Token → nächstes Token) und innerhalb
    einer Aktivität (letzter Lifecycle → nächster), wie psp_register/uebergaenge_pruefen.py; einmal gebaut (uebergaenge_mengen.pkl)."""
    global _TRANS
    if _TRANS is None:
        path = OUT/"uebergaenge_mengen.pkl"
        if not path.exists():
            raw = pd.read_pickle(ROOT/"prescriptive/data/cache/bpic17_raw.pkl").sort_values(["case:concept:name", "time:timestamp"], kind="stable")
            raw["token"] = raw["concept:name"].astype(str).str.strip()+"|"+raw["lifecycle:transition"].astype(str).str.strip()
            between, within = set(), set()
            for case, tokens in raw.groupby("case:concept:name", sort=False)["token"]:
                if test is not None and str(case) in test:
                    continue
                tokens = list(tokens)
                between.update(zip(tokens[:-1], tokens[1:]))
                last = {}
                for tok in tokens:
                    act, _, life = tok.rpartition("|")
                    if act in last:
                        within.add((act, last[act], life))
                    last[act] = life
            pd.to_pickle({"between": between, "within": within}, str(path)+".tmp")
            os.replace(str(path)+".tmp", path)
        _TRANS = pd.read_pickle(path)
    return _TRANS


def metrics(tokens, gaps):
    """tokens: Aktivität|Lifecycle ab dem ersten Event nach dem Options-Event, gaps: Abstände in Tagen (gleiche Länge)."""
    tokens, gaps = list(tokens), np.asarray(gaps, dtype=float)
    call = next((i for i, t in enumerate(tokens) if t == "W_Call after offers|start"), None)
    val = next((i for i in range(call+1, len(tokens)) if tokens[i] == "W_Validate application|start"), None) if call is not None else None
    cum = np.cumsum(gaps)
    curve = np.full(K, cum[-1] if len(cum) else 0.0)
    curve[:min(K, len(cum))] = cum[:K]
    end = next((e for t in tokens for e in ("A_Pending", "A_Cancelled", "A_Denied") if t.startswith(e)), "ohne")
    trans, prev, last, bad_between, bad_within = transitions(), "O_Created|complete", {}, 0, 0
    for tok in tokens:  # ab dem Entscheidungs-Event O_Created; innerhalb einer Aktivität erst ab ihrem zweiten Auftreten im Suffix
        bad_between += (prev, tok) not in trans["between"]
        act, _, life = tok.rpartition("|")
        bad_within += act in last and (act, last[act], life) not in trans["within"]
        last[act], prev = life, tok
    return {"ungueltig_zwischen_je100": 100*bad_between/max(len(tokens), 1), "ungueltig_innerhalb_je100": 100*bad_within/max(len(tokens), 1),
            "nachfassen": call is not None, "validierung": val is not None,
            "phase_schritte": (val-call) if val is not None else np.nan,
            "phase_tage": float(cum[val]-cum[call]) if val is not None else np.nan,
            "bis_nachfassen": float(cum[call]) if call is not None else np.nan,
            "o_sent": sum(t.startswith("O_Sent") for t in tokens), "o_create": sum(t.startswith("O_Create Offer") for t in tokens),
            "restzeit": float(cum[-1]) if len(cum) else 0.0, "schritte": len(tokens),
            "pending": end == "A_Pending", "cancelled": end == "A_Cancelled", "denied": end == "A_Denied", "ohne_ende": end == "ohne",
            "curve": curve}


def summarize(rows):
    """Mittel über Ziehungen; Phasen-Größen nur über Ziehungen mit Validierung (nan, wenn keine)."""
    frame = pd.DataFrame(rows)
    out = {c: float(frame[c].mean()) for c in frame.columns if c != "curve"}
    out["curve"] = np.mean(np.stack(frame.curve.to_numpy()), axis=0)
    return out


def cases():
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from prescriptive.estimators.psp_model import PSPModel
    raw = pd.read_pickle(ROOT/"prescriptive/data/cache/bpic17_raw.pkl")
    raw["time:timestamp"] = raw["time:timestamp"].dt.tz_convert("UTC").dt.tz_localize(None)
    raw["concept:name"] = raw["concept:name"].astype(str).str.strip()
    test = sorted(map(str, PSPModel.load(str(M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl")).test_cases))
    transitions(set(test))
    grouped = {str(c): p for c, p in raw.groupby("case:concept:name", sort=False)}
    tf_cases = set(pd.read_csv(OUT/"tf_probe_faelle.csv").case.astype(str))
    rows = []
    for case in test:
        part = grouped.get(case)
        if part is None:
            continue
        events = part.sort_values("time:timestamp", kind="stable").to_dict("records")
        act = [str(e["concept:name"]) for e in events]
        if "O_Created" not in act:
            continue
        d = act.index("O_Created")
        if d+1 >= len(act):
            continue
        option = "senden" if act[d+1].startswith("O_Sent") else "extra" if act[d+1] == "O_Create Offer" else None
        if option is None:
            continue
        # wie die gezogenen Suffixe (option_as encoder): das Options-Event ist das erste Event, sein Abstand ab O_Created zählt mit
        tokens = [f"{a}|{str(e['lifecycle:transition']).strip()}" for a, e in zip(act, events)][d+1:]
        stamps = [pd.Timestamp(e["time:timestamp"]) for e in events]
        gaps = [(stamps[i]-stamps[i-1]).total_seconds()/DAY for i in range(d+1, len(events))]
        rows.append({"case": case, "option": option, "events": events[:d+1], "now": stamps[d].timestamp(),
                     "tf_fall": case in tf_cases, **{f"echt_{k}": v for k, v in metrics(tokens, gaps).items()}})
    frame = pd.DataFrame(rows)
    rng = np.random.default_rng(0)
    senden = frame.index[frame.option == "senden"].to_numpy()
    keep = np.concatenate([frame.index[frame.option == "extra"].to_numpy(), rng.choice(senden, min(N_SENDEN, len(senden)), replace=False)])
    return frame.loc[np.sort(keep)].reset_index(drop=True)


def draw(job):
    label, path, part = job
    import torch
    sys.path.insert(0, str(ROOT))
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    model = PSPModel.load(str(path))
    model.set_threads(1)
    point = model.points["angebot_nachlegen"]
    options = list(point.options)
    out = []
    for r in part.itertuples():
        torch.manual_seed(int(r.seed))
        drawn, _ = model.option_suffixes(point, r.events, options, r.now, DRAWS)
        for option, suffixes in zip(options, drawn):
            rows = []
            for suffix in suffixes:
                tokens, gaps = [n for n, _, _ in suffix], [g/DAY for _, _, g in suffix]
                rows.append(metrics(tokens, gaps))
            out.append({"modell": label, "case": r.case, "beobachtet": r.option, "gezogen_option": OPTIONS[option], **summarize(rows)})
    return out


def main():
    frame = cases()
    if os.environ.get("ZIEH_MAX"):  # Rauchtest
        frame = frame.groupby("option", group_keys=False).head(int(os.environ["ZIEH_MAX"])).reset_index(drop=True)
    frame["seed"] = 50000 + np.arange(len(frame))
    frame.drop(columns="events").to_pickle(OUT/f"{NAME}_echt.pkl")
    if os.environ.get("ZIEH_NUR_ECHT"):  # 2026-12-02: nur die echten Kennzahlen neu (Ziehungen unverändert)
        print("nur echte Kennzahlen neu geschrieben", flush=True)
        return
    print(f"Fälle: extra {int((frame.option == 'extra').sum())}, senden {int((frame.option == 'senden').sum())}, "
          f"davon in der TF-Probe {int(frame.tf_fall.sum())}", flush=True)
    jobs = [(label, path, frame[["case", "option", "events", "now", "seed"]].iloc[i::CHUNKS])
            for label, path in MODELS.items() for i in range(CHUNKS)]
    results = []
    with ProcessPoolExecutor(WORKERS, mp_context=multiprocessing.get_context("spawn")) as pool:
        for i, out in enumerate(pool.map(draw, jobs)):
            results += out
            if (i+1) % CHUNKS == 0:
                print(f"{jobs[i][0]} fertig", flush=True)
    pd.DataFrame(results).to_pickle(OUT/f"{NAME}_je_fall.pkl")
    print("FERTIG", flush=True)


if __name__ == "__main__":
    main()
