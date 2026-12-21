"""CV/ERM-Lauf Laurens-1TF1 ep15 (cv_online_200_tf1ep15_20261208): jede Online-Entscheidung gegen die RCT-Wahrheit ihrer
Effektgruppe (2026-12-08, Nutzer: „wo war das Problem beim Simulator mit Effekten und TF 1?“).

Wahrheit: Gruppenmittel je (Punkt, Gruppe, Option) aus den unberührten v5-RCT-Testfällen (truth.pkl der Effekt-Diagnose
ep15; erste Entscheidung je Fall, Option zufällig, später zufällig weiter): Abweichungen des ganzen Falls und Restzeit.
Gruppen wie evaluate_v5_checkpoint.context. Modell: vorhergesagte Mittel je Option aus dem Audit (decisions.json).
Je Punkt × Gruppe: Modus, wahre beste Option (D, T), ob das Modell die D-/T-Reihenfolge trifft, gewählte Option gegen
wahre bessere Option. Ausgabe online_gegen_wahrheit.csv/.md.
"""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_online_200_tf1ep15_20261208'
TRUTH = ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep15_20261205/truth.pkl'
DAY = 86400.0


def main():
    spec = importlib.util.spec_from_file_location('ev', ROOT/'prescriptive/scripts/evaluate_v5_checkpoint.py')
    import sys
    sys.argv = ['x']
    ev = importlib.util.module_from_spec(spec);spec.loader.exec_module(ev)
    truth = pd.read_pickle(TRUTH)
    t = truth.groupby(['point', 'group', 'observed']).agg(n=('case', 'size'), D=('abweichungen', 'mean'), T=('rest_tage', 'mean'),
                                                          D_sd=('abweichungen', 'std'), T_sd=('rest_tage', 'std')).reset_index()
    events = pd.read_pickle(RUN/'online/events.pkl')
    events['t'] = pd.to_datetime(events['time:timestamp']).map(lambda x: x.timestamp())
    first = {c: p.sort_values('t').iloc[0] for c, p in events.groupby('case:concept:name')}
    rows = []
    for d in json.loads((RUN/'online/audit/decisions.json').read_text()):
        if 'summaries' not in d:continue
        f = first[d['case']]
        age = (d['time']-f['t'])/DAY
        group = ev.context(d['point'], f, age)
        tg = t[(t.point == d['point']) & (t.group == group)].set_index('observed')
        opts = [o for o in d['options'] if o in tg.index]
        if len(opts) < 2:continue
        S = d['summaries']
        best_D_true = tg.loc[opts, 'D'].idxmin();best_T_true = tg.loc[opts, 'T'].idxmin()
        best_D_model = min(opts, key=lambda o: S[o]['D']['mean']);best_T_model = min(opts, key=lambda o: S[o]['T']['mean'])
        applied = d['selected']
        rows.append({'point': d['point'], 'group': group, 'mode': d['optimization'], 'reason': d['reason'], 'applied': applied,
                     'n_opts': len(opts), 'best_D_true': best_D_true, 'best_T_true': best_T_true,
                     'model_D_right': best_D_model == best_D_true, 'model_T_right': best_T_model == best_T_true,
                     'applied_is_best_D': applied == best_D_true if applied else None,
                     'applied_is_best_T': applied == best_T_true if applied else None,
                     'true_D_spread': float(tg.loc[opts, 'D'].max()-tg.loc[opts, 'D'].min()),
                     'model_D_spread': float(max(S[o]['D']['mean'] for o in opts)-min(S[o]['D']['mean'] for o in opts)),
                     'true_T_spread': float(tg.loc[opts, 'T'].max()-tg.loc[opts, 'T'].min()),
                     'model_T_spread': float(max(S[o]['T']['mean'] for o in opts)-min(S[o]['T']['mean'] for o in opts)),
                     'model_D_bank': S['__bank__']['D']['mean'], 'model_V_D_min': min(S[o]['V_D'] for o in opts)})
    r = pd.DataFrame(rows)
    r.to_csv(OUT/'online_gegen_wahrheit_entscheidungen.csv', index=False)
    agg = r.groupby(['point', 'group']).agg(
        n=('mode', 'size'), konformanzmodus=('mode', lambda x: round(float((x == 'conformance').mean()), 2)),
        wahr_bestes_D=('best_D_true', 'first'), wahr_bestes_T=('best_T_true', 'first'),
        modell_D_richtig=('model_D_right', 'mean'), modell_T_richtig=('model_T_right', 'mean'),
        eingriffe=('applied', lambda x: int(x.notna().sum())),
        gewaehlt_bestes_D=('applied_is_best_D', lambda x: float(pd.Series([v for v in x if v is not None], dtype=float).mean())),
        wahr_D_spanne=('true_D_spread', 'mean'), modell_D_spanne=('model_D_spread', 'mean'),
        wahr_T_spanne=('true_T_spread', 'mean'), modell_T_spanne=('model_T_spread', 'mean')).round(2).reset_index()
    agg.to_csv(OUT/'online_gegen_wahrheit.csv', index=False)
    conf = r[(r['mode'] == 'conformance') & r.applied.notna()]
    timem = r[(r['mode'] == 'time') & r.applied.notna()]
    head = {'entscheidungen': len(r), 'modell_D_reihenfolge_richtig': float(r.model_D_right.mean()),
            'modell_T_reihenfolge_richtig': float(r.model_T_right.mean()),
            'konformanzmodus_eingriffe': len(conf), 'davon_wahr_beste_D_option': float(conf.applied_is_best_D.astype(float).mean()),
            'zeitmodus_eingriffe': len(timem), 'davon_wahr_schnellste_option': float(timem.applied_is_best_T.astype(float).mean()),
            'mittlere_wahre_D_spanne': float(r.true_D_spread.mean()), 'mittlere_modell_D_spanne': float(r.model_D_spread.mean()),
            'mittlere_wahre_T_spanne': float(r.true_T_spread.mean()), 'mittlere_modell_T_spanne': float(r.model_T_spread.mean())}
    (OUT/'online_gegen_wahrheit.json').write_text(json.dumps({'kopf': head, 'je_gruppe': agg.to_dict('records'),
        'wahrheit': t.round(3).to_dict('records')}, indent=1, ensure_ascii=False, default=float))
    text = ['# Laurens-1TF1 ep15 online: Entscheidungen gegen RCT-Wahrheit je Effektgruppe', '', '```', json.dumps(head, indent=1, ensure_ascii=False), '```',
            '', '```', agg.to_string(index=False), '```', '', '## Wahrheit (RCT-Testfälle, erste Entscheidung)', '```',
            t.round(2).to_string(index=False), '```']
    (OUT/'online_gegen_wahrheit.md').write_text('\n'.join(text)+'\n')
    print('\n'.join(text))


if __name__ == '__main__':
    main()
