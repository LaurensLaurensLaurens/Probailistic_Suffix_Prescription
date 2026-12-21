"""Metadaten der kleinen lokalen XGB-/CATE-/Outcome-LSTM-Modelle, ohne fit/predict."""
import io
import json
import os
from pathlib import Path
import pickle
import sys
import warnings

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'prescriptive/scripts/results_100k/modellinventur_20261204'
os.environ['CUDA_VISIBLE_DEVICES']=''
os.environ['OMP_NUM_THREADS']='1'
os.environ['MPLCONFIGDIR']=str(OUT/'matplotlib')
sys.path.insert(0,str(ROOT))
from prescriptive.helpers.datasets import add_paths
add_paths()
import torch
torch.set_num_threads(1)
torch.storage._load_from_bytes=lambda data: torch.load(io.BytesIO(data),map_location='cpu',weights_only=False)


def clean(value,depth=0):
    if depth>7:return '<nested>'
    if isinstance(value,dict):return {str(k):clean(v,depth+1) for k,v in value.items()}
    if isinstance(value,(list,tuple,set)):return [clean(v,depth+1) for v in list(value)[:1000]]
    if isinstance(value,float) and not __import__('math').isfinite(value):return str(value)
    if isinstance(value,(str,int,float,bool)) or value is None:return value
    if hasattr(value,'item'):
        try:return clean(value.item(),depth)
        except (ValueError,TypeError):pass
    return type(value).__module__+'.'+type(value).__name__


def inspect_estimator(model,depth=0):
    if depth>4:return {}
    if isinstance(model,dict):return {str(k):inspect_estimator(v,depth+1) for k,v in model.items()}
    result={'class':type(model).__module__+'.'+type(model).__name__}
    if hasattr(model,'get_params'):
        try:result['params']=clean(model.get_params(deep=True))
        except Exception as e:result['params_error']=str(e)
    elif type(model).__name__=='CausalForestDML':
        result['params']={k:clean(getattr(model,k)) for k in ['n_estimators','min_samples_leaf','max_samples','honest','inference','cv','n_jobs','discrete_treatment','random_state','max_depth','min_weight_fraction_leaf','min_var_fraction_leaf','subforest_size','criterion','min_balancedness_tol'] if hasattr(model,k)}
    try:result['best_iteration']=model.best_iteration
    except (AttributeError,ValueError):pass
    for name in ['model','mu0','mu1','tau0','tau1','propensity','model_y','model_t']:
        sub=getattr(model,name,None)
        if sub is not None:result[name]=inspect_estimator(sub,depth+1)
    for name in ['tuned','trees']:
        if hasattr(model,name):result[name]=clean(getattr(model,name))
    return result


def main():
    records=[]
    paths=sorted(p for p in (ROOT/'prescriptive/models').glob('*.pkl') if p.name.startswith(('xgb_','cate_','lstm_')))
    paths+=sorted(p for p in (ROOT/'prescriptive/models').glob('*.pkl') if p.name=='psp_model.pkl' or p.name.startswith(('psp_model_bpic19','psp_model_repair','psp_model_durchlaufzeit_PSP_')))
    paths+=sorted((ROOT/'prescriptive/data/psp_varianten').glob('*.pkl'))
    paths+=sorted((ROOT/'prescriptive/policies/ev_policy_event_costs').rglob('cate_model_*.pkl'))
    for p in paths:
        r={'path':str(p.relative_to(ROOT))}
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                with p.open('rb') as f:model=pickle.load(f)
            for name in ['dataset','seed','params','trained_on','summary','learner','categorical','numeric','event_numeric','gamma','objective','cost_fingerprint']:
                if hasattr(model,name):r[name]=clean(getattr(model,name))
            if hasattr(model,'costs'):r['event_costs']=clean(vars(model.costs))
            r['class']=type(model).__module__+'.'+type(model).__name__
            r['test_cases']=len(getattr(model,'test_cases',[]) or [])
            r['point_names']=list(getattr(model,'points',{}))
            r['estimators']={str(k):inspect_estimator(m) for k,m in (getattr(model,'models',{}) or {}).items()}
            r['nets']={str(k):{'class':type(n).__name__,'lstm_hidden':getattr(getattr(n,'lstm',None),'hidden_size',None),
                              'lstm_layers':getattr(getattr(n,'lstm',None),'num_layers',None)}
                       for k,n in (getattr(model,'nets',{}) or {}).items()}
            net=getattr(model,'net',None)
            if net is not None:
                r['neural_architecture']={key:clean(getattr(net,key,None)) for key in ['hidden_size','num_layers','dropout','seq_len_pred','data_set_categories','static_data_set_categories','dec_feat','output_sizes']}
            del model
        except Exception as e:r['error']=type(e).__name__+': '+str(e)
        records.append(r)
        print(p.name,'OK' if 'error' not in r else r['error'],flush=True)
        (OUT/'outcome_models.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
