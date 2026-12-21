"""Falltrennung, Referenzen und Validierung ohne erneutes Modelltraining."""
import argparse
import json
from pathlib import Path

from .calibration import CalibrationReference,split_calibration_validation
from .validation import validate_observed,observed_rows


def load(path):return json.loads(Path(path).read_text())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    split=commands.add_parser('split',help='Gehaltene Fälle in Kalibrierung und Policy-Validierung teilen')
    split.add_argument('--heldout-cases',required=True)
    split.add_argument('--training-cases',required=True)
    split.add_argument('--test-cases',required=True)
    split.add_argument('--seed',type=int,default=42)
    split.add_argument('--out',required=True)
    fit=commands.add_parser('fit',help='Referenzverteilungen aus Collector-Zeilen bilden')
    fit.add_argument('--collected',required=True)
    fit.add_argument('--split',required=True)
    fit.add_argument('--out',required=True)
    validate=commands.add_parser('validate',help='Beobachtete Varianten auf getrennten Fällen prüfen')
    validate.add_argument('--predictions',required=True)
    validate.add_argument('--reference',required=True)
    validate.add_argument('--split',required=True)
    validate.add_argument('--out',required=True)
    observed=commands.add_parser('observed',help='Wahre Outcomes der Bankfortsetzungen mit gespeicherten Ziehungen verbinden')
    observed.add_argument('--collected',required=True)
    observed.add_argument('--events',required=True,help='Gespeichertes Simulator-Eventlog als Pickle')
    observed.add_argument('--split',required=True)
    observed.add_argument('--target',choices=('observed_action','bank','baseline'),default='observed_action')
    observed.add_argument('--out',required=True)
    args=parser.parse_args()
    target=Path(args.out)
    if target.exists():parser.error('Ausgabe existiert bereits')
    if args.command=='split':
        held,train,test=(set(map(str,load(p))) for p in (args.heldout_cases,args.training_cases,args.test_cases))
        if held & (train|test) or train & test:parser.error('Fallrollen überlappen sich')
        cal,valid=split_calibration_validation(held,args.seed)
        result={'calibration_cases':sorted(cal),'validation_cases':sorted(valid),
            'training_cases':sorted(train),'test_cases':sorted(test),'seed':args.seed}
    elif args.command=='fit':
        source,roles=load(args.collected),load(args.split)
        selected=[r for r in source['records'] if str(r['case']) in set(roles['calibration_cases'])]
        ref=CalibrationReference.fit(selected,design=source['design'],
            **{name:roles[name] for name in ('calibration_cases','training_cases','test_cases','validation_cases')})
        ref.provenance['collector_failures']=source.get('failures',[])
        for key in ('simulation_namespace','simulation_seed'):
            if key in source:ref.provenance[key]=source[key]
        target.parent.mkdir(parents=True,exist_ok=True);ref.save(target)
        print(target);return
    elif args.command=='observed':
        import numpy as np
        import pandas as pd
        from prescriptive.helpers.datasets import add_paths
        add_paths()
        source=load(args.collected)
        with np.load(Path(args.collected).parent/source['raw_file']) as arrays:
            result=observed_rows(source,arrays,pd.read_pickle(args.events),
                cases=load(args.split)['validation_cases'],target=args.target)
    else:
        ref=CalibrationReference.load(args.reference)
        result=validate_observed(load(args.predictions),ref,validation_cases=load(args.split)['validation_cases'])
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    print(target)


if __name__=='__main__':main()
