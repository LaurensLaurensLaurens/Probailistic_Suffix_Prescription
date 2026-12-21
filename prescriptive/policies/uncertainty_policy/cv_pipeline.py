"""CV/ERM-Policy (2026-12-08) online gegen die Bank: vorbereiten, beide Arme parallel, gepaart vergleichen.

Keine Kalibrierung (feste Schwellen). Vorbereitung: Laurens-1-Checkpoint kopieren und prüfen, s_T und Abstandsdeckel
je Event-Typ aus dem v5-RCT-Log (cv_reference.json), Quelltext-Schnappschuss. Danach laufen Bank-Arm und Policy-Arm
mit demselben Simulatorseed gleichzeitig (run.py --mode bank / --mode online --policy cv); Vergleich je Fall
(evaluation.compare) mit den Kennzahlen aus Abschnitt 8 des Entwurfs (cv_policy.rates).
"""
import argparse
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from .pipeline import load, now, sha
from .run import PARALLEL, ROOT, write

EP20 = ROOT/'prescriptive/scripts/results_100k/laurens_1_ep20_20261206/checkpoint_inference'
RCT = ROOT/'prescriptive/data/rct_bpic17_sim_v5_kontext_60k'
OVERRIDES = ('epi_threshold','alea_threshold','conformance_limit','gamma','epi_estimator')


def page(out, state):
    manifest = load(out/'manifest.json')
    rows = ['<!doctype html><html lang="de"><meta charset="utf-8"><meta http-equiv="refresh" content="30">',
        '<title>Laurens-1 · CV/ERM-Policy gegen die Bank</title>',
        '<style>body{font:16px/1.6 system-ui;max-width:1000px;margin:36px auto;padding:0 24px}table{border-collapse:collapse}'
        'td,th{padding:8px 12px;border-bottom:1px solid #ccc;text-align:left}</style>',
        '<h1>Laurens-1 ep{0}: CV/ERM-Policy gegen die Bank</h1>'.format(manifest['epoch']),
        f"<p>Status <b>{html.escape(state['status'])}</b>, Phase <b>{html.escape(state.get('phase',''))}</b>, Stand {html.escape(state['updated'])}.</p>",
        f"<p>{manifest['online_cases']} bewertete Fälle (Einlauf {manifest['warmup']}, Auslauf {manifest['cooldown']}), Seed "
        f"{manifest['online_seed']}. Je Option {manifest['K']} Encoder-Masken × {manifest['J']} Suffixe, eine Decoder-Maske je "
        f"Entscheidung, Horizont {manifest['horizon']}. Schwellen: epistemisch {manifest['config']['epi_threshold']} "
        f"({manifest['config']['epi_estimator']}), aleatorisch {manifest['config']['alea_threshold']}, Abweichungen ≤ "
        f"{manifest['config']['conformance_limit']}, ERM γ {manifest['config']['gamma']}, s_T {manifest['config']['time_scale_days']:.2f} Tage.</p>"]
    for arm in ('bank','online'):
        path = out/arm/'progress.json'
        if path.exists():
            value = load(path)
            rows.append(f"<p>{arm}: {value['counters'].get('evaluated_decisions',0)} Entscheidungen, "
                        f"{value['distinct_cases_seen']} Fälle gesehen, Stand {html.escape(value['updated'])}.</p>")
    if (out/'summary.json').exists():
        s = load(out/'summary.json')
        rows.append('<table><tr><th>Messgröße</th><th>Bank</th><th>Policy</th></tr>')
        for key,label in (('mean_cycle_days','Mittlere Durchlaufzeit (Tage)'),('p90_cycle_days','q90 Durchlaufzeit (Tage)'),
                          ('mean_conformance_deviations','Mittlere Abweichungen'),('conformant_pct','Vollständig konform (%)')):
            rows.append(f"<tr><td>{label}</td><td>{s['bank'][key]:.3f}</td><td>{s['policy'][key]:.3f}</td></tr>")
        rows.append('</table>')
        rows.append(f"<p>Zeitvorteil {s['mean_gain_days']:.2f} ± {s['descriptive_paired_case_se_days']:.2f} Tage; Abweichungen "
                    f"{s['mean_deviation_change']:+.3f} ± {s['descriptive_paired_case_se_deviations']:.3f}.</p>")
        rows.append('<table><tr><th>Kennzahl</th><th>Wert</th></tr>'+''.join(
            f"<tr><td>{html.escape(k)}</td><td>{v if not isinstance(v,float) else round(v,4)}</td></tr>" for k,v in s['cv_rates'].items())+'</table>')
    if state.get('error'):rows.append('<p>'+html.escape(state['error'])+'</p>')
    rows.append('<p><a href="status.json">Status</a> · <a href="manifest.json">Aufbau</a> · <a href="cv_reference.json">Skala und Deckel</a> · '
                '<a href="summary.json">Vergleich</a> · <a href="online/audit/decisions.json">Entscheidungen</a></p></html>')
    (out/'auswertung.html').write_text('\n'.join(rows))


