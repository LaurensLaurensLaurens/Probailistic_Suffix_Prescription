"""
Abdeckungsmessung vor der Batch-Ausführung: Wie viele der geplanten Sessions kann das BILP besetzen, und wie lange hielte ein Plan?

Der BPIC17-Simulator läuft unverändert wie die Bank (Zuteilung learned, Control Flow der Bank, Berechtigung OrdinoR mit mindestens 30
Ausführungen). Ein Beobachter um die Zuteilung baut an der ersten echten Anfrage nach festen Uhrzeiten einen Plan und verwirft ihn
wieder; der Verlauf bleibt derselbe (--check-unchanged prüft das). Danach wird jeder Plan mit dem weiteren Verlauf verglichen.

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u measure_coverage.py --seed 0 --out results/abdeckung_seed0
"""
import argparse
import json
import pickle
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]
HOUR, DAY = 3600.0, 86400.0


class PlanProbe:
    """Reicht alles an die Zuteilung der Engine weiter; baut davor an ausgewählten Anfragen einen Plan, der nichts bewirkt."""

    def __init__(self, inner, engine, build, times):
        self.inner, self.engine, self.build, self.times, self.plans = inner, engine, build, list(times), []

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def assign(self, tasks, time, new_task=None, freed=None):
        if self.times and new_task is not None and time >= self.times[0] and self.engine.eligible_for(new_task.activity):
            while self.times and time >= self.times[0]:
                self.times.pop(0)
            self.plans.append(self.build(self.engine, time, new_task))
        return self.inner.assign(tasks, time, new_task=new_task, freed=freed)


def requests_of(events):
    """Alle tatsächlichen Bindungen: Schlüssel, Beginn, Ende, Mitarbeiter, Nummer des Events im Fall; nach Beginn sortiert."""
    from batch_allocation.sessions import CLOSING, OPENING, WORK_PREFIX
    rows = []
    for case, group in events.groupby("case:concept:name", sort=False):
        counts, opened = {}, {}
        stamps = group["time:timestamp"].to_numpy().astype("datetime64[ns]").astype("int64") / 1e9
        for number, (activity, lifecycle, resource, t) in enumerate(zip(group["concept:name"], group["lifecycle:transition"], group["org:resource"], stamps)):
            if not activity.startswith(WORK_PREFIX):
                continue
            if lifecycle in OPENING and activity not in opened:
                counts[activity] = counts.get(activity, 0) + 1
                opened[activity] = len(rows)
                rows.append([case, activity, counts[activity], t, np.nan, resource, number])
            elif lifecycle in CLOSING and activity in opened:
                rows[opened.pop(activity)][4] = t
        for row in opened.values():
            rows[row][4] = stamps[-1]
    return pd.DataFrame(rows, columns=["case", "activity", "occurrence", "start", "end", "resource", "number"]).sort_values("start", kind="stable")


