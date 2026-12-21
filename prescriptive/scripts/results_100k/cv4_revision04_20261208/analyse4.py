"""Revision 04 (2026-12-09): Wählt Revision 04 am Punkt „annehmen_bei_konzept“ die richtigen Fälle für den Fast Track aus, oder dünnt sie den
Fast Track der festen Regel nur aus?

Gepaart je Seed und Fallnummer (dieselben 12 Seeds × 200 Fälle, gleiche Ankünfte und Attribute):
- Revision 04 (results/cv4_c90_12seeds_20261208): Zeit und Abweichungen von Policy und Bank aus paired_cases.csv;
- feste Regel (Aufbau F, regel_seed{s}: Fast Track an jedem Konzept-Besuch, sonst Regeloption): Zeit aus case_costs.csv, Abweichungen hier neu
  mit dem Bank-Soll-Modell (BPIC17_ToBe_bank.bpmn = V3) über konformanz_policy.abweichungen (pm4py dijkstra_no_heuristics, wie im Lauf).
Gruppen nach dem, was Revision 04 am Konzept-Punkt ausgeführt hat: Fast Track (Nebenbedingung erfüllt) / Veto (Nebenbedingung verletzt,
W_Complete application) / W_Complete aus anderem Grund / kein bewerteter Konzept-Punkt.
Zielgenauigkeitsprobe: Unter der Regel bekommen alle Gruppen den Fast Track. Vetoiert Revision 04 zielgenau, kostet der Fast Track der Regel in
der Veto-Gruppe deutlich mehr Konformität als in der Fast-Track-Gruppe; AUC der vorhergesagten V_D(A_Accepted) für „unter der Regel nicht
konform“ (0,5 = keine Rangfolge).
Prüfung vorab: Bank-Abweichungen aus den Bank-Events neu gerechnet = Werte in paired_cases.csv; Mittel der Regel = bewertung_arme.csv V3.
Ausgaben: analyse4.md, analyse4_faelle.csv. Aufruf: process-simulation-engine/.venv/bin/python analyse4.py
"""
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):os.environ[_v] = '1'
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv4_c90_12seeds_20261208'
F12 = ROOT/'prescriptive/scripts/results_100k/modellvergleich_20261116'
BANK = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
MODEL = str(ROOT/'process_models/BPIC17_ToBe_bank.bpmn')
SEEDS = range(12)
WORKERS = 8
KONZEPT = 'annehmen_bei_konzept'
FAST, COMPLETE = 'A_Accepted', 'W_Complete application|start'


def number(case):
    return int(str(case).rsplit('_', 1)[-1])


def _setup():
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]


def _cost(trace):
    from prescriptive.policies.konformanz_policy import abweichungen
    return abweichungen(trace, MODEL)


def traces(path):
    from prescriptive.policies.konformanz_policy import projektion_events
    events = pd.read_pickle(path)
    return {number(c): projektion_events(p.to_dict('records')) for c, p in events.groupby('case:concept:name', sort=False)
            if 700 <= number(c) < 900}


def konzept_records(seed):
    out = {}
    for r in json.loads((RUN/f'seed{seed}/online/audit/decisions.json').read_text()):
        if r['point'] != KONZEPT:continue
        n = number(r['case'])
        if n in out:raise ValueError(f'Seed {seed} Fall {n}: mehrere Konzept-Entscheidungen')
        d = {o: r['summaries'][o]['D'] for o in r['options']}
        t = {o: r['summaries'][o]['T'] for o in r['options']}
        group = ('Fast Track' if r['executed'] == FAST else
                 'Veto (NB verletzt)' if r['reason'] in ('constraint_violated', 'constraint_violated_time_tiebreak') else 'W_Complete, anderer Grund')
        out[n] = {'gruppe': group, 'grund': r['reason'], 'modus': r['policy_mode'], 'bank_gezogen': r['bank_drawn'],
                  'VD_fast': r['V_D'].get(FAST), 'VD_complete': r['V_D'].get(COMPLETE), 'muD_fast': d[FAST]['mean'], 'muD_complete': d[COMPLETE]['mean'],
                  'VT_fast': r['V_T'].get(FAST), 'VT_complete': r['V_T'].get(COMPLETE), 'muT_fast': t[FAST]['mean'], 'muT_complete': t[COMPLETE]['mean']}
    return out


def auc(score, label):
    """P(score eines Positiven > score eines Negativen), Bindungen halb (Mann-Whitney)."""
    score, label = np.asarray(score, float), np.asarray(label, bool)
    ranks = pd.Series(score).rank().to_numpy()
    n1, n0 = label.sum(), (~label).sum()
    return float((ranks[label].sum()-n1*(n1+1)/2)/(n1*n0)) if n1 and n0 else float('nan')


