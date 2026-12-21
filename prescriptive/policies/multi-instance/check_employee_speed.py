"""
Brauchen Mitarbeiter für dieselbe Tätigkeit unterschiedlich lange? Echtes BPIC17-Log und Simulator, dieselbe Methode.

1. Je Session die Abweichung von der erwarteten Dauer. Erwartung aus Tätigkeit, Vorkommen, Monat, Wochentag, Stunde, Antragsbetrag,
   Antragsart und Kreditziel, ohne den Mitarbeiter (Boosting, Fälle außerhalb des Trainings).
2. Zufall herausrechnen: Die Fälle werden oft zufällig halbiert. Nur was ein Mitarbeiter in beiden Hälften gleich macht, zählt als echter
   Unterschied (Kovarianz der beiden Mittelwerte).
3. Schneller oder nur kürzere Häppchen? Dieselbe Rechnung mit der gesamten restlichen Arbeit an der Tätigkeit im Fall ab dieser Session.
   Wer nur öfter unterbricht, ist bei der Session schnell, hier aber nicht.

Dauern werden bei 60 min gekappt (betrifft 0,6 % der Sessions), damit einzelne Ausreißer nicht entscheiden.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -W ignore check_employee_speed.py --out results/tempo
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]
CAP, MINIMUM, SPLITS = 60.0, 30, 200
STATICS = ["case:RequestedAmount", "case:ApplicationType", "case:LoanGoal"]


def prepare(sessions, statics):
    """Je Session Dauer, restliche Arbeit an der Tätigkeit (beide in min, gekappt) und die Merkmale für die Erwartung."""
    s = sessions.sort_values(["case", "activity", "occurrence"]).copy()
    s["dauer"] = ((s["end"] - s["start"]) / 60).clip(0, CAP)
    s["rest"] = s[::-1].groupby(["case", "activity"])["dauer"].cumsum()[::-1]
    when = pd.to_datetime(s["start"], unit="s")
    s["monat"], s["wochentag"], s["stunde"] = when.dt.month, when.dt.weekday, when.dt.hour
    if statics is not None:
        s = s.merge(statics, left_on="case", right_index=True, how="left", validate="many_to_one")
    s = s[s["activity"].map(s["activity"].value_counts()) >= 500]
    return s.reset_index(drop=True)


def residuals(s, target, features):
    """Abweichung von der Erwartung ohne Mitarbeiter, je Tätigkeit, Vorhersage für Fälle außerhalb des Trainings."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.model_selection import GroupKFold
    rest = pd.Series(np.nan, index=s.index)
    for _, part in s.groupby("activity"):
        x, y = part[features], part[target]
        for train, test in GroupKFold(5).split(x, y, part["case"]):
            model = HistGradientBoostingRegressor(max_iter=100, learning_rate=0.08, min_samples_leaf=100, random_state=0).fit(x.iloc[train], y.iloc[train])
            rest.loc[part.index[test]] = y.iloc[test] - model.predict(x.iloc[test])
    return rest


def halves(part, column, other, rng):
    """Mittelwerte je Mitarbeiter in zwei zufälligen Hälften der Fälle; gewichtete Kovarianz = echte Varianz zwischen Mitarbeitern."""
    cases, code = np.unique(part["case"], return_inverse=True)
    people, who = np.unique(part["resource"], return_inverse=True)
    weight = np.bincount(who).astype(float)
    a, b = part[column].to_numpy(), part[other].to_numpy()
    found = []
    for _ in range(SPLITS):
        left = (rng.random(len(cases)) < 0.5)[code]
        n1, n2 = np.bincount(who, left, len(people)), np.bincount(who, ~left, len(people))
        ok = (n1 > 0) & (n2 > 0)
        m1 = np.bincount(who, a * left, len(people))[ok] / n1[ok]
        m2 = np.bincount(who, b * ~left, len(people))[ok] / n2[ok]
        w = weight[ok] / weight[ok].sum()
        found.append((w * (m1 - w @ m1) * (m2 - w @ m2)).sum())
    return float(np.mean(found))


def effects(s, target):
    """Geschrumpfte Abweichung je (Tätigkeit, Mitarbeiter) in min und je Tätigkeit die Kennzahlen."""
    rng, rows, people = np.random.default_rng(0), [], []
    column = f"abw_{target}"
    for activity, part in s.groupby("activity"):
        part = part[part["resource"].map(part["resource"].value_counts()) >= MINIMUM]
        if part["resource"].nunique() < 5:
            continue
        between = max(halves(part, column, column, rng), 0.0)
        group = part.groupby("resource")[column]
        mean, n = group.mean(), group.size()
        center = np.average(mean, weights=n)
        within = float((part[column] - part["resource"].map(mean)).var())
        factor = between / (between + within / n) if between else 0.0 * n
        shrunk = factor * (mean - center)
        base = part[target].mean()
        order = np.argsort(shrunk.to_numpy())
        share = np.cumsum(n.to_numpy()[order]) / n.sum()
        quantile = [float(shrunk.to_numpy()[order][np.searchsorted(share, q)]) for q in (0.1, 0.9)]
        rows.append({"taetigkeit": activity, "mitarbeiter": len(n), "sessions": int(n.sum()), "mittel_min": base, "echte_sd_min": between ** 0.5, "echte_sd_anteil": between ** 0.5 / base,
                     "p10_anteil": quantile[0] / base, "p90_anteil": quantile[1] / base, "anteil_der_streuung": between / (between + within)})
        people.append(pd.DataFrame({"taetigkeit": activity, "mitarbeiter": n.index, "n": n.to_numpy(), "abweichung": shrunk.to_numpy(), "faktor": 1 + shrunk.to_numpy() / base}))
    return pd.DataFrame(rows), pd.concat(people, ignore_index=True)


