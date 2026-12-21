"""Beschreibung des Online-Laufs cv_olsv_12seeds_20261208 als PDF (2026-12-08, Wunsch des Nutzers: „umfassende Beschreibung mit
Bildern, Schritt für Schritt, was der Online-Lauf eigentlich macht“). Kein LaTeX auf dem Server: Satz mit matplotlib (PdfPages),
Ablaufbilder mit graphviz, Diagramme aus den Laufdaten (audit/, cases.csv, summary_all.json) und den Vergleichsarmen aus
modellvergleich_20261116/f_zwoelf_auswertung_je_seed.csv.
Aufruf im Projektordner: process-simulation-engine/.venv/bin/python prescriptive/scripts/results_100k/online_lauf_beschreibung_20261208/bericht.py
Ausgabe: online_lauf_cv_olsv.pdf in diesem Ordner.
"""
import glob
import io
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch
import graphviz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
ZZ = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_zztf1_ep25_12seeds_20261208'
F12 = ROOT/'prescriptive/scripts/results_100k/modellvergleich_20261116/f_zwoelf_auswertung_je_seed.csv'
OUT = HERE/'online_lauf_cv_olsv.pdf'
SEEDS = list(range(12))

# Farben (Okabe-Ito, feste Reihenfolge): Regeloption, andere Option, Bank, Hervorhebung
C_RULE, C_OTHER, C_BANK, C_ACC, C_GREEN = '#0072B2', '#E69F00', '#8C8C8C', '#D55E00', '#009E73'
INK, INK2, GRID = '#1A1A1A', '#555555', '#E3E3E3'
POINTS = ['handle_leads', 'annehmen_bei_konzept', 'annehmen_nach_vervollstaendigung', 'angebot_nachlegen']
SHORT = {'handle_leads': 'Leads', 'annehmen_bei_konzept': 'Konzept', 'annehmen_nach_vervollstaendigung': 'nach Vervollst.',
         'angebot_nachlegen': 'Nachlegen'}
RULE = {'handle_leads': 'withdraw', 'annehmen_bei_konzept': 'A_Accepted', 'annehmen_nach_vervollstaendigung': 'A_Accepted',
        'angebot_nachlegen': 'O_Sent'}
TRUTH = {'annehmen_bei_konzept': 2.79, 'annehmen_nach_vervollstaendigung': 2.40, 'angebot_nachlegen': 1.55, 'handle_leads': 1.32}

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.edgecolor': INK2, 'axes.labelcolor': INK,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.linewidth': 0.6, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6, 'legend.frameon': False,
                     'mathtext.fontset': 'dejavusans'})


def de(x, nd=2, sign=False):
    s = f'{x:+.{nd}f}' if sign else f'{x:.{nd}f}'
    return s.replace('.', ',').replace('-', '−')


def de_int(x):
    return f'{int(round(x)):,}'.replace(',', '.')


# ----------------------------------------------------------------------------------------------------------------------- Daten
def load():
    D = {}
    D['summary'] = json.load(open(RUN/'summary_all.json'))
    D['manifest'] = json.load(open(RUN/'manifest.json'))
    D['reference'] = json.load(open(RUN/'cv_reference.json'))
    D['slim'] = json.load(open(RUN/'checkpoint/slim.json'))
    rows, opts = [], []
    for s in SEEDS:
        for r in json.load(open(RUN/f'seed{s}/online/audit/decisions.json')):
            w = r.get('bank_weights') or {}
            rule = [o for o in r['options'] if RULE[r['point']] in o]
            sel = r.get('selected')
            rows.append(dict(seed=s, point=r['point'], reason=r.get('reason'), selected=sel,
                             sel_rule=bool(sel) and RULE[r['point']] in sel, sel_other=bool(sel) and RULE[r['point']] not in sel,
                             nonrule_w=1-(w.get(rule[0], 0) if rule else 0), optimization=r.get('optimization')))
            summ = r.get('summaries') or {}
            for o in r['options']:
                if o in summ:
                    x = summ[o]
                    opts.append(dict(seed=s, point=r['point'], option=o, epi_cv_T=x['epi_cv_T'], epi_cv_D=x['epi_cv_D'],
                                     alea_cv_T=x['T']['alea_cv'], V_T=x['V_T'], V_D=x['V_D'], mean_D=x['D']['mean'],
                                     T_epi_raw=x['T']['epi_std_raw'], excluded=o in (r.get('excluded') or {})))
            if r.get('reason') == 'bank_best' and summ:
                valid = r.get('valid') or []
                bestT = min(valid, key=lambda o: summ[o]['V_T']) if valid else None
                rows[-1]['bank_best_cause'] = ('D-Grenze' if bestT and summ[bestT]['V_D'] > 2 and summ['__bank__']['V_T'] > summ[bestT]['V_T']
                                               else 'Bank-Mischung zeitlich vorn')
    D['dec'] = pd.DataFrame(rows)
    D['opt'] = pd.DataFrame(opts)
    cyc = lambda run, arm, col='cycle_days': pd.Series({s: float(pd.read_csv(run/f'seed{s}/{arm}/cases.csv')[col].mean()) for s in SEEDS})
    D['bank'], D['olsv'], D['zz'] = cyc(RUN, 'bank'), cyc(RUN, 'online'), cyc(ZZ, 'online')
    D['dev_bank'], D['dev_olsv'] = cyc(RUN, 'bank', 'conformance_deviations'), cyc(RUN, 'online', 'conformance_deviations')
    D['per_seed'] = {s: json.load(open(RUN/f'seed{s}/summary.json')) for s in SEEDS}
    w = pd.read_csv(F12).pivot(index='seed', columns='arm', values='dlz')
    if float(np.abs(w.loc[SEEDS, 'bank']-D['bank']).max()) > 1e-9:raise ValueError('Bank-Arm weicht von f_zwoelf ab')
    D['f12'] = w
    D['status'] = json.load(open(RUN/'status.json'))
    return D


def example_draws(seed, raw_index):
    folder = RUN/f'seed{seed}/online/audit'
    z = np.load(folder/'draws.npz')
    idx = [e for e in json.load(open(folder/'draw_index.json')) if e['raw_index'] == raw_index]
    return {e['variant']: {k: z[e['array_prefix']+'_'+k] for k in ('T', 'D')} for e in idx}


def example_records():
    dec = json.load(open(RUN/'seed0/online/audit/decisions.json'))
    leads = dec[0]
    konzept = [r for r in dec if r['point'] == 'annehmen_bei_konzept' and 'raw_index' in r][3]
    return leads, konzept


# ----------------------------------------------------------------------------------------------------------------------- Satz
W, H = 8.27, 11.69
ML, MR, MT, MB = 0.85, 0.85, 0.75, 0.8
TW = W-ML-MR


