"""Obergrenze der fallgenauen Länge / Restzeit am echten BPIC17-Log (2026-12-01, Nutzer: „ja, miss die Obergrenze am echten
BPIC17-Log“). Gegenstück zu vorhersagbarkeit.py (Simulator v3).

Log: load_dataset("bpic17") + preprocess (mit Lifecycles, wie train_psp_real.py), gespeichert als bpic17_vorverarbeitet.pkl.
Zustände: erster Besuch je Wahlpunkt (Auslöser direkt gefolgt von einer Option, Punkte wie in zustaende.PUNKTE).
Split: Testfälle wie in den PSP-Trainings (helpers.training.test_cases, 20 %), Gradient Boosting auf den übrigen Fällen.
1. Identische Token-Folgen (alle Fälle): R² max nur aus Token.
2. Gradient Boosting A (PSP-Information) und A+B (+ Angebotsattribute, Monat), Ziele Länge und Restzeit; dazu naiv.
3. Schleifen: Anteil je Aktivität an Var(Länge) innerhalb Punkt × Option und Wahrscheinlichkeit weiterer Runden (gedächtnislos?),
   jeweils echt gegen Simulator (4-facher v3-Log).
4. Gradient Boosting für die beiden Schleifen (Anzahl Validate / Incomplete Files, AUC ob Incomplete Files kommt).
Ausgabe: obergrenze_bpic17.md/.csv, zustaende_bpic17.pkl
"""
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import zustaende as zs  # noqa: E402
import vorhersagbarkeit as vh  # noqa: E402

ROOT = HERE.parents[3]
SCHLEIFEN = ("W_Validate application", "W_Call incomplete files")


def token_grenze(frame):
    zeilen = []
    for punkt, t in frame.groupby("punkt"):
        key = t["prefix_toks"].map(hash)
        n = key.map(key.value_counts())
        m = t[n >= 2]
        for ziel in vh.ZIELE:
            if len(m) < 10:
                continue
            innen = m.groupby(key[n >= 2])[ziel].var(ddof=1)
            gew = m.groupby(key[n >= 2]).size() - 1
            pooled = (innen * gew).sum() / gew.sum()
            po = m.groupby("option")[ziel].transform("mean")
            zeilen.append({"punkt": punkt, "Ziel": vh.ZIELE[ziel], "Zustände": len(t), "Anteil in Gruppen ≥ 2": len(m) / len(t),
                           "Gruppen": int(key[n >= 2].nunique()), "R² max (nur Token)": 1 - pooled / m[ziel].var(),
                           "R² max innerhalb Option": 1 - pooled / ((m[ziel] - po) ** 2).mean(),
                           "r max (nur Token)": np.sqrt(max(0, 1 - pooled / m[ziel].var()))})
    return pd.DataFrame(zeilen)


def gb(klasse=HistGradientBoostingRegressor, **kw):
    return klasse(max_iter=2000, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=50, early_stopping=True,
                  validation_fraction=0.1, n_iter_no_change=30, random_state=0, **kw)


def anteile(frame, akts):
    zaehl = pd.DataFrame([[sum(t.rpartition("|")[0] == a for t in r) for a in akts] for r in frame["rest"]], columns=akts,
                         index=frame.index)
    teile = []
    for punkt, t in frame.groupby("punkt"):
        L = t["laenge"] - t.groupby("option")["laenge"].transform("mean")
        z = zaehl.loc[t.index] - zaehl.loc[t.index].groupby(t["option"]).transform("mean")
        teile.append(pd.Series({a: (z[a] * L).mean() / (L ** 2).mean() for a in akts}, name=punkt))
    return pd.concat(teile, axis=1)


