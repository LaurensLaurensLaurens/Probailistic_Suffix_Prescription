"""Ein echter vollständiger Fall, didaktisch und numerisch nachgerechnet.

Aufruf vom Repository-Root:
MPLCONFIGDIR=/tmp/psp-rev4-pdf process-simulation-engine/.venv/bin/python \
  EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/dokumentation/erstelle_rechenbeispiel_pdf.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent
ROOT = TARGET.parents[1]
RUN = ROOT / 'prescriptive/policies/uncertainty_policy/results/cv4_c90_12seeds_20261208'
SEED = RUN / 'seed0'
CASE = 'bpic17cv4c90_online_seed0/Application_709'
PDF = TARGET / 'Rechenbeispiel_Application_709_kompletter_Fall.pdf'
W, H, LEFT, WIDTH = 595.276, 841.890, 49., 497.276
NAVY, TEAL, GOLD, INK, MUTED, LIGHT = '#133047', '#087e8b', '#d2a645', '#243644', '#617481', '#edf3f5'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'pdf.fonttype': 42,
                     'mathtext.fontset': 'dejavusans', 'figure.max_open_warning': 30})


def load(p):
    return json.loads(p.read_text())


def num(x, n=3):
    return f'{float(x):.{n}f}'.replace('.', ',')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


config = load(RUN / 'config.json')
audit = load(SEED / 'online/audit/decisions.json')
decisions = sorted([r for r in audit if r['case'] == CASE], key=lambda r: r['time'])
assert len(decisions) == 4
index = load(SEED / 'online/audit/draw_index.json')
events = pd.read_pickle(SEED / 'online/events.pkl')
events = events[events['case:concept:name'] == CASE].sort_values('time:timestamp', kind='stable')
case = pd.read_csv(SEED / 'online/cases.csv').set_index('case').loc[CASE]
pair = pd.read_csv(SEED / 'paired_cases.csv')
pair = pair[pair['case_policy'] == CASE].iloc[0]
calc, arrays, raw_rows, stat_rows = {}, {}, [], []
with np.load(SEED / 'online/audit/draws.npz') as raw:
    for r in decisions:
        calc[r['raw_index']] = {}
        arrays[r['raw_index']] = {}
        for option in r['options']:
            ix = next(i for i in index if i['raw_index'] == r['raw_index'] and i['variant'] == option)
            calc[r['raw_index']][option] = {}
            arrays[r['raw_index']][option] = {}
            for goal, scale in [('T', config['time_scale_days']), ('D', config['deviation_scale'])]:
                y = raw[ix['array_prefix'] + '_' + goal].copy()
                assert y.shape == (10, 30)
                arrays[r['raw_index']][option][goal] = y
                m = y.mean(axis=1)
                v = y.var(axis=1, ddof=1)
                mu, alea, obs = y.mean(), v.mean(), m.var(ddof=1)
                unc = obs - alea / 30
                corr = max(0., unc)
                s = math.sqrt(corr) / abs(mu) if goal == 'T' and mu else math.sqrt(corr)
                exp_sum = np.exp(config['gamma'] * y / scale).sum()
                exp_mean = exp_sum / 300
                erm = scale / config['gamma'] * math.log(exp_mean)
                p90 = np.sort(y.ravel())[269]
                q_hist = config['q_' + goal][r['point']]
                method = 'erm' if p90 > q_hist else 'mean'
                value = erm if method == 'erm' else mu
                data = {'mean': float(mu), 'sum': float(y.sum()), 'U_alea': float(alea),
                        'U_epi_obs': float(obs), 'U_epi_corr_unclipped': float(unc),
                        'U_epi_corr': float(corr), 'S': float(s), 'P90': float(p90),
                        'exp_sum': float(exp_sum), 'exp_mean': float(exp_mean), 'ERM': float(erm),
                        'method': method, 'V': float(value), 'group_means': m.tolist(),
                        'group_variances': v.tolist(), 'q_hist': q_hist,
                        'secure': bool(s <= config['tau_' + goal])}
                stored = r['summaries'][option][goal]
                for key in ['mean', 'U_alea', 'U_epi_obs', 'U_epi_corr_unclipped', 'U_epi_corr', 'S', 'P90', 'ERM', 'V']:
                    assert math.isclose(data[key], stored[key], abs_tol=1e-10, rel_tol=1e-10), (r['raw_index'], option, goal, key)
                assert method == stored['method']
                calc[r['raw_index']][option][goal] = data
                stat_rows.append({'point': r['point'], 'raw_index': r['raw_index'], 'option': option,
                                  'goal': goal, **{k: v for k, v in data.items() if not isinstance(v, list)}})
            for k in range(10):
                for j in range(30):
                    raw_rows.append({'point': r['point'], 'raw_index': r['raw_index'], 'option': option,
                                     'mask_group': k + 1, 'draw_in_group': j + 1,
                                     'T_days': float(arrays[r['raw_index']][option]['T'][k, j]),
                                     'D': int(arrays[r['raw_index']][option]['D'][k, j])})
        c = calc[r['raw_index']]
        assert all(c[o][g]['secure'] for o in r['options'] for g in ['T', 'D'])
        best_t = min(r['options'], key=lambda o: (c[o]['T']['V'], c[o]['D']['V']))
        best_d = min(r['options'], key=lambda o: (c[o]['D']['V'], c[o]['T']['V']))
        selected = best_t if c[best_t]['D']['V'] <= config['q_constraint'][r['point']] else best_d
        assert selected == r['selected']
        assert r['bank_drawn'] == r['selected']

elapsed = (events['time:timestamp'].max() - events['time:timestamp'].min()).total_seconds() / 86400
assert math.isclose(elapsed, case['cycle_days'], abs_tol=1e-10)
assert math.isclose(pair['cycle_days_bank'] - elapsed, pair['gain_days'], abs_tol=1e-10)

# Das tatsächliche End-Alignment erneut exakt berechnen.
import pm4py
from pm4py.objects.log.obj import Trace, Event
from pm4py.algo.conformance.alignments.petri_net import algorithm as alignment_algorithm
projected = events[((events['concept:name'].str.startswith(('A_', 'O_'))) & (events['lifecycle:transition'] == 'complete')) |
                   ((events['concept:name'].str.startswith('W_')) & (events['lifecycle:transition'] == 'start'))]
net, im, fm = pm4py.convert_to_petri_net(pm4py.read_bpmn(str(RUN / 'BPIC17_ToBe_bank.bpmn')))
alignment = alignment_algorithm.apply_trace(Trace([Event({'concept:name': x}) for x in projected['concept:name']]),
    net, im, fm, variant=alignment_algorithm.Variants.VERSION_DIJKSTRA_NO_HEURISTICS,
    parameters={'max_align_time_trace': 120})
assert alignment is not None
assert alignment['cost'] // 10000 == case['conformance_deviations'] == 0
assert len(events) == 54 and len(projected) == 19


class Document:
    def __init__(self):
        self.pages = []
        self.text = ['# Ein vollständiger Fall: Application_709',
                     'Revision 04 / P90 / Seed 0. Erstellt am 14. Dezember 2026.\n']

    def page(self, title, subtitle=None):
        self.fig = plt.figure(figsize=(W / 72, H / 72), dpi=100, facecolor='white')
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set(xlim=(0, W), ylim=(H, 0))
        self.ax.axis('off')
        self.pages.append(self.fig)
        self.ax.text(LEFT, 36, 'ECHTES RECHENBEISPIEL · APPLICATION_709', fontsize=8.2, color=TEAL, weight='bold', va='top')
        size = 20
        while self.measure(title, size, True) > WIDTH:
            size -= .25
        self.ax.text(LEFT, 59, title, fontsize=size, weight='bold', color=NAVY, va='top')
        self.ax.plot([LEFT, W - LEFT], [90, 90], color=GOLD, lw=1.5)
        self.y = 109
        self.text += ['\n---\n', f'## Seite {len(self.pages)}: {title}\n']
        if subtitle:
            self.p(subtitle, size=9.5, color=MUTED)

    def measure(self, text, size, bold=False):
        font = FontProperties(family='DejaVu Sans', size=size, weight='bold' if bold else 'normal')
        return self.fig.canvas.get_renderer().get_text_width_height_descent(text, font, False)[0] * 72 / self.fig.dpi

    def wrap(self, text, size, width=WIDTH, bold=False):
        lines = []
        for part in str(text).split('\n'):
            line = ''
            for word in part.split():
                candidate = (line + ' ' + word).strip()
                if self.measure(candidate, size, bold) <= width:
                    line = candidate
                else:
                    if line:
                        lines.append(line)
                    while self.measure(word, size, bold) > width:
                        cut = max(i for i in range(1, len(word)) if self.measure(word[:i], size, bold) <= width)
                        lines.append(word[:cut])
                        word = word[cut:]
                    line = word
            lines.append(line)
        return lines

    def check(self, height):
        if self.y + height > H - 59:
            raise RuntimeError(f'Seite {len(self.pages)} zu voll: {self.y} + {height}')

    def p(self, text, size=10.6, bold=False, color=INK, gap=9):
        lines = self.wrap(text, size, bold=bold)
        lead = size * 1.4
        self.check(len(lines) * lead + gap)
        for line in lines:
            self.ax.text(LEFT, self.y, line, fontsize=size, color=color, weight='bold' if bold else 'normal', va='top')
            self.y += lead
        self.y += gap
        self.text.append(text + '\n')

    def h(self, text):
        self.y += 4
        self.p(text, size=12, bold=True, color=NAVY, gap=6)
        self.text[-1] = '### ' + text + '\n'

    def note(self, text):
        self.p(text, size=8.7, color=MUTED, gap=6)

    def equation(self, text, size=11.4):
        lines = self.wrap(text, size, WIDTH - 24)
        height = len(lines) * size * 1.45 + 19
        self.check(height + 8)
        self.ax.add_patch(Rectangle((LEFT, self.y - 2), WIDTH, height, facecolor=LIGHT, edgecolor='none'))
        for i, line in enumerate(lines):
            self.ax.text(LEFT + 12, self.y + 7 + i * size * 1.45, line, fontsize=size, color=NAVY, va='top')
        self.y += height + 8
        self.text.append('Rechnung: ' + text + '\n')

    def table(self, headers, rows, widths, size=9.0, highlight=(), pad=7):
        assert math.isclose(sum(widths), WIDTH, abs_tol=.01)
        for i, row in enumerate([headers, *rows]):
            lines = [self.wrap(c, size, w - 14, i == 0) for c, w in zip(row, widths)]
            height = max(map(len, lines)) * size * 1.32 + 2 * pad
            self.check(height)
            fill = NAVY if i == 0 else ('#d9ecee' if i - 1 in highlight else ('#f2f5f7' if i % 2 else 'white'))
            self.ax.add_patch(Rectangle((LEFT, self.y), WIDTH, height, facecolor=fill, edgecolor='none'))
            x = LEFT
            for cell, w in zip(lines, widths):
                for j, line in enumerate(cell):
                    self.ax.text(x + 7, self.y + pad + j * size * 1.32, line, fontsize=size,
                                 weight='bold' if i == 0 else 'normal', color='white' if i == 0 else INK, va='top')
                x += w
            self.y += height
        self.y += 10
        self.text += ['| ' + ' | '.join(str(c).replace('\n', ' / ') for c in r) + ' |'
                      for r in [headers, ['---'] * len(headers), *rows]]
        self.text.append('')

    def save(self):
        with PdfPages(PDF) as pdf:
            pdf.infodict().update(Title='Application_709: Ein vollständiger Fall der Policy Revision 04',
                                  Subject='Vier echte Entscheidungen, vollständige Rechnung und beobachtetes Endergebnis',
                                  Author='Projektbezogene technische Dokumentation')
            for i, fig in enumerate(self.pages, 1):
                ax = fig.axes[0]
                ax.plot([LEFT, W - LEFT], [H - 43, H - 43], color='#d7e0e5', lw=.7)
                ax.text(LEFT, H - 31, 'Revision 04 · P90 · Seed 0  |  Erstellt am 14.12.2026', fontsize=7.6, color=MUTED, va='top')
                ax.text(W - LEFT, H - 31, f'{i} / {len(self.pages)}', fontsize=7.6, color=MUTED, va='top', ha='right')
                pdf.savefig(fig)
                plt.close(fig)
        (HERE / 'Rechenbeispiel_Application_709.md').write_text('\n'.join(self.text))
        evidence = {'case': CASE, 'config': config, 'decisions': decisions, 'recomputed': calc,
                    'cycle_days_policy': elapsed, 'cycle_days_bank': float(pair['cycle_days_bank']),
                    'gain_days': float(pair['gain_days']), 'alignment_cost': int(alignment['cost']),
                    'alignment': alignment['alignment'], 'projected_trace': projected['concept:name'].tolist(),
                    'source_hashes': {str(p.relative_to(ROOT)): sha(p) for p in
                                     [RUN / 'config.json', RUN / 'BPIC17_ToBe_bank.bpmn',
                                      SEED / 'online/audit/decisions.json', SEED / 'online/audit/draw_index.json',
                                      SEED / 'online/audit/draws.npz', SEED / 'online/events.pkl',
                                      SEED / 'online/cases.csv', SEED / 'paired_cases.csv']},
                    'checks': 'All 16 option/objective summaries, 4 choices, duration, paired gain and exact end alignment verified.'}
        (HERE / 'Rechenbeispiel_Application_709_pruefung.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2))
        for name, rows in [('Rechenbeispiel_Application_709_ziehungen.csv', raw_rows),
                           ('Rechenbeispiel_Application_709_kennzahlen.csv', stat_rows)]:
            with (HERE / name).open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter=';')
                writer.writeheader()
                writer.writerows(rows)
        events[['concept:name', 'lifecycle:transition', 'time:timestamp']].to_csv(
            HERE / 'Rechenbeispiel_Application_709_events.csv', sep=';', index=False)
        print(json.dumps({'pdf': str(PDF), 'pages': len(self.pages), 'bytes': PDF.stat().st_size,
                          'verified_decisions': len(decisions), 'raw_draw_rows': len(raw_rows),
                          'alignment_cost': alignment['cost']}, ensure_ascii=False))


d = Document()
LABELS = {'W_Handle leads|withdraw': 'Kein Rückruf', 'W_Handle leads|start': 'Rückruf starten',
          'W_Complete application|start': 'Weiterbearbeiten', 'W_Complete application|resume': 'Weiterbearbeiten',
          'A_Accepted': 'Direkt annehmen', 'O_Sent (mail and online)': 'Angebot versenden', 'O_Create Offer': 'Weiteres Angebot'}


def option_table(r, extra=False):
    rows = []
    for o in r['options']:
        c = calc[r['raw_index']][o]
        rows.append([LABELS[o], num(c['T']['V']), num(c['D']['V'])])
    d.table(['Option', 'Zeitwert (Tage)', 'Abweichungswert'], rows, [217, 140, WIDTH - 357],
            size=10.0, highlight=(r['options'].index(r['selected']),))


def safety_table(r):
    rows = []
    for o in r['options']:
        c = calc[r['raw_index']][o]
        rows.append([LABELS[o], num(c['T']['S'], 6) + ' ≤ 0,140547', num(c['D']['S'], 6) + ' ≤ 0,432162'])
    d.table(['Option', 'Zeitunsicherheit S_T', 'D-Unsicherheit S_D'], rows, [167, 165, WIDTH - 332], size=9.0)


def switches_table(r):
    rows = []
    for o in r['options']:
        for g in ['T', 'D']:
            c = calc[r['raw_index']][o][g]
            comp = '>' if c['method'] == 'erm' else '≤'
            rows.append([LABELS[o] + ' · ' + g, f"{num(c['P90'])} {comp} {num(c['q_hist'])}",
                         'ERM' if c['method'] == 'erm' else 'Mittelwert', num(c['V'])])
    d.table(['Option / Ziel', 'P90 vs. historische Grenze', 'Methode', 'Bewertungswert'], rows,
            [163, 149, 85, WIDTH - 397], size=8.8, pad=4)


def compact_calculation(r):
    """Die vollständigen Aggregate aller 300 Werte pro Option, vor dem Schalter."""
    rows = []
    for o in r['options']:
        for g in ['T', 'D']:
            c = calc[r['raw_index']][o][g]
            rows.append([LABELS[o] + ' · ' + g, num(c['sum'], 4), num(c['mean'], 6),
                         num(c['U_epi_obs'], 6) + ' − ' + num(c['U_alea'] / 30, 6), num(c['S'], 6)])
    d.table(['Option / Ziel', 'Summe Σ', 'μ = Σ / 300', 'Varianzkorrektur\nU_obs − U_alea/30', 'S'], rows,
            [140, 83, 83, 130, WIDTH - 436], size=8.0, pad=4)

# Die Seiteninhalte folgen unten; alle Werte werden aus dem Original-Audit bezogen.

# 1: Einstieg und der gesamte Fall auf einen Blick.
d.page('Ein Antrag, vier Entscheidungen', 'Der vollständige Fall aus dem vorigen Beispiel – mit den echten Zahlen des P90-Laufs.')
d.p('Application_709 ist ein Kreditantrag über 5.000 Euro für eine Wohnungsverbesserung. '
    'Die Policy entscheidet viermal: zuerst über einen Rückruf, dann über die Bearbeitung, '
    'später über die Annahme und schließlich über das Versenden des Angebots.', size=12, bold=True)
d.table(['Lauf', 'Fall', 'Beobachtetes Endergebnis'],
        [['Revision 04 / P90\nSeed 0', 'Application_709\n54 Ereignisse',
          num(elapsed, 3) + ' Tage\n0 Conformance-Abweichungen']], [140, 150, WIDTH - 290], size=9.6)
d.h('Die Regel in einem Satz')
d.p('Nimm die schnellste ausreichend sicher bewertbare Option – solange ihr bewerteter '
    'Abweichungswert höchstens 2 beträgt. Sonst nimm die Option mit dem kleinsten Abweichungswert.')
d.note('In diesem Fall bestehen an allen vier Punkten beide Optionen die Unsicherheitsprüfung. '
       'Deshalb wird jedes Mal die Zeitwahl mit der Conformance-Nebenbedingung geprüft.')
steps = [('1', 'Rückruf?', 'Kein Rückruf: Zeitwert 22,303 und D-Wert 1,891 ≤ 2.'),
         ('2', 'Am Konzept direkt annehmen?', 'Weiterbearbeiten: Die Zeitoption hat D-Wert 2,297 > 2.'),
         ('3', 'Nach der Vervollständigung annehmen?', 'Annehmen: Zeitwert 19,653 und D-Wert 1,565 ≤ 2.'),
         ('4', 'Versenden oder weiteres Angebot?', 'Versenden: Zeitwert 19,101 und D-Wert 0,710 ≤ 2.')]
start = max(410, d.y + 10)
for i, (n, title, explanation) in enumerate(steps):
    yy = start + i * 76
    d.ax.add_patch(FancyBboxPatch((LEFT, yy), WIDTH, 56, boxstyle='round,pad=3,rounding_size=5',
                                 facecolor=LIGHT, edgecolor='#c7d7de', lw=.7))
    d.ax.text(LEFT + 13, yy + 11, f'{n}. {title}', fontsize=10.6, weight='bold', color=NAVY, va='top')
    d.ax.text(LEFT + 13, yy + 32, explanation, fontsize=9.1, color=INK, va='top')
    if i < 3:
        d.ax.add_patch(FancyArrowPatch((W / 2, yy + 60), (W / 2, yy + 73),
                                       arrowstyle='-|>', mutation_scale=11, color=TEAL))
    d.text.append(f'{n}. {title} {explanation}\n')
d.y = start + 3 * 76 + 65
d.note('Lesepfad: Seite 2 rechnet Punkt 1 durch; Seiten 3–6 vertiefen Punkt 2. '
       'Seiten 7–8 behandeln Punkte 3–4. Seiten 9–10 zeigen Fallende und Bankvergleich, '
       'Seiten 11–12 alle tatsächlich beobachteten Events.')

# 2: Vollständige Rechnung am ersten Punkt.
r = decisions[0]
d.page('1. Rückruf starten oder darauf verzichten?', '11.01.2016, 12:41:59 · handle_leads · raw_index 9')
d.p('Der Antrag ist eingegangen. Zur Wahl stehen „Kein Rückruf“ (withdraw) und „Rückruf starten“ '
    '(start). Für jede Option liegen 300 simulierte Fortsetzungen vor: 10 Maskengruppen mit '
    'je 30 Ziehungen. T misst die Restzeit in Tagen; D zählt Abweichungen des Prefixes plus Fortsetzung.')
d.h('A. Mittelwerte und Unsicherheit aus den Rohwerten')
compact_calculation(r)
d.note('Negative Werte nach der Varianzkorrektur werden auf 0 gesetzt. S_T ist die Wurzel der '
       'korrigierten Varianz geteilt durch μ_T; S_D ist nur deren Wurzel. '
       'Alle S_T-Werte liegen hier unter 0,140547 und alle S_D-Werte unter 0,432162: beide Ziele dürfen entscheiden.')
d.h('B. Mittelwert oder Risikomaß verwenden?')
switches_table(r)
d.note('P90 ist jeweils der 270. sortierte Wert von 300. Überschreitet P90 die historische Grenze, '
       'wird das entropische Risikomaß ERM verwendet. Seine Rechnung wird auf Seite 5 ausführlich gezeigt.')
d.h('C. Wahl treffen')
d.equation('22,303 < 24,465 und 1,891 ≤ 2 → Kein Rückruf.', size=11.6)
d.p('Die Rückrufoption wäre nach dem Modell konformer (1,557 statt 1,891). Die schnellere Option '
    'hält aber die Grenze ein. Deshalb wird „Kein Rückruf“ ausgeführt. '
    'Das nächste tatsächliche Event ist W_Handle leads|withdraw um 12:43:17.', size=10.2)

# 3: Rohzahlen des zentralen zweiten Punkts.
r = decisions[1]
a, w = 'A_Accepted', 'W_Complete application|start'
ca, cw = calc[r['raw_index']][a], calc[r['raw_index']][w]
d.page('2. Am Konzept: Woher kommen die Zahlen?', '11.01.2016, 12:43:18 · annehmen_bei_konzept · raw_index 11')
d.p('Jetzt kann der Antrag direkt angenommen oder regulär weiterbearbeitet werden. '
    'Die folgenden vier Seiten zeigen die ganze Rechnung dieser zentralen Entscheidung. '
    'Pro Option werden erneut 300 Fortsetzungen gezogen.')
d.h('Ein Blick in die echten Rohwerte')
d.table(['Ziehung unter Maske 1', 'T direkt annehmen (Tage)', 'D direkt annehmen'],
        [[str(j + 1), num(arrays[r['raw_index']][a]['T'][0, j], 6),
          str(int(arrays[r['raw_index']][a]['D'][0, j]))] for j in range(3)],
        [157, 184, WIDTH - 341], size=9.2)
d.p('Die erste Fortsetzung hat also 8,831635 Tage Restzeit und 0 Abweichungen, die zweite '
    '9,879793 Tage und 1 Abweichung. Für die Rechnung werden alle 30 Fortsetzungen einer Maske '
    'und anschließend alle zehn Maskengruppen verwendet.', size=10.2)
d.h('Je 30 Ziehungen zusammenfassen: direkt annehmen')
d.table(['Maske k', 'T-Mittel m_k', 'T-Varianz v_k', 'D-Mittel m_k', 'D-Varianz v_k'],
        [[str(k + 1), num(ca['T']['group_means'][k], 5), num(ca['T']['group_variances'][k], 5),
          num(ca['D']['group_means'][k], 5), num(ca['D']['group_variances'][k], 5)] for k in range(10)],
        [61, 110, 110, 108, WIDTH - 389], size=8.8, pad=5)
d.equation('μ_T = 6.852,749238 / 300 = 22,842497 Tage\nμ_D = 555 / 300 = 1,850000 Abweichungen', size=10.7)
d.note('m_k ist das Mittel der 30 Werte; v_k ihre Stichprobenvarianz mit Divisor 29. '
       'Die vollständigen 2.400 Ziehungen aller vier Entscheidungen sind zusätzlich in '
       'dokumentation/Rechenbeispiel_Application_709_ziehungen.csv gespeichert.')

# 4: Unsicherheitsprüfung, beide Optionen und beide Ziele.
d.page('2. Reicht die Sicherheit für einen Vergleich?', 'Dieselbe Entscheidung am Konzept – Schritt 1 der eigentlichen Policy-Rechnung.')
d.p('Die Policy trennt zwei Arten von Streuung. Innerhalb einer Maskengruppe unterscheiden sich '
    'die zufälligen Prozessverläufe. Zwischen den Gruppen unterscheiden sich die Mittelwerte unter '
    'anderen Encoder-Dropout-Masken. Der Decoder-Maskensatz bleibt für diese Entscheidung gemeinsam fest.')
d.equation('U_alea = Mittel der 10 Gruppenvarianzen\nU_obs = Varianz der 10 Gruppenmittel (Divisor 9)\nU_korr = max(0; U_obs − U_alea / 30)', size=10.6)
rows = []
for o in [w, a]:
    for g in ['T', 'D']:
        c = calc[r['raw_index']][o][g]
        rows.append([LABELS[o] + '\n' + g, num(c['U_epi_obs'], 6), num(c['U_alea'] / 30, 6),
                     num(c['U_epi_corr'], 6), num(c['S'], 6)])
d.table(['Option / Ziel', 'U_obs', 'U_alea / 30', 'U_korr', 'S'], rows,
        [153, 85, 90, 85, WIDTH - 413], size=8.8)
d.h('Direkt annehmen: die Zeitunsicherheit vollständig einsetzen')
d.equation('U_korr,T = 8,796277 − 198,185208 / 30\n= 8,796277 − 6,606174 = 2,190103\nS_T = √2,190103 / 22,842497 = 0,064787', size=10.9)
d.h('Direkt annehmen: die D-Unsicherheit vollständig einsetzen')
d.equation('U_korr,D = 0,133395 − 3,669770 / 30\n= 0,133395 − 0,122326 = 0,011069\nS_D = √0,011069 = 0,105211', size=10.9)
d.p('0,064787 ≤ 0,140547 und 0,105211 ≤ 0,432162: Direkt annehmen ist in beiden Zielen '
    'ausreichend stabil bewertet. Weiterbearbeiten besteht beide Prüfungen ebenfalls. '
    'Damit gilt can_T = can_D = wahr. Die Policy darf Zeit und Conformance vergleichen.', size=10.3)
d.note('„Sicher“ bedeutet hier: Der kalibrierte Unsicherheitsfilter ist bestanden. '
       'Es bedeutet nicht, dass die Modellprognose garantiert richtig ist. Gerechnet wurde mit '
       'unrundeten Rohwerten; die angezeigten Zahlen sind gerundet.')

# 5: Risikobewertung aus der tatsächlichen Verteilung.
d.page('2. Warum 1,85 Abweichungen zu 2,297 werden', 'Dieselbe Entscheidung am Konzept – Schritt 2: die risikobewerteten Werte bestimmen.')
d.p('Die 300 Abweichungswerte für „Direkt annehmen“ verteilen sich so:')
dy = arrays[r['raw_index']][a]['D']
d.table(['D-Wert'] + [str(i) for i in range(11)],
        [['Anzahl'] + [str(int((dy == i).sum())) for i in range(11)]],
        [69] + [(WIDTH - 69) / 11] * 11, size=8.7, pad=7)
d.equation('Mittelwert: (0·71 + 1·101 + 2·49 + … + 10·1) / 300\n= 555 / 300 = 1,850000', size=10.5)
d.p('Für P90 werden die Werte sortiert. Bis D = 4 liegen 267 Ziehungen. Die Plätze 268 bis 280 '
    'haben D = 5. Der 270. Wert ist deshalb 5. Weil 5 > 2 (historische ERM-Grenze) gilt, '
    'nimmt die Policy das Risikomaß ERM statt des Mittelwerts.')
d.h('Das entropische Risikomaß ausrechnen')
d.equation('ERM(Y) = (s / 0,2) · ln[Summe exp(0,2·Y/s) / 300]', size=10.5)
d.p('Für D ist s = 1. Große Abweichungen erhalten durch die Exponentialfunktion mehr Gewicht. '
    'Die Häufigkeiten aus der Tabelle können direkt eingesetzt werden:', size=10.2)
d.equation('Summe = 71·exp(0) + 101·exp(0,2) + 49·exp(0,4)\n+ … + 1·exp(2,0) = 474,936929\nERM_D = 5 · ln(474,936929 / 300) = 2,296998', size=10.6)
d.p('Für T ist s = 21,916021790 Tage. Damit ist der Faktor s/0,2 = 109,580109. '
    'Nach demselben Verfahren ergeben sich für beide Optionen:', size=10.2)
rows = []
for o in [w, a]:
    for g in ['T', 'D']:
        c = calc[r['raw_index']][o][g]
        rows.append([LABELS[o] + '\n' + g, num(c['P90'], 3) + ' > ' + num(c['q_hist'], 3),
                     num(c['exp_mean'], 9), num(c['V'], 6)])
d.table(['Option / Ziel', 'P90 > Grenze', 'Mittel exp(0,2·Y/s)', 'ERM = Bewertungswert'], rows,
        [149, 113, 127, WIDTH - 389], size=8.4, pad=5)
d.note('Alle vier ERM-Schalter sind an diesem Punkt aktiv. Für direktes Annehmen bei T beispielsweise: '
       '109,580109 · ln(1,242643318) = 23,805273 Tage.')

# 6: Hauptentscheidung bewusst einfach visualisiert.
d.page('2. Jetzt fällt die Entscheidung', 'Dieselbe Entscheidung am Konzept – Schritt 3: Zeitwahl prüfen und gegebenenfalls wechseln.')
option_table(r)
d.h('Zuerst: Welche Option ist schneller?')
d.equation('25,789288 − 23,805273 = 1,984016 Tage\n→ Direkt annehmen hat den kleineren Zeitwert.', size=11.1)
d.h('Dann: Hält diese Option die Abweichungsgrenze ein?')
d.equation('D-Wert von direkt annehmen: 2,296998\nGrenze: 2,000000\n2,296998 > 2,000000 → Grenze überschritten.', size=11.1)
d.h('Deshalb: Die konformere Option wählen')
d.equation('1,555175 < 2,296998\n→ Weiterbearbeiten wird ausgeführt.', size=11.5)
d.p('Genau das steht im Audit: selected = W_Complete application|start; '
    'reason = constraint_violated. Das aktive Ziel ist D. Die Policy nimmt den langsameren '
    'Zeitwert in Kauf, um den kleineren Abweichungswert zu wählen.')
d.h('Was danach tatsächlich passiert')
d.p('Am 12.01. um 11:15:52 startet W_Complete application. Um 11:17:20 wird die Bearbeitung '
    'ausgesetzt. An diesem neuen Prefix entsteht die dritte Entscheidung – mit frisch gezogenen '
    'Fortsetzungen und neu berechneten Werten.')
d.note('Die Differenz von 1,984016 Tagen ist eine Differenz der Modellbewertungen. '
       'Sie ist kein gemessener Zeitverlust dieses Falls und wird nicht auf die tatsächliche '
       'Durchlaufzeit aufaddiert. Die beiden Alternativwelten wurden an dieser Stelle nicht beide ausgeführt.')

# 7: Dritter Punkt vollständig, einschließlich des Mittelwert-Zweigs.
r = decisions[2]
d.page('3. Nach der Vervollständigung: annehmen', '12.01.2016, 11:17:20 · annehmen_nach_vervollstaendigung · raw_index 173')
d.p('Der Antrag wurde inzwischen bearbeitet. Zur Wahl stehen Weiterbearbeiten (resume) und '
    'Annehmen. Weil der Prefix jetzt anders ist, ändern sich auch die Prognosen. '
    'Die vorangegangene Ablehnung des Fast Tracks verbietet die spätere Annahme nicht.')
d.h('A. Aus den 300 Werten je Option rechnen')
compact_calculation(r)
d.note('Alle S_T-Werte ≤ 0,140547 und alle S_D-Werte ≤ 0,432162: beide Ziele dürfen entscheiden. '
       'Die Formeln sind dieselben wie auf Seite 4.')
d.h('B. Den passenden Bewertungswert bestimmen')
switches_table(r)
d.p('Hier ist der Zeit-Schalter für „Annehmen“ aus: 34,714 ≤ 36,527. Deshalb gilt '
    'V_T = μ_T = 19,652518 Tage. ERM wäre 20,280785, wird für diese Option bei T aber nicht verwendet. '
    'Für ihre Abweichungen gilt dagegen P90 = 3 > 2; dort wird ERM = 1,565019 benutzt.', size=10.1)
d.h('C. Zeitwahl und Grenze vergleichen')
d.equation('19,652518 < 25,308094 und 1,565019 ≤ 2\n→ Annehmen wird ausgeführt.', size=11.0)
d.note('Das Ereignis A_Accepted tritt tatsächlich am 12.01. um 14:00:35 ein. '
       'Der Zeitwert ist eine Restzeitprognose bis zum Fallende, keine Wartezeit bis A_Accepted.')

# 8: Vierter Punkt mit strikter ERM-Auslösung.
r = decisions[3]
d.page('4. Angebot versenden', '12.01.2016, 14:03:16 · angebot_nachlegen · raw_index 249')
d.p('Nach der Annahme wird ein Angebot erstellt. Jetzt kann das vorhandene Angebot versendet '
    'oder ein weiteres erstellt werden. Dies ist der erste Besuch dieses Wahlpunkts; '
    'damit darf die Policy hier eingreifen.')
d.h('A. Aus den Rohwerten rechnen')
compact_calculation(r)
d.note('Auch hier sind Zeit und D für beide Optionen ausreichend sicher: alle Sicherheitswerte '
       'liegen unter ihren jeweiligen Grenzen.')
d.h('B. Den passenden Bewertungswert bestimmen')
switches_table(r)
d.p('Beim Versenden gilt für D genau P90 = 2. Das ist gleich der historischen Grenze. '
    'ERM wird aber nur bei einem strikt größeren P90 aktiviert. Daher bleibt '
    'V_D = μ_D = 213 / 300 = 0,710000. Der berechenbare ERM-Wert 1,161413 wird hier nicht zur Wahl benutzt.', size=10.1)
d.h('C. Entscheiden')
d.equation('19,101076 < 20,649237 und 0,710000 ≤ 2\n→ Das Angebot wird versendet.', size=11.1)
d.note('O_Sent (mail and online) tritt tatsächlich am 12.01. um 14:03:36 ein. '
       'Im restlichen Fall gibt es keine weitere auditierte Policy-Entscheidung. '
       'Spätere Validierungen und Nachfragen gehören zur normalen Prozessfortsetzung.')

# 9: Den tatsächlichen Fall bis zum Ende ausrechnen.
d.page('Vom letzten Eingriff bis zum Fallende')
d.h('Die tatsächliche Durchlaufzeit')
d.p('Nach dem Versenden folgen Kundenkontakt, Rückgabe der Unterlagen, Validierung und '
    'Nachfragen wegen unvollständiger Unterlagen. Am 02.02. endet der Fall mit A_Pending '
    'und dem Abschluss der Validierung. Die vollständigen 54 Events stehen auf Seiten 11–12.')
d.equation('Start: 11.01.2016, 12:41:58,163801\nEnde: 02.02.2016, 11:23:21,795667\nDifferenz: 21 Tage + 22:41:23,631866', size=10.9)
seconds = (events['time:timestamp'].max() - events['time:timestamp'].min()).total_seconds()
d.equation('Durchlaufzeit = ' + num(seconds, 6) + ' Sekunden / 86.400\n= ' + num(elapsed, 9) + ' Tage', size=11.4)
d.h('Die tatsächliche Konformität')
d.p('Für das Alignment bleiben A_* und O_* mit Lifecycle complete sowie W_* mit Lifecycle start '
    'erhalten. Dadurch werden aus den 54 Events diese 19 Modellaktivitäten:', size=10.2)
trace_text = ' → '.join(projected['concept:name'].tolist())
d.p(trace_text, size=8.8, gap=10)
d.p('Das neu berechnete optimale Alignment ordnet alle 19 Aktivitäten synchron zu. '
    'Es benötigt 15 stille Modellübergänge und keinen sichtbaren Log- oder Modellzug. '
    'Die stillen Übergänge kosten je 1; sichtbare Abweichungen würden je 10.000 kosten.', size=10.2)
d.equation('Alignmentkosten = 15\nD = 15 // 10.000 = 0 → Der Fall ist konform.', size=11.2)
d.note('Die Abweichungswerte während der Entscheidungen waren Prognosen aus vielen möglichen '
       'Fortsetzungen. Dass am Ende D = 0 eintritt, steht deshalb nicht im Widerspruch zu einem '
       'vorhergesagten Wert von beispielsweise 1,555. „//“ ist Ganzzahldivision.')

# 10: Bankvergleich und Quellen, sauber gegen die lokale Bankziehung abgegrenzt.
d.page('Was der Bankvergleich bei diesem Fall zeigt')
d.table(['Gemessene Größe', 'Policy-Lauf', 'Banklauf'], [
    ['Start', '11.01.2016, 12:41:58', '11.01.2016, 12:41:58'],
    ['Ende', '02.02.2016, 11:23:21', '03.02.2016, 15:11:35'],
    ['Durchlaufzeit', num(elapsed, 9) + ' Tage', num(pair['cycle_days_bank'], 9) + ' Tage'],
    ['Abweichungen', '0', '0'],
    ['Ereignisse', '54', '66'],
], [160, 168, WIDTH - 328], size=9.4, highlight=(2,))
d.equation('Zeitvorteil = Bankdauer − Policydauer\n= 23,103901834 − 21,945412406\n= 1,158489428 Tage', size=11.2)
d.h('Warum dieser Vorteil nicht allein der Konzeptentscheidung gehört')
d.p('An allen vier Entscheidungspunkten dieses Falls hatte die Bankziehung im lokalen Audit '
    'dieselbe Option wie die Policy. Die Policy wählt also viermal explizit, ändert dabei aber '
    'keine der vier lokal gezogenen Bankoptionen. Der vollständige Bankvergleich ist ein eigener '
    'Simulationslauf. Dort teilen die Fälle Ressourcen unter einem anderen Gesamtverhalten der Policy. '
    'Gleiche lokale Optionen sichern deshalb keine identischen Ereigniszeiten oder Folgeverläufe.')
d.p('Die 1,158 Tage sind der beobachtete Unterschied des gepaarten Falls zwischen den beiden '
    'Gesamtläufen. Daraus lässt sich für diesen Fall keine isolierte Zeitwirkung einer einzelnen '
    'Option berechnen.', bold=True, size=10.6)
d.h('Datenbasis und Prüfung')
d.note('Lauf: prescriptive/policies/uncertainty_policy/results/cv4_c90_12seeds_20261208/\n'
       'Originalquellen: config.json; seed0/online/audit/{decisions.json, draw_index.json, draws.npz}; '
       'seed0/online/events.pkl; seed0/online/cases.csv; seed0/paired_cases.csv; BPIC17_ToBe_bank.bpmn.\n'
       'Nachgerechnet: alle 16 Option-Ziel-Bewertungen, alle vier Policy-Wahlen, die Falldauer, '
       'der gepaarte Vorteil und das exakte End-Alignment. Die Rechnungen verwenden ungerundete Werte.')
d.note('Begleitdateien unter dokumentation/: Rechenbeispiel_Application_709_ziehungen.csv '
       '(2.400 Zeilen), …_kennzahlen.csv (16 Zeilen), …_events.csv (54 Zeilen) und '
       '…_pruefung.json mit Daten und Quellprüfsummen. Es wurden keine neuen Suffixe gezogen '
       'und kein neuer Online-Fall simuliert. Erstellt am 14.12.2026.')

# 11–12: Den gesamten tatsächlich beobachteten Fall in chronologischer Reihenfolge dokumentieren.
execution_rows = {3, 6, 8, 11}
for segment in range(2):
    lo, hi = segment * 27, (segment + 1) * 27
    d.page(f'Alle tatsächlichen Events ({segment + 1}/2)',
           'Zeitstempel wie im gespeicherten Lauf; Simulationstermine im Jahr 2016. '
           'Markierte Zeilen zeigen die vier ausgeführten Policy-Optionen.')
    rows = []
    for i, row in enumerate(events.iloc[lo:hi].itertuples(index=False, name=None), lo):
        # Spaltennamen statt Tupelpositionen verwenden: das ursprüngliche Eventlog hat viele Attribute.
        event = events.iloc[i]
        rows.append([str(i + 1), event['time:timestamp'].strftime('%d.%m.%Y %H:%M:%S'),
                     event['concept:name'], event['lifecycle:transition']])
    d.table(['Nr.', 'Zeitpunkt', 'Aktivität', 'Lifecycle'], rows, [33, 135, 231, WIDTH - 399],
            size=7.9, highlight=tuple(i - lo for i in execution_rows if lo <= i < hi), pad=5)
    if segment == 0:
        d.note('Die Policy wird vor der Ausführung der Option befragt: bei Event 3 (Leads), '
               '6 (Konzept), 8 (Bearbeitung ausgesetzt) und 11 (Angebot erstellt). '
               'Die gewählten Optionen erscheinen anschließend als Events 4, 7, 9 und 12. '
               'Die exakten Zeitstempel mit Mikrosekunden stehen in der begleitenden Events-CSV.')
    else:
        d.note('Die letzte Falldauer verwendet den präzisen Zeitstempel von Event 54, einschließlich '
               'Mikrosekunden. Mehrere Resume- und Suspend-Events sind Teil der normalen '
               'Fortsetzung. In diesem Abschnitt gibt es keine weitere Policy-Entscheidung.')

d.save()
