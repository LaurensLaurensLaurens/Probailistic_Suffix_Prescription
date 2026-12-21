"""
Treffen die Vorhersagen die echten Schichten der Mitarbeiter? (Frage des Nutzers, 15.12.2026)

Schichten aus dem Log (check_shift_length.py, results/schichten): Vormittag 7-13, Nachmittag 13-17, Abend 17-21:30 Uhr Ortszeit; „ganzer Tag“ = Vormittag + Nachmittag,
„Nachmittag bis Abend“ = Nachmittag + Abend. Dazu je Tag die Nacht (21:30-7 Uhr). 7 Tage x 4 = 28 Felder je Woche. Grenzen aus den Medianen: Vormittagsschichten
enden 12:42, Nachmittagsschichten beginnen 12:59 und enden 16:41, Abendschichten beginnen 17:17 und enden 20:46; 90 % aller Schichten beginnen nach 7:50.
Gleiche 46 Sonntage, Testfälle und 100 Suffixe wie check_calendar_psp.py, Woche Montag 0 Uhr bis Sonntag 24 Uhr.

Verglichen: PSP bisher (ZZ-TF1 ep25), PSP mit Kalender-Zeit ep1 und ep3, einfaches Ziehmodell mit Uhrzeit und echten Abständen (check_clock_input.py),
übliches Profil (Wahrscheinlichkeit nach letztem Event x übliche Verteilung über die Felder) und Boosting je Feld (ohne Monat, wie check_week_forecast.py).

Aufruf aus multi-instance/ (ohne GPU, etwa 15 Minuten):
    CUDA_VISIBLE_DEVICES="" ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_real_shifts.py --out results/echte_schichten
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_clock_input import Walker
from check_week_forecast import CASE

PARTS = ["Vormittag", "Nachmittag", "Abend", "Nacht"]
EDGES = [6.0, 10.0, 14.5]  # Stunden nach 7 Uhr: 13, 17 und 21:30 Uhr
FIELDS = 28
COARSE = np.array([0, 0, 1, 2])  # Tagschicht (7-17) | Abend | Nacht
FREE = np.array([day == 6 or part == 3 for day in range(7) for part in range(4)])  # Felder ohne Schichten: Nacht und Sonntag
ALL = "alle W_-Schritte"
MAIN = ["W_Call after offers", "W_Complete application", "W_Call incomplete files", "W_Validate application"]
GROUPS = {"Vormittag Mo-Sa": ~FREE & (np.arange(FIELDS) % 4 == 0), "Nachmittag Mo-Sa": ~FREE & (np.arange(FIELDS) % 4 == 1),
          "Abend Mo-Sa": ~FREE & (np.arange(FIELDS) % 4 == 2), "Sonntag 7-21:30": (np.arange(FIELDS) // 4 == 6) & (np.arange(FIELDS) % 4 < 3), "Nacht": np.arange(FIELDS) % 4 == 3}


def fields(seconds, now):
    """Feld 0..27 = Tag * 4 + Teil; der Tag beginnt um 7 Uhr Ortszeit, Montag 0-7 Uhr zählt zur Nacht von Sonntag. Sommerzeit berücksichtigt."""
    local = pd.to_datetime(np.asarray(seconds, dtype=float), unit="s", utc=True).tz_convert("Europe/Amsterdam").tz_localize(None)
    monday = pd.to_datetime(np.asarray(now, dtype=float), unit="s", utc=True).tz_convert("Europe/Amsterdam").tz_localize(None)
    h = (local - monday).total_seconds().to_numpy() / 3600 - 7
    return (np.floor(h / 24).astype(int) % 7) * 4 + np.searchsorted(EDGES, h % 24, side="right")


week.shifts, week.SHIFTS = fields, FIELDS  # actual_shifts und forecast_shifts arbeiten damit auf den 28 Feldern


def boosting(train, test, hit):
    """Wie week.shift_boosting, aber mit Tag und Teil des Tages der 28 Felder."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    used = np.flatnonzero(hit.sum(0) >= 30)
    x, z = week.features(train, train), week.features(train, test)

    def expand(f):
        g = f.loc[f.index.repeat(len(used))].reset_index(drop=True).astype(np.float32)
        g.insert(1, "feld", np.tile(used, len(f)).astype(np.float32))
        g["tag"], g["teil"] = g["feld"] // 4, g["feld"] % 4
        return g
    model = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, max_leaf_nodes=63, min_samples_leaf=100, categorical_features=[0], random_state=0)
    model.fit(expand(x), hit[:, used].reshape(-1))
    p = np.zeros((len(test), FIELDS))
    p[:, used] = model.predict_proba(expand(z))[:, 1].reshape(len(test), -1)
    return p


