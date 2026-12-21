"""Wie gut lässt sich die Länge (und Restzeit) je Fall an den Wahlpunkten überhaupt vorhersagen? (2026-12-01)

1. Obergrenze nur aus Token: Trainingszustände mit gleichem Punkt und identischer Token-Folge bis zur Option (Gruppen ≥ 2);
   R² = 1 − gepoolte Varianz in der Gruppe / Varianz. Für Vorhersagen nur aus Token ist das die erreichbare Grenze (auf diesen
   Zuständen); mit mehr Information (Zeiten, Statik, Angebote) kann es nur besser werden.
2. Gradient Boosting (HistGradientBoosting) auf den Trainingszuständen (4-facher v3-Log = Trainingslog von v3zsg), Merkmale A (sieht
   auch der PSP) bzw. A+B (+ Angebotsattribute, Monat: nur der Simulator), getestet auf den Bank-Zuständen (Auswahl wie suffixguete_v3).
3. Vergleich mit den gezogenen Mittelwerten der PSP-Netze (suffixguete_v3_zustaende.csv, 50 Ziehungen je Zustand).
4. Welche Teile der Fortsetzung machen die Längen-Streuung aus (Anteil je Aktivität an Var(Länge) innerhalb Punkt × Option).
Ausgabe: vorhersagbarkeit.md/.csv, vorhersagen_test.pkl.
"""
from pathlib import Path
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

HERE = Path(__file__).resolve().parent
SG = HERE.parent/"suffixguete_v3_20261130"
KAT = ["punkt", "option", "tok1", "tok2", "tok3", "mitarbeiter", "LoanGoal", "ApplicationType"]
NUM_A = ["prefixlaenge", "seit_beginn_d", "letzter_abstand_h", "wochentag", "stunde", "RequestedAmount"]
NUM_B = ["angebot_OfferedAmount", "angebot_NumberOfTerms", "angebot_MonthlyCost", "angebot_FirstWithdrawalAmount", "monat"]
ZIELE = {"laenge": "Länge (Events)", "restzeit_d": "Restzeit (Tage)"}


def matrix(frame, kategorien, vok, mit_b):
    teile = [pd.DataFrame({c: pd.Categorical(frame[c], categories=kategorien[c]).codes for c in KAT}, index=frame.index)]
    teile.append(frame[NUM_A])
    teile.append(pd.DataFrame(np.stack(frame["zaehler"].to_numpy()), index=frame.index, columns=[f"n:{t}" for t in vok]))
    if mit_b:
        teile.append(frame[NUM_B])
    x = pd.concat(teile, axis=1)
    return x, np.array([c in KAT for c in x.columns])


def kennzahlen(y, p, gruppen):
    y, p = np.asarray(y, float), np.asarray(p, float)
    g = pd.Series(gruppen)
    yr = y - pd.Series(y).groupby(g.values).transform("mean").to_numpy()
    pr = p - pd.Series(p).groupby(g.values).transform("mean").to_numpy()
    return {"r": np.corrcoef(y, p)[0, 1], "R²": 1 - ((y - p) ** 2).mean() / y.var(), "MAE": np.abs(y - p).mean(),
            "r innerhalb Punkt×Option": np.corrcoef(yr, pr)[0, 1], "SD Vorhersage innerhalb": pr.std()}


