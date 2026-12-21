"""
Zerlegt die Durchlaufzeit der Läufe von simulate_staff_week.py --events (Frage des Nutzers, 19.12.2026): Wieso sinkt sie, obwohl Fälle länger auf
Mitarbeiter warten?

Jeder Abstand zwischen zwei Events eines Falls gehört zu genau einem Teil, die Summe je Fall ist die Durchlaufzeit:
- warten:  Warten auf einen Mitarbeiter (wartezeiten.csv.gz), Teil des Abstands vor start/resume
- pause:   Rest des Abstands vor start/resume einer W_-Session (gezogene Pause bzw. Warteschlange, meist Kunde)
- arbeit:  Abstand vor einem Event, während eine W_-Session offen ist
- sonst:   übrige Abstände (A_/O_-Events ohne offene Session, W_-Events ohne Session wie schedule, withdraw, ate_abort; hier steckt die 30-Tage-Frist)

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python decompose_staff_sim.py --runs results/einsatz_sim_events --old results/einsatz_sim
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from evaluate_staff_sim import HI, LO, cluster_ci

CASE, DAY = "case:concept:name", 86400.0
OPENING, CLOSING = ("start", "resume"), ("suspend", "complete", "ate_abort", "withdraw")
PARTS = ["warten", "pause", "arbeit", "sonst"]


def load(folder):
    e = pd.read_pickle(folder / "events.pkl")[[CASE, "concept:name", "lifecycle:transition", "org:resource", "time:timestamp"]].reset_index(drop=True)
    e["sekunden"] = (pd.to_datetime(e.pop("time:timestamp")) - pd.Timestamp("1970-01-01")) / pd.Timedelta(seconds=1)
    first = e.groupby(CASE)["sekunden"].transform("min")
    e = e[(first >= LO) & (first < HI)].copy()
    e["nr"] = np.arange(len(e))
    e = e.sort_values([CASE, "nr"], kind="stable").reset_index(drop=True)
    new = (e[CASE] != e[CASE].shift()).to_numpy()
    gap = np.where(new, 0.0, e["sekunden"] - e["sekunden"].shift())
    act, life = e["concept:name"].to_numpy(), e["lifecycle:transition"].to_numpy()
    opens = np.array([a.startswith("W_") and l in OPENING for a, l in zip(act, life)])
    part, running = [], set()
    for i in range(len(e)):
        if new[i]:
            running = set()
        # Ein zweites start/resume derselben offenen Session braucht keinen Mitarbeiter und zählt als Arbeit
        part.append("pause" if opens[i] and act[i] not in running else "arbeit" if running else "sonst")
        if opens[i]:
            running.add(act[i])
        elif life[i] in CLOSING:
            running.discard(act[i])
    e["teil"], e["abstand"], e["warten"] = part, gap / DAY, 0.0
    w = pd.read_csv(folder / "wartezeiten.csv.gz")
    w = w[w["seconds"] > 0]
    w = w[w["case"].isin(set(e[CASE]))]
    e["schluessel"] = e[CASE] + "|" + e["concept:name"] + "|" + e["lifecycle:transition"]
    # Wartezeiten je Fall und Event-Art stehen in zeitlicher Reihenfolge; zuordnen über den größten passenden Abstand ist nicht nötig, nur die Summe zählt
    per_key = (w.assign(schluessel=w["case"] + "|" + w["activity"] + "|" + w["lifecycle"]).groupby("schluessel")["seconds"].sum() / DAY)
    gaps = e.loc[e["teil"] == "pause"].groupby("schluessel")["abstand"].transform("sum")
    share = (e["schluessel"].map(per_key) / gaps).where(gaps > 0)
    e.loc[e["teil"] == "pause", "warten"] = (e["abstand"] * share).fillna(0.0)
    over = (e["warten"] > e["abstand"] + 1e-6).mean()
    if over > 0.001:
        print(f"Achtung {folder.name}: {over:.2%} der Abstände kürzer als ihr Warten")
    return e


def per_case(e):
    out = pd.DataFrame({"warten": e.groupby(CASE)["warten"].sum()})
    for part in ("pause", "arbeit", "sonst"):
        x = e[e["teil"] == part]
        out[part] = (x["abstand"] - x["warten"]).groupby(x[CASE]).sum()
    out = out.fillna(0.0)
    out["dlz"] = e.groupby(CASE)["sekunden"].agg(lambda s: (s.max() - s.min()) / DAY)
    out["erstes"] = e.groupby(CASE)["sekunden"].min()
    acts = e.groupby(CASE)["concept:name"].agg(set)
    out["ausgang"] = ["angenommen" if "A_Pending" in a else "abgelehnt" if "A_Denied" in a else "storniert" if "A_Cancelled" in a else "offen" for a in acts]
    out["angebote"] = (e["concept:name"] == "O_Created").groupby(e[CASE]).sum()
    opening = e["teil"] == "pause"
    out["pausen"] = opening.groupby(e[CASE]).sum()
    out["mitarbeiter"] = e[opening].groupby(CASE)["org:resource"].nunique()
    return out.fillna({"mitarbeiter": 0})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--old", type=Path, required=True)
    args = parser.parse_args()
    rng = np.random.default_rng(0)
    cases, kinds = {}, []
    for folder in sorted(p for p in args.runs.iterdir() if (p / "events.pkl").exists()):
        e = load(folder)
        c = per_case(e)
        old = pd.read_csv(args.old / folder.name / "faelle.csv.gz").set_index(CASE)["dlz_tage"].reindex(c.index)
        same = (old - c["dlz"]).abs().lt(1e-6).mean()
        seed, name = int(folder.name[1]), folder.name[3:]
        print(f"{folder.name}: {len(c):,} Fälle, gleiche Durchlaufzeit wie im ersten Lauf {same:.2%}, Summe der Teile − DLZ {(c[PARTS].sum(axis=1) - c['dlz']).abs().max():.1e}")
        cases[seed, name] = c
        x = e.assign(netto=e["abstand"] - e["warten"], art=e["concept:name"] + "|" + e["lifecycle:transition"] + " (" + e["teil"] + ")")
        t = x.groupby("art")["netto"].agg(["size", "sum"])
        kinds.append(pd.DataFrame({"lauf": name, "seed": seed, "art": t.index, "je_fall": t["size"].to_numpy() / len(c), "tage_je_fall": t["sum"].to_numpy() / len(c)}))
        del e, x
    names = list(dict.fromkeys(n for _, n in cases))
    seeds = sorted({s for s, _ in cases})
    cols = PARTS + ["dlz", "angebote", "pausen", "mitarbeiter"]
    means = pd.DataFrame({n: pd.concat([cases[s, n] for s in seeds])[cols].mean() for n in names}).T
    print("\nMittel je Fall (Tage)\n" + means.round(3).to_string())
    for base in ("ist", "alle"):
        rows = []
        for n in names:
            if n in ("ist", "alle"):
                continue
            row = {"lauf": n}
            for col in cols:
                d, k = [], []
                for s in seeds:
                    a, b = cases[s, n], cases[s, base]
                    i = a.index.intersection(b.index)
                    d.append((a.loc[i, col] - b.loc[i, col]).to_numpy(dtype=float))
                    k.append(s * 1000 + ((a.loc[i, "erstes"] - LO) // (7 * DAY)).astype(int).to_numpy())
                m, lo, hi = cluster_ci(np.concatenate(d), np.concatenate(k), rng)
                row[col] = f"{m:+.2f} ({lo:+.2f} bis {hi:+.2f})"
            rows.append(row)
        print(f"\nUnterschied zu {base} je Fall\n" + pd.DataFrame(rows).T.to_string(header=False))
    mix = []
    for n in names:
        c = pd.concat([cases[s, n] for s in seeds])
        g = c.groupby("ausgang")["dlz"]
        mix.append({"lauf": n, **{f"{a} Anteil": len(x) / len(c) for a, x in g}, **{f"{a} DLZ": x.mean() for a, x in g}})
    print("\nAusgang\n" + pd.DataFrame(mix).round(4).to_string(index=False))
    kinds = pd.concat(kinds).groupby(["lauf", "art"])[["je_fall", "tage_je_fall"]].sum() / len(seeds)
    wide = kinds["tage_je_fall"].unstack("lauf").fillna(0.0)
    count = kinds["je_fall"].unstack("lauf").fillna(0.0)
    control, plans = [n for n in names if n in ("ist", "alle")], [n for n in names if n not in ("ist", "alle")]
    table = pd.DataFrame({"tage_kontrolle": wide[control].mean(axis=1), **{f"d_{n}": wide[n] - wide[control].mean(axis=1) for n in plans}, "d_alle-ist": wide["alle"] - wide["ist"],
                          "anzahl_kontrolle": count[control].mean(axis=1), "anzahl_plaene": count[plans].mean(axis=1)})
    order = table[[f"d_{n}" for n in plans]].mean(axis=1).abs().sort_values(ascending=False).index[:18]
    print("\nAbstände vor welchem Event ändern sich am meisten (Tage je Fall, ohne Warten auf Mitarbeiter)\n" + table.loc[order].round(3).to_string())
    table.to_csv(args.runs / "zerlegung_je_event.csv")
    pd.concat([c.assign(lauf=n, seed=s) for (s, n), c in cases.items()]).to_csv(args.runs / "zerlegung_je_fall.csv.gz")


if __name__ == "__main__":
    main()
