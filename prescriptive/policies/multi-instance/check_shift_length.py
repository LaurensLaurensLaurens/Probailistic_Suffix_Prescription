"""
Wie lang sind die Schichten der Mitarbeiter? Echtes BPIC17-Log, abgeleitet aus den Zeitstempeln (Dienstpläne stehen nicht im Log).

Schicht: erstes bis letztes Event eines Mitarbeiters an einem Tag (Ortszeit), ohne das System (User_1) und ohne Tage mit weniger als 5 Events.
Das ist eher zu kurz, weil Arbeit vor dem ersten und nach dem letzten Event nicht sichtbar ist. Blöcke: derselbe Tag, getrennt bei Pausen über 60 Minuten.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_shift_length.py --out results/schichten
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week

SYSTEM, LEAST, PAUSE = "User_1", 5, 3600


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, _, sessions, _, _ = week.load_weeks()
    e = log.loc[log["org:resource"].astype(str) != SYSTEM, ["org:resource", "sekunden"]].dropna().sort_values("sekunden", kind="stable")
    local = pd.to_datetime(e["sekunden"], unit="s", utc=True).dt.tz_convert("Europe/Amsterdam")
    e = e.assign(tag=local.dt.date, stunde=local.dt.hour + local.dt.minute / 60, wochentag=local.dt.weekday)
    print(f"{e['org:resource'].nunique()} Mitarbeiter, {len(e):,} Events; Anteil des Systems an allen Events {(log['org:resource'].astype(str) == SYSTEM).mean():.1%}")
    d = e.groupby(["org:resource", "tag"]).agg(events=("stunde", "size"), beginn=("stunde", "min"), ende=("stunde", "max"), wochentag=("wochentag", "first")).reset_index()
    print(f"{len(d):,} Mitarbeitertage, davon {(d['events'] < LEAST).mean():.1%} mit weniger als {LEAST} Events (weggelassen)")
    d = d[d["events"] >= LEAST].copy()
    d["dauer"] = d["ende"] - d["beginn"]
    early, noon = d["beginn"] < 11, (d["beginn"] >= 11) & (d["beginn"] < 15)
    d["art"] = np.select([early & (d["ende"] >= 14.5), early, noon & (d["ende"] < 19), noon], ["ganzer Tag", "Vormittag", "Nachmittag", "Nachmittag bis Abend"], "Abend")
    d["tagesart"] = np.where(d["wochentag"] < 5, "Mo-Fr", "Sa/So")
    d.to_csv(out / "schichten.csv", index=False)

    def line(g):
        q = g["dauer"].quantile([0.1, 0.25, 0.5, 0.75, 0.9]).to_numpy()
        return pd.Series({"schichten": len(g), "mittel": g["dauer"].mean(), "p10": q[0], "p25": q[1], "median": q[2], "p75": q[3], "p90": q[4], "beginn_median": g["beginn"].median(), "ende_median": g["ende"].median()})

    tables = [line(d).to_frame("alle").T, d.groupby("tagesart").apply(line, include_groups=False), d.groupby("art").apply(line, include_groups=False), line(d[d["events"] >= 20]).to_frame("ab 20 Events").T]
    table = pd.concat(tables)
    table.to_csv(out / "laenge.csv")
    with pd.option_context("display.width", 200):
        print(table.round(2).to_string())
    bins = pd.cut(d["dauer"], [0, 2, 4, 6, 8, 10, 24], right=False)
    print("Verteilung der Länge in Stunden\n" + (bins.value_counts(sort=False) / len(d)).round(3).to_string())
    print("Beginn je Stunde\n" + (d["beginn"].astype(int).value_counts(normalize=True).sort_index()).round(3).to_string())
    print("Ende je Stunde\n" + (d["ende"].astype(int).value_counts(normalize=True).sort_index()).round(3).to_string())
    each = d.groupby("org:resource")["dauer"].agg(["median", "size"]).query("size >= 20")
    print(f"Je Mitarbeiter (ab 20 Schichten, {len(each)} Personen): mittlere Schichtlänge P10 / Median / P90 {np.round(each['median'].quantile([0.1, 0.5, 0.9]).to_numpy(), 1)}")

    # Zusammenhängende Blöcke und Zeit in W_-Sessions
    e = e.merge(d[["org:resource", "tag"]], on=["org:resource", "tag"]).sort_values(["org:resource", "sekunden"])
    new = (e["sekunden"].diff() > PAUSE) | (e["org:resource"] != e["org:resource"].shift()) | (e["tag"] != e["tag"].shift())
    block = e.groupby(new.cumsum())["sekunden"].agg(["min", "max", "size"])
    length = (block["max"] - block["min"]) / 3600
    print(f"Blöcke ohne Pause über 60 Minuten: {len(block) / len(d):.2f} je Schicht, Länge Mittel {length.mean():.2f} h, Median {length.median():.2f} h")
    s = sessions[sessions["resource"].astype(str) != SYSTEM].copy()
    s["tag"] = pd.to_datetime(s["start"], unit="s", utc=True).dt.tz_convert("Europe/Amsterdam").dt.date
    s["h"] = ((s["end"] - s["start"]).clip(0, 2 * 3600)) / 3600
    work = d.merge(s.groupby(["resource", "tag"]).agg(h=("h", "sum"), starts=("h", "size")).reset_index(), left_on=["org:resource", "tag"], right_on=["resource", "tag"], how="left").fillna({"h": 0, "starts": 0})
    print(f"In W_-Sessions je Schicht: {work['h'].mean():.2f} h (Median {work['h'].median():.2f}), {work['starts'].mean():.1f} Starts")


if __name__ == "__main__":
    main()