def status(out, phase, state='running', **extra):
    value = {'updated':now(),'status':state,'phase':phase,'pid':os.getpid(),**extra}
    write(out/'status.json',value);page(out,value)
    print('STAGE',json.dumps(value),flush=True)


def prepare(args):
    from .cv_policy import CVConfig, training_reference
    args.out.mkdir(parents=True,exist_ok=False)
    for name in ('catalog.yaml','effekte_v5.yaml'):shutil.copyfile(PARALLEL/name,args.out/name)
    checkpoint = args.out/'checkpoint';checkpoint.mkdir()
    for name in ('last.pt','model.pkl','resume.pt','snapshot.json'):shutil.copyfile(args.checkpoint_source/name,checkpoint/name)
    snapshot = load(checkpoint/'snapshot.json')
    if int(snapshot['epoch'])!=args.epoch:raise ValueError(f"Checkpoint hat Epoche {snapshot['epoch']}, erwartet {args.epoch}")
    for name in ('last.pt','model.pkl'):
        if sha(checkpoint/name)!=snapshot['sha256'][name]:raise ValueError('Checkpoint-Fingerabdruck stimmt nicht')
    rct = load(RCT/'rct.json')
    if args.online_seed in {run['seed'] for run in rct['runs']}:raise ValueError('Online-Seed gehört zum Trainingslog')
    reference = training_reference(RCT)
    write(args.out/'cv_reference.json',reference)
    config = CVConfig(time_scale_days=reference['time_scale_days'],
        **{k:getattr(args,k) for k in OVERRIDES if getattr(args,k) is not None})
    package = Path(__file__).parent
    sources = list(package.glob('*.py'))+[ROOT/'prescriptive/estimators/psp_model.py',
        ROOT/'prescriptive/estimators/grouped_dropout.py',ROOT/'prescriptive/policies/konformanz_policy.py',
        ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        ROOT/'process-simulation-engine/kuenstliche_effekte/__init__.py']
    for source in sources:
        target = args.out/'source_snapshot'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    from dataclasses import asdict
    manifest = {k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()}
    manifest.update(created=now(),checkpoint=str(checkpoint),config=asdict(config),new_training=False,
        policy='cv_erm',baseline='normal bank distribution (comparison arm, abstention and non-intervention fallback)',
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in sources},training_dataset=str(RCT),exploratory=True,
        user_spec='2026-12-07/08 CV/ERM framework with user decisions of 2026-12-08 (befunde.md 01:05, 01:45)')
    write(args.out/'manifest.json',manifest);status(args.out,'prepared',state='prepared')
    return manifest


