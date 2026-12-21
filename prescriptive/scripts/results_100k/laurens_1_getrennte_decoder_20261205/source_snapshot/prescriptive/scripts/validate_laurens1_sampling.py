"""Kleine Kompatibilitätsprüfung: getrennte Decoder + Zeitklassen + paralleles CRN."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def main():
    from prescriptive.scripts.run_laurens1_separate import OUT, BASE, setup, now, write
    setup()
    import numpy as np
    import pandas as pd
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    from prescriptive.estimators.zwei_decoder import attach_time_decoder, attach_gap_class_head
    from prescriptive.scripts.parallel_psp_sampling import ParallelOutcomeSampler
    torch.set_num_threads(1)
    folder = OUT/'sampling_compatibility_probe'
    folder.mkdir(exist_ok=False)
    model = PSPModel.load(str(OUT/'init_laurens1_ep12.pkl'))
    attach_time_decoder(model.net)
    attach_gap_class_head(model.net,np.array([0.,60.,3600.,86400.,7*86400.,30*86400.]),
        model.encoder_decoder.continuous_encoders['event_elapsed_time'])
    model.params.update(keyed_noise=True,option_as='encoder')
    model.value_from='suffix'
    model.net.eval()
    model.save(str(folder/'model.pkl'))
    model.net.save(str(folder/'last.pt'))
    prefixes = pd.read_pickle(BASE/'diagnose_ep12_20261205/prefixes.pkl')
    sampler = ParallelOutcomeSampler(folder,OUT/'catalog.yaml',workers=3)
    results=[]
    try:
        for i,point in enumerate(['handle_leads','channel+angebot_nachlegen']):
            row=prefixes[prefixes.point==point].iloc[0]
            torch.manual_seed(9841+i)
            serial=model.outcome_samples(model.points[point],row.prefix,row.options,row['now'],n=8)
            state=torch.get_rng_state().clone()
            torch.manual_seed(9841+i)
            parallel=sampler(model.points[point],row.prefix,row.options,row['now'],8)
            assert np.array_equal(serial,parallel),point
            assert torch.equal(state,torch.get_rng_state()),point
            results.append({'point':point,'options':len(row.options),'samples_per_action':8,
                'sample_values_identical':True,'final_rng_state_identical':True})
    finally:
        sampler.close()
    result={'verified':now(),'results':results,'scope':'Untrainierter Klassenkopf zur technischen Kompatibilitätsprüfung; keine Gütebewertung.'}
    write(OUT/'sampling_compatibility.json',result)
    print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__=='__main__':
    main()
