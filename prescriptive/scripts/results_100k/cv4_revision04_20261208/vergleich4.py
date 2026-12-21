"""Revision 04 (2026-12-08 spätabends): Vergleich des Online-Laufs mit Bank, fester Regel, Revision 02 und (falls fertig)
Revision 03, alles gegen das Bank-Soll-Modell BPIC17_ToBe_bank.bpmn bewertet, 12 Seeds × 200 Fälle, je Seed gepaart gegen Bank.
Seit 2026-12-09 nachts (Nutzerwunsch „was ist wirklich das Verbesserungspotenzial“) zusätzlich: feste Regeln ohne Fast Track
(potenzial_20261209/regeln.csv) und die reine Conformance-Policy (results/cvd_12seeds_20261209), Revision 04 mit NB P80/P70.

Referenzen wie cv3_revision03_20261208/vergleich.py (bewertung_arme.csv V3; Zeitvorteil der Regel +2,630 ± 0,369 d).
Läufe: results/cv4_c{P}_12seeds_20261208 (P = Perzentil der Nebenbedingung, Spezifikation 90), results/cv3_p{P}_12seeds_20261208,
results/cvd_12seeds_20261209, results/cvt_12seeds_20261209 (reine Zeit-Policy = Revision 04 „immer nach Durchlaufzeit“,
2026-12-09 vormittags).
Ausgaben: vergleich4.md, vergleich4.csv, vergleich4_punkte.csv, abwaegung4.png.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RES = ROOT/'prescriptive/policies/uncertainty_policy/results'
ARME = ROOT/'prescriptive/scripts/results_100k/prozessmodell_bank_20261208/bewertung_arme.csv'
REGELN = ROOT/'prescriptive/scripts/results_100k/potenzial_20261209/regeln.csv'
CVD = RES/'cvd_12seeds_20261209'
CVT = RES/'cvt_12seeds_20261209'
PERCENTILES = (50, 70, 80, 90, 95)
RULE_GAIN, RULE_GAIN_SE = 2.630, 0.369
# Seit 2026-12-09 02:45 (Nutzer: „mittlere Abweichungszahl statt Conformance“) ist die Hauptkennzahl die mittlere Zahl der Abweichungen
# je Fall (Alignment gegen das Bank-Soll-Modell), passend zum Ziel der Policies (V_D = E[D] bzw. ERM); Anteil konformer Fälle (D = 0)
# bleibt Nebenkennzahl. Feste Regeln „mit Sperre“: an annehmen_nach_vervollstaendigung nie ein zweites A_Accepted (Simulatorartefakt).
SHORT = {'regel_ohne_ft': 'Regel ohne Fast Track', 'senden_ohne_ft': 'senden + kein Fast Track, sonst Bank',
         'ohne_ft_leads_start': 'Regel ohne Fast Track, Leads bearbeiten',
         'regel_g': 'feste Regel, mit Sperre', 'regel_ohne_ft_g': 'Regel ohne Fast Track, mit Sperre',
         'ohne_ft_leads_start_g': 'Regel ohne Fast Track, Leads bearbeiten, mit Sperre'}
LABEL = {'Bank': 'Bank', 'feste Regel': 'feste Regel', 'Revision 02': 'Rev 02', 'regel_ohne_ft': 'ohne FT', 'senden_ohne_ft': 'senden + ohne FT',
         'ohne_ft_leads_start': 'ohne FT, Leads start', 'regel_g': 'feste Regel (Sperre)', 'regel_ohne_ft_g': 'ohne FT (Sperre)',
         'ohne_ft_leads_start_g': 'ohne FT, Leads start (Sperre)', 'reine Conformance-Policy': 'reine Conformance', 'reine Zeit-Policy': 'reine Zeit'}


def references():
    v3 = pd.read_csv(ARME)
    v3 = v3[v3.Variante == 'V3'].set_index('Arm')
    bank_d = float(v3.loc['Bank', 'D'])
    cv2 = json.loads((RES/'cv2_olsv_12seeds_20261208/summary_all.json').read_text())
    pick = lambda arm: {'conformant': float(v3.loc[arm, 'konform']), 'd_conf': float(v3.loc[arm, 'dk']), 'd_conf_se': float(v3.loc[arm, 'dk_se']),
                        'dev': float(v3.loc[arm, 'D']), 'dev_bank': bank_d, 'd_dev': float(v3.loc[arm, 'dD']), 'd_dev_se': float(v3.loc[arm, 'dD_se'])}
    rows = [{'arm': 'Bank', 'label': 'Bank', 'family': 'Referenz', 'gain': 0., 'gain_se': 0., 'conformant': float(v3.loc['Bank', 'konform']),
             'd_conf': 0., 'd_conf_se': 0., 'dev': bank_d, 'dev_bank': bank_d, 'd_dev': 0., 'd_dev_se': 0.},
            {'arm': 'feste Regel', 'label': 'feste Regel', 'family': 'Referenz', 'gain': RULE_GAIN, 'gain_se': RULE_GAIN_SE, **pick('feste Regel')},
            {'arm': 'Revision 02', 'label': 'Rev 02', 'family': 'Referenz', 'gain': cv2['mean_gain_days'], 'gain_se': cv2['se_between_seeds_days'],
             **pick('cv2 (Revision 02)')}]
    if REGELN.exists():                                             # feste Regeln aus potenzial_20261209/regeln.py (gleiche Bank, gleiche Seeds)
        for r in pd.read_csv(REGELN).itertuples():
            if r.arm not in SHORT:continue
            family = 'Feste Regel, Sperre' if r.arm.endswith('_g') else 'Feste Regel (Potenzial)'
            rows.append({'arm': SHORT[r.arm], 'label': LABEL[r.arm], 'family': family, 'seeds': r.seeds, 'gain': r.gain, 'gain_se': r.gain_se,
                         'conformant': r.conformant, 'd_conf': r.d_conf, 'd_conf_se': r.d_conf_se, 'dev': bank_d + r.d_dev, 'dev_bank': bank_d,
                         'd_dev': r.d_dev, 'd_dev_se': r.d_dev_se})
    return rows


def deviations(folder, seeds):
    """Mittlere Abweichungen je Fall (Policy, Bank) über die fertigen Seeds aus paired_cases.csv (gleich viele Fälle je Seed)."""
    cols = ['conformance_deviations_policy', 'conformance_deviations_bank']
    f = pd.concat([pd.read_csv(folder/f'seed{s}/paired_cases.csv', usecols=cols) for s in seeds])
    return float(f[cols[0]].mean()), float(f[cols[1]].mean())


def summary_row(folder, arm, family, percentile, label=None):
    s = json.loads((folder/'summary_all.json').read_text())
    status = json.loads((folder/'status.json').read_text())['status'] if (folder/'status.json').exists() else '?'
    dev, dev_bank = deviations(folder, s['seeds'])
    return s, {'arm': arm, 'label': label or arm.split(' · ', 1)[-1], 'family': family, 'percentile': percentile, 'seeds': len(s['seeds']),
               'status': status, 'gain': s['mean_gain_days'], 'gain_se': s['se_between_seeds_days'], 'conformant': s['policy_conformant_pct'],
               'd_conf': s['conformant_change_pp'], 'd_conf_se': s['se_between_seeds_conformant_pp'], 'dev': dev, 'dev_bank': dev_bank,
               'd_dev': s['mean_deviation_change'], 'd_dev_se': s['se_between_seeds_deviations'], **{f'rate|{k}': v for k, v in s['rates'].items()}}


def audit(folder, seeds):
    records = []
    for seed in seeds:
        records += json.loads((folder/f'seed{seed}/online/audit/decisions.json').read_text())
    return records


def point_rows(folder, s, run_label, percentile):
    frame = pd.DataFrame([{k: rec.get(k) for k in ('point', 'reason', 'policy_mode', 'active_objective', 'constraint_ok', 'decision',
                                                     'executed', 'bank_drawn', 'options', 'best_T', 'best_D')}
                          for rec in audit(folder, s['seeds'])])
    out = []
    for point, g in frame.groupby('point'):
        options = sorted({o for opts in g.options.dropna() for o in opts})
        checked = g[g.constraint_ok.notna()]
        row = {'lauf': run_label, 'percentile': percentile, 'point': point, 'decisions': len(g),
               'policy_decides': float((g.decision == 'OVERRIDE').mean()),
               'constraint_violated': float((checked.constraint_ok == False).mean()) if len(checked) else None,
               'constraint_checked': len(checked), 'active_D': float((g.active_objective == 'D').mean()),
               'active_T': float((g.active_objective == 'T').mean()), 'tie': float((g.reason == 'tie').mean()),
               'changed': float(((g.decision == 'OVERRIDE') & (g.executed != g.bank_drawn)).mean())}
        for m in ('T_with_D_constraint', 'T_only', 'D_only', 'abstain'):row[f'mode|{m}'] = float((g.policy_mode == m).mean())
        for o in options:
            row[f'exec|{o}'] = float((g.executed == o).mean())
            row[f'bank|{o}'] = float((g.bank_drawn == o).mean())
        out.append(row)
    return out


def runs():
    rows, points = [], []
    for p in PERCENTILES:
        folder = RES/f'cv3_p{p}_12seeds_20261208'
        if (folder/'summary_all.json').exists():rows.append(summary_row(folder, f'Revision 03 · P{p}', 'Revision 03', p)[1])
    for p in PERCENTILES:
        folder = RES/f'cv4_c{p}_12seeds_20261208'
        if not (folder/'summary_all.json').exists():continue
        s, row = summary_row(folder, f'Revision 04 · NB P{p}', 'Revision 04', p)
        row['lauf'] = f'NB P{p}'
        rows.append(row)
        points += point_rows(folder, s, f'NB P{p}', p)
    if (CVD/'summary_all.json').exists():
        s, row = summary_row(CVD, 'reine Conformance-Policy', 'Conformance-Policy', np.nan, label='reine Conformance')
        row['lauf'] = 'reine Conformance'
        rows.append(row)
        points += point_rows(CVD, s, 'reine Conformance', np.nan)
    if (CVT/'summary_all.json').exists():
        s, row = summary_row(CVT, 'reine Zeit-Policy', 'Zeit-Policy', np.nan, label='reine Zeit')
        row['lauf'] = 'reine Zeit'
        rows.append(row)
        points += point_rows(CVT, s, 'reine Zeit', np.nan)
    return pd.DataFrame(rows), pd.DataFrame(points)


def figure(table, path, metric='conformant'):
    """metric 'conformant': y = Anteil konformer Fälle; 'deviations': y = Abweichungen je Fall weniger als die Bank (−ΔD, + = besser)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ink, muted, grid = '#1f1f1f', '#5c5c5c', '#e3e3e3'
    colors = {'Referenz': '#7a7a7a', 'Revision 03': '#D55E00', 'Revision 04': '#0072B2',       # Okabe-Ito
              'Feste Regel (Potenzial)': '#009E73', 'Feste Regel, Sperre': '#009E73', 'Conformance-Policy': '#CC79A7', 'Zeit-Policy': '#E69F00'}
    marker = {'Referenz': 'o', 'Revision 03': 'o', 'Revision 04': 'D', 'Feste Regel (Potenzial)': 's', 'Feste Regel, Sperre': 's',
              'Conformance-Policy': '^', 'Zeit-Policy': 'v'}
    legend = {'Referenz': 'Referenzarme', 'Feste Regel (Potenzial)': 'feste Regeln ohne Fast Track',
              'Feste Regel, Sperre': 'feste Regeln, zweites A_Accepted gesperrt', 'Conformance-Policy': 'reine Conformance-Policy',
              'Zeit-Policy': 'reine Zeit-Policy'}
    if metric == 'deviations':
        y, yerr = -table.d_dev, table.d_dev_se
        ylabel = 'Abweichungen je Fall weniger als die Bank (+ = besser)'
        title = ('Durchlaufzeit gegen Abweichungen je Fall · Bank {:.3f} je Fall · 12 Seeds × 200 Fälle (Fehlerbalken: SE zwischen Seeds)'
                 .format(float(table.loc[table.arm == 'Bank', 'dev'].iloc[0])))
    else:
        y, yerr = table.conformant, table.d_conf_se
        ylabel, title = 'konforme Fälle (%), Bank-Soll-Modell', 'Durchlaufzeit gegen Konformität · 12 Seeds × 200 Fälle (Fehlerbalken: SE zwischen Seeds)'
    table = table.assign(plot_y=y.values, plot_yerr=yerr.values)
    fig, ax = plt.subplots(figsize=(8.4, 5.4), dpi=200)
    if metric == 'deviations':
        ax.axhline(0, color=muted, lw=.8, zorder=1);ax.axvline(0, color=muted, lw=.8, zorder=1)
    labels = []
    for family, g in table.groupby('family', sort=False):
        g = g.sort_values('percentile') if family in ('Revision 03', 'Revision 04') else g
        c = colors[family]
        if family in ('Revision 03', 'Revision 04') and len(g) > 1:ax.plot(g.gain, g.plot_y, color=c, lw=1.5, zorder=2)
        hollow = family == 'Feste Regel, Sperre'
        ax.errorbar(g.gain, g.plot_y, xerr=g.gain_se, yerr=g.plot_yerr, fmt=marker[family], ms=7, color=c, ecolor=c, elinewidth=1, capsize=0,
                    mfc='white' if hollow else c, mec=c if hollow else 'white', mew=1.5, label=legend.get(family, family),
                    zorder=4 if family != 'Referenz' else 3)
        for r in g.itertuples():
            text = r.label if isinstance(r.label, str) else r.arm
            seeds = getattr(r, 'seeds', np.nan)
            if family in ('Revision 03', 'Revision 04', 'Conformance-Policy', 'Zeit-Policy') and not pd.isna(seeds) and seeds != 12:text += f' ({int(seeds)} Seeds)'
            labels.append((text, r.gain, r.plot_y))
    ax.set_xlabel('Zeitvorteil gegen Bank (Tage, + = schneller)', color=ink)
    ax.set_ylabel(ylabel, color=ink)
    ax.grid(color=grid, lw=.8);ax.set_axisbelow(True)
    for side in ('top', 'right'):ax.spines[side].set_visible(False)
    for side in ('left', 'bottom'):ax.spines[side].set_color(muted)
    ax.tick_params(colors=muted)
    ax.legend(frameon=False, fontsize=8, loc='lower left')
    ax.set_title(title, fontsize=9, color=ink, loc='left')
    fig.tight_layout()
    place_labels(fig, ax, labels, ink)
    fig.savefig(path);plt.close(fig)


