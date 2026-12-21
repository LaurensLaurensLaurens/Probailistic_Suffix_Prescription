"""CV/ERM-Policy Revision 02 mit den 8 olsv-Netzen online gegen die Bank, 12 Seeds, Aufbau F (2026-12-08).

Vorbereitung: Katalog, schlanke olsv-Hülle (aus cv_olsv, dort gegen das Original geprüft), referenz.json (s_T, Deckel,
q_T/q_D), bank_modell.pkl und die eingefrorenen Schwellen aus kalibrierung.json in den Laufordner kopieren; config.json
(CV2Config) schreiben; Quelltext-Schnappschuss mit Prüfsummen. Ohne kalibrierte τ (None) kein Lauf (keine automatische
Freigabe, Spezifikation S. 3).
Je Seed nur der Policy-Arm (cv2_ol_run); der Bank-Arm wird aus cv_olsv_12seeds_20261208 übernommen (gleiche Saat, ohne
Policy identisch). `--parallel` Seeds gleichzeitig mit je `--workers` Prozessen. Danach gepaarter Vergleich und Mittel.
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
PREP = ROOT/'prescriptive/scripts/results_100k/cv2_revision02_20261208'
LABEL = 'CV/ERM Revision 02 · olsv (8 Netze)'


def prepare(args):
    from .cv2_policy import CV2Config
    args.out.mkdir(parents=True, exist_ok=False)
    reference, calibration = load(PREP/'referenz.json'), load(PREP/'kalibrierung.json')
    if calibration['tau_T'] is None or calibration['tau_D'] is None:
        raise ValueError(f"Keine kalibrierte Schwelle (τ_T {calibration['tau_T']}, τ_D {calibration['tau_D']}): keine Freigabe")
    config = CV2Config(time_scale_days=reference['time_scale_days'], tau_T=calibration['tau_T'], tau_D=calibration['tau_D'],
                       q_T={p: v['q_T'] for p, v in reference['historical'].items()},
                       q_D={p: v['q_D'] for p, v in reference['historical'].items()})
    (args.out/'checkpoint').mkdir()
    shutil.copyfile(OLD/'catalog.yaml', args.out/'catalog.yaml')
    shutil.copyfile(OLD/'checkpoint/olsv_schlank.pkl', args.out/'checkpoint/olsv_schlank.pkl')
    shutil.copyfile(OLD/'checkpoint/slim.json', args.out/'checkpoint/slim.json')
    for name in ('referenz.json', 'kalibrierung.json', 'bank_modell.pkl'):shutil.copyfile(PREP/name, args.out/name)
    write(args.out/'config.json', asdict(config))
    package = Path(__file__).parent
    sources = [package/n for n in ('cv2_policy.py', 'cv2_ol_run.py', 'cv2_ol_pipeline.py', 'cv_option_learner.py', 'cv_encoder.py',
                                    'cv_sampler.py', 'sampler.py', 'evaluation.py', 'run.py', 'policy.py', 'pipeline.py')] + [
        ROOT/'prescriptive/estimators/psp_model.py', ROOT/'prescriptive/estimators/grouped_dropout.py',
        ROOT/'prescriptive/policies/konformanz_policy.py', ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        PREP/'vorbereitung.py', PREP/'kalibrierung.py']
    for source in sources:
        target = args.out/'source_snapshot'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True);shutil.copyfile(source, target)
    manifest = {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}
    manifest.update(created=now(), model_label=LABEL, config=asdict(config), checkpoint=str(args.out/'checkpoint/olsv_schlank.pkl'),
        bank_arm=f'copied from {OLD.name} (same simulator seed, no policy)', policy='cv_erm_r2',
        user_spec='Revision 02 (online_lauf_cv_olsv_ueberarbeitet.pdf, 2026-12-08) + answers 12-08 (predicted bank, CRN reference, '
                  '200 calibration decisions, policy arm only)',
        source_sha256={str(p.relative_to(ROOT)): sha(p) for p in sources}, exploratory=True)
    write(args.out/'manifest.json', manifest)
    return manifest


def command(out, manifest, seed):
    return [sys.executable, '-u', '-m', 'prescriptive.policies.uncertainty_policy.cv2_ol_run', '--seed', str(seed),
            '--namespace', f'bpic17cv2_online_seed{seed}', '--n-cases', str(manifest['online_cases']), '--warmup',
            str(manifest['warmup']), '--cooldown', str(manifest['cooldown']), '--checkpoint', manifest['checkpoint'],
            '--catalog', str(out/'catalog.yaml'), '--reference', str(out/'referenz.json'), '--config', str(out/'config.json'),
            '--bank-model', str(out/'bank_modell.pkl'), '--K', str(manifest['K']), '--J', str(manifest['J']),
            '--workers', str(manifest['workers']), '--draw-splits', str(manifest['draw_splits']), '--horizon', str(manifest['horizon']),
            '--out', str(out/f'seed{seed}'/'online')]


def finish_seed(out, manifest, seed):
    import pandas as pd
    from .evaluation import compare
    folder = out/f'seed{seed}'
    (folder/'bank').mkdir(exist_ok=True)
    shutil.copyfile(OLD/f'seed{seed}/bank/cases.csv', folder/'bank/cases.csv')
    result, paired = compare(pd.read_csv(folder/'bank/cases.csv'), pd.read_csv(folder/'online/cases.csv'), label='bank')
    online = load(folder/'online/result.json')
    result.update(completed=now(), seed=seed, counters=online['counters'], rates=online['rates'])
    paired.to_csv(folder/'paired_cases.csv', index=False)
    write(folder/'summary.json', result)
    return result, paired


def aggregate(out, manifest, results):
    import pandas as pd
    from .cv2_policy import rates
    seeds = sorted(results)
    gains = np.array([results[s][0]['mean_gain_days'] for s in seeds])
    devs = np.array([results[s][0]['mean_deviation_change'] for s in seeds])
    counters = {}
    for s in seeds:
        for k, v in results[s][0]['counters'].items():counters[k] = counters.get(k, 0)+v
    se = lambda x: float(np.std(x, ddof=1)/np.sqrt(len(x))) if len(x) > 1 else None
    pick = lambda arm, key: float(np.mean([results[s][0][arm][key] for s in seeds]))
    summary = {'completed': now(), 'model_label': LABEL, 'seeds': seeds, 'mean_gain_days': float(gains.mean()),
        'se_between_seeds_days': se(gains), 'mean_deviation_change': float(devs.mean()), 'se_between_seeds_deviations': se(devs),
        'bank_mean_cycle_days': pick('bank', 'mean_cycle_days'), 'policy_mean_cycle_days': pick('policy', 'mean_cycle_days'),
        'bank_conformant_pct': pick('bank', 'conformant_pct'), 'policy_conformant_pct': pick('policy', 'conformant_pct'),
        'per_seed': {str(s): {'mean_gain_days': results[s][0]['mean_gain_days'],
                              'mean_deviation_change': results[s][0]['mean_deviation_change']} for s in seeds},
        'counters': counters, 'rates': rates(counters)}
    write(out/'summary_all.json', summary)
    lines = [f"# {LABEL} · gegen Bank ({len(seeds)} Seeds × {manifest['online_cases']} Fälle)", '',
             f"Zeitvorteil {summary['mean_gain_days']:+.2f} d (SE zwischen Seeds {summary['se_between_seeds_days'] or float('nan'):.2f})",
             f"Abweichungen {summary['mean_deviation_change']:+.3f} (SE {summary['se_between_seeds_deviations'] or float('nan'):.3f})",
             f"Bank {summary['bank_mean_cycle_days']:.2f} d / {summary['bank_conformant_pct']:.1f} % konform; Policy "
             f"{summary['policy_mean_cycle_days']:.2f} d / {summary['policy_conformant_pct']:.1f} % konform", '', 'Je Seed:'] + [
             f"- {s}: {v['mean_gain_days']:+.2f} d, Abw. {v['mean_deviation_change']:+.3f}" for s, v in summary['per_seed'].items()] + [
             '', 'Kennzahlen:'] + [f"- {k}: {round(v, 4) if isinstance(v, float) else v}" for k, v in summary['rates'].items()]
    (out/'summary_all.md').write_text('\n'.join(lines)+'\n')
    return summary


def status(out, phase, state='running', **extra):
    value = {'updated': now(), 'status': state, 'phase': phase, 'pid': os.getpid(), **extra}
    write(out/'status.json', value)
    print('STAGE', json.dumps(value), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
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
