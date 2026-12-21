"""Zielgrößen und gruppierte Unsicherheit für die UncertaintyPolicy."""
from dataclasses import dataclass

import numpy as np

from prescriptive.estimators.grouped_dropout import grouped_statistics


BASELINE = '__bank__'


def binary_entropy(p):
    """Binäre Entropie in Bit, einschließlich H(0)=H(1)=0 ohne eps-Verzerrung."""
    p = np.asarray(p, dtype=float)
    if not np.isfinite(p).all() or np.any((p < 0) | (p > 1)):
        raise ValueError('Wahrscheinlichkeiten müssen in [0,1] liegen')
    result = np.zeros_like(p)
    inside = (p > 0) & (p < 1)
    x = p[inside]
    result[inside] = -x*np.log2(x) - (1-x)*np.log2(1-x)
    return result


@dataclass
class VariantDraws:
    """K feste Maskensätze × J Prozessziehungen; T in Tagen ab Entscheidung."""
    C: np.ndarray
    T: np.ndarray

    def __post_init__(self):
        self.C, self.T = np.asarray(self.C, dtype=float), np.asarray(self.T, dtype=float)
        if self.C.shape != self.T.shape or self.C.ndim != 2 or min(self.C.shape) < 2:
            raise ValueError('C und T müssen dieselbe Form (K>=2,J>=2) haben')
        if not np.isin(self.C, [0.,1.]).all() or not np.isfinite(self.T).all() or np.any(self.T < 0):
            raise ValueError('Binäre Conformance und endliche nichtnegative Restzeiten erwartet')

    def summary(self):
        k,j = self.T.shape
        p = self.C.mean(axis=1)
        ale_c = float(binary_entropy(p).mean())
        total_c = float(binary_entropy(p.mean()))
        epi_c = max(0., total_c-ale_c)
        time = grouped_statistics(self.T.reshape(-1), k)
        return {'K':k,'J':j,'p_conform':float(p.mean()),'mean_T':float(self.T.mean()),
            'q90_T':float(np.quantile(self.T,.9)), 'ale_C':ale_c,'epi_C':epi_c,
            'ale_T':float(time['aleatoric_variance']), 'epi_T':float(time['epistemic_variance']),
            'epi_T_raw':float(time['epistemic_variance_unclipped']),
            'epi_T_clipped':bool(time['epistemic_clipped']),
            'mc_se_mean_T':float(time['mc_se_mean']), 'p_conform_by_mask':p.tolist(),
            'conformance_entropy_estimator':'finite-J plug-in; contains binomial Monte-Carlo noise'}


def mix_bank(draws, weights, rng):
    """Bankverteilung am aktuellen Punkt; Mischung gleicher (k,j)-Zeilen.

Das liefert 300 Baseline-Szenarien ohne zusätzliche Netzaufrufe und erhält die
gepaarten Maskensätze. Ein Mischungsquantil wird aus den gemischten T gezogen,
nicht durch Mittelung der Aktionsquantile berechnet.
"""
    labels = list(draws)
    if set(weights) != set(labels):
        raise ValueError('Bankgewichte müssen genau die verfügbaren Aktionen abdecken')
    probabilities = np.asarray([weights[label] for label in labels],dtype=float)
    if not np.isfinite(probabilities).all() or np.any(probabilities<0) or not np.isclose(probabilities.sum(),1):
        raise ValueError('Bankgewichte müssen eine Wahrscheinlichkeitsverteilung bilden')
    shape = draws[labels[0]].T.shape
    if any(v.T.shape!=shape for v in draws.values()):
        raise ValueError('Alle Varianten benötigen dieselben Masken-/Ziehungsdimensionen')
    indices = rng.choice(len(labels),size=shape,p=probabilities)
    C = np.take_along_axis(np.stack([draws[a].C for a in labels]),indices[None,:,:],axis=0)[0]
    T = np.take_along_axis(np.stack([draws[a].T for a in labels]),indices[None,:,:],axis=0)[0]
    return VariantDraws(C,T), indices


def paired_metric_mc_se(candidate, baseline, metric, bootstrap_seed=42, bootstraps=400):
    """Numerische Kontrastunsicherheit, keine Unsicherheit wahrer Policyeffekte."""
    if candidate.T.shape != baseline.T.shape:
        raise ValueError('Gepaarte Maskengruppen erwartet')
    k,j = candidate.T.shape
    if metric == 'mean_T':
        means = (baseline.T-candidate.T).mean(axis=1)
        return float(means.std(ddof=1)/np.sqrt(k))
    if metric != 'q90_T' or bootstraps < 2:
        raise ValueError('mean_T oder q90_T mit mindestens zwei Bootstrap-Ziehungen erwartet')
    # Ganze gepaarte Maskengruppen resampeln, damit J Ziehungen nicht als
    # unabhängige Modellrealisierungen behandelt werden.
    indices = np.random.default_rng(bootstrap_seed).integers(k,size=(bootstraps,k))
    a = np.quantile(candidate.T[indices].reshape(bootstraps,k*j),.9,axis=1)
    b = np.quantile(baseline.T[indices].reshape(bootstraps,k*j),.9,axis=1)
    return float((b-a).std(ddof=1))
