"""
Liest den beobachtbaren Zustand der Engine (simulation/case_engine_lifecycle_aware.py), ohne sie zu ändern. Bewusst nicht gelesen:
das schon gezogene nächste Event eines Falls (case.pending), die Ereignis-Warteschlange, Modellzustand und Zufallszahlen. Fälle
ohne beobachtetes Event gehören noch nicht zur Planung.
"""
from batch_allocation.contracts import Binding, CaseState, Request, StateSnapshot
from batch_allocation.sessions import observed


def _seconds(timestamp):
    from simulation.case_engine_lifecycle_aware import to_seconds
    return to_seconds(timestamp)


def snapshot(engine, now, trigger=None) -> StateSnapshot:
    """trigger: die Aufgabe (resources.case_allocation.Task), für die gerade jemand gesucht wird."""
    requests = {task.case_id: Request(task.case_id, task.activity, task.opening, task.since) for task in engine.waiting}
    busy = dict(engine.busy)
    cases = []
    for case in engine.cases.values():
        if not case.prefix:
            continue
        counts, opened = observed(case.prefix)
        committed = None
        for activity in case.sessions:
            if activity not in opened:
                # Nach einer Wartezeit teilt die Engine zu und schreibt das start/resume-Event im selben Augenblick danach
                last = next((e["lifecycle:transition"] for e in reversed(case.prefix) if e["concept:name"] == activity), None)
                committed = (activity, "resume" if last == "suspend" else "start")
                counts[activity] = counts.get(activity, 0) + 1
        running = []
        for activity, resource in case.sessions.items():
            held = busy.get(resource)
            real = held is not None and held[:2] == (case.case_id, activity)
            since = held[2] if real else next((_seconds(e["time:timestamp"]) for e in reversed(case.prefix)
                                               if e["concept:name"] == activity and e["lifecycle:transition"] in ("start", "resume")), now)
            running.append(Binding(activity, resource if real else None, since))
        request = requests.get(case.case_id)
        if request is not None:
            counts[request.activity] = counts.get(request.activity, 0) + 1
        cases.append(CaseState(case.case_id, tuple(case.prefix), _seconds(case.prefix[-1]["time:timestamp"]), counts,
                               tuple(running), request, committed))
    chosen = None if trigger is None else Request(trigger.case_id, trigger.activity, trigger.opening, trigger.since)
    return StateSnapshot(float(now), tuple(cases), busy, chosen, len(engine.events))


class Resources:
    """Eignung, Dienstplan und Belegung über die Funktionen der Engine (Berechtigung und Erfahrungsschwelle samt Lockerung dort)."""

    def __init__(self, engine):
        self.engine = engine

    def eligible(self, activity):
        return list(self.engine.eligible_for(activity))

    def on_duty(self, activity, time):
        """Geeignet und zu diesem Zeitpunkt im Dienst, belegt oder nicht."""
        return list(self.engine.on_duty_eligible(activity, time))

    def available_now(self, activity, now):
        return list(self.engine.free_candidates(activity, now))
