"""Validierung auf beobachteten Outcomes, nicht auf unbekannten Gegenfaktualen."""
import numpy as np

from .statistics import VariantDraws


def observed_rows(collected, raw_arrays, events, *, cases, target='observed_action', process_model=None):
    """Beobachtete Bankfortsetzungen mit den gespeicherten Prognosen verbinden."""
    import pandas as pd
    import hashlib
    from pathlib import Path
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from prescriptive.policies.konformanz_policy import MODELL,abweichungen,projektion_events
    from .statistics import BASELINE
    if target not in ('observed_action','bank','baseline'):raise ValueError('observed_action, bank oder baseline erwartet')
    expected=collected.get('design',{}).get('process_model_sha256')
    if expected and hashlib.sha256(Path(process_model or MODELL).read_bytes()).hexdigest()!=expected:
        raise ValueError('Beobachtete Conformance muss gegen dasselbe Prozessmodell geprüft werden')
    allowed=set(map(str,cases))
    if collected.get('truncated_cases') is None:
        raise ValueError('Metadaten zu künstlich abgeschnittenen Simulatorfällen fehlen')
    censored=allowed & set(map(str,collected['truncated_cases']))
    if censored:
        raise ValueError(f'Abgeschnittene Fälle haben keine beobachtete Restlaufzeit: {sorted(censored)}')
    lookup={(r['raw_index'],r['variant']):r['array_prefix'] for r in collected['raw_index']}
    event_cases={str(case):part for case,part in events.groupby('case:concept:name',sort=False)}
    truths={};result=[]
    for row in collected['records']:
        if row['case'] not in allowed:continue
        variant=BASELINE if target in ('bank','baseline') else row['observed_action']
        if row['variant']!=variant:continue
        case=row['case']
        if case not in event_cases:raise ValueError(f'Beobachteter Fall fehlt: {case}')
        if case not in truths:
            part=event_cases[case]
            truths[case]=(abweichungen(projektion_events(part.to_dict('records')),process_model or MODELL)==0,
                pd.to_datetime(part['time:timestamp']).max().timestamp())
        actual_C,end=truths[case]
        rest=(end-float(row['time']))/86400
        if rest<0:raise ValueError('Entscheidung liegt nach beobachtetem Fallende')
        key=lookup[(row['raw_index'],variant)]
        result.append({'case':case,'point':row['point'],'variant':variant,'observed_variant':variant,
            'C':raw_arrays[key+'_C'].tolist(),'T':raw_arrays[key+'_T'].tolist(),
            'actual_C':int(actual_C),'actual_T':rest})
    return result


def validate_observed(rows,reference,*,validation_cases):
    """rows: case, point, observed_variant, C(K,J), T(K,J), actual_C, actual_T.

Für RCT-Fälle ausschließlich die tatsächlich zugewiesene Variante auswerten.
Für die Bank-Baseline braucht es beobachtete Bankfortsetzungen. Die Referenz
enthält ausschließlich zuvor getrennte Kalibrierungsfälle.
"""
    allowed=set(map(str,validation_cases))
    if allowed & set(reference.provenance['calibration_cases']):
        raise ValueError('Validierung und Kalibrierung dürfen keine Fälle teilen')
    results=[]
    for row in rows:
        if str(row['case']) not in allowed:raise ValueError('Fall außerhalb der Policy-Validierung')
        if row['variant']!=row['observed_variant']:
            raise ValueError('Nur die tatsächlich beobachtete Variante darf validiert werden')
        values=VariantDraws(row['C'],row['T'])
        if values.T.shape!=(reference.design['K'],reference.design['J']):
            raise ValueError('Abweichendes K/J in Validierung')
        summary=values.summary()
        actual_C,actual_T=float(row['actual_C']),float(row['actual_T'])
        if actual_C not in (0.,1.) or not np.isfinite(actual_T) or actual_T<0:
            raise ValueError('Ungültiges beobachtetes Outcome')
        results.append({'case':str(row['case']),'p':summary['p_conform'],'actual_C':actual_C,
            'brier':(summary['p_conform']-actual_C)**2,
            'time_abs_error':abs(summary['mean_T']-actual_T),
            'epi_C':reference.percentile(row['point'],row['variant'],'epi_C',summary['epi_C']),
            'epi_T':reference.percentile(row['point'],row['variant'],'epi_T',summary['epi_T']),
            **{f'coverage_{level}':bool(np.quantile(values.T,(1-level)/2)<=actual_T<=np.quantile(values.T,(1+level)/2))
                for level in (.5,.8,.9,.95)}})
    if not results:raise ValueError('Keine Validierungsfälle')
    curves={}
    for uncertainty,error in [('epi_C','brier'),('epi_T','time_abs_error')]:
        ordered=sorted(results,key=lambda r:r[uncertainty])
        curves[uncertainty]=[{'retained_fraction':fraction,
            'mean_error':float(np.mean([r[error] for r in ordered[:max(1,int(len(ordered)*fraction))]]))}
            for fraction in (1.,.9,.8,.7,.5)]
    reliability=[]
    for low,high in zip(np.linspace(0,1,11)[:-1],np.linspace(0,1,11)[1:]):
        selected=[r for r in results if low<=r['p'] and (r['p']<high or high==1)]
        if selected:reliability.append({'low':float(low),'high':float(high),'rows':len(selected),
            'predicted':float(np.mean([r['p'] for r in selected])),
            'observed':float(np.mean([r['actual_C'] for r in selected]))})
    return {'rows':len(results),'cases':len({r['case'] for r in results}),
        'brier':float(np.mean([r['brier'] for r in results])),
        'time_mae_days':float(np.mean([r['time_abs_error'] for r in results])),
        'coverage':{str(level):float(np.mean([r[f'coverage_{level}'] for r in results])) for level in (.5,.8,.9,.95)},
        'rejection_curves':curves,'conformance_reliability':reliability,
        'limitation':'Deskriptiv; mehrere Präfixe desselben Falls und gemeinsame Simulatorressourcen sind abhängig. Keine Gegenfaktual-Labels erfunden.'}
