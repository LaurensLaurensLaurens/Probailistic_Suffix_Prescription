"""CV/ERM-Policy mit dem Option-Learner olsv (8 Netze, echter BPIC17-Log) online gegen die Bank, mehrere Seeds (2026-12-08).

Kopie von cv_real_pipeline.py (cv_zztf1); Nutzer 08.12.: Policy genau wie cv_zztf1, nur mit den 8 Netzen von olsv/olsvcf
(ohne Causal Forest). Unterschiede: statt des ZZ-TF1-Checkpoints eine schlanke Kopie der olsv-Hülle im Laufordner
(cv_option_learner.slim_hull, Ziehungen gegen das Original geprüft: check_slim), Runner cv_ol_run.
Vorbereitung sonst wie bisher:
s_T und Abstandsdeckel aus den Trainingsfällen des echten Logs (cv_encoder.real_training_reference), Katalog von Aufbau F,
Quelltext-Schnappschuss. Je Seed laufen Bank-Arm und Policy-Arm gleichzeitig (cv_real_run --mode bank / online, gleicher
Simulatorseed), dann gepaarter Vergleich (evaluation.compare) und Diagnose (results_100k/cv_auto_20261208/diagnose.py).
Am Ende Zusammenfassung über alle Seeds (summary_all.json/.md). Schwellen wie bei Laurens-1TF1 (cv_policy.CVConfig).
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

import numpy as np

from .pipeline import load, now, sha
from .run import ROOT, write
from .cv_real_run import CATALOG
from .cv_option_learner import OLSV_HULL

REFERENCE_MODEL = ROOT/'prescriptive/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl'
DIAGNOSE = ROOT/'prescriptive/scripts/results_100k/cv_auto_20261208/diagnose.py'
CHECK_EVENTS = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_zztf1_ep25_12seeds_20261208/seed0/bank/events.pkl'
PREVIOUS_REFERENCE = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_zztf1_ep25_12seeds_20261208/cv_reference.json'
LABEL = 'olsv (8 Netze je Wahlpunkt × Option)'
OVERRIDES = ('epi_threshold','alea_threshold','conformance_limit','gamma','epi_estimator')


def page(out, state):
    manifest = load(out/'manifest.json')
    rows = ['<!doctype html><html lang="de"><meta charset="utf-8"><meta http-equiv="refresh" content="60">',
        '<title>olsv 8 Netze · CV/ERM-Policy gegen die Bank</title>',
        '<style>body{font:16px/1.6 system-ui;max-width:1000px;margin:36px auto;padding:0 24px}table{border-collapse:collapse}'
        'td,th{padding:6px 12px;border-bottom:1px solid #ccc;text-align:left}</style>',
        f"<h1>{html.escape(manifest['model_label'])} (echter BPIC17-Log): CV/ERM-Policy gegen die Bank</h1>",
        f"<p>Status <b>{html.escape(state['status'])}</b>, Phase <b>{html.escape(state.get('phase',''))}</b>, Stand {html.escape(state['updated'])}.</p>",
        f"<p>Seeds {manifest['seeds']}, je {manifest['online_cases']} bewertete Fälle (Einlauf {manifest['warmup']}, Auslauf "
        f"{manifest['cooldown']}), BPIC17-Simulator ohne künstliche Effekte, Katalog Aufbau F. Je Option {manifest['K']} Encoder-Masken × "
        f"{manifest['J']} Suffixe, eine Decoder-Maske je Entscheidung, Horizont {manifest['horizon']}. Schwellen: epistemisch "
        f"{manifest['config']['epi_threshold']}, aleatorisch {manifest['config']['alea_threshold']}, Abweichungen ≤ "
        f"{manifest['config']['conformance_limit']}, ERM γ {manifest['config']['gamma']}, s_T {manifest['config']['time_scale_days']:.2f} Tage.</p>"]
    for seed in manifest['seeds']:
        folder = out/f'seed{seed}'
        progress = folder/'online/progress.json'
        if (folder/'summary.json').exists():
            s = load(folder/'summary.json')
            rows.append(f"<p>Seed {seed}: Zeitvorteil {s['mean_gain_days']:.2f} ± {s['descriptive_paired_case_se_days']:.2f} Tage, "
                        f"Abweichungen {s['mean_deviation_change']:+.3f} ± {s['descriptive_paired_case_se_deviations']:.3f}, "
                        f"Eingriffe {s['cv_rates'].get('intervention_rate',0):.2f}.</p>")
        elif progress.exists():
            value = load(progress)
            rows.append(f"<p>Seed {seed}: {value['counters'].get('evaluated_decisions',0)} Entscheidungen, "
                        f"{value['distinct_cases_seen']} Fälle gesehen, Stand {html.escape(value['updated'])}.</p>")
    if (out/'summary_all.md').exists():
        rows.append('<pre>'+html.escape((out/'summary_all.md').read_text())+'</pre>')
    if state.get('error'):rows.append('<p>'+html.escape(state['error'])+'</p>')
    rows.append('<p><a href="status.json">Status</a> · <a href="manifest.json">Aufbau</a> · <a href="cv_reference.json">Skala und Deckel</a> · '
                '<a href="summary_all.json">Vergleich</a></p></html>')
    (out/'auswertung.html').write_text('\n'.join(rows))


def status(out, phase, state='running', **extra):
    value = {'updated':now(),'status':state,'phase':phase,'pid':os.getpid(),**extra}
    write(out/'status.json',value);page(out,value)
    print('STAGE',json.dumps(value),flush=True)


def prepare(args):
    from dataclasses import asdict
    from .cv_encoder import real_training_reference
    from .cv_option_learner import check_slim, slim_hull
    from .cv_policy import CVConfig
    args.out.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(CATALOG,args.out/'catalog.yaml')
    os.environ['PSP_CATALOG'] = str(args.out/'catalog.yaml')
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import interventions
    if Path(interventions.CANDIDATES_FILE).resolve()!=(args.out/'catalog.yaml').resolve():raise ValueError('Katalog nicht aktiv')
    hull = args.out/'checkpoint'/'olsv_schlank.pkl'
    info = slim_hull(OLSV_HULL,hull)
    info['check'] = check_slim(OLSV_HULL,hull,args.out/'catalog.yaml',CHECK_EVENTS)
    if not all(row['identical'] for row in info['check']):
        write(args.out/'checkpoint'/'slim.json',info);raise ValueError('Schlanke Hülle zieht anders als das Original')
    reference = real_training_reference(REFERENCE_MODEL)
    write(args.out/'cv_reference.json',reference)
    previous = load(PREVIOUS_REFERENCE)
    info['reference_equals_cv_zztf1'] = (previous['time_scale_days']==reference['time_scale_days'] and
                                         previous['gap_caps_days']==reference['gap_caps_days'])
    write(args.out/'checkpoint'/'slim.json',info)
    if not info['reference_equals_cv_zztf1']:raise ValueError('s_T/Deckel weichen von cv_zztf1 ab (gleiche Testfälle erwartet)')
    config = CVConfig(time_scale_days=reference['time_scale_days'],
        **{k:getattr(args,k) for k in OVERRIDES if getattr(args,k) is not None})
    package = Path(__file__).parent
    sources = [package/name for name in ('cv_option_learner.py','cv_ol_run.py','cv_ol_pipeline.py','cv_encoder.py','cv_real_run.py','cv_policy.py','cv_sampler.py',
        'sampler.py','statistics.py','evaluation.py','run.py','policy.py','baseline.py','pipeline.py')]+[
        ROOT/'prescriptive/estimators/psp_model.py',ROOT/'prescriptive/estimators/grouped_dropout.py',
        ROOT/'prescriptive/policies/konformanz_policy.py',ROOT/'prescriptive/policies/ev_policy/option_learner_policy.py',ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        DIAGNOSE]
    for source in sources:
        target = args.out/'source_snapshot'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    manifest = {k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()}
    manifest.update(created=now(),checkpoint=str(hull),checkpoint_info=info,model_label=LABEL,
        config=asdict(config),new_training=False,policy='cv_erm',
        model='olsv option learner: 8 nets, one per decision point and option (real BPIC17 log, warm from ZZ-TF1, suffix loss)',
        causal_forest=False,comparison_run='cv_zztf1_ep25_12seeds_20261208 (same policy, config, seeds; single ZZ-TF1 net)',
        baseline='normal bank distribution (comparison arm, abstention and non-intervention fallback)',
        simulator='bpic17 plain (no artificial effects), catalog Aufbau F (d_oe_zustand_20261115, random allocation)',
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in sources},exploratory=True,
        user_spec='2026-12-07/08 CV/ERM framework (befunde.md 12-08 01:05); user 12-08: same policy as cv_zztf1, only with the 8 olsv nets')
    write(args.out/'manifest.json',manifest);status(args.out,'prepared',state='prepared')
    return manifest


def command(out, manifest, mode, seed):
    cmd = [sys.executable,'-u','-m','prescriptive.policies.uncertainty_policy.cv_ol_run','--mode',mode,
        '--n-cases',str(manifest['online_cases']),'--seed',str(seed),'--namespace',f'bpic17cvol_{mode}_seed{seed}',
        '--warmup',str(manifest['warmup']),'--cooldown',str(manifest['cooldown']),'--catalog',str(out/'catalog.yaml'),
        '--out',str(out/f'seed{seed}'/mode)]
    if mode=='online':
        cmd += ['--checkpoint',manifest['checkpoint'],'--cv-reference',str(out/'cv_reference.json'),'--K',str(manifest['K']),
                '--J',str(manifest['J']),'--workers',str(manifest['workers']),'--draw-splits',str(manifest['draw_splits']),
                '--horizon',str(manifest['horizon'])]
        for key in OVERRIDES:
            cmd += ['--'+key.replace('_','-'),str(manifest['config'][key])]
    return cmd


def run_seed(out, manifest, seed):
    folder = out/f'seed{seed}';folder.mkdir(exist_ok=True)
    status(out,f'seed{seed}: bank+online')
    processes = {}
    for mode in ('bank','online'):
        cmd = command(out,manifest,mode,seed)
        log = (folder/f'{mode}.log').open('w')
        processes[mode] = (subprocess.Popen(cmd,cwd=ROOT,env={**os.environ,'PYTHONUNBUFFERED':'1'},stdout=log,
            stderr=subprocess.STDOUT),log,cmd)
    while any(p.poll() is None for p,_,_ in processes.values()):
        time.sleep(30);page(out,load(out/'status.json'))
    for mode,(process,log,cmd) in processes.items():
        log.close()
        if process.returncode:raise subprocess.CalledProcessError(process.returncode,cmd)
    import pandas as pd
    from .cv_policy import rates
    from .evaluation import compare
    result,paired = compare(pd.read_csv(folder/'bank/cases.csv'),pd.read_csv(folder/'online/cases.csv'),label='bank')
    online = load(folder/'online/result.json')
    result.update(completed=now(),model_label=manifest['model_label'],seed=seed,K=manifest['K'],J=manifest['J'],
        config=manifest['config'],counters=online['counters'],cv_rates=rates(online['counters']))
    paired.to_csv(folder/'paired_cases.csv',index=False)
    write(folder/'summary.json',result)
    with (folder/'diagnose.log').open('w') as log:
        subprocess.run([sys.executable,str(DIAGNOSE),'--run',str(folder),'--out',str(folder/'diagnose')],cwd=ROOT,
                       stdout=log,stderr=subprocess.STDOUT)
    return result,paired


def aggregate(out, manifest, results):
    import pandas as pd
    from .cv_policy import rates
    seeds = sorted(results)
    gains = np.array([results[s][0]['mean_gain_days'] for s in seeds])
    devs = np.array([results[s][0]['mean_deviation_change'] for s in seeds])
    pooled = pd.concat([results[s][1].assign(seed=s) for s in seeds])
    pooled['dev_change'] = pooled.conformance_deviations_policy-pooled.conformance_deviations_bank
    counters = {}
    for s in seeds:
        for k,v in results[s][0]['counters'].items():counters[k] = counters.get(k,0)+v
    se = lambda x:float(np.std(x,ddof=1)/np.sqrt(len(x))) if len(x)>1 else None
    summary = {'completed':now(),'model_label':manifest['model_label'],'seeds':seeds,'cases':int(len(pooled)),
        'mean_gain_days':float(gains.mean()),'se_between_seeds_days':se(gains),
        'pooled_case_se_days':se(pooled.gain_days.to_numpy()),
        'mean_deviation_change':float(devs.mean()),'se_between_seeds_deviations':se(devs),
        'pooled_case_se_deviations':se(pooled.dev_change.to_numpy()),
        'bank_mean_cycle_days':float(np.mean([results[s][0]['bank']['mean_cycle_days'] for s in seeds])),
        'policy_mean_cycle_days':float(np.mean([results[s][0]['policy']['mean_cycle_days'] for s in seeds])),
        'bank_mean_deviations':float(np.mean([results[s][0]['bank']['mean_conformance_deviations'] for s in seeds])),
        'policy_mean_deviations':float(np.mean([results[s][0]['policy']['mean_conformance_deviations'] for s in seeds])),
        'bank_conformant_pct':float(np.mean([results[s][0]['bank']['conformant_pct'] for s in seeds])),
        'policy_conformant_pct':float(np.mean([results[s][0]['policy']['conformant_pct'] for s in seeds])),
        'per_seed':{str(s):{k:results[s][0][k] for k in ('mean_gain_days','descriptive_paired_case_se_days','mean_deviation_change',
            'descriptive_paired_case_se_deviations','conformance_change_percentage_points')} for s in seeds},
        'counters':counters,'cv_rates':rates(counters),
        'note':'Gepaarte Arme laufen nach der ersten abweichenden Wahl auseinander (zufällige Zuteilung, globaler Strom); '
               'Streuung je Seed ~1 Tag (befunde 17.11.). SE zwischen Seeds ist die belastbarere Angabe.'}
    write(out/'summary_all.json',summary)
    lines = [f"# {manifest['model_label']} · CV/ERM gegen Bank ({len(seeds)} Seeds × {manifest['online_cases']} Fälle)",'',
        f"Zeitvorteil {summary['mean_gain_days']:+.2f} d (SE zwischen Seeds {summary['se_between_seeds_days'] or float('nan'):.2f}, "
        f"gepoolt je Fall {summary['pooled_case_se_days']:.2f})",
        f"Abweichungen {summary['mean_deviation_change']:+.3f} (SE Seeds {summary['se_between_seeds_deviations'] or float('nan'):.3f})",
        f"Bank {summary['bank_mean_cycle_days']:.2f} d / {summary['bank_mean_deviations']:.2f} Abw. / {summary['bank_conformant_pct']:.1f} % konform; "
        f"Policy {summary['policy_mean_cycle_days']:.2f} d / {summary['policy_mean_deviations']:.2f} Abw. / {summary['policy_conformant_pct']:.1f} % konform",
        '','Je Seed:']+[f"- {s}: {v['mean_gain_days']:+.2f} ± {v['descriptive_paired_case_se_days']:.2f} d, Abw. {v['mean_deviation_change']:+.3f}"
        for s,v in summary['per_seed'].items()]+['','Kennzahlen:']+[f"- {k}: {round(v,4) if isinstance(v,float) else v}"
        for k,v in summary['cv_rates'].items()]
    (out/'summary_all.md').write_text('\n'.join(lines)+'\n')
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--seeds',default='0,1,2')
    p.add_argument('--online-cases',type=int,default=200)
    p.add_argument('--warmup',type=int,default=700);p.add_argument('--cooldown',type=int,default=1300)
    p.add_argument('--K',type=int,default=10);p.add_argument('--J',type=int,default=30)
    p.add_argument('--workers',type=int,default=14);p.add_argument('--draw-splits',type=int,default=7)
    p.add_argument('--horizon',type=int,default=100)
    p.add_argument('--epi-threshold',type=float);p.add_argument('--alea-threshold',type=float)
    p.add_argument('--conformance-limit',type=float);p.add_argument('--gamma',type=float)
    p.add_argument('--epi-estimator',choices=('corrected','raw'))
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--prepared',action='store_true')
    args = p.parse_args();args.out = args.out.resolve()
    seeds = []
    for part in args.seeds.split(','):
        a,_,b = part.partition('-');seeds += list(range(int(a),int(b or a)+1))
    args.seeds = seeds
    if args.prepared:
        manifest = load(args.out/'manifest.json')
        if load(args.out/'status.json')['status']!='prepared':raise ValueError('Nur vorbereitete Läufe können gestartet werden')
    else:
        manifest = prepare(args)
    if args.prepare_only:return
    try:
        results = {}
        for seed in manifest['seeds']:
            results[seed] = run_seed(args.out,manifest,seed)
            aggregate(args.out,manifest,results)
        changed = [path for path,digest in manifest['source_sha256'].items() if sha(ROOT/path)!=digest]
        status(args.out,'complete',state='complete',sources_changed_during_run=changed)
    except BaseException as error:
        status(args.out,load(args.out/'status.json').get('phase','unknown'),state='failed',error=repr(error));raise


if __name__=='__main__':main()
