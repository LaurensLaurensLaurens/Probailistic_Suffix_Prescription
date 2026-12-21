"""Zeit-Sonde v3 (2026-11-30): Zusammenfassung der Effekt-Spalt-Wirkung je Modell × Art und Rauschen der Restzeit-Wirkung.
Liest zeit_sonde_v3.csv, schreibt spalt_zusammenfassung.csv/.md."""
import numpy as np
import pandas as pd

d = pd.read_csv("zeit_sonde_v3.csv")
zeilen = []
for m in ("v3zdms", "v3zts", "v3ztl"):
    for a in ("tf_mc", "tf_ohne", "frei"):
        x = []
        for _, g in d.groupby("zelle"):
            r, o = g[g.rule], g[~g.rule]
            x.append((o.wahr_spalt.mean() - r.wahr_spalt.mean(), o[f"{m}|{a}|spalt"].mean() - r[f"{m}|{a}|spalt"].mean(),
                      np.sqrt(o[f"{m}|{a}|rest"].var() / len(o) + r[f"{m}|{a}|rest"].var() / len(r))))
        x = np.array(x)
        zeilen.append({"modell": m, "art": a, "Spalt |Fehler| (d)": np.abs(x[:, 1] - x[:, 0]).mean(),
                       "Spalt Korrelation": np.corrcoef(x[:, 0], x[:, 1])[0, 1], "Spalt Steigung": (x[:, 0] @ x[:, 1]) / (x[:, 0] @ x[:, 0]),
                       "Spalt mittlere |Wirkung|": np.abs(x[:, 1]).mean(), "wahr mittlere |Spalt-Wirkung|": np.abs(x[:, 0]).mean(),
                       "SE Restzeit-Wirkung Modell (d)": x[:, 2].mean(),
                       "corr Zustand wahr_rest~Modell": d.wahr_rest.corr(d[f"{m}|{a}|rest"])})
z = pd.DataFrame(zeilen).round(2)
z.to_csv("spalt_zusammenfassung.csv", index=False)
open("spalt_zusammenfassung.md", "w").write("# Zeit-Sonde v3: Effekt-Spalt-Wirkung und Rauschen\n\n```\n" + z.to_string(index=False) + "\n```\n")
print(z.to_string(index=False))