def main():
    _setup()
    sys.path.insert(0, str(F12))
    from f_zwoelf_auswerten import folder
    rows, bank_traces, rule_traces = [], {}, {}
    for s in SEEDS:
        pc = pd.read_csv(RUN/f'seed{s}/paired_cases.csv')
        pc['n'] = pc.case_number.map(number)
        rule_dir = folder('regel', s)
        rule = pd.read_csv(rule_dir/'case_costs.csv', index_col=0)
        rule_cycle = {number(c): v for c, v in rule.cycle_days.items()}
        choices = pd.read_csv(rule_dir/'choices.csv')
        rule_konzept = {number(c) for c in choices[choices.point == KONZEPT].case}
        rule_traces[s] = traces(rule_dir/'events.pkl')
        bank_traces[s] = traces(BANK/f'seed{s}/bank/events.pkl')      # Bank-Arm der Rev-04-Läufe = cv_olsv-Bank (neu bewertet)
        k = konzept_records(s)
        for r in pc.itertuples():
            rows.append({'seed': s, 'n': r.n, 'zeit_bank': r.cycle_days_bank, 'zeit_rev4': r.cycle_days_policy, 'zeit_regel': rule_cycle[r.n],
                         'D_bank': r.conformance_deviations_bank, 'D_rev4': r.conformance_deviations_policy,
                         'regel_konzept': r.n in rule_konzept, **k.get(r.n, {'gruppe': 'kein Konzept-Punkt'})})
    f = pd.DataFrame(rows)
    if len(f) != 2400 or f.zeit_regel.isna().any():raise ValueError(f'Paarung unvollständig: {len(f)} Fälle')

    unique = sorted({t for s in SEEDS for t in rule_traces[s].values()} |
                    {t for s in SEEDS if bank_traces[s] for t in bank_traces[s].values()})
    print(f'{len(unique)} verschiedene Spuren ausrichten …', flush=True)
    with Pool(WORKERS, initializer=_setup) as pool:
        cost = dict(zip(unique, pool.map(_cost, unique, chunksize=8)))
    f['D_regel'] = [cost[rule_traces[s][n]] for s, n in zip(f.seed, f.n)]
    check = [(cost[bank_traces[s][n]], d) for s, n, d in zip(f.seed, f.n, f.D_bank) if bank_traces[s]]
    bank_match = float(np.mean([a == b for a, b in check])) if check else float('nan')
    for arm in ('bank', 'rev4', 'regel'):f[f'konform_{arm}'] = (f[f'D_{arm}'] == 0).astype(float)
    f['dT_rev4'], f['dT_regel'] = f.zeit_bank-f.zeit_rev4, f.zeit_bank-f.zeit_regel
    f['dK_rev4'], f['dK_regel'] = 100*(f.konform_rev4-f.konform_bank), 100*(f.konform_regel-f.konform_bank)
    f.to_csv(HERE/'analyse4_faelle.csv', index=False)

    se = lambda x: float(np.std(x, ddof=1)/np.sqrt(len(x))) if len(x) > 1 else float('nan')
    order = ['Fast Track', 'Veto (NB verletzt)', 'W_Complete, anderer Grund', 'kein Konzept-Punkt']
    lines = ['# Revision 04 · Fast Track am Konzept-Punkt: gezielt oder nur ausgedünnt? (12 Seeds × 200 Fälle, gepaart)', '',
             f'Prüfungen: Bank-Abweichungen neu gerechnet = Lauf in {100*bank_match:.1f} % der Fälle; '
             f'Regel gegen Bank hier {f.dT_regel.mean():+.2f} d, {100*f.konform_regel.mean():.1f} % konform '
             f'(Referenz +2.63 d, 52.6 %); Revision 04 {f.dT_rev4.mean():+.2f} d, {100*f.konform_rev4.mean():.1f} % konform; '
             f'Bank {100*f.konform_bank.mean():.1f} % konform.', '',
             'Gruppen nach dem, was Revision 04 am Konzept-Punkt ausgeführt hat. Δ jeweils gegen denselben Bank-Fall '
             '(Zeit + = schneller; konform in Prozentpunkten). Unter der Regel bekommt jede Gruppe den Fast Track.', '',
             '| Gruppe | Fälle | Anteil | Rev 04 Δ Zeit (d) | Rev 04 Δ konform (pp) | Regel Δ Zeit (d) | Regel Δ konform (pp) | '
             'Regel − Rev 04: Zeit (d) | Regel − Rev 04: konform (pp) |', '|---|---|---|---|---|---|---|---|---|']
    for g in order:
        x = f[f.gruppe == g]
        if not len(x):continue
        a, b = x.dT_regel-x.dT_rev4, x.dK_regel-x.dK_rev4
        lines.append(f'| {g} | {len(x)} | {len(x)/len(f):.3f} | {x.dT_rev4.mean():+.2f} ± {se(x.dT_rev4):.2f} | {x.dK_rev4.mean():+.1f} ± {se(x.dK_rev4):.1f} | '
                     f'{x.dT_regel.mean():+.2f} ± {se(x.dT_regel):.2f} | {x.dK_regel.mean():+.1f} ± {se(x.dK_regel):.1f} | '
                     f'{a.mean():+.2f} ± {se(a):.2f} | {b.mean():+.1f} ± {se(b):.1f} |')
    lines += ['', '± = SE über Fälle (beschreibend; Fälle eines Seeds teilen Ressourcen).', '']

    kz = f[f.gruppe.isin(order[:3])].copy()
    fast, veto = kz[kz.gruppe == 'Fast Track'], kz[kz.gruppe == 'Veto (NB verletzt)']
    diff = veto.dK_regel.mean()-fast.dK_regel.mean()
    diff_se = float(np.hypot(se(veto.dK_regel), se(fast.dK_regel)))
    nk = (kz.D_regel > 0)
    lines += ['## Zielgenauigkeit', '',
              f'- Unter der Regel (Fast Track für alle): Δ konform in der Veto-Gruppe {veto.dK_regel.mean():+.1f} pp, in der Fast-Track-Gruppe '
              f'{fast.dK_regel.mean():+.1f} pp → Unterschied {diff:+.1f} ± {diff_se:.1f} pp (negativ = Revision 04 hat die riskanteren Fälle vetoiert).',
              f'- Nicht konform unter der Regel: Veto-Gruppe {100*(veto.D_regel > 0).mean():.1f} %, Fast-Track-Gruppe {100*(fast.D_regel > 0).mean():.1f} %; '
              f'Bank in denselben Fällen {100*(veto.D_bank > 0).mean():.1f} % bzw. {100*(fast.D_bank > 0).mean():.1f} %.',
              f'- AUC von V_D(A_Accepted) für „unter der Regel nicht konform“ (Fälle mit Konzept-Punkt in Rev 04, n = {len(kz)}): '
              f'{auc(kz.VD_fast, nk):.3f}; von μ_D(A_Accepted): {auc(kz.muD_fast, nk):.3f}; '
              f'von V_D(A_Accepted) − V_D(W_Complete): {auc(kz.VD_fast-kz.VD_complete, nk):.3f} (0.5 = keine Rangfolge).',
              f'- AUC derselben Größen für „unter der Bank nicht konform“: {auc(kz.VD_fast, kz.D_bank > 0):.3f} / {auc(kz.muD_fast, kz.D_bank > 0):.3f} / '
              f'{auc(kz.VD_fast-kz.VD_complete, kz.D_bank > 0):.3f}.', '',
              '## Kalibrierung der D-Vorhersage am Konzept-Punkt (Mittel je Gruppe)', '',
              '| Gruppe | n | μ_D(A_Accepted) vorhergesagt | D unter Regel (Fast Track) | μ_D(W_Complete) vorhergesagt | D unter Rev 04 | D Bank | '
              'V_D(A_Accepted) | V_D(W_Complete) |', '|---|---|---|---|---|---|---|---|---|']
    for g in order[:3]:
        x = kz[kz.gruppe == g]
        if not len(x):continue
        lines.append(f'| {g} | {len(x)} | {x.muD_fast.mean():.2f} | {x.D_regel.mean():.2f} | {x.muD_complete.mean():.2f} | {x.D_rev4.mean():.2f} | '
                     f'{x.D_bank.mean():.2f} | {x.VD_fast.mean():.2f} | {x.VD_complete.mean():.2f} |')
    lines += ['', 'D unter Regel/Rev 04/Bank: realisierte Abweichungen des ganzen Falls (spätere Punkte entscheiden Regel, Revision 04 bzw. Bank). '
              f'Konzept-Punkt in der Regel erreicht: {100*f[f.gruppe.isin(order[:3])].regel_konzept.mean():.1f} % der Fälle mit Konzept-Punkt in Rev 04, '
              f'{100*f[f.gruppe == order[3]].regel_konzept.mean():.1f} % der übrigen.']
    (HERE/'analyse4.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
