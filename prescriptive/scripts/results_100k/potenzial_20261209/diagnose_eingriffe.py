"""Greift die Conformance-Policy zu wenig ein oder entscheidet sie falsch? (2026-12-09 vormittags, Nutzerfrage nach maximum.md)
Für die reine Conformance-Policy (cvd), Rev 04 NB P80 und zum Vergleich die beste feste Regel (senden + ohne FT, sonst Bank), 12 Seeds × 200
bewertete Fälle (Application_700 … 899):
1. Jeder Besuch eines Entscheidungspunkts mit ≥ 2 Optionen (choices.pkl) wird zugeordnet: Policy setzt durch (Audit OVERRIDE), Policy verzichtet
   (Audit NO_OVERRIDE: Enthaltung, Gleichstand, Ziehfehler) oder nicht abgedeckt (kein Audit, z. B. spätere Besuche an angebot_nachlegen wegen
   first_only) – dann entscheidet der Simulator (Bank).
2. Schädliche Ausführungen nach bekanntem Mechanismus des Soll-Modells: nachlegen O_Create Offer (neues Angebot ohne Senden, R1); Konzept A_Accepted
   mit späterem A_Incomplete (C2); nach Vervollst. A_Accepted, obwohl schon angenommen (doppelte Annahme); Leads start mit doppeltem
   W_Handle leads|start (macht der Simulator selbst in ≈ 4 % der begonnenen Leads, auch bei der Bank).
3. Alignment-Züge je Fall (wie maximum.py) und je Entscheider die R1-Züge „−O_Sent …“ in Fällen mit/ohne O_Create Offer an nachlegen.
Ausgabe: diagnose_eingriffe.md, diagnose_besuche.csv.
"""
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):os.environ[_v] = '1'
import json
from multiprocessing import get_context
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RES = ROOT/'prescriptive/policies/uncertainty_policy/results'
sys.path.insert(0, str(HERE))
from leads_abweichungen import _setup, moves

RUNS = {'reine Conformance': RES/'cvd_12seeds_20261209', 'Rev 04 P80': RES/'cv4_c80_12seeds_20261208'}
FIXED = {'senden + ohne FT': lambda s: HERE/f'senden_ohne_ft_seed{s}'}
number = lambda c: int(str(c).rsplit('_', 1)[-1])
LABEL = {'angebot_nachlegen': 'nachlegen', 'annehmen_bei_konzept': 'Konzept', 'annehmen_nach_vervollstaendigung': 'nach Vervollst.',
         'handle_leads': 'Leads'}


def load(arm, s):
    if arm in RUNS:
        d = RUNS[arm]/f'seed{s}/online'
        choices, events = pd.read_pickle(d/'choices.pkl'), pd.read_pickle(d/'events.pkl')
        audit = pd.DataFrame(json.loads((d/'audit/decisions.json').read_text()))
    else:
        d = FIXED[arm](s)
        choices, events, audit = pd.read_csv(d/'choices.csv'), pd.read_pickle(d/'events.pkl'), None
    choices = choices[choices.case.map(number).between(700, 899) & (choices.options >= 2)].copy()
    events = events[events['case:concept:name'].map(number).between(700, 899)]
    if audit is not None and len(audit):
        a = audit[['case', 'point', 'time', 'decision', 'reason']].copy()
        a['key'] = a.time.round(6)
        choices['key'] = choices.time.round(6)
        choices = choices.merge(a.drop(columns='time'), on=['case', 'point', 'key'], how='left')
        choices['decider'] = np.select([choices.decision == 'OVERRIDE', choices.decision.notna()], ['Policy', 'Policy verzichtet'], 'nicht abgedeckt')
    else:
        choices['decider'] = np.where(choices.choice.notna(), 'Regel', 'Bank')   # Regel gibt an Punkten ohne Regel None zurück
    choices['arm'], choices['seed'] = arm, s
    choices['choice'] = executed(choices, events)                     # ausgeführte Option (choices.pkl hat nur die Rückgabe der Policy)
    return choices, events


OPTIONS = {'angebot_nachlegen': ('O_Create Offer', 'O_Sent (mail and online)'), 'annehmen_bei_konzept': ('A_Accepted', 'W_Complete application|start'),
           'annehmen_nach_vervollstaendigung': ('A_Accepted', 'W_Complete application|resume'),
           'handle_leads': ('W_Handle leads|start', 'W_Handle leads|withdraw')}


def executed(choices, events):
    tok = events['concept:name'].where(events['lifecycle:transition'] == 'complete',
                                       events['concept:name'] + '|' + events['lifecycle:transition'].astype(str))
    ts = pd.to_datetime(events['time:timestamp']).map(lambda x: x.timestamp())
    by_case = {c: list(zip(ts[idx], tok[idx])) for c, idx in events.groupby('case:concept:name', sort=False).groups.items()}
    out = []
    for r in choices.itertuples():
        opts = OPTIONS.get(r.point, ())
        hit = next((o for t, o in sorted(by_case.get(r.case, [])) if t >= r.time - 1e-3 and o in opts), None)
        out.append(hit)
    return out


