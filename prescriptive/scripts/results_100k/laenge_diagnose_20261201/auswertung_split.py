"""Auswertung von ziehungen_split.py und Schleifenstruktur des Simulators (2026-12-01).

1. Ziehungsrauschen: Split-Half-Reliabilität der gezogenen Fallmittel (Satz A gegen Satz B, je D Ziehungen), Spearman-Brown auf 2D,
   r(Mittel aus 2D Ziehungen, echt) und ohne Ziehungsrauschen r / sqrt(Reliabilität). Streuung der Ziehungen je Zustand gegen die
   Reststreuung des besten Gradient Boosting (vorhersagbarkeit.py).
2. Bestandteile: je Aktivität r(gezogenes Mittel der Anzahl, echte Anzahl) innerhalb Punkt × Option, Mittel gezogen/echt.
3. Schleifen im Simulator (4-facher v3-Log, ganze Fälle): Verteilung der Runden W_Validate application / W_Call incomplete files /
   A_Incomplete und Abbruchrate je Runde (konstant = gedächtnislos, Anzahl geometrisch).
Ausgabe: auswertung_split.md
"""
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATEI = HERE/(sys.argv[1] if len(sys.argv) > 1 else "ziehungen_split_psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsg_crn.pkl")
AKT = ["W_Validate application", "W_Call incomplete files", "A_Incomplete", "W_Call after offers", "O_Create Offer",
       "A_Cancelled", "A_Pending", "A_Denied"]


def innen(x, g):
    x = pd.Series(np.asarray(x, float))
    return (x - x.groupby(np.asarray(g)).transform("mean")).to_numpy()


def r(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def main():
    d = pd.read_pickle(DATEI)
    g = (d["punkt"] + "|" + d["option"]).to_numpy()
    text = [f"# Ziehungsrauschen und Bestandteile der Länge ({DATEI.name}, {time.strftime('%Y-%m-%d %H:%M')})\n",
            f"{len(d)} Zustände (Auswahl suffixguete_v3), je Zustand zwei Sätze zu {len(d['laengen_a'].iloc[0])} Ziehungen.\n"]
    zeilen = []
    for ziel, (a, b) in {"laenge": ("laengen_a", "laengen_b"), "restzeit_d": ("zeiten_a", "zeiten_b")}.items():
        ma, mb = d[a].map(np.mean).to_numpy(), d[b].map(np.mean).to_numpy()
        m2 = (ma + mb) / 2
        sd_in = np.sqrt(((d[a].map(np.var) + d[b].map(np.var)) / 2).mean())
        for teil, f in (("gesamt", lambda x: x), ("innerhalb Punkt×Option", lambda x: innen(x, g))):
            rho = r(f(ma), f(mb))
            rel = 2 * rho / (1 + rho)
            r_echt = r(f(m2), f(d[ziel]))
            zeilen.append({"Ziel": ziel, "Teil": teil, "Split-Half r (je 50)": rho, "Reliabilität 100 Ziehungen": rel,
                           "SD Fallmittel (100)": f(m2).std(), "SD Signal (geschätzt)": np.sqrt(max(rel, 0)) * f(m2).std(),
                           "r(Mittel 100, echt)": r_echt, "r ohne Ziehungsrauschen": r_echt / np.sqrt(rel) if rel > 0 else np.nan,
                           "SD je Zustand (Ziehungen)": sd_in, "SD echt innerhalb": f(d[ziel]).std()})
    tab = pd.DataFrame(zeilen)
    vh = HERE/"vorhersagbarkeit.csv"
    if vh.exists():
        v = pd.read_csv(vh)
        text.append("Vergleich (vorhersagbarkeit.csv, Auswahl 1600): GB A+B r innerhalb Länge "
                    f"{v[(v.Modell.str.startswith('GB A+B')) & (v.Ziel.str.startswith('Länge')) & (v.Test == 'Auswahl 1600')]['r innerhalb Punkt×Option'].iloc[0]:.3f}, "
                    f"GB A {v[(v.Modell.str.startswith('GB A (')) & (v.Ziel.str.startswith('Länge')) & (v.Test == 'Auswahl 1600')]['r innerhalb Punkt×Option'].iloc[0]:.3f}\n")
    text.append(f"## 1. Ziehungsrauschen\n```\n{tab.round(3).to_string(index=False)}\n```\n")

    # 2. Bestandteile
    za = np.stack(d["zaehl_a"].map(lambda z: np.mean(z, axis=0)).to_numpy())
    zb = np.stack(d["zaehl_b"].map(lambda z: np.mean(z, axis=0)).to_numpy())
    ze = np.stack(d["echt_zaehl"].to_numpy()).astype(float)
    best = []
    for k, akt in enumerate(AKT):
        m2 = (za[:, k] + zb[:, k]) / 2
        rho = r(innen(za[:, k], g), innen(zb[:, k], g))
        rel = 2 * rho / (1 + rho)
        rr = r(innen(m2, g), innen(ze[:, k], g))
        best.append({"Aktivität": akt, "Mittel gezogen": m2.mean(), "Mittel echt": ze[:, k].mean(),
                     "Anteil Fälle >0 gezogen": (np.concatenate([np.array(z)[:, k] for z in d["zaehl_a"]]) > 0).mean(),
                     "Anteil Fälle >0 echt": (ze[:, k] > 0).mean(), "r innerhalb": rr,
                     "Reliabilität": rel, "r ohne Rauschen": rr / np.sqrt(rel) if rel > 0 else np.nan})
    text.append("## 2. Bestandteile (Anzahl je Aktivität im Suffix nach der Option)\n```\n"
                f"{pd.DataFrame(best).round(3).to_string(index=False)}\n```\n")

    # 3. Schleifen im Simulator
    log = pd.read_pickle(HERE.parent/"sim_basis_20261123/log_x4_basisvokabular.pkl")
    tok = log["concept:name"].astype(str) + "|" + log["lifecycle:transition"].fillna("complete").astype(str)
    runden = pd.DataFrame({
        "Validate-Sitzungen (start/resume)": tok.isin(["W_Validate application|start", "W_Validate application|resume"]),
        "A_Incomplete": tok.eq("A_Incomplete|complete"),
        "Incomplete-files-Sitzungen (start/resume)": tok.isin(["W_Call incomplete files|start", "W_Call incomplete files|resume"]),
    }).groupby(log["case:concept:name"].to_numpy()).sum()
    laenge = log.groupby("case:concept:name").size()
    zeilen = []
    for spalte in runden:
        n = runden[spalte]
        haz = {f"P(≥{k + 1} | ≥{k})": (n >= k + 1).sum() / max((n >= k).sum(), 1) for k in range(0, 7)}
        zeilen.append({"Runde": spalte, "Mittel": n.mean(), "SD": n.std(), "Anteil 0": (n == 0).mean(), **haz,
                       "Anteil an Var(Fall-Länge)": np.cov(n, laenge)[0, 1] / laenge.var()})
    text.append("## 3. Schleifen im Simulator (ganze Fälle des 4-fachen v3-Logs)\n"
                "P(≥k+1 | ≥k): Wahrscheinlichkeit einer weiteren Runde nach k Runden. Gleich bleibend = gedächtnislos.\n```\n"
                f"{pd.DataFrame(zeilen).round(3).to_string(index=False)}\n```\n")
    (HERE/"auswertung_split.md").write_text("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
