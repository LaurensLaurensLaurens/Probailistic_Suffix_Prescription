"""CV/ERM-Policy mit ZZ-TF1 (echter BPIC17-Log, Teacher Forcing 1, Option im Encoder) (2026-12-08).

Nutzer 08.12.: dieselbe CV/ERM-Policy (cv_policy.py) wie für Laurens-1TF1, aber auf dem TF-1-Lauf auf dem echten
BPIC17-Log (ZZ-TF1 weiter51, letzte archivierte Epoche). Unterschiede zu cv_sampler.CVSampler:
- Die Option steckt bei ZZ-TF1 im Encoder (option_as 'encoder'): der Decoder zieht zuerst nur den Abstand des
  Options-Events, dann wird der Prefix mit Options-Event kodiert und der Rest gezogen (PSPModel.option_suffixes_many,
  dieselben Zufallszahlen für alle Optionen). Die Option bleibt erstes Event des Suffix, ihr Abstand zählt zu T.
- Horizont: höchstens `horizon` Events einschließlich des Options-Events (Rest mit completion_steps = horizon - 1);
  ohne EOS gekürzt bewertet wie bei Laurens-1.
- Masken wie bei Laurens-1TF1: K Encoder-Maskensätze, EINE Decoder-Maske je Entscheidung (decoder_masks 'shared'),
  Dropout an; Encoder-Maske je Satz gilt für Prefix und Prefix mit Options-Event (dieselbe Sitzung).
- Referenz (s_T, Abstandsdeckel) aus den Trainingsfällen des echten Logs (ohne die 6.301 Testfälle von ZZ-TF1).
Bewertung (T gedeckelt, T_raw, D ganzer Fall) und Bankmischung unverändert aus cv_sampler.
"""
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from .cv_sampler import FIELDS, OutcomeDraws, mix_bank_outcomes
from .sampler import SamplingFailure, _load, _sha
from .statistics import BASELINE


def _with_horizon(model, horizon):
    """Rest-Ziehung (ohne max_steps/until/stop) auf horizon - 1 Events begrenzen; der erste Schritt (Options-Abstand)
    läuft mit max_steps=1 und bleibt unberührt."""
    if horizon < 2:raise ValueError('Horizont mindestens 2 (Options-Event plus Rest)')
    original=type(model).draw_cases

    def draw_cases(encoded,n,**kwargs):
        if all(kwargs.get(key) is None for key in ('max_steps','completion_steps','until','stop')):
            kwargs['completion_steps']=horizon-1
        return original(model,encoded,n,**kwargs)
    model.draw_cases=draw_cases
    return model


def _load_encoder(checkpoint,catalog,K,horizon):
    model=_load(checkpoint,catalog,K,'shared')
    if not model.option_in_encoder():raise ValueError('Diese Variante erwartet ZZ-TF1 mit option_as encoder')
    if (model.params or {}).get('shared_option_gap') or getattr(model,'rollout',None) is not None:
        raise ValueError('Unabhängige Options-Abstände und kein Rollout erwartet')
    return _with_horizon(model,horizon)


def _initialize(checkpoint,catalog,K,horizon,process_model,caps,default_cap):
    global MODEL, PROCESS_MODEL, CAPS, DEFAULT_CAP
    MODEL=_load_encoder(checkpoint,catalog,K,horizon)
    PROCESS_MODEL,CAPS,DEFAULT_CAP=process_model,caps,default_cap


def _sample(model,process_model,caps,default_cap,job):
    import torch
    from interventions import option_token
    from prescriptive.policies.konformanz_policy import abweichungen,projektion_events,projektion_tokens
    point,events,option,now,seed,total,begin,end=job
    torch.manual_seed(seed)
    model._dropout_draw_slice={'total_draws':total,'indices':list(range(begin,end))}
    try:
        results,_=model.option_suffixes_many(SimpleNamespace(**point),[events],[option],now,end-begin)
        drawn=results[0][0]
        ended=np.asarray(model.last_draw_status['ended'][0],dtype=bool)
    finally:
        model.__dict__.pop('_dropout_draw_slice',None)
    if len(drawn)!=end-begin or len(ended)!=end-begin:raise SamplingFailure('Unerwartete Zahl gezogener Suffixe')
    token=option_token(option)
    if any(not suffix or str(suffix[0][0])!=token for suffix in drawn):
        raise SamplingFailure(f'Erstes Suffix-Event ist nicht die Option {token}')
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


