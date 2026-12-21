"""Lernkurven der Event-TF-Probe je Übergang (2026-12-02, Nutzer: „Es sieht doch viel mehr so aus, als müsste man einfach länger trainieren?“).

Liest event_probe_nachfassen.csv.gz (ZZ-TF1 ep3 / ep12 / final, ZZ final, T-Learner, tlsvk) und event_probe_lernkurve.csv.gz (ZZ-TF1 ep6 / ep9,
ZZU-TF1 ep3 … final) und schreibt je Übergang die Differenz extra − senden der vorhergesagten Wahrscheinlichkeit je Checkpoint
(Trainingsfälle; echte Differenz mit SE) → event_probe_lernkurve.md.
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
CALL = "W_Call after offers"
TRANS = [("O_Sent (mail and online)|complete", "O_Sent (mail and online)|complete", "zweites O_Sent nach O_Sent"),
         (f"{CALL}|suspend", f"{CALL}|ate_abort", "Abbruch nach suspend"),
         ("A_Complete|complete", "O_Cancelled|complete", "O_Cancelled nach A_Complete"),
         (f"{CALL}|suspend", "O_Create Offer|complete", "neues Angebot nach suspend")]
ORDER = ["ZZ-TF1 ep3", "ZZ-TF1 ep6", "ZZ-TF1 ep9", "ZZ-TF1 ep12", "ZZ-TF1 final",
         "ZZ-TF1 ep16", "ZZ-TF1 ep17", "ZZ-TF1 ep18", "A (1e-4) ep19", "A (1e-4) ep20", "A (1e-4) ep21", "B (1e-5) ep19", "B (1e-5) ep20", "B (1e-5) ep21",
         "T-Learner (ZZ-TF1)", "ZZU-TF1 ep3", "ZZU-TF1 ep6", "ZZU-TF1 ep9", "ZZU-TF1 ep12", "ZZU-TF1 final"]
NAME = "event_probe_lernkurve"  # Ausgabe <NAME>.md; liest alle event_probe_*.csv.gz (2026-12-02: auch die Weitertrainings-Stände)


def main():
    frame = pd.concat([pd.read_csv(f) for f in sorted(OUT.glob("event_probe_*.csv.gz"))], ignore_index=True)
    frame = frame.drop_duplicates(subset=["modell", "menge", "case", "aktuell", "echt_naechstes"] + [c for c in frame.columns if c.startswith("p_")])
    frame = frame[frame.menge == "training"]
    models = [m for m in ORDER if m in set(frame.modell)] + sorted(set(frame.modell) - set(ORDER) - {"ZZ final", "T-Learner Suffix-Verlust + Kalibrierung (tlsvk)"})
    lines = ["# Event-TF-Probe: Lernkurven je Übergang (Trainingsfälle 1.500 / 1.500; Differenz extra − senden)", "",
             "| Übergang | echt (± SE) | " + " | ".join(models) + " |", "|" + "---|"*(len(models)+2)]
    for current, nxt, name in TRANS:
        first = frame[(frame.modell == models[0]) & (frame.aktuell == current)]
        ye, ys = first.loc[first.option == "extra", f"y_{nxt}"], first.loc[first.option == "senden", f"y_{nxt}"]
        real = ye.mean()-ys.mean()
        se = float(np.sqrt(ye.var()/len(ye)+ys.var()/len(ys)))
        cells = []
        for m in models:
            sub = frame[(frame.modell == m) & (frame.aktuell == current)]
            d = sub.loc[sub.option == "extra", f"p_{nxt}"].mean()-sub.loc[sub.option == "senden", f"p_{nxt}"].mean()
            cells.append(f"{d:+.3f} ({d/real:.0%})")
        lines.append(f"| {name} | {real:+.3f} ± {se:.3f} | " + " | ".join(cells) + " |")
    (OUT/f"{NAME}.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
