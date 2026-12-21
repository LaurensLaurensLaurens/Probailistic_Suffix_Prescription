"""
Auswertung der Läufe von simulate_staff_week.py (run_staff_sim.py): Durchlaufzeit, Wartezeit auf Mitarbeiter und Schichtstunden je Verfahren und rho.

Gepaart je Fall: Derselbe Seed hat dieselben Ankünfte und Fallattribute (Application_<n>), also wird die Durchlaufzeit jedes Falls im Plan-Lauf mit
demselben Fall im Lauf ohne Planung (ist) bzw. mit dem 4-Wochen-Durchschnitt (ueblich) verglichen. Fälle mit erstem Event im Fenster 8.2. bis 27.11.2016.
95-%-Bereich: Bootstrap über Klumpen (Seed, Ankunftswoche), weil Fälle derselben Woche dieselbe Besetzung teilen.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python evaluate_staff_sim.py --runs results/einsatz_sim
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

LO, HI = pd.Timestamp("2016-02-08", tz="Europe/Amsterdam").timestamp(), pd.Timestamp("2016-11-28", tz="Europe/Amsterdam").timestamp()
NAMES = {"ist": "ohne Planung (Simulator-Dienstplan)", "perfekt": "perfekte Voraussicht", "ueblich": "üblich (4 Vorwochen)", "psp": "PSP",
         "alle": "alle echten Schichten als Plan", "stoerung": "ohne Planung, 1 Stunde gestört (Zufall)"}


def cluster_ci(diff, cluster, rng, n=2000):
    keys, codes = np.unique(cluster, return_inverse=True)
    sums, counts = np.bincount(codes, weights=diff), np.bincount(codes)
    boot = []
    for _ in range(n):
        pick = rng.integers(0, len(keys), len(keys))
        boot.append(sums[pick].sum() / counts[pick].sum())
    return diff.mean(), np.quantile(boot, 0.025), np.quantile(boot, 0.975)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=Path, required=True)
    args = parser.parse_args()
    runs = args.runs.resolve()
    rng = np.random.default_rng(0)
    found = {}
    for folder in sorted(runs.iterdir()):
        m = re.fullmatch(r"s(\d+)_(ist|perfekt|ueblich|psp|alle|stoerung)(?:_([\d.]+))?", folder.name)
        if not m or not (folder / "zusammenfassung.json").exists():
            continue
        seed, method, rho = int(m[1]), m[2], float(m[3]) if m[3] else None
        cases = pd.read_csv(folder / "faelle.csv.gz")
        cases = cases[(cases["erstes"] >= LO) & (cases["erstes"] < HI)].set_index("case:concept:name")
        weeks = pd.read_csv(folder / "wochen.csv")
        found[seed, method, rho] = (json.loads((folder / "zusammenfassung.json").read_text()), cases, weeks)
    rows, pairs = [], []
    for (seed, method, rho), (summary, cases, weeks) in sorted(found.items(), key=lambda x: (x[0][1] != "ist", x[0][1], x[0][2] or 0, x[0][0])):
        rows.append({"verfahren": method, "rho": rho, "seed": seed, "faelle": len(cases), "dlz_mittel_tage": cases["dlz_tage"].mean(),
                     "dlz_median_tage": cases["dlz_tage"].median(), "warten_je_fall_h": cases["warten_h"].mean(),
                     "schritte_ueber_1h": cases["warten_ueber_1h"].sum() / max(cases["arbeitsschritte"].sum(), 1),
                     "stunden_je_woche": weeks["stunden"].mean() if "stunden" in weeks else np.nan, "aktion_im_dienst": weeks["aktion_im_dienst"].mean(),
                     "erzwungen": summary["erzwungen"]})
        for against in ("ist", "ueblich"):
            if method == against or (seed, against, None if against == "ist" else rho) not in found:
                continue
            base = found[seed, against, None if against == "ist" else rho][1]
            both = cases.index.intersection(base.index)
            week = ((cases.loc[both, "erstes"] - LO) // (7 * 86400)).astype(int).to_numpy()
            for col in ("dlz_tage", "warten_h"):
                pairs.append({"verfahren": method, "rho": rho, "gegen": against, "groesse": col, "seed": seed,
                              "diff": (cases.loc[both, col] - base.loc[both, col]).to_numpy(), "klumpen": seed * 1000 + week})
    table = pd.DataFrame(rows)
    mean = table.groupby(["verfahren", "rho"], dropna=False, sort=False).mean(numeric_only=True).drop(columns="seed").reset_index()
    out_rows = []
    for (method, rho, against, col), group in pd.DataFrame(pairs).groupby(["verfahren", "rho", "gegen", "groesse"], dropna=False, sort=False):
        diff, cluster = np.concatenate(group["diff"].to_list()), np.concatenate(group["klumpen"].to_list())
        est, lo, hi = cluster_ci(diff, cluster, rng)
        out_rows.append({"verfahren": method, "rho": rho, "gegen": against, "groesse": col, "seeds": len(group), "unterschied": est, "von": lo, "bis": hi})
    diffs = pd.DataFrame(out_rows)
    table.to_csv(runs / "auswertung_je_lauf.csv", index=False)
    mean.to_csv(runs / "auswertung.csv", index=False)
    diffs.to_csv(runs / "auswertung_paare.csv", index=False)
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print("Je Lauf\n" + table.round(3).to_string(index=False))
        print("\nMittel über Seeds\n" + mean.round(3).to_string(index=False))
        print("\nGepaart je Fall (Plan-Lauf minus Vergleich), 95-%-Bereich über Klumpen (Seed, Ankunftswoche)\n" + diffs.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
