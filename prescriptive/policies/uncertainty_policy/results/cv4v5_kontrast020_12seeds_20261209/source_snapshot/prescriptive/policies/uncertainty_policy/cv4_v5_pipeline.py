"""Revision 04 mit den 11 Optionsnetzen von Laurens-1TF1 ep15 im v5-Simulator gegen die Bank, 12 Seeds (2026-12-09).

Gegenstück zu cv4_ol_pipeline.py (echter Aufbau F, bleibt unverändert):
- Policy cv4_v5_run / CV4Policy (unverändert): Entscheidungsberechtigung je Zielgröße, Zeit mit Conformance-Nebenbedingung
  V_D(a_T) ≤ q_constraint(p), kein Bankmodell.
- Konfiguration CV4Config: τ_T/τ_D aus results_100k/cv4_v5_20261209/kalibrierung.json (Verfahren von Revision 02/03 auf den
  11 Netzen), q_T/q_D (ERM-Schalter) und D_distribution aus referenz.json (v5-RCT60k-Trainingslog, Nicht-Testfälle);
  q_constraint = nearest-rank-Perzentil (--percentile, Standard 90) der historischen Abweichungen je Punkt, oder fest
  (--q-constraint-fixed) für alle Punkte.
- Prozessmodell BPIC17_ToBe_angepasst.bpmn (Nutzerentscheidung 2026-12-09, wie alle v5-Läufe).
- Bank-Arm je Seed: run.py --policy cv --mode bank (v5, gleiche Saat, ohne Policy), gleichzeitig mit dem Policy-Arm.
`--parallel` Seeds gleichzeitig; je Seed ein Bank- und ein Policy-Prozess (dieser mit --workers Ziehprozessen).
"""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import numpy as np

from .pipeline import load, now, sha
from .run import ROOT, write

OL11 = ROOT/'prescriptive/scripts/results_100k/laurens_1tf1_ep15_ol11_20261208_105536'
BUNDLE = OL11/'checkpoint_bundle'
PREP = ROOT/'prescriptive/scripts/results_100k/cv4_v5_20261209'
PROCESS_MODEL = ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn'


def label(manifest):
    q = manifest.get('q_constraint_fixed')
    rule = f'q_D fest {q:g}' if q is not None else f"hist. P{manifest['percentile']:g} von D"
    if manifest.get('contrast_delta') is not None:rule = f"Kontrast V_D(a_T) − V_D(a_D) ≤ {manifest['contrast_delta']:g}"
    return f'CV/ERM Revision 04 · Laurens-1TF1 ep15, 11 Optionsnetze · v5 · Zeit mit Conformance-Nebenbedingung ({rule})'


