"""Auswertung CV/ERM-Policy mit ZZ-TF1 ep25 (12 Seeds, Aufbau F) gegen die Arme aus Aufbau F (2026-12-08).

Je Seed: Durchlaufzeit, Angebote je Fall (O_Created) und Abweichungen (Alignment gegen BPIC17_ToBe_angepasst.bpmn, wie
evaluation.case_metrics) für Bank, CV/ERM, Regel, ZZ-TF1 fest100, tlsvk fest300, olsvcf fest300; gepaarte Differenzen über
Seeds (CV minus Arm, SE über 12 Seeds). Bank-Reproduktion je Seed geprüft. Wahlen der CV-Policy je Punkt (choices.pkl des
Policy-Arms, inkl. Bankwahlen) gegen die Regeloption. Ausgabe auswertung.json/.md.
Aufruf: process-simulation-engine/.venv/bin/python <dieses Skript>
"""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_zztf1_ep25_12seeds_20261208'
F = ROOT/'prescriptive/scripts/results_100k/modellvergleich_20261116/f_zwoelf_auswertung_je_seed.csv'
PM = str(ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
ARMS = ['regel', 'zztf1_fest100', 'tlsvk_fest300', 'olsvcf_fest300']
RULE = {'annehmen_bei_konzept': 'A_Accepted', 'annehmen_nach_vervollstaendigung': 'A_Accepted',
        'angebot_nachlegen': 'O_Sent (mail and online)', 'handle_leads': 'W_Handle leads|withdraw'}
sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]


def deviations(path):
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from prescriptive.policies.konformanz_policy import abweichungen, projektion_events
    events = pd.read_pickle(path)
    out = {}
    for case, part in events.groupby('case:concept:name', sort=True):
        out[str(case).rsplit('/', 1)[-1]] = abweichungen(projektion_events(part.to_dict('records')), PM)
    return str(path), out


def metrics(events):
    cases = events['case:concept:name'].astype(str).str.rsplit('/', n=1).str[-1]
    t = pd.to_datetime(events['time:timestamp'])
    g = t.groupby(cases)
    return {'cycle': ((g.max()-g.min()).dt.total_seconds()/86400), 'offers': (events['concept:name'] == 'O_Created').groupby(cases).sum()}