def place_labels(fig, ax, labels, ink):
    """Beschriftungen ohne Überlappung (12-09: „Leads start“ mit/ohne Sperre und „feste Regel“ mit/ohne Sperre lagen aufeinander):
    je Punkt die erste Versatzstelle, deren Textkasten weder andere Beschriftungen, Marker noch die Legende schneidet und in der Achse liegt."""
    from matplotlib.transforms import Bbox
    style = dict(fontsize=8, color=ink, zorder=6, bbox=dict(boxstyle='square,pad=0.08', fc='white', ec='none', alpha=.85))  # über Fehlerbalken lesbar
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    frame = ax.get_window_extent(renderer)
    obstacles = [ax.get_legend().get_window_extent(renderer)] if ax.get_legend() else []
    half = 7*fig.dpi/72/2 + 2                                          # halbe Markergröße (ms 7) in Pixeln plus Rand
    for _, x, y in labels:
        px, py = ax.transData.transform((x, y))
        obstacles.append(Bbox.from_bounds(px-half, py-half, 2*half, 2*half))
    offsets = [(8, 6), (8, -14), (-8, 6), (-8, -14), (8, 18), (8, -26), (-8, 18), (-8, -26), (8, 30), (8, -38), (-8, 30), (-8, -38)]
    for text, x, y in labels:
        own = Bbox.from_bounds(*(ax.transData.transform((x, y)) - half), 2*half, 2*half)
        for k, (dx, dy) in enumerate(offsets):
            ann = ax.annotate(text, (x, y), xytext=(dx, dy), textcoords='offset points', **style,
                              ha='left' if dx > 0 else 'right', va='bottom')
            box = ann.get_window_extent(renderer).expanded(1.04, 1.2)
            clear = (frame.contains(box.x0, box.y0) and frame.contains(box.x1, box.y1)
                     and not any(box.overlaps(o) for o in obstacles if not (o.bounds == own.bounds)))
            if clear or k == len(offsets)-1:
                if not clear:                                           # kein freier Platz: erste Stelle behalten
                    ann.remove()
                    ann = ax.annotate(text, (x, y), xytext=offsets[0], textcoords='offset points', **style, va='bottom')
                    box = ann.get_window_extent(renderer)
                obstacles.append(box)
                if abs(dy) > 14:                                         # weiter weg: dünne Führungslinie zum Punkt
                    ann.remove()
                    ann = ax.annotate(text, (x, y), xytext=(dx, dy), textcoords='offset points', **style,
                                      ha='left' if dx > 0 else 'right', va='bottom',
                                      arrowprops=dict(arrowstyle='-', color='#9a9a9a', lw=.6, shrinkA=0, shrinkB=5))
                break
            ann.remove()


