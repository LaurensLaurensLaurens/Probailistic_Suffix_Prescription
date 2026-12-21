"""
Um wie viele Tage liegt der vorausgesagte nächste Beginn eines W_-Schritts daneben? Nur Schritte, die in den 28 Tagen nach dem Sonntag wirklich beginnen.

PSP: Median des ersten Beginns über die Suffixe, in denen der Schritt in den 28 Tagen vorkommt (mindestens 10). Ohne PSP, aus den Trainingsfällen:
- üblich: Median aller Fälle, je Schritt
- Tabelle: Median der Fälle mit demselben letzten Event und ähnlicher Wartezeit (mindestens 20, sonst üblich)
"Verschoben": Ergebnis außerhalb der Arbeitszeit auf die nächste Arbeitsstunde gelegt. Ziehungen aus check_month_forecast.py.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_start_error.py --out results/nutzen/startfehler.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_psp_value import CLOSED, WAIT

SPAN = 28 * 86400


def first_starts(weeks, sessions):
    s = weeks[["fall", "jetzt"]].reset_index(names="zeile").merge(sessions[["case", "activity", "start"]], left_on="fall", right_on="case")
    s = s[(s["start"] >= s["jetzt"]) & (s["start"] < s["jetzt"] + SPAN)]
    s["tage"] = (s["start"] - s["jetzt"]) / 86400
    return s.groupby(["zeile", "activity"], as_index=False)["tage"].min()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    drawn = pd.read_pickle(out.parents[1] / "monat/ziehungen.pkl")
    if len(drawn["suffixe"]) != len(test) or drawn["activities"] != activities:
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    real, real_train = first_starts(test, sessions), first_starts(train, sessions)
    key = lambda f: f["letztes"] + "|" + np.digitize(f["wartet_tage"], WAIT).astype(str)
    real["gruppe"], real_train["gruppe"] = key(test).to_numpy()[real["zeile"]], key(train).to_numpy()[real_train["zeile"]]

    d = drawn["starts"]
    d = d.assign(tage=(d["start"] - test["jetzt"].to_numpy()[d["zeile"]]) / 86400, activity=np.array(activities)[d["schritt"]])
    d = d[d["tage"] < 28].groupby(["zeile", "activity", "suffix"], as_index=False)["tage"].min()
    psp = d.groupby(["zeile", "activity"])["tage"].agg(psp="median", unten=lambda x: x.quantile(0.1), oben=lambda x: x.quantile(0.9), anzahl="size").reset_index()
    table = real_train.groupby(["activity", "gruppe"])["tage"].agg(tabelle="median", n="size").reset_index()
    x = real.merge(psp, on=["zeile", "activity"], how="left").merge(table, on=["activity", "gruppe"], how="left")
    x["ueblich"] = x["activity"].map(real_train.groupby("activity")["tage"].median())
    x["tabelle"] = x["tabelle"].where(x["n"] >= 20, x["ueblich"])
    found = x["anzahl"] >= 10
    print(f"{len(x):,} Beginne, davon {found.mean():.1%} mit mindestens 10 passenden Suffixen")
    x = x[found].copy()

    # Arbeitsstunden der Woche aus den Trainingsfällen; Ortszeit
    stamp = lambda line, days: pd.to_datetime(test["jetzt"].to_numpy()[line] + np.asarray(days) * 86400, unit="s", utc=True).tz_convert("Europe/Amsterdam")
    s = sessions[~sessions["case"].isin(unseen)]
    when = pd.to_datetime(s["start"], unit="s", utc=True).dt.tz_convert("Europe/Amsterdam")
    share = np.bincount(when.dt.weekday * 24 + when.dt.hour, minlength=168) / len(s)
    closed, wait = share < CLOSED, np.zeros(168)
    for h in range(168):
        while closed[(h + int(wait[h])) % 168]:
            wait[h] += 1
    t = stamp(x["zeile"], x["psp"])
    h = np.asarray(t.weekday * 24 + t.hour)
    x["psp_verschoben"] = x["psp"] + np.where(wait[h] > 0, wait[h] - np.asarray(t.minute) / 60, 0) / 24
    clock = lambda days: np.asarray((v := stamp(x["zeile"], days)).hour + v.minute / 60)
    rows = []
    for a, g in [*x.groupby("activity"), ("alle W_-Schritte", x)]:
        if len(g) < 60:
            continue
        row = {"schritt": a, "beginne": len(g), "tatsaechlich_median": g["tage"].median()}
        for name in ("psp", "psp_verschoben", "tabelle", "ueblich"):
            error = (g[name] - g["tage"]).abs()
            row |= {f"{name}_fehler_mittel": error.mean(), f"{name}_fehler_median": error.median(), f"{name}_unter_4h": (error < 4 / 24).mean(), f"{name}_unter_1_tag": (error < 1).mean()}
        row |= {"psp_schief": (g["psp"] - g["tage"]).mean(), "spanne_tage": (g["oben"] - g["unten"]).median(), "in_spanne": ((g["tage"] >= g["unten"]) & (g["tage"] <= g["oben"])).mean(),
                "korr_psp": g["psp"].corr(g["tage"], method="spearman"), "korr_tabelle": g["tabelle"].corr(g["tage"], method="spearman")}
        rows.append(row)
    frame = pd.DataFrame(rows)
    frame.to_csv(out, index=False)
    with pd.option_context("display.width", 200, "display.max_rows", 60):
        print(frame.set_index("schritt").T.round(2).to_string())
    real_hour, psp_hour = clock(x["tage"]), clock(x["psp"])
    print(f"Uhrzeit 7-21 Uhr: tatsächlich {((real_hour >= 7) & (real_hour < 21)).mean():.2f}, PSP-Median {((psp_hour >= 7) & (psp_hour < 21)).mean():.2f}")


if __name__ == "__main__":
    main()
