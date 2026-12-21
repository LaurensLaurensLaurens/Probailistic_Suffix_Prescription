"""
Werden die Schichtvorhersagen des PSP brauchbar, wenn Starts außerhalb der Arbeitszeit in die nächste Schicht verschoben werden?

Nutzt die Ziehungen aus check_week_forecast.py (results/woche/ziehungen.pkl), zieht nichts neu. Gesperrt ist eine Schicht, wenn darin bei den
Trainingsfällen weniger als GRENZE aller W_-Starts liegen. Varianten:
- verschoben: jeder Start in einer gesperrten Schicht geht an den Anfang der nächsten erlaubten; was über den Sonntag hinausgeht, fällt weg
- verschoben, Rest mit: wie oben, aber die Verspätung schiebt auch die späteren Starts desselben Suffixes
- selten auch gesperrt: wie verschoben, zusätzlich alle Schichten mit weniger als SELTEN der Starts des jeweiligen Schritts
- Tag vom PSP: der Tag kommt aus "verschoben", die Schicht am Tag aus dem üblichen Profil des Schritts für diesen Wochentag

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_shift_move.py --out results/woche
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_week_forecast import SHIFTS

GRENZE, SELTEN = 0.005, 0.04


def move(shift, closed):
    """Nächste erlaubte Schicht; SHIFTS heißt: erst in der Woche danach. closed: je Zeile von shift die gesperrten Schichten."""
    target = np.full(closed.shape[:-1] + (SHIFTS + 1,), SHIFTS)
    for s in range(SHIFTS - 1, -1, -1):
        target[..., s] = np.where(closed[..., s], target[..., s + 1], s)
    return target


def moved_with_rest(d, closed):
    """Verspätung durch das Verschieben weitergeben, in Schichten gerechnet (Suffix für Suffix in Zeitfolge)."""
    target, out, last, delay = move(None, closed), np.empty(len(d), dtype=int), None, 0
    for i, (line, suffix, shift) in enumerate(zip(d["zeile"].to_numpy(), d["suffix"].to_numpy(), d["schicht"].to_numpy())):
        if (line, suffix) != last:
            last, delay = (line, suffix), 0
        new = int(target[min(shift + delay, SHIFTS)])
        delay, out[i] = new - shift, new
    return out


def probabilities(d, column, lines, k, sizes):
    """Anteil der Suffixe mit einem Start in der Schicht; ebenso nur für den ersten Start in der Woche."""
    e = d[(d["schritt"] == k) & (d[column] < SHIFTS)]
    found = []
    for keys in (["zeile", "suffix", column], ["zeile", "suffix"]):
        u, p = e.drop_duplicates(keys), np.zeros((lines, SHIFTS))
        np.add.at(p, (u["zeile"], u[column]), 1.0)
        found.append(p / sizes[:, None])
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    drawn = pd.read_pickle(out / "ziehungen.pkl")
    stored = pd.read_pickle(out / "fallwochen.pkl")
    if not (stored["fall"].equals(test["fall"]) and stored["jetzt"].equals(test["jetzt"]) and drawn["activities"] == activities):
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    hit, first = week.actual_shifts(test, sessions, activities)
    hit_train, _ = week.actual_shifts(train, sessions, activities)

    total = hit_train.sum((0, 1))
    closed = total / total.sum() < GRENZE
    names = lambda mask: ", ".join(f"{week.DAYS[s // 6]} {(s % 6 * 4 + 5) % 24}-{(s % 6 * 4 + 9) % 24}" for s in np.flatnonzero(mask))
    print(f"Anteil der echten Starts in gesperrten Schichten (Test): {hit.sum((0, 1))[closed].sum() / hit.sum():.4f}\nErlaubt: {names(~closed)}")
    per_step = np.stack([closed | (hit_train[:, k].sum(0) / max(hit_train[:, k].sum(), 1) < SELTEN) for k in range(len(activities))])

    d = drawn["starts"].sort_values(["zeile", "suffix", "start"], kind="stable").reset_index(drop=True)
    d["schicht"] = week.shifts(d["start"], test["jetzt"].to_numpy()[d["zeile"]])
    d["roh"] = d["schicht"]
    # Montag 0-5 Uhr zählt in shifts() zur letzten Schicht der Woche; beim Verschieben gehört er vor die erste
    early = d["start"].to_numpy() < test["jetzt"].to_numpy()[d["zeile"]] + 5 * 3600
    d.loc[early, "schicht"] = 0
    d["verschoben"] = move(None, closed)[d["schicht"]]
    d["verschoben, Rest mit"] = moved_with_rest(d, closed)
    d["selten auch gesperrt"] = move(None, per_step)[d["schritt"], d["schicht"]]
    print(f"verschoben: {((d['verschoben'] != d['schicht']) | early).mean():.1%} der Starts, davon aus der Woche heraus: {(d['verschoben'] == SHIFTS).mean():.1%} aller Starts")

    sizes, rng, rows, plan = np.maximum(drawn["suffixe"], 1), np.random.default_rng(0), [], []
    code = pd.factorize(test["fall"])[0]
    members = np.split(np.argsort(code, kind="stable"), np.cumsum(np.bincount(code))[:-1])
    picks = [np.concatenate([members[k] for k in rng.integers(0, len(members), len(members))]) for _ in range(300)]
    for k, a in enumerate(activities):
        happens = first[:, k] >= 0
        if happens.sum() < 1000:
            continue
        y = hit[:, k]
        profile = hit_train[:, k].sum(0) / hit_train[:, k].any(1).sum()
        forecasts = {name: probabilities(d, column, len(test), k, sizes) for name, column in
                     (("PSP roh", "roh"), *((c, c) for c in ("verschoben", "verschoben, Rest mit", "selten auch gesperrt")))}
        day = profile.reshape(7, 6) / np.maximum(profile.reshape(7, 6).sum(1, keepdims=True), 1e-9)
        forecasts["Tag vom PSP"] = [(p.reshape(-1, 7, 6).sum(2, keepdims=True) * day[None]).reshape(-1, SHIFTS) for p in forecasts["verschoben"]]
        forecasts["nur Profil"] = [stored[f"letztes_{a}"].to_numpy()[:, None] * profile[None]] * 2
        good = {}
        for name, (p, order) in forecasts.items():
            best = order.argmax(1)
            good[name] = y[np.arange(len(y)), best] & (order.max(1) > 0)
            mass = pd.DataFrame(p).groupby(test["jetzt"]).sum().to_numpy()
            real = pd.DataFrame(y.astype(float)).groupby(test["jetzt"]).sum().to_numpy()
            rows.append({"schritt": a, "vorhersage": name, "trifft_schicht": good[name][happens].mean(),
                         "trifft_tag": ((order.reshape(-1, 7, 6).sum(2).argmax(1) == first[:, k] // 6) & (order.max(1) > 0))[happens].mean(),
                         "auc_je_schicht": week.auc(y.reshape(-1), p.reshape(-1)), "brier_gewinn": 1 - ((p - y) ** 2).mean() / (y.mean() * (1 - y.mean())),
                         "groesste_wkt": p[drawn["suffixe"] == 100].max(), "summe_fehler": np.abs(mass - real).sum() / real.sum(), "summe_erwartet_zu_ist": mass.sum() / real.sum()})
            for s in range(SHIFTS):
                plan.append({"schritt": a, "vorhersage": name, "schicht": s, "erwartet": mass[:, s].mean(), "ist": real[:, s].mean()})
        for mine, name in (("verschoben", "PSP roh"), ("verschoben", "nur Profil"), ("selten auch gesperrt", "nur Profil"), ("Tag vom PSP", "nur Profil")):
            gap = [good[mine][i][happens[i]].mean() - good[name][i][happens[i]].mean() for i in picks]
            print(f"{a:26} {mine} minus {name}: {100 * np.mean(gap):+.1f} Punkte [{100 * np.quantile(gap, 0.025):+.1f}; {100 * np.quantile(gap, 0.975):+.1f}]")
    table, plan = pd.DataFrame(rows), pd.DataFrame(plan)
    table.to_csv(out / "verschoben.csv", index=False)
    plan.to_csv(out / "verschoben_summe.csv", index=False)
    with pd.option_context("display.width", 220, "display.max_columns", 60, "display.max_rows", 200):
        print(table.round(3).to_string(index=False))
        plan["uhr"] = plan["schicht"] % 6 * 4 + 5
        g = plan[plan["vorhersage"].isin(["PSP roh", "verschoben", "Tag vom PSP"])].groupby(["schritt", "vorhersage", "uhr"])[["erwartet", "ist"]].sum()
        print("\nFälle je Woche und Tageszeit\n" + g.round(0).unstack("uhr").to_string())


if __name__ == "__main__":
    main()
