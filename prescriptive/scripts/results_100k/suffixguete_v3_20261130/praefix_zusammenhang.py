"""Zusammenhang Prefix → Restzeit je Fall (2026-12-01, Nutzer: „die Modelle stellen keinen Zusammenhang zwischen Prefix und Suffixverlauf her?“).
Aus suffixguete_v3_zustaende.csv (1.600 Zustände, 50 Ziehungen): Korrelation gezogenes Fallmittel ↔ echte Restzeit, MAE gegen naive Mittel je Punkt (× Option).
Aufruf: python praefix_zusammenhang.py > praefix_zusammenhang.md"""
import sys, pandas as pd, numpy as np
import os
d = os.path.dirname(os.path.abspath(__file__)) + "/"
df = pd.concat([pd.read_csv(d + "suffixguete_v3_zustaende.csv")] +
               [pd.read_csv(d + f"{m}/suffixguete_v3_zustaende.csv").query("modell == @m") for m in ("v3zsg", "v3ztl", "v3zts")])
g, e = "Restzeit gezogen (Tage)", "Restzeit echt (Tage)"
lg, le = "Suffixlänge gezogen", "Suffixlänge echt"
rows = []
for m, x in df.groupby("modell", sort=False):
    naiv_p = x.groupby("punkt")[e].transform("mean")
    naiv_po = x.groupby(["punkt", "option"])[e].transform("mean")
    # Korrelation innerhalb Punkt × Option (ohne die Gruppenmittel)
    xi = x.assign(gz=x[g] - x.groupby(["punkt", "option"])[g].transform("mean"), ez=x[e] - naiv_po)
    rows.append({"modell": m, "n": len(x),
                 "MAE Modell": (x[g] - x[e]).abs().mean(),
                 "MAE naiv (Mittel je Punkt)": (naiv_p - x[e]).abs().mean(),
                 "MAE naiv (Mittel je Punkt×Option)": (naiv_po - x[e]).abs().mean(),
                 "r Restzeit": x[g].corr(x[e]),
                 "Spearman Restzeit": x[g].corr(x[e], method="spearman"),
                 "r innerhalb Punkt×Option": xi.gz.corr(xi.ez),
                 "r Länge": x[lg].corr(x[le]),
                 "r Länge innerhalb": (x[lg] - x.groupby(["punkt","option"])[lg].transform("mean")).corr(x[le] - x.groupby(["punkt","option"])[le].transform("mean")),
                 })
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).round(3).to_string(index=False))
# je Punkt für sw0sv und v3zdms
for m in ("sw0sv (Option-Netze)", "v3zdms"):
    x = df[df.modell == m]
    print("\n", m)
    print(x.groupby("punkt")[[g, e, "option"]].apply(lambda y: pd.Series({"r": y[g].corr(y[e]), "r innerhalb Option": (y[g]-y.groupby("option")[g].transform("mean")).corr(y[e]-y.groupby("option")[e].transform("mean")), "SD gezogen (Fallmittel)": y[g].std(), "SD echt": y[e].std()})).round(3).to_string())
