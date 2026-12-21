"""Dasselbe gemeinsame Decision-System mit Laurens-1, Epoche 26.

Neue MC-Kalibrierung (200 Fälle), getrennte Validierung (100 Fälle), danach
derselbe gepaarte 5×200-Online-Vergleich. Keine neue Modelloptimierung. Die
vorhandenen Policy-/Simulatorquellen bleiben auch für andere laufende Versuche
unverändert. Ausgaben und Checkpoint sind von bisherigen Läufen getrennt.
"""
import argparse
from dataclasses import asdict
from datetime import datetime
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'prescriptive/policies/uncertainty_policy'
BASE=PACKAGE/'results/online_joint_5x200_ep12_20261206'
OUT=PACKAGE/'results/online_joint_5x200_ep26_20261207'
SOURCE=ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/checkpoints/ep026'
EPOCH=26


def now():return datetime.now(ZoneInfo('Europe/Vienna')).isoformat(timespec='seconds')
def load(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,value):
    temporary=path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str,allow_nan=False))
    os.replace(temporary,path)


def environment():
    return {**os.environ,'CUDA_VISIBLE_DEVICES':'','PSP_CATALOG':str(OUT/'catalog.yaml'),
        'PYTHONUNBUFFERED':'1','MPLCONFIGDIR':str(OUT/'matplotlib'),'TF_CPP_MIN_LOG_LEVEL':'3',
        **{name:'1' for name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS',
            'TF_NUM_INTRAOP_THREADS','TF_NUM_INTEROP_THREADS')}}


def setup():
    os.environ.update(environment())
    sys.path.insert(0,str(ROOT))
    from prescriptive.helpers.datasets import add_paths
    add_paths()


def render(state):
    manifest=load(OUT/'manifest.json')
    config=manifest['decision_config']
    parts=['<!doctype html><html lang="de"><meta charset="utf-8"><meta http-equiv="refresh" content="30">',
        '<title>Laurens-1 Epoche 26 · gemeinsame Policy</title>',
        '<style>body{font:16px/1.6 system-ui;max-width:1150px;margin:32px auto;padding:0 24px}'
        'table{border-collapse:collapse;width:100%}td,th{padding:9px;border-bottom:1px solid #ccc;text-align:right}'
        'td:first-child,th:first-child{text-align:left}</style>',
        '<h1>Laurens-1 Epoche 26: Conformance und Durchlaufzeit</h1>',
        f'<p>Status <b>{html.escape(state["status"])}</b>; Phase <b>{html.escape(state["phase"])}</b>. '
        f'Stand {html.escape(state["updated"])}.</p>',
        '<p>Gemeinsamer Encoder/Decoder aus dem ursprünglichen v5-RCT60k-Training, TF beim Checkpoint 0,20. '
        'Gewichte eingefroren. Neue Kalibrierung mit 200 Fällen und getrennte Unsicherheitsvalidierung mit 100 Fällen.</p>',
        f'<p>Unveränderte Auswahlregel: mindestens +{100*config["min_conformance_gain"]:.0f} Prozentpunkte Conformance '
        f'und {config["delta_days"]} Tage Zeitgewinn gegenüber der Bank nach Abzug einer gepaarten MC-SE. '
        'Geringste mittlere Restzeit; bei bis zu 0,05 Tagen Unterschied höhere Conformance. '
        'Epistemische Grenze 90. Perzentil, relative Conformance-Untergrenze 80. Perzentil.</p>',
        f'<p>K={manifest["K"]}, J={manifest["J"]}; fünf Seeds × 200 bewertete Online-Fälle, '
        f'je {manifest["warmup"]} Einlauf- und {manifest["cooldown"]} Auslauffälle. '
        'Bis zu zwei Online-Läufe parallel, je sieben Sampling-Prozesse.</p>']
    for phase in ('calibration','validation'):
        path=OUT/phase/'progress.json'
        if path.exists():
            progress=load(path)
            parts.append(f'<p>{phase}: {progress["counters"].get("evaluated_decisions",0)} '
                f'Entscheidungen; {progress["distinct_cases_seen"]} Fälle an einem Entscheidungspunkt gesehen. '
                f'Stand {html.escape(progress["updated"])}.</p>')
    parts.append('<table><tr><th>Seed</th><th>Status</th><th>Bank Tage</th><th>Policy Tage</th>'
        '<th>Bank konform %</th><th>Policy konform %</th></tr>')
    for seed in manifest['seeds']:
        folder=OUT/f'seed_{seed}'
        if (folder/'summary.json').exists():
            result=load(folder/'summary.json')
            parts.append(f'<tr><td>{seed}</td><td>fertig</td><td>{result["bank"]["mean_cycle_days"]:.3f}</td>'
                f'<td>{result["policy"]["mean_cycle_days"]:.3f}</td><td>{result["bank"]["conformant_pct"]:.1f}</td>'
                f'<td>{result["policy"]["conformant_pct"]:.1f}</td></tr>')
        else:
            path=folder/'online/progress.json'
            label=f'{load(path)["counters"].get("evaluated_decisions",0)} Entscheidungen' if path.exists() else 'ausstehend'
            parts.append(f'<tr><td>{seed}</td><td>{label}</td><td colspan="4"></td></tr>')
    parts.append('</table>')
    if (OUT/'summary.json').exists():
        summary=load(OUT/'summary.json')
        parts.append(f'<p>{summary["completed_seeds"]}/5 Seeds fertig; mittlerer Zeitvorteil '
            f'{summary["mean_gain_days"]:.3f} Tage, Conformance-Veränderung '
            f'{summary["mean_conformance_gain_pp"]:+.3f} Prozentpunkte.</p>')
    if state.get('error'):parts.append('<p>'+html.escape(state['error'])+'</p>')
    parts.append('<p><a href="status.json">Status</a> · <a href="manifest.json">Versuchsaufbau</a> · '
        '<a href="reference.json">Neue Kalibrierung</a> · <a href="validation_metrics.json">Neue Validierung</a> · '
        '<a href="summary.json">Online-Ergebnisse</a> · <a href="comparison_ep12_ep26.json">Vergleich mit Epoche 12</a></p>'
        '<p>Explorativer Vergleich auf denselben Seeds wie Epoche 12. MC-Margen sind keine Garantie '
        'für reale Policyeffekte. Die gezogenen Suffixe folgen der gelernten RCT-Fortsetzung; '
        'zukünftige Online-Policy-Entscheidungen werden vom Prädiktor nicht erneut simuliert.</p></html>')
    (OUT/'auswertung.html').write_text('\n'.join(parts))


