"""Gepaarte Vorteile zur Bank, mit einer Monte-Carlo-Marge je Maskengruppe.

Die Marge beschreibt numerische Unsicherheit unter dem Vorhersagemodell. Sie
ist kein Konfidenzintervall für den tatsächlichen Effekt im Simulator.
Die kalibrierten Einzelvarianten-Statistiken bleiben unverändert.
"""
import math

import numpy as np


def paired_joint_contrast(candidate, baseline, multiplier=1.0):
    if candidate.T.shape != baseline.T.shape:
        raise ValueError('Gleiche gepaarte Masken-/Ziehungsdimensionen erforderlich')
    if not math.isfinite(multiplier) or multiplier < 0:
        raise ValueError('Endlicher nichtnegativer MC-Multiplikator erforderlich')
    # Positive Werte bedeuten bei beiden Zielen einen Vorteil der Intervention.
    c_by_mask = (candidate.C-baseline.C).mean(axis=1)
    t_by_mask = (baseline.T-candidate.T).mean(axis=1)
    k = len(c_by_mask)
    c_gain, t_gain = float(c_by_mask.mean()), float(t_by_mask.mean())
    c_se = float(c_by_mask.std(ddof=1)/np.sqrt(k))
    t_se = float(t_by_mask.std(ddof=1)/np.sqrt(k))
    return {'gain_conformance':c_gain, 'gain_days':t_gain,
        'contrast_mc_se_conformance':c_se, 'contrast_mc_se_days':t_se,
        'lower_mc_gain_conformance':c_gain-multiplier*c_se,
        'lower_mc_gain_days':t_gain-multiplier*t_se,
        'conformance_gain_by_mask':c_by_mask.tolist(), 'gain_days_by_mask':t_by_mask.tolist(),
        'mc_se_multiplier':float(multiplier), 'mask_groups':k,
        'interpretation':'paired mask-group Monte-Carlo margin; no guarantee of true policy effects'}
