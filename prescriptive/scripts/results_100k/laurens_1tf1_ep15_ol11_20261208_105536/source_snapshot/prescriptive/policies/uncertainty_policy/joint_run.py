"""Gemeinsame Conformance-/Zeit-Policy über gepaarte Simulatorseeds evaluieren.

Unveränderte Epoche 12 und K/J erlauben die Wiederverwendung der bestehenden
Kalibrierung. Die neue Entscheidungsregel wird zunächst auf gespeicherten
Ziehungen geprüft; tatsächliche Policyeffekte entstehen nur im neuen Online-Arm.
"""
import argparse
from collections import Counter, defaultdict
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

from .decision import DecisionConfig,decide
from .run import ROOT,write

PACKAGE=Path(__file__).parent
DEFAULT_BASE=PACKAGE/'results/online_200_q80_20261206_0003'
SEEDS=(2026120521,2026120621,2026120622,2026120623,2026120624)


def now():return datetime.now(ZoneInfo('Europe/Vienna')).isoformat(timespec='seconds')
def load(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def environment(out):
    return {**os.environ,'CUDA_VISIBLE_DEVICES':'','PSP_CATALOG':str(out/'catalog.yaml'),
        'PYTHONUNBUFFERED':'1','MPLCONFIGDIR':str(out/'matplotlib'),'TF_CPP_MIN_LOG_LEVEL':'3',
        **{name:'1' for name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS',
            'TF_NUM_INTRAOP_THREADS','TF_NUM_INTEROP_THREADS')}}


def render(out,status):
    manifest=load(out/'manifest.json')
    lines=['<!doctype html><html lang="de"><meta charset="utf-8"><meta http-equiv="refresh" content="30">',
        '<title>Laurens-1 · Conformance und Durchlaufzeit</title>',
        '<style>body{font:16px/1.6 system-ui;max-width:1150px;margin:32px auto;padding:0 24px}'
        'table{border-collapse:collapse;width:100%}td,th{padding:9px;border-bottom:1px solid #ccc;text-align:right}'
        'td:first-child,th:first-child{text-align:left}</style>',
        '<h1>Laurens-1: gemeinsame Conformance-/Zeit-Policy</h1>',
        f'<p>Status: <b>{html.escape(status["status"])}</b>; Phase: {html.escape(status["phase"])}. '
        f'Stand: {html.escape(status["updated"])}.</p>',
        '<p>Eingriff nur bei mindestens +2 Prozentpunkten Conformance und 0,5 Tagen Zeitersparnis '
        'gegenüber der Bank, jeweils nach Abzug einer gepaarten Maskengruppen-Monte-Carlo-SE. '
        'Danach geringste mittlere Restzeit; bei höchstens 0,05 Tagen Unterschied höhere Conformance.</p>',
        f'<p>Laurens-1 Epoche 12, gemeinsamer Decoder; K={manifest["K"]}, J={manifest["J"]}. '
        f'{len(manifest["seeds"])} Seeds × {manifest["online_cases"]} bewertete Fälle, '
        f'je {manifest["warmup"]} Einlauf- und {manifest["cooldown"]} Auslauffälle. '
        f'Bis zu {manifest["parallel_runs"]} Online-Läufe parallel, je {manifest["workers"]} Sampling-Prozesse.</p>',
        '<p>Kalibrierung und bisherige Unsicherheitsvalidierung bleiben für das unveränderte Sampling gültig. '
        'Die neue Policy wird damit nicht als wirksam validiert. Ein Seed wiederholt den bisherigen '
        'Vergleich; vier weitere sind neue Evaluationsreplikate. Explorativer Vergleich.</p>',
        '<table><tr><th>Seed</th><th>Status/Entscheidungen</th><th>Bank Tage</th><th>Policy Tage</th>'
        '<th>Bank konform %</th><th>Policy konform %</th><th>Beide besser</th></tr>']
    for seed in manifest['seeds']:
        folder=out/f'seed_{seed}'
        summary=folder/'summary.json'
        if summary.exists():
            row=load(summary)
            both=row['mean_gain_days']>0 and row['conformance_change_percentage_points']>0
            lines.append(f'<tr><td>{seed}</td><td>fertig</td><td>{row["bank"]["mean_cycle_days"]:.3f}</td>'
                f'<td>{row["policy"]["mean_cycle_days"]:.3f}</td><td>{row["bank"]["conformant_pct"]:.1f}</td>'
                f'<td>{row["policy"]["conformant_pct"]:.1f}</td><td>{"ja" if both else "nein"}</td></tr>')
        else:
            progress=folder/'online/progress.json'
            label=f'{load(progress)["counters"].get("evaluated_decisions",0)} Entscheidungen' if progress.exists() else 'ausstehend'
            lines.append(f'<tr><td>{seed}</td><td>{label}</td><td colspan="5"></td></tr>')
    lines.append('</table>')
    if (out/'summary.json').exists():
        summary=load(out/'summary.json')
        lines.append(f'<p>Abgeschlossen: {summary["completed_seeds"]}/{len(manifest["seeds"])} Seeds. '
            f'Mittlerer Zeitvorteil: {summary["mean_gain_days"]:.3f} Tage; '
            f'Conformance-Veränderung: {summary["mean_conformance_gain_pp"]:+.3f} Prozentpunkte.</p>')
    if status.get('error'):lines.append('<p>'+html.escape(status['error'])+'</p>')
    lines.append('<p><a href="status.json">Status</a> · <a href="manifest.json">Versuchsaufbau</a> · '
        '<a href="replay_summary.json">Prüfung gespeicherter Ziehungen</a> · <a href="summary.json">Seedvergleich</a></p>'
        '<p>Die MC-Marge betrifft die numerische Schätzung unter dem Modell. '
        'Die Suffixe folgen nach dem ersten Eingriff der gelernten RCT-Fortsetzung. '
        'Reale gemeinsame Verbesserungen werden erst im Simulatorvergleich gemessen.</p></html>')
    (out/'auswertung.html').write_text('\n'.join(lines))


