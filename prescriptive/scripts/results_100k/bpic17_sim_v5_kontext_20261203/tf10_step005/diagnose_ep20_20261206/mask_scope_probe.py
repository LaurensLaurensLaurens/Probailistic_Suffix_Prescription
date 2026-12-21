"""Kleine Zusatzprüfung: gleiche Präfixe und Optionen, feste Decodermasken.

26 Präfixe, 20 Suffixe/Aktion; K=10 und J=2 dienen hier nur der
Suffixqualitätsprüfung. Keine Kalibrierung und keine Unsicherheitsbewertung.
Die Intervention bleibt wie in der historischen Diagnose im Encoder.
Geprüft werden gekoppeltes Prozessrauschen mit schrittweise neuen Masken und
mit festen Masken. Die ursprünglichen Ziehungen bleiben als dritte Referenz.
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


def initialize():
    global MODELS,TRANS
    import torch
    import pandas as pd
    from prescriptive.scripts.evaluate_v5_checkpoint import setup
    setup(BASE.parent/'catalog.yaml')
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    MODELS={}
    for epoch,path in ((12,BASE/'diagnose_ep12_20261205'),(20,OUT)):
        with contextlib.redirect_stdout(io.StringIO()):model=PSPModel.load_checkpoint(str(path/'checkpoint'))
        assert not model.params.get('fixed_dropout_masks')
        model.set_threads(1);model.params.update(option_as='encoder',keyed_noise=True)
        MODELS[epoch]=model
    TRANS=pd.read_pickle(OUT/'transitions.pkl')


def sample(job):
    import torch
    import pandas as pd
    from prescriptive.scripts.evaluate_v5_checkpoint import metrics,DAY
    epoch,mode,row=job
    model=MODELS[epoch];torch.manual_seed(int(row['seed']))
    if mode=='fixed_masks_K10_J2':model.params['fixed_dropout_masks']={'groups':10}
    else:model.params.pop('fixed_dropout_masks',None)
    drawn,_=model.option_suffixes(model.points[row['point']],row['prefix'],row['options'],row['now'],20)
    result=[]
    for option,suffixes in zip(row['options'],drawn):
        values=pd.DataFrame([metrics(row['prefix'],[s[0] for s in suffix],[s[2]/DAY for s in suffix],TRANS) for suffix in suffixes])
        result.append({'epoch':epoch,'case':row['case'],'point':row['point'],'group':row['group'],
            'option':option,'mode':mode,**values.mean().to_dict()})
    return result


def main():
    import pandas as pd
    selected=pd.read_pickle(OUT/'prefixes.pkl').groupby(['point','group'],sort=True).head(2)
    selected.to_pickle(OUT/'mask_probe_prefixes.pkl')
    jobs=[(epoch,mode,row) for epoch in (12,20) for mode in ('keyed_noise_step_masks','fixed_masks_K10_J2')
        for row in selected.to_dict('records')]
    with ProcessPoolExecutor(6,mp_context=multiprocessing.get_context('spawn'),initializer=initialize) as pool:
        rows=[row for result in pool.map(sample,jobs) for row in result]
    for epoch,path in ((12,BASE/'diagnose_ep12_20261205'),(20,OUT)):
        historical=pd.read_pickle(path/'predicted.pkl').merge(selected[['case','point']],on=['case','point'],validate='m:1')
        for row in historical.to_dict('records'):rows.append({**row,'epoch':epoch,'mode':'historical_step_masks'})
    frame=pd.DataFrame(rows);frame.to_pickle(OUT/'mask_scope_probe.pkl')
    summary=[]
    for (epoch,mode),part in frame.groupby(['epoch','mode']):
        summary.append({'epoch':int(epoch),'mode':mode,'prefix_options':len(part),'suffixes':len(part)*20,
            'suffixes_with_unknown_transition_pct':float(part.any_bad.mean()*100),
            'missing_business_end_pct':float(part.ohne_ende.mean()*100),
            'open_work_pct':float(part.offene_arbeit.mean()*100),
            'remaining_days':float(part.rest_tage.mean()),'mean_conformance_deviations':float(part.abweichungen.mean())})
    result={'prefixes':len(selected),'groups':13,'draws_per_action':20,'K':10,'J':2,
        'scope':'Small descriptive matched-prefix diagnostic. Same encoder intervention; mask scope changes. Process noise allocation also changes; no isolated causal attribution or online-policy evaluation.',
        'summary':summary}
    (OUT/'mask_scope_probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
