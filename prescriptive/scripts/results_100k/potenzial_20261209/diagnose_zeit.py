"""Durchlaufzeit: Greifen die zeitorientierten PSP-Policies zu wenig ein oder entscheiden sie falsch? (2026-12-09 vormittags, Nutzerfrage
„und bei Durchlaufzeit?“ nach diagnose_eingriffe.py). Maßstab ist die feste Regel (Fast Track am Konzept, A_Accepted nach Vervollst., senden,
Leads withdraw): im Simulator für praktisch jeden Fall die schnellere Option (Befund 11-19, abweichungen_regel.py).
Läufe: cv_olsv (CV/ERM, nur Zeit), Revision 02, Revision 03 P90, Revision 04 NB P90; 12 Seeds × 200 bewertete Fälle.
1. Jeder Besuch mit ≥ 2 Optionen: Entscheider aus dem Audit (Policy setzt durch / Policy verzichtet: bank_best, no_change, Enthaltung /
   nicht abgedeckt: kein Audit, z. B. spätere nachlegen-Besuche) und ausgeführte Option aus den Events; „langsam“ = nicht die Regeloption.
2. Je Fall gepaart mit demselben Fall (Seed, Fallnummer) im Regel-Lauf: Δ Durchlaufzeit (Lauf − Regel). Fälle nach Abweichung von der Regel
   gruppiert: keine / nur durch nicht entschiedene Besuche (Bank) / durch die Policy selbst (je Punkt). Beitrag = Summe Δ / alle Fälle.
Ausgabe: diagnose_zeit.md, diagnose_zeit_faelle.csv.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RES = ROOT/'prescriptive/policies/uncertainty_policy/results'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent/'modellvergleich_20261116'))
from diagnose_eingriffe import LABEL, executed, number
from f_zwoelf_auswerten import folder

RUNS = {'cv_olsv (nur Zeit)': RES/'cv_olsv_12seeds_20261208', 'Revision 02': RES/'cv2_olsv_12seeds_20261208',
        'Revision 03 P90': RES/'cv3_p90_12seeds_20261208', 'Revision 04 NB P90': RES/'cv4_c90_12seeds_20261208'}
RULE = {'angebot_nachlegen': 'O_Sent (mail and online)', 'annehmen_bei_konzept': 'A_Accepted', 'annehmen_nach_vervollstaendigung': 'A_Accepted',
        'handle_leads': 'W_Handle leads|withdraw'}


def visits(run, s):
    d = RUNS[run]/f'seed{s}/online'
    ch, ev = pd.read_pickle(d/'choices.pkl'), pd.read_pickle(d/'events.pkl')
    ch = ch[ch.case.map(number).between(700, 899) & (ch.options >= 2)].copy()
    ev = ev[ev['case:concept:name'].map(number).between(700, 899)]
    a = pd.DataFrame(json.loads((d/'audit/decisions.json').read_text()))
    a['decision'] = a['decision'] if 'decision' in a else np.where(a.reason == 'intervene', 'OVERRIDE', 'NO_OVERRIDE')
    a['key'], ch['key'] = a.time.round(6), ch.time.round(6)
    ch = ch.merge(a[['case', 'point', 'key', 'decision', 'reason']], on=['case', 'point', 'key'], how='left')
    ch['decider'] = np.select([ch.decision == 'OVERRIDE', ch.decision.notna()], ['Policy', 'Policy verzichtet'], 'nicht abgedeckt')
    ch['choice'] = executed(ch, ev)
    ch['slow'] = ch.choice.notna() & (ch.choice != ch.point.map(RULE))
    ch['run'], ch['seed'], ch['n'] = run, s, ch.case.map(number)
    paired = pd.read_csv(RES/RUNS[run].name/f'seed{s}/paired_cases.csv', usecols=['case_number', 'cycle_days_policy', 'cycle_days_bank'])
    paired['n'] = paired.case_number.map(number)
    return ch, paired


def main():
    rule = {s: pd.read_csv(Path(folder('regel', s))/'case_costs.csv', usecols=['case:concept:name', 'cycle_days'])
            .assign(n=lambda f: f['case:concept:name'].map(number)).set_index('n').cycle_days for s in range(12)}
    lines = ['# Durchlaufzeit: zu wenig Eingriff oder falsche Entscheidungen? (Maßstab feste Regel, 12 Seeds × 200 Fälle)', '',
             'Besuche je 100 Fälle; „langsam“ = ausgeführte Option ist nicht die Regeloption. Beiträge: Δ Durchlaufzeit gegen denselben Fall im '
             'Regel-Lauf, summiert über die Gruppe und geteilt durch alle 2.400 Fälle (Tage je Fall; + = langsamer als die Regel).', '']
    rows = []
    for run in RUNS:
        parts = [visits(run, s) for s in range(12)]
        v = pd.concat([p[0] for p in parts], ignore_index=True)
        cases = pd.concat([p[1].assign(seed=s) for s, p in enumerate(parts)], ignore_index=True)
        cases['rule'] = [rule[s].get(n, np.nan) for s, n in zip(cases.seed, cases.n)]
        cases['delta'] = cases.cycle_days_policy - cases.rule
        slow = v[v.slow]
        pol = slow[slow.decider == 'Policy'].groupby(['seed', 'n']).point.apply(lambda p: ' + '.join(sorted({LABEL[x] for x in p})))
        bank = slow[slow.decider != 'Policy'].groupby(['seed', 'n']).size()
        key = list(zip(cases.seed, cases.n))
        cases['group'] = ['Policy: ' + pol[k] if k in pol.index else ('nur Bank (kein Eingriff)' if k in bank.index else 'keine Abweichung')
                          for k in key]
        cases['run'] = run
        rows.append(cases)
        gain = (cases.cycle_days_bank - cases.cycle_days_policy).mean()
        rule_gain = (cases.cycle_days_bank - cases.rule).mean()
        lines += [f'## {run}', '', f'Zeitvorteil gegen Bank {gain:+.2f} d, Regel {rule_gain:+.2f} d → Lücke zur Regel {cases.delta.mean():+.2f} d je Fall.', '',
                  '| Punkt | Entscheider | Besuche | langsame Option ausgeführt |', '|---|---|---|---|']
        for (point, decider), g in v.groupby(['point', 'decider']):
            reasons = ''
            if decider == 'Policy verzichtet':reasons = ' (' + ', '.join(f'{k} {n}' for k, n in g.reason.value_counts().items()) + ')'
            lines.append(f'| {LABEL[point]} | {decider}{reasons} | {100*len(g)/2400:.1f} | {100*g.slow.mean():.0f} % |')
        lines += ['', '| Fälle | Anteil | Δ je Fall in der Gruppe (d) | Beitrag zur Lücke (d je Fall) |', '|---|---|---|---|']
        for grp, g in sorted(cases.groupby('group'), key=lambda x: -x[1].delta.sum()):
            lines.append(f'| {grp} | {100*len(g)/len(cases):.1f} % | {g.delta.mean():+.2f} | {g.delta.sum()/len(cases):+.3f} |')
        lines.append('')
    pd.concat(rows).to_csv(HERE/'diagnose_zeit_faelle.csv', index=False)
    (HERE/'diagnose_zeit.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
