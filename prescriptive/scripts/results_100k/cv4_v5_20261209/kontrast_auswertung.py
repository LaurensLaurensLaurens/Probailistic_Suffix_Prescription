"""Rev 04 v5: q 3 gegen Kontrast-NB δ 0,1 / 0,2 (12 Seeds, gleiche Bank). Gepaarte Armvergleiche je Seed und ausgeführte Wahlen je
Punkt × Effektgruppe gegen RCT-Gruppenwahrheit (wie offline_varianten.py). Aufruf aus prescriptive/: python <dieses Skript>."""
import json, glob, collections
import numpy as np, pandas as pd
RES = 'policies/uncertainty_policy/results'
ARMS = {'q3': 'cv4v5_q3_12seeds_20261209', 'δ0,1': 'cv4v5_kontrast010_12seeds_20261209', 'δ0,2': 'cv4v5_kontrast020_12seeds_20261209'}
W = json.load(open('scripts/results_100k/laurens_1tf1_ep15_20261208/online_gegen_wahrheit.json'))['wahrheit']
tr = {(w['point'], w['group'], w['observed']): (w['T'], w['D']) for w in W}
S = {a: json.load(open(f'{RES}/{f}/summary_all.json')) for a, f in ARMS.items()}
out = ['# Rev 04 v5: Niveau-NB q 3 gegen Kontrast-NB δ 0,1 / 0,2 (12 Seeds × 200, gleiche Bank)', '']
out.append('| Arm | Zeit gegen Bank (d) | Abw. je Fall | konform (pp) | Policy d / % / D |'); out.append('|---|---|---|---|---|')
for a, s in S.items():
    out.append(f"| {a} | {s['mean_gain_days']:+.2f} ± {s['se_between_seeds_days']:.2f} | {s['mean_deviation_change']:+.3f} ± {s['se_between_seeds_deviations']:.3f} | "
               f"{s['conformant_change_pp']:+.1f} ± {s['se_between_seeds_conformant_pp']:.1f} | {s['policy_mean_cycle_days']:.2f} / {s['policy_conformant_pct']:.1f} / {s['policy_mean_deviations']:.3f} |")
banks = {a: (round(s['bank_mean_cycle_days'], 6), round(s['bank_mean_deviations'], 6)) for a, s in S.items()}
out += ['', f'Bank je Arm identisch: {len(set(banks.values())) == 1} {banks}', '', 'Gepaart je Seed (Arm A − Arm B, positiv = A schneller bzw. mehr Abweichungen):']
for a, b in (('δ0,1', 'q3'), ('δ0,1', 'δ0,2'), ('δ0,2', 'q3')):
    seeds = sorted(set(S[a]['per_seed']) & set(S[b]['per_seed']), key=int)
    g = np.array([S[a]['per_seed'][k]['mean_gain_days'] - S[b]['per_seed'][k]['mean_gain_days'] for k in seeds])
    d = np.array([S[a]['per_seed'][k]['mean_deviation_change'] - S[b]['per_seed'][k]['mean_deviation_change'] for k in seeds])
    c = np.array([S[a]['per_seed'][k]['conformant_change_pp'] - S[b]['per_seed'][k]['conformant_change_pp'] for k in seeds])
    se = lambda x: x.std(ddof=1) / np.sqrt(len(x))
    out.append(f'- {a} − {b}: Zeit {g.mean():+.2f} ± {se(g):.2f} d, Abw. {d.mean():+.3f} ± {se(d):.3f}, konform {c.mean():+.1f} ± {se(c):.1f} pp')
def group(p, amt, goal, typ, dur):
    if p in ('annehmen_bei_konzept', 'handle_leads'): return 'Betrag < 11.000' if amt < 11000 else 'Betrag >= 11.000'
    if p == 'annehmen_nach_vervollstaendigung':
        if dur >= 1: return 'Dauer >= 1 Tag'
        return '< 1 Tag, Auto/Umschuldung' if goal in ('Car', 'Existing loan takeover') else '< 1 Tag, anderer Zweck'
    if p == 'channel+angebot_nachlegen':
        if dur >= 1.71: return 'Dauer >= 1,71 Tage'
        return '< 1,71 Tage, Betrag < 11.000' if amt < 11000 else '< 1,71 Tage, Betrag >= 11.000'
    if dur >= 7: return 'Dauer >= 7 Tage'
    return '< 7 Tage, Limit raise' if typ == 'Limit raise' else '< 7 Tage, anderer Antragstyp'
rows = collections.defaultdict(list)
for a, f in ARMS.items():
    for sd in sorted(glob.glob(f'{RES}/{f}/seed*')):
        ev = pd.read_pickle(f'{sd}/online/events.pkl'); ev['t'] = pd.to_datetime(ev['time:timestamp']).astype('int64') / 1e9
        g = ev.groupby('case:concept:name'); start = g['t'].min()
        amt, goal, typ = g['case:RequestedAmount'].first(), g['case:LoanGoal'].first(), g['case:ApplicationType'].first()
        for d in json.load(open(f'{sd}/online/audit/decisions.json')):
            c = d['case']
            if c not in start.index or d.get('visit', 1) != 1 or 'V_T' not in d: continue
            p = d['point']; gr = group(p, amt[c], goal[c], typ[c], (d['time'] - start[c]) / 86400)
            t = {o: tr[(p, gr, o)] for o in d['options']}
            rows[a].append(dict(point=p, group=gr, t=t, ex=d['executed'], bank=d['bank_drawn']))
out += ['', 'Ausgeführte Wahl je Entscheidung (1. Besuch) gegen RCT-Gruppenwahrheit, Mittel gegen Bankziehung:', '',
        '| Arm | n | ΔT d | ΔD | wahr konformste Option |', '|---|---|---|---|---|']
for a, rr in [('Bank', rows['q3'])] + list(rows.items()):
    pick = (lambda r: r['bank']) if a == 'Bank' else (lambda r: r['ex'])
    dT = np.mean([r['t'][pick(r)][0] - r['t'][r['bank']][0] for r in rr]); dD = np.mean([r['t'][pick(r)][1] - r['t'][r['bank']][1] for r in rr])
    ok = np.mean([r['t'][pick(r)][1] == min(v[1] for v in r['t'].values()) for r in rr])
    out.append(f'| {a} | {len(rr)} | {dT:+.2f} | {dD:+.3f} | {ok:.0%} |')
out += ['', 'Anteil wahr konformste Option je Gruppe (Bank aus q3-Lauf | q3 | δ0,1 | δ0,2), wahre ΔD zwischen Optionen:', '']
keys = sorted({(r['point'], r['group']) for r in rows['q3']})
for k in keys:
    vals = []
    for a, rr in [('Bank', rows['q3'])] + list(rows.items()):
        sub = [r for r in rows[a if a != 'Bank' else 'q3'] if (r['point'], r['group']) == k]
        pick = (lambda r: r['bank']) if a == 'Bank' else (lambda r: r['ex'])
        vals.append(np.mean([r['t'][pick(r)][1] == min(v[1] for v in r['t'].values()) for r in sub]))
    sub = [r for r in rows['q3'] if (r['point'], r['group']) == k][0]['t']
    spread = max(v[1] for v in sub.values()) - min(v[1] for v in sub.values())
    out.append(f"- {k[0][:26]:26s} {k[1]:30s} " + ' | '.join(f'{v:4.0%}' for v in vals) + f"   (wahre D-Spanne {spread:.2f})")
text = '\n'.join(out); print(text); open('scripts/results_100k/cv4_v5_20261209/kontrast_auswertung.md', 'w').write(text + '\n')
