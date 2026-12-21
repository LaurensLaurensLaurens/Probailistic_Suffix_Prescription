"""
Wertet Ordner von measure_coverage.py gemeinsam aus und schreibt einen kurzen Bericht.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python evaluate_coverage.py results/abdeckung_seed0 [weitere Ordner] --out results/abdeckung.md
"""
import argparse
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER))
HOUR = 3600.0


def missing_reasons(plan):
    """Warum bleibt eine Session ohne Mitarbeiter? Einzeln je Session, in dieser Reihenfolge geprüft."""
    from batch_allocation.bilp import conflict
    from batch_allocation.contracts import RUNNING
    running = [i for i in plan["items"] if i.kind == RUNNING]
    result = {"besetzt": 0, "niemand im Dienst am P10-Start": 0, "alle Geeigneten laufend gebunden": 0, "Hülle anderer Fälle": 0}
    for item in plan["items"]:
        if item.kind == RUNNING:
            continue
        if item.key in plan["solution"].assignments:
            result["besetzt"] += 1
        elif not item.eligible:
            result["niemand im Dienst am P10-Start"] += 1
        elif all(any(conflict(item, other) for other in running if other.fixed_resource == r) for r in item.eligible):
            result["alle Geeigneten laufend gebunden"] += 1
        else:
            result["Hülle anderer Fälle"] += 1
    return result


def request_reasons(plan, actual, hours):
    """Was wusste die Karte von den tatsächlichen Anfragen der nächsten Stunden?"""
    from batch_allocation.contracts import RUNNING
    now, mapped = plan["now"], {i.key for i in plan["items"] if i.kind != RUNNING}
    before = set(actual.loc[actual["start"] < now - 1e-3, "case"])
    window = actual[(actual["start"] >= now - 1e-3) & (actual["start"] < now + hours * HOUR) & actual["staffed"]]
    result = {"in der Karte": 0, "Fall ohne frühere Session": 0, "Fall bekannt, Session unter 70 %": 0}
    for case, activity, occurrence in window[["case", "activity", "occurrence"]].itertuples(index=False):
        if (case, activity, occurrence) in mapped:
            result["in der Karte"] += 1
        elif case not in before:
            result["Fall ohne frühere Session"] += 1
        else:
            result["Fall bekannt, Session unter 70 %"] += 1
    return result


def markdown(frame):
    """Tabelle als Markdown, ohne das Paket tabulate."""
    frame = frame.to_frame() if isinstance(frame, pd.Series) else frame
    lines = [["", *map(str, frame.columns)], ["---"] * (len(frame.columns) + 1)]
    lines += [[str(index), *(f"{v:.4g}" if isinstance(v, float) else str(v) for v in row)] for index, row in zip(frame.index, frame.to_numpy(dtype=object))]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def shares(rows):
    total = pd.DataFrame(rows).sum()
    return (total / total.sum()).map("{:.1%}".format).to_frame("Anteil").assign(Anzahl=total.astype(int))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    tables, checks, missing, known, load = [], [], [], {1: [], 24: []}, []
    for folder in args.folders:
        tables.append(pd.read_csv(folder / "plaene.csv").assign(lauf=folder.name))
        checks.append(pd.read_csv(folder / "prognosen.csv").assign(lauf=folder.name))
        plans = pickle.loads((folder / "plans.pkl").read_bytes())
        actual = pd.read_pickle(folder / "anfragen.pkl")
        # Arbeitsschritte, für die es überhaupt Mitarbeiter gibt: in irgendeinem Plan mit Kandidaten
        staffed = {i.activity for p in plans for i in p["items"] if i.eligible}
        actual["staffed"] = actual["activity"].isin(staffed)
        for plan in plans:
            missing.append(missing_reasons(plan))
            for hours in known:
                known[hours].append(request_reasons(plan, actual, hours))
            items = [i for i in plan["items"] if i.kind == "prognostiziert"]
            day = [i for i in items if i.start < plan["now"] + 24 * HOUR]
            load.append({"Arbeit laut Karte, Start (P10) in 24 h [h]": sum(i.mean_hours for i in day), "Arbeit laut Karte gesamt [h]": sum(i.mean_hours for i in items),
                         "Hüllen gesamt [h]": sum((i.end - i.start) / HOUR for i in items)})
    table, check = pd.concat(tables, ignore_index=True), pd.concat(checks, ignore_index=True)

    text = ["# Abdeckung der Ressourcenpläne (nur Karte und BILP, keine Ausführung)", "",
            f"{len(table)} Pläne aus {len(args.folders)} Lauf/Läufen: {', '.join(f.name for f in args.folders)}. BPIC17-Simulator unverändert, Control Flow und Zuteilung wie die Bank.", ""]
    columns = ["aktive_faelle", "sessions", "faelle_mit_prognose", "laufend", "gleichzeitig_max", "im_dienst_jetzt", "huelle_h_median", "dauer_min_median", "abdeckung",
               "ohne_kandidat", "nicht_planbar", "warteschlange", "degradierte_faelle", "geplant_1h", "geplant_24h", "besetzt_1h", "besetzt_24h", "plan_haelt_anfragen",
               "plan_haelt_h", "s_suffixe", "s_karte", "s_bilp"]
    summary = table[columns].agg(["median", "min", "max"]).T
    text += ["## Pläne", "", markdown(summary), "",
             f"Hartes BILP bewiesen unlösbar: {table['hart_unloesbar'].sum()} von {len(table)}; lexikografische Lösung bewiesen optimal: {table['bewiesen_optimal'].sum()}.", "",
             "Grund, warum der Plan endet:", "", markdown(table["abbruch"].value_counts()), ""]
    text += ["## Warum bleiben Sessions ohne Mitarbeiter?", "", markdown(shares(missing)), ""]
    for hours, rows in known.items():
        text += [f"## Anfragen der nächsten {hours} h", "", markdown(shares(rows)), ""]
    text += ["## Arbeitsmenge in der Karte (Median je Plan)", "", markdown(pd.DataFrame(load).median().to_frame("h")), ""]

    happened = check[check["eingetreten"]]
    text += ["## Trifft die Prognose zu?", "",
             f"- Vorhergesagte Häufigkeit {check['p'].mean():.1%}, eingetreten {check['eingetreten'].mean():.1%} ({len(check)} Prognosen)",
             f"- Start vor P10: {(happened['start'] < happened['p10']).mean():.1%} (Soll 10 %), Start nach P90: {(happened['start'] > happened['p90_start']).mean():.1%} (Soll 10 %)",
             f"- Ende nach P90: {(happened['ende'] > happened['p90_ende']).mean():.1%} (Soll 10 %)",
             f"- Mittlere Dauer vorhergesagt {60 * happened['dauer_prognose_h'].mean():.1f} min, tatsächlich {60 * happened['dauer_h'].mean():.1f} min; "
             f"Median tatsächlich {60 * happened['dauer_h'].median():.1f} min", ""]
    group = check.groupby("taetigkeit")
    by = pd.DataFrame({"Prognosen": group.size(), "p": group["p"].mean(), "eingetreten": group["eingetreten"].mean(), "Dauer Prognose [min]": 60 * happened.groupby("taetigkeit")["dauer_prognose_h"].mean(),
                       "Dauer tatsächlich [min]": 60 * happened.groupby("taetigkeit")["dauer_h"].mean()})
    text += [markdown(by), ""]
    args.out.write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main()
