"""Revision 02 (2026-12-08): Offline-Replay der neuen Entscheidungsregel auf den gespeicherten Ziehungen von cv_olsv
(12 Seeds, 5.786 Entscheidungen; Ziehungen 10×30 je Option, gleiches Setup wie Revision 02 vorschreibt).

Je Entscheidung: Prefix aus events.pkl des Policy-Arms (bis zum Entscheidungs-Event), Bankprognose mit bank_modell.pkl,
decide_r2 mit q_T/q_D aus referenz.json und τ aus kalibrierung.json (--tau-from-calibration) oder τ = ∞ (alle sicher).
Zeigt nur, wie die neue Regel auf denselben Zuständen entschieden hätte (Modi, ERM-Raten, Präferenzen, Eingriffe); keine
Outcome-Schätzung (die Zustände folgen der alten Policy).
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
RULE = {'handle_leads': 'W_Handle leads|withdraw', 'annehmen_bei_konzept': 'A_Accepted',
        'annehmen_nach_vervollstaendigung': 'A_Accepted', 'angebot_nachlegen': 'O_Sent (mail and online)'}


def md(frame):
    head = '| Punkt | ' + ' | '.join(frame.columns) + ' |'
    rows = ['| ' + str(i) + ' | ' + ' | '.join(str(v) for v in r) + ' |' for i, r in zip(frame.index, frame.to_numpy())]
    return '\n'.join([head, '|' + '---|'*(len(frame.columns)+1)] + rows)


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('--tau-from-calibration', action='store_true')
    args = a.parse_args()
    os.environ['PSP_CATALOG'] = str(RUN/'catalog.yaml')
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import interventions
    from prescriptive.policies.uncertainty_policy.cv2_policy import BankModel, CV2Config, decide_r2
    from prescriptive.policies.uncertainty_policy.cv_sampler import FIELDS, OutcomeDraws
    points = {p.name: p for p in interventions.choice_points('bpic17') if p.kind == 'control_flow'}
    ref = json.loads((HERE/'referenz.json').read_text())
    if args.tau_from_calibration:
        cal = json.loads((HERE/'kalibrierung.json').read_text())
        tau_T, tau_D, label = cal['tau_T'], cal['tau_D'], 'kalibriert'
        if tau_T is None or tau_D is None:raise ValueError('Keine kalibrierte Schwelle')
    else:
        tau_T = tau_D = math.inf
        label = 'alle_sicher'
    config = CV2Config(time_scale_days=ref['time_scale_days'], tau_T=tau_T, tau_D=tau_D,
                       q_T={p: v['q_T'] for p, v in ref['historical'].items()}, q_D={p: v['q_D'] for p, v in ref['historical'].items()})
    bank = BankModel.load(HERE/'bank_modell.pkl')
    rows = []
    for seed in range(12):
        folder = RUN/f'seed{seed}/online'
        records = json.loads((folder/'audit/decisions.json').read_text())
        z = np.load(folder/'audit/draws.npz')
        index = {}
        for e in json.loads((folder/'audit/draw_index.json').read_text()):index.setdefault(e['raw_index'], {})[e['variant']] = e['array_prefix']
        events = pd.read_pickle(folder/'events.pkl')
        events['t'] = events['time:timestamp'].map(lambda t: pd.Timestamp(t).value/1e9)
        by_case = {c: part for c, part in events.groupby('case:concept:name', sort=False)}
        for r in records:
            if 'summaries' not in r:continue
            part = by_case[r['case']]
            pt = points[r['point']]
            tokens = (part['concept:name'].astype(str)+'|'+part['lifecycle:transition'].astype(str)).to_numpy()
            hits = np.flatnonzero((np.abs(part['t'].to_numpy()-r['time']) < 1e-3) & (tokens == f'{pt.activity}|{pt.lifecycle}'))
            if len(hits) != 1:raise ValueError(f"{r['case']}: {len(hits)} Events zur Entscheidungszeit")
            prefix = [{k: v for k, v in e.items() if k != 't' and not (isinstance(v, float) and np.isnan(v))}
                      for e in part.iloc[:hits[0]+1].to_dict('records')]
            options = r['options']
            draws = {o: OutcomeDraws(**{f: z[index[r['raw_index']][o]+'_'+f] for f in FIELDS}) for o in options}
            predicted, prob = bank.predict(points[r['point']], prefix, options)
            d = decide_r2(r['point'], draws, options, predicted, config)
            s = d['summaries']
            rows.append({'seed': seed, 'case': r['case'], 'point': r['point'], 'bank_predicted': predicted,
                'p_rule': prob[RULE[r['point']]], 'reason': d['reason'], 'mode': d['mode'], 'preference': d['psp_preference'],
                'selected': d['selected'], 'old_selected': r['selected'], 'old_reason': r['reason'],
                'preference_is_rule': d['psp_preference'] == RULE[r['point']], 'bank_is_rule': predicted == RULE[r['point']],
                'n_unsafe_T': sum(not v['secure_T'] for v in s.values()), 'n_unsafe_D': sum(not v['secure_D'] for v in s.values()),
                'erm_T': sum(v['T']['method'] == 'erm' for v in s.values()), 'erm_D': sum(v['D']['method'] == 'erm' for v in s.values()),
                'max_mu_D': max(v['D']['mean'] for v in s.values()),
                'erm_T_rule': s[RULE[r['point']]]['T']['method'] == 'erm',
                'erm_T_other': [v['T']['method'] == 'erm' for o, v in s.items() if o != RULE[r['point']]][0],
                'V_T_rule_minus_other': s[RULE[r['point']]]['T']['V']-[v['T']['V'] for o, v in s.items() if o != RULE[r['point']]][0],
                'mu_T_rule_minus_other': s[RULE[r['point']]]['T']['mean']-[v['T']['mean'] for o, v in s.items() if o != RULE[r['point']]][0]})
    t = pd.DataFrame(rows)
    t['rule'] = t.point.map(RULE)
    t.to_csv(HERE/f'replay_{label}.csv', index=False)
    g = t.groupby('point')
    table = pd.DataFrame({'n': g.size(), 'Eingriff': g.reason.apply(lambda x: (x == 'intervention').mean()),
        'kein_Eingriff_wie_Bank': g.reason.apply(lambda x: (x == 'no_change').mean()),
        'Enthaltung': g.reason.apply(lambda x: (x == 'epistemic_abstention').mean()), 'Gleichstand': g.reason.apply(lambda x: (x == 'tie').mean()),
        'Bankprognose_Regel': g.bank_is_rule.mean(), 'PSP_will_Regel': g.preference_is_rule.mean(),
        'Modus_D': g['mode'].apply(lambda x: (x == 'D').mean()), 'ERM_T_je_Option': g.erm_T.mean()/2, 'ERM_D_je_Option': g.erm_D.mean()/2,
        'ERM_T_nur_eine_Option': g.apply(lambda x: (x.erm_T_rule != x.erm_T_other).mean(), include_groups=False),
        'alte_Policy_Eingriff': g.old_selected.apply(lambda x: x.notna().mean()),
        'alte_Policy_Regel': g.apply(lambda x: (x.old_selected == x.rule).mean(), include_groups=False),
        'neu_Eingriff_Regel': g.apply(lambda x: (x.selected == x.rule).mean(), include_groups=False)})
    flips = t[t.erm_T_rule != t.erm_T_other]
    lines = [f'# Revision 02 · Offline-Replay ({label}: τ_T {tau_T}, τ_D {tau_D})', '',
             f'{len(t)} Entscheidungen aus cv_olsv (12 Seeds). Anteile je Punkt; Regeloption = Option der festen Regel.', '',
             md(table.round(3)), '',
             f"Gesamt: Eingriff {(t.reason == 'intervention').mean():.3f}, wie Bank {(t.reason == 'no_change').mean():.3f}, "
             f"Enthaltung {(t.reason == 'epistemic_abstention').mean():.3f}, Modus D {(t['mode'] == 'D').mean():.3f}",
             f'ERM nur für eine der beiden Optionen (T): {len(flips)/len(t):.3f}; dort dreht die Bewertungsart die Präferenz in '
             f'{(np.sign(flips.V_T_rule_minus_other) != np.sign(flips.mu_T_rule_minus_other)).mean():.3f} der Fälle (gegenüber reinem Mittel).']
    (HERE/f'replay_{label}.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
