"""
7-Tage-Voraussage für jede einzelne Belegung eines Mitarbeiters (jedes start/resume eines W_-Schritts), je Schritt und für alle zusammen.

Nutzt die Ziehungen aus check_month_forecast.py (results/monat/ziehungen.pkl). Die k-te Belegung eines Schritts im Fall ist vorausgesagt, wenn
mindestens die Hälfte der Suffixe k oder mehr davon in den nächsten 7 Tagen hat. Vergleich für die Wochensumme: offene Fälle mal Durchschnitt je
offenem Fall bei den Trainingsfällen.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_week_bindings.py --out results/woche/belegungen.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_month_forecast as month
import check_week_forecast as week
from check_week_forecast import CASE

DAYS = 7


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    drawn = pd.read_pickle(out.parents[1] / "monat/ziehungen.pkl")
    if len(drawn["suffixe"]) != len(test) or drawn["activities"] != activities:
        raise ValueError("Ziehungen und Fallwochen passen nicht zusammen")
    size = np.maximum(drawn["suffixe"], 1)
    real, sample = month.real_starts(test, sessions, activities, DAYS), month.drawn_starts(test, drawn, activities, DAYS)
    usual = month.real_starts(train, sessions, activities, DAYS).mean(0)
    first = log.groupby(CASE)["sekunden"].first()
    most = int(max(real.max(), sample.max()))
    said = np.stack([(sample >= j).sum(2) / size[:, None] >= 0.5 for j in range(1, most + 1)], axis=2)
    came = np.stack([real >= j for j in range(1, most + 1)], axis=2)

    def row(name, k):
        y, p = real[:, k].sum(1), sample[:, k].sum((1, 2)) / size
        g = pd.DataFrame({"jetzt": test["jetzt"], "ist": y, "psp": p, "ueblich": usual[k].sum()}).groupby("jetzt").sum()
        s = sessions[sessions["activity"].isin([activities[i] for i in k])]
        inside = [s[(s["start"] >= now) & (s["start"] < now + DAYS * 86400)] for now in week.cutoffs()]
        a, b = said[:, k], came[:, k]
        any_said, any_came = a[:, :, 0], b[:, :, 0]
        return {"schritt": name, "belegungen_ist": int(y.sum()), "vorausgesagt": int(a.sum()), "davon_kommt": (a & b).sum() / max(a.sum(), 1), "gefunden": (a & b).sum() / max(b.sum(), 1),
                "fall_vorausgesagt": int(any_said.sum()), "fall_davon_kommt": (any_said & any_came).sum() / max(any_said.sum(), 1), "fall_gefunden": (any_said & any_came).sum() / max(any_came.sum(), 1),
                "je_woche_ist": g["ist"].mean(), "je_woche_psp": g["psp"].mean(), "abweichung_psp": (g["psp"] - g["ist"]).abs().sum() / max(g["ist"].sum(), 1),
                "abweichung_ueblich": (g["ueblich"] - g["ist"]).abs().sum() / max(g["ist"].sum(), 1),
                "anteil_neuer_antraege": sum((x["case"].map(first) >= now).sum() for x, now in zip(inside, week.cutoffs())) / max(sum(len(x) for x in inside), 1)}

    table = pd.DataFrame([row(a, [k]) for k, a in enumerate(activities)] + [row("alle W_-Schritte", list(range(len(activities))))])
    table.to_csv(out, index=False)
    with pd.option_context("display.width", 230, "display.max_columns", 40):
        print(f"{len(test):,} Fallwochen")
        print(table.round(3).to_string(index=False))

        # Was wird aus den Voraussagen, und wie genau sind die sichereren?
        share = np.stack([(sample >= j).sum(2) / size[:, None] for j in range(1, most + 1)], axis=2)
        later = {days: np.stack([month.real_starts(test, sessions, activities, days) >= j for j in range(1, most + 1)], axis=2) for days in (14, 30, 400)}
        rows = []
        for name, k in [(a, [i]) for i, a in enumerate(activities)] + [("alle W_-Schritte", list(range(len(activities))))]:
            for limit in (0.5, 0.6, 0.7, 0.8, 0.9):
                use = share[:, k] >= limit
                if use.sum() >= 20:
                    rows.append({"schritt": name, "ab_wkt": limit, "vorausgesagt": int(use.sum()), "psp_sagt_im_mittel": share[:, k][use].mean(), "kommt_7_tage": came[:, k][use].mean(),
                                 **{f"kommt_{d}_tage": later[d][:, k][use].mean() for d in later}, "gefunden": (use & came[:, k]).sum() / came[:, k].sum()})
        sure = pd.DataFrame(rows)
        sure.to_csv(out.with_name("belegungen_sicherheit.csv"), index=False)
        print("\nVoraussagen für 7 Tage nach Sicherheit; 400 Tage heißt: irgendwann bis Logende\n" + sure.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
