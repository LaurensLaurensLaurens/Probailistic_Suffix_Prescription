"""Erkundung für ein neues normatives Modell (2026-12-08, Nutzer: Modell so anpassen, dass die Policy Conformance bewirken kann,
realistisch, Bank nicht komplett unkonform, möglichst wie die Bank es gerne hätte).

1. Kontext an den vier Wahlpunkten (Bank-Arm Aufbau F, 12 Seeds; echter Log): welche Ereignisse liegen vor dem Entscheidungs-Event.
2. Simulator-RCT (Optionen 50/50): Wirkung jeder Option auf Folgemerkmale des Falls (Angebote, Unvollständig-Runden, Storno, ...).
Ausgabe erkunden.md
"""
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RES = ROOT/'prescriptive/policies/uncertainty_policy/results'
RCT = ROOT/'prescriptive/scripts/results_100k/rct_tlearner_20261118'
CATALOG = ROOT/'prescriptive/policies/ev_policy_event_costs/results/d_oe_zustand_20261115/catalog.yaml'
RULE = {'handle_leads': 'W_Handle leads|withdraw', 'annehmen_bei_konzept': 'A_Accepted',
        'annehmen_nach_vervollstaendigung': 'A_Accepted', 'angebot_nachlegen': 'O_Sent (mail and online)'}


def tok(e):
    return f"{e['concept:name']}|{e['lifecycle:transition']}"


def features(tokens, i):
    """Folgemerkmale ab Position i (Entscheidungs-Event) bis Fallende."""
    after = tokens[i+1:]
    c = lambda t: sum(x == t for x in after)
    seq = [x for x in after if x.endswith('|complete') and x.split('|')[0] in ('O_Create Offer', 'O_Created', 'O_Sent (mail and online)',
                                                                                  'O_Sent (online only)')]
    batch = sum(1 for a, b in zip(seq, seq[1:]) if a == 'O_Created|complete' and b == 'O_Create Offer|complete')
    return {'angebote': c('O_Create Offer|complete'), 'varianten_vor_versand': batch, 'unvollst': c('A_Incomplete|complete'),
            'pruefungen': c('W_Validate application|start'), 'o_storno': c('O_Cancelled|complete'),
            'o_returned': c('O_Returned|complete'), 'nachfassen': c('W_Call after offers|start'),
            'a_cancelled': int(c('A_Cancelled|complete') > 0), 'a_denied': int(c('A_Denied|complete') > 0),
            'o_accepted': int(c('O_Accepted|complete') > 0), 'betrug': int(c('W_Assess potential fraud|start') > 0),
            'vervollst_start': c('W_Complete application|start'), 'vervollst_resume': c('W_Complete application|resume'),
            'akzeptiert_spaeter': c('A_Accepted|complete')}