def prepare(args):
    from .cv4_policy import CV4Config, nearest_rank_from_distribution
    from .cv_option_sampler import load_routes
    args.out.mkdir(parents=True, exist_ok=False)
    reference, calibration = load(PREP/'referenz.json'), load(PREP/'kalibrierung.json')
    if calibration.get('tau_T') is None or calibration.get('tau_D') is None:
        raise ValueError(f"Keine kalibrierte Schwelle (τ_T {calibration.get('tau_T')}, τ_D {calibration.get('tau_D')}): keine Freigabe")
    for source in (reference, calibration):
        if Path(source['process_model']).resolve() != PROCESS_MODEL.resolve():raise ValueError('Referenz/Kalibrierung mit anderem Prozessmodell')
    if reference.get('limit_cases'):raise ValueError('Referenz aus einem Testlauf (limit_cases)')
    routes = load_routes(BUNDLE)
    q_D = {p: v['q_D'] for p, v in reference['historical'].items()}
    if args.q_constraint_fixed is not None:
        q_constraint = {p: float(args.q_constraint_fixed) for p in q_D}
    else:
        q_constraint = {p: nearest_rank_from_distribution(v['D_distribution'], args.percentile) for p, v in reference['historical'].items()}
        if args.percentile == 90 and q_constraint != q_D:raise ValueError(f'P90 aus D_distribution {q_constraint} ≠ q_D {q_D}')
    fields = dict(time_scale_days=reference['time_scale_days'], tau_T=calibration['tau_T'], tau_D=calibration['tau_D'],
                  q_T={p: v['q_T'] for p, v in reference['historical'].items()}, q_D=q_D, q_constraint=q_constraint,
                  constraint_percentile=float(args.percentile))
    if args.contrast_delta is not None:                             # Kontrast-Nebenbedingung (cv4k_policy), q_constraint unbenutzt
        from .cv4k_policy import CV4KConfig
        config = CV4KConfig(**fields, contrast_delta=float(args.contrast_delta))
    else:
        config = CV4Config(**fields)
    shutil.copyfile(OL11/'policy/catalog.yaml', args.out/'catalog.yaml')
    shutil.copyfile(OL11/'policy/effekte_v5.yaml', args.out/'effekte_v5.yaml')
    shutil.copyfile(PROCESS_MODEL, args.out/PROCESS_MODEL.name)
    for name in ('referenz.json', 'kalibrierung.json'):shutil.copyfile(PREP/name, args.out/name)
    write(args.out/'config.json', asdict(config))
    package = Path(__file__).parent
    sources = [package/n for n in ('cv4_policy.py', 'cv4k_policy.py', 'cv4_v5_run.py', 'cv4_v5_pipeline.py', 'cv2_policy.py', 'cv_option_sampler.py',
                                    'cv_sampler.py', 'sampler.py', 'evaluation.py', 'run.py', 'policy.py', 'pipeline.py')] + [
        ROOT/'prescriptive/estimators/psp_model.py', ROOT/'prescriptive/estimators/grouped_dropout.py',
        ROOT/'prescriptive/policies/konformanz_policy.py', ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        ROOT/'process-simulation-engine/kuenstliche_effekte/__init__.py', PREP/'vorbereitung.py', PREP/'kalibrierung.py', PROCESS_MODEL,
        BUNDLE/'option_networks.json']
    for source in sources:
        target = args.out/'source_snapshot'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True);shutil.copyfile(source, target)
    manifest = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}
    manifest.update(created=now(), config=asdict(config), checkpoint=str(BUNDLE), network_count=len(routes),
        process_model=str(args.out/PROCESS_MODEL.name), catalog=str(args.out/'catalog.yaml'), effects=str(args.out/'effekte_v5.yaml'),
        bank_arm='run.py --policy cv --mode bank (v5, same simulator seed, no policy), run alongside the policy arm',
        policy='cv_erm_r4k' if args.contrast_delta is not None else 'cv_erm_r4', user_spec='Revision 04 (2026-12-08 late evening) applied 2026-12-09 to the 11 Laurens-1TF1 ep15 option '
                                      'networks in v5 (user: like Run_Echt_15_RCT0_Rev4; ToBe_angepasst; P90, 12 seeds)',
        historical_reference='v5 RCT60k training log of the networks (non-test cases; randomized choices at the points)',
        variant_note=('contrast constraint V_D(a_T) - V_D(a_D) <= delta instead of V_D(a_T) <= q (user OK 2026-12-09 ~15:05 after '
                      'cv4_v5_20261209/offline_varianten.md)') if args.contrast_delta is not None else None,
        source_sha256={str(p.relative_to(ROOT)): sha(p) for p in sources}, exploratory=True)
    manifest['model_label'] = label(manifest)
    write(args.out/'manifest.json', manifest)
    return manifest


def commands(out, manifest, seed):
    folder = out/f'seed{seed}'
    common = ['--n-cases', str(manifest['online_cases']), '--seed', str(seed), '--warmup', str(manifest['warmup']),
              '--cooldown', str(manifest['cooldown']), '--catalog', manifest['catalog'], '--effects', manifest['effects'],
              '--process-model', manifest['process_model']]
    bank = [sys.executable, '-u', '-m', 'prescriptive.policies.uncertainty_policy.run', '--policy', 'cv', '--mode', 'bank',
            '--namespace', f'v5cv4_bank_seed{seed}', '--baseline', 'bank', *common, '--out', str(folder/'bank')]
    online = [sys.executable, '-u', '-m', 'prescriptive.policies.uncertainty_policy.cv4_v5_run',
              '--namespace', f'v5cv4_online_seed{seed}', *common, '--checkpoint', manifest['checkpoint'],
              '--reference', str(out/'referenz.json'), '--config', str(out/'config.json'), '--K', str(manifest['K']),
              '--J', str(manifest['J']), '--workers', str(manifest['workers']), '--draw-splits', str(manifest['draw_splits']),
              '--horizon', str(manifest['horizon']), '--out', str(folder/'online')]
    return {'bank': bank, 'online': online}


