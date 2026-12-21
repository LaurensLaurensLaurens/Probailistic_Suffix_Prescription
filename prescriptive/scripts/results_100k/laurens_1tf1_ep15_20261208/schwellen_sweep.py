"""Feste Abweichungsschwelle neu setzen: Sweep über die Grenze für V_D an den 828 Online-Entscheidungen des CV/ERM-Laufs
Laurens-1TF1 ep15 (2026-12-08, Nutzer: „wenn du die Schwelle fest neu setzen würdest, wo?“).

Je Schwelle c die Wahl nach der CV/ERM-Regel (Ausschluss wie im Lauf; Kandidaten = gültige Optionen + Bank-Mischung;
min V_T unter V_D ≤ c, sonst min V_D; Gleichstand → Bank) aus den gespeicherten V_T/V_D. Bewertet mit der RCT-Wahrheit
der Effektgruppe (Gruppenmittel Restzeit/Abweichungen je Option aus truth.pkl; Bank = Mittel mit den Bankgewichten der
Entscheidung). Erste Näherung: spätere Besuche und Fortsetzung wie im RCT, nicht wie online. Ausgabe schwellen_sweep.csv/.md.
"""
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_online_200_tf1ep15_20261208'
TRUTH = ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep15_20261205/truth.pkl'
BANK = '__bank__'


def main():
    spec = importlib.util.spec_from_file_location('ev', ROOT/'prescriptive/scripts/evaluate_v5_checkpoint.py')
    sys.argv = ['x']
    ev = importlib.util.module_from_spec(spec);spec.loader.exec_module(ev)
    t = pd.read_pickle(TRUTH).groupby(['point', 'group', 'observed'])[['rest_tage', 'abweichungen']].mean()
    events = pd.read_pickle(RUN/'online/events.pkl')
    events['t'] = pd.to_datetime(events['time:timestamp']).map(lambda x: x.timestamp())
    first = {c: p.sort_values('t').iloc[0] for c, p in events.groupby('case:concept:name')}
    rows = []
    for d in json.loads((RUN/'online/audit/decisions.json').read_text()):
        if 'summaries' not in d:continue
        f = first[d['case']]
        group = ev.context(d['point'], f, (d['time']-f['t'])/86400)
        S, w = d['summaries'], d['bank_weights']
        try:
            truth = {o: t.loc[(d['point'], group, o)] for o in d['options']}
        except KeyError:
            continue
        truth[BANK] = sum(w[o]*truth[o] for o in d['options'])
        rows.append({'point': d['point'], 'valid': d['valid'], 'options': d['options'], 'truth': truth,
                     'VT': {k: S[k]['V_T'] for k in S}, 'VD': {k: S[k]['V_D'] for k in S}})
    order = lambda r, c: (r['VT'][c], c != BANK)
    result = []
    bank_vd = np.array([r['VD'][BANK] for r in rows])
    for limit in [1.6, 1.8, 2.0, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.8, 3.0, 3.5, 99]:
        dT = dD = 0.0;time_mode = interv = 0
        for r in rows:
            cands = list(r['valid'])+[BANK]
            feas = [c for c in cands if r['VD'][c] <= limit]
            if r['valid'] and feas:
                pick = min(feas, key=lambda c: order(r, c));time_mode += 1
            elif r['valid']:
                pick = min(cands, key=lambda c: (r['VD'][c], c != BANK))
            else:
                pick = BANK
            interv += pick != BANK
            dT += r['truth'][pick]['rest_tage']-r['truth'][BANK]['rest_tage']
            dD += r['truth'][pick]['abweichungen']-r['truth'][BANK]['abweichungen']
        n = len(rows)
        result.append({'schwelle': limit, 'zeitmodus': time_mode/n, 'eingriffe': interv/n,
                       'restzeit_gg_bank_tage': dT/n, 'abweichungen_gg_bank': dD/n})
    r = pd.DataFrame(result)
    r.to_csv(OUT/'schwellen_sweep.csv', index=False)
    q = {f'q{int(p*100)}': float(np.quantile(bank_vd, p)) for p in (.25, .4, .5, .6, .75)}
    by_point = pd.DataFrame([{'point': x['point'], 'VD_bank': x['VD'][BANK]} for x in rows]).groupby('point').VD_bank.median().round(2).to_dict()
    text = ['# Sweep feste Abweichungsschwelle (Laurens-1TF1 ep15, 828 Online-Entscheidungen, Bewertung mit RCT-Gruppenwahrheit)', '',
            f'Entscheidungen mit Gruppenwahrheit: {len(rows)}', f'V_D der Bank-Mischung, Quantile: {json.dumps({k: round(v, 2) for k, v in q.items()})}',
            f'Median V_D Bank je Punkt: {json.dumps(by_point, ensure_ascii=False)}', '', '```', r.round(3).to_string(index=False), '```',
            '', 'Restzeit/Abweichungen: mittlere Differenz der gewählten Option zur Bank je Entscheidung (negativ = besser), '
            'RCT-Fortsetzung, ohne Folgeeffekte auf spätere Besuche.']
    (OUT/'schwellen_sweep.md').write_text('\n'.join(text)+'\n')
    print('\n'.join(text))


if __name__ == '__main__':
    main()
