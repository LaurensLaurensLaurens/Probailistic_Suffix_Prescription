"""Revision 02 (2026-12-08): Auswertung des Online-Laufs cv2_olsv_12seeds_20261208 nach Spezifikation S. 6, Abschnitt 12.

Zeitmittel, P90/P95, Conformance-Mittel und Anteil konformer Fälle (Bank- und Policy-Arm), gepaarte Vergleiche je Seed
(gleicher Bank-Arm) gegen Altpolicy cv_olsv, cv_zztf1, feste Regel, olsv/olsvcf/tlsvk (f_zwoelf), Entscheidungskennzahlen je
Punkt (Eingriffe, kein Eingriff wie Bankprognose, Enthaltungen, Gleichstand, Modi, ERM-Raten, unsichere Optionen,
Prognosefehler des Bankmodells, geänderte Simulatorwahlen).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RES = ROOT/'prescriptive/policies/uncertainty_policy/results'
NEW = RES/'cv2_olsv_12seeds_20261208'
OLD = {'cv_olsv (Altpolicy, 8 Netze)': RES/'cv_olsv_12seeds_20261208', 'cv_zztf1 (Altpolicy, 1 Netz)': RES/'cv_zztf1_ep25_12seeds_20261208'}
F12 = ROOT/'prescriptive/scripts/results_100k/modellvergleich_20261116/f_zwoelf_auswertung_je_seed.csv'
F12_ARMS = {'feste Regel': 'regel', 'olsv, einfache PSP-Policy': 'olsv_fest300', 'olsv + Causal Forest': 'olsvcf_fest300',
            'tlsvk': 'tlsvk_fest300'}
RULE = {'handle_leads': 'W_Handle leads|withdraw', 'annehmen_bei_konzept': 'A_Accepted',
        'annehmen_nach_vervollstaendigung': 'A_Accepted', 'angebot_nachlegen': 'O_Sent (mail and online)'}


def se(x):
    x = np.asarray(x, float)
    return float(x.std(ddof=1)/np.sqrt(len(x)))


def main():
    summary = json.loads((NEW/'summary_all.json').read_text())
    seeds = summary['seeds']
    gain = {s: summary['per_seed'][str(s)]['mean_gain_days'] for s in seeds}
    dev = {s: summary['per_seed'][str(s)]['mean_deviation_change'] for s in seeds}
    rows = []
    for label, folder in OLD.items():
        other = json.loads((folder/'summary_all.json').read_text())['per_seed']
        d = np.array([gain[s]-other[str(s)]['mean_gain_days'] for s in seeds])
        e = np.array([dev[s]-other[str(s)]['mean_deviation_change'] for s in seeds])
        rows.append((label, d.mean(), se(d), e.mean(), se(e)))
    f12 = pd.read_csv(F12)
    bank = f12[f12.arm == 'bank'].set_index('seed').dlz
    for label, arm in F12_ARMS.items():
        other = bank-f12[f12.arm == arm].set_index('seed').dlz
        d = np.array([gain[s]-other[s] for s in seeds])
        rows.append((label, d.mean(), se(d), None, None))
    cases = []
    for s in seeds:
        for arm in ('bank', 'online'):
            c = pd.read_csv(NEW/f'seed{s}/{arm}/cases.csv')
            cases.append(c.assign(arm=arm, seed=s))
    cases = pd.concat(cases)
    kpi = cases.groupby('arm').agg(mittel=('cycle_days', 'mean'), p90=('cycle_days', lambda x: np.quantile(x, .9)),
                                   p95=('cycle_days', lambda x: np.quantile(x, .95)), abweichungen=('conformance_deviations', 'mean'),
                                   konform=('conformant', 'mean'))
    audit = []
    for s in seeds:
        for r in json.loads((NEW/f'seed{s}/online/audit/decisions.json').read_text()):
            sm = r.get('summaries', {})
            audit.append({'seed': s, 'point': r['point'], 'reason': r['reason'], 'mode': r.get('mode'),
                'pred_rule': r.get('bank_predicted') == RULE[r['point']], 'drawn_rule': r['bank_drawn'] == RULE[r['point']],
                'pref_rule': r.get('psp_preference') == RULE[r['point']], 'exec_rule': r['executed'] == RULE[r['point']],
                'pred_wrong': r['bank_drawn'] is not None and r.get('bank_predicted') is not None and r['bank_drawn'] != r['bank_predicted'],
                'changed': r['changed_simulator_choice'], 'unsafe_T': sum(not v['secure_T'] for v in sm.values()),
                'unsafe_D': sum(not v['secure_D'] for v in sm.values()), 'erm_T': sum(v['T']['method'] == 'erm' for v in sm.values()),
                'erm_D': sum(v['D']['method'] == 'erm' for v in sm.values()), 'n_opt': len(sm),
                'missed_rule': r['bank_drawn'] != RULE[r['point']] and r.get('psp_preference') == RULE[r['point']]
                               and r.get('bank_predicted') == RULE[r['point']]})
    a = pd.DataFrame(audit)
    g = a.groupby('point')
    points = pd.DataFrame({'n': g.size(), 'Eingriff': g.reason.apply(lambda x: (x == 'intervention').mean()),
        'wie_Bankprognose': g.reason.apply(lambda x: (x == 'no_change').mean()),
        'Enthaltung': g.reason.apply(lambda x: (x == 'epistemic_abstention').mean()),
        'Gleichstand': g.reason.apply(lambda x: (x == 'tie').mean()), 'Ziehfehler': g.reason.apply(lambda x: (x == 'sampling_failed').mean()),
        'Modus_D': g['mode'].apply(lambda x: (x == 'D').mean()), 'PSP_will_Regel': g.pref_rule.mean(),
        'Prognose_Regel': g.pred_rule.mean(), 'gezogen_Regel': g.drawn_rule.mean(), 'ausgefuehrt_Regel': g.exec_rule.mean(),
        'Prognosefehler': g.pred_wrong.mean(), 'Simulatorwahl_geaendert': g.changed.mean(),
        'verpasst_Regel': g.missed_rule.mean(),
        'unsicher_T_je_Option': g.apply(lambda x: x.unsafe_T.sum()/max(x.n_opt.sum(), 1), include_groups=False),
        'unsicher_D_je_Option': g.apply(lambda x: x.unsafe_D.sum()/max(x.n_opt.sum(), 1), include_groups=False),
        'ERM_T_je_Option': g.apply(lambda x: x.erm_T.sum()/max(x.n_opt.sum(), 1), include_groups=False),
        'ERM_D_je_Option': g.apply(lambda x: x.erm_D.sum()/max(x.n_opt.sum(), 1), include_groups=False)}).round(3)
    a.to_csv(HERE/'online_entscheidungen.csv', index=False)
    calibration = json.loads((HERE/'kalibrierung.json').read_text())
    md = lambda f: '\n'.join(['| | '+' | '.join(f.columns)+' |', '|'+'---|'*(len(f.columns)+1)] +
                             ['| '+str(i)+' | '+' | '.join(str(v) for v in r)+' |' for i, r in zip(f.index, f.to_numpy())])
    lines = ['# Revision 02 · Online-Lauf cv2_olsv_12seeds_20261208 (12 Seeds × 200 Fälle, Aufbau F)', '',
             f"Zeitvorteil gegen Bank {summary['mean_gain_days']:+.2f} ± {summary['se_between_seeds_days']:.2f} d (SE zwischen Seeds); "
             f"Abweichungen {summary['mean_deviation_change']:+.3f} ± {summary['se_between_seeds_deviations']:.3f} je Fall; "
             f"konform {summary['bank_conformant_pct']:.1f} → {summary['policy_conformant_pct']:.1f} %.", '',
             f"Schwellen: τ_T {calibration['tau_T']}, τ_D {calibration['tau_D']}; q_T/q_D aus referenz.json.", '',
             '## Kennzahlen je Arm (alle 2.400 bewerteten Fälle)', '', md(kpi.round(3)), '',
             '## Gepaart auf denselben Seeds (Revision 02 minus Vergleich; positiv = Revision 02 schneller bzw. mehr Abweichungen)', '',
             '| Vergleich | Zeit (d) | Abweichungen |', '|---|---|---|'] + [
             f"| {l} | {d:+.2f} ± {s:.2f} | {'' if e is None else f'{e:+.3f} ± {es:.3f}'} |" for l, d, s, e, es in rows] + [
             '', '## Entscheidungen je Punkt (Anteile)', '', md(points), '',
             'verpasst_Regel: Bankprognose = Regeloption = PSP-Präferenz, der Simulator zog aber die andere Option (kein Eingriff, gewollt).']
    (HERE/'online_ergebnis.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