def status(phase,state='running',**values):
    current={'status':state,'phase':phase,'updated':now(),'pid':os.getpid(),**values}
    write(OUT/'status.json',current)
    render(current)
    print('STATUS',json.dumps(current),flush=True)


def prepare():
    if OUT.exists():raise FileExistsError('Ausgabe existiert bereits')
    if load(BASE/'status.json')['status']!='complete':raise ValueError('Epoche-12-Vergleich nicht abgeschlossen')
    previous=load(BASE/'manifest.json')
    snapshot=load(SOURCE/'snapshot.json')
    assert snapshot['epoch']==EPOCH and abs(snapshot['teacher_forcing']-.2)<1e-12
    for name in ('model.pkl','last.pt','resume.pt'):
        if sha(SOURCE/name)!=snapshot['sha256'][name]:raise ValueError(f'Quell-Checkpoint stimmt nicht: {name}')
    OUT.mkdir(parents=True)
    for name in ('catalog.yaml','effekte_v5.yaml'):shutil.copyfile(BASE/name,OUT/name)
    setup()
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    from prescriptive.policies.uncertainty_policy import DecisionConfig,Laurens1Sampler
    torch.set_num_threads(1)
    checkpoint=OUT/'checkpoint'
    checkpoint.mkdir()
    for name in ('last.pt','resume.pt'):shutil.copyfile(SOURCE/name,checkpoint/name)
    metadata=PSPModel.load(str(SOURCE/'model.pkl'))
    assert metadata.net is None
    metadata.encoder_decoder.event_log=None
    metadata.save(str(checkpoint/'model.pkl'))
    state=torch.load(checkpoint/'resume.pt',map_location='cpu',weights_only=False)
    weights=torch.load(checkpoint/'last.pt',map_location='cpu',weights_only=False)['model_state_dict']
    assert state['epoch']==EPOCH and abs(state['teacher_forcing']-.2)<1e-12
    assert state['model'].keys()==weights.keys()
    assert all(torch.equal(value,weights[key]) for key,value in state['model'].items())
    assert all(torch.isfinite(value).all() for value in weights.values() if value.is_floating_point())
    new_snapshot={**snapshot,'source_archive':str(SOURCE),'metadata_change':'event_log removed; encoding and metadata retained',
        'created_for_online':now(),'sha256':{name:sha(checkpoint/name) for name in ('model.pkl','last.pt','resume.pt')}}
    assert new_snapshot['sha256']['last.pt']==snapshot['sha256']['last.pt']
    assert new_snapshot['sha256']['resume.pt']==snapshot['sha256']['resume.pt']
    write(checkpoint/'snapshot.json',new_snapshot)
    config=DecisionConfig(**previous['decision_config'])
    assert config==DecisionConfig.joint()
    with Laurens1Sampler(checkpoint,ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn',
            catalog=OUT/'catalog.yaml',K=10,J=30,workers=1,draw_splits=5,horizon=512,seed=2026120519) as sampler:
        assert len(sampler.model.points)==5
        assert all(point.kind=='control_flow' for point in sampler.model.points.values())
        design=sampler.design
    files=list(PACKAGE.glob('*.py'))+list((PACKAGE/'tests').glob('*.py'))+[
        Path(__file__).resolve(),ROOT/'prescriptive/estimators/psp_model.py',ROOT/'prescriptive/estimators/grouped_dropout.py',
        ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        ROOT/'process-simulation-engine/kuenstliche_effekte/__init__.py']
    for path in files:
        target=OUT/'source_snapshot'/path.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,target)
    manifest={'created':now(),'name':'Laurens-1 Epoche 26 · gemeinsame Conformance-/Zeit-Policy',
        'epoch':EPOCH,'teacher_forcing_at_checkpoint':state['teacher_forcing'],
        'checkpoint':str(checkpoint),'source_checkpoint':str(SOURCE),'source_snapshot':snapshot,
        'comparison_run':str(BASE),'new_calibration':True,'new_validation':True,'new_model_training':False,
        'calibration_cases':200,'validation_cases':100,'online_cases':previous['online_cases'],
        'calibration_seed':2026120519,'validation_seed':2026120520,'seeds':previous['seeds'],
        'K':previous['K'],'J':previous['J'],'horizon':previous['horizon'],
        'workers':previous['workers'],'parallel_runs':previous['parallel_runs'],'draw_splits':previous['draw_splits'],
        'warmup':previous['warmup'],'cooldown':previous['cooldown'],'decision_config':asdict(config),
        'initial_sampling_design':design,'exploratory':True,
        'source_sha256':{str(path.relative_to(ROOT)):sha(path) for path in files}}
    assert (manifest['K'],manifest['J'])==(10,30)
    for seed in manifest['seeds']:(OUT/f'seed_{seed}').mkdir()
    write(OUT/'manifest.json',manifest)
    write(OUT/'preflight.json',{'verified':now(),'epoch':EPOCH,'shared_decoder':True,'process_points':5,
        'resume_and_last_weights_identical':True,'weights_finite':True,'source_weights_bytes_preserved':True,
        'decision_config_identical_to_ep12':True,'new_calibration_required':True,
        'metadata_bytes':(checkpoint/'model.pkl').stat().st_size})
    status('prepared',state='prepared')


