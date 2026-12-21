"""
Wo ist sich das PSP sicher, und stimmt es dort auch? Ziehungen aus check_month_forecast.py, Testfälle, 46 Sonntage, kein neuer Lauf.

1. Ob: Anteil der Suffixe, in denen der Schritt in den 7 Tagen nach dem Sonntag (mindestens einmal) beginnt, gegen das tatsächliche Eintreten
2. Wann: Breite P10-P90 des ersten Beginns in den 28 Tagen. Gruppen nach Breite; Fehler des Medians, Vergleich mit der Tabelle (letztes Event x
   Wartezeit, Trainingsfälle) auf denselben Fällen. Nur Schritte, die in 28 Tagen beginnen, und mindestens 10 passende Suffixe (wie check_start_error.py)
3. In welchem Zustand (letztes Event) das PSP sich festlegt

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_certainty.py --out results/sicherheit
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_psp_value import WAIT
from check_start_error import first_starts

WIDTH = [0, 1, 2, 4, 8, 12, 28]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    drawn = pd.read_pickle(out.parent / "monat/ziehungen.pkl")
    if len(drawn["suffixe"]) != len(test) or drawn["activities"] != activities:
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    d = drawn["starts"]
    d = d.assign(tage=(d["start"] - test["jetzt"].to_numpy()[d["zeile"]]) / 86400, activity=np.array(activities)[d["schritt"]])
    d = d[d["tage"] < 28].groupby(["zeile", "activity", "suffix"], as_index=False)["tage"].min()

    # 1. Ob der Schritt in der Woche vorkommt
    size = pd.Series(np.maximum(drawn["suffixe"], 1), name="suffixe")
    p = d[d["tage"] < 7].groupby(["zeile", "activity"]).size().unstack(fill_value=0).reindex(index=range(len(test)), columns=activities, fill_value=0).div(size, axis=0)
    real = pd.DataFrame({a: test[f"ist_{a}"] > 0 for a in activities})
    rows = []
    for a in [*activities, "alle W_-Schritte"]:
        q, y = (p[a].to_numpy(), real[a].to_numpy()) if a in activities else (p.to_numpy().ravel(), real.to_numpy().ravel())
        if y.sum() < 100:
            continue
        for low, high in ((0, 0.05), (0.05, 0.2), (0.2, 0.5), (0.5, 0.8), (0.8, 0.9), (0.9, 1.01)):
            use = (q >= low) & (q < high)
            rows.append({"schritt": a, "psp_sagt": f"{low:.0%}-{min(high, 1):.0%}", "fallwochen": int(use.sum()), "anteil": use.mean(), "kommt": y[use].mean() if use.sum() >= 20 else np.nan, "anteil_aller_echten": y[use].sum() / y.sum()})
    whether = pd.DataFrame(rows)
    whether.to_csv(out / "ob.csv", index=False)
    print("Ob der Schritt in der Woche kommt\n" + whether.round(3).to_string(index=False))

    # 2. Wann er beginnt
    start, start_train = first_starts(test, sessions), first_starts(train, sessions)
    key = lambda f: f["letztes"] + "|" + np.digitize(f["wartet_tage"], WAIT).astype(str)
    start["gruppe"], start_train["gruppe"] = key(test).to_numpy()[start["zeile"]], key(train).to_numpy()[start_train["zeile"]]
    g = d.groupby(["zeile", "activity"])["tage"]
    psp = pd.DataFrame({"psp": g.median(), "unten": g.quantile(0.1), "oben": g.quantile(0.9), "anzahl": g.size()}).reset_index()
    table = start_train.groupby(["activity", "gruppe"])["tage"].agg(tabelle="median", n="size", tu=lambda v: v.quantile(0.1), to=lambda v: v.quantile(0.9)).reset_index()
    x = start.merge(psp, on=["zeile", "activity"]).merge(table, on=["activity", "gruppe"], how="left")
    x["tabelle"] = x["tabelle"].where(x["n"] >= 20, x["activity"].map(start_train.groupby("activity")["tage"].median()))
    x = x[x["anzahl"] >= 10].copy()
    x["breite"] = x["oben"] - x["unten"]
    x["letztes"] = test["letztes"].to_numpy()[x["zeile"]]
    x["e_psp"], x["e_tabelle"] = (x["psp"] - x["tage"]).abs(), (x["tabelle"] - x["tage"]).abs()
    x["fall"], x["drin"] = test["fall"].to_numpy()[x["zeile"]], x["tage"].between(x["unten"], x["oben"])
    to_day = lambda line, days: pd.to_datetime(test["jetzt"].to_numpy()[line] + np.asarray(days) * 86400, unit="s", utc=True).tz_convert("Europe/Amsterdam").date
    x["tag"] = to_day(x["zeile"], x["psp"]) == to_day(x["zeile"], x["tage"])
    x["tag_tabelle"] = to_day(x["zeile"], x["tabelle"]) == to_day(x["zeile"], x["tage"])
    measures = dict(beginne=("tage", "size"), breite=("breite", "median"), fehler_psp=("e_psp", "mean"), fehler_tabelle=("e_tabelle", "mean"), unter_1_tag=("e_psp", lambda v: (v < 1).mean()),
                    unter_1_tag_tabelle=("e_tabelle", lambda v: (v < 1).mean()), richtiger_tag=("tag", "mean"), richtiger_tag_tabelle=("tag_tabelle", "mean"), unter_4h=("e_psp", lambda v: (v < 4 / 24).mean()), in_spanne=("drin", "mean"))
    x["breite_klasse"] = pd.cut(x["breite"], WIDTH, right=False)
    by_width = x.groupby("breite_klasse", observed=True).agg(**measures)
    by_step = x.groupby(["activity", "breite_klasse"], observed=True).agg(**measures).query("beginne >= 50")
    by_last = x.groupby(["letztes", "activity"]).agg(**measures).query("beginne >= 100").sort_values("breite")
    by_width.to_csv(out / "wann_nach_breite.csv"), by_step.to_csv(out / "wann_nach_schritt.csv"), by_last.to_csv(out / "wann_nach_zustand.csv")
    print(f"\nWann, nach Breite der PSP-Spanne ({len(x):,} Beginne); Rangkorrelation Breite/Fehler {x['breite'].corr(x['e_psp'], method='spearman'):.2f}\n" + by_width.round(2).to_string())
    print("\nje Schritt\n" + by_step.round(2).to_string())
    print("\nnach letztem Event am Sonntag\n" + by_last.round(2).to_string())

    # Stärkerer Vergleich: Boosting auf den absoluten Fehler (Median), je Schritt, gleiche Wochen und Zustände, nur Trainingsfälle
    from sklearn.ensemble import HistGradientBoostingRegressor
    xt, xs = week.features(train, train), week.features(train, test)
    x["boosting"] = np.nan
    for a in activities:
        t = start_train[start_train["activity"] == a]
        use = x["activity"] == a
        if len(t) >= 500 and use.any():
            model = HistGradientBoostingRegressor(loss="absolute_error", max_iter=300, learning_rate=0.05, min_samples_leaf=50, early_stopping=True, random_state=0)
            x.loc[use, "boosting"] = model.fit(np.asarray(xt)[t["zeile"]], t["tage"]).predict(np.asarray(xs)[x.loc[use, "zeile"]])
    b = x[x["boosting"].notna()].copy()
    b["e_boosting"], b["tag_boosting"] = (b["boosting"] - b["tage"]).abs(), to_day(b["zeile"], b["boosting"]) == to_day(b["zeile"], b["tage"])
    rng, rows = np.random.default_rng(0), []
    for a in [*activities, "alle"]:
        for name, low, high in (("unter 2 Tage", 0, 2), ("2-4 Tage", 2, 4), ("über 4 Tage", 4, 29), ("alle", 0, 29)):
            g = b[(b["breite"] >= low) & (b["breite"] < high) & (b["activity"].eq(a) | (a == "alle"))]
            if len(g) < 80:
                continue
            row = {"schritt": a, "spanne": name, "beginne": len(g), "fehler_psp": g["e_psp"].mean(), "fehler_boosting": g["e_boosting"].mean(), "tag_psp": g["tag"].mean(), "tag_tabelle": g["tag_tabelle"].mean(), "tag_boosting": g["tag_boosting"].mean()}
            for label, gain in (("fehler", g["e_boosting"] - g["e_psp"]), ("tag", g["tag"].astype(float) - g["tag_boosting"].astype(float))):
                c = gain.groupby(g["fall"]).agg(["sum", "size"]).to_numpy()
                boot = [(v := c[rng.integers(0, len(c), len(c))].sum(0))[0] / v[1] for _ in range(1000)]
                row |= {f"{label}_vorteil": gain.mean(), f"{label}_unten": np.quantile(boot, 0.025), f"{label}_oben": np.quantile(boot, 0.975)}
            rows.append(row)
    versus = pd.DataFrame(rows)
    versus.to_csv(out / "gegen_boosting.csv", index=False)
    print("\nPSP gegen Boosting nach Spanne des PSP (Vorteil > 0: PSP besser, 95 % Bootstrap über Fälle)\n" + versus.round(2).to_string(index=False))

    # 3. Beides zusammen: sicher, dass er kommt, und enge Spanne; hier auch die, die nicht kamen
    both = psp.copy()
    both["p"] = p.stack().reindex(pd.MultiIndex.from_frame(both[["zeile", "activity"]])).to_numpy()
    for limit in (0.5, 0.8, 0.9):
        for width in (2, 4, 29):
            c = both[(both["p"] >= limit) & (both["oben"] - both["unten"] < width)].merge(start[["zeile", "activity", "tage"]], on=["zeile", "activity"], how="left")
            day = np.array([t == t and v == w for t, v, w in zip(c["tage"], to_day(c["zeile"], c["psp"]), to_day(c["zeile"], c["tage"].fillna(0)))])
            print(f"ab {limit:.0%}, Spanne < {width} Tage: {len(c):,} Vorhersagen, {(c['tage'] < 7).mean():.1%} kommen in der Woche, {day.mean():.1%} am genannten Tag, {(c['tage'] < 7).sum() / real.to_numpy().sum():.1%} aller eintretenden")
    both = both[(both["p"] >= 0.9) & (both["oben"] - both["unten"] < 2)].merge(start[["zeile", "activity", "tage"]], on=["zeile", "activity"], how="left")
    hit = (both["psp"] - both["tage"]).abs()
    same = np.array([t == t and a == b for t, a, b in zip(both["tage"], to_day(both["zeile"], both["psp"]), to_day(both["zeile"], both["tage"].fillna(0)))])
    both = both.assign(kommt=both["tage"] < 7, unter_1_tag=hit < 1, richtiger_tag=same)
    total = both.groupby("activity").agg(vorhersagen=("p", "size"), kommt=("kommt", "mean"), unter_1_tag=("unter_1_tag", "mean"), richtiger_tag=("richtiger_tag", "mean"))
    total.loc["alle"] = [len(both), both["kommt"].mean(), both["unter_1_tag"].mean(), both["richtiger_tag"].mean()]
    total["je_woche_in_testfaellen"] = total["vorhersagen"] / test["jetzt"].nunique()
    total["anteil_aller_starts_der_woche"] = [(both.loc[both["activity"].eq(a) | (a == "alle"), "kommt"].sum()) / (real[a].sum() if a != "alle" else real.to_numpy().sum()) for a in total.index]
    total.to_csv(out / "sicher_ob_und_wann.csv")
    print("\nMindestens 90 % der Suffixe in der Woche und Spanne unter 2 Tagen\n" + total.round(3).to_string())


if __name__ == "__main__":
    main()
