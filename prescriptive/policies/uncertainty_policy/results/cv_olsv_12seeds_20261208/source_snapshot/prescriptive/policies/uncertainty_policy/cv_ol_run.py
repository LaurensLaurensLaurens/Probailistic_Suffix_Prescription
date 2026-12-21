"""Ein Arm der CV/ERM-Policy mit dem Option-Learner olsv (8 Netze) im normalen BPIC17-Simulator (2026-12-08).

Kopie von cv_real_run.py (cv_zztf1); einziger Unterschied: --mode online nutzt OptionLearnerCVSampler
(cv_option_learner.py, --checkpoint = schlanke olsv-Hülle) statt EncoderCVSampler. Policy, Schwellen und Ausgabe unverändert.

Aufbau wie „Aufbau F“ (modellvergleich_20261116/f_zwoelf_seeds.py): Katalog d_oe_zustand_20261115 (zufällige
Mitarbeiterzuteilung), 700 Fälle Einlauf, 200 bewertete Fälle, 1.300 Auslauf, keine künstlichen Effekte. Die Policy
wird nur an den vier Kontrollflusspunkten gefragt (Mitarbeiterpunkte: Bank), angebot_nachlegen nur beim ersten Besuch.
--mode bank: reiner Banklauf (Vergleichsarm, gleiche Saat); --mode online: CVPolicy mit OptionLearnerCVSampler.
Ausgabe wie run.py (events.pkl, cases.csv, choices.pkl, audit/, result.json, run.json), damit cv_auto_20261208/diagnose.py passt.
Aufruf: process-simulation-engine/.venv/bin/python -m prescriptive.policies.uncertainty_policy.cv_ol_run ...
"""
import argparse
from dataclasses import asdict
from datetime import datetime
import json
import os
from pathlib import Path
import time
from zoneinfo import ZoneInfo


