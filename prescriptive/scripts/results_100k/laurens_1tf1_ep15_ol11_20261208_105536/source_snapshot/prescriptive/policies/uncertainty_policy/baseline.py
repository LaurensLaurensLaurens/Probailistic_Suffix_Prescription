"""Baseline am aktuellen Punkt: normale Bankentscheidung oder gleichverteilter Zufall.

bank: Bankwahrscheinlichkeiten inklusive Feasibility-Umleitung (Läufe bis 2026-12-07).
random (seit 2026-12-07): gleichverteilt unter den zulässigen Optionen bei jedem
Besuch, wie im RCT der Trainingsdaten. Die Wahl ist an (Saat, Fall, Punkt,
Besuchsnummer) gebunden statt an einen fortlaufenden Zufallsstrom. Zufallsarm und
Rückfall der Policy wählen deshalb bei gleicher Fallgeschichte dieselbe Option,
unabhängig von der Reihenfolge der Aufrufe im Simulator.
"""
from collections import Counter
import hashlib

import numpy as np


BASELINE_MODES=('bank','random')
RANDOM_BASELINE_DESIGN='uniform random mixture at current decision; fallback and comparison arm keyed per (seed, case, point, visit)'


def uniform_weights(options):
    if not options:raise ValueError('Keine verfügbaren Aktionen')
    return {label:1/len(options) for label in options}


class RandomBaseline:
    """Gleichverteilte Wahl je (Saat, Fall, Punkt, Besuch); zählt jeden Besuch eines Kontrollflusspunkts."""
    def __init__(self,seed):
        self.seed=int(seed)
        self.visits=Counter()

    def choose(self,point,case,options):
        if point.kind!='control_flow':return None
        key=(str(case.case_id),point.name)
        self.visits[key]+=1
        if len(options)<2:return None
        digest=hashlib.blake2b(f'{self.seed}|{key[0]}|{key[1]}|{self.visits[key]}'.encode(),digest_size=8).digest()
        rng=np.random.default_rng(int.from_bytes(digest,'little'))
        return options[int(rng.integers(len(options)))]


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