def harmful(choices, events):
    times = {}
    for c, e in events.groupby('case:concept:name', sort=False):
        acc = e[(e['concept:name'] == 'A_Accepted') & (e['lifecycle:transition'] == 'complete')]
        inc = e[e['concept:name'] == 'A_Incomplete']
        leads = e[(e['concept:name'] == 'W_Handle leads') & (e['lifecycle:transition'] == 'start')]
        ts = lambda x: pd.to_datetime(x['time:timestamp']).map(lambda t: t.timestamp()).tolist()
        times[c] = (ts(acc), ts(inc), len(leads))
    out = []
    for r in choices.itertuples():
        acc, inc, leads = times.get(r.case, ([], [], 0))
        if r.point == 'angebot_nachlegen':h = r.choice == 'O_Create Offer'
        elif r.point == 'annehmen_bei_konzept':h = r.choice == 'A_Accepted' and any(t > r.time for t in inc)
        elif r.point == 'annehmen_nach_vervollstaendigung':h = r.choice == 'A_Accepted' and any(t < r.time - 1e-6 for t in acc)
        elif r.point == 'handle_leads':h = r.choice == 'W_Handle leads|start' and leads >= 2
        else:h = False
        out.append(bool(h))
    return out


def main():
    _setup()
    from prescriptive.policies.konformanz_policy import projektion_events
    arms = list(RUNS) + list(FIXED)
    visits, traces = [], {}
    for arm in arms:
        for s in range(12):
            ch, ev = load(arm, s)
            ch['harmful'] = harmful(ch, ev)
            visits.append(ch)
            for c, part in ev.groupby('case:concept:name', sort=False):traces[arm, s, number(c)] = projektion_events(part.to_dict('records'))
    visits = pd.concat(visits, ignore_index=True)
    visits.drop(columns=[c for c in ('key',) if c in visits]).to_csv(HERE/'diagnose_besuche.csv', index=False)
    unique = sorted(set(traces.values()))
    with get_context('spawn').Pool(8, initializer=_setup) as pool:
        result = dict(zip(unique, pool.map(moves, unique, chunksize=8)))
    cases = {a: 2400 for a in arms}
    lines = ['# Greift die Conformance-Policy zu wenig ein oder entscheidet sie falsch?', '',
             '12 Seeds × 200 bewertete Fälle; Angaben je 100 Fälle. „schädlich“ = Ausführung mit bekanntem Abweichungsmechanismus (siehe Kopf von '
             'diagnose_eingriffe.py).', '']
    for arm in arms:
        v = visits[visits.arm == arm]
        lines += [f'## {arm}', '', '| Punkt | Entscheider | Besuche | ausgeführt (Anteil) | schädlich |', '|---|---|---|---|---|']
        for (point, decider), g in v.groupby(['point', 'decider']):
            shares = ', '.join(f'{o}: {100*x:.0f} %' for o, x in g.choice.value_counts(normalize=True).items())
            reasons = ''
            if decider == 'Policy verzichtet':reasons = ' (' + ', '.join(f'{k}: {n}' for k, n in g.reason.value_counts().items()) + ')'
            lines.append(f'| {LABEL.get(point, point)} | {decider}{reasons} | {100*len(g)/cases[arm]:.1f} | {shares} | '
                         f'{100*g.harmful.sum()/cases[arm]:.2f} |')
        # R1-Züge je Fall nach Entscheider des O_Create Offer an nachlegen
        r1 = {}
        for (a, s, n), t in traces.items():
            if a != arm:continue
            r1[s, n] = sum(m.startswith('−O_Sent') for m in result[t][1])
        nl = v[(v.point == 'angebot_nachlegen') & (v.choice == 'O_Create Offer')]
        by = {}
        for decider, g in nl.groupby('decider'):
            keys = {(r.seed, number(r.case)) for r in g.itertuples()}
            by[decider] = sum(r1.get(k, 0) for k in keys)
        total = sum(r1.values())
        lines += ['', f'R1-Züge „−O_Sent …“: {100*total/cases[arm]:.1f} je 100 Fälle; davon in Fällen mit O_Create Offer an nachlegen durch ' +
                  ', '.join(f'{d}: {100*x/cases[arm]:.1f}' for d, x in by.items()) +
                  f'; in Fällen ohne solches O_Create Offer: {100*(total-sum(by.values()))/cases[arm]:.1f}', '']
    (HERE/'diagnose_eingriffe.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
