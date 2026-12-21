"""
Sagen die älteren PSP-Varianten mit Zeitklassen die Starts der W_-Schritte besser voraus als das jetzige PSP (ZZ-TF1, Epoche 25)?

Alle auf demselben echten Log und ohne dieselben 6.301 Testfälle trainiert (November), je 15 bzw. 26 Epochen:
- klassen, klassen_tf1: der Decoder zieht Event und Klasse des Abstands (0 s, < 10 min, < 4 h, < 1 Tag, < 3, < 7, < 14, < 30, >= 30 Tage) getrennt
- token, token_tf1: Event und Klasse als ein Token; tf1: im Training immer die echten vorigen Events
46 Sonntage, Testfälle, 100 Suffixe, 30 Tage, gleiche Regeln wie check_month_forecast.py. Verglichen wird der nächste Beginn je Schritt in 28 Tagen
(nur Beginne, zu denen alle Modelle mindestens 10 passende Suffixe haben), dazu ob der Schritt in der Woche kommt und die Summe je Kalendertag.

Aufruf aus multi-instance/ (zieht zuerst, braucht dafür die GPU, je Modell einige Minuten):
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_time_models.py --out results/zeitmodelle
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_psp_value import CLOSED, WAIT
from check_week_forecast import CASE

MODELS = week.FOLDER.parents[1] / "models"
PATHS = {"klassen": MODELS / "psp_model_durchlaufzeit_real_alle_s60_klassen.pkl", "klassen_tf1": MODELS / "psp_model_durchlaufzeit_real_alle_s60_klassen_tf1_option_encoder.pkl",
         "token": MODELS / "psp_model_durchlaufzeit_real_alle_s60_token_oe.pkl",
         "token_tf1": week.FOLDER.parents[1] / "scripts/results_100k/modellvergleich_20261116/oe_tf1_schnappschuss/psp_oe_tf1_letzte.pkl"}
NOW = "jetziges PSP"
DAY = 86400.0


def local(seconds):
    return pd.DatetimeIndex(pd.to_datetime(np.asarray(seconds, dtype=float), unit="s", utc=True)).tz_convert("Europe/Amsterdam").tz_localize(None)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    now = test["jetzt"].to_numpy()

    week.WEEK = 30 * DAY  # Zeitraum für draw()
    drawn = {NOW: pd.read_pickle(out.parent / "monat/ziehungen.pkl")}
    for name, path in PATHS.items():
        file = out / f"ziehungen_{name}.pkl"
        if file.exists():
            drawn[name] = pd.read_pickle(file)
            continue
        from time_class_sampler import TimeClassSampler

        def make(config, path=path):
            sampler = TimeClassSampler(config, path)
            if not set(test["fall"]) <= {str(c) for c in sampler.model.test_cases}:
                raise ValueError(f"{path} hat Testfälle im Training gesehen")
            return sampler
        print(f"{name} zieht", flush=True)
        drawn[name] = week.draw(log[log[CASE].isin(unseen)], test, activities, file, make=make, seen_ok=True)
    for name, d in drawn.items():
        if len(d["suffixe"]) != len(test) or d["activities"] != activities:
            raise ValueError(f"{name}: Ziehungen passen nicht zu den Fallwochen")

    # Nächster Beginn in 28 Tagen, tatsächlich und aus den Trainingsfällen
    from check_start_error import first_starts
    real, real_train = first_starts(test, sessions), first_starts(train, sessions)
    key = lambda f: f["letztes"] + "|" + np.digitize(f["wartet_tage"], WAIT).astype(str)
    real["gruppe"], real_train["gruppe"] = key(test).to_numpy()[real["zeile"]], key(train).to_numpy()[real_train["zeile"]]
    table = real_train.groupby(["activity", "gruppe"])["tage"].agg(tabelle="median", n="size").reset_index()
    x = real.merge(table, on=["activity", "gruppe"], how="left")
    x["tabelle"] = x["tabelle"].where(x["n"] >= 20, x["activity"].map(real_train.groupby("activity")["tage"].median()))
    from sklearn.ensemble import HistGradientBoostingRegressor
    a_train, a_test = week.features(train, train), week.features(train, test)
    x["boosting"] = x["tabelle"]
    for a in activities:
        t, use = real_train[real_train["activity"] == a], x["activity"] == a
        if len(t) >= 500 and use.any():
            model = HistGradientBoostingRegressor(loss="absolute_error", max_iter=300, learning_rate=0.05, min_samples_leaf=50, early_stopping=True, random_state=0)
            x.loc[use, "boosting"] = model.fit(np.asarray(a_train)[t["zeile"]], t["tage"]).predict(np.asarray(a_test)[x.loc[use, "zeile"]])

    s = sessions[~sessions["case"].isin(unseen)]
    hours = lambda t: (v := local(t)).weekday * 24 + v.hour
    closed = np.bincount(hours(s["start"]), minlength=168) / len(s) < CLOSED
    inside = sessions[sessions["case"].isin(set(test["fall"]))]
    real_all = test[["fall", "jetzt"]].reset_index(names="zeile").merge(inside[["case", "activity", "start"]], left_on="fall", right_on="case")
    real_all = real_all[(real_all["start"] >= real_all["jetzt"]) & (real_all["start"] < real_all["jetzt"] + 7 * DAY)]
    day_of = lambda t, line: ((local(t).normalize() - local(now[line]).normalize()).days).to_numpy()
    week_number = {v: k for k, v in enumerate(sorted(set(now)))}
    place = np.array([week_number[v] for v in now])

    def by_day(line, activity, t, weight=None):
        grid = np.zeros((len(week_number), len(activities), 7))
        np.add.at(grid, (place[line], activity, np.clip(day_of(t, line), 0, 6)), 1.0 if weight is None else weight)
        return grid

    number = {a: k for k, a in enumerate(activities)}
    real_day = by_day(real_all["zeile"].to_numpy(), real_all["activity"].map(number).to_numpy(), real_all["start"])
    comes = np.stack([test[f"ist_{a}"].to_numpy() > 0 for a in activities], axis=1)
    overall, probability, day_grid = {}, {}, {}
    for name, d in drawn.items():
        size, v = np.maximum(d["suffixe"], 1), d["starts"]
        v = v.assign(tage=(v["start"] - now[v["zeile"]]) / DAY)
        v = v[v["tage"] < 28]
        w = v[v["tage"] < 7]
        p = np.zeros((len(test), len(activities)))
        np.add.at(p, (w.drop_duplicates(["zeile", "schritt", "suffix"])["zeile"], w.drop_duplicates(["zeile", "schritt", "suffix"])["schritt"]), 1)
        probability[name] = p / size[:, None]
        day_grid[name] = by_day(w["zeile"].to_numpy(), w["schritt"].to_numpy(), w["start"], 1 / size[w["zeile"]])
        overall[name] = {"ohne_suffix": int((d["suffixe"] == 0).sum()), "zu": closed[hours(v["start"])].mean(), "starts_woche": day_grid[name].sum() / len(week_number)}
        f = v.groupby(["zeile", "schritt", "suffix"], as_index=False)["tage"].min()
        f["activity"] = np.array(activities)[f["schritt"]]
        g = f.groupby(["zeile", "activity"])["tage"]
        part = pd.DataFrame({name: g.median(), f"{name}_u": g.quantile(0.1), f"{name}_o": g.quantile(0.9), f"{name}_n": g.size()}).reset_index()
        x = x.merge(part, on=["zeile", "activity"], how="left")
    before = len(x)
    x = x[np.all([x[f"{name}_n"] >= 10 for name in drawn], axis=0)].copy()
    x["fall"] = test["fall"].to_numpy()[x["zeile"]]
    print(f"{before:,} Beginne, verglichen {len(x):,}; tatsächliche Starts in geschlossenen Stunden {closed[hours(real_all['start'])].mean():.4f}, je Woche {len(real_all) / len(week_number):.0f}")

    stamp = lambda days: local(now[x["zeile"]] + np.asarray(days) * DAY)
    true_day, true_week = stamp(x["tage"]).date, x["tage"] // 7
    methods = [*drawn, "tabelle", "boosting"]
    good = {m: pd.DataFrame({"fehler": (x[m] - x["tage"]).abs(), "tag": stamp(x[m]).date == true_day, "unter_4h": (x[m] - x["tage"]).abs() < 4 / 24, "woche": x[m] // 7 == true_week}, index=x.index) for m in methods}
    rows = []
    for a in [*activities, "alle W_-Schritte"]:
        use = (x["activity"] == a) if a in activities else pd.Series(True, index=x.index)
        k = [number[a]] if a in activities else list(range(len(activities)))
        if use.sum() < 300:
            continue
        for m in methods:
            row = {"schritt": a, "modell": m, "beginne": int(use.sum()), **good[m][use].mean().to_dict()}
            if m in drawn:
                row |= {"in_spanne": x["tage"].between(x[f"{m}_u"], x[f"{m}_o"])[use].mean(), "spanne": (x[f"{m}_o"] - x[f"{m}_u"])[use].median(),
                        "auc_woche": week.auc(comes[:, k].ravel(), probability[m][:, k].ravel()),
                        "menge_woche": day_grid[m][:, k].sum() / real_day[:, k].sum(), "abweichung_je_tag": np.abs(day_grid[m][:, k].sum(1) - real_day[:, k].sum(1)).sum() / real_day[:, k].sum()}
            rows.append(row)
    result = pd.DataFrame(rows)
    result.to_csv(out / "vergleich.csv", index=False)
    pd.DataFrame(overall).T.to_csv(out / "gesamt.csv")
    pd.concat([pd.DataFrame(real_day.sum((0, 1)), columns=["tatsaechlich"]), pd.DataFrame({m: g.sum((0, 1)) for m, g in day_grid.items()})], axis=1).set_axis(week.DAYS).to_csv(out / "je_wochentag.csv")
    call = number["W_Call after offers"]
    print("Call after offers je Wochentag, Summe über alle Sonntage, Testfälle\n" + pd.DataFrame({"tatsächlich": real_day[:, call].sum(0), **{m: g[:, call].sum(0) for m, g in day_grid.items()}}, index=week.DAYS).round(0).T.to_string())
    print("Alle W_ je Wochentag\n" + pd.DataFrame({"tatsächlich": real_day.sum((0, 1)), **{m: g.sum((0, 1)) for m, g in day_grid.items()}}, index=week.DAYS).round(0).T.to_string())
    with pd.option_context("display.width", 220, "display.max_columns", 30):
        print(pd.DataFrame(overall).T.round(3).to_string())
        print(result.round(3).to_string(index=False))

    rng, paired = np.random.default_rng(0), []
    for m in methods[1:]:
        for what in ("fehler", "tag", "woche"):
            gain = good[m][what].astype(float) - good[NOW][what].astype(float)
            c = gain.groupby(x["fall"]).agg(["sum", "size"]).to_numpy()
            boot = [(v := c[rng.integers(0, len(c), len(c))].sum(0))[0] / v[1] for _ in range(1000)]
            paired.append({"modell": m, "groesse": what, "minus_jetziges": gain.mean(), "unten": np.quantile(boot, 0.025), "oben": np.quantile(boot, 0.975)})
    paired = pd.DataFrame(paired)
    paired.to_csv(out / "gepaart.csv", index=False)
    print(paired.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
