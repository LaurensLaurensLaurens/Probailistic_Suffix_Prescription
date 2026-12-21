"""CV/ERM-Policy (Nutzerentwurf 2026-12-07/08): epistemische Unsicherheit entscheidet, ob das Modell entscheiden
darf, aleatorische, wie vorsichtig bewertet wird, Conformance, welches Ziel zählt.

Je Entscheidung und Option K=10 Encoder-Masken × J=30 Suffixe, eine Decoder-Maske je Entscheidung (cv_sampler).
Zielgrößen je Suffix: T = Restdurchlaufzeit in Tagen (Summe der Abstände, je Event-Typ beim größten Abstand im
Trainingslog gedeckelt), D = Abweichungen des ganzen Falls (Präfix + Suffix) vom Referenzmodell.

Je Zielgröße Y (K×J):
  μ = Mittel über alle 300; U_alea = Mittel der Varianzen je Maske (ddof 0); U_epi roh = Varianz der Maskenmittel
  (ddof 0); U_epi korrigiert = Varianz der Maskenmittel (ddof 1) − mittlere Varianz je Maske (ddof 1) / J, bei 0
  abgeschnitten (grouped_statistics, um das Ziehungsrauschen bereinigt). CV = σ / |μ| (T) bzw. σ / max(|μ|, 1) (D).
Phase 1: Option raus, wenn CV_epi,T > 0,3 oder CV_epi,D > 0,3 (Standard: korrigiert; roh steht im Audit). Keine
  Option übrig → Enthaltung, die Bank entscheidet.
Phase 2: je Zielgröße V = μ, wenn CV_alea ≤ 0,3, sonst ERM über alle 300 Suffixe:
  ERM = s/γ · ln(1/300 · Σ exp(γ·Y/s)), γ = 0,2, s_T = mittlere Restzeit im Training am ersten Besuch der
  Entscheidungspunkte, s_D = 1.
Phase 3: Kandidaten = gültige Optionen + Bank (Mischung derselben 300 Plätze nach Bankgewichten, nicht gefiltert).
  Mit V_D ≤ 2: kleinstes V_T; sonst kleinstes V_D. Gleichstand: Bank, unter Optionen die erste. Gewinnt die Bank,
  greift die Policy nicht ein.
"""
from collections import Counter
from dataclasses import asdict, dataclass
import glob
import json
import math
from pathlib import Path

import numpy as np
from scipy.special import logsumexp

from prescriptive.estimators.grouped_dropout import grouped_statistics

from .policy import _VisitGuard
from .sampler import SamplingFailure
from .statistics import BASELINE


@dataclass(frozen=True)
class CVConfig:
    time_scale_days: float
    epi_threshold: float = .3
    alea_threshold: float = .3
    conformance_limit: float = 2.
    deviation_epsilon: float = 1.
    deviation_scale: float = 1.
    gamma: float = .2
    epi_estimator: str = 'corrected'

    def __post_init__(self):
        for name in ('time_scale_days','epi_threshold','alea_threshold','deviation_epsilon','deviation_scale','gamma'):
            value=getattr(self,name)
            if not math.isfinite(value) or value<=0:raise ValueError(f'{name} muss endlich und positiv sein')
        if not math.isfinite(self.conformance_limit) or self.conformance_limit<0:
            raise ValueError('conformance_limit muss endlich und nichtnegativ sein')
        if self.epi_estimator not in ('corrected','raw'):raise ValueError("epi_estimator muss 'corrected' oder 'raw' sein")