def evaluate(plan, actual, resources):
    """Kennzahlen eines Plans: Größe und Lösbarkeit der Karte, danach der Vergleich mit dem weiteren Verlauf."""
    from batch_allocation.bilp import cliques
    from batch_allocation.contracts import FORECAST, RUNNING
    now, solution = plan.state.now, plan.solution
    free = [i for i in plan.items if i.kind != RUNNING]
    future = [i for i in plan.items if i.kind == FORECAST]
    covered = {key for key in solution.assignments}
    sizes = [len({free[k].case_id for k in clique}) for clique in cliques(free)]
    on_duty = len({r for a in {i.activity for i in free} for r in resources.on_duty(a, now)})
    row = {"zeit": datetime.fromtimestamp(now, tz=timezone.utc).strftime("%Y-%m-%d %H:%M"), "aktive_faelle": len(plan.state.cases),
           "sessions": len(free), "prognosen": len(future), "faelle_mit_prognose": len({i.case_id for i in future}), "laufend": len(plan.items) - len(free),
           "nicht_planbar": len(plan.unplannable), "warteschlange": len(plan.queued), "degradierte_faelle": plan.degraded,
           "gleichzeitig_max": max(sizes, default=0), "im_dienst_jetzt": on_duty, "huelle_h_median": np.median([(i.end - i.start) / HOUR for i in future]) if future else np.nan,
           "dauer_min_median": np.median([60 * i.mean_hours for i in future]) if future else np.nan,
           "modus": solution.mode, "bewiesen_optimal": solution.proven_optimal, "hart_unloesbar": solution.infeasible,
           "ohne_kandidat": solution.size.get("ohne_kandidat", 0), "besetzt": sum(i.key in covered for i in free), "kosten_eur": solution.cost,
           **{f"s_{k}": v for k, v in plan.seconds.items()}, **{f"psp_{k}": v for k, v in plan.sampling.items()}}
    row["abdeckung"] = row["besetzt"] / len(free) if free else np.nan

    # Weiterer Verlauf. Die auslösende Anfrage selbst beginnt jetzt und zählt als erste (Zeitstempel im Log: ganze Mikrosekunden)
    after = actual[actual["start"] >= now - 1e-3]
    keys = list(zip(after["case"], after["activity"], after["occurrence"]))
    mapped, starts = {i.key: i for i in free}, after["start"].to_numpy()
    staffed = [bool(resources.eligible(a)) for a in after["activity"]]
    for hours in (1, 4, 24):
        window = [k for k, s, w in zip(keys, starts, staffed) if w and s < now + hours * HOUR]
        row[f"anfragen_{hours}h"] = len(window)
        row[f"geplant_{hours}h"] = np.mean([k in mapped for k in window]) if window else np.nan
        row[f"besetzt_{hours}h"] = np.mean([k in covered for k in window]) if window else np.nan
    # Wie viele Anfragen bedient der Plan bis zur ersten, die eine Neuplanung auslöst?
    binding = actual[["resource", "start", "end"]].to_numpy()
    life, reason, lasted = 0, "Plan überdauert die Beobachtung", np.nan
    for key, start, known in zip(keys, starts, staffed):
        if not known:
            continue
        lasted = (start - now) / HOUR
        if key not in mapped:
            reason = "nicht vorhergesagt"
            break
        if key not in covered:
            reason = "ohne Zuordnung"
            break
        resource = solution.assignments[key]
        if resource not in resources.on_duty(key[1], start):
            reason = "nicht im Dienst"
            break
        if any(r == resource and s < start < e for r, s, e in binding[(actual["start"].to_numpy() < start) & (actual["end"].to_numpy() > start)]):
            reason = "belegt (im Bankverlauf)"
            break
        life += 1
    row.update(plan_haelt_anfragen=life, plan_haelt_h=lasted, abbruch=reason)
    return row