def stability(s):
    """Korrelation der Mittelwerte je Mitarbeiter zwischen erster und zweiter Zeithälfte (mindestens MINIMUM Sessions in beiden)."""
    rows, middle = [], s["start"].median()
    for activity, part in s.groupby("activity"):
        early, late = (part[m].groupby("resource")["abw_dauer"].agg(["mean", "size"]) for m in (part["start"] < middle, part["start"] >= middle))
        both = early.join(late, lsuffix="_1", rsuffix="_2", how="inner")
        both = both[(both["size_1"] >= MINIMUM) & (both["size_2"] >= MINIMUM)]
        if len(both) >= 5:
            rows.append({"taetigkeit": activity, "mitarbeiter_in_beiden": len(both), "korrelation_zeithaelften": float(both["mean_1"].corr(both["mean_2"]))})
    return pd.DataFrame(rows)


def analyse(s, features):
    for target in ("dauer", "rest"):
        s[f"abw_{target}"] = residuals(s, target, features)
    table, people = effects(s, "dauer")
    rest, people_rest = effects(s, "rest")
    merged = people.merge(people_rest, on=["taetigkeit", "mitarbeiter"], suffixes=("", "_rest"))
    link = {a: float(np.corrcoef(g["abweichung"], g["abweichung_rest"])[0, 1]) if g["abweichung"].std() > 0 and g["abweichung_rest"].std() > 0 else np.nan for a, g in merged.groupby("taetigkeit")}
    table = table.merge(rest[["taetigkeit", "mittel_min", "echte_sd_anteil"]].rename(columns={"mittel_min": "rest_mittel_min", "echte_sd_anteil": "rest_echte_sd_anteil"}), on="taetigkeit")
    table["korr_dauer_rest"] = table["taetigkeit"].map(link)
    # Faktoren je Zeithälfte, für die Gegenprobe in check_speed_planning.py: mit der ersten wählen, mit der zweiten abrechnen
    middle = s["start"].median()
    for name, part in (("frueh", s[s["start"] < middle]), ("spaet", s[s["start"] >= middle])):
        half = effects(part, "dauer")[1].rename(columns={"faktor": f"faktor_{name}"})
        merged = merged.merge(half[["taetigkeit", "mitarbeiter", f"faktor_{name}"]], on=["taetigkeit", "mitarbeiter"], how="left")
    return table.merge(stability(s), on="taetigkeit", how="left"), merged


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    simulated = {seed: pd.read_pickle(FOLDER / f"results/knappheit/personal100_bank_seed{seed}.pkl") for seed in (0, 1)}

    import tensorflow as tf
    tf.config.set_visible_devices([], "GPU")
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    from preprocessing import preprocess
    from measure_coverage import requests_of
    log = preprocess("bpic17", load_dataset("bpic17")[0], verbose=False)
    real = requests_of(log)
    activities = set(simulated[0]["activity"])  # Tätigkeiten mit zugeteilten Mitarbeitern
    real = real[real["activity"].isin(activities) & real["resource"].map(lambda r: isinstance(r, str)) & (real["resource"] != "User_1")]
    statics = log.groupby("case:concept:name")[STATICS].first()
    for name in STATICS[1:]:
        statics[name] = statics[name].astype("category").cat.codes
    time_features = ["occurrence", "monat", "wochentag", "stunde"]

    results = {}
    results["echt"] = analyse(prepare(real, statics), time_features + STATICS)
    # Der Simulator zieht eigene Fälle; Antragsmerkmale liegen hier nicht vor
    both = pd.concat([x.assign(case=f"s{seed}_" + x["case"]) for seed, x in simulated.items()], ignore_index=True)
    results["simulator"] = analyse(prepare(both, None), time_features)
    results["echt, Merkmale wie im Simulator"] = analyse(prepare(real, None), time_features)

    with pd.option_context("display.width", 260, "display.max_columns", 40):
        for name, (table, people) in results.items():
            print(f"\n== {name}\n" + table.round(3).to_string(index=False))
            key = name.split(",")[0] + ("_ohne_fallmerkmale" if "," in name else "")
            table.to_csv(out / f"{key}.csv", index=False)
            people.to_csv(out / f"{key}_mitarbeiter.csv", index=False)
        pair = results["echt, Merkmale wie im Simulator"][1].merge(results["simulator"][1], on=["taetigkeit", "mitarbeiter"], suffixes=("_echt", "_sim"))
        print("\n== Gleiche Mitarbeiter in beiden: Korrelation der Abweichung (geschrumpft)")
        print(pair.groupby("taetigkeit").apply(lambda g: pd.Series({"mitarbeiter": len(g), "korrelation": g["abweichung_echt"].corr(g["abweichung_sim"])})).round(3).to_string())


if __name__ == "__main__":
    main()
