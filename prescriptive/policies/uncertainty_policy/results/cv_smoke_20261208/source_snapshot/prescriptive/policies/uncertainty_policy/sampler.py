"""Gemeinsamer Laurens-1-Decoder: Aktionen im ersten Schritt erzwingen.

Parallelisierung über Aktionen und Ziehungsblöcke; dieselben globalen Zeilen-
und Maskenindizes wie beim gruppierten Sampler. Die Bank-Baseline ist eine
Mischung derselben bedingten Ziehungen nach der normalen Bankentscheidung.

Decoder-Masken (seit 2026-12-07 Standard 'per_position'): je Maskensatz eine
Encoder-Maske und eine vorab festgelegte Decoder-Maske je Suffix-Position, für
alle J Suffixe und alle Aktionen des Satzes gleich. 'per_suffix' = bisheriges
Verhalten (eine Decoder-Maske für alle Positionen).
"""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import multiprocessing
from pathlib import Path
import os
import sys

import numpy as np

from .statistics import BASELINE, VariantDraws, mix_bank


class SamplingFailure(RuntimeError):
    pass


def _sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def _load(checkpoint, catalog, K, decoder_masks='per_position'):
    import contextlib
    import io
    root=Path(__file__).resolve().parents[3]
    if catalog is not None:os.environ['PSP_CATALOG']=str(catalog)
    os.environ['CUDA_VISIBLE_DEVICES']=''
    for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[key]='1'
    sys.path[:0]=[str(root),str(root/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from interventions import CANDIDATES_FILE
    if Path(CANDIDATES_FILE).resolve()!=Path(catalog).resolve():
        raise ValueError('PSP_CATALOG muss vor dem ersten Import der Simulator-Interventionen gesetzt werden')
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    with contextlib.redirect_stdout(io.StringIO()):
        model=PSPModel.load_checkpoint(str(checkpoint))
    if getattr(model.net,'time_decoder',None) is not None:
        raise ValueError('Diese Policy-Variante erwartet Laurens-1 mit gemeinsamem Decoder')
    if not model.time_on_event():raise ValueError('Zeitkopf muss auf das aktuelle Event bedingt sein')
    if any(getattr(model,name,None) for name in ('transition_rules','work_state_constraints','conditional_gaps')):
        raise ValueError('Diese Variante verwendet den unveränderten Laurens-1-Sampler ohne zusätzliche Übergangsmasken/Kalibrierköpfe')
    model.params.update(keyed_noise=True,fixed_dropout_masks={'groups':K,'decoder_masks':decoder_masks},track_completion=True)
    model.set_threads(1)
    return model


def _initialize(checkpoint,catalog,K,process_model,decoder_masks='per_position'):
    global MODEL, PROCESS_MODEL
    MODEL=_load(checkpoint,catalog,K,decoder_masks)
    PROCESS_MODEL=process_model


def _sample(model,process_model,job):
    import torch
    from interventions import option_token
    from prescriptive.policies.konformanz_policy import abweichungen,projektion_events,projektion_tokens
    events,option,seed,total,begin,end,horizon=job
    torch.manual_seed(seed)
    model._dropout_draw_slice={'total_draws':total,'indices':list(range(begin,end))}
    try:
        drawn=model.draw_cases([model._encode(events)[:4]],end-begin,
            first=[option_token(option)],completion_steps=horizon)[0]
        ended=np.asarray(model.last_draw_status['ended'][0],dtype=bool)
        if not ended.all():
            return None,None,int((~ended).sum())
        prefix=projektion_events(events)
        C=np.asarray([abweichungen(prefix+projektion_tokens([x[0] for x in suffix]),process_model)==0
            for suffix in drawn],dtype=float)
        T=np.asarray([sum(max(x[2],0.) for x in suffix)/86400 for suffix in drawn],dtype=float)
        return C,T,0
    finally:
        model.__dict__.pop('_dropout_draw_slice',None)


def _evaluate(job):return _sample(MODEL,PROCESS_MODEL,job)


class Laurens1Sampler:
    def __init__(self, checkpoint, process_model, *, catalog=None, K=10, J=30,
                 workers=15, draw_splits=5, horizon=512, seed=42, decoder_masks='per_position'):
        if min(K,J)<2 or min(workers,draw_splits,horizon)<1:
            raise ValueError('K/J >= 2 und positive Prozess-/Block-/Längenzahlen erwartet')
        if decoder_masks not in ('per_suffix','per_position'):
            raise ValueError("decoder_masks muss 'per_suffix' oder 'per_position' sein")
        self.decoder_masks=decoder_masks
        self.K,self.J,self.workers,self.draw_splits,self.horizon=K,J,workers,draw_splits,horizon
        catalog=Path(catalog or os.environ.get('PSP_CATALOG') or Path(__file__).resolve().parents[2]/'catalog.yaml').resolve()
        self.checkpoint,self.process_model=Path(checkpoint),str(Path(process_model).resolve())
        self.rng=np.random.default_rng(seed)
        self.model=_load(checkpoint,catalog,K,decoder_masks)
        self.design={'K':K,'J':J,'weights_sha256':_sha(self.checkpoint/'last.pt'),
            'model_metadata_sha256':_sha(self.checkpoint/'model.pkl'),
            'catalog_sha256':_sha(catalog),
            'process_model_sha256':_sha(self.process_model),'decoder':'shared',
            **({'mask_scope':'fixed encoder per set; fixed decoder mask per suffix position per set; shared by all draws and variants',
                'decoder_masks':'per_position'} if decoder_masks=='per_position' else
               {'mask_scope':'fixed encoder and decoder across all suffix steps and variants'}),
            'intervention':'forced first decoder label','baseline':'bank mixture at current decision',
            'future_continuation':'learned RCT continuation, not a rollout of the future online policy',
            'completion_horizon':horizon,'require_eos':True,'time_unit':'days',
            'sampling_version':'laurens1-uncertainty-first-step-v2-decoder-per-position' if decoder_masks=='per_position'
                else 'laurens1-uncertainty-first-step-v1',
            'policy_sampling_source_sha256':_sha(Path(__file__)),
            'baseline_source_sha256':_sha(Path(__file__).with_name('baseline.py')),
            'statistics_source_sha256':_sha(Path(__file__).with_name('statistics.py')),
            'decoder_backend_sha256':_sha(Path(__file__).resolve().parents[2]/'estimators/psp_model.py'),
            'mask_backend_sha256':_sha(Path(__file__).resolve().parents[2]/'estimators/grouped_dropout.py'),
            'conformance_entropy':'finite-J plug-in','time_variance':'within/group mean with A/J correction'}
        self.pool=(ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn'),
            initializer=_initialize,initargs=(str(checkpoint),str(catalog) if catalog else None,K,self.process_model,decoder_masks))
            if workers>1 else None)

    def knows(self,point):return self.model.knows(point)

    def sample(self,point,events,options,time,weights):
        if not options or not self.knows(point):raise SamplingFailure('Unbekannter Punkt oder keine verfügbaren Aktionen')
        seed=int(self.rng.integers(2**31-1))
        n=self.K*self.J
        blocks=[(int(x[0]),int(x[-1])+1) for x in np.array_split(np.arange(n),min(n,self.draw_splits)) if len(x)]
        jobs=[(events,option,seed,n,b,e,self.horizon) for option in options for b,e in blocks]
        rows=list(self.pool.map(_evaluate,jobs)) if self.pool else [_sample(self.model,self.process_model,j) for j in jobs]
        incomplete=sum(row[2] for row in rows)
        if incomplete:
            raise SamplingFailure(f'{incomplete} Suffixe erreichen EOS nicht innerhalb von {self.horizon} Schritten; keine verkürzte Zeitbewertung')
        draws={}
        for i,option in enumerate(options):
            selected=rows[i*len(blocks):(i+1)*len(blocks)]
            draws[option]=VariantDraws(np.concatenate([r[0] for r in selected]).reshape(self.K,self.J),
                np.concatenate([r[1] for r in selected]).reshape(self.K,self.J))
        baseline,indices=mix_bank(draws,weights,np.random.default_rng([seed,27183]))
        draws[BASELINE]=baseline
        self.last_sampling={'seed':seed,'bank_weights':dict(weights),'bank_action_indices':indices.tolist(),
            'actual_network_suffixes':len(options)*n,'baseline_mixture_suffixes':n,'complete':True}
        return draws

    def close(self):
        if self.pool:self.pool.shutdown(wait=True)

    def __enter__(self):return self
    def __exit__(self,*args):self.close()