class EncoderCVSampler:
    """Wie CVSampler (gleiche Schnittstelle für CVPolicy), Ziehung über option_suffixes_many (Option im Encoder)."""
    def __init__(self, checkpoint, process_model, reference, *, catalog=None, K=10, J=30, workers=14,
                 draw_splits=7, horizon=100, seed=42):
        if min(K,J)<2 or min(workers,draw_splits)<1 or horizon<2:raise ValueError('K/J >= 2, Horizont >= 2 erwartet')
        self.K,self.J,self.workers,self.draw_splits,self.horizon=K,J,workers,draw_splits,horizon
        catalog=Path(catalog or os.environ.get('PSP_CATALOG')).resolve()
        reference=Path(reference)
        values=json.loads(reference.read_text())
        self.caps={str(k):float(v) for k,v in values['gap_caps_days'].items()}
        self.default_cap=float(values['default_gap_cap_days'])
        self.checkpoint,self.process_model=Path(checkpoint).resolve(),str(Path(process_model).resolve())
        reference=reference.resolve()
        self.rng=np.random.default_rng(seed)
        self.failures_in_row=0
        self.model=_load_encoder(str(self.checkpoint),catalog,K,horizon)
        here=Path(__file__)
        self.design={'policy':'cv_erm','model':'ZZ-TF1 (real BPIC17 log, teacher forcing 1, option in encoder)','K':K,'J':J,
            'weights_sha256':_sha(self.checkpoint/'last.pt'),'model_metadata_sha256':_sha(self.checkpoint/'model.pkl'),
            'catalog_sha256':_sha(catalog),'process_model_sha256':_sha(self.process_model),'cv_reference_sha256':_sha(reference),
            'decoder':'shared','decoder_masks':'shared',
            'mask_scope':'encoder mask fixed per set (prefix and prefix with option event); one decoder mask per decision '
                         'for all sets, positions, draws and options',
            'intervention':'option as last encoder event; its gap drawn by the decoder under the option token',
            'baseline':'bank mixture at current decision',
            'future_continuation':'learned continuation of the real log, not a rollout of the future online policy',
            'completion_horizon':horizon,'horizon_includes_option_event':True,'require_eos':False,
            'truncated_scoring':'suffixes without EOS after the horizon are scored as drawn',
            'time_unit':'days','time_cap':'per event type at the largest gap in the real training log; scoring only, not fed back',
            'conformance':'alignment deviations of prefix + suffix against the reference model',
            'sampling_source_sha256':_sha(here),'policy_source_sha256':_sha(here.with_name('cv_policy.py')),
            'shared_sampling_source_sha256':_sha(here.with_name('cv_sampler.py')),
            'decoder_backend_sha256':_sha(here.resolve().parents[2]/'estimators/psp_model.py'),
            'mask_backend_sha256':_sha(here.resolve().parents[2]/'estimators/grouped_dropout.py')}
        self.pool=(ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn'),
            initializer=_initialize,initargs=(str(self.checkpoint),str(catalog),K,horizon,self.process_model,self.caps,self.default_cap))
            if workers>1 else None)

    def knows(self,point):return self.model.knows(point)

    def sample(self,point,events,options,time,weights):
        if not options or not self.knows(point):raise SamplingFailure('Unbekannter Punkt oder keine verfügbaren Aktionen')
        if point.kind!='control_flow':raise SamplingFailure('Nur Kontrollflusspunkte')
        seed=int(self.rng.integers(2**31-1))
        n=self.K*self.J
        blocks=[(int(x[0]),int(x[-1])+1) for x in np.array_split(np.arange(n),min(n,self.draw_splits)) if len(x)]
        spec={'name':point.name,'kind':point.kind,'activity':point.activity,'lifecycle':point.lifecycle,'options':tuple(point.options)}
        jobs=[(spec,events,option,float(time),seed,n,b,e) for option in options for b,e in blocks]
        try:
            rows=(list(self.pool.map(_evaluate,jobs)) if self.pool else
                  [_sample(self.model,self.process_model,self.caps,self.default_cap,j) for j in jobs])
        except Exception as error:  # Ziehfehler eines Falls: Bank entscheidet; fünf in Folge = systematisch, Lauf abbrechen
            self.failures_in_row+=1
            if self.failures_in_row>=5:raise RuntimeError(f'Fünf Ziehfehler in Folge, zuletzt {error!r}') from error
            if isinstance(error,SamplingFailure):raise
            raise SamplingFailure(f'{type(error).__name__}: {error}') from error
        self.failures_in_row=0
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


