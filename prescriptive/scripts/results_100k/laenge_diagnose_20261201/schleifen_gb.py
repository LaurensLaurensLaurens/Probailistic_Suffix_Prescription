"""Gradient Boosting (Merkmale A+B wie vorhersagbarkeit.py) für die beiden Schleifen nach dem Wahlpunkt (2026-12-01): Anzahl Events
W_Validate application / W_Call incomplete files im Suffix (r innerhalb Punkt × Option) und ob W_Call incomplete files überhaupt
vorkommt (AUC). Test: alle Bank-Zustände. Ausgabe: schleifen_gb.md"""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score
import vorhersagbarkeit as v

HERE = Path(__file__).resolve().parent
train, test = pd.read_pickle(HERE/"zustaende_train.pkl"), pd.read_pickle(HERE/"zustaende_test.pkl")
vok = pd.read_csv(HERE/"vokabular.csv", header=None)[0].tolist()
kat = {c: sorted(set(train[c].astype(str)) | set(test[c].astype(str))) for c in v.KAT}
for f in (train, test):
    for c in v.KAT:
        f[c] = f[c].astype(str)
    for a in ("W_Validate application", "W_Call incomplete files"):
        f[a] = f["rest"].map(lambda r: sum(t.rpartition("|")[0] == a for t in r))
x_tr, mask = v.matrix(train, kat, vok, True)
x_te, _ = v.matrix(test, kat, vok, True)
g = (test["punkt"] + "|" + test["option"]).to_numpy()
zeilen = []
for a in ("W_Validate application", "W_Call incomplete files"):
    gb = HistGradientBoostingRegressor(max_iter=2000, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=50,
                                       categorical_features=mask, early_stopping=True, n_iter_no_change=30, random_state=0)
    p = gb.fit(x_tr, train[a]).predict(x_te)
    zeilen.append({"Ziel": f"Anzahl {a}", **v.kennzahlen(test[a], p, g)})
y = (train["W_Call incomplete files"] > 0).astype(int)
gc = HistGradientBoostingClassifier(max_iter=2000, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=50,
                                    categorical_features=mask, early_stopping=True, n_iter_no_change=30, random_state=0)
p = gc.fit(x_tr, y).predict_proba(x_te)[:, 1]
yt = (test["W_Call incomplete files"] > 0).astype(int)
auc_innen = np.mean([roc_auc_score(yt[g == k], p[g == k]) for k in np.unique(g) if yt[g == k].nunique() == 2])
zeilen.append({"Ziel": "W_Call incomplete files kommt vor (AUC)", "r": roc_auc_score(yt, p), "r innerhalb Punkt×Option": auc_innen})
t = pd.DataFrame(zeilen)
text = f"# Gradient Boosting (A+B) für die Schleifen nach dem Wahlpunkt\n\nTest: alle {len(test):,} Bank-Zustände; AUC-Zeile: Spalte r = AUC gesamt, r innerhalb = mittlere AUC je Punkt × Option.\n```\n{t.round(3).to_string(index=False)}\n```\n"
(HERE/"schleifen_gb.md").write_text(text)
print(text)