def main():
    f = pd.read_csv(F)
    sources = {(r.arm, r.seed): ROOT/r.quelle for r in f.itertuples() if r.arm in ['bank']+ARMS}
    for s in range(12):
        sources[('cv', s)] = RUN/f'seed{s}/online'
        sources[('bank_neu', s)] = RUN/f'seed{s}/bank'
    paths = {key: folder/'events.pkl' for key, folder in sources.items()}
    with ProcessPoolExecutor(16) as pool:
        dev = dict(pool.map(deviations, [str(p) for p in paths.values()]))
    rows = []
    for (arm, seed), path in paths.items():
        m = metrics(pd.read_pickle(path))
        d = pd.Series(dev[str(path)])
        if len(m['cycle']) != 200 or len(d) != 200:raise ValueError(f'{arm} {seed}: nicht 200 Fälle')
        rows.append({'arm': arm, 'seed': seed, 'dlz': m['cycle'].mean(), 'angebote': m['offers'].mean(),
                     'abweichungen': d.mean(), 'konform_pct': 100*(d == 0).mean()})
    per = pd.DataFrame(rows).sort_values(['arm', 'seed'])
    per.to_csv(OUT/'je_seed.csv', index=False)
    wide = per.pivot(index='seed', columns='arm')
    bank_diff = float((wide['dlz']['bank']-wide['dlz']['bank_neu']).abs().max())
    se = lambda x: float(np.std(x, ddof=1)/np.sqrt(len(x)))
    result = {'bank_reproduziert_max_abs_diff_tage': bank_diff, 'arme': {}, 'cv_minus_arm': {}}
    for arm in ['bank', 'cv']+ARMS:
        result['arme'][arm] = {k: float(wide[k][arm].mean()) for k in ('dlz', 'angebote', 'abweichungen', 'konform_pct')}
        result['arme'][arm]['gewinn_gegen_bank'] = float((wide['dlz']['bank']-wide['dlz'][arm]).mean())
        result['arme'][arm]['gewinn_se'] = se(wide['dlz']['bank']-wide['dlz'][arm]) if arm != 'bank' else 0.0
    for arm in ARMS:
        result['cv_minus_arm'][arm] = {
            'cv_schneller_tage': float((wide['dlz'][arm]-wide['dlz']['cv']).mean()), 'se': se(wide['dlz'][arm]-wide['dlz']['cv']),
            'abweichungen_mehr': float((wide['abweichungen']['cv']-wide['abweichungen'][arm]).mean()),
            'abweichungen_se': se(wide['abweichungen']['cv']-wide['abweichungen'][arm]),
            'konform_pp': float((wide['konform_pct']['cv']-wide['konform_pct'][arm]).mean())}
    # Wahlen der CV-Policy (alle Kontrollflussbesuche der bewerteten Fälle, angewandte Wahl inkl. Bank)
    choices = pd.concat([pd.read_pickle(RUN/f'seed{s}/online/choices.pkl').assign(seed=s) for s in range(12)])
    choices = choices[choices.kind == 'control_flow']
    decisions = []
    for s in range(12):
        for d in json.loads((RUN/f'seed{s}/online/audit/decisions.json').read_text()):
            decisions.append({'seed': s, 'point': d['point'], 'reason': d['reason'], 'selected': d.get('selected'),
                              'mode': d.get('optimization'), 'visit': d.get('visit'),
                              'spread_T': (max(d['summaries'][o]['V_T'] for o in d['options'])-min(d['summaries'][o]['V_T'] for o in d['options']))
                              if 'summaries' in d else None,
                              'gain_V_T': d.get('gain_V_T')})
    dec = pd.DataFrame(decisions)
    result['entscheidungen_je_punkt'] = dec.groupby('point').agg(n=('reason', 'size'),
        eingriffe=('selected', lambda x: int(x.notna().sum())), bank_best=('reason', lambda x: int((x == 'bank_best').sum())),
        abstention=('reason', lambda x: int((x == 'abstention').sum())), median_spread_V_T=('spread_T', 'median'),
        median_gain_V_T=('gain_V_T', 'median')).round(3).reset_index().to_dict('records')
    result['gewaehlte_optionen'] = dec[dec.selected.notna()].groupby(['point', 'selected']).size().rename('n').reset_index().to_dict('records')
    first = choices.sort_values('time').groupby(['seed', 'case', 'point']).head(1)
    result['regeloption_anteil_erster_besuch'] = {p: float((g.choice == RULE[p]).mean()) for p, g in first.groupby('point') if p in RULE}
    result['regeloption_anteil_alle_besuche'] = {p: float((g.choice == RULE[p]).mean()) for p, g in choices.groupby('point') if p in RULE}
    result['besuche_je_punkt'] = choices.groupby('point').size().to_dict()
    (OUT/'auswertung.json').write_text(json.dumps(result, indent=1, ensure_ascii=False, default=float))
    lines = ['# CV/ERM-Policy mit ZZ-TF1 ep25 gegen Aufbau F (12 Seeds × 200 Fälle)', '',
             f"Bank reproduziert (max. Abweichung je Seed): {bank_diff:.2e} Tage", '',
             '| Arm | DLZ (d) | Gewinn gg. Bank | Angebote/Fall | Abweichungen | konform % |', '|---|---|---|---|---|---|']
    for arm, v in result['arme'].items():
        lines.append(f"| {arm} | {v['dlz']:.2f} | {v['gewinn_gegen_bank']:+.2f} ± {v['gewinn_se']:.2f} | {v['angebote']:.2f} | {v['abweichungen']:.2f} | {v['konform_pct']:.1f} |")
    lines += ['', '| CV gegen | CV schneller (d) | Abweichungen CV mehr | konform (pp) |', '|---|---|---|---|']
    for arm, v in result['cv_minus_arm'].items():
        lines.append(f"| {arm} | {v['cv_schneller_tage']:+.2f} ± {v['se']:.2f} | {v['abweichungen_mehr']:+.3f} ± {v['abweichungen_se']:.3f} | {v['konform_pp']:+.1f} |")
    lines += ['', '## Entscheidungen je Punkt', '```', pd.DataFrame(result['entscheidungen_je_punkt']).to_string(index=False), '```',
              '## Gewählte Optionen (Eingriffe)', '```', pd.DataFrame(result['gewaehlte_optionen']).to_string(index=False), '```',
              '## Anteil Regeloption (angewandte Wahl inkl. Bank)', '```',
              json.dumps({'erster Besuch': result['regeloption_anteil_erster_besuch'], 'alle Besuche': result['regeloption_anteil_alle_besuche'],
                          'Besuche': result['besuche_je_punkt']}, indent=1, ensure_ascii=False), '```']
    (OUT/'auswertung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
