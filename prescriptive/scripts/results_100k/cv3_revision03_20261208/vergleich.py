"""Revision 03 (2026-12-08): Vergleich der Online-Läufe je Perzentil der kritischen Entscheidungen (P50 … P95) mit Bank, fester
Regel und Revision 02, alles gegen das Bank-Soll-Modell BPIC17_ToBe_bank.bpmn bewertet.

Referenzen: Bank und Konformität der Altarme aus prozessmodell_bank_20261208/bewertung_arme.csv (V3, je Seed gepaart);
Zeitvorteil der festen Regel aus modellvergleich_20261116/f_zwoelf_auswertung.md (+2,630 ± 0,369 d), Revision 02 aus
cv2_olsv_12seeds_20261208/summary_all.json. Läufe: results/cv3_p{P}_12seeds_20261208 (auch unvollständige, mit Seedzahl).
Ausgaben: vergleich.md, vergleich.csv, vergleich_punkte.csv, abwaegung.png.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RES = ROOT/'prescriptive/policies/uncertainty_policy/results'
ARME = ROOT/'prescriptive/scripts/results_100k/prozessmodell_bank_20261208/bewertung_arme.csv'
PERCENTILES = (50, 70, 80, 90, 95)
RULE_GAIN, RULE_GAIN_SE = 2.630, 0.369


def run_folder(p):
    return RES/f'cv3_p{p}_12seeds_20261208'


def references():
    arme = pd.read_csv(ARME)
    v3 = arme[arme.Variante == 'V3'].set_index('Arm')
    cv2 = json.loads((RES/'cv2_olsv_12seeds_20261208/summary_all.json').read_text())
    bank = float(v3.loc['Bank', 'konform'])
    return [{'arm': 'Bank', 'gain': 0., 'gain_se': 0., 'conformant': bank, 'd_conf': 0., 'd_conf_se': 0., 'd_dev': 0., 'd_dev_se': 0.},
            {'arm': 'feste Regel', 'gain': RULE_GAIN, 'gain_se': RULE_GAIN_SE, 'conformant': float(v3.loc['feste Regel', 'konform']),
             'd_conf': float(v3.loc['feste Regel', 'dk']), 'd_conf_se': float(v3.loc['feste Regel', 'dk_se']),
             'd_dev': float(v3.loc['feste Regel', 'dD']), 'd_dev_se': float(v3.loc['feste Regel', 'dD_se'])},
            {'arm': 'Revision 02', 'gain': cv2['mean_gain_days'], 'gain_se': cv2['se_between_seeds_days'],
             'conformant': float(v3.loc['cv2 (Revision 02)', 'konform']), 'd_conf': float(v3.loc['cv2 (Revision 02)', 'dk']),
             'd_conf_se': float(v3.loc['cv2 (Revision 02)', 'dk_se']), 'd_dev': float(v3.loc['cv2 (Revision 02)', 'dD']),
             'd_dev_se': float(v3.loc['cv2 (Revision 02)', 'dD_se'])}]


def runs():
    rows, points = [], []
    for p in PERCENTILES:
        folder = run_folder(p)
        if not (folder/'summary_all.json').exists():continue
        s = json.loads((folder/'summary_all.json').read_text())
        status = json.loads((folder/'status.json').read_text())['status'] if (folder/'status.json').exists() else '?'
        r = s['rates']
        rows.append({'arm': f'Revision 03 · P{p}', 'percentile': p, 'seeds': len(s['seeds']), 'status': status,
                     'gain': s['mean_gain_days'], 'gain_se': s['se_between_seeds_days'], 'conformant': s['policy_conformant_pct'],
                     'bank_conformant_same_seeds': s['bank_conformant_pct'], 'd_conf': s['conformant_change_pp'],
                     'd_conf_se': s['se_between_seeds_conformant_pp'], 'd_dev': s['mean_deviation_change'],
                     'd_dev_se': s['se_between_seeds_deviations'], 'mode_D': r['mode_D_rate'], 'overrides': r['override_rate'],
                     'against_prediction': r['intervention_rate'], 'enforce_agree': r['enforce_agree_rate'],
                     'abstention': r['abstention_rate'], 'tie': r['tie_rate'], 'changed_simulator_choice': r['changed_simulator_choice_rate'],
                     'bank_prediction_error': r['bank_prediction_error_rate'], 'decisions': r['decisions']})
        records = []
        for seed in s['seeds']:
            records += json.loads((folder/f'seed{seed}/online/audit/decisions.json').read_text())
        frame = pd.DataFrame([{k: rec.get(k) for k in ('point', 'reason', 'mode', 'decision', 'executed', 'bank_drawn', 'bank_predicted',
                                                         'risk_R', 'q_crit', 'options')} for rec in records])
        for point, g in frame.groupby('point'):
            options = sorted({o for opts in g.options for o in opts})
            row = {'percentile': p, 'point': point, 'decisions': len(g), 'mode_D': float((g['mode'] == 'D').mean()),
                   'policy_decides': float((g.decision == 'OVERRIDE').mean()), 'abstention': float((g.reason == 'epistemic_abstention').mean()),
                   'tie': float((g.reason == 'tie').mean()), 'mean_R': float(g.risk_R.dropna().mean()) if g.risk_R.notna().any() else None}
            for o in options:
                row[f'exec|{o}'] = float((g.executed == o).mean())
                row[f'bank|{o}'] = float((g.bank_drawn == o).mean())
            points.append(row)
    return pd.DataFrame(rows), pd.DataFrame(points)


def figure(table, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ink, muted, grid = '#1f1f1f', '#5c5c5c', '#e3e3e3'
    blue, orange, gray = '#0072B2', '#D55E00', '#7a7a7a'      # Okabe-Ito (farbsehschwächen-tauglich)
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200)
    ref = table[~table.arm.str.startswith('Revision 03')]
    new = table[table.arm.str.startswith('Revision 03')].sort_values('percentile')
    ax.errorbar(ref.gain, ref.conformant, xerr=ref.gain_se, yerr=ref.d_conf_se, fmt='o', ms=7, color=gray, ecolor=gray, elinewidth=1,
                capsize=0, mec='white', mew=1.5, label='Referenzarme', zorder=3)
    for r in ref.itertuples():
        ax.annotate(r.arm, (r.gain, r.conformant), xytext=(8, 6), textcoords='offset points', fontsize=8.5, color=ink)
    if len(new):
        ax.plot(new.gain, new.conformant, color=blue, lw=2, zorder=2)
        ax.errorbar(new.gain, new.conformant, xerr=new.gain_se, yerr=new.d_conf_se, fmt='o', ms=7, color=blue, ecolor=blue, elinewidth=1,
                    capsize=0, mec='white', mew=1.5, label='Revision 03 (kritisch ab Pxx)', zorder=4)
        for r in new.itertuples():
            ax.annotate(f'P{r.percentile}' + ('' if r.seeds == 12 else f' ({r.seeds} Seeds)'), (r.gain, r.conformant), xytext=(8, -12),
                        textcoords='offset points', fontsize=8.5, color=ink)
    ax.set_xlabel('Zeitvorteil gegen Bank (Tage, + = schneller)', color=ink)
    ax.set_ylabel('konforme Fälle (%), Bank-Soll-Modell', color=ink)
    ax.grid(color=grid, lw=.8);ax.set_axisbelow(True)
    for side in ('top', 'right'):ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):ax.spines[side].set_color(muted)
    ax.tick_params(colors=muted)
    ax.legend(frameon=False, fontsize=8.5, loc='lower left')
    ax.set_title('Durchlaufzeit gegen Konformität · 12 Seeds × 200 Fälle (Fehlerbalken: SE zwischen Seeds)', fontsize=9.5, color=ink, loc='left')
    fig.tight_layout();fig.savefig(path);plt.close(fig)


def main():
    table, points = runs()
    table = pd.concat([pd.DataFrame(references()), table], ignore_index=True)
    table.to_csv(HERE/'vergleich.csv', index=False)
    points.to_csv(HERE/'vergleich_punkte.csv', index=False)
    fmt = lambda v, se, d=2: '–' if v is None or (isinstance(v, float) and np.isnan(v)) else (
        f'{v:+.{d}f}' + ('' if se is None or (isinstance(se, float) and np.isnan(se)) else f' ± {se:.{d}f}'))
    pct = lambda v: '–' if v is None or (isinstance(v, float) and np.isnan(v)) else f'{100*v:.1f} %'
    lines = ['# Revision 03 · Vergleich der Perzentile (Bank-Soll-Modell, 12 Seeds × 200 Fälle, gepaart gegen Bank)', '',
             '| Arm | Seeds | Zeitvorteil (d) | konform | Δ konform (pp) | Δ Abweichungen je Fall |', '|---|---|---|---|---|---|']
    for r in table.itertuples():
        seeds = '12' if pd.isna(getattr(r, 'seeds', np.nan)) else f'{int(r.seeds)}'
        lines.append(f'| {r.arm} | {seeds} | {fmt(r.gain, r.gain_se)} | {r.conformant:.1f} % | {fmt(r.d_conf, r.d_conf_se, 1)} | '
                     f'{fmt(r.d_dev, r.d_dev_se, 3)} |')
    new = table[table.arm.str.startswith('Revision 03')]
    if len(new):
        lines += ['', '## Entscheidungen (Anteile an den bewerteten Entscheidungen)', '',
                  '| Lauf | Entsch. | D-Modus | Policy setzt durch | davon gegen Prognose | gleich Prognose | Enthaltung | Gleichstand | '
                  'Simulatorwahl geändert | Bankprognose falsch |', '|---|---|---|---|---|---|---|---|---|---|']
        for r in new.itertuples():
            lines.append(f'| P{r.percentile} | {int(r.decisions)} | {pct(r.mode_D)} | {pct(r.overrides)} | {pct(r.against_prediction)} | '
                         f'{pct(r.enforce_agree)} | {pct(r.abstention)} | {pct(r.tie)} | {pct(r.changed_simulator_choice)} | '
                         f'{pct(r.bank_prediction_error)} |')
        lines += ['', '## Je Punkt: ausgeführte Option (in Klammern: gezogene Bankwahl an derselben Entscheidung)', '']
        for p, g in points.groupby('percentile'):
            lines += [f'### P{p}', '', '| Punkt | Entsch. | D-Modus | Policy setzt durch | mittl. R | Optionen ausgeführt (Bank) |', '|---|---|---|---|---|---|']
            for _, row in g.iterrows():      # iterrows statt itertuples: Spaltennamen mit '|' sind keine Bezeichner (KeyError 12-09 03:19)
                opts = [c.split('|', 1)[1] for c in g.columns if c.startswith('exec|') and not pd.isna(row[c])]
                mean_r = '–' if row['mean_R'] is None or pd.isna(row['mean_R']) else f"{row['mean_R']:.2f}"
                lines.append(f"| {row['point']} | {row['decisions']} | {pct(row['mode_D'])} | {pct(row['policy_decides'])} | {mean_r} | " +
                             ', '.join(f"{o}: {pct(row['exec|'+o])} ({pct(row['bank|'+o])})" for o in opts) + ' |')
            lines.append('')
    lines += ['Referenzen: Bank/feste Regel/Revision 02 je Seed gepaart gegen dieselbe Bank (bewertung_arme.csv); Zeitvorteil der Regel aus '
              'f_zwoelf_auswertung.md. Bank in den Revision-03-Läufen: dieselben 12 Seeds (cv_olsv), mit dem neuen Modell bewertet.']
    (HERE/'vergleich.md').write_text('\n'.join(lines)+'\n')
    figure(table, HERE/'abwaegung.png')
    print('\n'.join(lines))


if __name__ == '__main__':main()
