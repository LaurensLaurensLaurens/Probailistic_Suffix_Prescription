"""Normale Bankentscheidung am aktuellen Punkt, inklusive Feasibility-Umleitung."""
import numpy as np


def _probabilities(logits, minimum):
    values = np.asarray(logits).copy().reshape(-1)
    if not np.isfinite(values).any():raise ValueError('Keine endlichen Banklogits')
    p = np.exp(values-values.max())
    p /= p.sum()
    if minimum>0:
        values[p<minimum] = -np.inf
        if not np.isfinite(values).any():raise ValueError('Alle Bankaktionen unter Mindestwahrscheinlichkeit')
        p = np.exp(values-values.max());p /= p.sum()
    return p.astype(float)


def bank_weights(context, *, point, case_id, options, time):
    if context is None or context['point']!=point or str(context['case'])!=str(case_id) or not np.isclose(context['time'],time,atol=1e-6,rtol=0):
        raise ValueError('Aktueller Bankentscheidungskontext fehlt oder passt nicht')
    if list(context['feasible_options'])!=list(options):
        raise ValueError('Bankkontext hat andere verfügbare Aktionen')
    ids = context['option_token_ids']
    p = _probabilities(context['logits'],context['min_probability'])
    total = sum(p[i] for i in ids.values())
    if total<=0:raise ValueError('Kein positiver Bank-Support am Entscheidungspunkt')
    unavailable = sum(p[i] for label,i in ids.items() if label not in options)
    # Der Simulator fragt die Policy nur, wenn die erste Bankziehung eine
    # Katalogoption war. Nicht zulässige Katalogoptionen werden anschließend
    # neu unter den zulässigen Optionen gezogen. Diese zweite Verteilung kann
    # wegen der Wahrscheinlichkeitsuntergrenze von der ersten abweichen.
    weights = {label:float(p[ids[label]]/total) for label in options}
    if unavailable>0:
        restricted = np.full_like(np.asarray(context['logits']),-np.inf)
        for label in options:restricted.reshape(-1)[ids[label]]=np.asarray(context['logits']).reshape(-1)[ids[label]]
        replacement = _probabilities(restricted,context['min_probability'])
        for label in options:weights[label] += float(unavailable/total*replacement[ids[label]])
    norm = sum(weights.values())
    if norm<=0:raise ValueError('Keine zulässige Bankfortsetzung')
    return {label:value/norm for label,value in weights.items()}
