"""
Menge der Starts je 4-Stunden-Schicht der nächsten Woche: Vorhersage gegen Wirklichkeit (Frage des Nutzers, 14.12.2026).

Fasst je zwei 2-Stunden-Slots aus check_slot_totals.py zusammen: 1-5, 5-9, 9-13, 13-17, 17-21, 21-1 Uhr. Braucht nur results/woche/slots_je_woche.csv.
Abweichung = Summe |Vorhersage - Ist| / Summe Ist über alle 46 Sonntage und 42 Schichten.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python check_shift_totals.py --out results/woche
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

SHIFTS = ["1-5", "5-9", "9-13", "13-17", "17-21", "21-1"]
DAYS = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
FORECASTS = ["PSP roh", "PSP-Menge, übliche Verteilung", "PSP-Tag, übliche Uhrzeit", "nur üblich"]
MAIN = ["alle W_-Schritte", "W_Call after offers", "W_Validate application", "W_Call incomplete files", "W_Complete application"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    d = pd.read_csv(out / "slots_je_woche.csv")
    d["tag"], d["schicht"] = d["slot"] // 12, d["slot"] % 12 // 2
    s = d.groupby(["schritt", "sonntag", "tag", "schicht"], as_index=False)[["ist", *FORECASTS]].sum()
    if not np.isclose(s["ist"].sum(), d["ist"].sum()):
        raise ValueError("Summe geht beim Zusammenfassen verloren")
    rows = []
    for a in MAIN:
        g = s[s["schritt"] == a]
        work = g["schicht"].isin([2, 3, 4]) & (g["tag"] < 5)
        for f in FORECASTS:
            error = (g[f] - g["ist"]).abs()
            week = g.groupby("sonntag")[["ist", f]].sum()
            # ±25 %: nur Schichten an Werktagen 9-21 Uhr
            rows.append({"schritt": a, "vorhersage": f, "ist_je_woche": week["ist"].mean(), "vorhersage_je_woche": week[f].mean(), "abweichung_woche": (week[f] - week["ist"]).abs().sum() / week["ist"].sum(),
                         "abweichung_schicht": error.sum() / g["ist"].sum(), "abweichung_werktag_9_21": error[work].sum() / g.loc[work, "ist"].sum(),
                         "schichten_hoechstens_25_prozent_daneben": (error[work] <= 0.25 * g.loc[work, "ist"]).mean()})
        usual = g["nur üblich"].to_numpy()
        draws = np.random.default_rng(0).poisson(usual, (500, len(usual)))
        rows.append({"schritt": a, "vorhersage": "reiner Zufall (Poisson)", "abweichung_schicht": np.abs(draws - usual).sum() / draws.sum(),
                     "abweichung_werktag_9_21": np.abs(draws - usual)[:, work.to_numpy()].sum() / draws[:, work.to_numpy()].sum()})
    table = pd.DataFrame(rows)
    table.to_csv(out / "schicht_mengen.csv", index=False)
    mean = s[s["schritt"].isin(MAIN)].groupby(["schritt", "tag", "schicht"])[["ist", *FORECASTS]].mean().reset_index()
    mean.insert(3, "name", [f"{DAYS[t]} {SHIFTS[k]}" for t, k in zip(mean["tag"], mean["schicht"])])
    mean.to_csv(out / "schicht_mengen_mittlere_woche.csv", index=False)
    with pd.option_context("display.width", 230, "display.max_columns", 40, "display.max_rows", 200):
        print(table.round(2).to_string(index=False))
        g = mean[mean["schritt"] == MAIN[0]]
        print("\nalle W_, mittlere Woche, je Schichtart\n" + g.groupby("schicht")[["ist", *FORECASTS]].sum().round(0).set_axis(SHIFTS).to_string())
        print("\nalle W_, mittlere Woche, je Tag\n" + g.groupby("tag")[["ist", *FORECASTS]].sum().round(0).set_axis(DAYS).to_string())
        print("\nalle W_, mittlere Woche, Werktage 9-21\n" + g[g["schicht"].isin([2, 3, 4])][["name", "ist", *FORECASTS]].round(0).to_string(index=False))


if __name__ == "__main__":
    main()
