"""Bank und Zufall (5 Seeds × 200) gegen ein BPMN (Standard: ursprüngliches BPIC17_ToBe): konform, Abweichungen, Fitness, häufigste Züge.
Alignments parallel mit Zeitlimit je Spur (pm4py max_align_time_trace); Zeitüberschreitungen werden gezählt, nicht geschätzt."""
import sys, json, collections, multiprocessing as mp
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).parent
MODEL = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/'process_models/BPIC17_ToBe.bpmn'
R = ROOT/'prescriptive/policies/uncertainty_policy/results'
BANKS = [R/'online_200_ep22_q80_20261207_1144/bank'] + [R/f'online_joint_5x200_ep12_20261206/seed_{s}/bank' for s in (2026120621, 2026120622, 2026120623, 2026120624)]
RANDOM = [HERE/f'seed_{s}' for s in (2026120521, 2026120621, 2026120622, 2026120623, 2026120624)]
NET = None

def init():
    global NET
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    import pm4py
    NET = pm4py.convert_to_petri_net(pm4py.read_bpmn(str(MODEL)))

def align(spur):
    from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
    from pm4py.objects.log.obj import Event, Trace
    net, im, fm = NET
    P = alignments.Parameters
    r = alignments.apply_trace(Trace([Event({'concept:name': a}) for a in spur]), net, im, fm,
                               parameters={P.PARAM_MAX_ALIGN_TIME_TRACE: 60})
    if r is None or r.get('alignment') is None:
        return None
    mv = [f'fehlt: {m}' if l == '>>' else f'zu viel: {l}' for l, m in r['alignment'] if (l == '>>' and m is not None) or m == '>>']
    return len(mv), r.get('fitness'), mv

def traces(folders):
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths; add_paths()
    import pandas as pd
    from prescriptive.policies.konformanz_policy import projektion_events
    out = []
    for f in folders:
        ev = pd.read_pickle(f/'events.pkl').sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
        out += [projektion_events(g.to_dict('records')) for _, g in ev.groupby('case:concept:name')]
    return out

if __name__ == '__main__':
    result = {'model': str(MODEL)}
    with mp.get_context('spawn').Pool(8, initializer=init) as pool:
        for name, folders in (('bank', BANKS), ('zufall', RANDOM)):
            ts = traces(folders)
            res = pool.map(align, ts, chunksize=4)
            ok = [r for r in res if r is not None]
            moves = collections.Counter(m for r in ok for m in set(r[2]))
            import numpy as np
            fit = np.array([r[1] for r in ok]); dev = np.array([r[0] for r in ok])
            np.save(HERE/f'fitness_{MODEL.stem}_{name}.npy', fit)
            q = {f'q{int(100*x)}': round(float(np.quantile(fit, x)), 4) for x in (.1, .25, .5, .75, .9)}
            low75 = fit[fit <= np.quantile(fit, .75)]
            print(name, 'Fitness-Quantile', q, '| Mittel der unteren 75 %', round(float(low75.mean()), 4),
                  '| Abweichungen am 25/75-%-Quantil', float(np.quantile(dev, .75)), float(np.quantile(dev, .25)), flush=True)
            result[name] = {'cases': len(ts), 'timeouts': len(ts)-len(ok),
                            'conformant_pct': 100*sum(r[0] == 0 for r in ok)/len(ok),
                            'mean_deviations': sum(r[0] for r in ok)/len(ok),
                            'mean_fitness': sum(r[1] for r in ok)/len(ok),
                            'top_moves_pct_cases': {k: round(100*v/len(ok), 1) for k, v in moves.most_common(12)}}
            print(name, json.dumps(result[name], ensure_ascii=False), flush=True)
    (HERE/f'konformitaet_{MODEL.stem}.json').write_text(json.dumps(result, indent=1, ensure_ascii=False))
