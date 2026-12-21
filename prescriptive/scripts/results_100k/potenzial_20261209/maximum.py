"""Was ist maximal herauszuholen? (2026-12-09 vormittags, Nutzerfrage nach der Übersicht der Läufe)
Zerlegt die Abweichungen je Fall (Alignment gegen BPIC17_ToBe_bank.bpmn, pm4py dijkstra_no_heuristics wie die Bewertung) in Züge, für die Bank
und die wichtigsten Arme, 12 Seeds × 200 bewertete Fälle (Application_700 … 899). Logzug „+A (nach B)“ = A passt dort nicht ins Modell,
Modellzug „−A“ = das Modell verlangt A, der Fall hat es nicht.
Ausgabe: maximum.md (Züge je 100 Fälle je Arm), maximum.csv (alle Züge), maximum_faelle.csv (Abweichungen je Fall und Arm).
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
RES = ROOT/'prescriptive/policies/uncertainty_policy/results'
sys.path.insert(0, str(HERE))
from leads_abweichungen import _setup, moves          # gleiches Alignment und gleiche Zugdarstellung


def sources():
    sys.path.insert(0, str(HERE.parent/'modellvergleich_20261116'))
    from f_zwoelf_auswerten import folder
    return {'Bank': lambda s: RES/f'cv_olsv_12seeds_20261208/seed{s}/bank/events.pkl',
            'feste Regel': lambda s: Path(folder('regel', s))/'events.pkl',
            'senden + ohne FT': lambda s: HERE/f'senden_ohne_ft_seed{s}/events.pkl',
            'ohne FT, Leads start, Sperre': lambda s: HERE/f'ohne_ft_leads_start_g_seed{s}/events.pkl',
            'reine Conformance': lambda s: RES/f'cvd_12seeds_20261209/seed{s}/online/events.pkl',
            'Rev 04 P80': lambda s: RES/f'cv4_c80_12seeds_20261208/seed{s}/online/events.pkl'}


def main():
    _setup()
    from prescriptive.policies.konformanz_policy import projektion_events
    number = lambda c: int(str(c).rsplit('_', 1)[-1])
    traces = {}
    for arm, path in sources().items():
        for s in range(12):
            events = pd.read_pickle(path(s))
            for c, part in events.groupby('case:concept:name', sort=False):
                if 700 <= number(c) < 900:traces[arm, s, number(c)] = projektion_events(part.to_dict('records'))
    unique = sorted(set(traces.values()))
    print(f'{len(traces)} Fälle, {len(unique)} verschiedene Spuren', flush=True)
    with get_context('spawn').Pool(8, initializer=_setup) as pool:
        result = dict(zip(unique, pool.map(moves, unique, chunksize=8)))
    arms = list(sources())
    rows, count, cases = [], {a: Counter() for a in arms}, Counter()
    for (arm, s, n), t in traces.items():
        d, m = result[t]
        rows.append({'arm': arm, 'seed': s, 'case': n, 'deviations': d})
        count[arm].update(m)
        cases[arm] += 1
    pd.DataFrame(rows).to_csv(HERE/'maximum_faelle.csv', index=False)
    keys = sorted(set().union(*count.values()), key=lambda k: -count['Bank'][k])
    table = pd.DataFrame({a: [100*count[a][k]/cases[a] for k in keys] for a in arms}, index=keys)
    table.to_csv(HERE/'maximum.csv')
    per_case = pd.DataFrame(rows).groupby('arm').deviations.mean().reindex(arms)
    lines = ['# Woher kommen die Abweichungen? Züge je 100 Fälle (Bank-Soll-Modell, 12 Seeds × 200 Fälle)', '',
             'Abweichungen je Fall: ' + ' · '.join(f'{a} {per_case[a]:.3f}' for a in arms), '',
             '| Zug | ' + ' | '.join(arms) + ' |', '|---|' + '---|'*len(arms)]
    for k in table.index[:30]:
        lines.append(f'| {k} | ' + ' | '.join(f'{table.loc[k, a]:.1f}' for a in arms) + ' |')
    rest = table.iloc[30:].sum()
    lines += ['| übrige Züge | ' + ' | '.join(f'{rest[a]:.1f}' for a in arms) + ' |', '']
    (HERE/'maximum.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
