"""Policy-Arm Revision 04 (cv4_policy.CV4Policy, unverändert) mit den 11 Optionsnetzen von Laurens-1TF1 ep15 im
v5-Simulator mit künstlichen Effekten (Nutzerwunsch 2026-12-09 vormittags).

Neue Datei; cv4_ol_run.py (echter Aufbau F) und run.py (v5) bleiben unverändert. Simulator-Aufbau wie run.py (v5-Katalog,
gelernte Zuteilung, effekte_v5.yaml über kuenstliche_effekte.aktivieren, 5 Kontrollflusspunkte). Ziehungen wie im
CV/ERM-Lauf der 11 Netze (cv_option_sampler.OptionCVSampler: Netz je Punkt × Option, erzwungene erste Decoder-Option,
K 10 × J 30, eine Decoder-Maske je Entscheidung, Horizont 100, Abweichungen gegen --process-model), aber ohne
Bank-Mischung (Revision 04 hat kein Bankmodell; NO_OVERRIDE lässt die gezogene Simulatorwahl stehen).
Der Bank-Arm kommt aus run.py --policy cv --mode bank (gleiche Saat); die Pipeline cv4_v5_pipeline.py paart beide.
Aufruf: process-simulation-engine/.venv/bin/python -m prescriptive.policies.uncertainty_policy.cv4_v5_run ...
"""
import argparse
from dataclasses import asdict
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]


