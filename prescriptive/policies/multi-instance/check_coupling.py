"""
Wie stark sind die Fälle an den Wahlpunkten gekoppelt? Echtes BPIC17-Log.
- Entscheidungen je Arbeitstag und Zahl der Fälle, die am selben Tag an einem Wahlpunkt stehen
- Arbeitsstunden (Dauer der W_-Sessions, höchstens 2 h je Session) vom Options-Event bis zum Fallende, je Option, erster Besuch je Fall.
  Beobachtungsdaten: Die Fälle je Option sind nicht zufällig verteilt, der Unterschied ist also keine gesicherte Wirkung.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_coupling.py --out results/kopplung
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_retrained_nets import MODELS, NETS
from check_week_forecast import CASE

CAP = 2 * 3600


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, _, sessions, _, _ = week.load_weeks()
    from interventions import option_token
    from prescriptive.estimators.psp_model import PSPModel
    model = PSPModel.load(str(MODELS / "psp_model_durchlaufzeit_ol_konzept_annehmen_sv.pkl"))
    rows = [(str(case), point, option_token(option), decided) for point, found in model.samples(log).items() for case, (_, _, decided), option in found if (point, option_token(option)) in NETS]
    d = pd.DataFrame(rows, columns=["fall", "punkt", "option", "zeit"]).sort_values("zeit", kind="stable")
    local = pd.to_datetime(d["zeit"], unit="s", utc=True).dt.tz_convert("Europe/Amsterdam")
    d["tag"] = local.dt.date
    weekday = d[local.dt.weekday < 5].groupby("tag").agg(entscheidungen=("fall", "size"), faelle=("fall", "nunique"))
    weekday = weekday[weekday["entscheidungen"] >= 20]  # ohne Feiertage und Rand
    print(f"{len(d):,} Entscheidungen in {d['fall'].nunique():,} Fällen; je Arbeitstag ({len(weekday)} Tage):\n{weekday.describe().round(0).to_string()}")
    for minutes in (1, 10, 60):
        same = d.assign(k=(d["zeit"] // (60 * minutes))).groupby("k")["fall"].nunique()
        print(f"Fälle im selben Fenster von {minutes} min (je Entscheidung, Median / P90): {np.median(np.repeat(same, same)):.0f} / {np.quantile(np.repeat(same, same), 0.9):.0f}")

    end = "end" if "end" in sessions else "ende"
    s = sessions.assign(dauer=(sessions[end] - sessions["start"]).clip(0, CAP) / 3600)
    by_case = {c: (g["start"].to_numpy(), g["dauer"].fillna(0).to_numpy()) for c, g in s.groupby("case")}
    first = d.drop_duplicates(["fall", "punkt"]).copy()
    empty = (np.array([]), np.array([]))
    first["stunden"] = [by_case.get(c, empty)[1][by_case.get(c, empty)[0] >= t].sum() for c, t in zip(first["fall"], first["zeit"])]
    table = first.groupby(["punkt", "option"])["stunden"].agg(["size", "mean", "median", "sem"])
    table.to_csv(out / "stunden_je_option.csv")
    weekday.to_csv(out / "entscheidungen_je_tag.csv")
    print("Arbeitsstunden bis Fallende\n" + table.round(2).to_string())


if __name__ == "__main__":
    main()
