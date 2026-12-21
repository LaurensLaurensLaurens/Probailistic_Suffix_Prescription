"""Kann man Zeit und Conformance gleichzeitig verbessern – im Simulator v5 (Wahrheit) und mit Laurens-1TF1 ep15 (Modell)?
(2026-12-08, Nutzer-Frage.) Grundlage: die 828 Online-Entscheidungen des CV/ERM-Laufs, je Entscheidung RCT-Gruppenwahrheit
(Restzeit, Abweichungen je Option; Bank = Mittel mit den Bankgewichten) und Modellwerte (Mittel und V aus dem Audit).

1. Dominanz je Entscheidung: gibt es eine Option, die in der Wahrheit schneller UND konformer ist als die Bank-Mischung?
2. Wechselkurs über alle Entscheidungen: je λ wählen, was T + λ·D minimiert (Optionen + Bank), einmal mit Wahrheit (Orakel),
   einmal mit Modellwerten (bewertet mit Wahrheit). Gesucht: λ mit ΔT < 0 und ΔD < 0 gegenüber der Bank.
3. Dominanzregel mit dem Modell: eingreifen nur, wenn eine Option laut Modell in T und D besser ist als die Bank (Mittel),
   optional mit gepaartem Rauschtest (|Δ| > 2·SE für T und D, aus draws.npz); bewertet mit Wahrheit.
Erste Näherung: je Entscheidung, RCT-Fortsetzung, ohne Folgeeffekte. Ausgabe beides_besser.md/.json.
"""
import collections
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
    idx = json.loads((RUN/'online/audit/draw_index.json').read_text());z = np.load(RUN/'online/audit/draws.npz')
    pref = collections.defaultdict(dict)
    for r in idx:pref[r['raw_index']][r['variant']] = r['array_prefix']
    rows = []
    for d in json.loads((RUN/'online/audit/decisions.json').read_text()):
        if 'summaries' not in d:continue
        f = first[d['case']]
        group = ev.context(d['point'], f, (d['time']-f['t'])/86400)
        S, w, o = d['summaries'], d['bank_weights'], d['options']
        tr = {x: np.array([t.loc[(d['point'], group, x)].rest_tage, t.loc[(d['point'], group, x)].abweichungen]) for x in o}
        tr[BANK] = sum(w[x]*tr[x] for x in o)
        P = pref[d['raw_index']]
        T = {x: z[P[x]+'_T'].ravel() for x in o};D = {x: z[P[x]+'_D'].ravel() for x in o}
        # Bank exakt als gewichtetes Mittel (ohne Losen je Platz)
        m = {x: np.array([T[x].mean(), D[x].mean()]) for x in o};m[BANK] = sum(w[x]*m[x] for x in o)
        Tb = sum(w[x]*T[x] for x in o);Db = sum(w[x]*D[x] for x in o)  # gepaart je Ziehungsindex
        se = {x: (np.std(T[x]-Tb, ddof=1)/np.sqrt(len(Tb)), np.std(D[x]-Db, ddof=1)/np.sqrt(len(Db))) for x in o}
        rows.append({'point': d['point'], 'group': group, 'options': o, 'truth': tr, 'model': m, 'se': se})
    n = len(rows)
    res = {'entscheidungen': n}
    # 1. Dominanz in der Wahrheit
    dom = [r for r in rows if any((r['truth'][x] < r['truth'][BANK]).all() for x in r['options'])]
    res['wahrheit_dominanz_anteil'] = len(dom)/n
    res['wahrheit_dominanz_je_punkt'] = pd.Series([r['point'] for r in dom]).value_counts().to_dict()
    def evaluate(pick):
        dT = np.mean([r['truth'][pick(r)][0]-r['truth'][BANK][0] for r in rows])
        dD = np.mean([r['truth'][pick(r)][1]-r['truth'][BANK][1] for r in rows])
        return float(dT), float(dD), float(np.mean([pick(r) != BANK for r in rows]))
    best_dom = lambda r: min([x for x in r['options'] if (r['truth'][x] < r['truth'][BANK]).all()] or [BANK],
                             key=lambda x: r['truth'][x][0] if x != BANK else np.inf)
    res['orakel_nur_dominanz'] = dict(zip(('dT', 'dD', 'eingriffe'), evaluate(best_dom)))
    # 2. Wechselkurs λ (Tage je Abweichung)
    lam_rows = []
    for lam in [0, 1, 2, 3, 5, 8, 12, 20, 50, 1e6]:
        oracle = lambda r: min(r['options']+[BANK], key=lambda x: r['truth'][x][0]+lam*r['truth'][x][1])
        model = lambda r: min(r['options']+[BANK], key=lambda x: r['model'][x][0]+lam*r['model'][x][1])
        a, b = evaluate(oracle), evaluate(model)
        lam_rows.append({'lambda_tage_je_abw': lam, 'orakel_dT': a[0], 'orakel_dD': a[1], 'modell_dT': b[0], 'modell_dD': b[1], 'modell_eingriffe': b[2]})
    lam = pd.DataFrame(lam_rows)
    # 3. Dominanzregel mit dem Modell
    def model_dom(k):
        def pick(r):
            c = [x for x in r['options'] if r['model'][BANK][0]-r['model'][x][0] > k*r['se'][x][0]
                 and r['model'][BANK][1]-r['model'][x][1] > k*r['se'][x][1]]
            return min(c, key=lambda x: r['model'][x][0]) if c else BANK
        return pick
    res['modell_dominanz_ohne_rauschtest'] = dict(zip(('dT', 'dD', 'eingriffe'), evaluate(model_dom(0))))
    res['modell_dominanz_2se'] = dict(zip(('dT', 'dD', 'eingriffe'), evaluate(model_dom(2))))
    res['modell_dominanz_1se'] = dict(zip(('dT', 'dD', 'eingriffe'), evaluate(model_dom(1))))
    (OUT/'beides_besser.json').write_text(json.dumps({**res, 'wechselkurs': lam.to_dict('records')}, indent=1, ensure_ascii=False, default=float))
    text = ['# Zeit und Conformance gleichzeitig? (v5, 828 Entscheidungen, RCT-Gruppenwahrheit, je Entscheidung gegen Bank)', '',
            '```', json.dumps(res, indent=1, ensure_ascii=False, default=float), '```', '', '## Wechselkurs λ: minimiere T + λ·D', '```',
            lam.round(3).to_string(index=False), '```']
    (OUT/'beides_besser.md').write_text('\n'.join(text)+'\n')
    print('\n'.join(text))


if __name__ == '__main__':
    main()
