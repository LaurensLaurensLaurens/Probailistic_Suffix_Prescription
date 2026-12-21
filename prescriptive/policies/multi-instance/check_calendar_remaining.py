"""
Nachprüfung der besseren Restzeit des PSP mit Kalender-Zeit (check_calendar_psp.py): andere 3.000 Fallwochen, gepaart mit Bootstrap über Fälle, dazu
Vergleichsverfahren aus den Trainingsfällen (Median aller Fälle; Tabelle aus letztem Event und Wartezeit; Boosting ohne Monat).

Aufruf aus multi-instance/ (GPU, 6 Minuten): ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_calendar_remaining.py --out results/kalender
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_calendar_psp import DAY, PREFIXES, RUN, remaining
from check_psp_value import WAIT
from check_week_forecast import CASE


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    import torch
    from sklearn.ensemble import HistGradientBoostingRegressor
    log, unseen, _, _, weeks = week.load_weeks()
    end = log.groupby(CASE)["sekunden"].max()
    weeks["rest"] = ((end.reindex(weeks["fall"]).to_numpy() - weeks["jetzt"]) / DAY).clip(lower=0)
    train, test = (weeks[weeks["fall"].isin(unseen) == side].reset_index(drop=True) for side in (False, True))
    first = test.sample(PREFIXES, random_state=0).index  # die Stichprobe der ersten Auswertung auslassen
    pick = test.drop(first).sample(PREFIXES, random_state=1).reset_index(drop=True)
    from batch_allocation.config import load_config
    from batch_allocation.sampler import SuffixSampler
    from calendar_sampler import CalendarSampler
    config, values = load_config(base_events=250, max_extra_events=0), {}
    for name, make in {"PSP alt": lambda: SuffixSampler(config), **{f"PSP neu ep{k}": lambda k=k: CalendarSampler(config, RUN / f"checkpoints/ep{k:03d}") for k in (1, 3)}}.items():
        torch.manual_seed(1)
        values[name] = remaining(make(), log, pick)
    good = np.all([(~np.isnan(v)).sum(1) >= 50 for v in values.values()], axis=0)
    y = pick["rest"].to_numpy()
    key = lambda d: d["letztes"] + "|" + np.digitize(d["wartet_tage"], WAIT).astype(str)
    g = train.groupby(key(train))["rest"].agg(["median", "size"])
    table = key(pick).map(g["median"].where(g["size"] >= 20)).fillna(train["rest"].median())
    boosting = HistGradientBoostingRegressor(loss="absolute_error", max_iter=400, learning_rate=0.05, min_samples_leaf=50, categorical_features=[0], early_stopping=True, random_state=0)
    boosting.fit(week.features(train, train), train["rest"])
    point = {**{n: np.nanmedian(v, axis=1) for n, v in values.items()}, "Median": np.full(len(y), train["rest"].median()), "Tabelle": table.to_numpy(), "Boosting": boosting.predict(week.features(train, pick))}
    rng, code = np.random.default_rng(0), pd.factorize(pick["fall"][good])[0]
    rows, base = [], np.abs(point["PSP alt"] - y)[good]
    for name, p in point.items():
        error = np.abs(p - y)[good]
        c = pd.Series(error - base).groupby(code).agg(["sum", "size"]).to_numpy()
        boot = [(v := c[rng.integers(0, len(c), len(c))].sum(0))[0] / v[1] for _ in range(1000)]
        row = {"modell": name, "fallwochen": int(good.sum()), "fehler": error.mean(), "minus_alt": (error - base).mean(), "unten": np.quantile(boot, 0.025), "oben": np.quantile(boot, 0.975),
               "korrelation": pd.Series(p[good]).corr(pd.Series(y[good]), method="spearman")}
        if name in values:
            v = values[name][good]
            low, high = np.nanquantile(v, [0.1, 0.9], axis=1)
            row |= {"gezogen": np.nanmean(v), "echt": y[good].mean(), "in_P10_P90": ((y[good] >= low) & (y[good] <= high)).mean(), "spanne": np.median(high - low)}
        rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(out / "restzeit_nachpruefung.csv", index=False)
    print("ERGEBNIS\n" + table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
