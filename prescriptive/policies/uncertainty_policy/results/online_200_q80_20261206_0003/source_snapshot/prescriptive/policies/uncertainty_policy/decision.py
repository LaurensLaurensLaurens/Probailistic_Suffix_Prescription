"""Epistemik-/Conformance-Filter und gemeinsamer Mittelwert-/q90-Vergleich."""
from dataclasses import dataclass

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