def status(out,phase,state='running',**values):
    value={'status':state,'phase':phase,'updated':now(),'pid':os.getpid(),**values}
    write(out/'status.json',value)
    render(out,value)
    print('STATUS',json.dumps(value),flush=True)


def prepare(base,out):
    from .calibration import CalibrationReference
    from .sampler import Laurens1Sampler
    if load(base/'status.json')['status']!='complete':raise ValueError('Abgeschlossener Referenzlauf erforderlich')
    old=load(base/'manifest.json')
    if old['epoch']!=12 or (old['K'],old['J'])!=(10,30):raise ValueError('Laurens-1 Epoche 12, K10/J30 erwartet')
    out.mkdir(parents=True,exist_ok=False)
    for name in ('catalog.yaml','effekte_v5.yaml','reference.json','reference_counts.json','roles.json','validation_metrics.json'):
        shutil.copyfile(base/name,out/name)
    shutil.copytree(base/'checkpoint',out/'checkpoint')
    snap=load(out/'checkpoint/snapshot.json')
    assert snap['epoch']==12
    for name in ('model.pkl','last.pt'):
        if sha(out/'checkpoint'/name)!=snap['sha256'][name]:raise ValueError('Checkpoint-Fingerabdruck stimmt nicht')
    config=DecisionConfig.joint()
    reference=CalibrationReference.load(out/'reference.json')
    excluded={reference.provenance['simulation_seed'],reference.provenance['simulation_validation_seed']}
    excluded.update(part['seed'] for part in load(ROOT/'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/rct.json')['runs'])
    if set(SEEDS)&excluded:raise ValueError('Evaluationsseed gehört zu Training/Kalibrierung/Validierung')
    os.environ.update(environment(out))
    with Laurens1Sampler(out/'checkpoint',ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn',
            catalog=out/'catalog.yaml',K=10,J=30,workers=1,draw_splits=5,horizon=512,seed=SEEDS[0],
            decoder_masks=reference.design.get('decoder_masks','per_suffix')) as sampler:
        sampler.design.update(simulation_effects_sha256=sha(out/'effekte_v5.yaml'),
            population_window={'warmup':old['warmup'],'cooldown':old['cooldown']})
        reference.assert_design(sampler.design)
    sources=list(PACKAGE.glob('*.py'))+list((PACKAGE/'tests').glob('*.py'))+[
        ROOT/'prescriptive/estimators/psp_model.py',ROOT/'prescriptive/estimators/grouped_dropout.py',
        ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        ROOT/'process-simulation-engine/kuenstliche_effekte/__init__.py']
    for source in sources:
        target=out/'source_snapshot'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
    manifest={'created':now(),'name':'Laurens-1 · gemeinsame Conformance-/Zeit-Policy',
        'model':'Laurens-1','epoch':12,'checkpoint':str(out/'checkpoint'),
        'base_run':str(base),'reuse_reference_from':str(base),'reference_sha256':sha(out/'reference.json'),
        'K':10,'J':30,'horizon':512,'draw_splits':5,'workers':7,'parallel_runs':2,
        'seeds':list(SEEDS),'online_cases':200,'warmup':old['warmup'],'cooldown':old['cooldown'],
        'decision_config':asdict(config),'training':False,'exploratory':True,
        'comparison':'one repeated evaluation seed plus four new paired seeds; no claim of untouched final test',
        'margin':'one paired mask-group MC standard error, not a calibrated confidence interval for true policy effects',
        'future_continuation':'learned RCT suffix distribution; repeated future policy actions are not rolled out by predictor',
        'source_sha256':{str(path.relative_to(ROOT)):sha(path) for path in sources}}
    for seed in SEEDS:
        folder=out/f'seed_{seed}'
        folder.mkdir()
        if seed==old['online_seed']:
            shutil.copytree(base/'bank',folder/'bank')
    write(out/'manifest.json',manifest)
    status(out,'prepared',state='prepared')
    return manifest


