"""Ziehungen für die CV/ERM-Policy (2026-12-08): Laurens-1 mit erzwungener Option im ersten Schritt.

Unterschiede zum Laurens1Sampler: eine Decoder-Maske je Entscheidung für alle Maskensätze und Optionen
(decoder_masks='shared', Dropout bleibt an), Horizont 100 Events, Suffixe ohne EOS werden gekürzt bewertet statt
die Entscheidung zu verwerfen, Conformance als Zahl der Abweichungen des ganzen Falls, Restzeit mit Deckel je
Event-Typ (größter Abstand im Trainingslog). Der Deckel wirkt nur auf die Bewertung T, nicht auf die Ziehung selbst
(das Netz bekommt den gezogenen Abstand zurück wie bisher); T_raw ist die ungedeckelte Summe.
Bank-Baseline: Mischung derselben 300 Plätze nach Bankgewichten (wie mix_bank).
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import json
import multiprocessing
import os
from pathlib import Path

import numpy as np

from .sampler import SamplingFailure, _load, _sha
from .statistics import BASELINE


FIELDS = ('T','D','T_raw','truncated','capped','length')


@dataclass
class OutcomeDraws:
    """K Maskensätze × J Suffixe; T/T_raw in Tagen, D Abweichungen, truncated ohne EOS, capped Zahl gedeckelter Abstände."""
    T: np.ndarray
    D: np.ndarray
    T_raw: np.ndarray
    truncated: np.ndarray
    capped: np.ndarray
    length: np.ndarray

    def __post_init__(self):
        for name in FIELDS:setattr(self,name,np.asarray(getattr(self,name)))
        shape=self.T.shape
        if len(shape)!=2 or min(shape)<2 or any(getattr(self,name).shape!=shape for name in FIELDS):
            raise ValueError('Alle Felder brauchen dieselbe Form (K>=2, J>=2)')
        if not np.isfinite(self.T).all() or np.any(self.T<0) or np.any(self.T>self.T_raw+1e-9):
            raise ValueError('Endliche nichtnegative Restzeiten, gedeckelt höchstens ungedeckelt, erwartet')
        if np.any(self.D<0) or not np.isfinite(self.D).all():raise ValueError('Nichtnegative Abweichungen erwartet')


def mix_bank_outcomes(draws, weights, rng):
    labels=list(draws)
    if set(weights)!=set(labels):raise ValueError('Bankgewichte müssen genau die verfügbaren Aktionen abdecken')
    p=np.asarray([weights[label] for label in labels],dtype=float)
    if not np.isfinite(p).all() or np.any(p<0) or not np.isclose(p.sum(),1):
        raise ValueError('Bankgewichte müssen eine Wahrscheinlichkeitsverteilung bilden')
    shape=draws[labels[0]].T.shape
    if any(v.T.shape!=shape for v in draws.values()):raise ValueError('Gleiche Maskendimensionen erwartet')
    indices=rng.choice(len(labels),size=shape,p=p)
    pick=lambda name:np.take_along_axis(np.stack([getattr(draws[a],name) for a in labels]),indices[None],axis=0)[0]
    return OutcomeDraws(**{name:pick(name) for name in FIELDS}),indices


def _initialize(checkpoint,catalog,K,process_model,caps,default_cap):
    global MODEL, PROCESS_MODEL, CAPS, DEFAULT_CAP
    MODEL=_load(checkpoint,catalog,K,'shared')
    PROCESS_MODEL,CAPS,DEFAULT_CAP=process_model,caps,default_cap


def _sample(model,process_model,caps,default_cap,job):
    import torch
    from interventions import option_token
    from prescriptive.policies.konformanz_policy import abweichungen,projektion_events,projektion_tokens
    events,option,seed,total,begin,end,horizon=job
    torch.manual_seed(seed)
    model._dropout_draw_slice={'total_draws':total,'indices':list(range(begin,end))}
    try:
        drawn=model.draw_cases([model._encode(events)[:4]],end-begin,first=[option_token(option)],completion_steps=horizon)[0]
        ended=np.asarray(model.last_draw_status['ended'][0],dtype=bool)
    finally:
        model.__dict__.pop('_dropout_draw_slice',None)
    prefix=projektion_events(events)
    out={name:[] for name in FIELDS}
    for suffix in drawn:
        gaps=np.maximum(np.asarray([x[2] for x in suffix],dtype=float),0.)/86400
        limit=np.asarray([caps.get(str(x[0]),default_cap) for x in suffix],dtype=float)
        out['T'].append(float(np.minimum(gaps,limit).sum()))
        out['T_raw'].append(float(gaps.sum()))
        out['capped'].append(int((gaps>limit).sum()))
        out['length'].append(len(suffix))
        out['D'].append(abweichungen(prefix+projektion_tokens([x[0] for x in suffix]),process_model))
    out['truncated']=list(~ended)
    return out


def _evaluate(job):return _sample(MODEL,PROCESS_MODEL,CAPS,DEFAULT_CAP,job)


class CVSampler:
    def __init__(self, checkpoint, process_model, reference, *, catalog=None, K=10, J=30, workers=15,
                 draw_splits=5, horizon=100, seed=42):
        if min(K,J)<2 or min(workers,draw_splits,horizon)<1:raise ValueError('K/J >= 2 und positive Zahlen erwartet')
        self.K,self.J,self.workers,self.draw_splits,self.horizon=K,J,workers,draw_splits,horizon
        catalog=Path(catalog or os.environ.get('PSP_CATALOG')).resolve()
        reference=Path(reference)
        values=json.loads(reference.read_text())
        self.caps={str(k):float(v) for k,v in values['gap_caps_days'].items()}
        self.default_cap=float(values['default_gap_cap_days'])
        self.checkpoint,self.process_model=Path(checkpoint),str(Path(process_model).resolve())
        self.rng=np.random.default_rng(seed)
        self.model=_load(checkpoint,catalog,K,'shared')
        here=Path(__file__)
        self.design={'policy':'cv_erm','K':K,'J':J,'weights_sha256':_sha(self.checkpoint/'last.pt'),
            'model_metadata_sha256':_sha(self.checkpoint/'model.pkl'),'catalog_sha256':_sha(catalog),
            'process_model_sha256':_sha(self.process_model),'cv_reference_sha256':_sha(reference),
            'decoder':'shared','decoder_masks':'shared',
            'mask_scope':'encoder mask fixed per set; one decoder mask per decision for all sets, positions, draws and options',
            'intervention':'forced first decoder label','baseline':'bank mixture at current decision',
            'future_continuation':'learned RCT continuation, not a rollout of the future online policy',
            'completion_horizon':horizon,'require_eos':False,'truncated_scoring':'suffixes without EOS after the horizon are scored as drawn',
            'time_unit':'days','time_cap':'per event type at the largest training gap; scoring only, not fed back',
            'conformance':'alignment deviations of prefix + suffix against the reference model',
            'sampling_source_sha256':_sha(here),'policy_source_sha256':_sha(here.with_name('cv_policy.py')),
            'decoder_backend_sha256':_sha(here.resolve().parents[2]/'estimators/psp_model.py'),
            'mask_backend_sha256':_sha(here.resolve().parents[2]/'estimators/grouped_dropout.py')}
        self.pool=(ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn'),
            initializer=_initialize,initargs=(str(checkpoint),str(catalog),K,self.process_model,self.caps,self.default_cap))
            if workers>1 else None)

    def knows(self,point):return self.model.knows(point)

    def sample(self,point,events,options,time,weights):
        if not options or not self.knows(point):raise SamplingFailure('Unbekannter Punkt oder keine verfügbaren Aktionen')
        seed=int(self.rng.integers(2**31-1))
        n=self.K*self.J
        blocks=[(int(x[0]),int(x[-1])+1) for x in np.array_split(np.arange(n),min(n,self.draw_splits)) if len(x)]
        jobs=[(events,option,seed,n,b,e,self.horizon) for option in options for b,e in blocks]
        rows=(list(self.pool.map(_evaluate,jobs)) if self.pool else
              [_sample(self.model,self.process_model,self.caps,self.default_cap,j) for j in jobs])
        draws={}
        for i,option in enumerate(options):
            selected=rows[i*len(blocks):(i+1)*len(blocks)]
            draws[option]=OutcomeDraws(**{name:np.concatenate([r[name] for r in selected]).reshape(self.K,self.J)
                for name in FIELDS})
        baseline,indices=mix_bank_outcomes(draws,weights,np.random.default_rng([seed,27183]))
        draws[BASELINE]=baseline
        self.last_sampling={'seed':seed,'bank_weights':dict(weights),'bank_action_indices':indices.tolist(),
            'actual_network_suffixes':len(options)*n,'baseline_mixture_suffixes':n,
            'truncated_suffixes':int(sum(np.sum(draws[o].truncated) for o in options)),
            'capped_gaps':int(sum(np.sum(draws[o].capped) for o in options))}
        return draws

    def close(self):
        if self.pool:self.pool.shutdown(wait=True)

    def __enter__(self):return self
    def __exit__(self,*args):self.close()
