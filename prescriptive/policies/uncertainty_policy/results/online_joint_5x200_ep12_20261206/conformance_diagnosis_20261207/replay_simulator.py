"""Kontrollierter Simulator-Replay: aufgezeichnete Entscheidungen oder Bank.

Keine Gewichtsänderung und keine PSP-Suffixziehungen. Erfasst die tatsächlich
gezogene Bankaktion, Entscheidungskontext und angewandte künstliche Effekte.
Beide Modi müssen die ursprünglichen gespeicherten Ereignisse exakt treffen.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path('/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription')
BASE=Path(__file__).resolve().parent.parent
OUT=Path(__file__).resolve().parent
os.environ.update(CUDA_VISIBLE_DEVICES='',PSP_CATALOG=str(BASE/'catalog.yaml'),
    MPLCONFIGDIR=str(OUT/'matplotlib'),TF_CPP_MIN_LOG_LEVEL='3',OMP_NUM_THREADS='1',
    OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1')
sys.path.insert(0,str(ROOT))


def write(path,value):
    temporary=path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str,allow_nan=False))
    os.replace(temporary,path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,required=True)
    parser.add_argument('--mode',choices=('policy','noop'),required=True)
    args=parser.parse_args()
    folder=OUT/f'{args.mode}_{args.seed}'
    folder.mkdir(exist_ok=False)
    from prescriptive.helpers.datasets import add_paths,load_dataset
    add_paths()
    import numpy as np
    import pandas as pd
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator
    from prescriptive.policies.konformanz_policy import projektion_events
    from prescriptive.policies.uncertainty_policy.baseline import bank_weights
    from interventions import option_token
    import kuenstliche_effekte as ke
    original=BASE/f'seed_{args.seed}'
    choices=pd.read_pickle(original/'online/choices.pkl')
    ledger={}
    visits=Counter()
    for row in choices.to_dict('records'):
        case=str(row['case']).rsplit('/',1)[-1]
        key=(case,row['point'])
        visits[key]+=1
        ledger[(*key,visits[key])]=row
    effects=ke.laden(BASE/'effekte_v5.yaml')

    class ReplayPolicy:
        requires_bank_baseline=True
        def __init__(self):
            self.visits=Counter()
            self.records=[]
        def choose(self,point,case,options,timestamp,engine):
            key=(str(case.case_id),point.name)
            self.visits[key]+=1
            visit=self.visits[key]
            choice=None
            if args.mode=='policy':
                previous=ledger[(*key,visit)]
                assert abs(float(previous['time'])-timestamp)<1e-5, (key,visit,previous['time'],timestamp)
                assert previous['options']==len(options)
                choice=previous['choice']
                if pd.isna(choice):choice=None
                assert choice is None or choice in options
            context=engine.bank_decision_context
            weights=bank_weights(context,point=point.name,case_id=case.case_id,options=options,time=timestamp)
            start=case.prefix[0]['time:timestamp'].timestamp() if case.prefix else timestamp
            elapsed=(timestamp-start)/86400
            effect_visit=getattr(case,'effekt_besuche',{}).get(point.name,0)+1
            configs={}
            for option in options:
                token=option_token(option)
                matched=[rule for rule in ke.regeln_fuer(effects,point.name,token)
                    if ke.trifft_zu(rule,case.attributes,elapsed,effect_visit)]
                probability=sum(float(rule['abweichung'].get('anteil',1.)) for rule in matched if rule.get('abweichung'))
                configs[option]={'rules':[rule.get('name') for rule in matched],
                    'specified_delay_days':sum(float(rule.get('tage',0.)) for rule in matched),
                    'injected_deviation_exposure':probability}
            previous_effects=[row for row in engine.effect_log if row['case']==case.case_id]
            self.records.append({'case':str(case.case_id),'point':point.name,'visit':visit,'time':float(timestamp),
                'choice':choice,'bank_choice':context['drawn_bank_option'],
                'effective_override':choice is not None and choice!=context['drawn_bank_option'],
                'options':list(options),'bank_weights':weights,'attributes':dict(case.attributes),
                'elapsed_days':elapsed,'effect_visit':effect_visit,'option_rules':configs,
                'projected_prefix':projektion_events(case.prefix),
                'previous_applied_injected_deviations':sum(row['abweichung_angewandt'] for row in previous_effects),
                'pending_injected_deviations':[{'type':row['art'],'activity':row['aktivitaet']}
                    for row in getattr(case,'abweichungen_offen',[])]})
            return choice

    start=time.monotonic()
    raw,_,_=load_dataset('bpic17')
    simulator=Simulator('bpic17',preprocess('bpic17',raw,verbose=False))
    ke.aktivieren(effects)
    policy=ReplayPolicy()
    events,_=simulator.run(2200,policy=policy,window=(700,900),seed=args.seed)
    number=events['case:concept:name'].str.rsplit('_',n=1).str[-1].astype(int)
    events=events[number.ge(700)&number.lt(900)].copy()
    expected=pd.read_pickle(original/('online' if args.mode=='policy' else 'bank')/'events.pkl')
    expected['case:concept:name']=expected['case:concept:name'].str.rsplit('/',n=1).str[-1]
    pd.testing.assert_frame_equal(events.reset_index(drop=True),expected.reset_index(drop=True),check_exact=True)
    engine=ke.LETZTE_ENGINE
    selected=[row for row in policy.records if row['choice'] is not None]
    effect_rows=[row for row in engine.effect_log if 700<=int(row['case'].rsplit('_',1)[-1])<900]
    write(folder/'decisions.json',policy.records)
    write(folder/'effects.json',effect_rows)
    summary={'seed':args.seed,'mode':args.mode,'events_exactly_reproduced':True,'events':len(events),
        'decisions':len(policy.records),'prescriptions':len(selected),
        'effective_overrides':sum(row['effective_override'] for row in selected),
        'seconds':time.monotonic()-start,'truncated_cases':sorted(engine.truncated_cases)}
    write(folder/'summary.json',summary)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
