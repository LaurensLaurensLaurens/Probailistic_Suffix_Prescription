"""
Wie breit muss ein Zeitfenster sein, damit 90 % der Schritte, die das PSP für die nächste Woche voraussagt, wirklich darin beginnen?

Vorausgesagt ist ein Schritt, wenn er in mindestens der Hälfte der Suffixe in der Woche beginnt (check_week_forecast.py, dieselben Ziehungen).
Das Fenster ist zusammenhängend, n Schichten zu 4 Stunden breit und für alle Fälle gleich breit. Es liegt je Fall dort, wo die Vorhersage die
meisten ersten Starts erwartet. Getroffen: Der Schritt beginnt mindestens einmal darin. Vorhersagen für die Lage des Fensters:
PSP roh, PSP-Tag mit üblicher Uhrzeit (check_shift_move.py), nur übliches Profil (für alle Fälle dasselbe Fenster), Boosting.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_window_width.py --out results/woche
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_shift_move import GRENZE, move, probabilities
from check_week_forecast import SHIFT, SHIFTS

GOAL = 0.9


def inside(order, y):
    """Je Fall und Breite 1..42 Schichten: Beginnt der Schritt im wahrscheinlichsten Fenster? Ohne Vorhersage liegt es am Wochenanfang."""
    mass, real = (np.concatenate([np.zeros((len(y), 1)), np.cumsum(v, axis=1)], axis=1) for v in (order, y))
    out = np.zeros((len(y), SHIFTS), dtype=bool)
    for n in range(1, SHIFTS + 1):
        begin = np.round(mass[:, n:] - mass[:, :-n], 9).argmax(1)
        line = np.arange(len(y))
        out[:, n - 1] = real[line, begin + n] - real[line, begin] > 0
    return out


def width(hits, goal=GOAL):
    """Kleinste Breite in Schichten, ab der die Quote nicht mehr unter das Ziel fällt; nan, wenn auch die ganze Woche nicht reicht."""
    enough = np.flatnonzero(hits.mean(0) < goal)
    n = enough[-1] + 2 if len(enough) else 1
    return n if n <= SHIFTS else np.nan


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    drawn, stored = pd.read_pickle(out / "ziehungen.pkl"), pd.read_pickle(out / "fallwochen.pkl")
    if not (stored["fall"].equals(test["fall"]) and stored["jetzt"].equals(test["jetzt"]) and drawn["activities"] == activities):
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    hit, _ = week.actual_shifts(test, sessions, activities)
    hit_train, first_train = week.actual_shifts(train, sessions, activities)
    total = hit_train.sum((0, 1))
    closed = total / total.sum() < GRENZE

    d = drawn["starts"].sort_values(["zeile", "suffix", "start"], kind="stable").reset_index(drop=True)
    now = test["jetzt"].to_numpy()[d["zeile"]]
    d["schicht"] = np.where(d["start"].to_numpy() < now + 5 * 3600, 0, week.shifts(d["start"], now))  # Montag 0-5 Uhr zur ersten Schicht
    d["verschoben"] = move(None, closed)[d["schicht"]]
    sizes, early = np.maximum(drawn["suffixe"], 1), (test["jetzt"] < test["jetzt"].median()).to_numpy()

    rows, curves, strict = [], [], []
    for k, a in enumerate(activities):
        y, p = hit[:, k], stored[f"psp_{a}"].to_numpy()
        if y.any(1).sum() < 1000:
            continue
        said, comes = p >= 0.5, y.any(1)
        profile = np.bincount(first_train[:, k][first_train[:, k] >= 0], minlength=SHIFTS) / (first_train[:, k] >= 0).sum()
        day = profile.reshape(7, 6) / np.maximum(profile.reshape(7, 6).sum(1, keepdims=True), 1e-9)
        moved = probabilities(d, "verschoben", len(test), k, sizes)[1]
        placements = {"PSP roh": probabilities(d, "schicht", len(test), k, sizes)[1],
                      "PSP-Tag, übliche Uhrzeit": (moved.reshape(-1, 7, 6).sum(2, keepdims=True) * day[None]).reshape(-1, SHIFTS),
                      "nur Profil": np.broadcast_to(profile, y.shape), "Boosting": week.shift_boosting(train, test, hit_train, k)}
        for name, order in placements.items():
            found = inside(order, y)
            use = said & comes
            n = width(found[use])
            halves = [found[use & other][:, int(width(found[use & one])) - 1].mean() for one, other in ((early, ~early), (~early, early))]
            rows.append({"schritt": a, "lage": name, "vorausgesagt": int(said.sum()), "kommt_in_der_woche": comes[said].mean(), "breite_alle_tage": width(found[said]) * SHIFT / 24,
                         "breite_wenn_er_kommt_tage": n * SHIFT / 24, "gegenprobe_1": halves[0], "gegenprobe_2": halves[1]})
            for m in range(SHIFTS):
                curves.append({"schritt": a, "lage": name, "stunden": (m + 1) * SHIFT, "trifft_alle": found[said, m].mean(), "trifft_wenn_er_kommt": found[use, m].mean()})
            for limit in (0.5, 0.6, 0.7, 0.8, 0.9):
                sure = p >= limit
                if name in ("PSP roh", "PSP-Tag, übliche Uhrzeit") and sure.sum() >= 20:
                    strict.append({"schritt": a, "lage": name, "ab_wkt": limit, "vorausgesagt": int(sure.sum()), "findet": sure[comes].mean(), "kommt": comes[sure].mean(),
                                   "breite_tage": width(found[sure]) * SHIFT / 24})
    table, curves, strict = pd.DataFrame(rows), pd.DataFrame(curves), pd.DataFrame(strict)
    table.to_csv(out / "fenster.csv", index=False)
    curves.to_csv(out / "fenster_kurve.csv", index=False)
    strict.to_csv(out / "fenster_sichere.csv", index=False)
    with pd.option_context("display.width", 220, "display.max_columns", 60, "display.max_rows", 200):
        print(table.round(3).to_string(index=False))
        for column in ("trifft_alle", "trifft_wenn_er_kommt"):
            some = curves[curves["stunden"].isin([4, 8, 12, 24, 48, 72, 96, 120, 168])]
            print(f"\n{column}, Fensterbreite in Stunden\n" + some.pivot(index=["schritt", "lage"], columns="stunden", values=column).round(2).to_string())
        print("\nNur sicherere Voraussagen: Breite, mit der 90 % aller Voraussagen eintreffen\n" + strict.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
