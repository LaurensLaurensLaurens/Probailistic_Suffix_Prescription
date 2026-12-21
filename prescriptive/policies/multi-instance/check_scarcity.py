"""
Lohnt sich eine vorausschauende Zuteilung, wenn Mitarbeiter knapp sind? Je Personalstufe wird der BPIC17-Simulator (Dateien unverändert,
Ankünfte wie im Log) einmal mit der Zuteilung der Bank und einmal mit „billigster Freier“ durchgespielt. Ohne PSP.

Spielraum über „billigster Freier“ hinaus, gerechnet auf dessen tatsächlichen Verlauf:
- gleiche Startzeiten: billigste Besetzung bei bekannter Zukunft, ohne jemanden länger warten zu lassen (BILP, bewiesen optimal)
- Tagesgrenze: Arbeit dürfte innerhalb des Tages beliebig verschoben und geteilt werden. Nicht erreichbar, nur eine Schranke.

Aufruf aus multi-instance/ (vorhandene Ergebnisse werden übersprungen):
    ../../../process-simulation-engine/.venv/bin/python -W ignore -u check_scarcity.py --seed 0 --out results/knappheit
    ../../../process-simulation-engine/.venv/bin/python -W ignore check_scarcity.py --report --out results/knappheit
"""
import argparse
import heapq
import json
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]
HOUR, DAY = 3600.0, 86400.0
CASES, FIRST, LAST, LONGEST = 4500, 35, 56, 12.0  # Messfenster in Tagen ab der ersten Ankunft; Kosten ohne Sessions über LONGEST Stunden
BANK, CHEAPEST = "bank", "billigster"


def cheapest_free(rates):
    from resources.case_allocation import Allocation

    class CheapestFree(Allocation):
        def resource_for_task(self, task, free, time):
            return min(free, key=lambda r: (rates[r], r))

    return CheapestFree(keep_last_employee=False)


class Recorder:
    """Reicht alles an die Zuteilung weiter und merkt sich je Zuteilung, seit wann die Aufgabe wartete."""

    def __init__(self, inner):
        self.inner, self.rows = inner, []

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def assign(self, tasks, time, new_task=None, freed=None):
        pairs = self.inner.assign(tasks, time, new_task=new_task, freed=freed)
        self.rows += [(task.case_id, task.activity, task.since, time, resource) for task, resource in pairs]
        return pairs


def same_starts(part, running, resources, rates):
    """Billigste Besetzung bei denselben Startzeiten. part: Sessions im Fenster; running: sehr lange Sessions, bleiben wie sie waren."""
    from batch_allocation import bilp
    from batch_allocation.contracts import FORECAST, RUNNING, DemandItem
    fixed = [DemandItem((c, a, k), RUNNING, 100, s, e, (e - s) / HOUR, fixed_resource=r) for c, a, k, s, e, r in running]
    blocks, latest = [], -np.inf
    for c, a, k, s, e, _ in part:
        if s >= latest:
            blocks.append([])
        latest = max(latest, e)
        blocks[-1].append(DemandItem((c, a, k), FORECAST, 100, s, e, (e - s) / HOUR, eligible=resources.on_duty(a, s)))
    cost = 0.0
    for items in blocks:
        begin, end = min(i.start for i in items), max(i.end for i in items)
        solution = bilp.solve(items + [f for f in fixed if f.start < end and begin < f.end], rates, seconds=300)
        if solution.mode != bilp.HARD or not solution.proven_optimal:
            raise RuntimeError(f"Block mit {len(items)} Sessions: {solution.mode}, offen {len(solution.uncovered)}")
        cost += solution.cost
    return cost