def replay(out,manifest):
    """Nur Auswahl auf alten Präfixen; daraus keine neuen Fall-Outcomes ableiten."""
    import numpy as np
    from . import CalibrationReference,VariantDraws
    base=Path(manifest['base_run'])
    reference=CalibrationReference.load(out/'reference.json')
    config=DecisionConfig(**manifest['decision_config'])
    all_results={}
    for name in ('validation','previous_online'):
        if name=='validation':
            source=load(Path(load(base/'manifest.json')['reuse_reference_from'])/'validation/collected.json')
            folder=Path(load(base/'manifest.json')['reuse_reference_from'])/'validation'
            metadata={row['raw_index']:row for row in source['records']}
            indices=source['raw_index']
            array_path=folder/source['raw_file']
        else:
            folder=base/'online/audit'
            rows=load(folder/'decisions.json')
            metadata={row['raw_index']:row for row in rows if 'raw_index' in row}
            indices=load(folder/'draw_index.json')
            array_path=folder/'draws.npz'
        grouped=defaultdict(list)
        for item in indices:grouped[item['raw_index']].append(item)
        counters,reasons=Counter(),Counter()
        records=[]
        with np.load(array_path) as arrays:
            for index,entries in grouped.items():
                row=metadata[index]
                variants={entry['variant']:VariantDraws(arrays[entry['array_prefix']+'_C'],
                    arrays[entry['array_prefix']+'_T']) for entry in entries}
                result=decide(row['point'],variants,reference,config)
                counters['decisions']+=1
                counters['selected']+=int(result['selected'] is not None)
                for values in result['rejected'].values():reasons.update(values)
                if name=='previous_online':
                    old=decide(row['point'],variants,reference,DecisionConfig())
                    for field in ('selected','reason','metric'):
                        if old[field]!=row[field]:raise ValueError(f'Legacy-Replay weicht ab: {index}/{field}')
                    counters['legacy_exactly_reproduced']+=1
                    counters['previous_selected']+=int(row['selected'] is not None)
                if result['selected'] is not None:
                    assert result['lower_mc_gain_conformance']+1e-12>=config.min_conformance_gain
                    assert result['lower_mc_gain_days']+1e-12>=config.delta_days
                records.append({'raw_index':index,'case':row['case'],**result})
        write(out/f'replay_{name}.json',records)
        all_results[name]={'counters':dict(counters),'rejected_options_by_reason':dict(reasons)}
    all_results['interpretation']='Decision replay on existing prefixes only. No counterfactual case outcomes; no estimate of real policy improvement; no threshold tuning.'
    write(out/'replay_summary.json',all_results)
    print('REPLAY',json.dumps(all_results),flush=True)


def command(out,manifest,seed,arm):
    result=[sys.executable,'-u','-m','prescriptive.policies.uncertainty_policy.run',
        '--mode',arm,'--n-cases',str(manifest['online_cases']),'--seed',str(seed),
        '--namespace',f'v5_joint_{arm}_seed{seed}','--warmup',str(manifest['warmup']),
        '--cooldown',str(manifest['cooldown']),'--checkpoint',manifest['checkpoint'],
        '--catalog',str(out/'catalog.yaml'),'--effects',str(out/'effekte_v5.yaml'),
        '--K',str(manifest['K']),'--J',str(manifest['J']),'--horizon',str(manifest['horizon']),
        '--workers',str(manifest['workers']),'--draw-splits',str(manifest['draw_splits']),
        '--out',str(out/f'seed_{seed}'/arm)]
    if arm=='online':
        cfg=manifest['decision_config']
        result+=['--reference',str(out/'reference.json'),'--objective','joint']
        for key in ('delta_days','min_conformance_gain','conformance_quantile','max_p_conform_drop',
                'contrast_mc_se_multiplier','time_tie_days'):
            result+=['--'+key.replace('_','-'),str(cfg[key])]
    return result


