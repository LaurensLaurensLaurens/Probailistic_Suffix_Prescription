"""
Diagramm: An welchen Tagen der Woche nach einem Sonntag beginnt ein W_-Schritt, tatsächlich und vom PSP am Sonntagabend vorausgesagt?

Alle Starts (start/resume) der am Sonntag offenen Fälle, nach Kalendertag in Ortszeit. PSP: Starts aller Suffixe, geteilt durch die Zahl der Suffixe
je Fall. Nutzt die Ziehungen aus show_one_week.py.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore plot_week_days.py --sunday 2016-09-11 --step "W_Call after offers" --out results/woche_2016-09-11
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import check_week_forecast as week

REAL, PSP, INK, MUTED = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e"


def day(seconds, now):
    local, monday = (pd.DatetimeIndex(pd.to_datetime(np.atleast_1d(x).astype(float), unit="s", utc=True)).tz_convert("Europe/Amsterdam").tz_localize(None) for x in (seconds, now))
    return ((local.normalize() - monday[0].normalize()).days).to_numpy()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sunday", default="2016-09-11")
    parser.add_argument("--step", default="W_Call after offers")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    log, unseen, sessions, activities, weeks = week.load_weeks()
    monday = pd.Timestamp(args.sunday) + pd.Timedelta(days=1)
    now = monday.tz_localize("Europe/Amsterdam").timestamp()
    weeks = weeks[weeks["jetzt"] == now].reset_index(drop=True)
    drawn = pd.read_pickle(out / "ziehungen.pkl")
    if len(drawn["suffixe"]) != len(weeks) or drawn["activities"] != activities:
        raise ValueError("Ziehungen und offene Fälle passen nicht zusammen")
    s = sessions[(sessions["start"] >= now) & (sessions["start"] < now + week.WEEK) & (sessions["activity"] == args.step)]
    open_case = s["case"].isin(set(weeks["fall"])).to_numpy()
    d = drawn["starts"]
    d = d[d["schritt"] == activities.index(args.step)]
    weight = 1 / np.maximum(drawn["suffixe"], 1)[d["zeile"]]
    table = pd.DataFrame({"tag": week.DAYS, "datum": [f"{monday + pd.Timedelta(days=k):%d.%m.}" for k in range(7)],
                          "tatsaechlich": np.bincount(day(s["start"][open_case], now), minlength=7), "psp": np.bincount(day(d["start"], now), weights=weight, minlength=7),
                          "neue_antraege": np.bincount(day(s["start"][~open_case], now), minlength=7)})
    # Nur Fälle, die das PSP im Training nicht gesehen hat
    test = weeks["fall"].isin(unseen).to_numpy()
    table["tatsaechlich_testfaelle"] = np.bincount(day(s["start"][s["case"].isin(set(weeks["fall"][test])).to_numpy()], now), minlength=7)
    table["psp_testfaelle"] = np.bincount(day(d["start"][test[d["zeile"]]], now), weights=weight[test[d["zeile"]]], minlength=7)
    name = "tage_" + args.step.removeprefix("W_").lower().replace(" ", "_")
    table.to_csv(out / f"{name}.csv", index=False)
    print(table.round(1).to_string(index=False), "\n", table.drop(columns=["tag", "datum"]).sum().round(1).to_dict())

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
    fig, ax = plt.subplots(figsize=(9, 5), dpi=160, facecolor="white")
    x, wide = np.arange(7), 0.38
    for shift, column, color, label in ((-0.2, "tatsaechlich", REAL, f"tatsächlich ({table['tatsaechlich'].sum():.0f})"), (0.2, "psp", PSP, f"PSP, am Sonntag vorhergesagt ({table['psp'].sum():.0f})")):
        ax.bar(x + shift, table[column], wide, color=color, label=label, zorder=2)
        for k, v in enumerate(table[column]):
            ax.text(k + shift, v + table[["tatsaechlich", "psp"]].to_numpy().max() * 0.012, f"{v:.0f}", ha="center", va="bottom", color=INK, fontsize=10)
    ax.set_xticks(x, [f"{t}\n{v}" for t, v in zip(table["tag"], table["datum"])])
    ax.set_ylabel("Starts am Tag", color=MUTED)
    ax.grid(axis="y", color="#e4e3df", lw=0.8, zorder=0)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, colors=MUTED)
    ax.legend(frameon=False, loc="upper right")
    fig.suptitle(f"{args.step.removeprefix('W_')}: Starts je Tag", x=0.02, ha="left", fontsize=14, weight="bold", color=INK)
    fig.text(0.02, 0.895, f"Stand Sonntag, {pd.Timestamp(args.sunday):%d.%m.%Y}, abends; nur die " + f"{len(weeks):,}".replace(",", ".") + " dann offenen Fälle", color=MUTED, fontsize=10.5)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    fig.savefig(out / f"{name}.png")


if __name__ == "__main__":
    main()