def phase_command(manifest,phase,mode,count,seed):
    return [sys.executable,'-u','-m','prescriptive.policies.uncertainty_policy.run',
        '--mode',mode,'--n-cases',str(count),'--seed',str(seed),'--namespace',f'v5_ep26_{phase}_seed{seed}',
        '--warmup',str(manifest['warmup']),'--cooldown',str(manifest['cooldown']),
        '--checkpoint',manifest['checkpoint'],'--catalog',str(OUT/'catalog.yaml'),
        '--effects',str(OUT/'effekte_v5.yaml'),'--K',str(manifest['K']),'--J',str(manifest['J']),
        '--horizon',str(manifest['horizon']),'--workers',str(manifest['workers']),
        '--draw-splits',str(manifest['draw_splits']),'--out',str(OUT/phase)]


def collect(manifest,phase):
    command=phase_command(manifest,phase,'collect',manifest[phase+'_cases'],manifest[phase+'_seed'])
    status(phase,command=command)
    with (OUT/(phase+'.log')).open('w') as log:
        child=subprocess.Popen(command,cwd=ROOT,env=environment(),stdout=log,stderr=subprocess.STDOUT)
        status(phase,child_pid=child.pid,command=command)
        while child.poll() is None:
            time.sleep(10)
            render(load(OUT/'status.json'))
        if child.returncode:raise RuntimeError(f'{phase} exit={child.returncode}; siehe {phase}.log')


