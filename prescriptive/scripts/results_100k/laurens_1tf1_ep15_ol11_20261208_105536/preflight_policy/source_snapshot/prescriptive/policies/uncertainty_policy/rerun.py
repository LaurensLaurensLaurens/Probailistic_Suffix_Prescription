"""Online-Arm mit anderem Conformance-Quantil auf demselben Vergleichsset wiederholen."""
import argparse
import json
import os
from pathlib import Path
import shutil

from .pipeline import ROOT,load,now,page,phase_run,sha,status,write


def prepare(base,out,quantile):
    if load(base/'status.json')['status']!='complete':
        raise ValueError('Nur einen abgeschlossenen Referenzlauf wiederverwenden')
    if not 0<quantile<1:raise ValueError('Conformance-Quantil muss in (0,1) liegen')
    out.mkdir(parents=True,exist_ok=False)
    for name in ('catalog.yaml','effekte_v5.yaml','reference.json','reference_counts.json','roles.json','validation_metrics.json'):
        shutil.copyfile(base/name,out/name)
    shutil.copytree(base/'checkpoint',out/'checkpoint')
    shutil.copytree(base/'bank',out/'bank')
    manifest=load(base/'manifest.json')
    manifest.update(created=now(),out=str(out),checkpoint=str(out/'checkpoint'),
        conformance_quantile=quantile,previous_conformance_quantile=manifest.get('conformance_quantile',.3),
        reuse_reference_from=str(base),reference_sha256=sha(out/'reference.json'),
        change='Conformance quantile only; same model, K/J, seeds, cases and all other policy parameters',
        comparison_type='Exploratory threshold sensitivity on the same evaluation cases, not an untouched final test')
    sources=list(Path(__file__).parent.glob('*.py'))+[ROOT/'prescriptive/estimators/psp_model.py',
        ROOT/'prescriptive/estimators/grouped_dropout.py',ROOT/'process-simulation-engine/simulation/case_engine_lifecycle_aware.py',
        ROOT/'process-simulation-engine/kuenstliche_effekte/__init__.py']
    for source in sources:
        target=out/'source_snapshot'/source.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    manifest['source_sha256']={str(path.relative_to(ROOT)):sha(path) for path in sources}
    write(out/'manifest.json',manifest)
    from .calibration import CalibrationReference
    reference=CalibrationReference.load(out/'reference.json')
    cuts={point:{'previous_quantile':manifest['previous_conformance_quantile'],
        'previous_cutoff':reference.lower_conformance(point,manifest['previous_conformance_quantile']),
        'new_quantile':quantile,'new_cutoff':reference.lower_conformance(point,quantile)}
        for point in reference.pooled_conformance}
    write(out/'conformance_cutoffs.json',cuts)
    # Prüfen, dass dieselbe Referenz zur unveränderten Samplingverteilung passt.
    os.environ.update(PSP_CATALOG=str(out/'catalog.yaml'),MPLCONFIGDIR=str(out/'matplotlib'))
    from .sampler import Laurens1Sampler
    with Laurens1Sampler(out/'checkpoint',ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn',
            catalog=out/'catalog.yaml',K=manifest['K'],J=manifest['J'],workers=1,
            draw_splits=manifest['draw_splits'],seed=manifest['online_seed'],
            decoder_masks=reference.design.get('decoder_masks','per_suffix')) as sampler:
        sampler.design.update(simulation_effects_sha256=sha(out/'effekte_v5.yaml'),
            population_window={'warmup':manifest['warmup'],'cooldown':manifest['cooldown']})
        reference.assert_design(sampler.design)
    status(out,'prepared',state='prepared')
    print('CUTOFFS',json.dumps(cuts,ensure_ascii=False),flush=True)
    return manifest


def run(out,manifest):
    phase_run(out,manifest,'online','online',manifest['online_cases'],manifest['online_seed'],out/'reference.json')
    status(out,'compare')
    import pandas as pd
    from .evaluation import compare
    result,paired=compare(pd.read_csv(out/'bank/cases.csv'),pd.read_csv(out/'online/cases.csv'))
    previous=load(Path(manifest['reuse_reference_from'])/'summary.json')
    result.update(completed=now(),epoch=manifest.get('epoch',12),seed=manifest['online_seed'],K=manifest['K'],J=manifest['J'],
        conformance_quantile=manifest['conformance_quantile'],
        uncertainty_policy_counters=load(out/'online/result.json')['counters'],
        previous_policy=previous['policy'],previous_conformance_quantile=manifest['previous_conformance_quantile'])
    paired.to_csv(out/'paired_cases.csv',index=False)
    write(out/'summary.json',result)
    for path,digest in manifest['source_sha256'].items():
        if sha(ROOT/path)!=digest:raise ValueError(f'Quelltext während des Laufs verändert: {path}')
    status(out,'complete',state='complete')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base-run',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--conformance-quantile',type=float,default=.8)
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--prepared',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if not args.prepared and args.base_run is None:p.error('--base-run wird zur Vorbereitung benötigt')
    manifest=load(out/'manifest.json') if args.prepared else prepare(args.base_run.resolve(),out,args.conformance_quantile)
    if args.prepare_only:return
    if load(out/'status.json')['status']!='prepared':raise ValueError('Vorbereiteter, noch nicht gestarteter Lauf erwartet')
    try:run(out,manifest)
    except BaseException as error:
        status(out,load(out/'status.json').get('phase','unknown'),state='failed',error=repr(error));raise


if __name__=='__main__':main()
