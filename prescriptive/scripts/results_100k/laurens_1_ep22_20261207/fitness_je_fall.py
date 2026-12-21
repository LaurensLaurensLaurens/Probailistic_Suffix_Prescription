import sys,os
ROOT='/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription'
sys.path[:0]=[ROOT,ROOT+'/process-simulation-engine']
os.environ.setdefault('MPLCONFIGDIR',sys.argv[2])
from prescriptive.helpers.datasets import add_paths; add_paths()
import pandas as pd, numpy as np
from prescriptive.policies.konformanz_policy import projektion_events,_netz,MODELL,ABWEICHUNG
from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
from pm4py.objects.log.obj import Event, Trace
run=sys.argv[1]
net,im,fm=_netz(MODELL)
# worst case: empty trace cost = shortest model path (model moves only)
empty=alignments.apply_trace(Trace([]),net,im,fm)
model_len=empty['cost']//ABWEICHUNG
out={}
for arm in ('bank','online'):
    ev=pd.read_pickle(f'{run}/{arm}/events.pkl'); cases=pd.read_csv(f'{run}/{arm}/cases.csv')
    keep=set(cases.case)
    rows=[]
    for c,part in ev.groupby('case:concept:name',sort=True):
        if str(c) not in keep: continue
        spur=projektion_events(part.to_dict('records'))
        r=alignments.apply_trace(Trace([Event({'concept:name':a}) for a in spur]),net,im,fm)
        dev=int(r['cost']//ABWEICHUNG)
        rows.append({'case':str(c),'dev':dev,'len':len(spur),'fitness_pm4py':r.get('fitness'),
                     'fitness_bwc':1-dev/(len(spur)+model_len)})
    df=pd.DataFrame(rows); out[arm]=df
    print(arm,'n',len(df),'conformant %',round(100*(df.dev==0).mean(),1),'mean dev',round(df.dev.mean(),3),
          'mean fitness pm4py',None if df.fitness_pm4py.isna().all() else round(df.fitness_pm4py.mean(),4),
          'mean fitness 1-dev/(len+modelmin)',round(df.fitness_bwc.mean(),4),'min',round(df.fitness_bwc.min(),3),
          'mean projected len',round(df.len.mean(),1))
print('model shortest path (model moves for empty trace):',model_len)
