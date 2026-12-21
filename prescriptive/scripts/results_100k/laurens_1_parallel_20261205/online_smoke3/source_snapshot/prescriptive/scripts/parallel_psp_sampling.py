"""Persistente CPU-Prozesse zur parallelen Bewertung der Aktionen eines PSP.

Jede Aktion behält ihre vollständigen n Ziehungen. Alle Prozesse starten mit
demselben Torch-RNG-Zustand; so bleibt auch die ereignisbasierte CRN-Kopplung
erhalten. Der abschließende RNG-Zustand muss bei allen Optionen übereinstimmen.
Der laufende Trainings-/Simulationsprozess wird nicht verändert.
"""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import os
from pathlib import Path
import sys

for _key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[_key]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''


def initialize(checkpoint,catalog):
    global MODEL
    root=Path(__file__).resolve().parents[2]
    os.environ['PSP_CATALOG']=str(catalog)
    sys.path[:0]=[str(root),str(root/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    MODEL=PSPModel.load_checkpoint(str(checkpoint))
    MODEL.set_threads(1)
    MODEL.params['keyed_noise']=True
    MODEL.params['option_as']='encoder'
    MODEL.value_from='suffix'
    assert MODEL._outcome_kind()=='negative_cycle_days'


def evaluate(job):
    import numpy as np
    import torch
    point,events,option,now,n,rng=job
    torch.set_rng_state(torch.from_numpy(np.frombuffer(rng,dtype=np.uint8).copy()))
    values=MODEL.outcome_samples(MODEL.points[point],events,[option],now,n=n)
    return values[0],torch.get_rng_state().numpy().tobytes()


def evaluate_slice(job):
    import numpy as np
    import torch
    point,events,option,now,total,begin,end,rng=job
    if not MODEL.params.get('fixed_dropout_masks'):
        raise ValueError('Verteilte Ziehungsblöcke benötigen feste gruppierte Dropout-Masken')
    torch.set_rng_state(torch.from_numpy(np.frombuffer(rng,dtype=np.uint8).copy()))
    MODEL._dropout_draw_slice={'total_draws':total,'indices':list(range(begin,end))}
    try:
        values=MODEL.outcome_samples(MODEL.points[point],events,[option],now,n=end-begin)
        return values[0],torch.get_rng_state().numpy().tobytes()
    finally:
        MODEL.__dict__.pop('_dropout_draw_slice',None)


class ParallelOutcomeSampler:
    def __init__(self,checkpoint,catalog,workers=3,draw_splits=1):
        if workers<1 or draw_splits<1:raise ValueError('Prozesse und Ziehungsblöcke müssen positiv sein')
        self.draw_splits=draw_splits
        self.pool=ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn'),
                                     initializer=initialize,initargs=(str(checkpoint),str(catalog)))

    def __call__(self,point,events,options,now,n):
        import numpy as np
        import torch
        assert point.kind=='control_flow' and options and n>0
        start=torch.get_rng_state().numpy().tobytes()
        if self.draw_splits==1:
            rows=list(self.pool.map(evaluate,[(point.name,events,o,now,n,start) for o in options]))
        else:
            blocks=[(int(part[0]),int(part[-1])+1) for part in np.array_split(np.arange(n),min(n,self.draw_splits)) if len(part)]
            jobs=[(point.name,events,o,now,n,begin,end,start) for o in options for begin,end in blocks]
            chunks=list(self.pool.map(evaluate_slice,jobs))
            assert all(rng==chunks[0][1] for _,rng in chunks),'Ziehungsblöcke enden mit unterschiedlichen RNG-Zuständen'
            rows=[(np.concatenate([chunks[k*len(blocks)+j][0] for j in range(len(blocks))]),chunks[0][1]) for k in range(len(options))]
        assert all(rng==rows[0][1] for _,rng in rows),'Optionen enden mit unterschiedlichen RNG-Zuständen'
        torch.set_rng_state(torch.from_numpy(np.frombuffer(rows[0][1],dtype=np.uint8).copy()))
        return np.stack([r for r,_ in rows])

    def close(self):self.pool.shutdown(wait=True)


def benchmark():
    from datetime import datetime
    import json
    import time
    from zoneinfo import ZoneInfo
    root=Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root))
    import numpy as np
    import pandas as pd
    import torch
    from prescriptive.scripts.run_v5_slearner_online import setup
    base=root/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005'
    config=base/'online_ep12_slearner_crn300_20261205'
    checkpoint=base/'diagnose_ep12_20261205/checkpoint'
    setup(config)
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    model=PSPModel.load_checkpoint(str(checkpoint))
    model.set_threads(1);model.params.update(keyed_noise=True,option_as='encoder');model.value_from='suffix'
    f=pd.read_pickle(base/'diagnose_ep12_20261205/prefixes.pkl')
    parts=[f[f.point=='channel+angebot_nachlegen'].iloc[0],f[f.point=='handle_leads'].iloc[0]]
    sampler=ParallelOutcomeSampler(checkpoint,config/'catalog.yaml',workers=3)
    records=[]
    try:
        # Kleine echte Inferenz startet alle drei Prozesse. Sie ist kein
        # Bestandteil der gemessenen dauerhaft verfügbaren Worker-Laufzeit.
        r=parts[0];point=model.points[r.point]
        start=time.monotonic();torch.manual_seed(931);
        sampler(point,r.prefix,r.options,r['now'],2)
        startup=time.monotonic()-start
        for i,r in enumerate(parts):
            point=model.points[r.point];seed=76010+i
            torch.manual_seed(seed);start=time.monotonic()
            sequential=model.outcome_samples(point,r.prefix,r.options,r['now'],n=300)
            seconds_seq=time.monotonic()-start
            rng_after=torch.get_rng_state().clone()
            torch.manual_seed(seed);start=time.monotonic()
            parallel=sampler(point,r.prefix,r.options,r['now'],300)
            seconds_parallel=time.monotonic()-start
            assert np.array_equal(sequential,parallel),'Abweichende einzelne Ziehungswerte'
            assert torch.equal(rng_after,torch.get_rng_state()),'Abweichender abschließender Zufallszustand'
            item={'point':r.point,'options':len(r.options),'draws_per_option':300,
                  'sequential_seconds':seconds_seq,'parallel_seconds':seconds_parallel,
                  'speedup':seconds_seq/seconds_parallel,'all_sample_values_identical':True,
                  'final_rng_identical':True}
            records.append(item);print('BENCHMARK',json.dumps(item),flush=True)
        out=base/'parallel_sampling_benchmark_ep12_20261205';out.mkdir(exist_ok=True)
        result={'created':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),'epoch':12,'workers':3,
                'worker_startup_seconds':startup,'cases':records,
                'limitation':'Zwei Prefixe, ein Durchgang je Variante; kein vollständiger paralleler Online-Lauf. Bestehende Runs unverändert.'}
        (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
        pd.DataFrame(records).to_csv(out/'timings.csv',index=False,encoding='utf-8-sig')
        print('RESULT',json.dumps(result,ensure_ascii=False),flush=True)
    finally:sampler.close()


if __name__=='__main__':benchmark()
