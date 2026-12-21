"""
Eine Woche im Detail: Starts (start/resume) je W_-Schritt und 4-Stunden-Schicht, tatsächlich und vom PSP am Sonntagabend vorausgesagt.

Alle am Sonntag offenen Fälle des echten Logs, auch solche aus dem Training des PSP (mit --test-only nur die ungesehenen). Vorausgesagt ist die Zahl
der Starts über alle Suffixe, geteilt durch die Zahl der Suffixe je Fall. Starts aus Fällen, die es am Sonntag noch nicht gab, stehen getrennt.

Aufruf aus multi-instance/ (zieht zuerst, braucht dafür die GPU):
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore show_one_week.py --sunday 2016-09-11 --out results/woche_2016-09-11
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_week_forecast import CASE, DAYS

BINS = ["1-5", "5-9", "9-13", "13-17", "17-21", "21-1"]


def place(seconds, now):
    """Nummer der Schicht 0..41 ab Montag 1 Uhr; Montag 0-1 Uhr zählt zur ersten."""
    local, monday = (pd.to_datetime(np.asarray(x, dtype=float), unit="s", utc=True).tz_convert("Europe/Amsterdam").tz_localize(None) for x in (seconds, [now] * len(seconds)))
    return np.clip(np.floor(((local - monday).total_seconds().to_numpy() / 3600 - 1) / 4).astype(int), 0, 41)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sunday", default="2016-09-11")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, activities, weeks = week.load_weeks()
    now = (pd.Timestamp(args.sunday) + pd.Timedelta(days=1)).tz_localize("Europe/Amsterdam").timestamp()
    weeks = weeks[weeks["jetzt"] == now].reset_index(drop=True)
    if not len(weeks):
        raise ValueError(f"{args.sunday} ist keiner der Sonntage {week.SUNDAYS[0]:%Y-%m-%d} bis {week.SUNDAYS[-1]:%Y-%m-%d}")
    path = out / "ziehungen.pkl"
    drawn = pd.read_pickle(path) if path.exists() else week.draw(log[log[CASE].isin(set(weeks["fall"]))], weeks, activities, path, seen_ok=True)
    size, test = np.maximum(drawn["suffixe"], 1), weeks["fall"].isin(unseen).to_numpy()
    d = drawn["starts"]
    d = d.assign(schicht=place(d["start"], now), gewicht=1 / size[d["zeile"]], test=test[d["zeile"]], name=np.array(activities)[d["schritt"]])
    s = sessions[(sessions["start"] >= now) & (sessions["start"] < now + week.WEEK)].copy()
    s["schicht"], s["test"] = place(s["start"], now), s["case"].isin(unseen)
    first = log.groupby(CASE)["sekunden"].first()
    s["art"] = np.where(s["case"].isin(set(weeks["fall"])), "offen", np.where(s["case"].map(first) >= now, "neu", "schon beendet"))
    print(f"{len(weeks):,} offene Fälle, davon {test.sum()} Testfälle; ohne gültigen Suffix {(drawn['suffixe'] == 0).sum()}; Starts je Herkunft {s['art'].value_counts().to_dict()}")

    rows = [{"schritt": a, "tag": DAYS[i // 6], "uhr": BINS[i % 6], "tatsaechlich": int(((s["activity"] == a) & (s["art"] == "offen") & (s["schicht"] == i)).sum()),
             "psp": d.loc[(d["name"] == a) & (d["schicht"] == i), "gewicht"].sum(), "neue_antraege": int(((s["activity"] == a) & (s["art"] == "neu") & (s["schicht"] == i)).sum())}
            for a in activities for i in range(42)]
    table = pd.DataFrame(rows)
    table.to_csv(out / "schichten.csv", index=False)
    with pd.option_context("display.width", 200):
        total = table.groupby("schritt")[["tatsaechlich", "psp", "neue_antraege"]].sum()
        check = pd.DataFrame({"ist_test": s[s["test"] & (s["art"] == "offen")].groupby("activity").size(), "psp_test": d[d["test"]].groupby("name")["gewicht"].sum()})
        print(total.join(check).round(1).to_string())
        everything = table.groupby(["tag", "uhr"], sort=False)[["tatsaechlich", "psp", "neue_antraege"]].sum().reset_index().assign(schritt="alle")
        for a, g in [*table.groupby("schritt"), ("alle", everything)]:
            cell = g.assign(zelle=g["tatsaechlich"].astype(str) + " / " + g["psp"].round(0).astype(int).astype(str))
            print(f"\n{a} (tatsächlich / PSP)\n" + cell.pivot(index="uhr", columns="tag", values="zelle").loc[BINS, DAYS].to_string())
        for name, g in (("alle", everything), *table.groupby("schritt")):
            if g["tatsaechlich"].sum():
                print(f"Abweichung {name}: {(g['psp'] - g['tatsaechlich']).abs().sum() / g['tatsaechlich'].sum():.2f}")


if __name__ == "__main__":
    main()
