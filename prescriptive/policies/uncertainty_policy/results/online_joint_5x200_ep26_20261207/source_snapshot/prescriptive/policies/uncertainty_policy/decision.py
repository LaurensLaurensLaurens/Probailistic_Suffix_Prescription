"""Bankvergleich für Zeitoptimierung oder gemeinsame Verbesserung beider Ziele."""
from dataclasses import dataclass

from .contrast import paired_joint_contrast
from .statistics import BASELINE, paired_metric_mc_se


@dataclass(frozen=True)
class DecisionConfig:
    delta_days: float = 0.
    upper_quantile: float = .9
    conformance_quantile: float = .8
    min_p_conform: float | None = None
    max_p_conform_drop: float | None = None
    # Optional; der vorgelegte Plan hat nur die praktische Marge delta.
    contrast_mc_se_multiplier: float = 0.
    # Expliziter Modus erhält die Reproduzierbarkeit der bisherigen Zeit-Policy.
    objective: str = 'time'
    min_conformance_gain: float = 0.
    time_tie_days: float = 0.

    def __post_init__(self):
        import math
        if not math.isfinite(self.delta_days) or self.delta_days<0:
            raise ValueError('delta_days muss endlich und nichtnegativ sein')
        if not 0<self.upper_quantile<1 or not 0<self.conformance_quantile<1:
            raise ValueError('Quantile müssen in (0,1) liegen')
        if self.min_p_conform is not None and not 0<=self.min_p_conform<=1:
            raise ValueError('min_p_conform muss in [0,1] liegen')
        if self.max_p_conform_drop is not None and not 0<=self.max_p_conform_drop<=1:
            raise ValueError('max_p_conform_drop muss in [0,1] liegen')
        if not math.isfinite(self.contrast_mc_se_multiplier) or self.contrast_mc_se_multiplier<0:
            raise ValueError('Nichtnegativer MC-Multiplikator erwartet')
        if self.objective not in ('time','joint'):
            raise ValueError('objective muss time oder joint sein')
        if not math.isfinite(self.min_conformance_gain) or not 0<=self.min_conformance_gain<=1:
            raise ValueError('min_conformance_gain muss in [0,1] liegen')
        if not math.isfinite(self.time_tie_days) or self.time_tie_days<0:
            raise ValueError('time_tie_days muss endlich und nichtnegativ sein')
        if self.objective=='time' and (self.min_conformance_gain or self.time_tie_days):
            raise ValueError('Gemeinsame Mindestvorteile/Zeitgleichstand erfordern objective=joint')

    @classmethod
    def joint(cls, **overrides):
        return cls(**{'objective':'joint','delta_days':.5,'min_conformance_gain':.02,
            'max_p_conform_drop':0.,'contrast_mc_se_multiplier':1.,'time_tie_days':.05,
            **overrides})


def _decide_joint(record, draws, summaries, candidates, config):
    """Beide Margen je Option prüfen, anschließend unter zulässigen Optionen wählen."""
    contrasts, feasible = {}, []
    for variant in candidates:
        contrast = paired_joint_contrast(draws[variant],draws[BASELINE],config.contrast_mc_se_multiplier)
        contrast.update(required_gain_conformance=config.min_conformance_gain,
            required_gain_days=config.delta_days)
        contrasts[variant] = contrast
        reasons = []
        # Kleine Toleranz ausschließlich für Gleitkommadarstellung an der Grenze.
        if contrast['lower_mc_gain_conformance']+1e-12<config.min_conformance_gain:
            reasons.append('insufficient_conformance_gain')
        if contrast['lower_mc_gain_days']+1e-12<config.delta_days:
            reasons.append('insufficient_time_gain')
        if reasons:
            record['rejected'][variant] = reasons
        else:
            feasible.append(variant)
    record.update(metric='mean_T',objective='joint',pre_joint_candidates=list(candidates),
        candidates=feasible,contrasts=contrasts,reason='no_joint_candidate',
        min_conformance_gain=config.min_conformance_gain,delta_days=config.delta_days,
        mc_se_multiplier=config.contrast_mc_se_multiplier,time_tie_days=config.time_tie_days)
    if not feasible:
        return record
    minimum = min(summaries[v]['mean_T'] for v in feasible)
    ties = [v for v in feasible if summaries[v]['mean_T']<=minimum+config.time_tie_days+1e-12]
    best = min(ties,key=lambda v:(-summaries[v]['p_conform'],summaries[v]['mean_T'],str(v)))
    contrast = contrasts[best]
    record.update(selected=best,best_candidate=best,reason='intervene',
        gain_days=contrast['gain_days'],gain_conformance=contrast['gain_conformance'],
        contrast_mc_se_days=contrast['contrast_mc_se_days'],
        contrast_mc_se_conformance=contrast['contrast_mc_se_conformance'],
        lower_mc_gain_days=contrast['lower_mc_gain_days'],
        lower_mc_gain_conformance=contrast['lower_mc_gain_conformance'],
        required_gain_days=config.delta_days+config.contrast_mc_se_multiplier*contrast['contrast_mc_se_days'])
    return record


def decide(point, draws, reference, config=DecisionConfig()):
    if BASELINE not in draws:
        raise ValueError('Bank-Baseline fehlt')
    summaries = {variant:values.summary() for variant,values in draws.items()}
    thresholds, rejected, candidates = {},{},[]
    floor = reference.lower_conformance(point,config.conformance_quantile)
    for variant,stats in summaries.items():
        if variant==BASELINE:continue
        cuts = {metric:reference.upper(point,variant,metric,config.upper_quantile)
                for metric in ('epi_C','epi_T','ale_T')}
        thresholds[variant]=cuts
        reasons=[]
        if stats['epi_C']>cuts['epi_C']:reasons.append('epistemic_conformance')
        if stats['epi_T']>cuts['epi_T']:reasons.append('epistemic_time')
        if not reasons:
            if stats['p_conform']<floor:reasons.append('low_relative_conformance')
            if config.min_p_conform is not None and stats['p_conform']<config.min_p_conform:
                reasons.append('low_absolute_conformance')
            if config.max_p_conform_drop is not None and stats['p_conform']<summaries[BASELINE]['p_conform']-config.max_p_conform_drop:
                reasons.append('worse_conformance_than_bank')
        if reasons:rejected[variant]=reasons
        else:candidates.append(variant)
    record={'point':point,'summaries':summaries,'rejected':rejected,'candidates':candidates,
        'thresholds':thresholds,'conformance_cutoff':floor,
        'flags':['relative_conformance_cutoff_is_zero'] if floor==0 else [],
        'metric':None,'selected':None,'reason':'no_candidate','gain_days':None,'contrast_mc_se_days':None}
    if config.objective=='joint':
        return _decide_joint(record,draws,summaries,candidates,config)
    if not candidates:return record
    risk=any(summaries[v]['ale_T']>thresholds[v]['ale_T'] for v in candidates)
    metric='q90_T' if risk else 'mean_T'
    best=min(candidates,key=lambda v:summaries[v][metric])
    gain=summaries[BASELINE][metric]-summaries[best][metric]
    mc_se=paired_metric_mc_se(draws[best],draws[BASELINE],metric)
    required=config.delta_days+config.contrast_mc_se_multiplier*mc_se
    selected=best if gain>required else None
    record.update(metric=metric,best_candidate=best,gain_days=gain,contrast_mc_se_days=mc_se,
        required_gain_days=required,selected=selected,reason='intervene' if selected is not None else 'insufficient_gain')
    return record
