"""
Wie breit muss ein Zeitintervall sein, damit der Start einer Aufgabe zu 90 % darin liegt? Grundlage: measure_coverage.py mit den Grenzen
P10/P90 (results/abdeckung_seed*) und P5/P95 (results/intervall90_seed*). Gezählt werden Aufgaben, die wirklich eintreten.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python check_interval.py --out results/intervall.csv
"""
import argparse
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER, DAY = Path(__file__).resolve().parent, 86400.0


def load(name):
    parts = []
    for seed in (0, 1):
        folder = FOLDER / f"results/{name}_seed{seed}"
        now = [p["now"] for p in pickle.loads((folder / "plans.pkl").read_bytes())]
        part = pd.read_csv(folder / "prognosen.csv")
        parts.append(part.assign(seed=seed, now=part["plan"].map(dict(enumerate(now)))))
    table = pd.concat(parts, ignore_index=True)
    for column in ("p10", "p90_start", "start"):
        table[column] = (table[column] - table["now"]) / DAY  # Tage ab jetzt
    return table.rename(columns={"p10": "unten", "p90_start": "oben"})


def stretch(known):
    """Um welchen Anteil der Breite muss das Intervall auf beiden Seiten wachsen, damit 90 % darin liegen?"""
    width = known["oben"] - known["unten"]
    return float(np.quantile(np.maximum(known["unten"] - known["start"], known["start"] - known["oben"]) / width, 0.9))


def row(wide, narrow):
    hit, near = wide[wide["eingetreten"]], narrow[narrow["eingetreten"]]
    inside = lambda d, extra=0.0: ((d["start"] >= d["unten"] - extra * (d["oben"] - d["unten"])) & (d["start"] <= d["oben"] + extra * (d["oben"] - d["unten"]))).mean()
    # Dehnung an einem Seed bestimmt, am anderen geprüft; vor jetzt kann nichts beginnen
    factor = {s: stretch(hit[hit["seed"] != s]) for s in (0, 1)}
    extra = hit["seed"].map(factor)
    low, high = (hit["unten"] - extra * (hit["oben"] - hit["unten"])).clip(lower=0), hit["oben"] + extra * (hit["oben"] - hit["unten"])
    return {"prognosen": len(wide), "tritt_ein": wide["eingetreten"].mean(),
            "P10_P90_tage": (near["oben"] - near["unten"]).median(), "P10_P90_trifft": inside(near),
            "P5_P95_tage": (hit["oben"] - hit["unten"]).median(), "P5_P95_trifft": inside(hit),
            "gedehnt_tage": (high - low).median(), "gedehnt_trifft": ((hit["start"] >= low) & (hit["start"] <= high)).mean(),
            "ab_jetzt_psp90_tage": near["oben"].median(), "ab_jetzt_psp90_trifft": (near["start"] <= near["oben"]).mean(),
            "ab_jetzt_tatsaechlich_50": hit["start"].median(), "ab_jetzt_tatsaechlich_90": hit["start"].quantile(0.9),
            "schmalstes_festes_tage": narrowest(hit["start"])}


def narrowest(start):
    """Schmalstes Fenster ab jetzt, dasselbe für alle Fälle, mit 90 % der Starts."""
    x = np.sort(start.to_numpy())
    n = int(np.ceil(0.9 * len(x)))
    return float((x[n - 1:] - x[:len(x) - n + 1]).min())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    wide, narrow = load("intervall90"), load("abdeckung")
    rows = {"alle": row(wide, narrow)}
    for activity, part in wide.groupby("taetigkeit"):
        if len(part) >= 1000:
            rows[activity] = row(part, narrow[narrow["taetigkeit"] == activity])
    table = pd.DataFrame(rows).T
    table.to_csv(out)
    print(table.T.round(2).to_string())


if __name__ == "__main__":
    main()