ROOT=Path(__file__).resolve().parents[3]
CATALOG=ROOT/'prescriptive/policies/ev_policy_event_costs/results/d_oe_zustand_20261115/catalog.yaml'
CONTROL_POINTS={'angebot_nachlegen','annehmen_bei_konzept','annehmen_nach_vervollstaendigung','handle_leads'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('online','bank'),required=True)
    p.add_argument('--n-cases',type=int,default=200)
    p.add_argument('--seed',type=int,required=True)
    p.add_argument('--namespace',required=True)
    p.add_argument('--warmup',type=int,default=700)
    p.add_argument('--cooldown',type=int,default=1300)
    p.add_argument('--checkpoint',type=Path)
    p.add_argument('--catalog',type=Path,default=CATALOG)
    p.add_argument('--process-model',type=Path,default=ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
    p.add_argument('--cv-reference',type=Path)
    p.add_argument('--K',type=int,default=10);p.add_argument('--J',type=int,default=30)
    p.add_argument('--workers',type=int,default=14);p.add_argument('--draw-splits',type=int,default=7)
    p.add_argument('--horizon',type=int,default=100)
    p.add_argument('--epi-threshold',type=float);p.add_argument('--alea-threshold',type=float)
    p.add_argument('--conformance-limit',type=float);p.add_argument('--gamma',type=float)
    p.add_argument('--epi-estimator',choices=('corrected','raw'))
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    for key in ('checkpoint','catalog','process_model','cv_reference','out'):  # add_paths wechselt den Arbeitsordner
        if getattr(args,key) is not None:setattr(args,key,getattr(args,key).resolve())
    if args.mode=='online' and (args.checkpoint is None or args.cv_reference is None):
        p.error('online braucht --checkpoint und --cv-reference')
    if args.out.exists():p.error('Ausgabe existiert bereits')
    args.out.mkdir(parents=True)
    os.environ.update(PSP_CATALOG=str(args.catalog.resolve()),CUDA_VISIBLE_DEVICES='',
        OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3',
        TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',MPLCONFIGDIR=str(args.out/'matplotlib'))
    from prescriptive.helpers.datasets import add_paths,load_dataset
    add_paths()
    import interventions
    if Path(interventions.CANDIDATES_FILE).resolve()!=args.catalog.resolve():raise ValueError('Katalog nicht aktiv')
    from preprocessing import preprocess
    import simulation.case_engine_lifecycle_aware as engine_module
    from simulation.dataset_simulator import Simulator,is_trained,model_folder
    from .run import ProgressPolicy,write
    if not is_trained(model_folder('bpic17')):raise ValueError('Vortrainiertes Simulatormodell fehlt')
    # Engine des Laufs festhalten (abgeschnittene Fälle); ändert den Verlauf nicht
    built={}
    original=engine_module.build_engine
    def build_engine(*a,**k):
        built['engine']=original(*a,**k)
        return built['engine']
    engine_module.build_engine=build_engine
    started=time.perf_counter()
    manifest={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()}
    manifest.update(started=datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),status='running',training=False,
        simulator='bpic17 (plain, no artificial effects), catalog Aufbau F (random allocation)',
        baseline='normal bank distribution at current intervention point')
    write(args.out/'run.json',manifest)
    sampler=policy=None
    if args.mode=='online':
        from .cv_option_learner import OptionLearnerCVSampler
        from .cv_policy import CVConfig,CVPolicy
        sampler=OptionLearnerCVSampler(args.checkpoint,args.process_model,args.cv_reference,catalog=args.catalog,K=args.K,J=args.J,
            workers=args.workers,draw_splits=args.draw_splits,horizon=args.horizon,seed=args.seed)
        sampler.design['population_window']={'warmup':args.warmup,'cooldown':args.cooldown}
        values=json.loads(args.cv_reference.read_text())
        overrides={key:getattr(args,key) for key in ('epi_threshold','alea_threshold','conformance_limit','gamma',
            'epi_estimator') if getattr(args,key) is not None}
        config=CVConfig(time_scale_days=values['time_scale_days'],**overrides)
        manifest['decision_config']=asdict(config)
        write(args.out/'run.json',manifest)
        policy=CVPolicy(sampler,config)
    try:
        raw,_,_=load_dataset('bpic17')
        simulator=Simulator('bpic17',preprocess('bpic17',raw,verbose=False))
        del raw
        control={point.name for point in simulator.points if point.kind=='control_flow'}
        if control!=CONTROL_POINTS:raise ValueError(f'Unerwartete Kontrollflusspunkte: {sorted(control)}')
        if sampler is not None and not all(sampler.knows(point) for point in simulator.points if point.kind=='control_flow'):
            raise ValueError('Option-Learner kennt nicht alle Kontrollflusspunkte/Optionen')
        def observe(timestamp,engine):
            write(args.out/'simulation_progress.json',{'updated':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),
                'elapsed_seconds':time.perf_counter()-started,'events':len(engine.events),
                'active_cases':len(engine.cases),'simulated_time':float(timestamp)})
        print('START',json.dumps(manifest,ensure_ascii=False),flush=True)
        events,choices=simulator.run(args.warmup+args.n_cases+args.cooldown,
            policy=ProgressPolicy(policy,args.out) if policy is not None else None,
            window=(args.warmup,args.warmup+args.n_cases),seed=args.seed,observer=observe,observe_hours=24*7)
        numbers=events['case:concept:name'].astype(str).str.rsplit('_',n=1).str[-1].astype(int)
        events=events[numbers.ge(args.warmup)&numbers.lt(args.warmup+args.n_cases)].copy()
        if events['case:concept:name'].nunique()!=args.n_cases:raise ValueError('Bewertete Fallzahl stimmt nicht')
        from .evaluation import case_metrics,summarize_cases
        truncated=set(map(str,built['engine'].truncated_cases))
        cases=case_metrics(events,truncated,args.process_model)
        rename=lambda case:args.namespace+'/'+str(case)
        events['case:concept:name']=events['case:concept:name'].map(rename)
        events.to_pickle(args.out/'events.pkl')
        cases['case']=cases['case'].map(rename)
        cases.to_csv(args.out/'cases.csv',index=False)
        if 'case' in choices:choices['case']=choices['case'].map(rename)
        choices.to_pickle(args.out/'choices.pkl')
        (args.out/'cases.json').write_text(json.dumps(sorted(events['case:concept:name'].unique().tolist())))
        result={**summarize_cases(cases),'mode':args.mode,'seed':args.seed,'all_truncated_cases':len(truncated),
            'elapsed_seconds':time.perf_counter()-started,'counters':dict(policy.counters) if policy is not None else {},
            'baseline':'bank'}
        if policy is not None:
            from .cv_policy import rates
            for row in policy.audit:row['case']=rename(row['case'])
            policy.save_audit(args.out/'audit')
            result['cv_rates']=rates(policy.counters)
        write(args.out/'result.json',result)
        manifest.update(status='complete',elapsed_seconds=time.perf_counter()-started,
            design=sampler.design if sampler is not None else None,
            counters=dict(policy.counters) if policy is not None else {},
            interpretation='Code execution is not evidence that uncertainty estimates or policy benefits are calibrated.')
        write(args.out/'run.json',manifest)
        print('COMPLETE',json.dumps(result,ensure_ascii=False),flush=True)
    finally:
        if sampler is not None:sampler.close()
    print(args.out)


if __name__=='__main__':main()