def calibration(plans, actual, events):
    """Je prognostizierter Session: trat sie in den nächsten 10 Events ein, und lagen Start und Ende in der Hülle?"""
    from batch_allocation.contracts import FORECAST
    found = {(c, a, o): (s, e, n) for c, a, o, s, e, n in actual[["case", "activity", "occurrence", "start", "end", "number"]].itertuples(index=False)}
    rows = []
    for number, plan in enumerate(plans):
        size = {case.case_id: len(case.prefix) for case in plan.state.cases}
        asked = {case.case_id for case in plan.state.cases if case.request is not None or case.committed is not None}
        for item in plan.items:
            if item.kind != FORECAST:
                continue
            start, end, position = found.get(item.key, (np.nan, np.nan, np.inf))
            happened = position < size[item.case_id] + (item.case_id in asked) + 10
            rows.append({"plan": number, "taetigkeit": item.activity, "p": item.count / 100, "eingetreten": happened, "p10": item.start, "p90_start": item.start_p90,
                         "p90_ende": item.end, "start": start if happened else np.nan, "ende": end if happened else np.nan, "dauer_prognose_h": item.mean_hours,
                         "dauer_h": (end - start) / HOUR if happened else np.nan, "besetzt": item.key in plan.solution.assignments})
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--cases", type=int, default=4500, help="Ankünfte; die Simulation beginnt leer und ist nach gut 30 Tagen eingeschwungen")
    parser.add_argument("--first-day", type=int, default=35)
    parser.add_argument("--days", type=int, default=5, help="Zahl der Werktage mit Messungen")
    parser.add_argument("--hours", type=float, nargs="+", default=[8, 10, 13], help="Uhrzeiten (UTC)")
    parser.add_argument("--pair", action="store_true", help="je Zeitpunkt auch die Anfrage 5 Minuten später: Laufzeit mit wiederverwendeten Suffixen")
    parser.add_argument("--check-unchanged", action="store_true", help="derselbe Lauf auch ohne Beobachter, beide Logs müssen gleich sein")
    parser.add_argument("--quantiles", type=float, nargs=2, help="andere Grenzen als P10 und P90, z. B. 0.05 0.95; die Spalten heißen weiter p10 und p90")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)

    import tensorflow as tf
    tf.config.set_visible_devices([], "GPU")  # die GPU gehört dem PSP
    import torch
    torch.set_num_threads(4)
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    from preprocessing import preprocess
    from simulation.case_engine_lifecycle_aware import build_engine, to_seconds
    from simulation.dataset_simulator import Simulator, model_folder
    from batch_allocation.adapter import Resources, snapshot
    from batch_allocation.config import load_config
    from batch_allocation.planner import build_plan
    from batch_allocation.rates import load_rates
    from batch_allocation.sampler import SuffixSampler

    config = load_config(seed=args.seed, **(dict(zip(("start_quantile", "end_quantile"), args.quantiles)) if args.quantiles else {}))
    log = preprocess("bpic17", load_dataset("bpic17")[0], verbose=False)
    points = Simulator("bpic17", log).points
    sampler = SuffixSampler(config)

    def simulate(observe):
        engine = build_engine(log, args.cases, args.seed, model_folder("bpic17"), allocation="learned", dataset="bpic17", permissions="ordinor")
        engine.set_policy(None, points)
        resources, probe = Resources(engine), None
        if observe:
            staff = {r for a in sampler.activities for r in resources.eligible(a)}
            rates = load_rates(config.rates_path, required=staff)
            begin = to_seconds(engine.arrival_timestamps[0]) // DAY * DAY
            days = [d for d in (begin + k * DAY for k in range(args.first_day, args.first_day + 3 * args.days + 7))
                    if datetime.fromtimestamp(d, tz=timezone.utc).weekday() < 5][:args.days]
            times = [d + h * HOUR + extra for d in days for h in args.hours for extra in ((0.0, 300.0) if args.pair else (0.0,))]

            def build(engine, now, task):
                plan = build_plan(snapshot(engine, now, task), sampler, resources, rates, config)
                print(f"{datetime.fromtimestamp(now, tz=timezone.utc):%Y-%m-%d %H:%M} aktiv {len(plan.state.cases)}, Karte {len(plan.items)}, {plan.solution.mode}, "
                      f"offen {len(plan.solution.uncovered)}, Sekunden {({k: round(v, 1) for k, v in plan.seconds.items()})}, {plan.sampling}", flush=True)
                with (out / "karten.pkl").open("ab") as stream:  # fortlaufend, zum Nachrechnen des BILP ohne Simulation
                    pickle.dump({"now": now, "items": plan.items, "trigger": plan.state.trigger}, stream)
                return plan

            probe = engine.allocation = PlanProbe(engine.allocation, engine, build, times)
        started = time.perf_counter()
        events = pd.DataFrame(engine.run(args.cases))
        print(f"Simulation: {len(events)} Events in {time.perf_counter() - started:.0f} s", flush=True)
        return events, resources, probe

    events, resources, probe = simulate(True)
    if args.check_unchanged:
        plain, _, _ = simulate(False)
        same = events.astype(str).equals(plain.astype(str))
        print("Verlauf mit und ohne Beobachter gleich:", same)
        if not same:
            raise RuntimeError("Der Beobachter hat den Verlauf der Simulation verändert")
    actual = requests_of(events)
    table = pd.DataFrame([evaluate(plan, actual, resources) for plan in probe.plans])
    table.to_csv(out / "plaene.csv", index=False)
    checked = calibration(probe.plans, actual, events)
    checked.to_csv(out / "prognosen.csv", index=False)
    with (out / "plans.pkl").open("wb") as stream:  # Karte und Zuordnung, ohne die Prefixe
        pickle.dump([{"now": p.state.now, "items": p.items, "unplannable": p.unplannable, "queued": p.queued, "solution": p.solution} for p in probe.plans], stream)
    actual.to_pickle(out / "anfragen.pkl")
    (out / "run.json").write_text(json.dumps({**vars(args), "out": str(out), "config": config.to_dict(), "simulator": "bpic17, unverändert",
                                              "zuteilung": "learned", "berechtigung": "ordinor, mindestens 30 Ausführungen", "control_flow": "Bank",
                                              "stundensaetze": "künstlich"}, indent=1, ensure_ascii=False), encoding="utf-8")
    with pd.option_context("display.width", 250, "display.max_columns", 60):
        print(table.T.to_string())


if __name__ == "__main__":
    main()
