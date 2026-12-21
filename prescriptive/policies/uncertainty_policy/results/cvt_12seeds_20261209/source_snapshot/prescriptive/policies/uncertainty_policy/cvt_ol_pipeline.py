"""Reine Zeit-Policy mit den 8 olsv-Netzen online gegen die Bank, 12 Seeds, Aufbau F (Nutzerwunsch 2026-12-09 vormittags:
Revision 04 „immer nach Durchlaufzeit“ entscheiden lassen; epistemische Filterung und Mittel/ERM je Option bleiben).

Kopie von cvd_ol_pipeline.py (bleibt unverändert) mit diesen Änderungen:
- Policy cvt_ol_run / CVTPolicy (kleinstes V_T, wenn alle Optionen bei T sicher sind, sonst Bank; Gleichstand → Bank).
- q_constraint wird mitgeschrieben (Konfiguration wie Revision 04), aber nicht benutzt.
Sonst wie Revision 04 (Herkunft der Einstellungen):
- Konfiguration CV4Config: τ_T/τ_D aus cv3_revision03_20261208/kalibrierung.json (Verfahren von Revision 02 mit dem
  Bank-Soll-Modell; unabhängig von der Entscheidungsregel), q_T/q_D (historisches P90, ERM-Schalter) aus deren referenz.json,
  q_constraint = nearest-rank-Perzentil (--constraint-percentile, Standard 90 = Spezifikation, dann gleich q_D) der Abweichungen
  vollständiger Fälle des Trainingslogs je Punkt (referenz.json, D_distribution).
- Prozessmodell process_models/BPIC17_ToBe_bank.bpmn (Kopie im Laufordner) für die Ziehungen und die Auswertung.
- Bank-Arm: Ereignisse aus cv_olsv_12seeds_20261208 (gleiche Saat, ohne Policy identisch), Fälle mit dem neuen Modell neu
  bewertet (cv3_revision03_20261208/bank_v3/seed{s}_cases.csv).
Ohne kalibrierte τ (None) kein Lauf. `--parallel` Seeds gleichzeitig mit je `--workers` Prozessen. Danach gepaarter Vergleich.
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

OLD = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
PREP = ROOT/'prescriptive/scripts/results_100k/cv3_revision03_20261208'
PROCESS_MODEL = ROOT/'process_models/BPIC17_ToBe_bank.bpmn'


def label(percentile):
    return 'Reine Zeit-Policy · olsv (8 Netze) · kleinstes V_T (Mittel/ERM je Option), epistemischer Filter bei T'


def prepare(args):
    from .cv4_policy import CV4Config, nearest_rank_from_distribution
    args.out.mkdir(parents=True, exist_ok=False)
    reference, calibration = load(PREP/'referenz.json'), load(PREP/'kalibrierung.json')
    if calibration.get('tau_T') is None or calibration.get('tau_D') is None:
        raise ValueError(f"Keine kalibrierte Schwelle (τ_T {calibration.get('tau_T')}, τ_D {calibration.get('tau_D')}): keine Freigabe")
    if Path(calibration['process_model']).resolve() != PROCESS_MODEL.resolve():raise ValueError('Kalibrierung mit anderem Prozessmodell')
    q_D = {p: v['q_D'] for p, v in reference['historical'].items()}
    q_constraint = {p: nearest_rank_from_distribution(v['D_distribution'], args.percentile) for p, v in reference['historical'].items()}
    if args.percentile == 90 and q_constraint != q_D:raise ValueError(f'P90 aus D_distribution {q_constraint} ≠ q_D {q_D}')
    config = CV4Config(time_scale_days=reference['time_scale_days'], tau_T=calibration['tau_T'], tau_D=calibration['tau_D'],
                       q_T={p: v['q_T'] for p, v in reference['historical'].items()}, q_D=q_D,
                       q_constraint=q_constraint, constraint_percentile=float(args.percentile))
    (args.out/'checkpoint').mkdir()
    shutil.copyfile(OLD/'catalog.yaml', args.out/'catalog.yaml')
    shutil.copyfile(OLD/'checkpoint/olsv_schlank.pkl', args.out/'checkpoint/olsv_schlank.pkl')
    shutil.copyfile(OLD/'checkpoint/slim.json', args.out/'checkpoint/slim.json')
    shutil.copyfile(PROCESS_MODEL, args.out/PROCESS_MODEL.name)
    for name in ('referenz.json', 'kalibrierung.json'):shutil.copyfile(PREP/name, args.out/name)
    write(args.out/'config.json', asdict(config))
    package = Path(__file__).parent
    sources = [package/n for n in ('cvt_policy.py', 'cvt_ol_run.py', 'cvt_ol_pipeline.py', 'cv4_policy.py', 'cv2_policy.py', 'cv_option_learner.py',
                                    'cv_encoder.py', 'cv_sampler.py', 'sampler.py', 'evaluation.py', 'run.py', 'policy.py', 'pipeline.py')] + [
        ROOT/'prescriptive/estimators/psp_model.py', ROOT/'prescriptive/estimators/grouped_dropout.py',
        ROOT/'prescriptive/policies/konformanz_policy.py', ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        PREP/'vorbereitung.py', PREP/'kalibrierung.py', PROCESS_MODEL]
    for source in sources:
        target = args.out/'source_snapshot'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True);shutil.copyfile(source, target)
    manifest = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}
    manifest.update(created=now(), model_label=label(args.percentile), config=asdict(config),
        checkpoint=str(args.out/'checkpoint/olsv_schlank.pkl'), process_model=str(args.out/PROCESS_MODEL.name),
        bank_arm=f'events from {OLD.name} (same simulator seed, no policy), cases re-scored with {PROCESS_MODEL.name}',
        policy='cv_erm_t', user_spec='pure time policy (2026-12-09 morning): Revision 04 always deciding by cycle time (no conformance '
                                     'constraint); argmin V_T if all options are epistemically safe at T (S_T <= tau_T), else bank; ties → bank; '
                                     'epistemic filter and per-option mean/ERM switch as in Revision 04; q_constraint unused',
        alignment='pm4py dijkstra_no_heuristics (exact, no LP; since 2026-12-09, replaces state-equation A* with GLPK after a hang), '
                  'time limit 120 s per trace → AlignmentZeitlimit → sampling failure, bank decides (konformanz_policy.abweichungen)',
        source_sha256={str(p.relative_to(ROOT)): sha(p) for p in sources}, exploratory=True)
    write(args.out/'manifest.json', manifest)
    return manifest


def command(out, manifest, seed):
    return [sys.executable, '-u', '-m', 'prescriptive.policies.uncertainty_policy.cvt_ol_run', '--seed', str(seed),
            '--namespace', f"bpic17cvt_online_seed{seed}", '--n-cases', str(manifest['online_cases']),
            '--warmup', str(manifest['warmup']), '--cooldown', str(manifest['cooldown']), '--checkpoint', manifest['checkpoint'],
            '--catalog', str(out/'catalog.yaml'), '--process-model', manifest['process_model'], '--reference', str(out/'referenz.json'),
            '--config', str(out/'config.json'), '--K', str(manifest['K']),
            '--J', str(manifest['J']), '--workers', str(manifest['workers']), '--draw-splits', str(manifest['draw_splits']),
            '--horizon', str(manifest['horizon']), '--out', str(out/f'seed{seed}'/'online')]


def finish_seed(out, manifest, seed):
    import pandas as pd
    from .evaluation import compare
    folder = out/f'seed{seed}'
    (folder/'bank').mkdir(exist_ok=True)
    shutil.copyfile(PREP/'bank_v3'/f'seed{seed}_cases.csv', folder/'bank/cases.csv')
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
    summary = {'completed': now(), 'model_label': label(manifest['percentile']), 'percentile': manifest['percentile'],
        'q_constraint': manifest['config']['q_constraint'], 'tau_T': manifest['config']['tau_T'], 'tau_D': manifest['config']['tau_D'], 'seeds': seeds, 'mean_gain_days': float(gains.mean()), 'se_between_seeds_days': se(gains),
        'mean_deviation_change': float(devs.mean()), 'se_between_seeds_deviations': se(devs),
        'conformant_change_pp': float(conf.mean()), 'se_between_seeds_conformant_pp': se(conf),
        'bank_mean_cycle_days': pick('bank', 'mean_cycle_days'), 'policy_mean_cycle_days': pick('policy', 'mean_cycle_days'),
        'bank_conformant_pct': pick('bank', 'conformant_pct'), 'policy_conformant_pct': pick('policy', 'conformant_pct'),
        'per_seed': {str(s): {'mean_gain_days': results[s][0]['mean_gain_days'], 'mean_deviation_change': results[s][0]['mean_deviation_change'],
                              'conformant_change_pp': float(c)} for s, c in zip(seeds, conf)},
        'counters': counters, 'rates': rates(counters)}
    write(out/'summary_all.json', summary)
    nan = float('nan')
    lines = [f"# {summary['model_label']} · gegen Bank ({len(seeds)} Seeds × {manifest['online_cases']} Fälle, Bank-Soll-Modell)", '',
             f"Zeitvorteil {summary['mean_gain_days']:+.2f} d (SE zwischen Seeds {summary['se_between_seeds_days'] or nan:.2f})",
             f"Konform {summary['conformant_change_pp']:+.1f} pp (SE {summary['se_between_seeds_conformant_pp'] or nan:.1f}); "
             f"Abweichungen {summary['mean_deviation_change']:+.3f} (SE {summary['se_between_seeds_deviations'] or nan:.3f})",
             f"Bank {summary['bank_mean_cycle_days']:.2f} d / {summary['bank_conformant_pct']:.1f} % konform; Policy "
             f"{summary['policy_mean_cycle_days']:.2f} d / {summary['policy_conformant_pct']:.1f} % konform", '',
             'q_T / q_D (ERM-Schalter; keine Nebenbedingung): q_T ' + ', '.join(f'{p} {v:g}' for p, v in manifest['config']['q_T'].items()) + '; q_D ' + ', '.join(f'{p} {v:g}' for p, v in manifest['config']['q_D'].items()) +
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
    p.add_argument('--percentile', '--constraint-percentile', dest='percentile', type=float, default=90.,
                   help='Perzentil der historischen Abweichungen für die Nebenbedingung (Spezifikation: 90)')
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
                log = (args.out/f'seed{seed}'/'online.log').open('w')
                cmd = command(args.out, manifest, seed)
                running[seed] = (subprocess.Popen(cmd, cwd=ROOT, env={**os.environ, 'PYTHONUNBUFFERED': '1'}, stdout=log,
                                                  stderr=subprocess.STDOUT), log, cmd)
                status(args.out, f'seeds running {sorted(running)}', done=sorted(results))
            time.sleep(20)
            for seed, (process, log, cmd) in list(running.items()):
                if process.poll() is None:continue
                log.close();del running[seed]
                if process.returncode:raise subprocess.CalledProcessError(process.returncode, cmd)
                results[seed] = finish_seed(args.out, manifest, seed)
                aggregate(args.out, manifest, results)
                status(args.out, f'seed {seed} done', done=sorted(results))
        changed = [path for path, digest in manifest['source_sha256'].items() if sha(ROOT/path) != digest]
        status(args.out, 'complete', state='complete', sources_changed_during_run=changed)
    except BaseException as error:
        for process, log, _ in running.values():process.terminate()
        status(args.out, 'failed', state='failed', error=repr(error));raise


if __name__ == '__main__':main()
