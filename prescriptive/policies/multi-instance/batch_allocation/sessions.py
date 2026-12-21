"""
Work Sessions aus Events, nach der Regel der Engine: start/resume eines Arbeitsschritts bindet jemanden, wenn der Schritt im Fall
noch nicht offen ist; suspend, complete, ate_abort und withdraw geben frei; am Fallende wird alles frei. schedule, A_ und O_ binden nie.
"""
from collections import Counter

from batch_allocation.contracts import SessionSample

OPENING, CLOSING = ("start", "resume"), ("suspend", "complete", "ate_abort", "withdraw")
WORK_PREFIX, EOS, TRUNCATED = "W_", "EOS", "abgeschnitten"


def split(label):
    activity, _, lifecycle = label.rpartition("|")
    return activity, lifecycle


def is_opening(label):
    activity, lifecycle = split(label)
    return activity.startswith(WORK_PREFIX) and lifecycle in OPENING


def is_closing(label):
    activity, lifecycle = split(label)
    return activity.startswith(WORK_PREFIX) and lifecycle in CLOSING


def observed(prefix):
    """(Bindungen je Arbeitsschritt, offene Arbeitsschritte -> Lifecycle ihres Beginns) aus den beobachteten Events."""
    counts, opened = Counter(), {}
    for event in prefix:
        activity, lifecycle = event["concept:name"], event["lifecycle:transition"]
        if not activity.startswith(WORK_PREFIX):
            continue
        if lifecycle in OPENING and activity not in opened:
            counts[activity] += 1
            opened[activity] = lifecycle
        elif lifecycle in CLOSING:
            opened.pop(activity, None)
    return dict(counts), opened


def parse(events, ended, counts, known, base_events):
    """
    events: [(Token Aktivität|Lifecycle, Zeitpunkt)] eines Suffixes in Zeitfolge; ended: der Suffix endet mit EOS.
    counts: Bindungen je Arbeitsschritt bis zum Batchbeginn (laufende und angeforderte mitgezählt).
    known: schon offene Sessions, Arbeitsschritt -> Beginn. Neue Sessions zählen nur, wenn sie unter den ersten
    base_events Events beginnen; danach schließen nur noch die offenen. Ohne Freigabe bis zum Limit: end None.
    """
    counts = dict(counts)
    opened = {activity: (counts[activity], start, True) for activity, start in known.items()}
    unplanned = set()  # nach dem Horizont begonnen: nicht Teil der Karte, ihr Ende gehört zu keiner geplanten Session
    sessions = []
    for number, (label, time) in enumerate(events, start=1):
        activity, lifecycle = split(label)
        if not activity.startswith(WORK_PREFIX):
            continue
        if lifecycle in OPENING and activity not in opened and activity not in unplanned:
            if number > base_events:
                unplanned.add(activity)
                continue
            counts[activity] = counts.get(activity, 0) + 1
            opened[activity] = (counts[activity], time, False)
        elif lifecycle in CLOSING:
            unplanned.discard(activity)
            if activity in opened:
                occurrence, start, was_known = opened.pop(activity)
                sessions.append(SessionSample(activity, occurrence, start, time, lifecycle, was_known))
    last = events[-1][1] if events else None
    for activity, (occurrence, start, was_known) in opened.items():
        # Fallende gibt alle Bindungen frei; ohne ein einziges Event endet der Fall am bekannten Zeitpunkt selbst
        end = max(last if last is not None else start, start) if ended else None
        sessions.append(SessionSample(activity, occurrence, start, end, EOS if ended else TRUNCATED, was_known))
    return sessions
