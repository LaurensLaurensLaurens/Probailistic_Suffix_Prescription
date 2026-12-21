"""
Wie viele der Schritte, die das PSP am Sonntagabend für die nächsten 30 Tage voraussagt, kommen in dieser Zeit wirklich?

Dieselben Sonntage, Testfälle und Regeln wie in check_week_forecast.py, nur ein längerer Zeitraum; 7, 14 und 21 Tage aus denselben Ziehungen.
Vorausgesagt ist ein Schritt im Fall, wenn er in mindestens der Hälfte der Suffixe im Zeitraum beginnt. Einzeln gezählt (je Vorkommen) ist der k-te
Beginn eines Schritts vorausgesagt, wenn mindestens die Hälfte der Suffixe k oder mehr Beginne hat.

Aufruf aus multi-instance/ (zieht zuerst, braucht dafür die GPU):
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_month_forecast.py --out results/monat
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_week_forecast import ANY, CASE

HORIZONS, MOST = (7, 14, 21, 30), 15


def real_starts(test, sessions, activities, days):
    """Zahl der Beginne je Fallwoche und Schritt im Zeitraum."""
    s = test[["fall", "jetzt"]].reset_index(names="zeile").merge(sessions[["case", "activity", "start"]], left_on="fall", right_on="case")
    s = s[(s["start"] >= s["jetzt"]) & (s["start"] < s["jetzt"] + days * 86400)]
    out = np.zeros((len(test), len(activities)), dtype=int)
    np.add.at(out, (s["zeile"], s["activity"].map({a: k for k, a in enumerate(activities)})), 1)
    return out


def drawn_starts(test, drawn, activities, days):
    """Zahl der Beginne je Fallwoche, Schritt und Suffix im Zeitraum; fehlende Suffixe haben keine."""
    d = drawn["starts"]
    d = d[d["start"].to_numpy() < test["jetzt"].to_numpy()[d["zeile"]] + days * 86400]
    out = np.zeros((len(test), len(activities), 100), dtype=np.int16)
    np.add.at(out, (d["zeile"], d["schritt"], d["suffix"]), 1)
    return out


def rates(p, y):
    said = p >= 0.5
    return {"kommt_vor": y.mean(), "vorausgesagt": int(said.sum()), "davon_kommt": y[said].mean() if said.any() else np.nan, "findet": said[y].mean() if y.any() else np.nan,
            "auc": week.auc(y, p), "brier_gewinn": 1 - ((p - y) ** 2).mean() / max(y.mean() * (1 - y.mean()), 1e-12)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    week.WEEK = 30 * 86400.0  # Zeitraum für case_weeks() und draw(); nicht beim Import setzen, sonst zählen andere Skripte 30 statt 7 Tage
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, activities, weeks = week.load_weeks()
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    path = out / "ziehungen.pkl"
    drawn = pd.read_pickle(path) if path.exists() else week.draw(log[log[CASE].isin(unseen)], test, activities, path)
    if len(drawn["suffixe"]) != len(test) or drawn["activities"] != activities:
        raise ValueError(f"{path} gehört zu anderen Fallwochen; löschen und neu ziehen")
    size = np.maximum(drawn["suffixe"], 1)
    print(f"{len(test):,} Fallwochen, Log endet {max(log['sekunden']) / 86400 - test['jetzt'].max() / 86400:.0f} Tage nach dem letzten Sonntag", flush=True)

    first = log.groupby(CASE)["sekunden"].first()
    rows, totals = [], []
    for days in HORIZONS:
        real, sample = real_starts(test, sessions, activities, days), drawn_starts(test, drawn, activities, days)
        for k, a in enumerate(activities + [ANY]):
            y, n = (real[:, k], sample[:, k]) if a != ANY else (real.sum(1), sample.sum(1))
            row = {"tage": days, "schritt": a, **rates((n > 0).sum(1) / size, y > 0)}
            for limit in (0.7, 0.9):
                sure = (n > 0).sum(1) / size >= limit
                row |= {f"ab{int(100 * limit)}_vorausgesagt": int(sure.sum()), f"ab{int(100 * limit)}_davon_kommt": (y[sure] > 0).mean() if sure.any() else np.nan}
            # je Vorkommen: k-ter Beginn im Zeitraum
            said = np.stack([(n >= j).sum(1) / size >= 0.5 for j in range(1, MOST + 1)], axis=1)
            came = np.stack([y >= j for j in range(1, MOST + 1)], axis=1)
            row |= {"einzeln_vorausgesagt": int(said.sum()), "einzeln_davon_kommt": came[said].mean() if said.any() else np.nan, "einzeln_findet": said[came].mean() if came.any() else np.nan}
            rows.append(row)
            if a != ANY:
                g = pd.DataFrame({"jetzt": test["jetzt"], "ist": y, "psp": n.sum(1) / size}).groupby("jetzt").sum()
                s = sessions[sessions["activity"] == a]
                new = np.mean([(s.loc[m, "case"].map(first) >= now).mean() for now in week.cutoffs() if (m := (s["start"] >= now) & (s["start"] < now + days * 86400)).any()])
                totals.append({"tage": days, "schritt": a, "starts_ist": g["ist"].mean(), "starts_psp": g["psp"].mean(), "abweichung": (g["psp"] - g["ist"]).abs().sum() / max(g["ist"].sum(), 1), "starts_neuer_faelle": new})
    table, totals = pd.DataFrame(rows), pd.DataFrame(totals)
    table.to_csv(out / "je_schritt.csv", index=False)
    totals.to_csv(out / "summe.csv", index=False)

    other = week.baselines(train.assign(**{f"ist_{ANY}": train[[f"ist_{a}" for a in activities]].sum(axis=1)}), test, activities + [ANY])
    real = real_starts(test, sessions, activities, 30)
    compare = pd.DataFrame([{"schritt": a, "verfahren": name, **rates(np.broadcast_to(other[f"{name}_{a}"].to_numpy(float), len(test)), (real[:, k] if a != ANY else real.sum(1)) > 0)}
                            for k, a in enumerate(activities + [ANY]) for name in ("letztes", "boosting")])
    compare.to_csv(out / "vergleich_30_tage.csv", index=False)
    with pd.option_context("display.width", 230, "display.max_columns", 60, "display.max_rows", 200):
        for frame in (table.sort_values(["schritt", "tage"]), compare, totals.sort_values(["schritt", "tage"])):
            print(frame.round(3).to_string(index=False) + "\n")


if __name__ == "__main__":
    main()
