"""Beobachtete Fallkennzahlen und gepaarter Online-Vergleich gegen die Bank."""
import numpy as np
import pandas as pd


def case_metrics(events,truncated,process_model):
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from interventions.work_state import WorkState
    from prescriptive.policies.konformanz_policy import abweichungen,projektion_events
    rows=[]
    for case,part in events.groupby('case:concept:name',sort=True):
        records=part.to_dict('records')
        first,last=part['time:timestamp'].min(),part['time:timestamp'].max()
        costs=abweichungen(projektion_events(records),str(process_model))
        rows.append({'case':str(case),'start':first,'end':last,
            'cycle_days':(last-first).total_seconds()/86400,'events':len(part),
            'conformance_deviations':costs,'conformant':costs==0,
            'business_end':WorkState.from_events(records).business_end,'truncated':str(case) in truncated,
            **{key:records[0].get(key) for key in ('case:RequestedAmount','case:LoanGoal','case:ApplicationType')}})
    return pd.DataFrame(rows)


def summarize_cases(cases):
    return {'cases':len(cases),'mean_cycle_days':float(cases.cycle_days.mean()),
        'median_cycle_days':float(cases.cycle_days.median()),'p90_cycle_days':float(cases.cycle_days.quantile(.9)),
        'mean_events':float(cases.events.mean()),'conformant_pct':float(100*cases.conformant.mean()),
        'mean_conformance_deviations':float(cases.conformance_deviations.mean()),
        'business_end_pct':float(100*cases.business_end.mean()),'scored_truncated_cases':int(cases.truncated.sum())}


def compare(bank,policy,label='bank'):
    """Namensräume dürfen variieren, Simulator-Fallnummern und Exogene müssen passen.

label: Name des Vergleichsarms (bank oder random) in Spalten und Ergebnis."""
    bank,policy=bank.copy(),policy.copy()
    for frame in (bank,policy):frame['case_number']=frame['case'].str.rsplit('/',n=1).str[-1]
    paired=bank.merge(policy,on='case_number',suffixes=('_'+label,'_policy'),validate='1:1')
    if len(paired)!=len(bank) or len(paired)!=len(policy):raise ValueError('Fallpaarung unvollständig')
    for column in ('start','case:RequestedAmount','case:LoanGoal','case:ApplicationType'):
        if not paired[column+'_'+label].fillna('').equals(paired[column+'_policy'].fillna('')):
            raise ValueError(f'Gepaarte Ankünfte/Fallattribute unterscheiden sich: {column}')
    paired['gain_days']=paired['cycle_days_'+label]-paired.cycle_days_policy
    result={'cases':len(paired),'paired_case_attributes_and_arrivals_verified':True,
        'mean_gain_days':float(paired.gain_days.mean()),
        'mean_gain_percent':float(100*paired.gain_days.mean()/paired['cycle_days_'+label].mean()),
        'conformance_change_percentage_points':float(100*(paired.conformant_policy.mean()-paired['conformant_'+label].mean())),
        'mean_deviation_change':float((paired.conformance_deviations_policy-paired['conformance_deviations_'+label]).mean()),
        'descriptive_paired_case_se_deviations':float((paired.conformance_deviations_policy-paired['conformance_deviations_'+label]).std(ddof=1)
            /np.sqrt(len(paired))) if len(paired)>1 else None,
        'baseline_arm':label,label:summarize_cases(bank),'policy':summarize_cases(policy),
        'descriptive_paired_case_se_days':float(paired.gain_days.std(ddof=1)/np.sqrt(len(paired))) if len(paired)>1 else None,
        'limitation':'Explorativer einzelner Simulatorseed; Fälle teilen Ressourcen. Keine unabhängigen Fall-Replikate oder kausale Sicherheitsgarantie.'}
    return result,paired