def runden(log, quelle):
    tok = log["concept:name"].astype(str) + "|" + log["lifecycle:transition"].fillna("complete").astype(str)
    r = pd.DataFrame({
        "Validate-Sitzungen (start/resume)": tok.isin(["W_Validate application|start", "W_Validate application|resume"]),
        "A_Incomplete": tok.eq("A_Incomplete|complete"),
        "Incomplete-files-Sitzungen (start/resume)": tok.isin(["W_Call incomplete files|start", "W_Call incomplete files|resume"]),
    }).groupby(log["case:concept:name"].to_numpy()).sum()
    laenge = log.groupby("case:concept:name").size()
    zeilen = []
    for spalte in r:
        n = r[spalte]
        zeilen.append({"Quelle": quelle, "Runde": spalte, "Mittel": n.mean(), "SD": n.std(), "Anteil 0": (n == 0).mean(),
                       **{f"P(≥{k + 1}|≥{k})": (n >= k + 1).sum() / max((n >= k).sum(), 1) for k in range(0, 8)},
                       "Anteil Var(Fall-Länge)": np.cov(n, laenge.loc[n.index])[0, 1] / laenge.var()})
    return pd.DataFrame(zeilen)


def main():
    start = time.time()
    sys.path.insert(0, str(ROOT))
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from helpers.training import test_cases
    log = pd.read_pickle(HERE/"bpic17_vorverarbeitet.pkl")
    held_out = test_cases(log)
    vok = sorted(set(zs.tokens_aus(log)))
    alle = pd.DataFrame(zs.aus_log(log, "bpic17", vok))
    alle["test"] = alle["case"].isin(held_out)
    alle.to_pickle(HERE/"zustaende_bpic17.pkl")
    train, test = alle[~alle["test"]].copy(), alle[alle["test"]].copy()
    print(f"BPIC17: {log['case:concept:name'].nunique():,} Fälle, {len(alle):,} Zustände (Test {len(test):,}); "
          f"{time.time() - start:.0f} s", flush=True)
    text = [f"# Obergrenze der fallgenauen Länge am echten BPIC17-Log ({time.strftime('%Y-%m-%d %H:%M')})\n",
            f"{log['case:concept:name'].nunique():,} Fälle, erster Besuch je Wahlpunkt: {len(alle):,} Zustände; Training "
            f"{len(train):,} Zustände ({train['case'].nunique():,} Fälle), Test {len(test):,} ({test['case'].nunique():,} Testfälle "
            f"der PSP-Trainings). Vergleich Simulator v3: vorhersagbarkeit.md (Training 372k Zustände).\n",
            "## Zustände und Länge je Punkt × Option\n```\n"
            f"{alle.groupby(['punkt', 'option'])[['laenge', 'restzeit_d']].agg(['count', 'mean', 'std']).round(1).to_string()}\n```\n"]

    # 1. Token-Grenze
    tg = token_grenze(alle)
    text.append(f"## 1. Obergrenze aus identischen Token-Folgen (alle Fälle, nur Zustände in Gruppen ≥ 2)\n```\n"
                f"{tg.round(3).to_string(index=False)}\n```\n")
    print(text[-1], flush=True)

    # 2. Gradient Boosting
    for f in (train, test):
        for c in vh.KAT:
            f[c] = f[c].astype(str)
    kategorien = {c: sorted(set(train[c]) | set(test[c])) for c in vh.KAT}
    zu_viele = [c for c in vh.KAT if len(kategorien[c]) > 250]
    if zu_viele:
        raise ValueError(f"zu viele Kategorien für HistGradientBoosting: {zu_viele}")
    g_te = (test["punkt"] + "|" + test["option"]).to_numpy()
    ergebnisse = []
    for mit_b, name in ((False, "GB A (PSP-Information)"), (True, "GB A+B (+ Angebot, Monat)")):
        x_tr, kat = vh.matrix(train, kategorien, vok, mit_b)
        x_te, _ = vh.matrix(test, kategorien, vok, mit_b)
        for ziel in vh.ZIELE:
            modell = gb(categorical_features=kat).fit(x_tr, train[ziel])
            p = modell.predict(x_te)
            test[f"{name}|{ziel}"] = p
            ergebnisse.append({"Modell": name, "Ziel": vh.ZIELE[ziel], "Iterationen": modell.n_iter_,
                               **vh.kennzahlen(test[ziel], p, g_te)})
            print(f"{name} {ziel}: {modell.n_iter_} Iterationen, {time.time() - start:.0f} s", flush=True)
        if mit_b:
            for a in SCHLEIFEN:
                for f in (train, test):
                    f[a] = f["rest"].map(lambda r, a=a: sum(t.rpartition("|")[0] == a for t in r))
                p = gb(categorical_features=kat).fit(x_tr, train[a]).predict(x_te)
                ergebnisse.append({"Modell": name, "Ziel": f"Anzahl {a}", **vh.kennzahlen(test[a], p, g_te)})
            y = (train["W_Call incomplete files"] > 0).astype(int)
            p = gb(HistGradientBoostingClassifier, categorical_features=kat).fit(x_tr, y).predict_proba(x_te)[:, 1]
            yt = (test["W_Call incomplete files"] > 0).astype(int).to_numpy()
            auc_in = np.mean([roc_auc_score(yt[g_te == k], p[g_te == k]) for k in np.unique(g_te) if len(set(yt[g_te == k])) == 2])
            ergebnisse.append({"Modell": name, "Ziel": "Incomplete Files kommt vor: AUC (r) / AUC je Punkt×Option (r innerhalb)",
                               "r": roc_auc_score(yt, p), "r innerhalb Punkt×Option": auc_in})
    for ziel in vh.ZIELE:
        mittel = train.groupby(["punkt", "option"])[ziel].mean()
        p = mittel.reindex(pd.MultiIndex.from_frame(test[["punkt", "option"]])).to_numpy()
        ergebnisse.append({"Modell": "naiv (Mittel Punkt×Option)", "Ziel": vh.ZIELE[ziel], **vh.kennzahlen(test[ziel], p, g_te)})
    tab = pd.DataFrame(ergebnisse)
    tab.to_csv(HERE/"obergrenze_bpic17.csv", index=False)
    test.drop(columns=["zaehler", "rest", "prefix_toks"]).to_pickle(HERE/"vorhersagen_bpic17_test.pkl")
    sim = pd.read_csv(HERE/"vorhersagbarkeit.csv")
    sim = sim[(sim["Test"] == "alle Test")].drop(columns=["Test"]).assign(Quelle="Simulator v3")
    vergleich = pd.concat([tab.assign(Quelle="BPIC17 echt"), sim[sim["Modell"].str.startswith(("GB", "naiv"))]], ignore_index=True)
    spalten = ["Quelle", "Modell", "Ziel", "r", "R²", "MAE", "r innerhalb Punkt×Option", "SD Vorhersage innerhalb"]
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 60):
        text.append("## 2. Gradient Boosting auf den Testfällen (BPIC17) gegen Simulator v3 (alle 6.865 Bank-Zustände)\n```\n"
                    f"{vergleich[spalten].sort_values(['Ziel', 'Modell', 'Quelle']).round(3).to_string(index=False)}\n```\n")
    print(text[-1], flush=True)

    # 3. Schleifen echt gegen Simulator
    akts = sorted({t.rpartition("|")[0] for t in vok})
    an = anteile(alle, akts)
    an = an[an.abs().max(axis=1) > 0.01].sort_values(an.columns[0], ascending=False)
    text.append("## 3a. Anteil je Aktivität an Var(Länge) innerhalb Punkt × Option (BPIC17, alle Fälle)\n```\n"
                f"{an.round(3).to_string()}\n```\n")
    sim_log = pd.read_pickle(HERE.parent/"sim_basis_20261123/log_x4_basisvokabular.pkl")
    rd = pd.concat([runden(log, "BPIC17 echt"), runden(sim_log, "Simulator v3 (4-fach)")], ignore_index=True)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        text.append("## 3b. Schleifen je ganzer Fall: P(≥k+1|≥k) = Wahrscheinlichkeit einer weiteren Runde nach k Runden\n```\n"
                    f"{rd.sort_values(['Runde', 'Quelle']).round(3).to_string(index=False)}\n```\n")
    text.append(f"Laufzeit {time.time() - start:.0f} s\n")
    (HERE/"obergrenze_bpic17.md").write_text("\n".join(text))
    print("\n".join(text[-2:]), flush=True)


if __name__ == "__main__":
    main()
