# Offline: Rev-04-Varianten auf den Audit-Entscheidungen von cv4v5_q3_12seeds_20261209 gegen RCT-Gruppenwahrheit (online_gegen_wahrheit.json, 08.12.).
# Aufruf: python offline_varianten.py <Laufordner> <online_gegen_wahrheit.json>; nur erste Besuche, keine Pfadabhängigkeit, je Entscheidung gegen die Bankziehung.
import json, sys, glob, collections
import numpy as np, pandas as pd
R = sys.argv[1]; W = sys.argv[2]
tr = {(w['point'], w['group'], w['observed']): (w['T'], w['D']) for w in json.load(open(W))['wahrheit']}
def group(p, amt, goal, typ, dur):
    if p == 'annehmen_bei_konzept' or p == 'handle_leads':
        return 'Betrag < 11.000' if amt < 11000 else 'Betrag >= 11.000'
    if p == 'annehmen_nach_vervollstaendigung':
        if dur >= 1: return 'Dauer >= 1 Tag'
        return '< 1 Tag, Auto/Umschuldung' if goal in ('Car', 'Existing loan takeover') else '< 1 Tag, anderer Zweck'
    if p == 'channel+angebot_nachlegen':
        if dur >= 1.71: return 'Dauer >= 1,71 Tage'
        return '< 1,71 Tage, Betrag < 11.000' if amt < 11000 else '< 1,71 Tage, Betrag >= 11.000'
    if p == 'neues_angebot_beim_nachfassen':
        if dur >= 7: return 'Dauer >= 7 Tage'
        return '< 7 Tage, Limit raise' if typ == 'Limit raise' else '< 7 Tage, anderer Antragstyp'
rows = []; miss = collections.Counter()
for sd in sorted(glob.glob(f'{R}/seed*')):
    ev = pd.read_pickle(f'{sd}/online/events.pkl')
    ev['t'] = pd.to_datetime(ev['time:timestamp']).astype('int64') / 1e9
    g = ev.groupby('case:concept:name')
    start = g['t'].min(); amt = g['case:RequestedAmount'].first(); goal = g['case:LoanGoal'].first(); typ = g['case:ApplicationType'].first()
    for d in json.load(open(f'{sd}/online/audit/decisions.json')):
        c = d['case']
        if c not in start.index or d.get('visit', 1) != 1: continue
        p = d['point']; gr = group(p, amt[c], goal[c], typ[c], (d['time'] - start[c]) / 86400)
        t = {o: tr.get((p, gr, o)) for o in d['options']}
        if any(v is None for v in t.values()): miss[(p, tuple(d['options']))] += 1; continue
        rows.append(dict(point=p, group=gr, opts=d['options'], t=t, VT=d['V_T'], VD=d['V_D'], sel=d['selected'], bank=d['bank_drawn'],
                         mD={o: d['summaries'][o]['D']['mean'] for o in d['options']}, mT={o: d['summaries'][o]['T']['mean'] for o in d['options']}))
print('Entscheidungen (1. Besuch):', len(rows), 'ohne Wahrheit:', dict(miss))
def r4(q):  # Rev-04-Logik mit anderem q
    def f(r):
        aT = min(r['opts'], key=lambda o: (r['VT'][o], r['VD'][o]))
        return aT if r['VD'][aT] <= q else min(r['opts'], key=lambda o: (r['VD'][o], r['VT'][o]))
    return f
def kontrast(delta):  # Zeit, außer die Zeitoption hat > delta mehr Abw. als die konformste
    def f(r):
        aT = min(r['opts'], key=lambda o: (r['VT'][o], r['VD'][o])); aD = min(r['opts'], key=lambda o: (r['VD'][o], r['VT'][o]))
        return aD if r['VD'][aT] - r['VD'][aD] > delta else aT
    return f
rules = {'Bank (gezogen)': lambda r: r['bank'], 'Rev04 q3 (ausgeführt)': lambda r: r['sel']}
for q in (2.5, 2.0, 1.75, 1.5): rules[f'Rev04 q {q}'] = r4(q)
for dl in (0.3, 0.2, 0.1, 0.0): rules[f'Kontrast-NB ΔD > {dl}'] = kontrast(dl)
rules['nur D (argmin V_D)'] = lambda r: min(r['opts'], key=lambda o: (r['VD'][o], r['VT'][o]))
rules['nur T (argmin V_T)'] = lambda r: min(r['opts'], key=lambda o: (r['VT'][o], r['VD'][o]))
rules['Orakel konform (min D, dann T)'] = lambda r: min(r['opts'], key=lambda o: (r['t'][o][1], r['t'][o][0]))
rules['Orakel Zeit (min T)'] = lambda r: min(r['opts'], key=lambda o: r['t'][o][0])
for lam in (5, 10, 20):
    rules[f'Orakel T + {lam}·D'] = (lambda L: lambda r: min(r['opts'], key=lambda o: r['t'][o][0] + L * r['t'][o][1]))(lam)
def score(f, rr):
    dT = np.mean([r['t'][f(r)][0] - r['t'][r['bank']][0] for r in rr]); dD = np.mean([r['t'][f(r)][1] - r['t'][r['bank']][1] for r in rr])
    ok = np.mean([r['t'][f(r)][1] == min(v[1] for v in r['t'].values()) for r in rr])
    return dT, dD, ok
print(f"\n{'Regel (Wahrheit = RCT-Gruppenmittel, je Entscheidung gegen Bankziehung)':52s} {'ΔT d':>7s} {'ΔD':>7s} {'D-beste':>8s}")
for k, f in rules.items():
    dT, dD, ok = score(f, rows); print(f"{k:52s} {dT:+7.2f} {dD:+7.3f} {ok:8.0%}")
print('\nJe Gruppe: wahre D/T je Option | Anteil gewählt Rev04 / nur D | PSP-D-Richtung richtig')
for (p, gr) in sorted({(r['point'], r['group']) for r in rows}):
    rr = [r for r in rows if (r['point'], r['group']) == (p, gr)]
    opts = rr[0]['opts']
    truth = ', '.join(f"{o.split('|')[-1] if '|' in o else o}: D {rr[0]['t'][o][1]:.2f} T {rr[0]['t'][o][0]:.1f}" for o in opts)
    bestD = min(opts, key=lambda o: rr[0]['t'][o][1])
    sel = np.mean([r['sel'] == bestD for r in rr]); nd = np.mean([rules['nur D (argmin V_D)'](r) == bestD for r in rr]); bk = np.mean([r['bank'] == bestD for r in rr])
    print(f"{p[:24]:24s} {gr:30s} n={len(rr):4d} | {truth} | D-beste gewählt: Bank {bk:.0%} Rev04 {sel:.0%} nurD {nd:.0%}")