def main():
    os.environ['PSP_CATALOG'] = str(CATALOG)
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import interventions
    from interventions.work_state import WorkState
    points = [p for p in interventions.choice_points('bpic17') if p.kind == 'control_flow']
    decision = {p.name: f'{p.activity}|{p.lifecycle}' for p in points}
    otok = {p.name: {interventions.option_token(o): o for o in p.options} for p in points}

    def visits(events_by_case, first_only=True):
        rows = []
        for case, part in events_by_case:
            ev = part[['concept:name', 'lifecycle:transition']].to_dict('records')
            tokens = [tok(e) for e in ev]
            state, seen = WorkState(), {}
            for i in range(len(tokens)-1):
                state.push(tokens[i])
                for p in points:
                    if tokens[i] != decision[p.name] or tokens[i+1] not in otok[p.name]:continue
                    if sum(state.permits(interventions.option_token(o)) for o in p.options) < 2:continue
                    seen[p.name] = seen.get(p.name, 0)+1
                    if first_only and seen[p.name] > 1:continue
                    pre = tokens[:i]
                    rows.append({'case': case, 'point': p.name, 'visit': seen[p.name], 'option': otok[p.name][tokens[i+1]],
                                 'rule': int(otok[p.name][tokens[i+1]] == RULE[p.name]),
                                 'pre_vervollst_start': sum(x == 'W_Complete application|start' for x in pre),
                                 'pre_angebote': sum(x == 'O_Create Offer|complete' for x in pre),
                                 'pre_unvollst': sum(x == 'A_Incomplete|complete' for x in pre),
                                 'pre_leads_start': sum(x == 'W_Handle leads|start' for x in pre),
                                 'pre_submitted': int('A_Submitted|complete' in pre),
                                 'pre_concept': int('A_Concept|complete' in pre),
                                 'pre_nachfassen': sum(x == 'W_Call after offers|start' for x in pre),
                                 'pre_len': len(pre), 'kontext': ' '.join(x.split('|')[0][:14]+'|'+x.split('|')[1][:3] for x in pre[-4:]),
                                 **features(tokens, i+1)})
        return pd.DataFrame(rows)

    bank = pd.concat([pd.read_pickle(RES/f'cv_olsv_12seeds_20261208/seed{s}/bank/events.pkl') for s in range(12)])
    bank = bank.sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    vb = visits(bank.groupby('case:concept:name', sort=False), first_only=False)
    rct = pd.read_pickle(RCT/'rct_log_raw.pkl')
    rct['case:concept:name'] = rct['case:concept:name'].astype(str)
    rct = rct[rct['case:concept:name'].str.rsplit('_', n=1).str[-1].astype(int) < 3300]
    rct = rct.sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    vr = visits(rct.groupby('case:concept:name', sort=False), first_only=True)
    vb.to_pickle(HERE/'besuche_bank.pkl');vr.to_pickle(HERE/'besuche_rct.pkl')
    feats = ['angebote', 'varianten_vor_versand', 'unvollst', 'pruefungen', 'o_storno', 'o_returned', 'nachfassen', 'a_cancelled', 'a_denied',
             'o_accepted', 'betrug', 'vervollst_start', 'vervollst_resume', 'akzeptiert_spaeter']
    lines = ['# Erkundung für ein Bank-Soll-Modell', '']
    for p in points:
        b, r = vb[vb.point == p.name], vr[vr.point == p.name]
        lines += [f'## {p.name}', '', f'Bank: {len(b)} echte Wahlen ({(b.visit == 1).sum()} erste Besuche), Regeloption {b.rule.mean():.3f}; '
                  f'RCT erste Besuche {len(r)}', '',
                  'Kontext (letzte 4 Events vor dem Entscheidungs-Event), Bank, häufigste:', '']
        top = b.groupby('kontext').agg(n=('rule', 'size'), regel=('rule', 'mean')).sort_values('n', ascending=False).head(6)
        lines += [f'- {k}: n {v.n}, Regeloption {v.regel:.2f}' for k, v in top.iterrows()]
        lines += ['', 'Vorgeschichte (Bank, Mittel je Option: Regeloption / andere):', '']
        for col in ('pre_vervollst_start', 'pre_angebote', 'pre_unvollst', 'pre_leads_start', 'pre_submitted', 'pre_nachfassen', 'pre_len'):
            g = b.groupby('rule')[col].mean()
            lines.append(f'- {col}: {g.get(1, np.nan):.2f} / {g.get(0, np.nan):.2f}')
        lines += ['', 'RCT-Wirkung der Option auf Folgemerkmale (Regeloption − andere, ± SE; Mittel Bank-Arm):', '']
        for f in feats:
            g = r.groupby('rule')[f]
            m, v, n = g.mean(), g.var(ddof=1), g.size()
            se = np.sqrt(v[1]/n[1]+v[0]/n[0])
            lines.append(f'- {f}: Regel {m[1]:.3f}, andere {m[0]:.3f}, Δ {m[1]-m[0]:+.3f} ± {se:.3f}; Bank {b[f].mean():.3f}')
        lines.append('')
    (HERE/'erkunden.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