def uncertainty(values, epsilon=0.):
    """Zerlegung einer K×J-Matrix (Masken × Suffixe) nach Entwurf, dazu die rauschbereinigte epistemische Varianz."""
    y=np.asarray(values,dtype=float)
    if y.ndim!=2 or min(y.shape)<2 or not np.isfinite(y).all():raise ValueError('Endliche K×J-Matrix mit K,J >= 2 erwartet')
    k,j=y.shape
    mean=float(y.mean())
    alea=float(y.var(axis=1,ddof=0).mean())
    epi_raw=float(y.mean(axis=1).var(ddof=0))
    grouped=grouped_statistics(y.reshape(-1),k)
    epi_corrected=float(grouped['epistemic_variance'])
    denominator=max(abs(mean),epsilon)
    cv=lambda variance:float(math.sqrt(variance)/denominator) if denominator>0 else 0.
    return {'K':k,'J':j,'mean':mean,'alea_var':alea,'epi_var_raw':epi_raw,'epi_var_corrected':epi_corrected,
        'epi_var_corrected_unclipped':float(grouped['epistemic_variance_unclipped']),
        'total_var':float(y.var(ddof=0)),'alea_std':math.sqrt(alea),'epi_std_raw':math.sqrt(epi_raw),
        'epi_std_corrected':math.sqrt(epi_corrected),'denominator':denominator,
        'alea_cv':cv(alea),'epi_cv_raw':cv(epi_raw),'epi_cv_corrected':cv(epi_corrected)}


def entropic_risk(values, scale, gamma):
    """ERM über alle Ziehungen in der Einheit der Zielgröße: s/γ · ln(Mittel exp(γ·Y/s))."""
    y=np.asarray(values,dtype=float).reshape(-1)
    return float(scale/gamma*(logsumexp(gamma*y/scale)-math.log(len(y))))


def valuation(values, stats, scale, config):
    erm=entropic_risk(values,scale,config.gamma)
    if stats['alea_cv']>config.alea_threshold:return erm,'erm',erm
    return stats['mean'],'mean',erm


def summarize(draws, config):
    t=uncertainty(draws.T,0.)
    d=uncertainty(draws.D,config.deviation_epsilon)
    v_t,m_t,erm_t=valuation(draws.T,t,config.time_scale_days,config)
    v_d,m_d,erm_d=valuation(draws.D,d,config.deviation_scale,config)
    key='epi_cv_corrected' if config.epi_estimator=='corrected' else 'epi_cv_raw'
    return {'T':t,'D':d,'V_T':v_t,'V_T_method':m_t,'ERM_T':erm_t,'V_D':v_d,'V_D_method':m_d,'ERM_D':erm_d,
        'epi_cv_T':t[key],'epi_cv_D':d[key],'mean_T_uncapped':float(np.mean(draws.T_raw)),
        'p_conform':float(np.mean(draws.D==0)),'truncated_suffixes':int(np.sum(draws.truncated)),
        'capped_suffixes':int(np.sum(draws.capped>0)),'capped_gaps':int(np.sum(draws.capped)),
        'capped_days':float(np.sum(draws.T_raw-draws.T)),'capped_suffixes_over_1d':int(np.sum(draws.T_raw-draws.T>1.)),
        'mean_length':float(np.mean(draws.length))}


def decide_cv(point, draws, options, config):
    if BASELINE not in draws:raise ValueError('Bank-Baseline fehlt')
    if set(options)-set(draws):raise ValueError('Ziehungen fehlen für verfügbare Optionen')
    summaries={label:summarize(draws[label],config) for label in [*options,BASELINE]}
    excluded,valid={},[]
    for label in options:
        reasons=[]
        if summaries[label]['epi_cv_T']>config.epi_threshold:reasons.append('epistemic_time')
        if summaries[label]['epi_cv_D']>config.epi_threshold:reasons.append('epistemic_conformance')
        if reasons:excluded[label]=reasons
        else:valid.append(label)
    record={'point':point,'options':list(options),'summaries':summaries,'excluded':excluded,'valid':valid,
        'config':asdict(config),'selected':None,'best':None,'optimization':None,'conformance_feasible':[]}
    if not valid:
        record['reason']='abstention'
        return record
    candidates=[*valid,BASELINE]
    order={label:i for i,label in enumerate(candidates)}
    feasible=[c for c in candidates if summaries[c]['V_D']<=config.conformance_limit]
    if feasible:
        optimization,pool,target='time',feasible,'V_T'
    else:
        optimization,pool,target='conformance',candidates,'V_D'
    best=min(pool,key=lambda c:(summaries[c][target],c!=BASELINE,order[c]))
    selected=None if best==BASELINE else best
    record.update(best=best,selected=selected,optimization=optimization,conformance_feasible=feasible,
        reason='intervene' if selected is not None else 'bank_best',
        gain_V_T=summaries[BASELINE]['V_T']-summaries[best]['V_T'],
        gain_V_D=summaries[BASELINE]['V_D']-summaries[best]['V_D'])
    return record