class Doc:
    def __init__(self, path, title):
        self.pdf = PdfPages(path)
        self.title, self.page, self.fig = title, 0, None
        self.fig_no = 0
        self._measure = plt.figure(figsize=(1, 1))
        self.renderer = self._measure.canvas.get_renderer()
        self._cache = {}
        self.new_page()

    # Maße
    def width(self, s, size, weight='normal'):
        key = (s, size, weight)
        if key not in self._cache:
            w, _, _ = self.renderer.get_text_width_height_descent(s, FontProperties(family='DejaVu Sans', size=size, weight=weight), ismath=False)
            self._cache[key] = w/self._measure.dpi
        return self._cache[key]

    def _split_long(self, word, size, width, weight):
        """Zu langes Wort an _ | / - umbrechen, notfalls zeichenweise."""
        chunks, cur = [], ''
        for part in re.split(r'(?<=[_|/\-])', word):
            if self.width(cur+part, size, weight) <= width:
                cur += part
                continue
            if cur:chunks.append(cur)
            cur = part
            while len(cur) > 1 and self.width(cur, size, weight) > width:
                n = len(cur)-1
                while n > 1 and self.width(cur[:n], size, weight) > width:n -= 1
                chunks.append(cur[:n])
                cur = cur[n:]
        if cur:chunks.append(cur)
        return chunks

    def wrap(self, text, size, width, weight='normal', first_indent=0.):
        lines, line, avail = [], '', width-first_indent
        for word in text.split():
            trial = word if not line else line+' '+word
            if self.width(trial, size, weight) <= avail:
                line = trial
                continue
            if line:
                lines.append(line)
                avail = width
            if self.width(word, size, weight) <= avail:
                line = word
            else:
                chunks = self._split_long(word, size, avail, weight)
                lines.extend(chunks[:-1])
                line, avail = chunks[-1], width
        if line:lines.append(line)
        return lines

    # Seiten
    def new_page(self):
        if self.fig is not None:self._finish()
        self.page += 1
        self.fig = plt.figure(figsize=(W, H))
        self.y = MT

    def _finish(self):
        f = self.fig
        if self.page > 1:
            f.text(ML/W, 1-0.45/H, self.title, fontsize=7, color=INK2, va='center')
            f.add_artist(plt.Line2D([ML/W, 1-MR/W], [1-0.55/H, 1-0.55/H], color=GRID, lw=0.6))
        f.text(1-MR/W, 0.45/H, str(self.page), fontsize=7.5, color=INK2, ha='right', va='center')
        self.pdf.savefig(f)
        plt.close(f)

    def need(self, h):
        if self.y+h > H-MB:self.new_page()

    def T(self, x, y, s, **kw):
        self.fig.text(x/W, 1-y/H, s, va='top', **kw)

    # Bausteine
    def title_block(self, title, subtitle, meta):
        self.y = 1.3
        self.T(ML, self.y, title, fontsize=20, weight='bold', color=INK)
        self.y += 0.5
        for line in self.wrap(subtitle, 12, TW):
            self.T(ML, self.y, line, fontsize=12, color=INK2)
            self.y += 0.24
        self.y += 0.1
        for line in self.wrap(meta, 8.5, TW):
            self.T(ML, self.y, line, fontsize=8.5, color=INK2)
            self.y += 0.17
        self.y += 0.28

    def heading(self, text, level=1, keep=0.5):
        """keep: Höhe (Zoll) des Folgeinhalts, der mit der Überschrift auf derselben Seite stehen muss."""
        size = {1: 14, 2: 11, 3: 9.5}[level]
        gap_before = {1: 0.28, 2: 0.18, 3: 0.12}[level]
        self.need(gap_before+size/72*1.4+keep)
        self.y += gap_before
        self.T(ML, self.y, text, fontsize=size, weight='bold', color=INK)
        self.y += size/72*1.5
        if level == 1:
            self.fig.add_artist(plt.Line2D([ML/W, 1-MR/W], [1-(self.y-0.04)/H]*2, color=GRID, lw=0.8))
            self.y += 0.06

    def para(self, text, size=9, lead=None, indent=0., color=INK, after=0.08):
        lh = size/72*1.38
        width = TW-indent
        lead_w = self.width(lead+' ', size, 'bold') if lead else 0.
        lines = self.wrap(text, size, width, first_indent=lead_w)
        for i, line in enumerate(lines):
            self.need(lh)
            x = ML+indent
            if i == 0 and lead:
                self.T(x, self.y, lead, fontsize=size, weight='bold', color=color)
                x += lead_w
            self.T(x, self.y, line, fontsize=size, color=color)
            self.y += lh
        self.y += after

    def bullets(self, items, size=9, indent=0.18, marker='•', numbered=False):
        lh = size/72*1.38
        for n, item in enumerate(items, 1):
            lead = None
            if isinstance(item, tuple):lead, item = item
            mark = f'{n}.' if numbered else marker
            lead_w = self.width(lead+' ', size, 'bold') if lead else 0.
            lines = self.wrap(item, size, TW-indent-0.12, first_indent=lead_w)
            self.need(lh*min(len(lines), 2))
            self.T(ML+indent-0.16, self.y, mark, fontsize=size, color=INK2)
            for i, line in enumerate(lines):
                self.need(lh)
                x = ML+indent
                if i == 0 and lead:
                    self.T(x, self.y, lead, fontsize=size, weight='bold', color=INK)
                    x += lead_w
                self.T(x, self.y, line, fontsize=size, color=INK)
                self.y += lh
            self.y += 0.035
        self.y += 0.06

    def formula(self, tex, size=10, note=None):
        self.need(0.42)
        self.T(ML+0.3, self.y+0.02, tex, fontsize=size, color=INK)
        if note:self.T(W-MR, self.y+0.06, note, fontsize=7.5, color=INK2, ha='right')
        self.y += 0.4

    def box(self, title, items, size=8.8):
        lh = size/72*1.4
        wrapped = []
        for lead, text in items:
            lw = self.width(lead+' ', size, 'bold')
            wrapped.append((lead, lw, self.wrap(text, size, TW-0.5, first_indent=lw)))
        h = 0.42+sum(len(w[2])*lh+0.05 for w in wrapped)+0.1
        self.need(h+0.1)
        top = self.y
        self.fig.add_artist(FancyBboxPatch((ML/W, 1-(top+h)/H), TW/W, h/H, boxstyle='round,pad=0,rounding_size=0.008',
                                           transform=self.fig.transFigure, facecolor='#F3F6FA', edgecolor='#C9D6E3', lw=0.8))
        self.T(ML+0.2, top+0.14, title, fontsize=10, weight='bold', color=INK)
        y = top+0.42
        for lead, lw, lines in wrapped:
            for i, line in enumerate(lines):
                x = ML+0.25
                if i == 0:
                    self.fig.text(x/W, 1-y/H, lead, fontsize=size, weight='bold', color=INK, va='top')
                    x += lw
                self.fig.text(x/W, 1-y/H, line, fontsize=size, color=INK, va='top')
                y += lh
            y += 0.05
        self.y = top+h+0.15

    def table(self, header, rows, colw, size=8, align=None):
        lh = size/72*1.35
        colw = np.asarray(colw, dtype=float)
        colw = colw/colw.sum()*TW
        align = align or ['left']*len(header)

        def cells(row, weight):
            return [self.wrap(str(c), size, colw[i]-0.08, weight=weight) or [''] for i, c in enumerate(row)]

        def draw_row(row, weight, rule=True):
            wrapped = cells(row, weight)
            h = max(len(c) for c in wrapped)*lh+0.08
            self.need(h)
            x = ML
            for i, c in enumerate(wrapped):
                for j, line in enumerate(c):
                    if align[i] == 'right':
                        self.T(x+colw[i]-0.04, self.y+0.04+j*lh, line, fontsize=size, weight=weight, color=INK, ha='right')
                    else:
                        self.T(x+0.04, self.y+0.04+j*lh, line, fontsize=size, weight=weight, color=INK)
                x += colw[i]
            self.y += h
            if rule:self.fig.add_artist(plt.Line2D([ML/W, 1-MR/W], [1-self.y/H]*2, color=GRID if weight == 'normal' else INK2, lw=0.6))

        self.need(lh*3)
        self.fig.add_artist(plt.Line2D([ML/W, 1-MR/W], [1-self.y/H]*2, color=INK2, lw=0.8))
        draw_row(header, 'bold')
        for r in rows:draw_row(r, 'normal')
        self.y += 0.15

    def caption(self, text):
        self.fig_no += 1
        self.para(text, size=7.8, lead=f'Abbildung {self.fig_no}.', color=INK2, after=0.16)

    def figure(self, height, draw, caption=None, width=TW):
        cap_h = 0.5 if caption else 0.
        self.need(height+cap_h)
        left = ML+(TW-width)/2
        rect = [left/W, 1-(self.y+height)/H, width/W, height/H]
        draw(self.fig, rect)
        self.y += height+0.08
        if caption:self.caption(caption)

    def image(self, png, max_height, caption=None, max_width=TW):
        img = plt.imread(io.BytesIO(png), format='png')
        h_px, w_px = img.shape[:2]
        width = max_width
        height = width*h_px/w_px
        if height > max_height:
            height, width = max_height, max_height*w_px/h_px

        def draw(fig, rect):
            ax = fig.add_axes(rect)
            ax.imshow(img, interpolation='lanczos')
            ax.axis('off')
        self.figure(height, draw, caption, width=width)

    def close(self):
        self._finish()
        plt.close(self._measure)
        self.pdf.close()


# ----------------------------------------------------------------------------------------------------------------------- Ablaufbilder
NODE = dict(shape='box', style='rounded,filled', fontname='DejaVu Sans', fontsize='11', penwidth='0.8', color='#7A8794', margin='0.15,0.08')
SIM, POL, MOD, NEU = '#DCEBF7', '#FCE9D2', '#DDF2EA', '#EFEFEF'


def g_new(rankdir='TB', **attr):
    return graphviz.Digraph(graph_attr={'rankdir': rankdir, 'dpi': '220', 'fontname': 'DejaVu Sans', 'nodesep': '0.35',
                                        'ranksep': '0.4', 'bgcolor': 'white', 'pad': '0.15', **attr},
                            node_attr=NODE, edge_attr={'fontname': 'DejaVu Sans', 'fontsize': '9.5', 'color': '#55606B',
                                                       'arrowsize': '0.7', 'penwidth': '0.9'})


def diagram_overview():
    g = g_new('TB', ranksep='0.32', nodesep='0.45')
    g.node('prep', 'Vorbereitung (einmal): schlanke olsv-Hülle, s_T,\nAbstandsdeckel, Katalog, Quelltext-Schnappschuss', fillcolor=NEU)
    with g.subgraph(name='cluster_seed') as c:
        c.attr(label='je Seed s = 0 … 11, gleiche Simulator-Saat in beiden Armen', fontname='DejaVu Sans', fontsize='11',
               style='rounded,dashed', color='#9AA5B1', labeljust='l', labelloc='b')
        c.node('bank', 'Bank-Arm\nSimulator ohne Policy\n2.200 Fälle', fillcolor=SIM)
        c.node('pol', 'Policy-Arm\nSimulator + CV/ERM-Policy\n2.200 Fälle', fillcolor=SIM)
        c.node('cv', 'CV/ERM-Policy\n(Entscheidungsregel)', fillcolor=POL)
        c.node('samp', 'Sampler: 14 Prozesse,\n8 olsv-Netze,\n300 Suffixe je Option', fillcolor=MOD)
        c.node('kpi_b', 'Kennzahlen der\n200 bewerteten Fälle', fillcolor=NEU)
        c.node('kpi_p', 'Kennzahlen der\n200 bewerteten Fälle', fillcolor=NEU)
        c.node('pair', 'Paarung je Fallnummer\nGewinn = Bank − Policy', fillcolor=NEU)
        with c.subgraph() as r:
            r.attr(rank='same')
            for n in ('bank', 'pol', 'cv'):r.node(n)
        c.edge('bank', 'pol', style='invis')
        c.edge('pol', 'cv', label=' Wahlpunkt ', dir='both')
        c.edge('cv', 'samp', label=' Prefix, Optionen ', dir='both')
        c.edge('bank', 'kpi_b')
        c.edge('pol', 'kpi_p')
        c.edge('kpi_b', 'pair')
        c.edge('kpi_p', 'pair')
    g.node('agg', 'Mittel über 12 Seeds, SE zwischen Seeds', fillcolor=NEU)
    g.edge('prep', 'bank')
    g.edge('prep', 'pol')
    g.edge('pair', 'agg')
    return g.pipe(format='png')