def finish_seed(out, manifest, seed):
    import pandas as pd
    from .evaluation import compare
    folder = out/f'seed{seed}'
    result, paired = compare(pd.read_csv(folder/'bank/cases.csv'), pd.read_csv(folder/'online/cases.csv'), label='bank')
    online = load(folder/'online/result.json')
    result.update(completed=now(), seed=seed, counters=online['counters'], rates=online['rates'])
    paired.to_csv(folder/'paired_cases.csv', index=False)
    write(folder/'summary.json', result)
    return result, paired


def aggregate(out, manifest, results):
    from .cv4_policy import rates
    seeds = sorted(results)
    gains = np.array([results[s][0]['mean_gain_days'] for s in seeds])
    devs = np.array([results[s][0]['mean_deviation_change'] for s in seeds])
    conf = np.array([results[s][0]['policy']['conformant_pct']-results[s][0]['bank']['conformant_pct'] for s in seeds])
    counters = {}
    for s in seeds:
        for k, v in results[s][0]['counters'].items():counters[k] = counters.get(k, 0)+v
    se = lambda x: float(np.std(x, ddof=1)/np.sqrt(len(x))) if len(x) > 1 else None
    pick = lambda arm, key: float(np.mean([results[s][0][arm][key] for s in seeds]))
    summary = {'completed': now(), 'model_label': manifest['model_label'], 'percentile': manifest['percentile'],
        'q_constraint': manifest['config']['q_constraint'], 'tau_T': manifest['config']['tau_T'], 'tau_D': manifest['config']['tau_D'],
        'seeds': seeds, 'mean_gain_days': float(gains.mean()), 'se_between_seeds_days': se(gains),
        'mean_deviation_change': float(devs.mean()), 'se_between_seeds_deviations': se(devs),
        'conformant_change_pp': float(conf.mean()), 'se_between_seeds_conformant_pp': se(conf),
        'bank_mean_cycle_days': pick('bank', 'mean_cycle_days'), 'policy_mean_cycle_days': pick('policy', 'mean_cycle_days'),
        'bank_conformant_pct': pick('bank', 'conformant_pct'), 'policy_conformant_pct': pick('policy', 'conformant_pct'),
        'bank_mean_deviations': pick('bank', 'mean_conformance_deviations'), 'policy_mean_deviations': pick('policy', 'mean_conformance_deviations'),
        'per_seed': {str(s): {'mean_gain_days': results[s][0]['mean_gain_days'], 'mean_deviation_change': results[s][0]['mean_deviation_change'],
                              'conformant_change_pp': float(c)} for s, c in zip(seeds, conf)},
        'counters': counters, 'rates': rates(counters)}
    write(out/'summary_all.json', summary)
    nan = float('nan')
    lines = [f"# {summary['model_label']} · gegen Bank ({len(seeds)} Seeds × {manifest['online_cases']} Fälle, BPIC17_ToBe_angepasst)", '',
             f"Zeitvorteil {summary['mean_gain_days']:+.2f} d (SE zwischen Seeds {summary['se_between_seeds_days'] or nan:.2f})",
             f"Konform {summary['conformant_change_pp']:+.1f} pp (SE {summary['se_between_seeds_conformant_pp'] or nan:.1f}); "
             f"Abweichungen {summary['mean_deviation_change']:+.3f} (SE {summary['se_between_seeds_deviations'] or nan:.3f})",
             f"Bank {summary['bank_mean_cycle_days']:.2f} d / {summary['bank_conformant_pct']:.1f} % konform / D {summary['bank_mean_deviations']:.3f}; "
             f"Policy {summary['policy_mean_cycle_days']:.2f} d / {summary['policy_conformant_pct']:.1f} % konform / D {summary['policy_mean_deviations']:.3f}", '',
             (f"Kontrast-Nebenbedingung δ {manifest['contrast_delta']:g} (q_constraint unbenutzt)" if manifest.get('contrast_delta') is not None
              else 'q_constraint: ' + ', '.join(f'{p} {v:g}' for p, v in summary['q_constraint'].items())) +
             f"; τ_T {summary['tau_T']:.4f}, τ_D {summary['tau_D']:.4f}", '', 'Je Seed:'] + [
             f"- {s}: {v['mean_gain_days']:+.2f} d, konform {v['conformant_change_pp']:+.1f} pp, Abw. {v['mean_deviation_change']:+.3f}"
             for s, v in summary['per_seed'].items()] + ['', 'Kennzahlen:'] + [
             f"- {k}: {round(v, 4) if isinstance(v, float) else v}" for k, v in summary['rates'].items()]
    (out/'summary_all.md').write_text('\n'.join(lines)+'\n')
    return summary


