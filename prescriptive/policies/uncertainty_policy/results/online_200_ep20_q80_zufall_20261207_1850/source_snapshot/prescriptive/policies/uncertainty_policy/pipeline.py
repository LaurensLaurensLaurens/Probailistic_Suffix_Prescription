"""Kalibrierung, getrennte Validierung und gepaarten Online-Vergleich ausführen.

Vergleichsarm (--baseline): random (Standard seit 2026-12-07; Zufall an jedem Besuch,
auch Rückfall der Policy und Fortsetzung in Kalibrierung/Validierung) oder bank.
"""
import argparse
from datetime import datetime
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zoneinfo import ZoneInfo

from .run import ROOT,PARALLEL,write


def now():return datetime.now(ZoneInfo('Europe/Vienna')).isoformat(timespec='seconds')
def load(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def page(out,status):
    manifest=load(out/'manifest.json')
    arm=manifest.get('baseline_mode','bank');arm_name={'bank':'Bank','random':'Zufall'}[arm]
    lines=['<!doctype html><html lang="de"><meta charset="utf-8"><meta http-equiv="refresh" content="30">',
        '<title>Laurens-1 · Online-Lauf mit Unsicherheit</title>',
        '<style>body{font:16px/1.6 system-ui;max-width:1050px;margin:36px auto;padding:0 24px}table{border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #ccc;text-align:left}</style>',
        '<h1>Laurens-1: Online-Lauf mit Unsicherheit</h1>',
        '<p>Status: <b>'+html.escape(status['status'])+'</b>; Phase: <b>'+html.escape(status.get('phase','prepared'))+'</b>. Stand '+html.escape(status['updated'])+'.</p>',
        f"<p>{manifest['online_cases']} bewertete Online-Fälle, {manifest['calibration_cases']} Kalibrierungsfälle und {manifest['validation_cases']} getrennte Validierungsfälle. "
        f"Jeweils {manifest['warmup']} Einlauf- und {manifest['cooldown']} Auslauffälle. K={manifest['K']}, J={manifest['J']}; {manifest['workers']} Sampling-Prozesse.</p>",
        f"<p>Gemeinsamer Decoder, Epoche {manifest.get('epoch',12)}. {arm_name}-Baseline am aktuellen Entscheidungspunkt{' (auch Rückfall ohne Eingriff)' if arm=='random' else ''}. Conformance-Untergrenze: {100*manifest.get('conformance_quantile',.3):.0f}. Perzentil. δ=0 Tage; zusätzliche absolute Conformance-Grenze, Verschlechterungsgrenze und MC-Marge deaktiviert. Explorativer Lauf.</p>"]
    if manifest.get('reuse_reference_from'):
        lines.append('<p>Kalibrierung, Unsicherheitsvalidierung und Bankvergleich werden aus dem abgeschlossenen Vorlauf übernommen. Neu ausgeführt wird der Online-Policy-Arm mit der geänderten Quantilschwelle. Gleiche Evaluationsfälle: explorativer Vergleich nach Anpassung der Policy, kein unberührter Abschlusstest.</p>')
    for arm in ('calibration','validation','online'):
        path=out/arm/'progress.json'
        if path.exists():
            value=load(path)
            lines.append(f"<p>{arm}: {value['counters'].get('evaluated_decisions',0)} bewertete Entscheidungen, {value['distinct_cases_seen']} Fälle an einem Entscheidungspunkt gesehen. Letzter Stand {html.escape(value['updated'])}.</p>")
    if (out/'summary.json').exists():
        result=load(out/'summary.json')
        lines+=[f'<table><tr><th>Messgröße</th><th>{arm_name}</th><th>Policy</th></tr>']
        for key,label in (('mean_cycle_days','Mittlere Durchlaufzeit (Tage)'),('p90_cycle_days','q90 der Durchlaufzeit (Tage)'),
                          ('conformant_pct','Vollständig konform (%)'),('scored_truncated_cases','Abgeschnittene Fälle')):
            lines.append(f"<tr><td>{label}</td><td>{result[arm][key]:.3f}</td><td>{result['policy'][key]:.3f}</td></tr>")
        lines+=['</table>',f"<p>Mittlerer Zeitvorteil: {result['mean_gain_days']:.3f} Tage ({result['mean_gain_percent']:.2f} %).</p>",
            '<p>Ein Simulatorseed mit gemeinsam genutzten Ressourcen; deskriptiver Vergleich, keine unabhängigen Fall-Replikate.</p>']
    if status.get('error'):lines.append('<p>'+html.escape(status['error'])+'</p>')
    lines+=['<p><a href="status.json">Status</a> · <a href="manifest.json">Versuchsaufbau</a> · <a href="pipeline.log">Laufprotokoll</a> · ',
        '<a href="reference.json">Referenzschwellen</a> · <a href="validation_metrics.json">Validierung</a> · ',
        '<a href="summary.json">Vergleich</a> · <a href="online/audit/decisions.json">Policyentscheidungen</a></p></html>']
    (out/'auswertung.html').write_text('\n'.join(lines))


def status(out,phase,state='running',**extra):
    value={'updated':now(),'status':state,'phase':phase,'pid':os.getpid(),**extra}
    write(out/'status.json',value);page(out,value)
    print('STAGE',json.dumps(value),flush=True)


def prepare(args):
    args.out.mkdir(parents=True,exist_ok=False)
    os.environ.setdefault('MPLCONFIGDIR',str(args.out/'matplotlib'))
    for name in ('catalog.yaml','effekte_v5.yaml'):shutil.copyfile(PARALLEL/name,args.out/name)
    checkpoint=args.out/'checkpoint';checkpoint.mkdir()
    for name in ('last.pt','model.pkl','resume.pt','snapshot.json'):shutil.copyfile(args.checkpoint_source/name,checkpoint/name)
    snapshot=load(checkpoint/'snapshot.json')
    if int(snapshot['epoch'])!=args.epoch:raise ValueError(f"Checkpoint hat Epoche {snapshot['epoch']}, erwartet {args.epoch}")
    for name in ('last.pt','model.pkl'):
        if sha(checkpoint/name)!=snapshot['sha256'][name]:raise ValueError('Checkpoint-Fingerabdruck stimmt nicht')
    rct=load(ROOT/'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/rct.json')
    seeds=[args.calibration_seed,args.validation_seed,args.online_seed]
    if len(set(seeds))!=3 or set(seeds)&{run['seed'] for run in rct['runs']}:
        raise ValueError('Neue unterschiedliche Simulatorseeds für Kalibrierung, Validierung und Online-Vergleich erforderlich')
    package=Path(__file__).parent
    sources=list(package.glob('*.py'))+[ROOT/'prescriptive/estimators/psp_model.py',
        ROOT/'prescriptive/estimators/grouped_dropout.py',ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        ROOT/'process-simulation-engine/kuenstliche_effekte/__init__.py']
    for source in sources:
        target=args.out/'source_snapshot'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    manifest={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()}
    manifest.update(created=now(),epoch=args.epoch,new_training=False,checkpoint=str(checkpoint),
        baseline='uniform random at every visit (keyed per case, point, visit)' if args.baseline_mode=='random' else 'normal bank distribution',
        delta_days=0,min_p_conform=None,max_p_conform_drop=None,
        contrast_mc_se_multiplier=0,source_sha256={str(p.relative_to(ROOT)):sha(p) for p in sources},
        training_dataset=str(ROOT/'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/rct.json'),
        exploratory=True)
    write(args.out/'manifest.json',manifest);status(args.out,'prepared',state='prepared')
    return manifest


def phase_run(out,manifest,phase,mode,count,seed,reference=None):
    namespace=f'v5_{phase}_seed{seed}'
    command=[sys.executable,'-u','-m','prescriptive.policies.uncertainty_policy.run',
        '--mode',mode,'--n-cases',str(count),'--seed',str(seed),'--namespace',namespace,
        '--warmup',str(manifest['warmup']),'--cooldown',str(manifest['cooldown']),
        '--checkpoint',manifest['checkpoint'],'--catalog',str(out/'catalog.yaml'),
        '--effects',str(out/'effekte_v5.yaml'),'--K',str(manifest['K']),'--J',str(manifest['J']),
        '--workers',str(manifest['workers']),'--draw-splits',str(manifest['draw_splits']),
        '--conformance-quantile',str(manifest.get('conformance_quantile',.3)),
        '--baseline',manifest.get('baseline_mode','bank'),
        '--out',str(out/phase)]
    if reference is not None:command+=['--reference',str(reference)]
    status(out,phase,command=command)
    with (out/(phase+'.log')).open('w') as log:
        process=subprocess.Popen(command,cwd=ROOT,env={**os.environ,'PYTHONUNBUFFERED':'1'},
            stdout=log,stderr=subprocess.STDOUT)
        while True:
            try:code=process.wait(timeout=15);break
            except subprocess.TimeoutExpired:page(out,load(out/'status.json'))
        if code:raise subprocess.CalledProcessError(code,command)
    page(out,load(out/'status.json'))


def run(out,manifest):
    phase_run(out,manifest,'calibration','collect',manifest['calibration_cases'],manifest['calibration_seed'])
    status(out,'fit_reference')
    source=load(out/'calibration/collected.json')
    # Konservativ die gesamte bekannte Modell-Datenbasis von Kalibrierung und
    # Policy-Validierung ausschließen, einschließlich ursprünglicher Val-/Testfälle.
    rct=load(manifest['training_dataset'])
    known=[f"V5R{part['run']}_Application_{i}" for part in rct['runs'] for i in range(part['cases'])]
    cal=load(out/'calibration/cases.json')
    valid=[f"v5_validation_seed{manifest['validation_seed']}/Application_{i}" for i in
        range(manifest['warmup'],manifest['warmup']+manifest['validation_cases'])]
    test=[f"v5_online_seed{manifest['online_seed']}/Application_{i}" for i in
        range(manifest['warmup'],manifest['warmup']+manifest['online_cases'])]
    from .calibration import CalibrationReference
    reference=CalibrationReference.fit(source['records'],design=source['design'],calibration_cases=cal,
        training_cases=known,test_cases=test,validation_cases=valid)
    reference.provenance.update(simulation_seed=manifest['calibration_seed'],
        simulation_namespace=source['simulation_namespace'],
        simulation_validation_seed=manifest['validation_seed'],
        original_model_population='All 60000 RCT cases excluded conservatively, including original validation/test',
        collector_failures=source['failures'])
    reference.save(out/'reference.json')
    counts={point:{variant:len(metrics['epi_C']) for variant,metrics in variants.items()}
        for point,variants in reference.by_variant.items()}
    write(out/'reference_counts.json',counts)
    write(out/'roles.json',{'calibration_cases':cal,'validation_cases':valid,'test_cases':test,
        'excluded_original_model_cases':len(known),'calibration_seed':manifest['calibration_seed'],
        'validation_seed':manifest['validation_seed'],'online_seed':manifest['online_seed']})
    phase_run(out,manifest,'validation','collect',manifest['validation_cases'],manifest['validation_seed'])
    status(out,'validate_uncertainty')
    import numpy as np
    import pandas as pd
    from .validation import observed_rows,validate_observed
    val=load(out/'validation/collected.json');reference.assert_design(val['design'])
    truncated=set(val['truncated_cases'])
    usable=set(valid)-truncated
    validation={}
    with np.load(out/'validation'/val['raw_file']) as arrays:
        events=pd.read_pickle(out/'validation/events.pkl')
        arm=manifest.get('baseline_mode','bank')
        for target in ('observed_action','bank' if arm=='bank' else 'baseline'):
            rows=observed_rows(val,arrays,events,cases=usable,target=target)
            validation[target]=validate_observed(rows,reference,validation_cases=valid)
    validation.update(excluded_censored_cases=sorted(set(valid)&truncated),
        sampling_failures=val['failures'],reference_counts=counts,
        gate='Exploratory run; no unrequested quality cutoff imposed. Metrics must be assessed after execution.')
    write(out/'validation_metrics.json',validation)
    arm=manifest.get('baseline_mode','bank')
    phase_run(out,manifest,arm,arm,manifest['online_cases'],manifest['online_seed'])
    phase_run(out,manifest,'online','online',manifest['online_cases'],manifest['online_seed'],out/'reference.json')
    status(out,'compare')
    from .evaluation import compare
    result,paired=compare(pd.read_csv(out/arm/'cases.csv'),pd.read_csv(out/'online/cases.csv'),label=arm)
    result.update(completed=now(),epoch=manifest.get('epoch',12),seed=manifest['online_seed'],K=manifest['K'],J=manifest['J'],
        uncertainty_policy_counters=load(out/'online/result.json')['counters'])
    paired.to_csv(out/'paired_cases.csv',index=False)
    write(out/'summary.json',result)
    for path,digest in manifest['source_sha256'].items():
        if sha(ROOT/path)!=digest:raise ValueError(f'Quelltext während des Laufs verändert: {path}')
    status(out,'complete',state='complete')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--calibration-cases',type=int,default=200)
    p.add_argument('--validation-cases',type=int,default=100)
    p.add_argument('--online-cases',type=int,default=200)
    p.add_argument('--warmup',type=int,default=700);p.add_argument('--cooldown',type=int,default=1300)
    p.add_argument('--calibration-seed',type=int,default=2026120519)
    p.add_argument('--validation-seed',type=int,default=2026120520)
    p.add_argument('--online-seed',type=int,default=2026120521)
    p.add_argument('--K',type=int,default=10);p.add_argument('--J',type=int,default=30)
    p.add_argument('--workers',type=int,default=15);p.add_argument('--draw-splits',type=int,default=5)
    p.add_argument('--conformance-quantile',type=float,default=.8)
    p.add_argument('--baseline',dest='baseline_mode',choices=('random','bank'),default='random',
        help='Vergleichsarm und Rückfall: random (Standard) oder bank (Läufe bis 2026-12-07)')
    p.add_argument('--checkpoint-source',type=Path,default=PARALLEL/'checkpoint_inference',
        help='Inferenz-Checkpoint (last.pt, model.pkl, resume.pt, snapshot.json) des gemeinsamen Laurens-1-Decoders')
    p.add_argument('--epoch',type=int,default=12,help='Erwartete Epoche laut snapshot.json des Checkpoints')
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--prepared',action='store_true')
    args=p.parse_args();args.out=args.out.resolve()
    if min(args.calibration_cases,args.validation_cases,args.online_cases)<1:p.error('Positive Fallzahlen erwartet')
    manifest=load(args.out/'manifest.json') if args.prepared else prepare(args)
    if args.prepare_only:return
    if args.prepared and load(args.out/'status.json')['status']!='prepared':
        raise ValueError('Nur vorbereitete Läufe können gestartet werden; bestehende Ergebnisse bleiben erhalten')
    try:run(args.out,manifest)
    except BaseException as error:
        phase=load(args.out/'status.json').get('phase','unknown')
        status(args.out,phase,state='failed',error=repr(error));raise


if __name__=='__main__':main()
