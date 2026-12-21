"""Bank oder Zufall (Seed wie Bank-Lauf) mit gespeichertem Effektprotokoll; je Fall: eingespielte Abweichungen (gezogen/angewandt)
und Alignment-Abweichungen nach Art (Log-/Modellzug)."""
import argparse, json, os, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/online_200_ep22_q80_20261207_1144'
sys.path.insert(0, str(Path(__file__).parent))
from zufall_lauf import RandomPolicy

def main():
    p = argparse.ArgumentParser(); p.add_argument('--mode', choices=('bank', 'zufall'), required=True)
    p.add_argument('--seed', type=int, default=2026120521); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); a.out = a.out.resolve(); a.out.mkdir(parents=True, exist_ok=False)
    os.environ.update(PSP_CATALOG=str(RUN/'catalog.yaml'), CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1', MPLCONFIGDIR=str(a.out/'matplotlib'))
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths, load_dataset; add_paths()
    import pandas as pd
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator
    import kuenstliche_effekte as ke
    from prescriptive.policies.konformanz_policy import _netz, MODELL, projektion_events
    from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
    from pm4py.objects.log.obj import Event, Trace
    raw, _, _ = load_dataset('bpic17'); sim = Simulator('bpic17', preprocess('bpic17', raw, verbose=False)); del raw
    ke.aktivieren(ke.laden(RUN/'effekte_v5.yaml'))
    pol = RandomPolicy(a.seed + 777) if a.mode == 'zufall' else None
    events, _ = sim.run(700+200+1300, policy=pol, window=(700, 900), seed=a.seed)
    num = events['case:concept:name'].astype(str).str.rsplit('_', n=1).str[-1].astype(int)
    events = events[num.ge(700) & num.lt(900)].sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    log = pd.DataFrame(ke.LETZTE_ENGINE.effect_log)
    log.to_pickle(a.out/'effect_log.pkl')
    net, im, fm = _netz(MODELL)
    rows = []
    for c, g in events.groupby('case:concept:name'):
        spur = projektion_events(g.to_dict('records'))
        ali = alignments.apply_trace(Trace([Event({'concept:name': x}) for x in spur]), net, im, fm)['alignment']
        mv = [f'fehlt: {m}' if l == '>>' else f'zu viel: {l}' for l, m in ali if (l == '>>' and m is not None) or m == '>>']
        e = log[log.case.astype(str) == str(c)] if 'case' in log else log.iloc[0:0]
        drawn = int(e.abweichung.fillna('').str.count(' gezogen;').sum()) if len(e) else 0
        applied = int(e.abweichung_angewandt.fillna(0).astype(bool).sum()) if len(e) else 0
        rows.append({'case': str(c), 'deviations': len(mv), 'moves': mv, 'injected_drawn': drawn, 'injected_applied': applied,
                     'decisions_logged': len(e), 'length': len(spur)})
    df = pd.DataFrame(rows); df.to_pickle(a.out/'cases.pkl')
    moves = collections.Counter(m for ms in df.moves for m in ms)
    cases_with = collections.Counter(m for ms in df.moves for m in set(ms))
    out = {'mode': a.mode, 'seed': a.seed, 'cases': len(df), 'mean_deviations': df.deviations.mean(),
           'conformant_pct': 100*(df.deviations == 0).mean(),
           'injected_drawn_per_case': df.injected_drawn.mean(), 'injected_applied_per_case': df.injected_applied.mean(),
           'cases_with_injected_applied_pct': 100*(df.injected_applied > 0).mean(),
           'mean_dev_cases_with_injected': df[df.injected_applied > 0].deviations.mean(),
           'mean_dev_cases_without_injected': df[df.injected_applied == 0].deviations.mean(),
           'conformant_pct_without_injected': 100*(df[df.injected_applied == 0].deviations == 0).mean(),
           'moves_per_case': {k: v/len(df) for k, v in moves.most_common(12)},
           'cases_with_move_pct': {k: 100*v/len(df) for k, v in cases_with.most_common(12)}}
    (a.out/'result.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print('RESULT', json.dumps(out, ensure_ascii=False))

if __name__ == '__main__':
    main()
