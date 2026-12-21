"""Revision 04 (2026-12-08 spätabends): Vorschau der Entscheidungsregel auf historischen, ungesehenen Entscheidungen.

Wendet decide_r4 (cv4_policy.py) offline auf die produktiven Ziehungen (10 × 30 je Option, wie im Lauf) der 1.192 Entscheidungen
aus cv3_revision03_20261208/kalibrierung/ziehungen an (echte Prefixe aus dem Testteil des Logs, Bank-Soll-Modell), mit τ_T/τ_D
aus deren kalibrierung.json und q_T/q_D/q_constraint aus referenz.json. Kein Simulatorlauf, nichts wird ausgeführt: zeigt nur,
welche Modi und Optionen die Regel wählen würde. Zusätzlich offline die Nebenbedingung bei P70/P80/P95 statt P90.
Aufruf: process-simulation-engine/.venv/bin/python .../cv4_revision04_20261208/vorschau.py
Ausgaben: vorschau.md, vorschau_entscheidungen.csv.
"""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PREP = ROOT/'prescriptive/scripts/results_100k/cv3_revision03_20261208'
FIELDS = ('T', 'D', 'T_raw', 'truncated', 'capped', 'length')
PERCENTILES = (70, 80, 90, 95)


def main():
    sys.path[:0] = [str(ROOT)]
    from prescriptive.policies.uncertainty_policy.cv4_policy import CV4Config, decide_r4, nearest_rank_from_distribution
    from prescriptive.policies.uncertainty_policy.cv_sampler import OutcomeDraws
    ref, cal = json.loads((PREP/'referenz.json').read_text()), json.loads((PREP/'kalibrierung.json').read_text())
    hist = ref['historical']
    configs = {}
    for perc in PERCENTILES:
        configs[perc] = CV4Config(time_scale_days=ref['time_scale_days'], tau_T=cal['tau_T'], tau_D=cal['tau_D'],
                                  q_T={p: v['q_T'] for p, v in hist.items()}, q_D={p: v['q_D'] for p, v in hist.items()},
                                  q_constraint={p: nearest_rank_from_distribution(v['D_distribution'], perc) for p, v in hist.items()},
                                  constraint_percentile=float(perc))
    assert configs[90].q_constraint == configs[90].q_D
    rows = []
    for meta_path in sorted((PREP/'kalibrierung/ziehungen').glob('*.json')):
        d = json.loads(meta_path.read_text())
        z = np.load(meta_path.with_suffix('.npz'))
        draws = {o: OutcomeDraws(**{f: z[f'prod|{o}|{f}'] for f in FIELDS}) for o in d['options']}
        for perc, config in configs.items():
            r = decide_r4(d['point'], draws, d['options'], config)
            row = {'key': d['key'], 'case': d['case'], 'point': d['point'], 'role': d['role'], 'label': d['label'], 'D_hist': d['D_hist'],
                   'constraint_percentile': perc, 'q_constraint': r['q_constraint'], 'can_T': r['can_T'], 'can_D': r['can_D'],
                   'policy_mode': r['policy_mode'], 'reason': r['reason'], 'active': r['active_objective'], 'best_T': r['best_T'],
                   'best_D': r['best_D'], 'constraint_ok': r['constraint_ok'], 'selected': r['selected']}
            for o in d['options']:
                s = r['summaries'][o]
                row.update({f'V_T|{o}': s['T']['V'], f'V_D|{o}': s['D']['V'], f'mu_D|{o}': s['D']['mean'], f'm_D|{o}': s['D']['method'],
                            f'S_T|{o}': s['T']['S'], f'S_D|{o}': s['D']['S']})
            rows.append(row)
    t = pd.DataFrame(rows)
    t.to_csv(HERE/'vorschau_entscheidungen.csv', index=False)
    pct = lambda x: f'{100*x:.1f} %'
    main_ = t[t.constraint_percentile == 90]
    lines = ['# Revision 04 · Vorschau auf historischen Entscheidungen (offline, keine Ausführung)', '',
             f"{main_.key.nunique()} Entscheidungen (echte Prefixe, je Option 10 × 30 produktive Ziehungen, Bank-Soll-Modell); "
             f"τ_T {cal['tau_T']:.4f}, τ_D {cal['tau_D']:.4f}; q_constraint = historisches P90 der Abweichungen = "
             + ', '.join(f'{p} {v:g}' for p, v in configs[90].q_constraint.items()) + '.', '',
             '## Modi und Gründe je Punkt (Nebenbedingung P90, Spezifikation)', '',
             '| Punkt | n | T darf | D darf | Zeit + NB | nur T | nur D | Enthaltung | NB verletzt (von geprüft) | Gleichstand |',
             '|---|---|---|---|---|---|---|---|---|---|']
    for p, g in main_.groupby('point'):
        checked = g[g.constraint_ok.notna()]
        lines.append(f"| {p} | {len(g)} | {pct(g.can_T.mean())} | {pct(g.can_D.mean())} | {pct((g.policy_mode == 'T_with_D_constraint').mean())} | "
                     f"{pct((g.policy_mode == 'T_only').mean())} | {pct((g.policy_mode == 'D_only').mean())} | "
                     f"{pct((g.policy_mode == 'abstain').mean())} | "
                     f"{pct((checked.constraint_ok == False).mean()) if len(checked) else '–'} ({len(checked)}) | {pct((g.reason == 'tie').mean())} |")
    lines += ['', '## Gewählte Option je Punkt (P90) · in Klammern: historische Wahl derselben Entscheidungen', '',
              '| Punkt | Option | gewählt | zeitbeste | conformance-beste | mittl. μ_D | Anteil ERM bei D | mittl. V_D | historisch |',
              '|---|---|---|---|---|---|---|---|---|']
    for p, g in main_.groupby('point'):
        options = [c.split('|', 1)[1] for c in g.columns if c.startswith('V_T|') and g[c].notna().all()]
        for o in options:
            lines.append(f"| {p} | {o} | {pct((g.selected == o).mean())} | {pct((g.best_T == o).mean())} | {pct((g.best_D == o).mean())} | "
                         f"{g[f'mu_D|{o}'].mean():.2f} | {pct((g[f'm_D|{o}'] == 'erm').mean())} | {g[f'V_D|{o}'].mean():.2f} | "
                         f"{pct((g.label == o).mean())} |")
        lines.append(f"| {p} | keine (Bank) | {pct(g.selected.isna().mean())} | | | | | | |")
    lines += ['', '## Offline-Sensitivität der Nebenbedingung (Perzentil der historischen Abweichungen)', '',
              '| Punkt | ' + ' | '.join(f'P{x}: q · NB verletzt · Conformance aktiv' for x in PERCENTILES) + ' |',
              '|---|' + '---|'*len(PERCENTILES)]
    for p in sorted(t.point.unique()):
        cells = []
        for x in PERCENTILES:
            g = t[(t.point == p) & (t.constraint_percentile == x)]
            checked = g[g.constraint_ok.notna()]
            cells.append(f"{g.q_constraint.iloc[0]:g} · {pct((checked.constraint_ok == False).mean()) if len(checked) else '–'} · "
                         f"{pct((g.active == 'D').mean())}")
        lines.append(f'| {p} | ' + ' | '.join(cells) + ' |')
    lines += ['', 'Lesart: „Conformance aktiv“ = Anteil aller Entscheidungen, deren Wahl das Conformance-Ziel bestimmt (nur D, verletzte '
              'Nebenbedingung oder Zeit-Gleichstand). Historische Prefixe, nicht die simulierten des Online-Laufs.']
    (HERE/'vorschau.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':main()
