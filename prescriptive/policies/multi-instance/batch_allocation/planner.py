"""Ein Batch: Zustand -> Suffixe -> Karte -> zulässige Mitarbeiter -> Zuordnung. Keine Wirkung auf den Simulator."""
import time
from dataclasses import dataclass, field
from typing import Dict, List

from batch_allocation import bilp
from batch_allocation.contracts import FORECAST, REQUESTED, RUNNING, DemandItem, StateSnapshot
from batch_allocation.demand import aggregate


@dataclass
class Plan:
    state: StateSnapshot
    items: List[DemandItem]
    unplannable: List[DemandItem]
    queued: List[DemandItem]  # bekannte Anfragen, für die gerade niemand frei ist: bleiben in der Warteschlange
    solution: bilp.Solution
    seconds: Dict[str, float] = field(default_factory=dict)
    sampling: Dict[str, int] = field(default_factory=dict)
    degraded: int = 0  # Fälle mit weniger gültigen Suffixen als verlangt


def build_map(state, forecasts, resources, config):
    """Die Karte mit zulässigen Mitarbeitern: Prognosen müssen am P10-Start im Dienst sein, Anfragen jetzt frei."""
    items, unplannable, queued = [], [], []
    for case in state.cases:
        planned, lost = aggregate(case, forecasts[case.case_id], state.now, config)
        unplannable += lost
        for item in planned:
            if item.kind != RUNNING and not resources.eligible(item.activity):
                continue  # macht nur das System
            if item.kind == FORECAST:
                item.eligible = resources.on_duty(item.activity, item.start)
            elif item.kind == REQUESTED:
                item.eligible = resources.available_now(item.activity, state.now)
                if not item.eligible:
                    queued.append(item)
                    continue
            items.append(item)
    return items, unplannable, queued


def build_plan(state, sampler, resources, rates, config) -> Plan:
    clock = [time.perf_counter()]
    forecasts = sampler.forecast(state)
    clock.append(time.perf_counter())
    items, unplannable, queued = build_map(state, forecasts, resources, config)
    clock.append(time.perf_counter())
    trigger = None
    if state.trigger is not None:
        trigger = next((i.key for i in items if i.kind == REQUESTED and i.case_id == state.trigger.case_id), None)
    solution = bilp.solve(items, rates, config.solver_seconds, config.mip_rel_gap, config.tie_break_eur, trigger)
    clock.append(time.perf_counter())
    return Plan(state, items, unplannable, queued, solution,
                dict(zip(("suffixe", "karte", "bilp"), (b - a for a, b in zip(clock, clock[1:])))), dict(sampler.stats),
                sum(f.degraded for f in forecasts.values()))
