"""
Alle gezogenen Suffixe aller offenen Fälle in Zeitslots der nächsten Woche einsortieren, zählen und mit den wirklichen Starts vergleichen
(Vorschlag des Nutzers, 14.12.2026).

Jeder Start (start/resume) eines W_-Schritts aus jedem Suffix zählt in seinem 2-Stunden-Slot (1-3, ..., 17-19, ..., 23-1 Uhr Ortszeit). Summe über alle
Fälle, geteilt durch die Zahl der Suffixe je Fall, ist die erwartete Zahl der Starts. Suffix i aller Fälle zusammen ist eine mögliche Woche; die
100 Wochen geben je Slot eine Spanne P10-P90. Vergleich, jeweils dieselben 46 Sonntage und Testfälle:
- PSP roh
- PSP-Menge, übliche Verteilung: Wochensumme des PSP, auf die Slots verteilt wie bei den Trainingsfällen
- PSP-Tag, übliche Uhrzeit: Tagessummen des PSP (Nacht und Sonntag auf den nächsten Arbeitstag), am Tag verteilt wie bei den Trainingsfällen
- nur üblich: offene Fälle mal Durchschnitt je offenem Trainingsfall und Slot

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_slot_totals.py --out results/woche
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week

HOURS, PER_DAY, SLOTS, ALL = 2, 12, 84, "alle W_-Schritte"
CLOSED = 0.0025  # gesperrt beim Verschieben: weniger als dieser Anteil aller Starts der Trainingsfälle
LABELS = [f"{week.DAYS[s // 12]} {s % 12 * 2 + 1}-{(s % 12 * 2 + 3) % 24}" for s in range(SLOTS)]


def slots(seconds, now):
    local, monday = (pd.to_datetime(np.asarray(x, dtype=float), unit="s", utc=True).tz_convert("Europe/Amsterdam").tz_localize(None) for x in (seconds, now))
    return np.clip(np.floor(((local - monday).total_seconds().to_numpy() / 3600 - 1) / HOURS).astype(int), 0, SLOTS - 1)


def real_counts(weeks, sessions, activities, nows):
    """Starts je Woche, Schritt und Slot in den offenen Fällen weeks."""
    s = weeks[["fall", "jetzt"]].merge(sessions[["case", "activity", "start"]], left_on="fall", right_on="case")
    s = s[(s["start"] >= s["jetzt"]) & (s["start"] < s["jetzt"] + week.WEEK)]
    out = np.zeros((len(nows), len(activities), SLOTS))
    np.add.at(out, (s["jetzt"].map({n: i for i, n in enumerate(nows)}), s["activity"].map({a: k for k, a in enumerate(activities)}), slots(s["start"], s["jetzt"])), 1)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    drawn = pd.read_pickle(out / "ziehungen.pkl")
    if len(drawn["suffixe"]) != len(test) or drawn["activities"] != activities:
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    nows = sorted(test["jetzt"].unique())
    number = {n: i for i, n in enumerate(nows)}
    real, real_train = real_counts(test, sessions, activities, nows), real_counts(train, sessions, activities, nows)
    open_test, open_train = (d["jetzt"].map(number).value_counts().reindex(range(len(nows))).to_numpy() for d in (test, train))

    d = drawn["starts"].copy()
    d["woche"] = test["jetzt"].map(number).to_numpy()[d["zeile"]]
    d["slot"] = slots(d["start"], test["jetzt"].to_numpy()[d["zeile"]])
    weight = 1 / np.maximum(drawn["suffixe"], 1)[d["zeile"]]
    psp = np.zeros_like(real)
    np.add.at(psp, (d["woche"], d["schritt"], d["slot"]), weight)

    # 100 mögliche Wochen; Fälle mit weniger als 100 Suffixen: vorhandene zufällig wiederholt
    rng, possible = np.random.default_rng(0), np.zeros((100,) + real.shape, dtype=np.float32)
    full = drawn["suffixe"][d["zeile"]] == 100
    np.add.at(possible, (d.loc[full, "suffix"], d.loc[full, "woche"], d.loc[full, "schritt"], d.loc[full, "slot"]), 1)
    for line, g in d[~full].groupby("zeile"):
        picked = rng.integers(0, drawn["suffixe"][line], 100)
        suffix, w, k, s = (g[c].to_numpy() for c in ("suffix", "woche", "schritt", "slot"))
        for world, which in enumerate(picked):
            use = suffix == which
            np.add.at(possible, (world, w[use], k[use], s[use]), 1)

    usual = real_train.sum(0) / open_train.sum()  # Starts je offenem Fall und Slot
    shape = usual / np.maximum(usual.sum(1, keepdims=True), 1e-12)
    total = real_train.sum((0, 1))
    closed, target = total / total.sum() < CLOSED, np.full(SLOTS + 1, SLOTS)  # nächster erlaubter Slot; SLOTS: erst in der Woche danach
    for s in range(SLOTS - 1, -1, -1):
        target[s] = target[s + 1] if closed[s] else s
    moved = np.zeros(psp.shape[:2] + (SLOTS + 1,))
    for s in range(SLOTS):
        moved[..., target[s]] += psp[..., s]
    day = shape.reshape(-1, 7, PER_DAY)
    day = day / np.maximum(day.sum(2, keepdims=True), 1e-12)
    forecasts = {"PSP roh": psp, "PSP-Menge, übliche Verteilung": psp.sum(2, keepdims=True) * shape[None],
                 "PSP-Tag, übliche Uhrzeit": (moved[..., :SLOTS].reshape(len(nows), -1, 7, PER_DAY).sum(3, keepdims=True) * day[None]).reshape(psp.shape),
                 "nur üblich": open_test[:, None, None] * usual[None]}

    rows, plan = [], []
    for k, a in [*enumerate(activities), (slice(None), ALL)]:
        pick = lambda x: x[..., k, :] if a != ALL else x.sum(-2)
        y = pick(real)
        if y.sum() < 500:
            continue
        low, high = np.quantile(pick(possible), [0.1, 0.9], axis=0)
        work = y.sum(0) / y.sum() >= CLOSED  # Slots, in denen üblicherweise gearbeitet wird
        for name, f in forecasts.items():
            p = pick(f)
            rows.append({"schritt": a, "vorhersage": name, "summe_psp": p.sum() / len(nows), "summe_ist": y.sum() / len(nows), "fehler_slot": np.abs(p - y).sum() / y.sum(),
                         "fehler_tag": np.abs(p.reshape(-1, 7, PER_DAY).sum(2) - y.reshape(-1, 7, PER_DAY).sum(2)).sum() / y.sum(), "korrelation": np.corrcoef(p.ravel(), y.ravel())[0, 1],
                         "in_spanne": ((y >= low) & (y <= high))[:, work].mean() if name == "PSP roh" else np.nan, "arbeitsslots": int(work.sum())})
        chance = np.random.default_rng(0).poisson(pick(forecasts["nur üblich"])[None], (200,) + y.shape)
        rows.append({"schritt": a, "vorhersage": "reiner Zufall (Poisson)", "fehler_slot": np.abs(chance - pick(forecasts["nur üblich"])).sum() / chance.sum()})
        for w, now in enumerate(nows):
            for s in range(SLOTS):
                plan.append({"schritt": a, "sonntag": f"{pd.Timestamp(now, unit='s') :%Y-%m-%d}", "slot": s, "name": LABELS[s], "ist": y[w, s], "unten": low[w, s], "oben": high[w, s],
                             **{n: pick(f)[w, s] for n, f in forecasts.items()}})
    table, plan = pd.DataFrame(rows), pd.DataFrame(plan)
    table.to_csv(out / "slots.csv", index=False)
    plan.to_csv(out / "slots_je_woche.csv", index=False)
    with pd.option_context("display.width", 230, "display.max_columns", 40, "display.max_rows", 200):
        print(table.round(3).to_string(index=False))
        for a in ("W_Validate application", ALL):
            g = plan[plan["schritt"] == a].groupby("slot")[["ist", "PSP roh", "PSP-Menge, übliche Verteilung", "PSP-Tag, übliche Uhrzeit", "nur üblich", "unten", "oben"]].mean().round(1)
            g.index = LABELS
            print(f"\n{a}, mittlere Woche\n" + g.iloc[[*range(0, 12), *range(36, 48), *range(72, 84)]].to_string())
        print("\nEine einzelne Woche (nach Sonntag, 11.9.2016), Validate application, Donnerstag")
        g = plan[(plan["schritt"] == "W_Validate application") & (plan["sonntag"] == "2016-09-11") & plan["slot"].between(36, 47)]
        print(g.drop(columns=["schritt", "sonntag", "slot"]).round(1).to_string(index=False))


if __name__ == "__main__":
    main()