def fit_reference(manifest):
    from prescriptive.policies.uncertainty_policy import CalibrationReference
    status('fit_reference')
    source=load(OUT/'calibration/collected.json')
    rct=load(ROOT/'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/rct.json')
    known=[f"V5R{part['run']}_Application_{i}" for part in rct['runs'] for i in range(part['cases'])]
    assert not set(manifest['seeds'])&{manifest['calibration_seed'],manifest['validation_seed'],
        *[part['seed'] for part in rct['runs']]}
    cal=load(OUT/'calibration/cases.json')
    valid=[f"v5_ep26_validation_seed{manifest['validation_seed']}/Application_{i}"
        for i in range(manifest['warmup'],manifest['warmup']+manifest['validation_cases'])]
    tests=[f'v5_joint_online_seed{seed}/Application_{i}' for seed in manifest['seeds']
        for i in range(manifest['warmup'],manifest['warmup']+manifest['online_cases'])]
    reference=CalibrationReference.fit(source['records'],design=source['design'],calibration_cases=cal,
        training_cases=known,test_cases=tests,validation_cases=valid)
    reference.provenance.update(simulation_seed=manifest['calibration_seed'],
        simulation_validation_seed=manifest['validation_seed'],simulation_namespace=source['simulation_namespace'],
        original_model_population='all original 60000 RCT cases excluded',collector_failures=source['failures'],
        checkpoint_epoch=EPOCH)
    reference.save(OUT/'reference.json')
    counts={point:{variant:len(metrics['epi_C']) for variant,metrics in variants.items()}
        for point,variants in reference.by_variant.items()}
    write(OUT/'reference_counts.json',counts)
    write(OUT/'roles.json',{'calibration_cases':cal,'validation_cases':valid,'test_cases':tests,
        'excluded_original_model_cases':len(known),'calibration_seed':manifest['calibration_seed'],
        'validation_seed':manifest['validation_seed'],'online_seeds':manifest['seeds']})


def validate():
    import numpy as np
    import pandas as pd
    from prescriptive.policies.uncertainty_policy import CalibrationReference
    from prescriptive.policies.uncertainty_policy.validation import observed_rows,validate_observed
    status('validate_uncertainty')
    reference=CalibrationReference.load(OUT/'reference.json')
    source=load(OUT/'validation/collected.json')
    reference.assert_design(source['design'])
    valid=load(OUT/'roles.json')['validation_cases']
    usable=set(valid)-set(source['truncated_cases'])
    result={}
    with np.load(OUT/'validation'/source['raw_file']) as arrays:
        events=pd.read_pickle(OUT/'validation/events.pkl')
        for target in ('observed_action','bank'):
            values=observed_rows(source,arrays,events,cases=usable,target=target)
            result[target]=validate_observed(values,reference,validation_cases=valid)
    result.update(excluded_censored_cases=sorted(set(valid)&set(source['truncated_cases'])),
        sampling_failures=source['failures'],reference_counts=load(OUT/'reference_counts.json'),
        interpretation='New epoch-26 uncertainty validation; no claim that policy benefits are calibrated.')
    write(OUT/'validation_metrics.json',result)


