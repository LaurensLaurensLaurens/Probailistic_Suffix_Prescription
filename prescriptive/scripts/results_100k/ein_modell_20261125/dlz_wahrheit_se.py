"""Durchlaufzeit-Wahrheit im Simulator mit Effekten v3 je Teilgruppe mit SE über die Seeds (2026-11-25, für „ein Modell für beide Ziele“).
Liest die Läufe von kuenstliche_effekte_20261120/wahrheit_f_regel.py (Regel an allen Punkten = basis, je Punkt ein Lauf mit der anderen
Option für alle bewerteten Fälle) und rechnet je (Punkt, Teilgruppe) andere − Regel für DLZ und Abweichungen, gepaart je Fall, SE über
die Seeds (wahrheit_f_regel.csv hat für die DLZ kein SE). Ausgabe dlz_wahrheit.md hier.
Aufruf: python3 dlz_wahrheit_se.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
W = HERE.parent/"kuenstliche_effekte_20261120"/"wahrheit_f_regel"
PUNKTE = ("annehmen_bei_konzept", "annehmen_nach_vervollstaendigung", "angebot_nachlegen", "handle_leads")


def paare(punkt):
    teile = []
    for seed in range(12):
        a, b = W/f"basis_seed{seed}"/"faelle.csv", W/f"{punkt}_seed{seed}"/"faelle.csv"
        if a.exists() and b.exists():
            d = pd.read_csv(a, index_col=0).join(pd.read_csv(b, index_col=0), lsuffix="_b", rsuffix="_s", how="inner")
            d["seed"] = seed
            teile.append(d)
    d = pd.concat(teile)
    for g in ("dlz_tage", "abweichungen"):
        d[f"diff_{g}"] = d[f"{g}_s"].astype(float) - d[f"{g}_b"].astype(float)
    return d


def main():
    zeilen = []
    for punkt in PUNKTE:
        d = paare(punkt)
        spalte = f"gruppe {punkt}_b"
        for g, t in d[d[spalte].notna()].groupby(spalte):
            s = t.groupby("seed")[["diff_dlz_tage", "diff_abweichungen"]].mean()
            zeilen.append({"Punkt": punkt, "Gruppe": g, "Fälle": len(t),
                           "DLZ andere−Regel (d)": t.diff_dlz_tage.mean(), "SE DLZ": s.diff_dlz_tage.std(ddof=1) / np.sqrt(len(s)),
                           "Abw. andere−Regel": t.diff_abweichungen.mean(), "SE Abw.": s.diff_abweichungen.std(ddof=1) / np.sqrt(len(s))})
    tab = pd.DataFrame(zeilen)
    tab["DLZ-Wahl"] = np.where(tab["DLZ andere−Regel (d)"] < 0, "andere", "Regel")
    tab["Konformitäts-Wahl"] = np.where(tab["Abw. andere−Regel"] < 0, "andere", "Regel")
    tab["Ziele einig"] = tab["DLZ-Wahl"] == tab["Konformitäts-Wahl"]
    text = ("# Durchlaufzeit-Wahrheit im Simulator v3 je Teilgruppe (Regel an den anderen Punkten, 12 Seeds)\n\n"
            "Quelle: kuenstliche_effekte_20261120/wahrheit_f_regel/ (gepaart je Fall gegen basis = Regel überall; SE über die Seeds).\n"
            "andere = die Option, die die Regel nicht wählt. orakel_dlz schaltet dort um, wo DLZ andere−Regel < 0.\n\n"
            f"```\n{tab.round(3).to_string(index=False)}\n```\n")
    (HERE/"dlz_wahrheit.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
