"""Woher kommen die zusätzlichen Abweichungen, wenn Leads bearbeitet werden? (2026-12-09 nachts, zur Frage „Normmodell nochmal anpassen?“)
Vergleich regel_ohne_ft (Leads withdraw) gegen ohne_ft_leads_start (Leads start), sonst gleiche Regel, 12 Seeds × 200 Fälle.
Je Fall Alignment gegen das Bank-Soll-Modell (BPIC17_ToBe_bank.bpmn, pm4py dijkstra_no_heuristics, wie die Bewertung) mit Zügen:
Logzug „+A (nach B)“ = A kommt im Fall vor, passt dort aber nicht ins Modell; Modellzug „−A“ = das Modell verlangt A, der Fall hat es nicht.
Ausgabe: leads_abweichungen.md (Züge je 100 Fälle je Arm, größte Unterschiede; nur Fälle mit Leads-Entscheidung und alle Fälle).
"""
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):os.environ[_v] = '1'
from collections import Counter
from multiprocessing import get_context
from pathlib import Path
import sys

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
MODEL = str(ROOT/'process_models/BPIC17_ToBe_bank.bpmn')
ARMS = ('regel_ohne_ft', 'ohne_ft_leads_start')
_NET = {}


def _setup():
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]


def moves(trace):
    import pm4py
    from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
    from pm4py.objects.log.obj import Event, Trace
    if 'net' not in _NET:_NET['net'] = pm4py.convert_to_petri_net(pm4py.read_bpmn(MODEL))
    net, im, fm = _NET['net']
    result = alignments.apply_trace(Trace([Event({'concept:name': a}) for a in trace]), net, im, fm,
                                    variant=alignments.Variants.VERSION_DIJKSTRA_NO_HEURISTICS, parameters={'max_align_time_trace': 120.})
    out, last = [], 'Start'
    for log, model in result['alignment']:
        if log != '>>' and model == '>>':out.append(f'+{log} (nach {last})')
        elif log == '>>' and model is not None:out.append(f'−{model}')
        if log != '>>':last = log
    return int(result['cost']//10000), tuple(out)


def main():
    _setup()
    from prescriptive.policies.konformanz_policy import projektion_events
    number = lambda c: int(str(c).rsplit('_', 1)[-1])
    traces, leads = {}, {}
    for arm in ARMS:
        for s in range(12):
            events = pd.read_pickle(HERE/f'{arm}_seed{s}/events.pkl')
            for c, part in events.groupby('case:concept:name', sort=False):
                if 700 <= number(c) < 900:traces[arm, s, number(c)] = projektion_events(part.to_dict('records'))
            ch = pd.read_csv(HERE/f'{arm}_seed{s}/choices.csv')
            leads.update({(arm, s, number(c)): True for c in ch[ch.point == 'handle_leads'].case})
    unique = sorted(set(traces.values()))
    with get_context('spawn').Pool(6, initializer=_setup) as pool:
        result = dict(zip(unique, pool.map(moves, unique, chunksize=8)))
    lines = ['# Leads bearbeiten (start) gegen withdraw: Herkunft der Abweichungen (Bank-Soll-Modell, Regel ohne Fast Track sonst)', '']
    for title, keep in (('Fälle mit Leads-Entscheidung', lambda k: leads.get(k, False)), ('alle Fälle', lambda k: True)):
        count = {arm: Counter() for arm in ARMS}
        cases = Counter()
        nonconf = Counter()
        for k, t in traces.items():
            if not keep(k):continue
            arm = k[0]
            cases[arm] += 1
            d, m = result[t]
            nonconf[arm] += d > 0
            count[arm].update(m)
        lines += [f'## {title}', '', ' · '.join(f'{arm}: {cases[arm]} Fälle, nicht konform {100*nonconf[arm]/cases[arm]:.1f} %' for arm in ARMS), '',
                  '| Zug | ' + ' | '.join(f'{a} je 100 Fälle' for a in ARMS) + ' | Unterschied |', '|---|---|---|---|']
        keys = set(count[ARMS[0]]) | set(count[ARMS[1]])
        rate = lambda arm, key: 100*count[arm][key]/cases[arm]
        for key in sorted(keys, key=lambda x: -abs(rate(ARMS[1], x)-rate(ARMS[0], x)))[:12]:
            lines.append(f'| {key} | {rate(ARMS[0], key):.1f} | {rate(ARMS[1], key):.1f} | {rate(ARMS[1], key)-rate(ARMS[0], key):+.1f} |')
        lines.append('')
    (HERE/'leads_abweichungen.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