def main():
    table, points = runs()
    table = pd.concat([pd.DataFrame(references()), table], ignore_index=True)
    table.to_csv(HERE/'vergleich4.csv', index=False)
    points.to_csv(HERE/'vergleich4_punkte.csv', index=False)
    nan = lambda v: v is None or (isinstance(v, float) and np.isnan(v))
    fmt = lambda v, se, d=2: '–' if nan(v) else f'{v:+.{d}f}' + ('' if nan(se) else f' ± {se:.{d}f}')
    pct = lambda v: '–' if nan(v) else f'{100*v:.1f} %'
    lines = ['# Revision 04 · Vergleich (Bank-Soll-Modell, 12 Seeds × 200 Fälle, gepaart gegen Bank)', '',
             'Hauptkennzahl: mittlere Zahl der Abweichungen je Fall (Alignment gegen BPIC17_ToBe_bank.bpmn; Δ − = weniger als die Bank), '
             'passend zum Ziel der Policies (V_D). Anteil konformer Fälle (D = 0) als Nebenkennzahl.', '',
             '| Arm | Seeds | Abweichungen je Fall | Δ Abweichungen je Fall | relativ | Zeitvorteil (d) | konform | Δ konform (pp) |',
             '|---|---|---|---|---|---|---|---|']
    for r in table.itertuples():
        seeds = '12' if nan(getattr(r, 'seeds', np.nan)) else f'{int(r.seeds)}'
        rel = '–' if nan(r.dev_bank) or not r.dev_bank else f'{100*r.d_dev/r.dev_bank:+.0f} %'
        lines.append(f'| {r.arm} | {seeds} | {r.dev:.3f} | {fmt(r.d_dev, r.d_dev_se, 3)} | {rel} | {fmt(r.gain, r.gain_se)} | '
                     f'{r.conformant:.1f} % | {fmt(r.d_conf, r.d_conf_se, 1)} |')
    new = table[table.family.isin(['Revision 04', 'Conformance-Policy', 'Zeit-Policy'])]
    if len(new):
        lines += ['', '## PSP-Läufe · Entscheidungen (Anteile an den bewerteten Entscheidungen)', '',
                  '| Lauf | Entsch. | Zeit + NB | nur T | nur D | Enthaltung | NB verletzt (von geprüft) | Conformance aktiv | Zeit aktiv | '
                  'Gleichstand | Simulatorwahl geändert |', '|---|---|---|---|---|---|---|---|---|---|---|']
        for _, r in new.iterrows():
            lines.append(f"| {r['lauf']} | {int(r['rate|decisions'])} | {pct(r['rate|mode_T_with_D_constraint_rate'])} | "
                         f"{pct(r['rate|mode_T_only_rate'])} | {pct(r['rate|mode_D_only_rate'])} | {pct(r['rate|mode_abstain_rate'])} | "
                         f"{pct(r['rate|constraint_violation_rate'])} | {pct(r['rate|active_D_rate'])} | {pct(r['rate|active_T_rate'])} | "
                         f"{pct(r['rate|tie_rate'])} | {pct(r['rate|changed_simulator_choice_rate'])} |")
        lines += ['', '## Je Punkt: ausgeführte Option (in Klammern: gezogene Bankwahl an derselben Entscheidung)', '']
        for run_label, g in points.groupby('lauf', sort=False):
            lines += [f'### {run_label}', '', '| Punkt | Entsch. | Zeit + NB / nur T / nur D / Enth. | NB verletzt | Conformance aktiv | '
                      'Optionen ausgeführt (Bank) |', '|---|---|---|---|---|---|']
            for _, row in g.iterrows():      # iterrows statt itertuples: Spaltennamen mit '|' sind keine Bezeichner (KeyError 12-09)
                opts = [c.split('|', 1)[1] for c in g.columns if c.startswith('exec|') and not pd.isna(row[c])]
                modes = ' / '.join(pct(row[f'mode|{m}']) for m in ('T_with_D_constraint', 'T_only', 'D_only', 'abstain'))
                lines.append(f"| {row['point']} | {int(row['decisions'])} | {modes} | {pct(row['constraint_violated'])} "
                             f"({int(row['constraint_checked'])}) | {pct(row['active_D'])} | " +
                             ', '.join(f"{o}: {pct(row['exec|'+o])} ({pct(row['bank|'+o])})" for o in opts) + ' |')
            lines.append('')
    lines += ['Referenzen: Bank/feste Regel/Revision 02 je Seed gepaart gegen dieselbe Bank (bewertung_arme.csv); Zeitvorteil der Regel aus '
              'f_zwoelf_auswertung.md. Bank in den Läufen von Revision 03/04: dieselben 12 Seeds (cv_olsv), mit dem neuen Modell bewertet. '
              'Feste Regeln ohne Fast Track: potenzial_20261209/regeln.md (Aufbau F, Regel an jedem Besuch, gleiche Bank). „mit Sperre“: '
              'an annehmen_nach_vervollstaendigung nie ein zweites A_Accepted (der Simulator bietet A_Accepted dort auch nach einer Annahme an). '
              'relativ = Δ Abweichungen / Abweichungen der Bank (bei Teilläufen: Bank über dieselben Seeds). '
              'Abbildungen: abwaegung4_abweichungen.png (Hauptkennzahl), abwaegung4.png (Anteil konformer Fälle).']
    (HERE/'vergleich4.md').write_text('\n'.join(lines)+'\n')
    figure(table, HERE/'abwaegung4.png')
    figure(table, HERE/'abwaegung4_abweichungen.png', metric='deviations')
    print('\n'.join(lines))


if __name__ == '__main__':main()