def compare_seed(out,seed):
    import pandas as pd
    from .evaluation import compare
    folder=out/f'seed_{seed}'
    result,paired=compare(pd.read_csv(folder/'bank/cases.csv'),pd.read_csv(folder/'online/cases.csv'))
    result.update(seed=seed,completed=now(),epoch=12,
        policy_counters=load(folder/'online/result.json')['counters'])
    paired.to_csv(folder/'paired_cases.csv',index=False)
    write(folder/'summary.json',result)


def aggregate(out,manifest):
    import numpy as np
    rows=[load(out/f'seed_{seed}/summary.json') for seed in manifest['seeds']
        if (out/f'seed_{seed}/summary.json').exists()]
    if not rows:return
    time_gains=np.array([row['mean_gain_days'] for row in rows])
    con_gains=np.array([row['conformance_change_percentage_points'] for row in rows])
    write(out/'summary.json',{'completed_seeds':len(rows),'planned_seeds':len(manifest['seeds']),
        'cases_per_seed':manifest['online_cases'],'mean_gain_days':float(time_gains.mean()),
        'mean_conformance_gain_pp':float(con_gains.mean()),
        'between_seed_se_gain_days':float(time_gains.std(ddof=1)/np.sqrt(len(rows))) if len(rows)>1 else None,
        'between_seed_se_conformance_pp':float(con_gains.std(ddof=1)/np.sqrt(len(rows))) if len(rows)>1 else None,
        'seeds_with_both_improved':sum(bool(t>0 and c>0) for t,c in zip(time_gains,con_gains)),
        'seeds':rows,'updated':now(),
        'interpretation':'Equal-size paired simulator replications. Standard errors across simulator seeds, not across resource-sharing cases; exploratory.'})


def run(out,manifest):
    if load(out/'status.json')['status']!='prepared':raise ValueError('Vorbereiteter, noch nicht gestarteter Lauf erwartet')
    running={}
    try:
        status(out,'replay')
        replay(out,manifest)
        # Zuerst eine echte Online-Replikation starten; weitere Replikate teilen
        # das CPU-Budget. Jeder Simulator besitzt seine eigene Ressourcenwelt.
        pending=list(manifest['seeds'])
        completed=[]
        while pending or running:
            while pending and len(running)<manifest['parallel_runs']:
                seed=pending.pop(0)
                if not (out/f'seed_{seed}/bank/result.json').exists():
                    status(out,'bank',seed=seed,active_online_seeds=list(running))
                    with (out/f'seed_{seed}/bank.log').open('w') as log:
                        subprocess.run(command(out,manifest,seed,'bank'),cwd=ROOT,env=environment(out),
                            stdout=log,stderr=subprocess.STDOUT,check=True)
                log=(out/f'seed_{seed}/online.log').open('w')
                child=subprocess.Popen(command(out,manifest,seed,'online'),cwd=ROOT,env=environment(out),
                    stdout=log,stderr=subprocess.STDOUT)
                running[seed]=(child,log)
                status(out,'online',active_online_seeds=list(running),completed_seeds=completed,
                    child_pids={str(s):item[0].pid for s,item in running.items()})
            for seed,(child,log) in list(running.items()):
                code=child.poll()
                if code is None:continue
                log.close()
                del running[seed]
                if code:raise RuntimeError(f'Online-Seed {seed} exit={code}; siehe seed_{seed}/online.log')
                compare_seed(out,seed)
                completed.append(seed)
                aggregate(out,manifest)
                status(out,'online',active_online_seeds=list(running),completed_seeds=completed)
            if running:
                time.sleep(10)
                render(out,load(out/'status.json'))
        for path,digest in manifest['source_sha256'].items():
            if sha(ROOT/path)!=digest:raise ValueError(f'Quelltext während des Laufs verändert: {path}')
        status(out,'complete',state='complete',completed_seeds=completed)
    except BaseException as error:
        for child,log in running.values():
            child.terminate()
            log.close()
        status(out,'failed',state='failed',error=repr(error))
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-run',type=Path,default=DEFAULT_BASE)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--prepare-only',action='store_true')
    parser.add_argument('--prepared',action='store_true')
    parser.add_argument('--replay-only',action='store_true')
    args=parser.parse_args()
    out=args.out.resolve()
    manifest=load(out/'manifest.json') if args.prepared else prepare(args.base_run.resolve(),out)
    if args.prepare_only:return
    if args.replay_only:replay(out,manifest)
    else:run(out,manifest)


if __name__=='__main__':main()