def rates(counters):
    """Kennzahlen aus Abschnitt 8 des Entwurfs (Anteile in [0,1])."""
    c=Counter(counters)
    share=lambda a,b:(c[a]/c[b]) if c[b] else None
    decided=c['evaluated_decisions']-c['abstentions']-c['sampling_fallbacks']
    return {'decision_points':c['evaluated_decisions'],'options_evaluated':c['options_evaluated'],
        'options_excluded_epistemic':c['options_excluded_epistemic'],
        'epistemic_exclusion_rate':share('options_excluded_epistemic','options_evaluated'),
        'abstentions':c['abstentions'],'abstention_rate':share('abstentions','evaluated_decisions'),
        'erm_activation_rate_time':share('valid_options_erm_time','valid_options'),
        'erm_activation_rate_conformance':share('valid_options_erm_conformance','valid_options'),
        'time_optimization_rate':(c['optimization_time']/decided) if decided else None,
        'conformance_optimization_rate':(c['optimization_conformance']/decided) if decided else None,
        'intervention_rate':share('interventions','evaluated_decisions'),
        'bank_best_rate':share('bank_best','evaluated_decisions'),
        'truncated_suffix_rate':share('truncated_suffixes','suffixes'),
        'capped_suffix_rate':share('capped_suffixes','suffixes'),
        'capped_over_1d_suffix_rate':share('capped_suffixes_over_1d','suffixes'),
        'mean_capped_days_per_suffix':share('capped_days_total','suffixes')}