def option_only_sampler_class():
    """OptionCVSampler mit Schnittstelle sample(point, events, options, time): nur die Optionen, keine Bank-Mischung."""
    import numpy as np
    from .cv_option_sampler import OptionCVSampler, _evaluate
    from .cv_sampler import FIELDS, OutcomeDraws, _sample
    from .sampler import SamplingFailure

    class OptionOnlyCVSampler(OptionCVSampler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.design.update(policy='cv_erm_r4', baseline='none (no bank model, no bank mixture); NO_OVERRIDE keeps the drawn simulator choice')

        def sample(self, point, events, options, time):
            if not options or not self.knows(point):raise SamplingFailure('Unknown point or no available options')
            if point.kind != 'control_flow':raise SamplingFailure('Only control-flow points')
            from interventions import option_token
            selected_routes = {o: self.routes[(point.name, option_token(o))]['id'] for o in options}
            seed = int(self.rng.integers(2**31-1))
            n = self.K*self.J
            blocks = [(int(x[0]), int(x[-1])+1) for x in np.array_split(np.arange(n), min(n, self.draw_splits)) if len(x)]
            jobs = [(point.name, events, option, seed, n, begin, end, self.horizon) for option in options for begin, end in blocks]
            try:
                rows = (list(self.pool.map(_evaluate, jobs)) if self.pool else
                        [_sample(self.router.get(point.name, job[2]), self.process_model, self.caps, self.default_cap, job[1:]) for job in jobs])
            except Exception as error:   # z. B. AlignmentZeitlimit in einem Arbeitsprozess → Ziehfehler, die Bank entscheidet
                raise SamplingFailure(f'{type(error).__name__}: {error}') from error
            draws = {}
            for i, option in enumerate(options):
                selected = rows[i*len(blocks):(i+1)*len(blocks)]
                draws[option] = OutcomeDraws(**{name: np.concatenate([r[name] for r in selected]).reshape(self.K, self.J) for name in FIELDS})
            self.last_sampling = {'seed': seed, 'option_networks': selected_routes, 'actual_network_suffixes': len(options)*n,
                                  'truncated_suffixes': int(sum(np.sum(draws[o].truncated) for o in options)),
                                  'capped_gaps': int(sum(np.sum(draws[o].capped) for o in options))}
            return draws
    return OptionOnlyCVSampler


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--n-cases', type=int, default=200)
    p.add_argument('--seed', type=int, required=True)
    p.add_argument('--namespace', required=True)
    p.add_argument('--warmup', type=int, default=700)
    p.add_argument('--cooldown', type=int, default=1300)
    p.add_argument('--checkpoint', type=Path, required=True, help='Bündel mit option_networks.json und networks/')
    p.add_argument('--catalog', type=Path, required=True)
    p.add_argument('--effects', type=Path, required=True)
    p.add_argument('--process-model', type=Path, required=True)
    p.add_argument('--reference', type=Path, required=True, help='referenz.json (s_T, Deckel)')
    p.add_argument('--config', type=Path, required=True, help='JSON mit CV4Config-Feldern (eingefroren)')
    p.add_argument('--K', type=int, default=10);p.add_argument('--J', type=int, default=30)
    p.add_argument('--workers', type=int, default=14);p.add_argument('--draw-splits', type=int, default=7)
    p.add_argument('--horizon', type=int, default=100)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    for key in ('checkpoint', 'catalog', 'effects', 'process_model', 'reference', 'config', 'out'):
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
    from simulation.dataset_simulator import Simulator, is_trained, model_folder
    import kuenstliche_effekte as ke
    from .run import ProgressPolicy, write
    from .cv4_policy import CV4Config, CV4Policy, rates
    if not is_trained(model_folder('bpic17')):raise ValueError('Vortrainiertes Simulatormodell fehlt')
    started = time.perf_counter()
    raw_config = json.loads(args.config.read_text())
    contrast = raw_config.get('contrast_delta') is not None   # Revision 04 mit Kontrast-Nebenbedingung (cv4k_policy)
    if contrast:
        from .cv4k_policy import CV4KConfig, CV4KPolicy
        config = CV4KConfig(**raw_config)
    else:
        config = CV4Config(**{k: v for k, v in raw_config.items() if k != 'contrast_delta'})
    manifest = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}
    manifest.update(started=datetime.now(ZoneInfo('Europe/Vienna')).isoformat(), status='running', mode='online',
        simulator='bpic17 v5 (artificial effects effekte_v5.yaml), v5 catalog (learned allocation, 5 control-flow points)',
        decision_config=asdict(config), contrast_constraint=contrast,
        policy='cv_erm_r4 (user spec Revision 04, 2026-12-08 late evening): per-objective decision rights, time with conformance '
               'constraint, no bank model; here with the 11 Laurens-1TF1 ep15 option networks in v5'
               + (' | variant cv_erm_r4k: contrast constraint V_D(a_T) - V_D(a_D) <= delta (cv4k_policy)' if contrast else ''))
    write(args.out/'run.json', manifest)
    sampler = option_only_sampler_class()(args.checkpoint, args.process_model, args.reference, catalog=args.catalog, K=args.K, J=args.J,
                                          workers=args.workers, draw_splits=args.draw_splits, horizon=args.horizon, seed=args.seed)
    sampler.design['population_window'] = {'warmup': args.warmup, 'cooldown': args.cooldown}
    sampler.design['simulation_effects_sha256'] = hashlib.sha256(args.effects.read_bytes()).hexdigest()
    policy = (CV4KPolicy if contrast else CV4Policy)(sampler, config)
    try:
        raw, _, _ = load_dataset('bpic17')
        simulator = Simulator('bpic17', preprocess('bpic17', raw, verbose=False))
        del raw
        if len(simulator.points) != 5 or any(point.kind != 'control_flow' for point in simulator.points):
            raise ValueError('v5 erwartet fünf Kontrollflusspunkte ohne Mitarbeiterinterventionen')
        if not all(sampler.knows(point) for point in simulator.points):raise ValueError('Optionsnetze kennen nicht alle Punkte')
        if set(config.q_constraint) != {point.name for point in simulator.points}:raise ValueError('q_constraint passt nicht zu den Punkten')
        ke.aktivieren(ke.laden(args.effects))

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
        truncated = set(map(str, ke.LETZTE_ENGINE.truncated_cases))
        cases = case_metrics(events, truncated, args.process_model)
        rename = lambda case: args.namespace+'/'+str(case)
        events['case:concept:name'] = events['case:concept:name'].map(rename)
        events.to_pickle(args.out/'events.pkl')
        cases['case'] = cases['case'].map(rename)
        cases.to_csv(args.out/'cases.csv', index=False)
        if 'case' in choices:choices['case'] = choices['case'].map(rename)
        choices.to_pickle(args.out/'choices.pkl')
        (args.out/'cases.json').write_text(json.dumps(sorted(events['case:concept:name'].unique().tolist())))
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
