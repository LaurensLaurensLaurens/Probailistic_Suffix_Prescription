"""
Lohnt ein gemeinsames Budget an Abweichungen über alle Fälle statt einer Grenze je Entscheidung? Ohne neuen Lauf.

Gespeicherte Entscheidungen des v5-Laufs (Revision 04, 12 Seeds, nur erste Besuche), bewertet mit der wahren mittleren Wirkung je Gruppe aus den
Simulator-Experimenten (wie results_100k/cv4_v5_20261209/offline_varianten.py). Je Entscheidung gegen die Wahl der Bank:
- Grenze je Entscheidung: zeitbeste Option, außer sie bringt mehr als delta zusätzliche Abweichungen (bisher beste Regel)
- gemeinsamer Preis: kleinstes T + Preis x D. Ein Preis für alle Fälle; er ist die Lösung des gemeinsamen Budgets, wenn jede Entscheidung klein ist
- gemeinsamer Preis, gedämpft: T und D vorher um die Schätzunsicherheit zum Mittel aller Fälle am selben Wahlpunkt gezogen
- je Wahlpunkt fest: eine Option je Wahlpunkt, ohne PSP, zum selben Preis (aus der Wahrheit, also zu günstig für diese Regel)
- Orakel: gemeinsamer Preis mit der wahren Wirkung
Verglichen wird der Zeitgewinn bei gleich vielen Abweichungen wie die Bank (entlang Preis bzw. delta interpoliert), Streuung über Bootstrap der Seeds.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python check_shared_budget.py --truth <online_gegen_wahrheit.json> --out results/budget
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

RUN = Path(__file__).resolve().parents[1] / "uncertainty_policy/results/cv4v5_q3_12seeds_20261209"
PRICES = np.r_[0, np.geomspace(0.5, 200, 60)]  # Tage je Abweichung
DELTAS = np.r_[-1e-9, np.linspace(0, 0.8, 60), 9]


def group(p, amount, goal, kind, age):
    """Gruppen mit verschiedener Wirkung im Simulator v5 (wie offline_varianten.py)."""
    small = amount < 11000
    if p in ("annehmen_bei_konzept", "handle_leads"):
        return "Betrag < 11.000" if small else "Betrag >= 11.000"
    if p == "annehmen_nach_vervollstaendigung":
        return "Dauer >= 1 Tag" if age >= 1 else "< 1 Tag, Auto/Umschuldung" if goal in ("Car", "Existing loan takeover") else "< 1 Tag, anderer Zweck"
    if p == "channel+angebot_nachlegen":
        return "Dauer >= 1,71 Tage" if age >= 1.71 else "< 1,71 Tage, Betrag < 11.000" if small else "< 1,71 Tage, Betrag >= 11.000"
    return "Dauer >= 7 Tage" if age >= 7 else "< 7 Tage, Limit raise" if kind == "Limit raise" else "< 7 Tage, anderer Antragstyp"


def load(truth):
    """Eine Zeile je Entscheidung und Option."""
    true = {(w["point"], w["group"], w["observed"]): (w["T"], w["D"]) for w in json.loads(Path(truth).read_text())["wahrheit"]}
    rows = []
    for folder in sorted(RUN.glob("seed*"), key=lambda f: int(f.name[4:])):
        events = pd.read_pickle(folder / "online/events.pkl")
        events["t"] = pd.to_datetime(events["time:timestamp"]).astype("int64") / 1e9
        case = events.groupby("case:concept:name").agg(start=("t", "min"), amount=("case:RequestedAmount", "first"), goal=("case:LoanGoal", "first"), kind=("case:ApplicationType", "first"))
        index = {(i["raw_index"], i["variant"]): i["array_prefix"] for i in json.loads((folder / "online/audit/draw_index.json").read_text())}
        raw = np.load(folder / "online/audit/draws.npz")
        for k, d in enumerate(json.loads((folder / "online/audit/decisions.json").read_text())):
            if d["case"] not in case.index or d.get("visit", 1) != 1:
                continue
            c, p = case.loc[d["case"]], d["point"]
            name = group(p, c.amount, c.goal, c.kind, (d["time"] - c.start) / 86400)
            # Schätzfehler des Abstands zum Mittel der Optionen, direkt aus den Ziehungen: Streuung über die K Maskengruppen, je Gruppe gepaart
            noise = {}
            for what in "TD":
                m = np.stack([raw[index[d["raw_index"], o] + "_" + what].mean(1) for o in d["options"]])
                noise[what] = (m - m.mean(0)).var(1, ddof=1) / m.shape[1]
            for j, o in enumerate(d["options"]):
                s = d["summaries"][o]
                assert abs(raw[index[d["raw_index"], o] + "_T"].mean() - s["T"]["mean"]) < 1e-6
                rows.append({"seed": int(folder.name[4:]), "nr": f"{folder.name}_{k}", "punkt": p, "gruppe": name, "option": o, "bank": o == d["bank_drawn"],
                             "T": s["T"]["mean"], "D": s["D"]["mean"], "VT": d["V_T"][o], "VD": d["V_D"][o], "vT": noise["T"][j], "vD": noise["D"][j],
                             "wT": true[p, name, o][0], "wD": true[p, name, o][1]})
    return pd.DataFrame(rows)


def damped(x, what, noise):
    """Abstand zum Mittel der Optionen derselben Entscheidung, zum Mittel (Wahlpunkt, Option) gezogen: Anteil echte Streuung / gesamte Streuung."""
    own = x[what] - x.groupby("nr")[what].transform("mean")
    key = [x["punkt"], x["option"]]
    mean = own.groupby(key).transform("mean")
    total = ((own - mean) ** 2).groupby(key).transform("mean")
    keep = ((total - x[noise].groupby(key).transform("mean")) / total).clip(0, 1)
    return mean + keep * (own - mean), keep


def pick(x, value):
    """Je Entscheidung die Zeile mit dem kleinsten Wert."""
    return x.loc[value.groupby(x["nr"], sort=False).idxmin()]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    x = load(args.truth)
    x["Tg"], keep_t = damped(x, "T", "vT")
    x["Dg"], keep_d = damped(x, "D", "vD")
    bank = x[x["bank"]].set_index("nr")
    parts = x.assign(zeit=keep_t, abw=keep_d).groupby(["punkt", "option"])[["zeit", "abw"]].first()
    print("Behaltener Anteil je Wahlpunkt und Option\n" + parts.round(2).to_string())
    for label, name in (("ungedämpft", "T"), ("gedämpft", "Tg")):  # Zeitwirkung je Gruppe gegen die Wahrheit, je Option als Abstand zum Mittel
        own = lambda c: x[c] - x.groupby("nr")[c].transform("mean")
        print(f"Zeitunterschied der Optionen, {label}: Korrelation mit der Wahrheit {own(name).corr(own('wT')):.2f}; Abweichungen {own(name.replace('T', 'D')).corr(own('wD')):.2f}")
    print(f"{len(bank):,} Entscheidungen aus {x['seed'].nunique()} Seeds; behaltener Anteil der Unterschiede zwischen Fällen: Zeit {keep_t.mean():.2f}, Abweichungen {keep_d.mean():.2f}")

    def limit(delta):
        low = x["VD"] - x.groupby("nr")["VD"].transform("min")
        best = pick(x, x["VT"] + 1e-6 * x["VD"])
        bad = set(best.loc[low[best.index] > delta, "nr"])
        return pd.concat([best[~best["nr"].isin(bad)], pick(x[x["nr"].isin(bad)], (x["VD"] + 1e-6 * x["VT"])[x["nr"].isin(bad)])]) if bad else best

    at_point = x.groupby(["punkt", "option"])[["wT", "wD"]].transform("mean")
    families = {"Grenze je Entscheidung": (DELTAS, limit), "gemeinsamer Preis": (PRICES, lambda p: pick(x, x["T"] + p * x["D"])),
                "gemeinsamer Preis, gedämpft": (PRICES, lambda p: pick(x, x["Tg"] + p * x["Dg"])),
                "je Wahlpunkt fest (ohne PSP)": (PRICES, lambda p: pick(x, at_point["wT"] + p * at_point["wD"])), "Orakel": (PRICES, lambda p: pick(x, x["wT"] + p * x["wD"]))}
    seeds, curves, rows = np.arange(x["seed"].nunique()), {}, []
    size = bank.groupby("seed").size().reindex(seeds).to_numpy()
    for name, (grid, rule) in families.items():
        line = []
        for value in grid:
            chosen = rule(value).set_index("nr").reindex(bank.index)
            assert chosen["wT"].notna().all()
            diff = (chosen[["wT", "wD"]] - bank[["wT", "wD"]]).groupby(bank["seed"]).sum().reindex(seeds).to_numpy()
            line.append(diff)
            rows.append({"regel": name, "wert": value, "zeit": diff[:, 0].sum() / size.sum(), "abweichungen": diff[:, 1].sum() / size.sum()})
        curves[name] = np.stack(line)  # (Wert, Seed, Zeit/Abweichungen)
    pd.DataFrame(rows).to_csv(args.out / "kurven.csv", index=False)

    def at(name, use, budget):
        """Beste Zeit bei höchstens budget zusätzlichen Abweichungen: untere konvexe Hülle (zwei Werte dürfen gemischt werden)."""
        t, d = (curves[name][:, use].sum(1) / size[use].sum()).T
        fits = t[d <= budget].min(initial=np.inf)
        a, b = np.meshgrid(np.flatnonzero(d <= budget), np.flatnonzero(d > budget))
        if a.size:
            w = (budget - d[a]) / (d[b] - d[a])
            fits = min(fits, (t[a] + w * (t[b] - t[a])).min())
        return fits

    rng, table = np.random.default_rng(0), []
    draws = [rng.choice(seeds, len(seeds)) for _ in range(500)]
    for budget in (-0.03, 0.0, 0.03, 0.06, 0.10):
        boot = {name: np.array([at(name, use, budget) for use in draws]) for name in families}
        for name in families:
            gain = boot["Grenze je Entscheidung"] - boot[name]
            table.append({"budget": budget, "regel": name, "zeit": at(name, seeds, budget), "besser_als_grenze": at("Grenze je Entscheidung", seeds, budget) - at(name, seeds, budget),
                          "unten": np.nanquantile(gain, 0.025), "oben": np.nanquantile(gain, 0.975)})
    table = pd.DataFrame(table)
    table.to_csv(args.out / "gleiches_budget.csv", index=False)
    print("Zeitänderung je Entscheidung gegen die Bank (Tage, negativ = schneller) bei gleichem Budget an zusätzlichen Abweichungen je Entscheidung")
    print(table.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
