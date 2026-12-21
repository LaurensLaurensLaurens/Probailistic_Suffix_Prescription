"""
Bringt das PSP irgendwo einen Vorteil bei der Frage, wann W_-Schritte auftreten? Vergleich mit Verfahren ohne PSP über alle Zeitraster.

Echtes Log, 46 Sonntage, offene Testfälle, 28 Tage voraus (Ziehungen aus check_month_forecast.py). Zeitraster 1, 2, 4, 7 Stunden, Tag, Woche, 4 Wochen.
Verfahren ohne PSP, alle nur aus Trainingsfällen:
- üblich: Durchschnitt je offenem Fall und Stunde
- Tabelle: dasselbe je letztem Event und bisheriger Wartezeit (Nachschlagetabelle)
- Boosting: Starts je Fall und Tag aus letztem Event, Wartezeit, Alter, Zählern, Antrag; Uhrzeit wie üblich. Ohne Monat: Den
  Andrang in genau diesen Wochen würde es sonst aus den Trainingsfällen derselben Wochen kennen
Mit PSP:
- PSP roh: Suffixe gezählt
- PSP-Woche: Menge je Woche vom PSP, in der Woche verteilt wie üblich
- PSP-Tag: Starts außerhalb der Arbeitszeit auf die nächste Arbeitsstunde, Menge je Tag vom PSP, Uhrzeit wie üblich

1. Summe über alle offenen Fälle: Summe der Abweichungen / Summe der Starts je Zeitraster.
2. Je Fall: kommt der Schritt an dem Tag / in der Woche / in den 4 Wochen? AUC und log-Verlust.
3. Zusatzwissen: Verbessert das PSP das Boosting, wenn man beide kombiniert (logistisch, fallgetrennt kreuzvalidiert)?

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_psp_value.py --out results/nutzen
"""
import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

import check_month_forecast as month
import check_week_forecast as week

HOURS, DAYS, GRAINS = 672, 28, (1, 2, 4, 7, 24, 168, 672)
WAIT = [0.5, 1, 2, 4, 7, 10, 14, 20, 27, 31]  # Grenzen der bisherigen Wartezeit in Tagen für die Tabelle
PRIOR, CLOSED = 20, 0.001


def hours(seconds, now):
    local, monday = (pd.to_datetime(np.asarray(x, dtype=float), unit="s", utc=True).tz_convert("Europe/Amsterdam").tz_localize(None) for x in (seconds, now))
    return np.floor((local - monday).total_seconds().to_numpy() / 3600).astype(int)


def events(weeks, sessions, activities):
    """Starts der nächsten 28 Tage: Zeile in weeks, Schritt, Stunde."""
    s = weeks[["fall", "jetzt"]].reset_index(names="zeile").merge(sessions[["case", "activity", "start"]], left_on="fall", right_on="case")
    s = s[(s["start"] >= s["jetzt"]) & (s["start"] < s["jetzt"] + 29 * 86400)]
    s["stunde"], s["schritt"] = hours(s["start"], s["jetzt"]), s["activity"].map({a: k for k, a in enumerate(activities)})
    return s.loc[s["stunde"] < HOURS, ["zeile", "schritt", "stunde"]].reset_index(drop=True)


