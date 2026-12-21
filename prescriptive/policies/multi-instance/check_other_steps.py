"""
Muss bei A_- und O_-Schritten jemand zugeteilt werden? Echtes BPIC17-Log: je Aktivität, wer eingetragen ist und ob das Event während eines
W_-Schritts desselben Falls passiert, an dem dieselbe Person gerade arbeitet (Sessions wie in check_week_forecast.py).

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_other_steps.py --out results/andere_schritte.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_week_forecast import CASE

SYSTEM, NEAR = "User_1", 60.0  # Sekunden Abstand, der noch als "direkt vor oder nach einer Session" zählt


def actions(log, sessions, gap=600):
    """Events von Menschen außerhalb jedes W_-Schritts, zu Aktionen zusammengefasst (gleiche Person, gleicher Fall, höchstens gap Sekunden dazwischen)."""
    d = log[log["art"].eq("ohne_session")].sort_values([CASE, "sekunden"], kind="stable")
    new = (d[CASE] != d[CASE].shift()) | (d["person"] != d["person"].shift()) | (d["sekunden"] - d["sekunden"].shift() > gap)
    people = sessions.groupby("case")["resource"].agg(set)
    found = d.groupby(new.cumsum()).agg(fall=(CASE, "first"), person=("person", "first"), aktion=("concept:name", lambda x: " > ".join(dict.fromkeys(x))),
                                        sekunden=("sekunden", lambda x: x.max() - x.min()))
    # hat die Person im selben Fall irgendwann auch einen W_-Schritt bearbeitet?
    found["auch_w_schritt"] = [w in people.get(c, set()) for c, w in zip(found["fall"], found["person"])]
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    log, _, sessions, _, _ = week.load_weeks()
    busy = {case: (g["start"].to_numpy(), g["end"].to_numpy(), g["resource"].to_numpy()) for case, g in sessions.groupby("case")}
    person = log["org:resource"].where(log["org:resource"].map(lambda r: isinstance(r, str)))
    kind = np.full(len(log), "", dtype=object)
    for i, (case, t, who, name) in enumerate(zip(log[CASE], log["sekunden"], person, log["concept:name"])):
        if name.startswith("W_"):
            continue
        start, end, resource = busy.get(case, (np.array([]),) * 3)
        same = resource == who
        if who == SYSTEM:
            kind[i] = "system"
        elif ((start <= t) & (t <= end) & same).any():
            kind[i] = "in_eigener_session"
        elif ((start - NEAR <= t) & (t <= end + NEAR) & same).any():
            kind[i] = "direkt_daneben"
        elif ((start <= t) & (t <= end)).any():
            kind[i] = "in_fremder_session"
        else:
            kind[i] = "ohne_session"
    log = log.assign(art=kind, person=person)
    rows = []
    for name, g in log.groupby("concept:name"):
        human = g.loc[g["person"] != SYSTEM, "person"]
        n = human.value_counts()
        row = {"aktivitaet": name, "events": len(g), "faelle": g[CASE].nunique(), "lifecycles": "/".join(sorted(g["lifecycle:transition"].unique())), "mitarbeiter": len(n),
               "mitarbeiter_ab_30": int((n >= 30).sum()), "system": (g["person"] == SYSTEM).mean()}
        if not name.startswith("W_"):
            row |= {k: (g["art"] == k).mean() for k in ("in_eigener_session", "direkt_daneben", "in_fremder_session", "ohne_session")}
        else:
            s = sessions[sessions["activity"] == name]
            m = s.loc[s["resource"] != SYSTEM, "resource"].value_counts()
            row |= {"sessions": len(s), "mitarbeiter": len(m), "mitarbeiter_ab_30": int((m >= 30).sum()), "system": (s["resource"] == SYSTEM).mean(),
                    "dauer_min_median": ((s["end"] - s["start"]) / 60).median(), "dauer_min_mittel_bis_60": ((s["end"] - s["start"]) / 60).clip(upper=60).mean()}
        rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(out, index=False)
    other = log[~log["concept:name"].str.startswith("W_")]
    with pd.option_context("display.width", 260, "display.max_columns", 60, "display.max_rows", 100):
        print(table.round(3).to_string(index=False))
        print("\nAlle A_- und O_-Events:", len(other))
        print(other["art"].value_counts(normalize=True).round(4).to_string())
        print("ohne System:\n" + other.loc[other["art"] != "system", "art"].value_counts(normalize=True).round(4).to_string())

    found = actions(log, sessions)
    table = found.groupby("aktion").agg(anzahl=("fall", "size"), personen=("person", "nunique"), auch_w_schritt=("auch_w_schritt", "mean"), sekunden_median=("sekunden", "median")).sort_values("anzahl", ascending=False)
    table.to_csv(out.with_name("aktionen_ohne_w_schritt.csv"))
    print(f"\nAktionen außerhalb jedes W_-Schritts: {len(found):,} in {found['fall'].nunique():,} Fällen; zum Vergleich {len(sessions):,} Sessions\n" + table.head(15).round(2).to_string())
    for last in ("O_Accepted", "A_Accepted", "A_Denied", "A_Cancelled"):
        part = found[found["aktion"].str.split(" > ").map(lambda x: last in x)]
        print(f"mit {last}: {len(part):,} Aktionen, {part['person'].nunique()} Personen, davon auch W_-Schritt im Fall {part['auch_w_schritt'].mean():.2f}")
    offers = found[found["aktion"].str.contains("O_Create Offer") & ~found["aktion"].str.contains("A_Accepted")]
    print(f"neues Angebot ohne A_Accepted: {len(offers):,} Aktionen, {offers['person'].nunique()} Personen, davon auch W_-Schritt im Fall {offers['auch_w_schritt'].mean():.2f}")


if __name__ == "__main__":
    main()