def diagram_decision():
    g = g_new('TB', ranksep='0.28', nodesep='0.25')
    steps = [
        ('s1', '1  Simulator erreicht ein Entscheidungs-Event (z. B. A_Concept)\nund zieht das nächste Event aus seinen Wahrscheinlichkeiten', SIM),
        ('s2', '2  Ist es eine Option des Punkts? Zulässigkeit prüfen,\nBankwahl festhalten, Bank-Wahrscheinlichkeiten bereitstellen', SIM),
        ('s3', '3  Policy-Pforte: bewerteter Fall? Nachlegen nur 1. Besuch?\nMindestens 2 zulässige Optionen?', POL),
        ('s4', '4  Sampler: neue Saat, 300 Plätze = 10 Masken × 30 Suffixe,\n7 Blöcke je Option → 14 Jobs parallel', MOD),
        ('s5', '5  Je Job: Netz der Option, feste Masken, gleiche Zufallszahlen;\nOptionsabstand ziehen, dann Rest bis Ende oder 100 Events', MOD),
        ('s6', '6  Je Suffix bewerten: T (gedeckelte Restzeit), D (Abweichungen\ndes ganzen Falls), gekürzt?, Länge', MOD),
        ('s7', '7  Bank-Mischung: je Platz die Ziehung der Option,\ndie die Bank dort mit ihren Wahrscheinlichkeiten nähme', POL),
        ('s8', '8  Entscheidungsregel CV/ERM: Ausschluss (epistemisch),\nBewertung (Mittel oder ERM), Auswahl (Zeit unter D ≤ 2)', POL),
        ('s9', '9  Rückgabe: Option → ersetzt die Bankwahl;\nnichts → die Bankwahl bleibt. Audit speichert alles.', SIM),
    ]
    for k, label, color in steps:g.node(k, label, fillcolor=color)
    for a, b in zip(steps, steps[1:]):g.edge(a[0], b[0])
    g.node('x', 'Bank entscheidet\n(Policy gibt nichts zurück)', fillcolor=NEU)
    g.edge('s3', 'x', label=' nein', style='dashed')
    with g.subgraph() as sg:
        sg.attr(rank='same')
        sg.node('s3')
        sg.node('x')
    return g.pipe(format='png')


def diagram_two_step():
    g = g_new('TB', ranksep='0.35', nodesep='0.3')
    g.node('p', 'Prefix bis zum\nEntscheidungs-Event\n(z. B. … A_Concept)', fillcolor=SIM)
    g.node('e1', 'Encoder\n(Encoder-Maske k)', fillcolor=MOD)
    g.node('d1', 'Decoder, 1 Schritt\nunter dem Options-Token:\nAbstand Δt₀ der Option', fillcolor=MOD)
    g.node('p2', 'Prefix + Options-Event\n(Zeiten aus Δt₀)', fillcolor=SIM)
    g.node('e2', 'Encoder\n(dieselbe Maske k)', fillcolor=MOD)
    g.node('d2', 'Decoder zieht Event + Abstand\nje Schritt (Decoder-Maske für\nalle gleich), bis Ende\noder 99 weitere Events', fillcolor=MOD)
    g.node('s', 'Suffix:\nOption, e₁, e₂, …\nmit Abständen', fillcolor=NEU)
    for row in (('p', 'e1', 'd1', 'p2'), ('e2', 'd2', 's')):
        with g.subgraph() as r:
            r.attr(rank='same')
            for n in row:r.node(n)
    for a, b in (('p', 'e1'), ('e1', 'd1'), ('d1', 'p2'), ('e2', 'd2'), ('d2', 's')):g.edge(a, b)
    g.edge('p2', 'e2', constraint='true')
    g.edge('p', 'e2', style='invis')
    return g.pipe(format='png')


# ----------------------------------------------------------------------------------------------------------------------- Diagramme
def style_ax(ax, grid_axis='y'):
    ax.grid(axis=grid_axis, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=7.5)


def chart_grid(leads_rec, draws):
    opts = leads_rec['options']
    idx = np.asarray(leads_rec['sampling']['bank_action_indices'])
    short = [o.split('|')[-1] for o in opts]
    PH, TOP, STEP = 0.78, 0.22, 1.3  # Panelhöhe, Platz für Titel, Abstand der Panels (Zoll)

    def draw(fig, rect):
        l, b, w, h = rect
        top = b+h
        pw = w*W*0.86

        def ax_at(y_in, width=pw, x_in=0.):
            return fig.add_axes([l+x_in/W, top-(y_in+PH)/H, width/W, PH/H])

        vmax = np.percentile(np.concatenate([draws[o]['T'].ravel() for o in opts]), 97)
        panels = [(draws[opts[0]]['T'], f'Option „{short[0]}“ (Regeloption): gezogene Restzeit T je Platz'),
                  (draws[opts[1]]['T'], f'Option „{short[1]}“: gezogene Restzeit T je Platz')]
        for i, (T, title) in enumerate(panels):
            ax = ax_at(TOP+i*STEP)
            im = ax.imshow(T, aspect='auto', cmap='Blues', vmin=0, vmax=vmax, interpolation='nearest')
            ax.set_title(title, fontsize=7.8, loc='left', color=INK, pad=3)
            ax.set_yticks([0, 4, 9], ['k=1', '5', '10'], fontsize=6.5)
            ax.set_xticks([0, 9, 19, 29], ['j=1', '10', '20', '30'], fontsize=6.5)
            for sp in ax.spines.values():sp.set_visible(False)
        cax = fig.add_axes([l+(pw+0.12)/W, top-(TOP+STEP+PH)/H, 0.1/W, (STEP+PH)/H])
        cb = fig.colorbar(im, cax=cax)
        cb.set_label('Restzeit T (Tage)', fontsize=7)
        cb.ax.tick_params(labelsize=6.5)
        cb.outline.set_visible(False)
        from matplotlib.colors import ListedColormap
        ax = ax_at(TOP+2*STEP)
        ax.imshow(idx, aspect='auto', cmap=ListedColormap([C_RULE, C_OTHER]), vmin=0, vmax=1, interpolation='nearest')
        share = 100*np.mean(idx == 0)
        ax.set_title(f'Bank-Mischung: übernommene Ziehung je Platz (blau = „{short[0]}“, orange = „{short[1]}“; '
                     f'{de(share, 0)} % blau bei Bankgewicht {de(100*leads_rec["bank_weights"][opts[0]], 1)} %)',
                     fontsize=7.8, loc='left', color=INK, pad=3)
        ax.set_yticks([0, 4, 9], ['k=1', '5', '10'], fontsize=6.5)
        ax.set_xticks([0, 9, 19, 29], ['j=1', '10', '20', '30'], fontsize=6.5)
        ax.set_xlabel('Suffix j innerhalb des Maskensatzes k', fontsize=7)
        for sp in ax.spines.values():sp.set_visible(False)
    return draw, TOP+2*STEP+PH+0.35


def chart_example(konzept_rec, draws):
    A = 'A_Accepted'
    B = [o for o in konzept_rec['options'] if o != A][0]
    lv = {lab: draws[key]['T'].mean(axis=1) for lab, key in ((A, A), (B, B), ('Bank-Mischung', '__bank__'))}
    contrast = (draws['__bank__']['T']-draws[A]['T']).mean(axis=1)

    def draw(fig, rect):
        l, b, w, h = rect
        ax1 = fig.add_axes([l+0.06, b+0.03, w*0.5-0.08, h-0.06])
        cols = {A: C_RULE, B: C_OTHER, 'Bank-Mischung': C_BANK}
        for i, (lab, v) in enumerate(lv.items()):
            ax1.scatter(v, np.full(10, i)+np.linspace(-0.18, 0.18, 10), s=22, color=cols[lab], edgecolor='white', lw=0.6, zorder=3)
            ax1.plot([v.mean()]*2, [i-0.3, i+0.3], color=INK, lw=1.2, zorder=4)
        ax1.set_yticks(range(3), [A, 'W_Complete\napplication|start', 'Bank-Mischung'], fontsize=7)
        ax1.invert_yaxis()
        ax1.set_xlabel('mittlere Restzeit je Maske (Tage)', fontsize=7.5)
        ax1.set_title('Niveau: jede der 10 Masken einzeln', fontsize=8, loc='left', color=INK)
        style_ax(ax1, 'x')
        ax2 = fig.add_axes([l+w*0.58, b+0.03, w*0.4, h-0.06])
        ax2.axvline(0, color=INK2, lw=0.8)
        ax2.scatter(contrast, np.linspace(-0.25, 0.25, 10), s=26, color=C_RULE, edgecolor='white', lw=0.6, zorder=3)
        ax2.plot([contrast.mean()]*2, [-0.4, 0.4], color=INK, lw=1.4, zorder=4)
        ax2.text(contrast.mean(), -0.48, f'Mittel {de(contrast.mean(), 1)} d', ha='center', fontsize=7, color=INK)
        ax2.set_ylim(0.6, -0.65)
        ax2.set_yticks([])
        ax2.spines['left'].set_visible(False)
        ax2.set_xlabel('Gewinn je Maske: Bank − A_Accepted (Tage)', fontsize=7.5)
        ax2.set_title('Kontrast: gleiche Plätze, gepaart', fontsize=8, loc='left', color=INK)
        style_ax(ax2, 'x')
    return draw, lv, contrast


