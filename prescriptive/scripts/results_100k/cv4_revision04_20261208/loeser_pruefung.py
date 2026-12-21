"""Revision 04 (2026-12-08, 23:55): Prüfung der Alignment-Varianten gegen das Bank-Soll-Modell BPIC17_ToBe_bank.bpmn.

Anlass: Seed 0 des Laufs cv4_c90_12seeds_20261208 hängt seit 23:04 in einem einzelnen GLPK-Simplex (gdb: alle Stack-Proben in
glp_simplex/spx_primal, Speicher konstant). Der erste Versuch (scipy-Löser statt GLPK in pm4py) war um Größenordnungen langsamer
(> 10 min statt 12 s für 1.132 Spuren) und wurde abgebrochen.
Hier: state-equation A* mit GLPK (bisher) gegen Dijkstra ohne LP (pm4py dijkstra_no_heuristics, Zeitlimit prüfbar), an
simulierten vollständigen Spuren (cv_olsv_12seeds_20261208, Bank- und Policy-Arm, 12 Seeds × 200) und an Stressspuren (dieselben
Spuren mit zufällig verdoppelten, vertauschten und eingefügten Events und mit wiederholten Schleifen, Saat fest).
Die Abweichungen sind die Kosten des optimalen Alignments; beide Varianten müssen dieselben Kosten liefern.
Aufruf: process-simulation-engine/.venv/bin/python .../cv4_revision04_20261208/loeser_pruefung.py
Ausgaben: loeser_pruefung.md, loeser_pruefung.csv. Vorlauf mit dijkstra_less_memory (loeser_pruefung_lessmemory.*): 2 von 1.132
simulierten Spuren mit zu hohen Kosten (5 statt 3, 7 statt 5; nicht optimal, Gegenprobe mit no_heuristics = A*) → verworfen.
"""
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):os.environ[_v] = '1'
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OLD = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
MODEL = str(ROOT/'process_models/BPIC17_ToBe_bank.bpmn')
WORKERS, COST, LIMIT = 6, 10000, 60.


def align(args):
    trace, variant = args
    sys.path[:0] = [str(ROOT)]
    from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
    from pm4py.objects.log.obj import Event, Trace
    from prescriptive.policies.konformanz_policy import _netz
    net, im, fm = _netz(MODEL)
    v = alignments.Variants.VERSION_STATE_EQUATION_A_STAR if variant == 'astar' else alignments.Variants.VERSION_DIJKSTRA_NO_HEURISTICS
    started = time.perf_counter()
    result = alignments.apply_trace(Trace([Event({'concept:name': a}) for a in trace]), net, im, fm, variant=v,
                                    parameters={'max_align_time_trace': LIMIT})
    return (None if result is None else int(result['cost']//COST)), time.perf_counter()-started


def stress(traces, n=600, seed=20261208):
    rng = np.random.default_rng(seed)
    pool = [t for t in traces if len(t) >= 8]
    vocab = sorted({a for t in pool for a in t})
    out = set()
    while len(out) < n:
        t = list(pool[rng.integers(len(pool))])
        for _ in range(rng.integers(1, 8)):
            kind, i = rng.integers(4), rng.integers(len(t))
            if kind == 0:t.insert(i, t[i])                                  # Verdopplung
            elif kind == 1 and i+1 < len(t):t[i], t[i+1] = t[i+1], t[i]     # Vertauschung
            elif kind == 2:t.insert(i, vocab[rng.integers(len(vocab))])     # Einfügung
            else:                                                           # Schleife wiederholen
                j = min(len(t), i+int(rng.integers(2, 6)))
                t[j:j] = t[i:j]*int(rng.integers(2, 8))
        out.add(tuple(t))
    return sorted(out, key=len)


def main():
    sys.path[:0] = [str(ROOT)]
    from prescriptive.policies.konformanz_policy import projektion_events
    traces = {}
    for seed in range(12):
        for arm in ('bank', 'online'):
            events = pd.read_pickle(OLD/f'seed{seed}/{arm}/events.pkl')
            for case, part in events.groupby('case:concept:name', sort=False):
                traces.setdefault(projektion_events(part.sort_values('time:timestamp', kind='stable').to_dict('records')), 0)
                traces[projektion_events(part.sort_values('time:timestamp', kind='stable').to_dict('records'))] += 1
    simulated = sorted(traces, key=len)
    sets = {'simuliert': simulated, 'Stress': stress(simulated)}
    rows = []
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        for name, group in sets.items():
            for variant in ('astar', 'dijkstra'):
                started = time.perf_counter()
                res = list(pool.map(align, [(t, variant) for t in group], chunksize=4))
                print(f'{name} {variant}: {len(group)} Spuren, {time.perf_counter()-started:.0f} s', flush=True)
                for t, (d, s) in zip(group, res):rows.append({'set': name, 'variant': variant, 'length': len(t), 'D': d, 'seconds': s,
                                                              'trace': ' > '.join(t)})
    table = pd.DataFrame(rows)
    table.to_csv(HERE/'loeser_pruefung.csv', index=False)
    lines = ['# Alignment-Varianten gegen das Bank-Soll-Modell: state-equation A* (GLPK) gegen Dijkstra ohne Heuristik (no_heuristics)', '',
             f'Zeitlimit je Spur {LIMIT:g} s (None = überschritten). Simulierte Spuren: {len(simulated)} verschiedene aus cv_olsv (12 Seeds, '
             f'Bank und Policy). Stressspuren: {len(sets["Stress"])} (verdoppelt, vertauscht, eingefügt, Schleifen wiederholt).', '',
             '| Satz | Variante | Spuren | Länge max | Zeit Median (s) | P99 (s) | max (s) | Summe (s) | Zeitlimit überschritten |',
             '|---|---|---|---|---|---|---|---|---|']
    for (name, variant), g in table.groupby(['set', 'variant'], sort=False):
        lines.append(f'| {name} | {variant} | {len(g)} | {g.length.max()} | {g.seconds.median():.4f} | {g.seconds.quantile(.99):.3f} | '
                     f'{g.seconds.max():.2f} | {g.seconds.sum():.0f} | {int(g.D.isna().sum())} |')
    lines += ['']
    for name, g in table.groupby('set', sort=False):
        a = g[g.variant == 'astar'].reset_index(drop=True)
        d = g[g.variant == 'dijkstra'].reset_index(drop=True)
        both = a.D.notna() & d.D.notna()
        lines.append(f'- {name}: gleiche Abweichungen in {(a.D[both] == d.D[both]).mean():.2%} der {int(both.sum())} beidseitig gelösten Spuren; '
                     f'größte Differenz {int((a.D[both]-d.D[both]).abs().max()) if both.any() else "–"}; mittleres D {a.D[both].mean():.2f}.')
    (HERE/'loeser_pruefung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
