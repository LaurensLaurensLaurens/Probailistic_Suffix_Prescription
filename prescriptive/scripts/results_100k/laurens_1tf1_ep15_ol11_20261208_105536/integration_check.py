"""Disposable identical-weight bundle: routing must preserve the previous sampler.

This verifies execution and parallel slicing, not trained-network performance.
"""
import json
import os
from pathlib import Path
import shutil
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
os.environ.update(CUDA_VISIBLE_DEVICES='', PSP_CATALOG=str(OUT/'catalog.yaml'),
                  OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
sys.path.insert(0, str(ROOT))


def main():
    import numpy as np
    import pandas as pd
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from prescriptive.policies.uncertainty_policy.cv_option_sampler import OptionCVSampler
    from prescriptive.policies.uncertainty_policy.cv_sampler import CVSampler, FIELDS
    from prescriptive.policies.uncertainty_policy.sampler import _sha
    manifest = json.loads((OUT/'manifest.json').read_text())
    source = ROOT/'prescriptive/scripts/results_100k/laurens_1tf1_ep15_20261208/checkpoint_inference'
    bundle = OUT/'validation_bundle'
    bundle.mkdir()
    for name in ('model.pkl', 'last.pt', 'resume.pt', 'snapshot.json'):
        shutil.copyfile(source/name, bundle/name)
    entries = []
    for entry in manifest['networks']:
        target = bundle/'networks'/entry['id']
        target.mkdir(parents=True)
        for name in ('model.pkl', 'last.pt'):
            shutil.copyfile(source/name, target/name)
        entries.append({**entry, 'checkpoint': str(target.relative_to(bundle)),
                        'sha256': {name: _sha(target/name) for name in ('model.pkl','last.pt')}})
    (bundle/'option_networks.json').write_text(json.dumps({'networks':entries}))
    prefixes = pd.read_pickle(ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep12_20261205/prefixes.pkl')
    reference = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_online_200_tf1ep15_20261208/cv_reference.json'
    process = ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn'
    kwargs = dict(catalog=OUT/'catalog.yaml', K=2, J=3, horizon=8, draw_splits=2, seed=1934)
    checked = []
    with CVSampler(source,process,reference,workers=1,**kwargs) as base, \
         OptionCVSampler(bundle,process,reference,workers=1,**kwargs) as serial, \
         OptionCVSampler(bundle,process,reference,workers=2,**kwargs) as parallel:
        for _, row in prefixes.groupby('point', sort=False).first().reset_index().iterrows():
            point = base.model.points[row['point']]
            weights = {option:1/len(row.options) for option in row.options}
            results = [sampler.sample(point,row.prefix,row.options,row['now'],weights)
                       for sampler in (base,serial,parallel)]
            for other in results[1:]:
                for label in results[0]:
                    for field in FIELDS:
                        np.testing.assert_array_equal(getattr(results[0][label],field),getattr(other[label],field))
            checked.append({'point':point.name,'options':list(row.options)})
    result = {'passed':True,'points':checked,'networks_covered':sum(len(p['options']) for p in checked),
              'check':'all outcome arrays and bank mixtures exactly equal, serial and two-worker paths',
              'performance_claim':False,'weights':'disposable identical copies of ep15 for integration only'}
    (OUT/'integration_result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result),flush=True)


if __name__ == '__main__':
    main()