def chart_seeds(D):
    ps = D['per_seed']
    g = np.array([ps[s]['mean_gain_days'] for s in SEEDS])
    se = np.array([ps[s]['descriptive_paired_case_se_days'] for s in SEEDS])
    dv = np.array([ps[s]['mean_deviation_change'] for s in SEEDS])
    dse = np.array([ps[s]['descriptive_paired_case_se_deviations'] for s in SEEDS])
    summ = D['summary']

    def draw(fig, rect):
        l, b, w, h = rect
        for k, (vals, err, mean, sem, label, col) in enumerate((
                (g, se, summ['mean_gain_days'], summ['se_between_seeds_days'], 'Zeitgewinn gegen Bank (Tage)', C_RULE),
                (dv, dse, summ['mean_deviation_change'], summ['se_between_seeds_deviations'], 'Änderung Abweichungen je Fall', C_ACC))):
            ax = fig.add_axes([l+0.07+k*w*0.5, b+0.06, w*0.5-0.1, h-0.12])
            ax.axhline(0, color=INK2, lw=0.8)
            ax.axhspan(mean-sem, mean+sem, color=col, alpha=0.12, lw=0)
            ax.axhline(mean, color=col, lw=1.2)
            ax.errorbar(SEEDS, vals, yerr=err, fmt='o', ms=4.5, color=col, ecolor=col, elinewidth=0.9, capsize=0, mec='white', mew=0.6)
            ax.set_xticks(SEEDS)
            ax.set_xlabel('Seed', fontsize=7.5)
            ax.set_title(f'{label}\nLinie: Mittel {de(mean, 2 if k == 0 else 3, True)} ± {de(sem, 2 if k == 0 else 3)}',
                         fontsize=8, loc='left', color=INK)
            ax.set_xlim(-0.6, 11.6)
            style_ax(ax)
    return draw


def chart_arms(D):
    w, bank = D['f12'], D['bank']
    arms = [('zztf1_fest100', 'ZZ-TF1, einfache PSP-Policy'), ('cv_zztf1', 'CV/ERM mit ZZ-TF1 (1 Netz)'),
            ('cv_olsv', 'CV/ERM mit olsv (dieser Lauf)'), ('olsv_fest300', 'olsv, einfache PSP-Policy'),
            ('tlsvk_fest300', 'tlsvk (T-Learner kalibriert)'), ('regel', 'feste Regel'), ('olsvcf_fest300', 'olsv + Causal Forest')]
    vals = []
    for key, label in arms:
        series = D['olsv'] if key == 'cv_olsv' else D['zz'] if key == 'cv_zztf1' else w.loc[SEEDS, key]
        gain = bank-series
        vals.append((label, gain.mean(), gain.std(ddof=1)/np.sqrt(12), key == 'cv_olsv'))

    def draw(fig, rect):
        l, b, wd, h = rect
        ax = fig.add_axes([l+wd*0.32, b+0.05, wd*0.6, h-0.07])
        ax.axvline(0, color=INK2, lw=0.8)
        for i, (label, m, s, me) in enumerate(vals):
            col = C_ACC if me else C_RULE
            ax.errorbar(m, i, xerr=s, fmt='o', ms=6 if me else 5, color=col, ecolor=col, elinewidth=1.1, capsize=0, mec='white', mew=0.6)
            ax.text(m+s+0.08, i, f'{de(m, 2, True)} ± {de(s, 2)}', va='center', fontsize=7, color=INK)
        ax.set_yticks(range(len(vals)), [v[0] for v in vals], fontsize=7.5)
        ax.invert_yaxis()
        ax.set_xlim(-0.8, 3.9)
        ax.set_xlabel('Zeitgewinn gegen die Bank (Tage, Mittel über 12 Seeds ± SE zwischen Seeds)', fontsize=7.5)
        style_ax(ax, 'x')
    return draw, vals


def chart_points(D):
    d = D['dec']
    cats = [('Eingriff: Regeloption', 'sel_rule', C_RULE), ('Eingriff: andere Option', 'sel_other', C_OTHER),
            ('Bank vorn (kein Eingriff)', 'bank_best', C_BANK), ('Enthaltung / Fehler', 'abst', '#C9C9C9')]
    tab = {}
    for p in POINTS:
        x = d[d.point == p]
        n = len(x)
        tab[p] = dict(n=n, sel_rule=x.sel_rule.mean(), sel_other=x.sel_other.mean(), bank_best=(x.reason == 'bank_best').mean())
        tab[p]['abst'] = 1-sum(tab[p][k] for k in ('sel_rule', 'sel_other', 'bank_best'))

    def draw(fig, rect):
        l, b, w, h = rect
        ax = fig.add_axes([l+w*0.17, b+0.07, w*0.8, h-0.1])
        for i, p in enumerate(POINTS):
            left = 0
            for name, key, col in cats:
                v = 100*tab[p][key]
                ax.barh(i, v, left=left, color=col, edgecolor='white', lw=1.4, height=0.62, label=name if i == 0 else None)
                if v >= 6:ax.text(left+v/2, i, f'{de(v, 0)} %', ha='center', va='center', fontsize=7, color='white' if col != '#C9C9C9' else INK)
                left += v
        ax.set_yticks(range(4), [f'{SHORT[p]}\n(n = {de_int(tab[p]["n"])})' for p in POINTS], fontsize=7.5)
        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.set_xlabel('Anteil der Entscheidungen (%)', fontsize=7.5)
        ax.legend(ncol=4, fontsize=7, loc='lower center', bbox_to_anchor=(0.45, 1.0), handlelength=1.2, columnspacing=1.2)
        style_ax(ax, 'x')
    return draw, tab


def chart_thresholds(D):
    o = D['opt']

    def draw(fig, rect):
        l, b, w, h = rect
        specs = [(o.epi_cv_T.clip(upper=0.35), 0.3, 'CV_epi,T (korrigiert), alle Optionen', np.linspace(0, 0.35, 36), C_RULE),
                 (o.alea_cv_T.clip(upper=1.2), 0.3, 'CV_alea,T, alle Optionen', np.linspace(0, 1.2, 49), C_RULE),
                 (o.V_D.clip(upper=4.0), 2.0, 'V_D (ERM der Abweichungen), alle Optionen', np.linspace(0, 4, 41), C_RULE)]
        for k, (vals, thr, title, bins, col) in enumerate(specs):
            ax = fig.add_axes([l+0.05+k*w/3, b+0.08, w/3-0.075, h-0.13])
            ax.hist(vals, bins=bins, color=col, edgecolor='white', lw=0.5)
            ax.axvline(thr, color=C_ACC, lw=1.3)
            ax.text(thr, ax.get_ylim()[1]*0.97, 'Schwelle ' if k == 0 else ' Schwelle' if k == 1 else ' Grenze 2', color=C_ACC,
                    fontsize=7, va='top', ha='right' if k == 0 else 'left')
            ax.set_title(title, fontsize=7.8, loc='left', color=INK)
            ax.set_ylabel('Optionen' if k == 0 else '', fontsize=7.5)
            ax.ticklabel_format(axis='y', style='plain')
            style_ax(ax)
    return draw