def status(out, phase, state='running', **extra):
    value = {'updated': now(), 'status': state, 'phase': phase, 'pid': os.getpid(), **extra}
    write(out/'status.json', value)
    print('STAGE', json.dumps(value), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--percentile', type=float, default=90., help='Perzentil der historischen Abweichungen (Spezifikation: 90)')
    p.add_argument('--q-constraint-fixed', type=float, help='feste Schwelle der Nebenbedingung für alle Punkte statt des Perzentils')
    p.add_argument('--contrast-delta', type=float, help='Kontrast-Nebenbedingung V_D(a_T) − V_D(a_D) ≤ δ statt V_D(a_T) ≤ q (cv4k_policy)')
    p.add_argument('--seeds', default='0-11')
    p.add_argument('--online-cases', type=int, default=200)
    p.add_argument('--warmup', type=int, default=700);p.add_argument('--cooldown', type=int, default=1300)
    p.add_argument('--K', type=int, default=10);p.add_argument('--J', type=int, default=30)
    p.add_argument('--workers', type=int, default=14);p.add_argument('--draw-splits', type=int, default=7)
    p.add_argument('--horizon', type=int, default=100)
    p.add_argument('--parallel', type=int, default=2)
    args = p.parse_args();args.out = args.out.resolve()
    seeds = []
    for part in args.seeds.split(','):
        a, _, b = part.partition('-');seeds += list(range(int(a), int(b or a)+1))
    args.seeds = seeds
    manifest = prepare(args)
    status(args.out, 'prepared')
    results, running, queue = {}, {}, list(seeds)
    try:
        while queue or running:
            while queue and len(running) < args.parallel:
                seed = queue.pop(0)
                (args.out/f'seed{seed}').mkdir(exist_ok=True)
                procs = {}
                for arm, cmd in commands(args.out, manifest, seed).items():
                    log = (args.out/f'seed{seed}'/f'{arm}.log').open('w')
                    procs[arm] = (subprocess.Popen(cmd, cwd=ROOT, env={**os.environ, 'PYTHONUNBUFFERED': '1'}, stdout=log,
                                                   stderr=subprocess.STDOUT), log, cmd)
                running[seed] = procs
                status(args.out, f'seeds running {sorted(running)}', done=sorted(results))
            time.sleep(20)
            for seed, procs in list(running.items()):
                if any(process.poll() is None for process, _, _ in procs.values()):continue
                for process, log, cmd in procs.values():
                    log.close()
                    if process.returncode:raise subprocess.CalledProcessError(process.returncode, cmd)
                del running[seed]
                results[seed] = finish_seed(args.out, manifest, seed)
                aggregate(args.out, manifest, results)
                status(args.out, f'seed {seed} done', done=sorted(results))
        changed = [path for path, digest in manifest['source_sha256'].items() if sha(ROOT/path) != digest]
        status(args.out, 'complete', state='complete', sources_changed_during_run=changed)
    except BaseException as error:
        for procs in running.values():
            for process, _, _ in procs.values():process.terminate()
        status(args.out, 'failed', state='failed', error=repr(error));raise


if __name__ == '__main__':main()
