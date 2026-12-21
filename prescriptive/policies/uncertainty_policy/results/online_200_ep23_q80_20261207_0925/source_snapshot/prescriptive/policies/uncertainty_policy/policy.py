"""Simulator-Policy und Kalibrierungskollektor; keine Gewichtsaktualisierung."""
from collections import Counter
import json
from pathlib import Path

import numpy as np

from .baseline import bank_weights
from .calibration import MissingReference
from .decision import DecisionConfig, decide
from .sampler import SamplingFailure


class _VisitGuard:
    requires_bank_baseline=True

    def __init__(self,sampler,first_only):
        self.sampler=sampler
        self.first_only=set(first_only)
        self.visits=Counter()
        self.audit=[]
        self.counters=Counter()

    def _enter(self,point,case):
        if point.kind!='control_flow' or not self.sampler.knows(point):return False
        key=(str(case.case_id),point.name)
        self.visits[key]+=1
        self.counters['calls']+=1
        if self.visits[key]>1 and set(point.name.split('+')) & self.first_only:
            self.counters['repeated_point_fallback']+=1
            return False
        return True

    def _draw(self,point,case,options,time,engine):
        weights=bank_weights(getattr(engine,'bank_decision_context',None),
            point=point.name,case_id=case.case_id,options=options,time=time)
        draws=self.sampler.sample(point,case.prefix,options,time,weights)
        return draws,weights

    def close(self):self.sampler.close()