def occurs(y, train, test):
    """Wahrscheinlichkeit, dass der Schritt in der Woche vorkommt, nach letztem Event (geschrumpft zum Mittel)."""
    rate = pd.Series(y).groupby(train["letztes"].to_numpy()).agg(["sum", "size"])
    return test["letztes"].map((rate["sum"] + 10 * y.mean()) / (rate["size"] + 10)).fillna(y.mean()).to_numpy()


def counts(weeks, sessions, number, place, n):
    """Zahl der echten Starts je Sonntag, Schritt und Feld."""
    s = weeks[["fall", "jetzt"]].reset_index(names="zeile").merge(sessions[["case", "activity", "start"]], left_on="fall", right_on="case")
    s = s[(s["start"] >= s["jetzt"]) & (s["start"] < s["jetzt"] + week.WEEK)]
    grid = np.zeros((n, len(number), FIELDS))
    np.add.at(grid, (place[s["zeile"].to_numpy()], s["activity"].map(number).to_numpy(), fields(s["start"], s["jetzt"])), 1)
    return grid


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    number, now = {a: k for k, a in enumerate(activities)}, test["jetzt"].to_numpy()
    inweek = lambda d: {**d, "starts": d["starts"][(d["starts"]["start"] >= now[d["starts"]["zeile"]]) & (d["starts"]["start"] - now[d["starts"]["zeile"]] < week.WEEK)]}
    results = out.parent
    drawn = {"PSP bisher": inweek(pd.read_pickle(results / "monat/ziehungen.pkl"))}
    for k in (1, 3):
        drawn[f"PSP Kalender ep{k}"] = inweek(pd.read_pickle(results / f"kalender/ziehungen_ep{k}.pkl"))
    for name, d in drawn.items():
        if len(d["suffixe"]) != len(test) or d["activities"] != activities:
            raise ValueError(f"{name}: Ziehungen passen nicht zu den Fallwochen")
    drawn["einfaches Modell"] = inweek(Walker(log[~log[CASE].isin(unseen)], True, False).draw(test, number, np.random.default_rng(0)))
    print(f"{len(test):,} Testfallwochen, {len(train):,} Trainingsfallwochen; Starts je Modell", {n: len(d["starts"]) for n, d in drawn.items()}, flush=True)

    # Welches Feld? Treffer je Fallwoche, in der der Schritt vorkommt
    together = {n: {**d, "starts": d["starts"].assign(schritt=0)} for n, d in drawn.items()}
    first_full = {n: week.forecast_shifts(test, d, activities)[1] for n, d in drawn.items()}
    first_all = {n: week.forecast_shifts(test, d, [ALL])[1] for n, d in together.items()}
    rows, single = [], {}
    for target in [ALL, *MAIN]:
        acts, k, s = ([ALL], 0, sessions.assign(activity=ALL)) if target == ALL else (activities, number[target], sessions)
        hit, first = (x[:, k] for x in week.actual_shifts(test, s, acts))
        hit_train = week.actual_shifts(train, s, acts)[0][:, k]
        happens = first >= 0
        orders = {n: (first_all if target == ALL else first_full)[n][:, k] for n in drawn}
        profile = hit_train.sum(0) / hit_train.any(1).sum()
        orders["übliches Profil"] = occurs(hit_train.any(1), train, test)[:, None] * profile[None]
        orders["Boosting"] = boosting(train, test, hit_train)
        for name, order in orders.items():
            best, named = order.argmax(1), order.max(1) > 0
            right = hit[np.arange(len(hit)), best] & named
            rows.append({"schritt": target, "modell": name, "fallwochen": int(happens.sum()), "richtiges_feld": right[happens].mean(),
                         "richtiger_tag": ((best // 4 == first // 4) & named)[happens].mean(), "richtige_tageszeit": ((best % 4 == first % 4) & named)[happens].mean(),
                         "richtige_tagschicht": ((best // 4 == first // 4) & (COARSE[best % 4] == COARSE[first % 4]) & named)[happens].mean(),
                         "feld_ohne_schicht": (FREE[best] & named)[happens].mean(), "echt_ohne_schicht": FREE[np.maximum(first, 0)][happens].mean()})
            if target == ALL:
                single[name] = right[happens].astype(float)
        print(target, "fertig", flush=True)
    table = pd.DataFrame(rows)
    table.to_csv(out / "treffer.csv", index=False)

    # gepaart, nur alle W_-Schritte zusammen, Bootstrap über Fälle
    hit, first = week.actual_shifts(test, sessions.assign(activity=ALL), [ALL])
    cases, rng, paired = test["fall"].to_numpy()[first[:, 0] >= 0], np.random.default_rng(0), []
    for a, b in (("PSP Kalender ep1", "PSP bisher"), ("PSP Kalender ep1", "Boosting"), ("PSP Kalender ep1", "übliches Profil"), ("PSP Kalender ep1", "einfaches Modell")):
        c = pd.Series(single[a] - single[b]).groupby(cases).agg(["sum", "size"]).to_numpy()
        boot = [(v := c[rng.integers(0, len(c), len(c))].sum(0))[0] / v[1] for _ in range(1000)]
        paired.append({"vergleich": f"{a} minus {b}", "richtiges_feld": (single[a] - single[b]).mean(), "unten": np.quantile(boot, 0.025), "oben": np.quantile(boot, 0.975)})
    paired = pd.DataFrame(paired)
    paired.to_csv(out / "gepaart.csv", index=False)

    # Wie viele Starts je Feld? Summe über alle offenen Testfälle je Sonntag
    nows = np.array(sorted(set(now)))
    place = np.searchsorted(nows, now)
    real = counts(test, sessions, number, place, len(nows))
    train_place = np.zeros(len(train), dtype=int)
    usual = (test.groupby("jetzt").size().reindex(nows).to_numpy()[:, None, None] * counts(train, sessions, number, train_place, 1)[0][None] / len(train))
    grids = {}
    for name, d in drawn.items():
        st, m = d["starts"], np.maximum(d["suffixe"], 1)
        grids[name] = np.zeros_like(real)
        np.add.at(grids[name], (place[st["zeile"].to_numpy()], st["schritt"].to_numpy(), fields(st["start"], now[st["zeile"]])), 1 / m[st["zeile"].to_numpy()])
    grids["übliches Profil"] = usual
    amounts, shares = [], []
    for target in [ALL, *MAIN]:
        pick = (lambda g: g.sum(1)) if target == ALL else (lambda g, k=number[target]: g[:, k])
        y = pick(real)
        for name, g in grids.items():
            p = pick(g)
            amounts.append({"schritt": target, "modell": name, "ist_je_woche": y.sum() / len(nows), "vorhersage_je_woche": p.sum() / len(nows),
                            "abweichung_feld": np.abs(p - y).sum() / y.sum(), "abweichung_feld_mit_schicht": np.abs(p - y)[:, ~FREE].sum() / y[:, ~FREE].sum()})
        chance = np.random.default_rng(0).poisson(pick(usual)[None], (200,) + y.shape)
        amounts.append({"schritt": target, "modell": "reiner Zufall (Poisson)", "abweichung_feld": np.abs(chance - pick(usual)[None]).sum() / chance.sum(),
                        "abweichung_feld_mit_schicht": np.abs(chance - pick(usual)[None])[..., ~FREE].sum() / chance[..., ~FREE].sum()})
        if target == ALL:
            for name, g in {"wirklich": real, **grids}.items():
                total = pick(g).sum(0)
                shares.append({"modell": name, **{group: total[mask].sum() / total.sum() for group, mask in GROUPS.items()}})
    amounts, shares = pd.DataFrame(amounts), pd.DataFrame(shares)
    amounts.to_csv(out / "mengen.csv", index=False)
    shares.to_csv(out / "anteile.csv", index=False)
    mean_week = pd.DataFrame({"feld": [f"{week.DAYS[f // 4]} {PARTS[f % 4]}" for f in range(FIELDS)], "wirklich": real.sum(1).mean(0),
                              **{n: g.sum(1).mean(0) for n, g in grids.items()}})
    mean_week.to_csv(out / "mittlere_woche.csv", index=False)
    with pd.option_context("display.width", 230, "display.max_columns", 40, "display.max_rows", 200):
        print("ERGEBNIS\nTreffer\n" + table.round(3).to_string(index=False))
        print("\nGepaart, alle W_-Schritte\n" + paired.round(3).to_string(index=False))
        print("\nMenge je Feld\n" + amounts.round(3).to_string(index=False))
        print("\nAnteil der Starts, alle W_-Schritte\n" + shares.round(3).to_string(index=False))
        print("\nMittlere Woche, alle W_-Schritte\n" + mean_week.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