def logloss(p, y):
    p = np.clip(p, 1e-5, 1 - 1e-5)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def stack(first, second, y, groups):
    """log-Verlust je Zeile nur mit first und mit beiden, jeweils logistisch nachkalibriert, Fälle außerhalb der Anpassung."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    logit = lambda p: np.log(np.clip(p, 0.002, 0.998) / (1 - np.clip(p, 0.002, 0.998)))
    x, alone, both = np.c_[logit(first), logit(second)], np.zeros(len(y)), np.zeros(len(y))
    for a, b in GroupKFold(5).split(x, y, groups):
        alone[b] = LogisticRegression(C=1e3).fit(x[a][:, :1], y[a]).predict_proba(x[b][:, :1])[:, 1]
        both[b] = LogisticRegression(C=1e3).fit(x[a], y[a]).predict_proba(x[b])[:, 1]
    return alone, both


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    drawn = pd.read_pickle(out.parent / "monat/ziehungen.pkl")
    if len(drawn["suffixe"]) != len(test) or drawn["activities"] != activities:
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    size = np.maximum(drawn["suffixe"], 1)
    nows = np.sort(test["jetzt"].unique())
    number = {n: i for i, n in enumerate(nows)}
    w_test = test["jetzt"].map(number).to_numpy()
    real, real_train = events(test, sessions, activities), events(train, sessions, activities)

    d = drawn["starts"].copy()
    d["stunde"] = hours(d["start"], test["jetzt"].to_numpy()[d["zeile"]])
    d = d[d["stunde"] < HOURS].reset_index(drop=True)
    share = np.bincount(real_train["stunde"] % 168, minlength=168) / len(real_train)
    closed, target = np.tile(share < CLOSED, 5), np.arange(5 * 168)
    for h in range(len(target) - 2, -1, -1):
        target[h] = target[h + 1] if closed[h] else h
    d["verschoben"] = target[d["stunde"]]

    # Nachschlagetabelle: letztes Event x Wartezeit
    key = lambda f: f["letztes"] + "|" + np.digitize(f["wartet_tage"], WAIT).astype(str)
    names = {v: i for i, v in enumerate(sorted(set(key(train))))}
    g_train, g_test = key(train).map(names).to_numpy(), key(test).map(names).fillna(-1).astype(int).to_numpy()
    n_group = np.bincount(g_train, minlength=len(names))

    grouped = (test["fall"].astype("category").cat.codes).to_numpy()
    rng = np.random.default_rng(0)
    blocks = [np.concatenate([np.arange(b, b + 4) for b in rng.integers(0, len(nows) - 3, 12)]) for _ in range(500)]  # Blöcke aus 4 Wochen
    totals, gaps, cases, extra = [], [], [], []
    for k, a in enumerate(activities):
        r, t, p = real[real["schritt"] == k], real_train[real_train["schritt"] == k], d[d["schritt"] == k]
        if len(r) < 60:
            continue
        begun = time.time()
        # ---------------------------------------------------------------- 1. Summen je Stunde
        y = np.zeros((len(nows), HOURS))
        np.add.at(y, (w_test[r["zeile"]], r["stunde"]), 1)
        usual = np.bincount(t["stunde"], minlength=HOURS) / len(train)
        table = np.zeros((len(names) + 1, HOURS))
        np.add.at(table, (g_train[t["zeile"]], t["stunde"]), 1)
        table[:-1] = (table[:-1] + PRIOR * usual) / (n_group[:, None] + PRIOR)
        table[-1] = usual  # unbekannte Gruppe (Index -1)
        members = np.zeros((len(nows), len(names) + 1))
        np.add.at(members, (w_test, g_test), 1)
        by_week, by_day = usual.reshape(4, 168), usual.reshape(DAYS, 24)
        clock = usual.reshape(4, 7, 24).sum(0)  # Uhrzeit je Wochentag
        clock = np.tile(clock / np.maximum(clock.sum(1, keepdims=True), 1e-12), (4, 1))
        raw, shifted = np.zeros_like(y), np.zeros((len(nows), 5 * 168))
        np.add.at(raw, (w_test[p["zeile"]], p["stunde"]), 1 / size[p["zeile"]])
        np.add.at(shifted, (w_test[p["zeile"]], p["verschoben"]), 1 / size[p["zeile"]])
        # Boosting: Starts je Fall und Tag
        x, z = (week.features(train, f) for f in (train, test))
        def expand(f):
            g = f.loc[f.index.repeat(DAYS)].reset_index(drop=True).astype(np.float32)
            g["tag"] = np.tile(np.arange(DAYS), len(f)).astype(np.float32)
            g["wochentag"] = g["tag"] % 7
            return g
        xd, zd = expand(x), expand(z)
        daily_train, daily = np.zeros((len(train), DAYS)), np.zeros((len(test), DAYS))
        np.add.at(daily_train, (t["zeile"], t["stunde"] // 24), 1)
        np.add.at(daily, (r["zeile"], r["stunde"] // 24), 1)
        settings = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=300, l2_regularization=10.0, early_stopping=True, categorical_features=[0], random_state=0)
        # quadratischer Verlust: trifft die Summen und läuft bei seltenen Schritten nicht davon (Poisson tat das)
        rate = np.maximum(HistGradientBoostingRegressor(**settings).fit(xd, daily_train.reshape(-1)).predict(zd), 0).reshape(len(test), DAYS)
        rate_week = np.zeros((len(nows), DAYS))
        np.add.at(rate_week, w_test, rate)
        spread = lambda amount: (amount[:, :, None] * clock[None]).reshape(len(nows), HOURS)
        forecasts = {"üblich": np.bincount(w_test)[:, None] * usual[None], "Tabelle": members @ table, "Boosting": spread(rate_week), "PSP roh": raw,
                     "PSP-Woche": (raw.reshape(len(nows), 4, 168).sum(2, keepdims=True) * (by_week / np.maximum(by_week.sum(1, keepdims=True), 1e-12))[None]).reshape(y.shape),
                     "PSP-Tag": spread(shifted[:, :HOURS].reshape(len(nows), DAYS, 24).sum(2))}
        for grain in GRAINS:
            fold = lambda v: v.reshape(len(nows), -1, grain).sum(2)
            error = {n: np.abs(fold(f) - fold(y)).sum(1) for n, f in forecasts.items()}
            floor = rng.poisson(fold(forecasts["Tabelle"])[None], (100, len(nows), HOURS // grain))
            totals.append({"schritt": a, "raster_h": grain, **{n: e.sum() / y.sum() for n, e in error.items()}, "zufall": np.abs(floor - fold(forecasts["Tabelle"])).sum() / floor.sum()})
            for mine in ("PSP-Woche", "PSP-Tag"):
                for other in ("üblich", "Tabelle", "Boosting"):
                    g = [(error[mine][b].sum() - error[other][b].sum()) / y[b].sum() for b in blocks]
                    gaps.append({"schritt": a, "raster_h": grain, "psp": mine, "gegen": other, "unterschied": (error[mine].sum() - error[other].sum()) / y.sum(), "unten": np.quantile(g, 0.025), "oben": np.quantile(g, 0.975)})
        # ---------------------------------------------------------------- 2. je Fall
        for name, bins in (("Tag", np.arange(DAYS)), ("Woche", np.arange(DAYS) // 7), ("4 Wochen", np.zeros(DAYS, dtype=int))):
            m = bins.max() + 1
            def any_start(lines, day, n, weight=None):
                q = pd.DataFrame({"zeile": np.asarray(lines), "bin": bins[np.asarray(day)]}).drop_duplicates()
                v = np.zeros((n, m)); v[q["zeile"], q["bin"]] = 1
                return v
            hit, hit_train = any_start(r["zeile"], r["stunde"] // 24, len(test)), any_start(t["zeile"], t["stunde"] // 24, len(train))
            base = hit_train.mean(0)
            look = np.zeros((len(names) + 1, m))
            np.add.at(look, g_train, hit_train)
            look[:-1] = (look[:-1] + PRIOR * base) / (n_group[:, None] + PRIOR)
            look[-1] = base
            q = p[p["verschoben"] < HOURS]
            def psp(hour):
                u = pd.DataFrame({"zeile": q["zeile"], "suffix": q["suffix"], "bin": bins[q[hour] // 24]}).drop_duplicates()
                v = np.zeros((len(test), m)); np.add.at(v, (u["zeile"], u["bin"]), 1)
                return v / size[:, None]
            def widen(f):
                g = f.loc[f.index.repeat(m)].reset_index(drop=True).astype(np.float32)
                g["bin"] = np.tile(np.arange(m), len(f)).astype(np.float32); g["wochentag"] = g["bin"] % 7
                return g
            boost = HistGradientBoostingClassifier(**settings).fit(widen(x), hit_train.reshape(-1)).predict_proba(widen(z))[:, 1].reshape(len(test), m)
            probabilities = {"üblich": np.broadcast_to(base, hit.shape), "Tabelle": look[g_test], "Boosting": boost, "PSP roh": psp("stunde"), "PSP verschoben": psp("verschoben")}
            truth, who = hit.reshape(-1).astype(bool), np.repeat(grouped, m)
            reference = logloss(probabilities["üblich"].reshape(-1), truth).mean()
            cases.append({"schritt": a, "raster": name, "haeufigkeit": truth.mean(), **{f"auc {n}": week.auc(truth, v.reshape(-1)) for n, v in probabilities.items()},
                          **{f"gewinn {n}": 1 - logloss((0.5 + 100 * v.reshape(-1)) / 101 if n.startswith("PSP") else v.reshape(-1), truth).mean() / reference for n, v in probabilities.items() if n != "üblich"}})
            # ------------------------------------------------------------ 3. Zusatzwissen
            for other in ("Tabelle", "Boosting"):
                alone, both = stack(probabilities[other].reshape(-1), probabilities["PSP verschoben"].reshape(-1), truth, who)
                gain = np.bincount(who, logloss(alone, truth) - logloss(both, truth))
                n = np.bincount(who)
                picks = [rng.integers(0, len(n), len(n)) for _ in range(300)]
                boot = [gain[i].sum() / n[i].sum() for i in picks]
                before = logloss(alone, truth).mean()
                extra.append({"schritt": a, "raster": name, "gegen": other, "auc_allein": week.auc(truth, alone), "auc_mit_psp": week.auc(truth, both), "weniger_verlust": gain.sum() / n.sum() / before,
                              "unten": np.quantile(boot, 0.025) / before, "oben": np.quantile(boot, 0.975) / before})
        print(f"{a}: {time.time() - begun:.0f} s", flush=True)
    with pd.option_context("display.width", 240, "display.max_columns", 40, "display.max_rows", 400):
        for name, rows in (("summe", totals), ("summe_unterschied", gaps), ("je_fall", cases), ("zusatzwissen", extra)):
            frame = pd.DataFrame(rows)
            frame.to_csv(out / f"{name}.csv", index=False)
            print(f"\n== {name}\n" + frame.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
