"""Verlauf der Teacher-Forcing-Probe über die Epochen eines Laufs (2026-11-29, Hebel 1: Interaktion länger / mit höherer Lernrate).

Liest tf_sonde.csv (Bezug: v3zsi, v3zsw0, v3zdms) und die Dateien <Muster> (je Epoche ein tf_sonde-Lauf mit einem Modell) und schreibt je Epoche:
  V  P(W_Validate) an der Stelle der ersten Prüfung, annehmen je Klasse (richtig ≈ 0,60 bei ≥ 11k, ≈ 0,97 darunter) und vervollständigen ≥ 11k
  A  P(zweites A_Complete) nach dem ersten, vervollständigen je Klasse (Log 0,25 / 0,28 / 0,34 bei < 11k, 0 darüber)
  P(wahres nächstes Event) über alle Schritte (darf nicht fallen)
Aufruf: python <dieses Skript> <Muster, z. B. tf_sonde_si2_ep*.csv> <Ausgabe.md>
"""
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
NAMEN = ["< 5k", "5–8k", "8–11k", "11–15k", "15–25k", "≥ 25k"]
ANNEHMEN, VERVOLLST = "A_Accepted|complete", "W_Complete application|start"


def kennzahlen(d, name):
    zeile = {}
    for kl in NAMEN:
        a = d[(d["option"] == ANNEHMEN) & (d["klasse"] == kl)]
        zeile[f"V annehmen {kl}"] = float(a[f"{name}_mc_p_validate"].mean())
    gross = d[(d["option"] == VERVOLLST) & d["klasse"].isin(NAMEN[3:])]
    zeile["V vervollst. ≥ 11k"] = float(gross[f"{name}_mc_p_validate"].mean())
    for kl in NAMEN:
        v = d[(d["option"] == VERVOLLST) & (d["klasse"] == kl)]
        zeile[f"A vervollst. {kl}"] = float(v[f"{name}_mc_p_a_doppelt"].mean())
    zeile["P(wahr)"] = float(d[f"{name}_mc_p_wahr"].mean())
    return zeile


def main(muster, ausgabe):
    tabelle = {}
    bezug = pd.read_csv(HERE/"tf_sonde.csv")
    for name in ("v3zdms", "v3zsw0", "v3zsi"):
        if f"{name}_mc_p_validate" in bezug:
            tabelle[name] = kennzahlen(bezug, name)
    log = {}
    for kl in NAMEN:
        a = bezug[(bezug["option"] == ANNEHMEN) & (bezug["klasse"] == kl)]
        log[f"V annehmen {kl}"] = 0.60 if kl in NAMEN[3:] else np.nan
        v = bezug[(bezug["option"] == VERVOLLST) & (bezug["klasse"] == kl) & bezug["schritt_a"].notna()]
        log[f"A vervollst. {kl}"] = float(v["a_doppelt"].mean())
    tabelle["Log / wahr"] = log

    def epoche(p):
        m = re.search(r"ep(\d+)", p.name)
        return int(m.group(1)) if m else 0
    for pfad in sorted(HERE.glob(muster), key=epoche):
        d = pd.read_csv(pfad)
        name = next(c for c in d if c.endswith("_mc_p_validate")).replace("_mc_p_validate", "")
        tabelle[name] = kennzahlen(d, name)
    t = pd.DataFrame(tabelle)
    with open(ausgabe, "w") as f:
        f.write(f"# Teacher-Forcing-Probe je Epoche ({muster})\n\nSpalten: Bezugsmodelle aus tf_sonde.csv, „Log / wahr“, dann je Epoche. "
                "V = P(W_Validate) an der ersten Prüfung (richtig bei annehmen ≥ 11k ≈ 0,60); A = P(zweites A_Complete) nach dem ersten.\n\n```\n"
                + t.to_string(float_format=lambda x: f"{x:.3f}") + "\n```\n")
    print(open(ausgabe).read())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
