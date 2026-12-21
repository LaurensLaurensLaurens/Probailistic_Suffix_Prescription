"""Policy-Arm der reinen Zeit-Policy (cvt_policy.py) mit den 8 olsv-Netzen im BPIC17-Simulator, Aufbau F (2026-12-09).

Kopie von cvd_ol_run.py (bleibt unverändert) mit Policy CVTPolicy: Option mit dem kleinsten V_T, wenn alle Optionen bei T
epistemisch sicher sind, sonst Bank; die Conformance entscheidet nie. Konfiguration wie Revision 04 (CV4Config; q_constraint wird nicht
benutzt). Abweichungen (Policy und Auswertung) gegen --process-model (process_models/BPIC17_ToBe_bank.bpmn). Der Bank-Arm wird
nicht neu gerechnet; die Pipeline übernimmt ihn.
Aufruf: process-simulation-engine/.venv/bin/python -m prescriptive.policies.uncertainty_policy.cvt_ol_run ...
"""
import argparse
from dataclasses import asdict
from datetime import datetime
import json
import os
from pathlib import Path
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
CONTROL_POINTS = {'angebot_nachlegen', 'annehmen_bei_konzept', 'annehmen_nach_vervollstaendigung', 'handle_leads'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--n-cases', type=int, default=200)
    p.add_argument('--seed', type=int, required=True)
    p.add_argument('--namespace', required=True)
    p.add_argument('--warmup', type=int, default=700)
    p.add_argument('--cooldown', type=int, default=1300)
    p.add_argument('--checkpoint', type=Path, required=True)
    p.add_argument('--catalog', type=Path, required=True)
    p.add_argument('--process-model', type=Path, required=True)
    p.add_argument('--reference', type=Path, required=True, help='referenz.json (s_T, Deckel, q_T/q_D)')
    p.add_argument('--config', type=Path, required=True, help='JSON mit CV4Config-Feldern (eingefroren)')
    p.add_argument('--K', type=int, default=10);p.add_argument('--J', type=int, default=30)
    p.add_argument('--workers', type=int, default=14);p.add_argument('--draw-splits', type=int, default=7)
    p.add_argument('--horizon', type=int, default=100)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    for key in ('checkpoint', 'catalog', 'process_model', 'reference', 'config', 'out'):
        setattr(args, key, getattr(args, key).resolve())
    if args.out.exists():p.error('Ausgabe existiert bereits')
    args.out.mkdir(parents=True)
    os.environ.update(PSP_CATALOG=str(args.catalog), CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
                      OPENBLAS_NUM_THREADS='1', TF_CPP_MIN_LOG_LEVEL='3', TF_NUM_INTRAOP_THREADS='1', TF_NUM_INTEROP_THREADS='1',
                      MPLCONFIGDIR=str(args.out/'matplotlib'))
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    import interventions
    if Path(interventions.CANDIDATES_FILE).resolve() != args.catalog:raise ValueError('Katalog nicht aktiv')
    from preprocessing import preprocess
    import simulation.case_engine_lifecycle_aware as engine_module
    from simulation.dataset_simulator import Simulator, is_trained, model_folder
    from .run import ProgressPolicy, write
    from .cvt_policy import CV4Config, CVTPolicy, option_sampler_class, rates
    if not is_trained(model_folder('bpic17')):raise ValueError('Vortrainiertes Simulatormodell fehlt')
    built = {}
    original = engine_module.build_engine
    def build_engine(*a, **k):
        built['engine'] = original(*a, **k)
        return built['engine']
    engine_module.build_engine = build_engine
    started = time.perf_counter()
    config = CV4Config(**json.loads(args.config.read_text()))
    manifest = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}
    manifest.update(started=datetime.now(ZoneInfo('Europe/Vienna')).isoformat(), status='running', mode='online',
        simulator='bpic17 (plain, no artificial effects), catalog Aufbau F (random allocation)', decision_config=asdict(config),
        policy='cv_erm_t (user request 2026-12-09 morning): pure time policy = Revision 04 always deciding by cycle time, argmin V_T if all options are epistemically safe at T, else bank; conformance never decides')
    write(args.out/'run.json', manifest)
    sampler = option_sampler_class()(args.checkpoint, args.process_model, args.reference, catalog=args.catalog, K=args.K, J=args.J,
                                     workers=args.workers, draw_splits=args.draw_splits, horizon=args.horizon, seed=args.seed)
    sampler.design['population_window'] = {'warmup': args.warmup, 'cooldown': args.cooldown}
    sampler.design.update(policy='cv_erm_t', baseline='none (no bank model); NO_OVERRIDE keeps the simulator bank choice')
    policy = CVTPolicy(sampler, config)
    try:
        raw, _, _ = load_dataset('bpic17')
        simulator = Simulator('bpic17', preprocess('bpic17', raw, verbose=False))
        del raw
        control = {point.name for point in simulator.points if point.kind == 'control_flow'}
        if control != CONTROL_POINTS:raise ValueError(f'Unerwartete Kontrollflusspunkte: {sorted(control)}')
        if not all(sampler.knows(point) for point in simulator.points if point.kind == 'control_flow'):
            raise ValueError('Option-Learner kennt nicht alle Kontrollflusspunkte/Optionen')
        def observe(timestamp, engine):
            write(args.out/'simulation_progress.json', {'updated': datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),
                'elapsed_seconds': time.perf_counter()-started, 'events': len(engine.events), 'active_cases': len(engine.cases),
                'simulated_time': float(timestamp)})
        print('START', json.dumps(manifest, ensure_ascii=False), flush=True)
        events, choices = simulator.run(args.warmup+args.n_cases+args.cooldown, policy=ProgressPolicy(policy, args.out),
            window=(args.warmup, args.warmup+args.n_cases), seed=args.seed, observer=observe, observe_hours=24*7)
        numbers = events['case:concept:name'].astype(str).str.rsplit('_', n=1).str[-1].astype(int)
        events = events[numbers.ge(args.warmup) & numbers.lt(args.warmup+args.n_cases)].copy()
        if events['case:concept:name'].nunique() != args.n_cases:raise ValueError('Bewertete Fallzahl stimmt nicht')
        from .evaluation import case_metrics, summarize_cases
        truncated = set(map(str, built['engine'].truncated_cases))
        cases = case_metrics(events, truncated, args.process_model)
        rename = lambda case: args.namespace+'/'+str(case)
        events['case:concept:name'] = events['case:concept:name'].map(rename)
        events.to_pickle(args.out/'events.pkl')
        cases['case'] = cases['case'].map(rename)
        cases.to_csv(args.out/'cases.csv', index=False)
        if 'case' in choices:choices['case'] = choices['case'].map(rename)
        choices.to_pickle(args.out/'choices.pkl')
        for row in policy.audit:row['case'] = rename(row['case'])
        policy.save_audit(args.out/'audit')
        result = {**summarize_cases(cases), 'mode': 'online', 'seed': args.seed, 'all_truncated_cases': len(truncated),
                  'elapsed_seconds': time.perf_counter()-started, 'counters': dict(policy.counters), 'rates': rates(policy.counters)}
        write(args.out/'result.json', result)
        manifest.update(status='complete', elapsed_seconds=time.perf_counter()-started, design=sampler.design,
                        counters=dict(policy.counters))
        write(args.out/'run.json', manifest)
        print('COMPLETE', json.dumps(result, ensure_ascii=False), flush=True)
    finally:
        sampler.close()
    print(args.out)


if __name__ == '__main__':main()