class CVPolicy(_VisitGuard):
    """Online-Policy nach dem CV/ERM-Entwurf; Rückfall und Vergleichsarm ist die Bank."""
    def __init__(self,sampler,config,*,first_only=('angebot_nachlegen',)):
        super().__init__(sampler,first_only,'bank')
        self.config=config
        self.raw_draws=[]

    def choose(self,point,case,options,time,engine):
        if not self._enter(point,case):return None
        if len(options)<2:
            self.counters['single_option_fallback']+=1
            return None
        self.counters['evaluated_decisions']+=1
        context={'case':str(case.case_id),'point':point.name,'time':float(time),
            'visit':self.visits[(str(case.case_id),point.name)],'baseline':'bank'}
        try:
            draws,weights=self._draw(point,case,options,time,engine)
            record=decide_cv(point.name,draws,list(options),self.config)
            record.update(context,bank_weights=weights,sampling=self.sampler.last_sampling,raw_index=len(self.raw_draws))
            self.raw_draws.append(draws)
        except SamplingFailure as error:
            record={**context,'selected':None,'reason':'sampling_failed','detail':str(error)}
            self.counters['sampling_fallbacks']+=1
        self._count(record,options)
        record['applied']=record.get('selected')
        self.audit.append(record)
        return record.get('selected')

    def _count(self,record,options):
        # capped_suffix_rate zählt auch Kürzungen um Minuten (Events, die im Training praktisch sofort folgen);
        # aussagekräftig sind capped_over_1d_suffix_rate und mean_capped_days_per_suffix.
        c=self.counters
        if 'summaries' not in record:return
        c['options_evaluated']+=len(options)
        excluded=record['excluded']
        c['options_excluded_epistemic']+=len(excluded)
        c['options_excluded_epistemic_time']+=sum('epistemic_time' in r for r in excluded.values())
        c['options_excluded_epistemic_conformance']+=sum('epistemic_conformance' in r for r in excluded.values())
        c['decisions_with_exclusion']+=int(bool(excluded))
        c['abstentions']+=int(record['reason']=='abstention')
        c['valid_options']+=len(record['valid'])
        c['valid_options_erm_time']+=sum(record['summaries'][v]['V_T_method']=='erm' for v in record['valid'])
        c['valid_options_erm_conformance']+=sum(record['summaries'][v]['V_D_method']=='erm' for v in record['valid'])
        c['optimization_time']+=int(record['optimization']=='time')
        c['optimization_conformance']+=int(record['optimization']=='conformance')
        c['interventions']+=int(record['selected'] is not None)
        c['bank_best']+=int(record['reason']=='bank_best')
        for label in options:
            s=record['summaries'][label]
            c['suffixes']+=s['T']['K']*s['T']['J']
            c['truncated_suffixes']+=s['truncated_suffixes']
            c['capped_suffixes']+=s['capped_suffixes']
            c['capped_gaps']+=s['capped_gaps']
            c['capped_days_total']+=s['capped_days']
            c['capped_suffixes_over_1d']+=s['capped_suffixes_over_1d']

    def save_audit(self,directory):
        path=Path(directory);path.mkdir(parents=True,exist_ok=True)
        (path/'decisions.json').write_text(json.dumps(self.audit,ensure_ascii=False,indent=2,allow_nan=False))
        (path/'counters.json').write_text(json.dumps({'counters':dict(self.counters),'rates':rates(self.counters)},indent=2))
        arrays,index={},[]
        for i,variants in enumerate(self.raw_draws):
            for j,(label,draws) in enumerate(variants.items()):
                key=f'decision_{i:06d}_variant_{j}'
                for name in ('T','D','T_raw','truncated','capped','length'):arrays[f'{key}_{name}']=getattr(draws,name)
                index.append({'raw_index':i,'variant':label,'array_prefix':key})
        np.savez_compressed(path/'draws.npz',**arrays)
        (path/'draw_index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2))


def training_reference(data_dir):
    """s_T und Abstandsdeckel je Event-Typ aus dem Trainingslog (v5 RCT60k; der Trainings-/Testschnitt von
    Laurens-1 ist im Checkpoint nicht gespeichert, daher alle Fälle)."""
    import pandas as pd
    data_dir=Path(data_dir)
    log=pd.read_pickle(data_dir/'log_raw.pkl')[['case:concept:name','concept:name','lifecycle:transition','time:timestamp']]
    log['t']=pd.to_datetime(log['time:timestamp'],utc=True).astype('int64')/1e9
    log=log.sort_values(['case:concept:name','t'],kind='stable')
    log['gap']=log.groupby('case:concept:name')['t'].diff()/86400
    log['token']=log['concept:name'].astype(str)+'|'+log['lifecycle:transition'].astype(str)
    gaps=log.dropna(subset=['gap'])
    caps={token:float(value) for token,value in gaps.groupby('token')['gap'].max().items()}
    ends=log.groupby('case:concept:name')['t'].max()
    choices=pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(str(data_dir/'run*_choices.pkl')))])
    choices=choices[choices.kind=='control_flow'].drop_duplicates(['case','point'])
    choices=choices[choices.case.isin(ends.index)]
    remaining=(choices.case.map(ends)-choices.time)/86400
    return {'time_scale_days':float(remaining.mean()),'time_scale_definition':
            'mean remaining time at the first visit of each decision point per case, all v5 RCT60k cases',
        'time_scale_decisions':int(len(remaining)),'gap_caps_days':caps,'default_gap_cap_days':float(max(caps.values())),
        'gap_cap_definition':'largest observed gap before an event of this type (activity|lifecycle) in the v5 RCT60k log; '
            'unknown types use the overall largest gap','cases':int(log['case:concept:name'].nunique()),
        'source':str(data_dir)}