# ----------------------------------------------------------------------------------------------------------------------- Text
def build():
    D = load()
    S, M, R = D['summary'], D['manifest'], D['reference']
    leads_rec, konzept_rec = example_records()
    leads_draws = example_draws(0, leads_rec['raw_index'])
    konzept_draws = example_draws(0, konzept_rec['raw_index'])
    d, o = D['dec'], D['opt']
    gain_zz = D['zz']-D['olsv']
    rule_gap = D['f12'].loc[SEEDS, 'regel']-D['olsv']
    nonrule = d.groupby('point').nonrule_w.mean()
    bb = d[d.reason == 'bank_best']
    bb_cause = bb.bank_best_cause.value_counts(normalize=True)
    exp_loss = sum((d[(d.point == p) & (d.reason != 'intervene')].nonrule_w.sum()+d[(d.point == p) & d.sel_other].shape[0])*TRUTH[p]
                   for p in POINTS)/(12*200)
    n_dec, n_opt = int(S['counters']['evaluated_decisions']), int(S['counters']['options_evaluated'])
    rates = S['cv_rates']
    share_epi0 = float((o.epi_cv_T == 0).mean())
    share_alea = float((o.alea_cv_T > 0.3).mean())
    share_vd = float((o.V_D > 2).mean())

    doc = Doc(OUT, 'Online-Lauf cv_olsv_12seeds_20261208 · Was er macht')
    doc.title_block('Was der Online-Lauf macht',
                    'CV/ERM-Policy mit den 8 olsv-Netzen (T-Learner je Wahlpunkt und Option) im BPIC17-Simulator, Aufbau F',
                    f'Lauf cv_olsv_12seeds_20261208 · 8. Dezember 2026, 10:55–13:25 · 12 Seeds × 200 bewertete Fälle · '
                    f'{de_int(n_dec)} Entscheidungen · {de_int(n_opt*300)} gezogene Suffixe')
    doc.box('Auf einen Blick', [
        ('Frage.', 'Verkürzt die CV/ERM-Policy die Durchlaufzeit gegenüber dem Verhalten der Bank, wenn sie ihre Vorhersagen aus acht '
                   'getrennten Netzen bezieht (eines je Wahlpunkt und Option)? Und was kostet das an Conformance?'),
        ('Aufbau.', 'Der BPIC17-Simulator spielt je Seed denselben Strom von 2.200 Anträgen zweimal ab: einmal entscheidet überall die '
                    'gelernte Bank (Bank-Arm), einmal fragt er an vier Wahlpunkten die Policy (Policy-Arm). Bewertet werden 200 Fälle '
                    'in der Mitte des Stroms, gepaart nach Fallnummer.'),
        ('Ergebnis.', f'{de(S["mean_gain_days"], 2, True)} ± {de(S["se_between_seeds_days"], 2)} Tage Durchlaufzeit gegen die Bank '
                      f'({de(S["bank_mean_cycle_days"])} → {de(S["policy_mean_cycle_days"])} d); Abweichungen '
                      f'{de(S["mean_deviation_change"], 3, True)} je Fall ({de(S["bank_conformant_pct"], 1)} → '
                      f'{de(S["policy_conformant_pct"], 1)} % konform).'),
        ('Einordnung.', f'Gegen dieselbe Policy mit einem einzigen ZZ-TF1-Netz {de(gain_zz.mean(), 2, True)} ± '
                        f'{de(gain_zz.std(ddof=1)/np.sqrt(12), 2)} d schneller; die feste Regel bleibt '
                        f'{de(rule_gap.mean()*-1, 2)} ± {de(rule_gap.std(ddof=1)/np.sqrt(12), 2)} d vorn (nicht signifikant).'),
        ('Wichtigster Befund.', 'Die Policy wählt beim Eingreifen fast immer die Regeloption. Der Rückstand zur Regel entsteht dort, wo sie '
                                'nicht eingreift („Bank vorn“) und die Bank die langsame Option nimmt. Die drei Schwellen des CV/ERM-Entwurfs '
                                'greifen praktisch nie aus dem Grund, für den sie gedacht sind (Abschnitt 6).'),
    ])
    doc.heading('Inhalt', 2)
    doc.bullets(['Die Bausteine: Simulator, Bank, Wahlpunkte, olsv-Netze, Prozessmodell',
                 'Ablauf eines Seeds: zwei Arme, Paarung, Mittelung',
                 'Eine Entscheidung Schritt für Schritt',
                 'Zwei echte Entscheidungen im Detail',
                 'Ergebnisse',
                 'Was die Schwellen tatsächlich tun',
                 'Grenzen und Haken',
                 'Anhang: Parameter, Dateien, Aufrufe'], numbered=True)

    # 1 Bausteine
    doc.new_page()
    doc.heading('1  Die Bausteine')
    doc.image(diagram_overview(), 3.6, 'Gesamtbild eines Laufs. Blau: Simulator; orange: Policy; grün: Vorhersagemodelle; grau: Auswertung. '
              'Beide Arme laufen gleichzeitig mit derselben Simulator-Saat; nur der Policy-Arm fragt die Policy.')
    doc.heading('1.1  Der Simulator', 2)
    doc.para('Der Simulator (process-simulation-engine) ist ein eigenes, auf dem echten BPIC17-Log gelerntes Modell des Kreditantragsprozesses '
             '(31.509 Fälle, 2016–2017). Er erzeugt Anträge mit Ankunftszeit und Fallattributen (Kreditbetrag, Zweck, Antragsart) und zieht '
             'für jeden Fall Schritt für Schritt das nächste Event (Aktivität und Lifecycle, z. B. „W_Complete application|start“) und die '
             'Zeit bis dahin. Arbeitsschritte („W_…“) brauchen einen Mitarbeiter; im Aufbau F wird er zufällig unter den passenden '
             'Mitarbeitern zugeteilt (Katalog d_oe_zustand_20261115). Fälle teilen sich also Mitarbeiter und beeinflussen sich gegenseitig.')
    doc.para(f'Jede Simulation umfasst {de_int(M["warmup"]+M["online_cases"]+M["cooldown"])} Fälle: {M["warmup"]} zum Einlaufen (Warteschlangen '
             f'und Auslastung bauen sich auf), {M["online_cases"]} bewertete Fälle (Ankunftsnummern {M["warmup"]}–{M["warmup"]+M["online_cases"]-1}) '
             f'und {de_int(M["cooldown"])} zum Auslaufen, damit die bewerteten Fälle bis zu ihrem Ende unter realistischer Last laufen. '
             'Nur die 200 bewerteten Fälle gehen in die Kennzahlen ein, und nur für sie wird die Policy gefragt.')
    doc.heading('1.2  Die Bank', 2)
    doc.para('„Bank“ ist kein weiteres Vorhersagemodell, sondern das Verhalten des Simulators selbst. An jedem Schritt berechnet das '
             'Simulatormodell Wahrscheinlichkeiten für das nächste Event. Steht ein Fall an einem Wahlpunkt (z. B. direkt nach A_Concept) und '
             'zieht der Simulator eine der Optionen, ist das die Bankentscheidung: das, was die echte Bank in dieser Lage typischerweise '
             'getan hat. Erst danach wird die Policy gefragt. Gibt sie nichts zurück, bleibt es bei der Bankwahl; nennt sie eine Option, '
             'ersetzt diese die Bankwahl. Im Bank-Arm greift nie jemand ein.')
    doc.para('Zusätzlich liest die Policy die Bank-Wahrscheinlichkeiten dieser Stelle (die Logits des Simulators) mit. Sie braucht sie '
             'für die „Bank-Mischung“ (Abschnitt 3, Schritt 7). Restzeiten und Abweichungen kommen dagegen ausschließlich aus den olsv-Netzen.')
    doc.heading('1.3  Die vier Wahlpunkte', 2)
    doc.para('Gefragt wird die Policy nur an den vier Kontrollfluss-Punkten des Katalogs. An den Mitarbeiterpunkten entscheidet immer der '
             'Simulator (Zufallszuteilung). „Regeloption“ ist die Option, die die feste Regel im Vergleichsarm „regel“ immer wählt.')
    rows = []
    defs = {'handle_leads': ('W_Handle leads|schedule', 'withdraw (kein Rückruf)', 'start (Rückruf)'),
            'annehmen_bei_konzept': ('A_Concept', 'A_Accepted (annehmen)', 'W_Complete application|start (bearbeiten)'),
            'annehmen_nach_vervollstaendigung': ('W_Complete application|suspend', 'A_Accepted (annehmen)',
                                                 'W_Complete application|resume (weiter bearbeiten)'),
            'angebot_nachlegen': ('O_Created', 'O_Sent (senden)', 'O_Create Offer (weiteres Angebot)')}
    for p in POINTS:
        e, r, a = defs[p]
        rows.append([f'{SHORT[p]} ({p})', e, r, a, f'{de(100*nonrule[p], 0)} %', de_int((d.point == p).sum())])
    doc.table(['Punkt', 'Entscheidungs-Event', 'Regeloption', 'andere Option', 'Bank wählt andere', 'Entsch.'],
              rows, [2.15, 1.7, 1.5, 2.1, 0.9, 0.85], size=7.4, align=['left']*4+['right', 'right'])
    doc.para('Beim Nachlegen fragt die Policy nur beim ersten Besuch eines Falls (spätere Besuche entscheidet die Bank), sonst entstünden '
             'Angebotsschleifen. Erlaubt der Fallzustand nur eine Option, entscheidet ebenfalls die Bank. Die Spalte „Bank wählt andere“ zeigt '
             'den mittleren Bank-Anteil der Nicht-Regeloption: Beim Konzept nimmt die Bank fast immer den langsamen Weg, beim Nachlegen fast '
             'nie. Dort ändert ein Eingriff also kaum etwas.', size=8.6)
    doc.heading('1.4  Die 8 olsv-Netze', 2)
    doc.para('Die Vorhersagen kommen aus acht probabilistischen Suffix-Prädiktoren (U-ED-LSTM: Encoder-Decoder-LSTM mit MC-Dropout), einem je '
             '(Wahlpunkt, Option). Alle acht starten vom fertigen ZZ-TF1 (auf dem echten BPIC17-Log trainiert, mit Ereigniszählern und '
             'Zeit je Event) und wurden danach nur auf den Trainingsfällen weitertrainiert, deren Prefix an genau diesem Options-Event endet '
             '(T-Learner je Option, 22.11.). Danach kam ein Suffix-Verlust hinzu (CRPS der frei gezogenen Restzeit). Kalibriert wurde nicht.')
    doc.bullets([('Option im Encoder.', 'Die Option ist das letzte Event des Prefix; das Netz sagt voraus, wie der Fall nach dieser Option '
                                         'weiterläuft.'),
                 ('Trainingsdaten.', 'Nur der echte Log, ohne die 6.301 Testfälle. Das ist ein Beobachtungslog: Wer welche Option bekam, '
                                     'hat dort die Bank entschieden.'),
                 ('Im Lauf.', f'Eine schlanke Kopie der Hülle ({de(D["slim"]["target_mb"], 0)} MB statt '
                              f'{de_int(D["slim"]["source_mb"])} MB): Der mitgeschleppte Trainingslog ist geleert, die gemeinsame Kodierung '
                              'wird geteilt. Vor dem Lauf geprüft: Alle acht Netze ziehen damit exakt dieselben Suffixe wie das Original.')])
    doc.heading('1.5  Prozessmodell und Abweichungen', 2)
    doc.para('Conformance wird gegen das Referenzmodell BPIC17_ToBe_angepasst.bpmn gemessen. Für eine Aktivitätenfolge berechnet ein Alignment '
             'die Zahl der Abweichungen (Events, die im Modell fehlen oder zu viel sind); „konform“ heißt 0 Abweichungen. Dasselbe Alignment '
             'bewertet in der Policy jedes gezogene Suffix (zusammen mit dem Prefix: D zählt immer den ganzen Fall) und in der Auswertung '
             'jeden fertigen Fall.')

    # 2 Ablauf eines Seeds
    doc.heading('2  Ablauf eines Seeds')
    doc.bullets([
        ('Vorbereitung (einmal).', f'Katalog kopieren, schlanke olsv-Hülle bauen und gegen das Original prüfen, Skala s_T = '
                                    f'{de(R["time_scale_days"])} Tage (mittlere Restzeit beim ersten Besuch der Wahlpunkte, '
                                    f'{de_int(R["time_scale_decisions"])} Entscheidungen aus {de_int(R["cases"])} echten Trainingsfällen) und '
                                    f'Abstandsdeckel je Event-Typ (größter Abstand im Trainingslog, höchstens {de(R["default_gap_cap_days"], 0)} '
                                    'Tage) berechnen, Quelltexte mit Prüfsummen sichern.'),
        ('Zwei Arme starten.', 'Bank-Arm und Policy-Arm laufen gleichzeitig als eigene Prozesse mit derselben Simulator-Saat (Seed 0 … 11). '
                               'Der Policy-Arm startet zusätzlich 14 Rechenprozesse für die Ziehungen.'),
        ('Simulieren.', 'Beide Arme erzeugen dieselben Ankünfte und Fallattribute. Bis zur ersten Entscheidung, bei der die Policy etwas '
                        'anderes wählt als die Bank, sind sie identisch; danach laufen sie auseinander, und zwar auch für andere Fälle '
                        '(gemeinsame Mitarbeiter, gemeinsamer Zufallsstrom der Zuteilung).'),
        ('Kennzahlen.', 'Je Arm für die 200 bewerteten Fälle: Durchlaufzeit (erstes bis letztes Event, Tage), Abweichungen, konform ja/nein.'),
        ('Paaren.', 'Fälle mit gleicher Nummer werden gepaart (Ankunft und Attribute werden geprüft); Gewinn je Fall = Durchlaufzeit Bank − '
                    'Durchlaufzeit Policy; je Seed das Mittel.'),
        ('Diagnose.', 'Je Seed eine Diagnose (Punkt × Modus, Kalibrierung, Gewinne nach erster Intervention).'),
        ('Mitteln.', 'Über die 12 Seeds; als Unsicherheit dient der Standardfehler zwischen den Seeds, weil die Paarung je Fall nach der ersten '
                     'abweichenden Wahl nur noch locker ist (Streuung ~1 Tag je Seed).')], numbered=True)

    # 3 Eine Entscheidung
    doc.heading('3  Eine Entscheidung Schritt für Schritt', keep=6.9)
    doc.image(diagram_decision(), 6.2, 'Ablauf einer einzelnen Entscheidung im Policy-Arm. Blau: Simulator, orange: Policy, grün: Sampler und Netze.',
              max_width=TW*0.82)
    doc.heading('Schritt 1–3: Simulator und Pforte', 2)
    doc.para('Der Simulator steht am Entscheidungs-Event und zieht aus seinen Wahrscheinlichkeiten das nächste Event. Ist es eine Option '
             'des Punkts, liegt eine echte Wahl vor. Er prüft, welche Optionen im Fallzustand zulässig sind (z. B. kein zweiter Start eines '
             'schon offenen Arbeitsschritts), zieht bei einer unzulässigen Bankwahl neu und hält die Bank-Wahrscheinlichkeiten für die Policy '
             'bereit. Die Policy prüft dann: bewerteter Fall, beim Nachlegen erster Besuch, mindestens zwei zulässige Optionen. Sonst gibt sie '
             'nichts zurück, und die Bank entscheidet.')
    doc.heading('Schritt 4–5: Ziehen', 2)
    doc.para(f'Je Entscheidung zieht der Sampler eine neue Saat und je Option 300 Suffixe, angeordnet als K = {M["K"]} Maskensätze × '
             f'J = {M["J"]} Suffixe. Die 300 Plätze werden in {M["draw_splits"]} Blöcke geteilt; bei zwei Optionen sind das 14 Jobs für 14 '
             'Prozesse. Jeder Job lädt das Netz seiner Option und setzt die gemeinsame Saat. Drei Dinge sind über alle Optionen gleich:')
    doc.bullets([('Encoder-Maske je Satz k.', 'Dieselbe Dropout-Maske für Prefix und Prefix mit Options-Event; zehn verschiedene Sätze sollen '
                                             'die epistemische Unsicherheit (Modellunsicherheit) abbilden.'),
                 ('Eine Decoder-Maske.', 'Für alle Sätze, Schritte, Suffixe und Optionen dieselbe, einmal je Entscheidung gezogen.'),
                 ('Zufallszahlen je Ereignis (keyed_noise).', 'Die Zufallszahlen für Event- und Zeitziehung hängen an (Saat, Platz, '
                  'Ereignis, Vorkommen) statt an der Schrittnummer. Deshalb ziehen Option A und B auf demselben Platz möglichst ähnlich, '
                  'und Unterschiede kommen von der Option, nicht vom Zufall.')])
    doc.image(diagram_two_step(), 2.3, 'Ziehung mit Option im Encoder (zwei Schritte). Der Abstand bis zum Options-Event zählt zur Restzeit; '
              'insgesamt höchstens 100 Events einschließlich der Option.')
    doc.heading('Schritt 6: Jedes Suffix bewerten', 2)
    doc.formula(r'$T=\sum_i \min\left(\Delta t_i,\ c(e_i)\right)\ [\mathrm{Tage}],\qquad T_{\mathrm{roh}}=\sum_i \Delta t_i,'
                r'\qquad D=\mathrm{Abweichungen}(\mathrm{Prefix}\oplus\mathrm{Suffix})$')
    doc.para('Δt_i ist der gezogene Abstand vor dem i-ten Suffix-Event, c(e) der Deckel für diesen Event-Typ: der größte Abstand, der im '
             'echten Trainingslog vor einem Event dieses Typs vorkam. Der Deckel wirkt nur auf die Bewertung; das Netz bekommt beim Ziehen den '
             f'ungedeckelten Abstand zurück. Gedeckelt wird oft, aber wenig: {de(100*rates["capped_suffix_rate"], 0)} % der Suffixe haben '
             f'mindestens einen gedeckelten Abstand, im Mittel kostet das {de(rates["mean_capped_days_per_suffix"], 2)} Tage je Suffix. '
             f'Erreicht ein Suffix nach 100 Events kein Ende ({de(100*rates["truncated_suffix_rate"], 2)} %), wird es so bewertet, wie es ist.')
    doc.heading('Schritt 7: Bank-Mischung', 2, keep=1.0)
    doc.para('Für den Vergleich mit „die Bank entscheiden lassen“ wird nichts extra gezogen. Für jeden der 300 Plätze wird zufällig, mit den '
             'Bank-Wahrscheinlichkeiten, die Ziehung von Option A oder B übernommen. Das ergibt eine dritte 10 × 30-Matrix, den Kandidaten '
             '„Bank“. Abbildung 4 zeigt das an einer echten Entscheidung.')
    draw_grid, grid_h = chart_grid(leads_rec, leads_draws)
    doc.figure(grid_h, draw_grid,
               'Die 10 × 30 Plätze einer echten Leads-Entscheidung (Seed 0, erster Fall im Fenster). Oben und Mitte: gezogene Restzeit T '
               'je Platz für die beiden Optionen; dieselben Plätze haben dieselben Masken und Zufallszahlen. Unten: welche der beiden '
               'Ziehungen die Bank-Mischung je Platz übernimmt.')
    doc.heading('Schritt 8: Die Entscheidungsregel (CV/ERM)', 2)
    doc.para('Für jeden Kandidaten (jede Option und die Bank-Mischung) und jede Zielgröße Y ∈ {T, D} liegt eine 10 × 30-Matrix Y_kj vor. Daraus:')
    doc.formula(r'$\mu=\overline{Y},\qquad U_{\mathrm{alea}}=\frac{1}{K}\sum_k \mathrm{Var}_j(Y_{kj}),\qquad '
                r'U_{\mathrm{epi}}=\max\left(0,\ \mathrm{Var}_k(\bar Y_k)-\frac{U_{\mathrm{alea}}}{J}\right)$', size=10)
    doc.formula(r'$\mathrm{CV}_{\mathrm{epi}}=\frac{\sqrt{U_{\mathrm{epi}}}}{|\mu|}\ \ (\mathrm{bei}\ D:\ \max(|\mu|,1)),\qquad '
                r'\mathrm{CV}_{\mathrm{alea}}=\frac{\sqrt{U_{\mathrm{alea}}}}{|\mu|}$', size=10)
    doc.para('U_epi zieht vom Streuen der Maskenmittel den Anteil ab, den schon das Ziehungsrauschen erklärt (30 Suffixe je Maske). Dann drei Phasen:')
    doc.bullets([('Phase 1 – Ausschluss.', 'Eine Option fällt heraus, wenn CV_epi,T > 0,3 oder CV_epi,D > 0,3. Bleibt keine übrig: '
                                           'Enthaltung, die Bank entscheidet.'),
                 ('Phase 2 – Bewertung.', 'Je Zielgröße V = μ, wenn CV_alea ≤ 0,3; sonst das Entropie-Risikomaß (ERM) über alle 300 Werte, '
                                          'das lange Ausläufer stärker gewichtet als der Mittelwert:'),
                 ], numbered=False)
    doc.formula(r'$\mathrm{ERM}_\gamma(Y)=\frac{s}{\gamma}\,\ln\left(\frac{1}{300}\sum_{k,j}\exp\left(\frac{\gamma\,Y_{kj}}{s}\right)\right),'
                r'\qquad \gamma=0{,}2,\quad s_T=21{,}92\ \mathrm{d},\quad s_D=1$', size=10)
    doc.bullets([('Phase 3 – Auswahl.', 'Kandidaten sind die gültigen Optionen plus die Bank-Mischung (die nicht gefiltert wird). Erfüllen '
                                        'Kandidaten V_D ≤ 2, gewinnt unter ihnen das kleinste V_T (Zeitmodus); sonst das kleinste V_D '
                                        '(Conformance-Modus). Bei Gleichstand gewinnt die Bank. Gewinnt die Bank, greift die Policy nicht ein.')])
    doc.heading('Schritt 9: Rückgabe und Audit', 2)
    doc.para('Die gewählte Option ersetzt im Simulator die Bankwahl; die Zeit bis zu diesem Event zieht danach wieder der Simulator, nicht '
             'das Netz. Jede Entscheidung wird mit allen Kennzahlen je Kandidat gespeichert (decisions.json), dazu alle Ziehungen '
             '(draws.npz: T, D, T_roh, gekürzt, gedeckelt, Länge je Platz). Daraus lassen sich andere Entscheidungsregeln später ohne neue '
             'Ziehungen nachrechnen.')

    # 4 Beispiele
    doc.new_page()
    doc.heading('4  Zwei echte Entscheidungen im Detail')
    s_l = leads_rec['summaries']
    ol = leads_rec['options']
    doc.heading(f'Beispiel A: Leads, Fall {leads_rec["case"].split("/")[-1]} (Seed 0), Ergebnis „Bank vorn“', 2)
    doc.table(['Kandidat', 'Bank-gewicht', 'μ_T (Tage)', 'V_T = ERM_T', 'μ_D', 'V_D = ERM_D', 'CV_epi,T', 'CV_epi,D'],
              [[lab, f'{de(100*leads_rec["bank_weights"].get(lab, 1), 1)} %' if lab != '__bank__' else '–',
                de(s_l[lab]['T']['mean']), de(s_l[lab]['V_T']), de(s_l[lab]['D']['mean']), de(s_l[lab]['V_D']),
                de(s_l[lab]['epi_cv_T'], 3), de(s_l[lab]['epi_cv_D'], 3)] for lab in [*ol, '__bank__']],
              [2.2, 0.9, 0.9, 1.0, 0.7, 1.0, 0.8, 0.8], size=7.6, align=['left']+['right']*7)
    doc.bullets([('Phase 1:', 'Keine Option fällt heraus (alle CV_epi ≤ 0,3; „withdraw“ liegt mit 0,292 bei D knapp darunter).'),
                 ('Phase 2:', 'CV_alea,T liegt bei allen um 0,6, also wird für T wie für D das ERM verwendet.'),
                 ('Phase 3:', f'„withdraw“ wäre am schnellsten (V_T {de(s_l[ol[0]]["V_T"])}), verfehlt aber die Grenze: V_D = '
                              f'{de(s_l[ol[0]]["V_D"])} > 2, obwohl im Mittel nur {de(s_l[ol[0]]["D"]["mean"])} Abweichungen gezogen '
                              'wurden. Das ERM bläst die seltenen Fälle mit vielen Abweichungen auf. Unter den zulässigen Kandidaten '
                              f'(„start“ {de(s_l[ol[1]]["V_T"])}, Bank {de(s_l["__bank__"]["V_T"])}) ist die Bank schneller, also kein Eingriff.')])
    s_k = konzept_rec['summaries']
    ok = konzept_rec['options']
    draw_ex, lv, contrast = chart_example(konzept_rec, konzept_draws)
    doc.heading(f'Beispiel B: Konzept, Fall {konzept_rec["case"].split("/")[-1]} (Seed 0), Ergebnis „Eingriff A_Accepted“', 2)
    doc.table(['Kandidat', 'Bank-gewicht', 'μ_T (Tage)', 'V_T = ERM_T', 'μ_D', 'V_D = ERM_D', 'CV_epi,T', 'CV_epi,D'],
              [[lab, f'{de(100*konzept_rec["bank_weights"].get(lab, 1), 1)} %' if lab != '__bank__' else '–',
                de(s_k[lab]['T']['mean']), de(s_k[lab]['V_T']), de(s_k[lab]['D']['mean']), de(s_k[lab]['V_D']),
                de(s_k[lab]['epi_cv_T'], 3), de(s_k[lab]['epi_cv_D'], 3)] for lab in [*ok, '__bank__']],
              [2.2, 0.9, 0.9, 1.0, 0.7, 1.0, 0.8, 0.8], size=7.6, align=['left']+['right']*7)
    doc.para(f'Alle drei Kandidaten erfüllen V_D ≤ 2, also Zeitmodus: A_Accepted hat mit {de(s_k["A_Accepted"]["V_T"])} Tagen das kleinste '
             f'V_T und gewinnt gegen die Bank-Mischung ({de(s_k["__bank__"]["V_T"])} Tage; die Bank hätte zu '
             f'{de(100*konzept_rec["bank_weights"][[x for x in ok if x != "A_Accepted"][0]], 1)} % bearbeitet). Erwarteter Gewinn '
             f'{de(konzept_rec["gain_V_T"])} Tage. Abbildung 5 zeigt, warum der Abstand trotz unsicherer Niveaus belastbar ist.')
    doc.figure(2.3, draw_ex, f'Beispiel B, links: mittlere Restzeit je Maske für jeden Kandidaten (Striche = Mittel). Die Masken sind sich beim '
               f'Niveau uneinig (A_Accepted {de(lv["A_Accepted"].min(), 1)}–{de(lv["A_Accepted"].max(), 1)} Tage). Rechts: derselbe '
               f'Vergleich gepaart je Maske (Bank − A_Accepted auf denselben Plätzen): {int((contrast > 0).sum())} von 10 Masken sehen '
               'A_Accepted vorn. Die Unsicherheit über die Entscheidung ist viel kleiner als die über das Niveau.')

    # 5 Ergebnisse
    doc.heading('5  Ergebnisse', keep=2.9)
    doc.figure(2.3, chart_seeds(D), 'Gewinn je Seed (Punkte, ±1 SE der gepaarten Fälle) und Mittel über 12 Seeds (Linie, Band ±1 SE zwischen '
               'Seeds). Links Durchlaufzeit (positiv = Policy schneller), rechts Abweichungen je Fall (positiv = mehr Abweichungen).')
    draw_arms, vals = chart_arms(D)
    doc.figure(2.5, draw_arms, 'Einordnung gegen frühere Arme auf denselben 12 Seeds und demselben Bank-Arm (Aufbau F). Gewinn gegen die '
               'Bank, Mittel ± SE zwischen Seeds. Die gepaarten Unterschiede zwischen den oberen fünf Armen sind nicht signifikant.')
    doc.table(['Gepaart auf denselben Seeds', 'Unterschied (Tage)', 'Bedeutung'],
              [['cv_olsv gegen cv_zztf1', f'{de(gain_zz.mean(), 2, True)} ± {de(gain_zz.std(ddof=1)/np.sqrt(12), 2)}', 'die 8 Netze helfen deutlich'],
               ['cv_olsv gegen feste Regel', f'{de(rule_gap.mean(), 2, True)} ± {de(rule_gap.std(ddof=1)/np.sqrt(12), 2)}', 'Regel vorn, nicht signifikant'],
               *[[f'cv_olsv gegen {name}', f'{de((D["f12"].loc[SEEDS, key]-D["olsv"]).mean(), 2, True)} ± '
                  f'{de((D["f12"].loc[SEEDS, key]-D["olsv"]).std(ddof=1)/np.sqrt(12), 2)}', 'nicht signifikant']
                 for key, name in (('olsv_fest300', 'olsv (einfach)'), ('olsvcf_fest300', 'olsvcf'), ('tlsvk_fest300', 'tlsvk'))]],
              [2.4, 1.6, 2.6], size=7.8, align=['left', 'right', 'left'])
    draw_pts, tab = chart_points(D)
    doc.figure(2.3, draw_pts, 'Was an den vier Punkten passiert (alle 12 Seeds). „Bank vorn“: Die Bank-Mischung gewinnt Phase 3, die '
               'Policy greift nicht ein.')
    doc.para(f'Wenn die Policy eingreift, nimmt sie zu 95–99 % die Regeloption. Der Rückstand zur Regel entsteht bei „Bank vorn“: Dann wählt '
             f'die Bank am Konzept-Punkt zu {de(100*d[(d.point == "annehmen_bei_konzept") & (d.reason != "intervene")].nonrule_w.mean(), 0)} % '
             f'und nach Vervollständigung zu {de(100*d[(d.point == "annehmen_nach_vervollstaendigung") & (d.reason != "intervene")].nonrule_w.mean(), 0)} % '
             'die langsame Option. Mit der Simulator-Wahrheit je Punkt (Vorteil der Regeloption: Konzept 2,79, nach Vervollständigung 2,40, '
             f'Nachlegen 1,55, Leads 1,32 Tage) erwartet man daraus {de(exp_loss, 2)} Tage Rückstand je Fall; gemessen sind '
             f'{de(-rule_gap.mean(), 2)}. Von den „Bank vorn“-Entscheidungen gehen {de(100*bb_cause.get("D-Grenze", 0), 0)} % auf die '
             f'Grenze V_D ≤ 2 zurück (wie Beispiel A), {de(100*bb_cause.get("Bank-Mischung zeitlich vorn", 0), 0)} % darauf, dass die '
             'Bank-Mischung bei V_T vorn lag.')
    doc.para('Die zusätzlichen Abweichungen kommen laut Modell vom Konzept-Punkt: A_Accepted spart dort Zeit, erzeugt aber Abweichungen. An '
             'den anderen drei Punkten sagt das Modell für die Regeloption leicht weniger Abweichungen voraus. Netto erwartet das Modell für '
             f'die gewählten Eingriffe kaum eine Änderung, gemessen sind {de(S["mean_deviation_change"], 3, True)} je Fall: Die Kosten bei '
             'der Conformance werden unterschätzt.')

    # 6 Schwellen
    doc.heading('6  Was die Schwellen tatsächlich tun', keep=2.8)
    doc.figure(2.2, chart_thresholds(D), 'Verteilung der drei Größen, an denen der CV/ERM-Entwurf Schwellen setzt, über alle bewerteten '
               f'Optionen ({de_int(len(o))}). Werte oberhalb des Achsenendes sind am Rand gesammelt.')
    doc.bullets([('CV_epi > 0,3 (Ausschluss).', f'{de(100*share_epi0, 0)} % der Optionen haben ein korrigiertes CV_epi,T von genau 0; '
                  f'ausgeschlossen werden {de(100*rates["epistemic_exclusion_rate"], 1)} % (fast nur über D). Grund: Ein einzelner Fall streut '
                  'um rund 14 Tage, das Mittel aus 30 Suffixen je Maske also schon durch Zufall um etwa ±2,6 Tage. Genau so stark streuen die '
                  'Maskenmittel; nach Abzug des Ziehungsrauschens bleibt nichts Epistemisches übrig. Zudem setzt der CV die Streuung ins '
                  'Verhältnis zu ~20 Tagen Restzeit. Der Filter ist in diesem Aufbau praktisch blind.'),
                 ('CV_alea > 0,3 (ERM statt Mittel).', f'{de(100*share_alea, 1)} % der Optionen liegen darüber; das ERM ist also immer '
                  'an. Die aleatorische Streuung ist die natürliche Streuung des einzelnen Falls, keine Unsicherheit über die Entscheidung; '
                  'zudem optimiert das ERM etwas anderes als die gemessenen Mittelwerte.'),
                 ('V_D ≤ 2 (Conformance-Grenze).', f'{de(100*share_vd, 1)} % der Optionen liegen darüber; der Zeitmodus gilt in '
                  f'{de(100*rates["time_optimization_rate"], 1)} % der Entscheidungen. Wenn die Grenze greift, dann über das ERM, das seltene '
                  'Fälle mit vielen Abweichungen aufbläst (Beispiel A), und sie verhindert dann eher einen Zeitgewinn.')])
    doc.para('Folge: Die Policy entscheidet in diesem Aufbau im Wesentlichen nach „kleinstes ERM der Restzeit unter Optionen und Bank-Mischung“. '
             'Unsicherheit spielt dabei keine messbare Rolle.')

    # 7 Grenzen
    doc.heading('7  Grenzen und Haken')
    doc.bullets([('Blick in den Simulator.', 'Die Bank-Wahrscheinlichkeiten kommen aus den Logits des Simulators. In einem echten Einsatz gäbe '
                  'es sie nicht; übertragbar wäre, sie aus dem PSP selbst zu nehmen (seine Vorhersage des nächsten Events am Wahlpunkt).'),
                 ('Kurzsichtige Bewertung.', 'Die Netze kennen nur den echten Log; in ihren Suffixen entscheidet stromabwärts die Bank. Online '
                  'entscheidet an späteren Wahlpunkten aber die Policy.'),
                 ('Beobachtungsdaten.', 'Die Optionswirkungen sind aus Entscheidungen der Bank gelernt, nicht aus einem Experiment; '
                  'Confounding ist möglich.'),
                 ('Paarungsrauschen.', 'Nach der ersten abweichenden Wahl laufen die Arme auseinander (Mitarbeiter, Zufallsstrom); je Seed '
                  'streut der Gewinn um etwa 1 Tag. Belastbar ist erst das Mittel über die 12 Seeds.'),
                 ('Simulator-Wahrheit.', 'Alle Ergebnisse gelten im Simulator, der selbst aus dem echten Log gelernt ist und z. B. zu viele späte '
                  'neue Angebote erzeugt.'),
                 ('Deckel und Kürzung.', 'Die Restzeit eines Suffixes ist gedeckelt und nach 100 Events gekürzt; beides betrifft nur die Bewertung, '
                  'nicht den Simulator.')])

    # 8 Anhang
    doc.heading('8  Anhang: Parameter, Dateien, Aufrufe')
    cfg = M['config']
    doc.table(['Parameter', 'Wert'], [
        ['Simulator', 'BPIC17, ohne künstliche Effekte; Katalog Aufbau F (d_oe_zustand_20261115), Zufallszuteilung'],
        ['Fälle je Seed', f'{M["warmup"]} Einlauf + {M["online_cases"]} bewertet + {de_int(M["cooldown"])} Auslauf; Seeds 0–11'],
        ['Netze', 'olsv: 8 Netze je (Wahlpunkt, Option), warm vom ZZ-TF1, Suffix-Verlust, keyed_noise, Option im Encoder'],
        ['Ziehung', f'K = {M["K"]} Encoder-Maskensätze × J = {M["J"]} Suffixe je Option; eine Decoder-Maske je Entscheidung; Horizont '
                    f'{M["horizon"]} Events; {M["workers"]} Prozesse, {M["draw_splits"]} Blöcke je Option'],
        ['Schwellen', f'CV_epi {de(cfg["epi_threshold"], 1)} (korrigiert), CV_alea {de(cfg["alea_threshold"], 1)}, Grenze V_D ≤ '
                      f'{de(cfg["conformance_limit"], 0)}, ERM γ = {de(cfg["gamma"], 1)}, s_T = {de(cfg["time_scale_days"])} d, s_D = 1'],
        ['Rückfall', 'Bank (Simulator) bei Enthaltung, „Bank vorn“, nur einer Option, späteren Nachlegen-Besuchen'],
        ['Laufzeit', '10:55–13:25 (rund 12 Minuten je Seed)'],
    ], [1.3, 5.3], size=7.8)
    doc.table(['Datei / Ordner', 'Inhalt'], [
        ['policies/uncertainty_policy/cv_option_learner.py', 'Sampler mit den 8 Netzen, schlanke Hülle und ihre Prüfung'],
        ['policies/uncertainty_policy/cv_ol_run.py', 'ein Arm (bank oder online) im Simulator'],
        ['policies/uncertainty_policy/cv_ol_pipeline.py', 'Vorbereitung, beide Arme je Seed, Paarung, Diagnose, Mittelung'],
        ['policies/uncertainty_policy/cv_policy.py', 'Entscheidungsregel CV/ERM (unverändert gegenüber cv_zztf1)'],
        ['…/results/cv_olsv_12seeds_20261208/', 'summary_all.md/.json, seed<s>/{bank,online}/ (cases.csv, events.pkl, audit/), '
                                                 'seed<s>/diagnose/, checkpoint/slim.json, manifest.json'],
        ['…/results/launch_cv_olsv/launch.sh', 'Startskript (tmux cv_olsv), pipeline.log'],
        ['results_100k/online_lauf_beschreibung_20261208/bericht.py', 'erzeugt dieses PDF aus den Laufdaten'],
    ], [2.8, 3.8], size=7.6)
    doc.close()
    print(OUT)


if __name__ == '__main__':
    os.chdir(ROOT)
    build()