def compare_seed(manifest,seed):
    import pandas as pd
    from prescriptive.policies.uncertainty_policy.evaluation import compare
    folder=OUT/f'seed_{seed}'
    result,paired=compare(pd.read_csv(folder/'bank/cases.csv'),pd.read_csv(folder/'online/cases.csv'))
    result.update(seed=seed,completed=now(),epoch=EPOCH,
        policy_counters=load(folder/'online/result.json')['counters'])
    paired.to_csv(folder/'paired_cases.csv',index=False)
    write(folder/'summary.json',result)
    previous=load(BASE/f'seed_{seed}/summary.json')
    write(folder/'comparison_ep12_ep26.json',{'seed':seed,'ep12':previous,'ep26':result,
        'time_change_days':result['policy']['mean_cycle_days']-previous['policy']['mean_cycle_days'],
        'conformance_change_pp':result['policy']['conformant_pct']-previous['policy']['conformant_pct'],
        'comparison':'Same seeds, cases, decision config and sampling dimensions; separately calibrated checkpoint weights.'})


def run_online(manifest):
    import pandas as pd
    from prescriptive.policies.uncertainty_policy.joint_run import command,aggregate
    pending=list(manifest['seeds']);running={};completed=[]
    try:
        while pending or running:
            while pending and len(running)<manifest['parallel_runs']:
                seed=pending.pop(0)
                status('bank',seed=seed,active_online_seeds=list(running),completed_seeds=completed)
                with (OUT/f'seed_{seed}/bank.log').open('w') as log:
                    subprocess.run(command(OUT,manifest,seed,'bank'),cwd=ROOT,env=environment(),
                        stdout=log,stderr=subprocess.STDOUT,check=True)
                # Die neue Bank muss auf denselben Eingaben exakt dem alten Vergleich entsprechen.
                old=pd.read_pickle(BASE/f'seed_{seed}/bank/events.pkl')
                new=pd.read_pickle(OUT/f'seed_{seed}/bank/events.pkl')
                # Der erste Epoche-12-Bankarm wurde aus einem früheren Lauf mit
                # anderem Datensatz-Namensraum übernommen. Simulator-IDs bleiben gleich.
                for frame in (old,new):
                    frame['case:concept:name']=frame['case:concept:name'].str.rsplit('/',n=1).str[-1]
                pd.testing.assert_frame_equal(old,new,check_exact=True)
                log=(OUT/f'seed_{seed}/online.log').open('w')
                child=subprocess.Popen(command(OUT,manifest,seed,'online'),cwd=ROOT,env=environment(),
                    stdout=log,stderr=subprocess.STDOUT)
                running[seed]=(child,log)
                status('online',active_online_seeds=list(running),completed_seeds=completed,
                    child_pids={str(s):item[0].pid for s,item in running.items()})
            for seed,(child,log) in list(running.items()):
                code=child.poll()
                if code is None:continue
                log.close();del running[seed]
                if code:raise RuntimeError(f'Online-Seed {seed} exit={code}; siehe seed_{seed}/online.log')
                compare_seed(manifest,seed)
                completed.append(seed)
                aggregate(OUT,manifest)
                status('online',active_online_seeds=list(running),completed_seeds=completed)
            if running:
                time.sleep(10)
                render(load(OUT/'status.json'))
    finally:
        for child,log in running.values():child.terminate();log.close()
    previous=load(BASE/'summary.json');current=load(OUT/'summary.json')
    write(OUT/'comparison_ep12_ep26.json',{'epoch12':previous,'epoch26':current,
        'decision_config':manifest['decision_config'],'same_seed_replicates':True})


def run():
    setup()
    manifest=load(OUT/'manifest.json')
    if load(OUT/'status.json')['status']!='prepared':raise ValueError('Vorbereiteter, noch nicht gestarteter Lauf erwartet')
    try:
        collect(manifest,'calibration')
        fit_reference(manifest)
        collect(manifest,'validation')
        validate()
        run_online(manifest)
        for path,digest in manifest['source_sha256'].items():
            if sha(ROOT/path)!=digest:raise ValueError(f'Quelltext während des Laufs verändert: {path}')
        status('complete',state='complete',completed_seeds=manifest['seeds'])
    except BaseException as error:
        status(load(OUT/'status.json').get('phase','unknown'),state='failed',error=repr(error))
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only',action='store_true')
    parser.add_argument('--prepared',action='store_true')
    arguments=parser.parse_args()
    if not arguments.prepared:prepare()
    if not arguments.prepare_only:run()