def build_checkpoint(archive_epoch,reference_model,target):
    """Auswertbaren Checkpoint-Ordner (model.pkl + last.pt) aus einer archivierten Epoche des ZZ-TF1-Weitertrainings bauen:
    Metadaten des Archivs, option_as 'encoder', Testfälle von ZZ-TF1 (wie begleiter_weiter51.build)."""
    import shutil
    from prescriptive.estimators.psp_model import PSPModel
    archive_epoch,target=Path(archive_epoch),Path(target)
    snapshot=json.loads((archive_epoch/'snapshot.json').read_text())
    for name in ('last.pt','model.pkl'):
        if _sha(archive_epoch/name)!=snapshot['sha256'][name]:raise ValueError(f'Archiv-Hash von {name} passt nicht')
    target.mkdir(parents=True,exist_ok=False)
    shutil.copy2(archive_epoch/'last.pt',target/'last.pt')
    model=PSPModel.load(str(archive_epoch/'model.pkl'))
    model.params['option_as']='encoder'
    reference=PSPModel.load(str(reference_model))
    model.test_cases,model.trained_on=reference.test_cases,{'echter Log':'bpic17','outcome':'durchlaufzeit'}
    if not (model.counters() and model.time_on_event() and len(model.test_cases)==6301):
        raise ValueError('ZZ-TF1 erwartet Zähler, Zeit je Event und 6.301 Testfälle')
    model.net=None
    model.save(str(target/'model.pkl'))
    info={'archive_epoch':str(archive_epoch),'training_epoch':snapshot['epoch'],'teacher_forcing':snapshot['teacher_forcing'],
          'zz_tf1_epoch':21+int(snapshot['epoch']),'archive_sha256':snapshot['sha256'],
          'sha256':{'last.pt':_sha(target/'last.pt'),'model.pkl':_sha(target/'model.pkl')},
          'test_cases_from':str(reference_model),'option_as':'encoder'}
    (target/'snapshot.json').write_text(json.dumps(info,indent=2))
    return info


def real_training_reference(test_cases_from):
    """s_T und Abstandsdeckel aus den Trainingsfällen des echten BPIC17-Logs (ohne die Testfälle von ZZ-TF1).
    s_T: mittlere Restzeit beim ersten Besuch je Fall und Kontrollflusspunkt (Entscheidungs-Event, direkt danach eine
    Option, wie der Simulator die Policy fragt). Deckel: größter Abstand vor einem Event dieses Typs (Aktivität|Lifecycle)."""
    import pandas as pd
    from prescriptive.helpers.datasets import add_paths,load_dataset
    add_paths()
    import interventions
    from preprocessing import preprocess
    from prescriptive.estimators.psp_model import PSPModel
    raw,_,_=load_dataset('bpic17')
    log=preprocess('bpic17',raw,verbose=False)
    del raw
    held_out=set(map(str,PSPModel.load(str(test_cases_from)).test_cases))
    log=log[~log['case:concept:name'].astype(str).isin(held_out)].copy()
    log['t']=pd.to_datetime(log['time:timestamp'],utc=True).astype('int64')/1e9
    log=log.sort_values(['case:concept:name','t'],kind='stable')
    log['lc']=log['lifecycle:transition'].astype(str) if 'lifecycle:transition' in log else 'complete'
    log['token']=log['concept:name'].astype(str)+'|'+log['lc']
    log['gap']=log.groupby('case:concept:name')['t'].diff()/86400
    gaps=log.dropna(subset=['gap'])
    caps={token:float(value) for token,value in gaps.groupby('token')['gap'].max().items()}
    points=[p for p in interventions.choice_points('bpic17') if p.kind=='control_flow']
    remaining,by_point=[],{}
    for case,part in log.groupby('case:concept:name',sort=False):
        tokens=part['token'].tolist();times=part['t'].to_numpy();end=times[-1]
        for point in points:
            decision=f'{point.activity}|{point.lifecycle}'
            options={interventions.option_token(o) for o in point.options}
            for i in range(len(tokens)-1):
                if tokens[i]==decision and tokens[i+1] in options:
                    value=(end-times[i])/86400
                    remaining.append(value);by_point.setdefault(point.name,[]).append(value)
                    break
    return {'time_scale_days':float(np.mean(remaining)),'time_scale_definition':
            'mean remaining time at the first visit of each control-flow decision point per case (decision event directly '
            'followed by one of its options), real BPIC17 training cases (ZZ-TF1 test cases excluded)',
        'time_scale_decisions':len(remaining),
        'time_scale_by_point':{k:{'n':len(v),'mean_days':float(np.mean(v))} for k,v in by_point.items()},
        'gap_caps_days':caps,'default_gap_cap_days':float(max(caps.values())),
        'gap_cap_definition':'largest observed gap before an event of this type (activity|lifecycle) in the real BPIC17 '
            'training cases; unknown types use the overall largest gap',
        'cases':int(log['case:concept:name'].nunique()),'excluded_test_cases':len(held_out),
        'catalog':str(interventions.CANDIDATES_FILE),'source':'load_dataset(bpic17) + preprocess'}
