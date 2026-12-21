"""Automatische Diagnose eines CV/ERM-Policy-Laufs (cv_pipeline) gegen die Bank (2026-12-08).

Nutzer: „sobald der Lauf beendet ist automatisch gucken, woran es liegen könnte, und korrigieren“. Dieses Skript liefert
die Grundlage: Kopfzahlen mit gepaarter SE, Entscheidungen je Punkt × Modus, Gewinn je Fall nach Eingriffsart,
Kalibrierung der Vorhersagen (vorhergesagte Restzeit/Abweichungen der gewählten Option gegen die realisierten Werte im
Policy-Arm), Prüfungen auf Fehler (Sampling, abgeschnittene Fälle, Paarung). Ausgabe diagnose.json/.md im Ordner --out.
Aufruf: process-simulation-engine/.venv/bin/python diagnose.py --run <Laufordner> --out <Ordner>
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def se(x):
    x = np.asarray(x, dtype=float)
    return float(x.std(ddof=1)/np.sqrt(len(x))) if len(x) > 1 else float('nan')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    run, out = a.run, a.out
    out.mkdir(parents=True, exist_ok=True)
    summary = json.loads((run/'summary.json').read_text())
    decisions = json.loads((run/'online/audit/decisions.json').read_text())
    paired = pd.read_csv(run/'paired_cases.csv')
    events = pd.read_pickle(run/'online/events.pkl')
    events['t'] = pd.to_datetime(events['time:timestamp']).map(lambda x: x.timestamp() if x.tzinfo else x.tz_localize('UTC').timestamp())
    ends = events.groupby('case:concept:name')['t'].max()
    realized_dev = pd.read_csv(run/'online/cases.csv').set_index('case')['conformance_deviations']
    rows = []
    for d in decisions:
        row = {'case': d['case'], 'point': d['point'], 'reason': d['reason'], 'mode': d.get('optimization'),
               'selected': d.get('selected'), 'visit': d.get('visit')}
        if 'summaries' in d:
            s = d['summaries']
            applied = d['selected'] if d['selected'] is not None else '__bank__'
            row.update(pred_T=s[applied]['T']['mean'], pred_V_T=s[applied]['V_T'], pred_D=s[applied]['D']['mean'],
                       pred_V_D=s[applied]['V_D'], bank_V_T=s['__bank__']['V_T'], bank_V_D=s['__bank__']['V_D'],
                       gain_V_T=d.get('gain_V_T'), gain_V_D=d.get('gain_V_D'), excluded=len(d['excluded']),
                       n_options=len(d['options']), pred_T_spread=max(s[o]['T']['mean'] for o in d['options'])-min(s[o]['T']['mean'] for o in d['options']),
                       pred_D_spread=max(s[o]['D']['mean'] for o in d['options'])-min(s[o]['D']['mean'] for o in d['options']))
        row['real_remaining'] = float((ends.get(d['case'], np.nan)-d['time'])/86400) if d['case'] in ends.index else np.nan
        row['real_case_D'] = float(realized_dev.get(d['case'], np.nan))
        rows.append(row)
    dec = pd.DataFrame(rows)
    dec.to_csv(out/'entscheidungen.csv', index=False)
    result = {'run': str(run), 'headline': {k: summary.get(k) for k in ('cases', 'mean_gain_days', 'descriptive_paired_case_se_days',
              'mean_deviation_change', 'descriptive_paired_case_se_deviations', 'conformance_change_percentage_points')},
              'bank': summary['bank'], 'policy': summary['policy'], 'rates': summary['cv_rates']}
    # Entscheidungen je Punkt × Modus
    valid = dec[dec.reason.isin(['intervene', 'bank_best', 'abstention'])]
    result['by_point_mode'] = (valid.groupby(['point', 'mode'], dropna=False)
        .agg(n=('reason', 'size'), interventions=('selected', lambda x: int(x.notna().sum())),
             mean_gain_V_T=('gain_V_T', 'mean'), mean_gain_V_D=('gain_V_D', 'mean'),
             pred_T_spread=('pred_T_spread', 'mean'), pred_D_spread=('pred_D_spread', 'mean'))
        .round(3).reset_index().to_dict('records'))
    result['selected_options'] = dec[dec.selected.notna()].groupby(['point', 'selected']).size().rename('n').reset_index().to_dict('records')
    # Kalibrierung: vorhergesagt (angewandte Option bzw. Bank) gegen realisiert im Policy-Arm
    cal = dec.dropna(subset=['pred_T', 'real_remaining'])
    result['calibration'] = {
        'decisions': int(len(cal)),
        'pred_T_mean': float(cal.pred_T.mean()), 'real_remaining_mean': float(cal.real_remaining.mean()),
        'T_bias_days': float((cal.pred_T-cal.real_remaining).mean()), 'T_mae_days': float((cal.pred_T-cal.real_remaining).abs().mean()),
        'T_spearman': float(cal[['pred_T', 'real_remaining']].corr('spearman').iloc[0, 1]) if len(cal) > 2 else None,
        'pred_D_mean': float(cal.pred_D.mean()), 'real_case_D_mean': float(cal.real_case_D.mean()),
        'D_bias': float((cal.pred_D-cal.real_case_D).mean()),
        'D_spearman': float(cal[['pred_D', 'real_case_D']].corr('spearman').iloc[0, 1]) if len(cal) > 2 else None,
        'by_point': cal.groupby('point').apply(lambda g: {'n': len(g), 'T_bias': round(float((g.pred_T-g.real_remaining).mean()), 2),
            'D_bias': round(float((g.pred_D-g.real_case_D).mean()), 2)}, include_groups=False).to_dict()}
    # Gewinn je Fall nach Eingriffen (gepaart; Fälle können nach dem ersten Unterschied auseinanderlaufen)
    cases = paired[['case_policy', 'gain_days']].rename(columns={'case_policy': 'case'}).copy()
    cases['dev_change'] = paired['conformance_deviations_policy']-paired['conformance_deviations_bank']
    first = dec[dec.reason == 'intervene'].sort_values('visit').groupby('case').agg(
        first_point=('point', 'first'), first_mode=('mode', 'first'), interventions=('reason', 'size'))
    cases = cases.merge(first, left_on='case', right_index=True, how='left')
    cases['first_point'] = cases['first_point'].fillna('kein Eingriff')
    cases['first_mode'] = cases['first_mode'].fillna('kein Eingriff')
    agg = lambda g: pd.Series({'n': len(g), 'gain_days': g.gain_days.mean(), 'gain_se': se(g.gain_days),
                               'dev_change': g.dev_change.mean(), 'dev_se': se(g.dev_change)})
    result['cases_by_first_point'] = cases.groupby('first_point').apply(agg, include_groups=False).round(3).reset_index().to_dict('records')
    result['cases_by_first_mode'] = cases.groupby('first_mode').apply(agg, include_groups=False).round(3).reset_index().to_dict('records')
    # Prüfungen
    counters = summary.get('counters', {})
    result['checks'] = {'sampling_fallbacks': counters.get('sampling_fallbacks', 0),
        'scored_truncated_cases_bank': summary['bank'].get('scored_truncated_cases'),
        'scored_truncated_cases_policy': summary['policy'].get('scored_truncated_cases'),
        'paired_verified': summary.get('paired_case_attributes_and_arrivals_verified'),
        'decisions_without_summaries': int((~dec.reason.isin(['intervene', 'bank_best', 'abstention'])).sum()),
        'cases_never_intervened': int((cases.first_point == 'kein Eingriff').sum())}
    (out/'diagnose.json').write_text(json.dumps(result, indent=1, ensure_ascii=False, default=float))
    lines = [f"# Diagnose {run.name}", '', '## Kopfzahlen', '```', json.dumps(result['headline'], indent=1, ensure_ascii=False), '```',
             '## Kennzahlen', '```', json.dumps(result['rates'], indent=1, ensure_ascii=False), '```',
             '## Punkt × Modus', '```\n'+pd.DataFrame(result['by_point_mode']).to_string(index=False)+'\n```', '',
             '## Kalibrierung (angewandte Option/Bank, Policy-Arm)', '```', json.dumps(result['calibration'], indent=1, ensure_ascii=False, default=float), '```',
             '## Gewinn je Fall nach erstem Eingriff', '```\n'+pd.DataFrame(result['cases_by_first_point']).to_string(index=False)+'\n```', '',
             '```\n'+pd.DataFrame(result['cases_by_first_mode']).to_string(index=False)+'\n```', '', '## Prüfungen', '```',
             json.dumps(result['checks'], indent=1, ensure_ascii=False), '```']
    (out/'diagnose.md').write_text('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
