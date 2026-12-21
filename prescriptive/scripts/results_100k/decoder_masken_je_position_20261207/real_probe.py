"""Scratch-grouped_dropout am echten Laurens-1 (Ep. 22): per_suffix vs per_position, gleiche Präfixe/Saaten."""
import importlib.util, sys, os, json, time
ROOT='/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription';HERE=os.path.dirname(os.path.abspath(__file__))
os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3',
    MPLCONFIGDIR=os.path.join(HERE,'..','mpl'))
sys.path[:0]=[ROOT,ROOT+'/process-simulation-engine']
import prescriptive.estimators as est
spec=importlib.util.spec_from_file_location('prescriptive.estimators.grouped_dropout',os.path.join(HERE,'grouped_dropout.py'))
mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod);est.grouped_dropout=mod
import numpy as np, pandas as pd, torch
from pathlib import Path
CK=Path(ROOT)/'prescriptive/scripts/results_100k/laurens_1_ep22_20261207/checkpoint_inference'
from prescriptive.policies.uncertainty_policy import sampler as S
from prescriptive.policies.uncertainty_policy.statistics import VariantDraws
model=S._load(CK,(CK.parent/'catalog.yaml').resolve(),10)
from prescriptive.policies.konformanz_policy import MODELL
frame=pd.read_pickle(Path(ROOT)/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep12_20261205/prefixes.pkl')
rows=pd.concat([g.head(2) for _,g in frame.groupby('point')])
# Mitschreiben, welche Decoder-Positionsmasken erzeugt werden (nur Zählung)
gen=mod.FixedMaskSession._generate;keys=[]
def rec(self,key,original,device):
    keys.append(key.split(':',1)[1]);return gen(self,key,original,device)
mod.FixedMaskSession._generate=rec
out=[]
for _,row in rows.iterrows():
    for option in row.options:
        res={}
        for mode in ('per_suffix','per_position'):
            model.params['fixed_dropout_masks']={'groups':10,'decoder_masks':mode}
            keys.clear();t0=time.time()
            C,T,inc=S._sample(model,MODELL,(row.prefix,option,4242,300,0,300,512))
            if inc:res[mode]={'incomplete':inc};continue
            s=VariantDraws(C.reshape(10,30),T.reshape(10,30)).summary()
            res[mode]={k:s[k] for k in ('p_conform','mean_T','ale_T','epi_T','epi_T_raw','ale_C','epi_C')}
            res[mode].update(seconds=round(time.time()-t0,1),
                decoder_positions=len([k for k in keys if k.startswith('decoder.first_layer:')]),
                distinct_keys=len(set(keys)),audit_mode=model.last_dropout_audit['decoder_masks'],T_first=T[:3].round(3).tolist())
        out.append({'point':row.point,'option':str(option),**res})
        print(json.dumps(out[-1]),flush=True)
json.dump(out,open(os.path.join(HERE,'real_probe.json'),'w'),indent=1)
print('DONE',flush=True)
