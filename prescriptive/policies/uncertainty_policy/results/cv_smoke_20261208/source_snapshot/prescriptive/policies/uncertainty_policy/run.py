"""Kalibrierungsfälle sammeln, die kalibrierte Laurens-1-Policy oder einen Vergleichsarm ausführen.

Alle Modi lassen die Modellgewichte unverändert. 'collect' greift nie ein.
Vergleichsarm/Rückfall (--baseline): 'random' (seit 2026-12-07 Standard; gleichverteilt
je Fall, Punkt und Besuch, Saat = Simulatorseed) oder 'bank' (Läufe bis 2026-12-07).
Modus 'random' = reiner Zufallsarm, 'bank' = reiner Banklauf.
--policy cv (2026-12-08): CV/ERM-Policy (cv_policy.py) mit festen Schwellen statt Kalibrierung; nur
Modus online, Vergleichsarm/Rückfall Bank, Ziehungen über CVSampler (eine Decoder-Maske je Entscheidung,
Horizont 100, gekürzte Suffixe bewertet, Abweichungszahl, Zeitdeckel je Event-Typ aus --cv-reference).
Fall-IDs erhalten beim Speichern einen Datensatz-Namensraum; Simulator und
Zufallsziehungen verwenden während des Laufs ihre ursprünglichen Kennungen.
"""
import argparse
from contextlib import nullcontext
from dataclasses import asdict
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import time
from zoneinfo import ZoneInfo


ROOT=Path(__file__).resolve().parents[3]
PARALLEL=ROOT/'prescriptive/scripts/results_100k/laurens_1_parallel_20261205'


def write(path,value):
    temporary=path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False))
    os.replace(temporary,path)


