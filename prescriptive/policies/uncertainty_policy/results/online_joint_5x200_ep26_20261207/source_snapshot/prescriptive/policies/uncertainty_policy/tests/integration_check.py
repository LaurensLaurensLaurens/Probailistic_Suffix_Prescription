"""Reale Simulator-/Sampler-Prüfung; keine Kalibrierung und kein neues Training."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[4]
DEFAULT_CHECKPOINT=ROOT/'prescriptive/scripts/results_100k/laurens_1_parallel_20261205/checkpoint_inference'
CATALOG=DEFAULT_CHECKPOINT.parent/'catalog.yaml'
RESULTS=Path(__file__).resolve().parents[1]/'results'


def setup(out):
    os.environ.update(CUDA_VISIBLE_DEVICES='',PSP_CATALOG=str(CATALOG),MPLCONFIGDIR=str(out/'matplotlib'),
        OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TF_CPP_MIN_LOG_LEVEL='3')
    sys.path[:0]=[str(ROOT),str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()


def simulator_check(out):
    import numpy as np
    import pandas as pd
    from prescriptive.helpers.datasets import load_dataset
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator
    import kuenstliche_effekte as ke
    from prescriptive.policies.uncertainty_policy import CalibrationCollector,VariantDraws
    raw,_,_=load_dataset('bpic17')
    simulator=Simulator('bpic17',preprocess('bpic17',raw,verbose=False))
    ke.aktivieren(ke.laden(CATALOG.parent/'effekte_v5.yaml'))
    class FakeSampler:
        design={'K':10,'J':30}
        def knows(self,p):return True
        def sample(self,point,events,options,time,weights):
            assert set(weights)==set(options) and np.isclose(sum(weights.values()),1)
            self.weights=getattr(self,'weights',[])+[{'point':point.name,'weights':weights}]
            result={v:VariantDraws(np.ones((10,30)),np.ones((10,30))) for v in options}
            result['__bank__']=VariantDraws(np.ones((10,30)),np.ones((10,30)))
            return result
        def close(self):pass
    bank,_=simulator.run(3,policy=None,seed=987)
    sample=FakeSampler();collector=CalibrationCollector(sample)
    observed,_=simulator.run(3,policy=collector,seed=987)
    pd.testing.assert_frame_equal(bank,observed,check_exact=True)
    assert collector.records
    assert all(row['observed_action'] in row['bank_weights'] for row in collector.records)
    collector.save(out/'collector_dummy.json')
    result={'events_exactly_identical_to_bank':True,'calibration_decisions':collector.counters['evaluated_decisions'],
        'bank_weights':sample.weights,'note':'Simulator-Hook und Nicht-Eingreifen geprüft; synthetische Dummy-Vorhersagen, keine Referenzwerte.'}
    (out/'simulator_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('SIMULATOR_CHECK',json.dumps(result,ensure_ascii=False),flush=True)


def sampler_check(out):
    import numpy as np
    import pandas as pd
    from prescriptive.policies.uncertainty_policy import Laurens1Sampler,SamplingFailure
    from prescriptive.policies.konformanz_policy import MODELL
    frame=pd.read_pickle(ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep12_20261205/prefixes.pkl')
    row=frame[frame.point=='handle_leads'].iloc[0]
    with Laurens1Sampler(DEFAULT_CHECKPOINT,MODELL,catalog=CATALOG,workers=3,draw_splits=5,horizon=512,seed=71) as sampler:
        point=sampler.model.points[row.point]
        # Nur für die technische Prüfung: gleiche Gewichte. Die echte Bank-
        # Verteilung wird im separaten Simulatorcheck aus dem Enginekontext geprüft.
        weights={v:1/len(row.options) for v in row.options}
        try:
            draws=sampler.sample(point,row.prefix,row.options,row['now'],weights)
            result={'complete':True,'design':sampler.design,'summaries':{v:d.summary() for v,d in draws.items()},
                'sampling':sampler.last_sampling,'scope':'Ein gehaltenes Präfix; keine Kalibrierung/Policy-Evaluation; Test-Bankgewichte gleichverteilt.'}
            arrays={f'variant_{i}_{key}':getattr(d,key) for i,d in enumerate(draws.values()) for key in ('C','T')}
            np.savez_compressed(out/'sampler_draws.npz',**arrays)
            assert all(d.T.shape==(10,30) and np.isfinite(d.T).all() for d in draws.values())
        except SamplingFailure as error:
            result={'complete':False,'failure':str(error),'note':'EOS-Limit korrekt erkannt; keine verkürzten Suffixe bewertet.'}
    (out/'sampler_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    print('SAMPLER_CHECK',json.dumps({k:v for k,v in result.items() if k not in ('summaries','sampling')}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',choices=('simulator','sampler'),required=True)
    args=p.parse_args();out=RESULTS/('integration_'+args.mode+'_'+datetime.now(ZoneInfo('Europe/Vienna')).strftime('%Y%m%d_%H%M%S_%f'))
    out.mkdir(parents=True,exist_ok=False);setup(out)
    {'simulator':simulator_check,'sampler':sampler_check}[args.mode](out)
    print('RESULTS',out,flush=True)
