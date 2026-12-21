"""
Trifft das PSP mit Kalender-Zeit (Uhrzeit und Wochentag im Zeit-Decoder, Tag und Stunde statt Normalverteilung; Probelauf mit 3 Epochen, 14.12.2026) die Starts
der W_-Schritte besser? Gleiche 46 Sonntage, Testfälle, Maße und 100 Suffixe wie check_clock_input.py; zum Vergleich ZZ-TF1 (Ausgangsnetz) und das einfache Ziehmodell.
Dazu die Restzeit bis zum Fallende ab 3.000 zufälligen Fallwochen, altes und neues PSP.

Aufruf aus multi-instance/ (GPU; je Stand einige Minuten, schon gezogene Stände werden wiederverwendet):
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_calendar_psp.py --out results/kalender [--epochs 1 2 3]
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_clock_input import DAY, SPAN, Walker, evaluate
from check_week_forecast import CASE

RUN = week.FOLDER.parents[1] / "scripts/results_100k/kalender_zeit_20261214"
PREFIXES = 3000


def remaining(sampler, log, rows):
    """Je Fallwoche 100 Restzeiten in Tagen ab Sonntag (nan: zu wenige Suffixe)."""
    from batch_allocation.contracts import CaseState
    from batch_allocation.sessions import observed
    cases = {c: g for c, g in log[log[CASE].isin(set(rows["fall"]))].groupby(CASE, sort=False)}
    out = np.full((len(rows), 100), np.nan)
    for now, part in rows.groupby("jetzt"):
        jobs = []
        for case, n in zip(part["fall"], part["events"]):
            g = cases[case]
            prefix = tuple(g.drop(columns="sekunden").iloc[:n].to_dict("records"))
            jobs.append((CaseState(case, prefix, float(g["sekunden"].iloc[n - 1]), observed(prefix)[0], ()), 100))
        for line, (draws, _) in zip(part.index, sampler._fill(jobs, float(now))):
            for k, (events, _) in enumerate(draws):
                out[line, k] = ((events[-1][1] if events else now) - now) / DAY
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--epochs", type=int, nargs="+", default=[1, 2, 3])
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, activities, weeks = week.load_weeks()
    test = weeks[weeks["fall"].isin(unseen)].reset_index(drop=True)
    cut = lambda d: {**d, "starts": d["starts"][d["starts"]["start"] - test["jetzt"].to_numpy()[d["starts"]["zeile"]] < SPAN]}
    old = pd.read_pickle(out.parent / "monat/ziehungen.pkl")
    week.WEEK = 30 * DAY  # Zeitraum für draw()
    from calendar_sampler import CalendarSampler
    drawn, path = {"PSP": cut(old)}, lambda k: RUN / f"checkpoints/ep{k:03d}"
    for k in args.epochs:
        file = out / f"ziehungen_ep{k}.pkl"
        drawn[f"Kalender ep{k}"] = cut(pd.read_pickle(file) if file.exists() else
                                       week.draw(log[log[CASE].isin(unseen)], test, activities, file, seen_ok=True, make=lambda config, k=k: CalendarSampler(config, path(k))))
    week.WEEK = 7 * DAY
    for name, d in drawn.items():
        if len(d["suffixe"]) != len(test) or d["activities"] != activities:
            raise ValueError(f"{name}: Ziehungen passen nicht zu den Fallwochen")
    print({name: f"ohne Suffix {(d['suffixe'] == 0).sum()}" for name, d in drawn.items()}, flush=True)
    drawn["einfaches Modell"] = Walker(log[~log[CASE].isin(unseen)], True, False).draw(test, {a: k for k, a in enumerate(activities)}, np.random.default_rng(0))
    table, single = evaluate(drawn, test, sessions, unseen, activities)
    table.to_csv(out / "vergleich.csv", index=False)
    with pd.option_context("display.width", 230, "display.max_columns", 40, "display.max_rows", 200):
        print(table.round(3).to_string(index=False), flush=True)

    # gepaart gegen ZZ-TF1, Fälle neu gezogen
    rng, last, rows = np.random.default_rng(0), f"Kalender ep{args.epochs[-1]}", []
    b = single["beginne"]
    for what, fall, gain in (("Fehler in Tagen", b["fall"], (b[last] - b["tage"]).abs() - (b["PSP"] - b["tage"]).abs()),
                             ("richtige Schicht", single["fall_schicht"], single["schicht"][last].astype(float) - single["schicht"]["PSP"])):
        c = pd.Series(np.asarray(gain)).groupby(np.asarray(fall)).agg(["sum", "size"]).to_numpy()
        boot = [(v := c[rng.integers(0, len(c), len(c))].sum(0))[0] / v[1] for _ in range(1000)]
        rows.append({"groesse": what, "minus_PSP": np.mean(gain), "unten": np.quantile(boot, 0.025), "oben": np.quantile(boot, 0.975)})
    paired = pd.DataFrame(rows)
    paired.to_csv(out / "gepaart.csv", index=False)
    print(f"{last} gegen PSP\n" + paired.round(3).to_string(index=False), flush=True)

    # Restzeit bis zum Fallende
    import torch
    from batch_allocation.config import load_config
    from batch_allocation.sampler import SuffixSampler
    pick = test.sample(PREFIXES, random_state=0).reset_index(drop=True)
    end = log.groupby(CASE)["sekunden"].max()
    true, rows = ((end.reindex(pick["fall"]).to_numpy() - pick["jetzt"]) / DAY).clip(lower=0).to_numpy(), []
    config = load_config(base_events=250, max_extra_events=0)
    values = {}
    for name, make in (("PSP", lambda: SuffixSampler(config)), (last, lambda: CalendarSampler(config, path(args.epochs[-1])))):
        torch.manual_seed(0)
        values[name] = remaining(make(), log, pick)
    good = np.all([(~np.isnan(v)).sum(1) >= 50 for v in values.values()], axis=0)
    for name, v in values.items():
        v, y = v[good], true[good]
        low, high = np.nanquantile(v, [0.1, 0.9], axis=1)
        spread = np.array([np.abs(np.subtract.outer(x := r[~np.isnan(r)], x)).sum() / (len(x) * (len(x) - 1)) for r in v])
        crps = np.nanmean(np.abs(v - y[:, None]), axis=1) - 0.5 * spread
        rows.append({"modell": name, "fallwochen": int(good.sum()), "echt": y.mean(), "gezogen": np.nanmean(v), "fehler_median": np.abs(np.nanmedian(v, axis=1) - y).mean(), "crps": crps.mean(),
                     "in_P10_P90": ((y >= low) & (y <= high)).mean(), "korrelation": pd.Series(np.nanmean(v, axis=1)).corr(pd.Series(y), method="spearman")})
    rest = pd.DataFrame(rows)
    rest.to_csv(out / "restzeit.csv", index=False)
    print("Restzeit in Tagen ab Sonntag bis zum letzten Event\n" + rest.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