def command(out, manifest, mode):
    phase = 'online' if mode=='online' else 'bank'
    cmd = [sys.executable,'-u','-m','prescriptive.policies.uncertainty_policy.run','--policy','cv','--mode',mode,
        '--n-cases',str(manifest['online_cases']),'--seed',str(manifest['online_seed']),
        '--namespace',f"v5cv_{phase}_seed{manifest['online_seed']}",'--warmup',str(manifest['warmup']),
        '--cooldown',str(manifest['cooldown']),'--checkpoint',manifest['checkpoint'],'--catalog',str(out/'catalog.yaml'),
        '--effects',str(out/'effekte_v5.yaml'),'--K',str(manifest['K']),'--J',str(manifest['J']),
        '--workers',str(manifest['workers']),'--draw-splits',str(manifest['draw_splits']),
        '--horizon',str(manifest['horizon']),'--baseline','bank','--out',str(out/phase)]
    if mode=='online':
        cmd += ['--cv-reference',str(out/'cv_reference.json')]
        for key in OVERRIDES:
            cmd += ['--'+key.replace('_','-'),str(manifest['config'][key])]
    return cmd


def run(out, manifest):
    status(out,'bank+online')
    processes = {}
    for mode in ('bank','online'):
        cmd = command(out,manifest,mode)
        log = (out/(('online' if mode=='online' else 'bank')+'.log')).open('w')
        processes[mode] = (subprocess.Popen(cmd,cwd=ROOT,env={**os.environ,'PYTHONUNBUFFERED':'1','MPLCONFIGDIR':str(out/'matplotlib')},
            stdout=log,stderr=subprocess.STDOUT),log,cmd)
    while any(p.poll() is None for p,_,_ in processes.values()):
        time.sleep(15);page(out,load(out/'status.json'))
    for mode,(process,log,cmd) in processes.items():
        log.close()
        if process.returncode:raise subprocess.CalledProcessError(process.returncode,cmd)
    status(out,'compare')
    import pandas as pd
    from .cv_policy import rates
    from .evaluation import compare
    result,paired = compare(pd.read_csv(out/'bank/cases.csv'),pd.read_csv(out/'online/cases.csv'),label='bank')
    online = load(out/'online/result.json')
    result.update(completed=now(),epoch=manifest['epoch'],seed=manifest['online_seed'],K=manifest['K'],J=manifest['J'],
        config=manifest['config'],counters=online['counters'],cv_rates=rates(online['counters']))
    paired.to_csv(out/'paired_cases.csv',index=False)
    write(out/'summary.json',result)
    for path,digest in manifest['source_sha256'].items():
        if sha(ROOT/path)!=digest:raise ValueError(f'Quelltext während des Laufs verändert: {path}')
    status(out,'complete',state='complete')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--online-cases',type=int,default=200)
    p.add_argument('--warmup',type=int,default=700);p.add_argument('--cooldown',type=int,default=1300)
    p.add_argument('--online-seed',type=int,default=2026120521)
    p.add_argument('--K',type=int,default=10);p.add_argument('--J',type=int,default=30)
    p.add_argument('--workers',type=int,default=15);p.add_argument('--draw-splits',type=int,default=5)
    p.add_argument('--horizon',type=int,default=100)
    p.add_argument('--checkpoint-source',type=Path,default=EP20)
    p.add_argument('--epoch',type=int,default=20)
    p.add_argument('--epi-threshold',type=float);p.add_argument('--alea-threshold',type=float)
    p.add_argument('--conformance-limit',type=float);p.add_argument('--gamma',type=float)
    p.add_argument('--epi-estimator',choices=('corrected','raw'))
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--prepared',action='store_true')
    args = p.parse_args();args.out = args.out.resolve()
    if args.online_cases<1:p.error('Positive Fallzahl erwartet')
    manifest = load(args.out/'manifest.json') if args.prepared else prepare(args)
    if args.prepare_only:return
    if args.prepared and load(args.out/'status.json')['status']!='prepared':
        raise ValueError('Nur vorbereitete Läufe können gestartet werden')
    try:run(args.out,manifest)
    except BaseException as error:
        status(args.out,load(args.out/'status.json').get('phase','unknown'),state='failed',error=repr(error));raise


if __name__=='__main__':main()
