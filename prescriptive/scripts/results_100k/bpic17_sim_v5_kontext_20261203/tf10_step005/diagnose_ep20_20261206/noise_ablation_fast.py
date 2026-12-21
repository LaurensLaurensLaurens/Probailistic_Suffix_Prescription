"""Diagnostische Inferenz-Ablation auf 26 gematchten Präfixen; kein Training.

Nur in diesen Unterprozessen werden die Samplingfunktionen umhüllt. Projektcode
und Checkpoints bleiben unverändert. Wenige Präfixe, daher deskriptive Ergebnisse.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

OUT=Path(__file__).resolve().parent
BASE=OUT.parent
ROOT=Path(__file__).resolve().parents[6]
sys.path.insert(0,str(ROOT))
os.environ.update(CUDA_VISIBLE_DEVICES='',MPLCONFIGDIR=str(OUT/'matplotlib'),
    OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',
    PSP_CATALOG=str(BASE.parent/'catalog.yaml'))
MODES=('full','no_logit_noise','no_time_noise','no_head_noise','greedy_means','greedy_means_fixed_masks')


def initialize():
    global MODELS,TRANS,MODE
    import torch
    import pandas as pd
    from prescriptive.scripts.evaluate_v5_checkpoint import setup
    setup(BASE.parent/'catalog.yaml')
    from prescriptive.estimators.psp_model import PSPModel
    from evaluation_v2.probabilistic_evaluation import ProbabilisticEvaluation
    torch.set_num_threads(1)
    original_times=PSPModel._draw_times
    original_categorical=ProbabilisticEvaluation.sample_cat_predictions_optim
    MODE='full'

    def times(ev,means,logvars):
        values=original_times(ev,means,logvars)
        if MODE in ('no_time_noise','no_head_noise','greedy_means','greedy_means_fixed_masks'):
            return {name+'_mean':means[name+'_mean'].reshape(-1,1) for name in ev.all_num_attributes}
        return values

    def categorical(attributes,use_variance,sample_argmax,means,logvars):
        if MODE=='full' or MODE=='no_time_noise':
            return original_categorical(attributes,use_variance,sample_argmax,means,logvars)
        # Consume the same Gaussian draws; remove their contribution to logits.
        for name in attributes:
            if use_variance:torch.normal(means[name+'_mean'],torch.exp(.5*torch.clamp(logvars[name+'_var'],-6.,6.)))
        sampled=original_categorical(attributes,False,False,means,logvars)
        if MODE in ('greedy_means','greedy_means_fixed_masks'):
            return {name+'_mean':means[name+'_mean'].argmax(dim=-1,keepdim=True) for name in attributes}
        return sampled

    PSPModel._draw_times=staticmethod(times)
    ProbabilisticEvaluation.sample_cat_predictions_optim=staticmethod(categorical)
    MODELS={}
    for epoch,path in ((12,BASE/'diagnose_ep12_20261205'),(20,OUT)):
        with contextlib.redirect_stdout(io.StringIO()):model=PSPModel.load_checkpoint(str(path/'checkpoint'))
        model.set_threads(1);model.params['option_as']='encoder'
        assert not model.params.get('fixed_dropout_masks') and not model.params.get('keyed_noise')
        original_inference=model.net.inference
        def inference(*args,_net=model.net,_original=original_inference,**kwargs):
            if MODE!='greedy_means_fixed_masks':return _original(*args,**kwargs)
            if kwargs.get('prefix') is not None:
                result=_original(*args,**kwargs);_net._diagnostic_z=result[2];return result
            kwargs['z']=_net._diagnostic_z
            return _original(*args,**kwargs)
        model.net.inference=inference
        MODELS[epoch]=model
    TRANS=pd.read_pickle(OUT/'transitions.pkl')


def sample(job):
    global MODE
    import torch
    import pandas as pd
    from prescriptive.scripts.evaluate_v5_checkpoint import metrics,DAY
    epoch,MODE,row=job
    model=MODELS[epoch];torch.manual_seed(int(row['seed']))
    ev=model._evaluator()
    assert ev.use_variance_cat and not ev.sample_argmax
    drawn,_=model.option_suffixes(model.points[row['point']],row['prefix'],row['options'],row['now'],20)
    result=[]
    for option,suffixes in zip(row['options'],drawn):
        values=pd.DataFrame([metrics(row['prefix'],[s[0] for s in suffix],[s[2]/DAY for s in suffix],TRANS,align=False) for suffix in suffixes])
        result.append({'epoch':epoch,'case':row['case'],'point':row['point'],'group':row['group'],
            'option':option,'mode':MODE,**values.mean().to_dict()})
    return result


def main():
    import numpy as np
    import pandas as pd
    selected=pd.read_pickle(OUT/'prefixes.pkl').groupby(['point','group'],sort=True).head(2)
    jobs=[(epoch,mode,row) for epoch in (12,20) for mode in MODES for row in selected.to_dict('records')]
    rows=[]
    with ProcessPoolExecutor(3,mp_context=multiprocessing.get_context('spawn'),initializer=initialize) as pool:
        for i,result in enumerate(pool.map(sample,jobs),1):
            rows.extend(result)
            if i%26==0:print('PROGRESS',i,len(jobs),flush=True)
    frame=pd.DataFrame(rows);frame.to_pickle(OUT/'noise_ablation_fast.pkl')
    # Full-noise control must exactly reproduce existing aggregate measurements.
    for epoch,path in ((12,BASE/'diagnose_ep12_20261205'),(20,OUT)):
        original=pd.read_pickle(path/'predicted.pkl').merge(selected[['case','point']],on=['case','point'],validate='m:1')
        current=frame[frame.epoch.eq(epoch)&frame['mode'].eq('full')]
        joined=original.merge(current,on=['case','point','option'],suffixes=('_original','_probe'),validate='1:1')
        assert len(joined)==len(original)==len(current)
        for key in ('rest_tage','any_bad','ohne_ende','events'):
            np.testing.assert_array_equal(joined[key+'_original'],joined[key+'_probe'])
    summary=[]
    for (epoch,mode),part in frame.groupby(['epoch','mode']):
        summary.append({'epoch':int(epoch),'mode':mode,'suffixes':len(part)*20,
            'suffixes_with_unknown_transition_pct':float(part.any_bad.mean()*100),
            'missing_business_end_pct':float(part.ohne_ende.mean()*100),
            'open_work_pct':float(part.offene_arbeit.mean()*100),
            'remaining_days':float(part.rest_tage.mean()),'mean_conformance_deviations':None})
    result={'prefixes':len(selected),'groups':13,'draws_per_action':20,
        'full_noise_control_reproduced_exactly':True,'control_metrics':['rest_tage','any_bad','ohne_ende','events'],'bpmn_alignment':False,
        'scope':'Descriptive diagnostic on two prefixes per context, same encoder intervention. Dropout remains active in all modes. Project code and weights unchanged. Not an online-policy evaluation.',
        'summary':summary}
    (OUT/'noise_ablation_fast.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    pd.DataFrame(summary).to_csv(OUT/'noise_ablation_fast_summary.csv',index=False)
    print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