def daily_bound(part, engine, resources, rates):
    """LP je Tag: Arbeit je Tätigkeit auf Geeignete verteilen, jeder höchstens seine Dienststunden; Überhang zum höchsten Satz."""
    from scipy.optimize import linprog
    work = defaultdict(float)
    for _, a, _, s, e, _ in part:
        work[(int(s // DAY), a)] += (e - s) / HOUR
    cost = 0.0
    for day in sorted({d for d, _ in work}):
        activities = [a for d, a in work if d == day]
        capacity = pd.Series([r for h in range(day * 24, day * 24 + 24) for r in engine._on_duty_at(h * HOUR)]).value_counts()
        staff = list(capacity.index)
        pairs = [(i, j) for i, a in enumerate(activities) for j, r in enumerate(staff) if r in set(resources.eligible(a))]
        n = len(pairs) + len(activities)
        equal, limit = np.zeros((len(activities), n)), np.zeros((len(staff), n))
        for column, (i, j) in enumerate(pairs):
            equal[i, column] = limit[j, column] = 1.0
        equal[:, len(pairs):] = np.eye(len(activities))
        price = [rates[staff[j]] for _, j in pairs] + [max(rates.values())] * len(activities)
        result = linprog(price, A_ub=limit, b_ub=capacity.to_numpy(float), A_eq=equal, b_eq=[work[(day, a)] for a in activities], method="highs")
        if result.status != 0:
            raise RuntimeError(result.message)
        cost += result.fun
    return cost


def queue_replay(tasks, resources, pooled):
    """Mittlere Wartezeit (h), wenn dieselben Aufgaben der Reihe nach drankommen; pooled: jeder im Dienst dürfte alles."""
    skilled = {a: set(resources.eligible(a)) for a in {a for a, _, _ in tasks}}
    everyone = set().union(*skilled.values())
    events, order = [(since, 1, k) for k, (_, since, _) in enumerate(tasks)], 0
    heapq.heapify(events)
    busy, waiting, total, done, retry = {}, [], 0.0, 0, None
    while events:
        now, kind, value = heapq.heappop(events)
        if kind == 0:
            busy.pop(value)
        elif kind == 1:
            waiting.append(value)
        else:
            retry = None
        duty = resources.engine._on_duty_at(now)
        for k in (waiting if kind != 1 else [value]).copy():
            activity, since, length = tasks[k]
            free = [r for r in (everyone if pooled else skilled[activity]) & duty if r not in busy]
            if not free:
                if pooled:
                    break
                continue
            # der am wenigsten vielseitige Freie zuerst, damit die Vielseitigen für andere Aufgaben frei bleiben
            r = min(free, key=lambda r: (sum(r in s for s in skilled.values()), r))
            busy[r] = k
            waiting.remove(k)
            heapq.heappush(events, (now + length, 0, r))
            total, done = total + now - since, done + 1
        if waiting and retry is None:
            retry = (now // HOUR + 1) * HOUR
            heapq.heappush(events, (retry, 2, None))
    return total / done / HOUR


def run(log, share, name, seed, rates):
    from simulation.case_engine_lifecycle_aware import build_engine, to_seconds
    from simulation.dataset_simulator import Simulator, model_folder
    from batch_allocation.adapter import Resources
    from measure_coverage import requests_of
    from staffing import duty_table, keep_share, restrict
    engine = build_engine(log, CASES, seed, model_folder("bpic17"), allocation="learned", dataset="bpic17", permissions="ordinor")
    engine.set_policy(None, Simulator("bpic17", log).points)
    resources, begin = Resources(engine), to_seconds(engine.arrival_timestamps[0]) // DAY * DAY
    from batch_allocation.sessions import WORK_PREFIX
    activities = [a for a in log["concept:name"].unique() if a.startswith(WORK_PREFIX) and resources.eligible(a)]
    table = duty_table(engine, resources, activities, rates, begin, begin + 75 * DAY)
    keep, error = keep_share(table, share)
    if share < 1:
        restrict(engine, keep)
        lost = [a for a in activities if not set(resources.eligible(a)) & set(keep)]
        if lost:
            raise RuntimeError(f"Niemand mehr für {lost}")
    if name == CHEAPEST:
        engine.allocation = cheapest_free(rates)
        engine.allocation.bind(engine)
    recorder = engine.allocation = Recorder(engine.allocation)
    started = time.perf_counter()
    events = pd.DataFrame(engine.run(CASES))
    seconds = time.perf_counter() - started
    if engine.forced_assignments:
        raise RuntimeError(f"{engine.forced_assignments} erzwungene Zuteilungen")

    actual = requests_of(events)
    actual = actual[actual["activity"].isin(activities)]
    tasks = pd.DataFrame(recorder.rows, columns=["case", "activity", "since", "assigned", "chosen"])
    tasks["occurrence"] = tasks.groupby(["case", "activity"]).cumcount() + 1
    sessions = actual.merge(tasks, on=["case", "activity", "occurrence"], how="left", validate="one_to_one")
    if sessions["since"].isna().any() or ((sessions["start"] - sessions["assigned"]).abs() > 1).any() or (sessions["resource"] != sessions["chosen"]).any():
        raise RuntimeError("Zuteilungen und Sessions im Log passen nicht zusammen")
    sessions["h"], sessions["wait"] = (sessions["end"] - sessions["start"]) / HOUR, (sessions["start"] - sessions["since"]) / HOUR
    left, right = begin + FIRST * DAY, begin + LAST * DAY
    window = sessions[(sessions["start"] >= left) & (sessions["start"] < right)].sort_values("start", kind="stable")
    short = window[window["h"] <= LONGEST]
    cost = float((short["h"] * short["resource"].map(rates)).sum())
    duty = sum(len(engine._on_duty_at(h * HOUR) & set(keep)) for h in range(int(left // HOUR), int(right // HOUR)))
    asked = sessions[(sessions["since"] >= left) & (sessions["since"] < right)]
    stamps = events.groupby("case:concept:name")["time:timestamp"].agg(["min", "max"])
    first = (stamps["min"] - stamps["min"].min()).dt.total_seconds() / DAY
    cycle = ((stamps["max"] - stamps["min"]).dt.total_seconds() / DAY)[(first >= 15) & (first < 45)]
    weekday = [len(engine._on_duty_at((begin + d * DAY) + 10 * HOUR) & set(keep)) for d in range(FIRST, LAST) if datetime.fromtimestamp(begin + d * DAY, tz=timezone.utc).weekday() < 5]
    row = {"seed": seed, "personal": share, "zuteilung": name, "mitarbeiter": len(keep), "abweichung_auswahl": error, "im_dienst_10uhr": float(np.median(weekday)),
           "sessions": len(short), "weggelassen": len(window) - len(short), "arbeit_h": float(short["h"].sum()), "auslastung": float(short["h"].sum() / duty),
           "kosten": cost, "eur_je_h": cost / float(short["h"].sum()), "wartet_anteil": float((asked["wait"] > 1 / 60).mean()), "warten_mittel_h": float(asked["wait"].mean()),
           "warten_p95_h": float(asked["wait"].quantile(0.95)), "durchlaufzeit_tage": float(cycle.mean()),
           "offen_am_ende": int(((sessions["since"] < right) & (sessions["start"] >= right)).sum()),
           **{f"warten_gesamt_{k}_h": v / HOUR for k, v in engine.waiting_seconds.items()}, "sekunden": seconds}
    if name == CHEAPEST:
        columns = ["case", "activity", "occurrence", "start", "end", "resource"]
        part = list(short[columns].itertuples(index=False, name=None))
        long = sessions[(sessions["h"] > LONGEST) | ((sessions["start"] < left) & (sessions["end"] > left))]
        row["optimum_gleiche_starts"] = same_starts(part, long[columns].itertuples(index=False, name=None), resources, rates)
        row["tagesgrenze"] = daily_bound(part, engine, resources, rates)
        stream = [(a, s, h * HOUR) for a, s, h in asked.sort_values("since")[["activity", "since", "h"]].itertuples(index=False) if h <= LONGEST]
        row["warten_nachgespielt_h"], row["warten_jeder_kann_alles_h"] = queue_replay(stream, resources, False), queue_replay(stream, resources, True)
    return row, sessions


def report(out):
    table = pd.DataFrame([json.loads(p.read_text()) for p in sorted(out.glob("*.json"))])
    table["ersparnis_gleiche_starts"] = 1 - table["optimum_gleiche_starts"] / table["kosten"]
    table["ersparnis_tagesgrenze"] = 1 - table["tagesgrenze"] / table["kosten"]
    table.to_csv(out / "tabelle.csv", index=False)
    mean = table.drop(columns=["seed"]).groupby(["personal", "zuteilung"]).mean().sort_index(ascending=[False, True])
    with pd.option_context("display.width", 250, "display.max_columns", 60, "display.max_rows", 60):
        print(f"Mittel über Seeds {sorted(table['seed'].unique())}")
        print(mean.T.round(3).to_string())
        print(table[["personal", "zuteilung", "seed", "auslastung", "eur_je_h", "warten_mittel_h", "durchlaufzeit_tage", "ersparnis_gleiche_starts", "ersparnis_tagesgrenze"]]
              .sort_values(["personal", "zuteilung", "seed"]).round(3).to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--shares", type=float, nargs="+", default=[1.0, 0.75, 0.5, 0.4])
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if args.report:
        return report(out)
    out.mkdir(parents=True, exist_ok=True)
    import tensorflow as tf
    tf.config.set_visible_devices([], "GPU")
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    from preprocessing import preprocess
    from batch_allocation.config import load_config
    from batch_allocation.rates import load_rates
    log, rates = preprocess("bpic17", load_dataset("bpic17")[0], verbose=False), load_rates(load_config().rates_path)
    for share in args.shares:
        for name in (CHEAPEST, BANK):
            target = out / f"personal{round(100 * share)}_{name}_seed{args.seed}.json"
            if target.exists():
                continue
            row, sessions = run(log, share, name, args.seed, rates)
            sessions.to_pickle(target.with_suffix(".pkl"))
            target.write_text(json.dumps(row, indent=1), encoding="utf-8")
            print("FERTIG", {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()}, flush=True)


if __name__ == "__main__":
    main()
