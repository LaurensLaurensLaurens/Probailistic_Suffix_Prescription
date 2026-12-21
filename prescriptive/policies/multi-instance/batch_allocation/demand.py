"""
Die Karte: je Session-Vorkommen Auftretenshäufigkeit, P10 des Starts, P90 des Endes und mittlere Dauer.

A_i: Suffixe, in denen das Vorkommen auftritt; B_i: davon die mit Freigabe. Filter n_i >= min_count mit festem Nenner; Start-P10 aus
A_i, Ende-P90 und Dauer aus B_i. Die Häufigkeit gewichtet nichts. Bekannte Anfragen und laufende Sessions kommen ohne Filter hinein.
"""
from collections import defaultdict

import numpy as np

from batch_allocation.contracts import FORECAST, REQUESTED, RUNNING, DemandItem

HOUR = 3600.0


def aggregate(case, forecast, now, config):
    """(Items, nicht planbare Items) eines Falls."""
    seen = defaultdict(dict)
    for number, sample in enumerate(forecast.samples):
        for session in sample:
            if number in seen[(session.activity, session.occurrence)]:
                raise ValueError(f"Vorkommen doppelt in einem Suffix: {case.case_id} {session}")
            seen[(session.activity, session.occurrence)][number] = session
    known = {(b.activity, case.counts[b.activity]): (RUNNING, b) for b in case.running}
    if case.request is not None:
        known[(case.request.activity, case.counts[case.request.activity])] = (REQUESTED, case.request)
    items, unplannable = [], []
    for activity, occurrence in list(known) + [k for k in seen if k not in known]:
        sessions = list(seen[(activity, occurrence)].values())
        kind, fact = known.get((activity, occurrence), (FORECAST, None))
        if kind == RUNNING and fact.resource is None:
            continue  # Systemschritt: bindet niemanden
        if kind == FORECAST and len(sessions) < config.min_count:
            continue
        closed = [s for s in sessions if s.end is not None]
        flags = ("degradiert",) if forecast.degraded else ()
        starts = [s.start for s in sessions]
        item = DemandItem((case.case_id, activity, occurrence), kind, len(sessions),
                          start=now if kind != FORECAST else float(np.quantile(starts, config.start_quantile)),
                          end=float("nan"), mean_hours=float("nan"), truncated=len(sessions) - len(closed), flags=flags,
                          fixed_resource=fact.resource if kind == RUNNING else None,
                          start_p90=now if kind != FORECAST else float(np.quantile(starts, config.end_quantile)))
        if closed:
            item.end = float(np.quantile([s.end for s in closed], config.end_quantile))
            item.mean_hours = float(np.mean([(s.end - s.start) / HOUR for s in closed]))
        if not item.end > item.start:
            item.flags += ("kein gültiges Ende",)
            if kind == RUNNING:
                item.end = float("inf")  # konservativ bis zum Ende der Karte sperren
            else:
                unplannable.append(item)
                continue
        items.append(item)
    return items, unplannable