def main():
    start = time.time()
    train, test = pd.read_pickle(HERE/"zustaende_train.pkl"), pd.read_pickle(HERE/"zustaende_test.pkl")
    vok = pd.read_csv(HERE/"vokabular.csv", header=None)[0].tolist()
    kategorien = {c: sorted(set(train[c].astype(str)) | set(test[c].astype(str))) for c in KAT}
    for f in (train, test):
        for c in KAT:
            f[c] = f[c].astype(str)
    gruppe_tr, gruppe_te = train["punkt"] + "|" + train["option"], test["punkt"] + "|" + test["option"]
    text = [f"# Vorhersagbarkeit der Länge je Fall an den Wahlpunkten (Simulator v3, {time.strftime('%Y-%m-%d %H:%M')})\n",
            f"Training: {len(train):,} Zustände (erster Besuch je Punkt) aus dem 4-fachen v3-Log (Trainingslog von v3zsg). "
            f"Test: Bank-Läufe v3, Auswahl wie suffixguete_v3 ({int(test['auswahl'].sum())} Zustände) bzw. alle {len(test):,}.\n"]

    # 1. Obergrenze nur aus Token
    zeilen = []
    for punkt, t in train.groupby("punkt"):
        key = t["prefix_toks"].map(hash)
        n = key.map(key.value_counts())
        m = t[n >= 2]
        for ziel in ZIELE:
            innen = m.groupby(key[n >= 2])[ziel].var(ddof=1)
            gew = m.groupby(key[n >= 2]).size() - 1
            pooled = (innen * gew).sum() / gew.sum()
            po = m.groupby("option")[ziel].transform("mean")
            zeilen.append({"punkt": punkt, "Ziel": ZIELE[ziel], "Anteil Zustände in Gruppen ≥ 2": len(m) / len(t),
                           "Gruppen": int((key[n >= 2]).nunique()), "Var gesamt": m[ziel].var(),
                           "Var innerhalb Option": ((m[ziel] - po) ** 2).mean(), "Var gleiche Token-Folge": pooled,
                           "R² max (nur Token)": 1 - pooled / m[ziel].var(),
                           "R² max innerhalb Option": 1 - pooled / ((m[ziel] - po) ** 2).mean(),
                           "r max (nur Token)": np.sqrt(max(0, 1 - pooled / m[ziel].var()))})
    token_grenze = pd.DataFrame(zeilen)
    text.append("## 1. Obergrenze aus identischen Token-Folgen (nur Zustände in Gruppen ≥ 2)\n```\n"
                f"{token_grenze.round(3).to_string(index=False)}\n```\n")
    print(text[-1], flush=True)

    # 2. Gradient Boosting
    ergebnisse, vorhersagen = [], test[["seed_ordner", "case", "punkt", "option", "auswahl", "laenge", "restzeit_d"]].copy()
    for mit_b, name in ((False, "GB A (PSP-Information)"), (True, "GB A+B (+ Angebot, Monat)")):
        x_tr, kat = matrix(train, kategorien, vok, mit_b)
        x_te, _ = matrix(test, kategorien, vok, mit_b)
        for ziel in ZIELE:
            gb = HistGradientBoostingRegressor(max_iter=2000, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=50,
                                               categorical_features=kat, early_stopping=True, validation_fraction=0.1,
                                               n_iter_no_change=30, random_state=0)
            gb.fit(x_tr, train[ziel])
            p = gb.predict(x_te)
            vorhersagen[f"{name}|{ziel}"] = p
            for teil, maske in (("Auswahl 1600", test["auswahl"].to_numpy()), ("alle Test", np.ones(len(test), bool))):
                ergebnisse.append({"Modell": name, "Ziel": ZIELE[ziel], "Test": teil, "Iterationen": gb.n_iter_,
                                   **kennzahlen(test.loc[maske, ziel], p[maske], gruppe_te[maske])})
            print(f"{name} {ziel}: {gb.n_iter_} Iterationen, {time.time() - start:.0f} s", flush=True)
    # Naiv: Mittel je Punkt × Option aus dem Training
    for ziel in ZIELE:
        mittel = train.groupby(["punkt", "option"])[ziel].mean()
        p = mittel.reindex(pd.MultiIndex.from_frame(test[["punkt", "option"]])).to_numpy()
        vorhersagen[f"naiv|{ziel}"] = p
        for teil, maske in (("Auswahl 1600", test["auswahl"].to_numpy()), ("alle Test", np.ones(len(test), bool))):
            ergebnisse.append({"Modell": "naiv (Mittel Punkt×Option)", "Ziel": ZIELE[ziel], "Test": teil,
                               **kennzahlen(test.loc[maske, ziel], p[maske], gruppe_te[maske])})

    # 3. PSP-Netze (gezogene Mittel, 50 Ziehungen)
    psp = pd.read_csv(SG/"suffixguete_v3_zustaende.csv")
    zusatz = [SG/d/"suffixguete_v3_zustaende.csv" for d in ("v3zsg", "v3ztl", "v3zts") if (SG/d/"suffixguete_v3_zustaende.csv").exists()]
    psp = pd.concat([psp] + [pd.read_csv(z) for z in zusatz], ignore_index=True)
    aus = vorhersagen[vorhersagen["auswahl"]].copy()
    aus["k"] = aus["punkt"] + "|" + aus["case"] + "|" + aus["option"] + "|" + aus["laenge"].astype(int).astype(str)
    if aus["k"].duplicated().any():
        print(f"Warnung: {int(aus['k'].duplicated().sum())} doppelte Schlüssel in der Auswahl", flush=True)
    psp["k"] = psp["punkt"] + "|" + psp["case"] + "|" + psp["option"] + "|" + psp["Suffixlänge echt"].astype(int).astype(str)
    vergleich = []
    for modell, t in psp.groupby("modell", sort=False):
        m = aus.merge(t[["k", "Suffixlänge gezogen", "Restzeit gezogen (Tage)"]], on="k", how="inner").drop_duplicates("k")
        if len(m) < 1500:
            print(f"Warnung: {modell} nur {len(m)} Zustände zugeordnet", flush=True)
        g = m["punkt"] + "|" + m["option"]
        for ziel, spalte in (("laenge", "Suffixlänge gezogen"), ("restzeit_d", "Restzeit gezogen (Tage)")):
            k = kennzahlen(m[ziel], m[spalte], g)
            gbp = m[f"GB A (PSP-Information)|{ziel}"]
            k["r mit GB A"] = np.corrcoef(m[spalte], gbp)[0, 1]
            pr = m[spalte] - m[spalte].groupby(g).transform("mean")
            gr = gbp - gbp.groupby(g).transform("mean")
            k["r mit GB A innerhalb"] = np.corrcoef(pr, gr)[0, 1]
            vergleich.append({"Modell": modell, "Ziel": ZIELE[ziel], "Test": "Auswahl 1600", "n": len(m), **k})
        if modell == "v3zsg":
            vorhersagen.loc[vorhersagen["auswahl"], "v3zsg|laenge"] = aus.merge(
                t[["k", "Suffixlänge gezogen"]].drop_duplicates("k"), on="k", how="left")["Suffixlänge gezogen"].to_numpy()
    tabelle = pd.DataFrame(ergebnisse + vergleich)
    tabelle.to_csv(HERE/"vorhersagbarkeit.csv", index=False)
    vorhersagen.to_pickle(HERE/"vorhersagen_test.pkl")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        for ziel in ZIELE.values():
            t = tabelle[(tabelle["Ziel"] == ziel) & (tabelle["Test"] == "Auswahl 1600")].drop(columns=["Ziel", "Test"])
            text.append(f"## 2./3. {ziel}: Auswahl 1600 (PSP: Mittel von 50 Ziehungen)\n```\n{t.round(3).to_string(index=False)}\n```\n")
            t = tabelle[(tabelle["Ziel"] == ziel) & (tabelle["Test"] == "alle Test")].drop(columns=["Ziel", "Test"])
            text.append(f"## 2. {ziel}: alle {len(test):,} Test-Zustände\n```\n{t.round(3).to_string(index=False)}\n```\n")

    # 4. Anteile an der Längen-Streuung je Aktivität (innerhalb Punkt × Option, Training)
    akts = sorted({t.rpartition("|")[0] for t in vok})
    zaehl = pd.DataFrame([[sum(t.rpartition("|")[0] == a for t in r) for a in akts] for r in train["rest"]], columns=akts,
                         index=train.index)
    teile = []
    for punkt, t in train.groupby("punkt"):
        g = t["option"]
        L = t["laenge"] - t.groupby("option")["laenge"].transform("mean")
        z = zaehl.loc[t.index] - zaehl.loc[t.index].groupby(g).transform("mean")
        teile.append(pd.Series({a: (z[a] * L).mean() / (L ** 2).mean() for a in akts}, name=punkt))
    anteile = pd.concat(teile, axis=1)
    anteile = anteile[anteile.abs().max(axis=1) > 0.01].sort_values("angebot_nachlegen", ascending=False)
    text.append("## 4. Anteil je Aktivität an Var(Länge) innerhalb Punkt × Option (Cov(Anzahl, Länge)/Var(Länge), Training)\n```\n"
                f"{anteile.round(3).to_string()}\n```\n")
    text.append(f"Laufzeit {time.time() - start:.0f} s\n")
    (HERE/"vorhersagbarkeit.md").write_text("\n".join(text))
    print("\n".join(text[1:]), flush=True)


if __name__ == "__main__":
    main()
