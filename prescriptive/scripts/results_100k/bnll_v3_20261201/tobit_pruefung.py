"""Hilft eine bei 0 abgeschnittene Normalverteilung (Tobit) gegen die Abschneide-Verzerrung? (2026-12-01, Nutzer: „Erkläre das genauer:
Vorschlag … Tobit-artig“). Ohne Netz: Verteilungen direkt an die echten Abstände der TF-Sonde (schritte_v3zdb1.csv.gz, 1.500 Bank-Fälle)
angepasst, je Event bzw. je (vorheriges Event, Event).
  Normal  μ = Mittel, σ = SD (das, was β-NLL ≈ lernt); gezogen = Mittel von max(0, μ + σz)
  Tobit   ML-Anpassung von y = max(0, y*), y* ~ N(μ, σ²), Abstände ≤ 1 min zählen als 0; gezogen wie oben
  LogNormal  exp(Mittel + SD²/2) der log-Abstände (Untergrenze 1 s)
Aufruf im Ordner process-simulation-engine: .venv/bin/python <dieses Skript> → tobit_pruefung.md
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
EPS = 1 / 1440
EVENTS = ["A_Cancelled|complete", "O_Create Offer|complete", "W_Call incomplete files|resume", "O_Accepted|complete", "A_Denied|complete",
          "A_Accepted|complete", "W_Validate application|schedule"]


def gezogen(m, s):
    a = m / s
    return m * norm.cdf(a) + s * norm.pdf(a)


def tobit(v):
    z = v <= EPS

    def nll(p):
        m, ls = p
        s = np.exp(ls)
        return -(norm.logcdf((EPS - m) / s) * z.sum() + (norm.logpdf((v[~z] - m) / s) - ls).sum())
    r = minimize(nll, [v.mean(), np.log(v.std() + 1e-3)], method="Nelder-Mead", options={"maxiter": 4000})
    return r.x[0], np.exp(r.x[1])


def main():
    f = pd.read_csv(HERE/"schritte_v3zdb1.csv.gz")
    f["vorher"] = f.groupby("fall")["event"].shift(1).fillna("(Prefix)")
    zeilen = ["# Tobit-Prüfung an den echten Abständen (TF-Sonde, 1.500 Bank-Fälle v3)", "",
              f"Schritte {len(f)}, Anteil Abstand ≤ 1 min {(f['echt'] <= EPS).mean():.3f}, ≤ 1 h {(f['echt'] <= 1 / 24).mean():.3f}.", "",
              "## Je Event (Tage)", "", "```"]
    rows = []
    for ev in EVENTS:
        v = f.loc[f.event == ev, "echt"].to_numpy()
        m1, s1 = tobit(v)
        lg = np.log(np.maximum(v, 1 / 86400))
        q = np.quantile(v, [0.5, 0.75, 0.9])
        rows.append({"event": ev[:30], "n": len(v), "echt": v.mean(), "Median": q[0], "q75": q[1], "q90": q[2], "≤1min": (v <= EPS).mean(),
                     "Normal gez.": gezogen(v.mean(), v.std()), "Tobit μ": m1, "Tobit σ": s1, "Tobit gez.": gezogen(m1, s1),
                     "LogN Mittel": np.exp(lg.mean() + lg.var() / 2)})
    zeilen += [pd.DataFrame(rows).round(3).to_string(index=False), "```", "", "## Verzerrung gezogen − echt je Schritt (gewichtet)", "", "```"]
    for keys in (["event"], ["vorher", "event"]):
        res = []
        for _, g in f.groupby(keys):
            v = g["echt"].to_numpy()
            if len(v) < 50 or v.std() < 1e-6:
                continue
            m1, s1 = tobit(v)
            res.append((len(v), v.mean(), gezogen(v.mean(), v.std()), gezogen(m1, s1)))
        r = np.array(res)
        w = r[:, 0]
        zeilen.append(f"{'+'.join(keys):14s} Gruppen {len(r):3d}, Schritte {int(w.sum())}: Normal {np.average(r[:, 2] - r[:, 1], weights=w):+.3f}, "
                      f"Tobit {np.average(r[:, 3] - r[:, 1], weights=w):+.3f}")
    zeilen += ["```", "", f"Zum Vergleich v3zdb1 (Netz, TF): gezogen − echt je Schritt {(f['gezogen'] - f['echt']).mean() if 'gezogen' in f else float('nan'):+.3f}"
               if "gezogen" in f else "Zum Vergleich v3zdb1 (Netz, TF): gezogen − echt je Schritt +0,184 (zeit_je_event.md)"]
    (HERE/"tobit_pruefung.md").write_text("\n".join(zeilen) + "\n")
    print("\n".join(zeilen))


if __name__ == "__main__":
    main()