class ProgressPolicy:
    """Nur Status schreiben; Entscheidung und Simulator-Zufallsstrom delegieren."""
    def __init__(self,policy,out):
        self.policy,self.out=policy,out
        self.started=time.perf_counter()

    def __getattr__(self,name):return getattr(self.policy,name)

    def choose(self,point,case,options,timestamp,engine):
        before=self.policy.counters['evaluated_decisions']
        started=time.perf_counter()
        choice=self.policy.choose(point,case,options,timestamp,engine)
        if self.policy.counters['evaluated_decisions']!=before:
            value={'updated':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),
                'counters':dict(self.policy.counters),'last_case':str(case.case_id),'last_point':point.name,
                'distinct_cases_seen':len({case_id for case_id,_ in self.policy.visits}),
                'elapsed_seconds':time.perf_counter()-self.started,
                'last_decision_seconds':time.perf_counter()-started}
            write(self.out/'progress.json',value)
            with (self.out/'progress.jsonl').open('a') as f:f.write(json.dumps(value)+'\n')
            if self.policy.counters['evaluated_decisions']%10==0:
                print('PROGRESS',json.dumps(value),flush=True)
        return choice


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('collect','online','bank','random'),required=True)
    p.add_argument('--n-cases',type=int,required=True)
    p.add_argument('--seed',type=int,required=True)
    p.add_argument('--namespace',required=True,help='Eindeutiger Datensatzname, einschließlich Simulatorseed')
    p.add_argument('--warmup',type=int,default=0)
    p.add_argument('--cooldown',type=int,default=0)
    p.add_argument('--checkpoint',type=Path,default=PARALLEL/'checkpoint_inference')
    p.add_argument('--catalog',type=Path,default=PARALLEL/'catalog.yaml')
    p.add_argument('--effects',type=Path,default=PARALLEL/'effekte_v5.yaml')
    p.add_argument('--process-model',type=Path,default=ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
    p.add_argument('--K',type=int,default=10);p.add_argument('--J',type=int,default=30)
    p.add_argument('--workers',type=int,default=15);p.add_argument('--draw-splits',type=int,default=5)
    p.add_argument('--horizon',type=int,help='Höchste Suffixlänge; Standard 512, mit --policy cv 100')
    p.add_argument('--decoder-masks',choices=('per_position','per_suffix','shared'),
        help="Decoder-Masken je Suffix-Position (Standard seit 2026-12-07) oder eine je Suffix (alte Läufe); "
             "mit --reference standardmäßig wie in der Referenz")
    p.add_argument('--reference',type=Path)
    p.add_argument('--baseline',dest='baseline_mode',choices=('random','bank'),
        help='Vergleichsarm und Rückfall ohne Eingriff; mit --reference standardmäßig wie in der Referenz, sonst random')
    p.add_argument('--objective',choices=('time','joint'),default='time')
    p.add_argument('--delta-days',type=float)
    p.add_argument('--conformance-quantile',type=float,default=.8,
        help='Untergrenze als Quantil der gepoolten Conformance-Referenz je Prozesspunkt')
    p.add_argument('--min-p-conform',type=float)
    p.add_argument('--max-p-conform-drop',type=float)
    p.add_argument('--contrast-mc-se-multiplier',type=float)
    p.add_argument('--min-conformance-gain',type=float,
        help='Minimaler Conformance-Vorteil zur Bank, als Anteil; 0.02 = 2 Prozentpunkte (joint)')
    p.add_argument('--time-tie-days',type=float,
        help='Bei Zeitabständen bis zu diesem Wert gewinnt höhere Conformance (joint)')
    p.add_argument('--policy',choices=('calibrated','cv'),default='calibrated',
        help='calibrated: Quantilschwellen aus der Kalibrierung (bisher); cv: CV/ERM-Policy mit festen Schwellen')
    p.add_argument('--cv-reference',type=Path,help='JSON mit time_scale_days und Abstandsdeckeln (cv_policy.training_reference)')
    p.add_argument('--epi-threshold',type=float);p.add_argument('--alea-threshold',type=float)
    p.add_argument('--conformance-limit',type=float);p.add_argument('--gamma',type=float)
    p.add_argument('--epi-estimator',choices=('corrected','raw'))
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    if args.n_cases<1:p.error('Positive Fallzahl erwartet')
    if min(args.warmup,args.cooldown)<0:p.error('Einlauf und Auslauf müssen nichtnegativ sein')
    if args.policy=='cv':
        if args.mode not in ('online','bank'):p.error('--policy cv gibt es nur online (Vergleichsarm: --mode bank)')
        if args.mode=='online' and args.cv_reference is None:p.error('--policy cv braucht --cv-reference')
        if args.baseline_mode not in (None,'bank'):p.error('--policy cv vergleicht gegen die Bank')
        args.baseline_mode='bank'
    elif args.mode=='online' and args.reference is None:p.error('--reference ist im Online-Modus erforderlich')
    if args.out.exists():p.error('Ausgabe existiert bereits')
    if args.policy=='cv':args.decoder_masks='shared'
    if args.horizon is None:args.horizon=100 if args.policy=='cv' else 512
    if args.decoder_masks is None:
        args.decoder_masks=(json.loads(args.reference.read_text())['design'].get('decoder_masks','per_suffix')
            if args.reference is not None else 'per_position')
    from .baseline import RANDOM_BASELINE_DESIGN
    if args.baseline_mode is None:
        args.baseline_mode=(('random' if json.loads(args.reference.read_text())['design'].get('baseline')==RANDOM_BASELINE_DESIGN
            else 'bank') if args.reference is not None else 'random')
    if args.mode in ('bank','random') and args.baseline_mode!=args.mode:
        p.error(f'Modus {args.mode} verlangt --baseline {args.mode}')
    args.out.mkdir(parents=True)
    os.environ.update(PSP_CATALOG=str(args.catalog.resolve()),CUDA_VISIBLE_DEVICES='',
        OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3',
        TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1',
        MPLCONFIGDIR=str(args.out/'matplotlib'))
    from prescriptive.helpers.datasets import add_paths,load_dataset
    add_paths()
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator,is_trained,model_folder
    import kuenstliche_effekte as ke
    from . import Laurens1Sampler,CalibrationCollector,CalibrationReference,DecisionConfig,UncertaintyPolicy
    from .policy import RandomPolicy
    if not is_trained(model_folder('bpic17')):
        raise ValueError('Vortrainiertes Simulatormodell fehlt; dieser Policy-Lauf startet kein Training')
    started=time.perf_counter()
    manifest={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()}
    manifest.update(started=datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),status='running',
        training=False,baseline=(RANDOM_BASELINE_DESIGN if args.baseline_mode=='random'
            else 'normal bank distribution at current intervention point'),
        continuation='learned RCT suffix distribution; future policy decisions are not simulated by the predictor')
    write(args.out/'run.json',manifest)
    if args.policy=='cv' and args.mode=='online':
        from .cv_sampler import CVSampler
        context=CVSampler(args.checkpoint,args.process_model,args.cv_reference,catalog=args.catalog,K=args.K,J=args.J,
            workers=args.workers,draw_splits=args.draw_splits,horizon=args.horizon,seed=args.seed)
    else:
        context=(Laurens1Sampler(args.checkpoint,args.process_model,catalog=args.catalog,
            K=args.K,J=args.J,workers=args.workers,draw_splits=args.draw_splits,
            horizon=args.horizon,seed=args.seed,decoder_masks=args.decoder_masks) if args.mode in ('collect','online') else nullcontext(None))
    with context as sampler:
        if sampler is not None:
            sampler.design['simulation_effects_sha256']=hashlib.sha256(args.effects.read_bytes()).hexdigest()
            sampler.design['population_window']={'warmup':args.warmup,'cooldown':args.cooldown}
            if args.baseline_mode=='random':sampler.design['baseline']=RANDOM_BASELINE_DESIGN
        baseline={'baseline':args.baseline_mode,'random_seed':args.seed}
        if args.mode=='collect':
            policy=CalibrationCollector(sampler,**baseline)
        elif args.mode=='online' and args.policy=='cv':
            from .cv_policy import CVConfig,CVPolicy
            values=json.loads(args.cv_reference.read_text())
            overrides={key:getattr(args,key) for key in ('epi_threshold','alea_threshold','conformance_limit','gamma',
                'epi_estimator') if getattr(args,key) is not None}
            config=CVConfig(time_scale_days=values['time_scale_days'],**overrides)
            manifest['decision_config']=asdict(config)
            write(args.out/'run.json',manifest)
            policy=CVPolicy(sampler,config)
        elif args.mode=='online':
            reference=CalibrationReference.load(args.reference)
            used=reference.provenance['calibration_cases']+reference.provenance.get('policy_validation_cases',[])
            if any(case.startswith(args.namespace+'/') for case in used):
                raise ValueError('Online-Evaluation braucht einen neuen Fall-Namensraum und unabhängige Simulatorseeds')
            if reference.provenance.get('simulation_seed')==args.seed:
                raise ValueError('Simulatorseed wurde bereits für Kalibrierung/Validierung verwendet')
            overrides={key:getattr(args,key) for key in ('delta_days','min_p_conform',
                'max_p_conform_drop','contrast_mc_se_multiplier','min_conformance_gain','time_tie_days')
                if getattr(args,key) is not None}
            overrides['conformance_quantile']=args.conformance_quantile
            config=DecisionConfig.joint(**overrides) if args.objective=='joint' else DecisionConfig(**overrides)
            manifest['decision_config']=asdict(config)
            write(args.out/'run.json',manifest)
            policy=UncertaintyPolicy(sampler,reference,config=config,**baseline)
        elif args.mode=='random':policy=RandomPolicy(args.seed)
        else:policy=None
        raw,_,_=load_dataset('bpic17')
        simulator=Simulator('bpic17',preprocess('bpic17',raw,verbose=False))
        del raw
        if len(simulator.points)!=5 or any(point.kind!='control_flow' for point in simulator.points):
            raise ValueError('Laurens-1 erwartet die fünf Prozesspunkte ohne Mitarbeiterinterventionen')
        ke.aktivieren(ke.laden(args.effects))
        def observe(timestamp,engine):
            write(args.out/'simulation_progress.json',{
                'updated':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),
                'elapsed_seconds':time.perf_counter()-started,'events':len(engine.events),
                'active_cases':len(engine.cases),'simulated_time':float(timestamp)})
        print('START',json.dumps(manifest,ensure_ascii=False),flush=True)
        events,choices=simulator.run(args.warmup+args.n_cases+args.cooldown,
            policy=ProgressPolicy(policy,args.out) if policy is not None else None,
            window=(args.warmup,args.warmup+args.n_cases),seed=args.seed,
            observer=observe,observe_hours=24*7)
        numbers=events['case:concept:name'].astype(str).str.rsplit('_',n=1).str[-1].astype(int)
        events=events[numbers.ge(args.warmup)&numbers.lt(args.warmup+args.n_cases)].copy()
        if events['case:concept:name'].nunique()!=args.n_cases:raise ValueError('Bewertete Fallzahl stimmt nicht')
        from .evaluation import case_metrics
        truncated=set(map(str,ke.LETZTE_ENGINE.truncated_cases))
        cases=case_metrics(events,truncated,args.process_model)
        # Nur gespeicherte Identitäten ändern, nicht den Simulator-Zufallsstrom.
        rename=lambda case:args.namespace+'/'+str(case)
        events['case:concept:name']=events['case:concept:name'].map(rename)
        events.to_pickle(args.out/'events.pkl')
        cases['case']=cases['case'].map(rename)
        cases.to_csv(args.out/'cases.csv',index=False)
        if 'case' in choices:choices['case']=choices['case'].map(rename)
        choices.to_pickle(args.out/'choices.pkl')
        (args.out/'cases.json').write_text(json.dumps(sorted(events['case:concept:name'].unique().tolist())))
        if args.mode=='collect':
            policy._engine=ke.LETZTE_ENGINE
            policy.save(args.out/'collected.json')
            source=json.loads((args.out/'collected.json').read_text())
            for row in source['records']+source['failures']:row['case']=rename(row['case'])
            source['truncated_cases']=[rename(case) for case in source['truncated_cases']]
            source['simulation_namespace'],source['simulation_seed']=args.namespace,args.seed
            (args.out/'collected.json').write_text(json.dumps(source,ensure_ascii=False,indent=2,allow_nan=False))
        elif args.mode=='online':
            for row in policy.audit:row['case']=rename(row['case'])
            policy.save_audit(args.out/'audit')
        from .evaluation import summarize_cases
        result={**summarize_cases(cases),'mode':args.mode,'seed':args.seed,
            'all_truncated_cases':len(truncated),'elapsed_seconds':time.perf_counter()-started,
            'counters':dict(policy.counters) if policy is not None else {},'baseline':args.baseline_mode,
            **({'random_choices':dict(policy.choices)} if args.mode=='random' else {}),
            **({'cv_rates':__import__('prescriptive.policies.uncertainty_policy.cv_policy',fromlist=['rates']).rates(policy.counters)}
               if args.policy=='cv' and args.mode=='online' else {})}
        write(args.out/'result.json',result)
        manifest.update(status='complete',elapsed_seconds=time.perf_counter()-started,
            design=sampler.design if sampler is not None else None,
            counters=dict(policy.counters) if policy is not None else {},
            interpretation='Code execution is not evidence that uncertainty estimates or policy benefits are calibrated.')
        write(args.out/'run.json',manifest)
        print('COMPLETE',json.dumps(result,ensure_ascii=False),flush=True)
    print(args.out)


if __name__=='__main__':main()