class UncertaintyPolicy(_VisitGuard):
    """Plan mit Bank-Baseline, rohwertbasierten Quantilschwellen und Audit.

    Die epistemischen Werte sind MC-Dropout-Schätzungen. Im Modus joint müssen
    gepaarte Vorteile beider Ziele ihre Mindestmargen erfüllen. Der Modus time
    erhält die bisherige Auswahl und deren Vorgaben zur Reproduzierbarkeit.
"""
    def __init__(self,sampler,reference,*,config=DecisionConfig(),first_only=('angebot_nachlegen',)):
        super().__init__(sampler,first_only)
        reference.assert_design(sampler.design)
        self.reference,self.config=reference,config
        self.raw_draws=[]

    def choose(self,point,case,options,time,engine):
        if not self._enter(point,case):return None
        if len(options)<2:
            self.counters['single_option_fallback']+=1
            return None
        self.counters['evaluated_decisions']+=1
        context={'case':str(case.case_id),'point':point.name,'time':float(time),
            'visit':self.visits[(str(case.case_id),point.name)]}
        try:
            draws,weights=self._draw(point,case,options,time,engine)
            record=decide(point.name,draws,self.reference,self.config)
            record.update(context,bank_weights=weights,sampling=self.sampler.last_sampling)
            record['raw_index']=len(self.raw_draws)
            self.raw_draws.append(draws)
        except SamplingFailure as error:
            record={**context,'selected':None,'reason':'sampling_failed','detail':str(error)}
            self.counters['sampling_fallbacks']+=1
        except MissingReference as error:
            record={**context,'selected':None,'reason':'missing_reference','detail':str(error)}
            self.counters['missing_reference_fallbacks']+=1
        rejected=record.get('rejected',{})
        epi=sum(any(reason.startswith('epistemic') for reason in reasons) for reasons in rejected.values())
        con=sum(any('conformance' in reason and not reason.startswith('epistemic') for reason in reasons) for reasons in rejected.values())
        self.counters['epistemic_filter_options']+=epi
        self.counters['epistemic_filter_decisions']+=int(epi>0)
        self.counters['conformance_filter_options']+=con
        self.counters['conformance_filter_decisions']+=int(con>0)
        if self.config.objective=='joint':
            joint_c=sum('insufficient_conformance_gain' in reasons for reasons in rejected.values())
            joint_t=sum('insufficient_time_gain' in reasons for reasons in rejected.values())
            self.counters['joint_conformance_filter_options']+=joint_c
            self.counters['joint_conformance_filter_decisions']+=int(joint_c>0)
            self.counters['joint_time_filter_options']+=joint_t
            self.counters['joint_time_filter_decisions']+=int(joint_t>0)
            self.counters['joint_feasible_options']+=len(record.get('candidates',[]))
        self.counters['q90_decisions']+=int(record.get('metric')=='q90_T')
        self.counters['no_candidate_fallbacks']+=int(record['reason'] in ('no_candidate','no_joint_candidate'))
        self.counters['baseline_wins']+=int(record['reason']=='insufficient_gain')
        self.counters['interventions']+=int(record.get('selected') is not None)
        self.audit.append(record)
        return record.get('selected')

    def save_audit(self,directory):
        path=Path(directory);path.mkdir(parents=True,exist_ok=True)
        (path/'decisions.json').write_text(json.dumps(self.audit,ensure_ascii=False,indent=2,allow_nan=False))
        (path/'counters.json').write_text(json.dumps(dict(self.counters),indent=2))
        arrays={};index=[]
        for i,variants in enumerate(self.raw_draws):
            for j,(label,draws) in enumerate(variants.items()):
                key=f'decision_{i:06d}_variant_{j}'
                arrays[key+'_C'],arrays[key+'_T']=draws.C,draws.T
                index.append({'raw_index':i,'variant':label,'array_prefix':key})
        np.savez_compressed(path/'draws.npz',**arrays)
        (path/'draw_index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2))


class CalibrationCollector(_VisitGuard):
    """Auf unabhängigen Simulatorfällen alle Varianten vorhersagen; Bank fortsetzen.

Die Engine stellt die Bankwahrscheinlichkeiten am aktuellen Punkt bereit. Ein
Replay künstlich veränderter Präfixlogs wäre dafür keine verlässliche Quelle.
"""
    def __init__(self,sampler,*,first_only=('angebot_nachlegen',)):
        super().__init__(sampler,first_only)
        self.records=[]
        self.raw_draws=[]

    def choose(self,point,case,options,time,engine):
        if not self._enter(point,case) or len(options)<2:return None
        self._engine=engine
        try:
            draws,weights=self._draw(point,case,options,time,engine)
        except SamplingFailure as error:
            self.audit.append({'case':str(case.case_id),'point':point.name,'reason':'sampling_failed','detail':str(error)})
            self.counters['sampling_fallbacks']+=1
            return None
        raw_index=len(self.raw_draws)
        self.raw_draws.append(draws)
        observed=getattr(engine,'bank_decision_context',{}).get('drawn_bank_option')
        for variant,values in draws.items():
            self.records.append({'case':str(case.case_id),'point':point.name,'variant':variant,
                'time':float(time),'visit':self.visits[(str(case.case_id),point.name)],
                'raw_index':raw_index,'observed_action':observed,'bank_weights':weights,**values.summary()})
        self.counters['evaluated_decisions']+=1
        return None

    def save(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        arrays={};index=[]
        for i,variants in enumerate(self.raw_draws):
            for j,(label,draws) in enumerate(variants.items()):
                key=f'decision_{i:06d}_variant_{j}'
                arrays[key+'_C'],arrays[key+'_T']=draws.C,draws.T
                index.append({'raw_index':i,'variant':label,'array_prefix':key})
        raw_path=path.with_suffix('.draws.npz')
        np.savez_compressed(raw_path,**arrays)
        path.write_text(json.dumps({'design':self.sampler.design,'records':self.records,
            'failures':self.audit,'counters':dict(self.counters),'raw_file':raw_path.name,
            'truncated_cases':sorted(map(str,self._engine.truncated_cases)) if hasattr(getattr(self,'_engine',None),'truncated_cases') else None,
            'raw_index':index,'continuation':'bank; collector never intervenes'},ensure_ascii=False,indent=2,allow_nan=False))
