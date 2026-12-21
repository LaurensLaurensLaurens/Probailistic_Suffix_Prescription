"""
Ändern sich die Arbeitszeiten der Mitarbeiter im Lauf des Jahres, und wie verschieden sind sie untereinander? (Frage des Nutzers, 15.12.2026)

Grundlage: Schichten aus check_shift_length.py (results/schichten/schichten.csv): erstes bis letztes Event eines Mitarbeiters am Tag, ohne User_1, Tage mit mindestens 5 Events.
Nur Mitarbeiter mit mindestens 50 solchen Tagen. Vergleiche:
- Streuung von Beginn, Ende und Länge zerlegt in: zwischen Mitarbeitern, zwischen Monaten desselben Mitarbeiters, von Tag zu Tag im Monat.
  Zum Vergleich dieselbe Zerlegung mit zufälligen „Monaten“ gleicher Größe (Tage je Mitarbeiter gemischt): so viel Monatsstreuung macht schon der Zufall.
- Je Mitarbeiter erste gegen zweite Hälfte seiner Tage (zeitlich), gegen gerade gegen ungerade Kalenderwochen (Zufallsmaß).
- Hauptschichtart je Quartal (Quartale mit mindestens 15 Tagen).

Aufruf aus multi-instance/ (Sekunden):
    ../../../process-simulation-engine/.venv/bin/python check_schedule_stability.py --out results/schichten
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

LEAST, HALF, QUARTER = 50, 25, 15
TYPES = ["ganzer Tag", "Vormittag", "Nachmittag", "Nachmittag bis Abend", "Abend"]
WHO = "org:resource"


def profile(g):
    """Kennzahlen einer Menge von Schichttagen."""
    weeks = g["woche"].nunique()
    return {"tage": len(g), "beginn": g["beginn"].median(), "ende": g["ende"].median(), "dauer": g["dauer"].median(), "tage_je_woche": len(g) / weeks,
            **{f"art_{t}": (g["art"] == t).mean() for t in TYPES}, **{f"wt_{k}": (g["wochentag"] == k).mean() for k in range(7)}}


def gap(a, b):
    """Unterschied zweier Profile: Zeiten in Stunden, Mischungen als Gesamtvariationsabstand (0 gleich, 1 ganz verschieden)."""
    tv = lambda prefix: 0.5 * sum(abs(a[c] - b[c]) for c in a if c.startswith(prefix))
    return {"beginn_h": abs(a["beginn"] - b["beginn"]), "ende_h": abs(a["ende"] - b["ende"]), "dauer_h": abs(a["dauer"] - b["dauer"]),
            "tage_je_woche": abs(a["tage_je_woche"] - b["tage_je_woche"]), "art_tv": tv("art_"), "wochentag_tv": tv("wt_")}


def decompose(d, group):
    """Varianzanteile: Mitarbeiter | Gruppe im Mitarbeiter | Tag in der Gruppe (Stunden², Gewicht je Tag)."""
    rows = {}
    for x in ("beginn", "ende", "dauer"):
        e = d.groupby(WHO)[x].transform("mean")
        m = d.groupby([WHO, group])[x].transform("mean")
        parts = {"mitarbeiter": ((e - d[x].mean()) ** 2).mean(), "monat": ((m - e) ** 2).mean(), "tag": ((d[x] - m) ** 2).mean()}
        total = sum(parts.values())
        rows[x] = {"sd_gesamt_h": np.sqrt(total), **{f"anteil_{k}": v / total for k, v in parts.items()}}
    return pd.DataFrame(rows).T


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    d = pd.read_csv(out / "schichten.csv", parse_dates=["tag"])
    d["woche"], d["monat"], d["quartal"] = d["tag"].dt.to_period("W"), d["tag"].dt.to_period("M"), d["tag"].dt.to_period("Q")
    n = d.groupby(WHO).size()
    d = d[d[WHO].isin(n[n >= LEAST].index)].sort_values([WHO, "tag"]).reset_index(drop=True)
    print(f"{d[WHO].nunique()} Mitarbeiter mit mindestens {LEAST} Tagen ({len(d):,} Tage, {len(d) / n.sum():.0%} aller Schichttage)")

    # 1. Wie verschieden sind die Mitarbeiter untereinander?
    people = pd.DataFrame({w: profile(g) for w, g in d.groupby(WHO)}).T
    people["hauptart"] = people[[f"art_{t}" for t in TYPES]].astype(float).idxmax(axis=1).str[4:]
    people["hauptart_anteil"] = people[[f"art_{t}" for t in TYPES]].astype(float).max(axis=1)
    span = d.groupby(WHO)["tag"].agg(["min", "max"])
    people["erster_tag"], people["letzter_tag"] = span["min"].dt.date, span["max"].dt.date
    people["monate_aktiv"] = d.groupby(WHO)["monat"].nunique()
    people.to_csv(out / "stabilitaet_mitarbeiter.csv")
    num = people.drop(columns=["hauptart", "erster_tag", "letzter_tag"]).astype(float)
    spread = num[["beginn", "ende", "dauer", "tage_je_woche", "hauptart_anteil", "art_ganzer Tag", "art_Abend", "wt_5", "monate_aktiv"]].quantile([0.1, 0.25, 0.5, 0.75, 0.9]).T

    # 2. Varianzzerlegung, Monate gegen zufällige Gruppen gleicher Größe
    rng = np.random.default_rng(0)
    d["zufall"] = d.groupby(WHO)["monat"].transform(lambda s: rng.permutation(s.to_numpy()))
    parts = pd.concat({"Monate": decompose(d, "monat"), "zufällige Gruppen": decompose(d, "zufall")})

    # 3. Erste gegen zweite Hälfte, gegen gerade/ungerade Wochen
    rows = []
    for w, g in d.groupby(WHO):
        first, second = g.iloc[: len(g) // 2], g.iloc[len(g) // 2:]
        odd = g["tag"].dt.isocalendar().week.to_numpy() % 2 == 1
        if min(len(first), len(second), odd.sum(), (~odd).sum()) < HALF:
            continue
        rows.append({WHO: w, "vergleich": "erste gegen zweite Hälfte", **gap(profile(first), profile(second))})
        rows.append({WHO: w, "vergleich": "gerade gegen ungerade Wochen", **gap(profile(g[odd]), profile(g[~odd]))})
    halves = pd.DataFrame(rows)
    halves.to_csv(out / "stabilitaet_haelften.csv", index=False)
    cols = ["beginn_h", "ende_h", "dauer_h", "tage_je_woche", "art_tv", "wochentag_tv"]
    summary = halves.groupby("vergleich")[cols].agg(["median", lambda s: s.quantile(0.9)])
    summary.columns = [f"{c}_{'median' if k == 'median' else 'p90'}" for c, k in summary.columns]
    big = halves.assign(beginn_ueber_1h=halves["beginn_h"] > 1, ende_ueber_1h=halves["ende_h"] > 1, art_ueber_03=halves["art_tv"] > 0.3).groupby("vergleich")[["beginn_ueber_1h", "ende_ueber_1h", "art_ueber_03"]].mean()
    paired = halves.pivot(index=WHO, columns="vergleich", values="art_tv")

    # 4. Hauptschichtart je Quartal
    def switches(column):
        q = d.groupby([WHO, column]).filter(lambda g: len(g) >= QUARTER).groupby([WHO, column])["art"].agg(lambda s: s.value_counts().idxmax()).unstack()
        q = q[q.notna().sum(1) >= 2]
        return q.apply(lambda r: r.dropna().nunique() > 1, axis=1)
    changed, chance = switches("quartal"), []
    for _ in range(20):  # Quartale zufällig über die Tage des Mitarbeiters verteilt, gleiche Größen
        d["zufallsquartal"] = d.groupby(WHO)["quartal"].transform(lambda s: rng.permutation(s.to_numpy()))
        chance.append(switches("zufallsquartal").mean())
    chance = np.mean(chance)

    # Beispiele mit dem größten Wechsel
    top = halves[halves["vergleich"] == "erste gegen zweite Hälfte"].nlargest(6, "art_tv")[WHO]
    examples = []
    for w in top:
        g = d[d[WHO] == w]
        for name, part in (("1. Hälfte", g.iloc[: len(g) // 2]), ("2. Hälfte", g.iloc[len(g) // 2:])):
            p = profile(part)
            examples.append({WHO: w, "teil": name, "von": part["tag"].min().date(), "bis": part["tag"].max().date(), "tage": p["tage"], "beginn": p["beginn"], "ende": p["ende"],
                             "tage_je_woche": p["tage_je_woche"], **{t: p[f"art_{t}"] for t in TYPES}})
    examples = pd.DataFrame(examples)
    examples.to_csv(out / "stabilitaet_beispiele.csv", index=False)

    with pd.option_context("display.width", 230, "display.max_columns", 40):
        print("ERGEBNIS\n1. Unterschiede zwischen Mitarbeitern (P10 / P25 / Median / P75 / P90 über Mitarbeiter)\n" + spread.round(2).to_string())
        print("Hauptschichtart\n" + people["hauptart"].value_counts().to_string())
        print("\n2. Varianzzerlegung (Stunden)\n" + parts.round(3).to_string())
        print(f"\n3. Hälften, {halves[WHO].nunique()} Mitarbeiter\n" + summary.round(2).T.to_string())
        print("Anteil Mitarbeiter mit großem Unterschied\n" + big.round(3).T.to_string())
        print(f"Schichtart-Abstand zeitlich größer als zufällig: {(paired['erste gegen zweite Hälfte'] > paired['gerade gegen ungerade Wochen']).mean():.0%} der Mitarbeiter")
        print(f"\n4. Quartale: {len(changed)} Mitarbeiter mit mindestens 2 Quartalen zu je {QUARTER}+ Tagen; Hauptschichtart wechselt bei {changed.mean():.0%}, mit zufälligen Quartalen gleicher Größe {chance:.0%} (Mittel aus 20)")
        print("\nBeispiele\n" + examples.round(2).to_string(index=False))
    parts.to_csv(out / "stabilitaet_varianz.csv")
    summary.to_csv(out / "stabilitaet_haelften_zusammenfassung.csv")


if __name__ == "__main__":
    main()
