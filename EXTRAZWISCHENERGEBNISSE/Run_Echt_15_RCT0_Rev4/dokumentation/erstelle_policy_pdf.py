"""Erstellt die quellengebundene deutsche Dokumentation ohne neue Modellläufe.

Aufruf vom Repository-Root:
MPLCONFIGDIR=/tmp/psp-rev4-pdf process-simulation-engine/.venv/bin/python \
  EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/dokumentation/erstelle_policy_pdf.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
import textwrap

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
import numpy as np

HERE = Path(__file__).resolve().parent
TARGET = HERE.parent
ROOT = TARGET.parents[1]
POL = ROOT / 'prescriptive/policies/uncertainty_policy'
RESULTS = POL / 'results'
MAIN = RESULTS / 'cv4_c90_12seeds_20261208'
PDF = TARGET / 'Policy_Revision04_ausfuehrlich.pdf'
DATE = '14. Dezember 2026'
W, H = 595.276, 841.890
LEFT, RIGHT, TOP, BOTTOM = 49., 49., 100., 59.
WIDTH = W - LEFT - RIGHT
NAVY, TEAL, GOLD = '#133047', '#087e8b', '#d2a645'
INK, MUTED, LIGHT = '#243644', '#617481', '#edf3f5'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'pdf.fonttype': 42,
                     'mathtext.fontset': 'dejavusans', 'axes.unicode_minus': False,
                     'figure.max_open_warning': 30})


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def num(x, n=3, sign=False):
    return format(float(x), ('+' if sign else '') + f'.{n}f').replace('.', ',')


def pct(x, n=1):
    return num(100 * float(x), n) + ' %'


RUNS = [('P90', 'cv4_c90_12seeds_20261208'),
        ('P80', 'cv4_c80_12seeds_20261208'),
        ('P70', 'cv4_c70_12seeds_20261208'),
        ('Nur D', 'cvd_12seeds_20261209'),
        ('Nur T', 'cvt_12seeds_20261209')]
MANIFEST = read(MAIN / 'manifest.json')
CONFIG = read(MAIN / 'config.json')
REF = read(MAIN / 'referenz.json')
CAL = read(MAIN / 'kalibrierung.json')
SUMMARY = {label: read(RESULTS / folder / 'summary_all.json') for label, folder in RUNS}
with (TARGET / 'auswertung_rev4.csv').open() as f:
    OUTPUT_ROWS = list(csv.DictReader(f))
with (TARGET / 'entscheidungen_rev4.csv').open() as f:
    POINT_ROWS = list(csv.DictReader(f))
AUDIT = read(MAIN / 'seed0/online/audit/decisions.json')
EXAMPLES = {reason: next(x for x in AUDIT if x['reason'] == reason and x['point'] == 'annehmen_bei_konzept')
            for reason in ('time_constraint_ok', 'constraint_violated', 'time_only', 'conformance_only')}
ORIGINAL_FILES = sorted([*TARGET.glob('*.png'), *TARGET.glob('*.csv')])
ORIGINAL_HASHES = {str(p.relative_to(ROOT)): sha(p) for p in ORIGINAL_FILES}


def verify_inputs():
    checks = {}
    for relative, digest in MANIFEST['source_sha256'].items():
        snapshot = MAIN / 'source_snapshot' / relative
        current = ROOT / relative
        checks[relative] = {'manifest_sha256': digest, 'snapshot_sha256': sha(snapshot),
                            'current_sha256': sha(current)}
        assert checks[relative]['snapshot_sha256'] == digest
        assert checks[relative]['current_sha256'] == digest
    arms = ['Revision 04 · NB P90', 'Revision 04 · NB P80', 'Revision 04 · NB P70',
            'reine Conformance-Policy', 'reine Zeit-Policy']
    for (label, folder), arm in zip(RUNS, arms):
        summary = SUMMARY[label]
        row = next(r for r in OUTPUT_ROWS if r['arm'] == arm)
        assert len(summary['seeds']) == 12
        for col, key in [('zeitvorteil_tage', 'mean_gain_days'),
                         ('abweichungen_gegen_bank', 'mean_deviation_change'),
                         ('konform_pct', 'policy_conformant_pct')]:
            assert math.isclose(float(row[col]), summary[key], abs_tol=1e-12)
        seed_results = [read(RESULTS / folder / f'seed{i}/summary.json') for i in range(12)]
        assert all(r['cases'] == 200 and r['paired_case_attributes_and_arrivals_verified'] for r in seed_results)
        for field, summary_field in [('mean_gain_days', 'mean_gain_days'),
                                      ('mean_deviation_change', 'mean_deviation_change')]:
            values = np.array([r[field] for r in seed_results])
            assert np.isclose(values.mean(), summary[summary_field])
        values = np.array([r['mean_gain_days'] for r in seed_results])
        assert np.isclose(values.std(ddof=1) / math.sqrt(12), summary['se_between_seeds_days'])
    # Die vier Beispiele anhand der gespeicherten K×J-Rohwerte erneut nachrechnen.
    index = read(MAIN / 'seed0/online/audit/draw_index.json')
    with np.load(MAIN / 'seed0/online/audit/draws.npz') as raw:
        for record in EXAMPLES.values():
            for option, s in record['summaries'].items():
                entry = next(i for i in index if i['raw_index'] == record['raw_index'] and i['variant'] == option)
                for objective, scale in [('T', CONFIG['time_scale_days']), ('D', 1.)]:
                    y = raw[entry['array_prefix'] + '_' + objective]
                    means = y.mean(axis=1)
                    alea = y.var(axis=1, ddof=1).mean()
                    obs = means.var(ddof=1)
                    corr = max(0., obs - alea / y.shape[1])
                    z = .2 * y / scale
                    high = z.max()
                    erm = scale / .2 * (high + np.log(np.exp(z - high).mean()))
                    computed = {'mean': y.mean(), 'U_alea': alea, 'U_epi_obs': obs,
                                'U_epi_corr': corr, 'ERM': erm,
                                'P90': np.sort(y.ravel())[math.ceil(.9 * y.size) - 1]}
                    for key, value in computed.items():
                        assert np.isclose(value, s[objective][key], atol=1e-10), (record['case'], objective, key)
    return checks


CHECKS = verify_inputs()


class Book:
    def __init__(self):
        self.pages = []
        self.md = ['# Funktionsweise der Unsicherheits-Policy – Revision 04',
                   f'Erstellt: {DATE}. Grundlage: lokale Quelltexte und gespeicherte Laufartefakte.\n']
        self.layout = []

    def page(self, title, eyebrow='POLICY-DOKUMENTATION · REVISION 04', subtitle=None):
        self.fig = plt.figure(figsize=(W / 72, H / 72), dpi=100, facecolor='white')
        self.canvas = self.fig.canvas
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set(xlim=(0, W), ylim=(H, 0))
        self.ax.axis('off')
        self.pages.append(self.fig)
        self.ax.text(LEFT, 36, eyebrow, fontsize=8.1, weight='bold', color=TEAL, va='top')
        title_size = 20
        while self.measure(title, title_size, bold=True) > WIDTH:
            title_size -= .25
        self.ax.text(LEFT, 58, title, fontsize=title_size, weight='bold', color=NAVY, va='top')
        self.ax.plot([LEFT, W - RIGHT], [89, 89], color=GOLD, lw=1.5)
        self.y = TOP + 9
        self.md.extend(['\n---\n', f'## {len(self.pages)}. {title}\n'])
        if subtitle:
            self.p(subtitle, size=9.4, color=MUTED)
        return self

    def measure(self, s, size=10.4, bold=False, mono=False):
        prop = FontProperties(family='DejaVu Sans Mono' if mono else 'DejaVu Sans',
                              size=size, weight='bold' if bold else 'normal')
        return self.canvas.get_renderer().get_text_width_height_descent(s, prop, False)[0] * 72 / self.fig.dpi

    def wrap(self, text, width=WIDTH, size=10.4, bold=False, mono=False):
        lines = []
        for paragraph in text.split('\n'):
            line = ''
            for word in paragraph.split():
                trial = f'{line} {word}'.strip()
                if self.measure(trial, size, bold, mono) <= width:
                    line = trial
                    continue
                if line:
                    lines.append(line)
                    line = ''
                while self.measure(word, size, bold, mono) > width:
                    n = 1
                    while n < len(word) and self.measure(word[:n + 1], size, bold, mono) <= width:
                        n += 1
                    lines.append(word[:n])
                    word = word[n:]
                line = word
            lines.append(line)
        return lines

    def need(self, height):
        if self.y + height > H - BOTTOM:
            raise RuntimeError(f'Seite {len(self.pages)} zu voll: y={self.y:.1f}, h={height:.1f}')

    def p(self, text, *, size=10.4, bold=False, color=INK, gap=9, indent=0):
        lines = self.wrap(text, WIDTH - indent, size, bold)
        leading = size * 1.42
        self.need(len(lines) * leading + gap)
        for line in lines:
            self.ax.text(LEFT + indent, self.y, line, fontsize=size, weight='bold' if bold else 'normal',
                         color=color, va='top')
            self.y += leading
        self.y += gap
        self.md.append(text + '\n')

    def h(self, text):
        self.y += 5
        self.p(text, size=12, bold=True, color=NAVY, gap=6)
        self.md[-1] = '### ' + text + '\n'

    def formula(self, mathtext, plain, height=40):
        self.need(height)
        self.ax.add_patch(Rectangle((LEFT, self.y - 3), WIDTH, height - 5, facecolor=LIGHT, edgecolor='none'))
        self.ax.text(LEFT + 12, self.y + (height - 10) / 2, mathtext, fontsize=12.1, color=NAVY, va='center')
        self.y += height + 5
        self.md.append('Formel: ' + plain + '\n')

    def table(self, headers, rows, widths=None, *, size=9.0, highlight=()):
        widths = widths or [WIDTH / len(headers)] * len(headers)
        assert abs(sum(widths) - WIDTH) < .1
        allrows = [headers, *rows]
        for i, row in enumerate(allrows):
            lines = [self.wrap(str(cell), width - 15, size, i == 0) for cell, width in zip(row, widths)]
            height = max(map(len, lines)) * size * 1.37 + 15
            self.need(height)
            fill = NAVY if i == 0 else ('#d9ecee' if i - 1 in highlight else ('#f2f5f7' if i % 2 else '#ffffff'))
            self.ax.add_patch(Rectangle((LEFT, self.y), WIDTH, height, facecolor=fill, edgecolor='none'))
            x = LEFT
            for cell_lines, width in zip(lines, widths):
                for j, line in enumerate(cell_lines):
                    self.ax.text(x + 7, self.y + 7 + j * size * 1.37, line, fontsize=size,
                                 weight='bold' if i == 0 else 'normal', color='white' if i == 0 else INK, va='top')
                x += width
            self.y += height
        self.y += 12
        self.md += ['| ' + ' | '.join(str(c).replace('\n', ' / ') for c in r) + ' |'
                    for r in [headers, ['---'] * len(headers), *rows]]
        self.md.append('')

    def code(self, text, size=9.2):
        lines = textwrap.dedent(text).strip('\n').splitlines()
        height = len(lines) * size * 1.5 + 21
        self.need(height)
        self.ax.add_patch(Rectangle((LEFT, self.y - 2), WIDTH, height, facecolor=LIGHT, edgecolor='none'))
        for i, line in enumerate(lines):
            assert self.measure(line, size, mono=True) <= WIDTH - 20, line
            self.ax.text(LEFT + 10, self.y + 7 + i * size * 1.5, line, fontsize=size,
                         family='DejaVu Sans Mono', color=NAVY, va='top')
        self.y += height + 8
        self.md.extend(['```text', *lines, '```\n'])

    def note(self, text):
        self.p(text, size=8.5, color=MUTED, gap=6)

    def save(self):
        total = len(self.pages)
        with PdfPages(PDF) as pdf:
            pdf.infodict().update(Title='Funktionsweise der Unsicherheits-Policy – Revision 04',
                                  Author='Projektbezogene technische Dokumentation',
                                  Subject='CV4Policy, Run_Echt_15_RCT0_Rev4, Quellcode, Konfiguration und Ergebnisse',
                                  Keywords='PSP, Unsicherheit, CV, ERM, Conformance, Revision 04, BPIC17')
            for i, fig in enumerate(self.pages, 1):
                ax = fig.axes[0]
                ax.plot([LEFT, W - RIGHT], [H - 43, H - 43], color='#d7e0e5', lw=.7)
                ax.text(LEFT, H - 31, 'Run Echt · Revision 04  |  Dokumentation vom 14.12.2026', fontsize=7.6, color=MUTED, va='top')
                ax.text(W - RIGHT, H - 31, f'{i} / {total}', fontsize=7.6, color=MUTED, va='top', ha='right')
                pdf.savefig(fig)
                plt.close(fig)
        (HERE / 'Policy_Revision04_ausfuehrlich.md').write_text('\n'.join(self.md), encoding='utf-8')
        assert ORIGINAL_HASHES == {str(p.relative_to(ROOT)): sha(p) for p in ORIGINAL_FILES}
        evidence = {'documentation_date': '2026-12-14', 'pdf': str(PDF.relative_to(ROOT)), 'pages': total,
                    'main_run': str(MAIN.relative_to(ROOT)), 'source_checks': CHECKS,
                    'csv_summary_and_seed_comparison': 'passed for all 5 policy arms',
                    'raw_draw_recomputation': 'passed for 4 real audit decisions, T and D, both options',
                    'original_result_file_sha256': ORIGINAL_HASHES,
                    'examples': EXAMPLES}
        (HERE / 'quellen_und_pruefung.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'pdf': str(PDF), 'pages': total, 'bytes': PDF.stat().st_size,
                          'input_checks': 'passed'}, ensure_ascii=False))


b = Book()

# 1 – Einstieg
b.page('Wie die Policy entscheidet', eyebrow='AUSFÜHRLICHE TECHNISCHE BESCHREIBUNG', subtitle='CV4Policy · Unsicherheitsbewertung · Risikomaß · Conformance-Nebenbedingung')
b.p('Die in Run_Echt_15_RCT0_Rev4 ausgewertete Policy ist die CV/ERM-Policy Revision 04. '
    'Sie vergleicht mögliche Fortsetzungen eines laufenden Falls und bevorzugt die zeitbeste Option, '
    'solange deren bewertete Conformance-Abweichungen eine historische Grenze nicht überschreiten.', size=13.0, bold=True, gap=17)
b.table(['Pro Entscheidung', 'Entscheidungspunkte', 'Online-Auswertung'],
        [['300 Suffixe je Option\n10 Maskensätze × 30 Ziehungen', '4 Punkte\n8 Optionsnetze', '12 Seeds × 200 Fälle\nje ausgewertetem Arm']],
        widths=[174, 151, WIDTH - 325], size=9.4)
b.h('Der Ablauf in einem Absatz')
b.p('Aus dem beobachteten Prefix erzeugt ein eigenes Netz je Option plausible zukünftige Ereignisse und Zeiten. '
    'Die Policy misst Restzeit und Abweichungen vom Soll-Prozess, zerlegt ihre Streuung in einen Prozess- und einen '
    'Modellanteil und prüft, welche Ziele ausreichend sicher vergleichbar sind. Für jedes Ziel bewertet sie eine '
    'Option entweder mit dem Mittelwert oder mit dem entropischen Risikomaß. Danach entscheidet die Regel aus Revision 04. '
    'Bei Enthaltung setzt die normale Bankentscheidung des Simulators den Fall fort.')
b.h('Was dieses Dokument belegt')
b.p('Die Beschreibung ist auf den gespeicherten Ergebnissen, Konfigurationen und Quellcode-Snapshots aufgebaut. '
    'Sie enthält die exakten Schwellen, vollständige Entscheidungsfälle, zwei ausführliche Beispiele aus dem Audit '
    'sowie die Einordnung der P90-, P80- und P70-Ergebnisse und der beiden reinen Vergleichsvarianten.')
b.note('Stand der zugrunde liegenden Ergebnisse: 9. Dezember 2026. Dokumentation: ' + DATE + '. '
       'Die Ergebnisse wurden nicht neu simuliert; die Zahlen und ausgewählte Rohziehungen wurden nachgerechnet. Quellen: [Q1–Q13].')

# 2 – Lesepfad
b.page('Inhalt und Lesepfad')
toc = [('3', 'Eindeutige Zuordnung zum Ergebnisordner'), ('4', 'Eingaben, Entscheidungspunkte und Optionsnetze'),
       ('5', 'Suffix-Sampling und gemeinsame Zufallszahlen'), ('6', 'Restzeit und Conformance als Zielgrößen'),
       ('7', 'Zerlegung der Unsicherheit'), ('8', 'Kalibrierung der Sicherheitsschwellen'),
       ('9', 'Mittelwert oder entropisches Risikomaß'), ('10', 'Historische Schwellen und die Varianten P90/P80/P70'),
       ('11', 'Vollständige Entscheidungsregel und Gleichstände'), ('12', 'Ablaufdiagramm und Pseudocode'),
       ('13–14', 'Zwei echte Entscheidungen Schritt für Schritt'), ('15', 'Nur ein sicheres Ziel, Enthaltung und Bankrückfall'),
       ('16', 'Simulationsdesign und Auswertungskennzahlen'), ('17–18', 'Ergebnisse und grafische Einordnung'),
       ('19', 'Was das Entscheidungs-Audit zeigt'), ('20', 'Die reinen Zeit- und Conformance-Varianten'),
       ('21', 'Aussagekraft und Grenzen'), ('22', 'Quellcode-Aufrufkette und Nachvollziehbarkeit'),
       ('23–24', 'Quellenverzeichnis und Prüfnachweis')]
b.table(['Seite', 'Inhalt'], toc, widths=[59, WIDTH - 59], size=9.0)
b.note('Lesepfad: Für die Grundidee zuerst Seiten 3–6 und 11–14 lesen. Die mathematischen Details stehen auf '
       'Seiten 7–10, die Ergebnisinterpretation auf Seiten 16–21. Die Quellenverweise [Q…] sind am Ende aufgelöst.')

# 3 – Zuordnung
b.page('Welche Policy ist gemeint?')
b.p('Der angegebene Ergebnisordner enthält exportierte Tabellen und Bilder. Die zugrunde liegenden Online-Läufe '
    'liegen unter prescriptive/policies/uncertainty_policy/results/. Die Zuordnung ist im Exportskript bilder_rev4.py '
    'und in vergleich4.py nachvollziehbar. [Q1, Q2]')
b.table(['Zeile im Export', 'Gespeicherter Lauf unter uncertainty_policy/results/'],
        [[label, folder] for label, folder in RUNS], widths=[80, WIDTH - 80], size=9.2)
b.h('Maßgebliche Implementierung')
b.p('Die Hauptregel steht in cv4_policy.py: CV4Policy.choose → decide_r4 → choose_r4. '
    'Die Kennzahlen werden aus cv2_policy.py importiert. Das erklärt den Dateinamen „cv2“ in der Aufrufkette: '
    'Revision 04 verwendet daraus die gemeinsame Statistik und den Optionssampler, aber ihre eigene Entscheidungsregel. [Q3, Q4]')
b.p('Die Klasse UncertaintyPolicy in policy.py gehört zu einem älteren Verfahren im selben Paket. '
    'Für diesen Ergebnisordner beschreibt CV4Policy die tatsächlich verwendete Regel. '
    'Die späteren v5-Läufe mit elf Netzen und BPIC17_ToBe_angepasst.bpmn sind eigenständige Experimente. '
    'Hier gelten acht olsv-Netze, der Simulator-Aufbau F und BPIC17_ToBe_bank.bpmn. [Q2, Q5, Q6]')
b.h('Quellstand überprüft')
b.p('Für den P90-Hauptlauf wurden alle 19 Einträge aus manifest.json per SHA-256 gegen source_snapshot/ und '
    'die aktuellen Dateien geprüft: alle stimmen überein. Das gespeicherte status.json meldet einen vollständig '
    'beendeten Lauf ohne Quelländerungen während der Ausführung. [Q2]')
b.note('Die Bezeichnung „Run_Echt_15_RCT0_Rev4“ wird als Ordnername übernommen. Die technische Zuordnung erfolgt '
       'über Manifest, Checkpoint und Exportskript; aus „15“ wird keine zusätzliche Trainingskonfiguration abgeleitet.')

# 4 – Schnittstelle
b.page('Eingaben und Entscheidungspunkte')
b.p('Die Engine ruft choose(point, case, options, time, engine) auf. Der Prefix enthält die bisher beobachteten '
    'Events bis einschließlich des Entscheidungsereignisses. Die Policy erhält die aktuell zulässigen Optionen, '
    'den Zeitpunkt und den Fallkontext. Sie wählt eine angebotene Option oder gibt None zurück. [Q3, Q5]')
b.table(['Punkt / Auslöser', 'Optionen des ausgewerteten Laufs'], [
    ['angebot_nachlegen\nO_Created|complete', 'O_Sent (mail and online)\nO_Create Offer'],
    ['annehmen_bei_konzept\nA_Concept|complete', 'W_Complete application|start\nA_Accepted'],
    ['annehmen_nach_vervollstaendigung\nW_Complete application|suspend', 'W_Complete application|resume\nA_Accepted'],
    ['handle_leads\nW_Handle leads|schedule', 'W_Handle leads|withdraw\nW_Handle leads|start'],
], widths=[246, WIDTH - 246], size=9.0)
b.h('Vier Punkte, acht getrennte Netze')
b.p('Die olsv-Hülle enthält für jedes Paar aus Wahlpunkt und Option ein eigenes probabilistisches Suffixnetz. '
    'Bei zwei Optionen je Punkt ergeben sich acht Netze. Es handelt sich um einen T-Learner-Aufbau: '
    'Die Prognose für „annehmen“ stammt aus einem anderen Netz als die Prognose für „weiter bearbeiten“. '
    'Die Netze wurden auf dem echten BPIC17-Log aufgebaut, warm vom ZZ-TF1-Modell gestartet und mit Suffix-Verlust trainiert. '
    'Die Policy aktualisiert ihre Gewichte im Online-Lauf nicht. [Q5, Q6]')
b.p('Der Katalog enthält weitere mögliche Interventionen; für diesen Lauf sind die oben genannten vier '
    'Kontrollflusspunkte aktiv. Mitarbeiter werden im Aufbau F zufällig zugeteilt. '
    'Am Punkt angebot_nachlegen greift die Policy nur beim ersten Besuch eines Falls ein. '
    'An den anderen drei Punkten sind wiederholte Entscheidungen möglich. [Q2, Q5, Q10]')
b.note('Die sichtbaren Optionsnamen im Audit können den Lifecycle „complete“ weglassen; intern verwendet die '
       'Netzzuordnung normalisierte Tokens mit Aktivität und Lifecycle.')

# 5 – Sampling
b.page('Wie die Suffixe entstehen')
b.h('300 Fortsetzungen pro Option')
b.p('Der Optionssampler zieht K = 10 Gruppen mit je J = 30 Prozessfortsetzungen. Das ergibt je Option eine '
    '10×30-Matrix für Restzeiten T und für Abweichungen D. Bei den zwei zulässigen Optionen eines Punkts werden '
    'insgesamt 600 Netzsuffixe ausgewertet. K bezeichnet Maskensätze und nicht die Zahl der acht trainierten Optionsnetze. [Q4–Q6]')
b.p('Die Option wird als zusätzliches letztes Encoder-Event behandelt. Zuerst wird ihr Zeitabstand gezogen, '
    'danach wird der Prefix einschließlich Optionsereignis kodiert und der restliche Suffix erzeugt. '
    'Das erste Event des Suffixes muss der betrachteten Option entsprechen; dies prüft der Sampler ausdrücklich. [Q6]')
b.h('Feste Masken und keyed noise')
b.p('Innerhalb einer Gruppe bleibt die Encoder-Dropout-Maske für ihre 30 Ziehungen gleich. Zwischen den zehn '
    'Gruppen variiert diese Maske. Zusätzlich gibt es je Entscheidung genau eine gemeinsame Decoder-Maske, '
    'die über alle Gruppen, Positionen, Ziehungen und Optionen festgehalten wird. '
    'Die über Gruppen gemessene epistemische Streuung entsteht damit aus dem Encoder, bedingt auf diese Decoder-Maske. [Q6, Q7]')
b.p('Alle Optionen einer Entscheidung erhalten dieselbe Saat und korrespondierende Zufallszahlen für die '
    'Prozessziehung („keyed noise“). Das koppelt ihre Prognosen und erleichtert den Vergleich. '
    'Es macht die Optionsnetze weder identisch noch zu unabhängigen Wiederholungen eines vollständigen Bayes-Modells.')
b.h('Horizont und Zukunftsverhalten')
b.p('Eine Fortsetzung ist auf höchstens 100 Events einschließlich der Option begrenzt. '
    'Wird bis dahin kein EOS erreicht, wird der gezogene Suffix trotzdem bewertet und als gekürzt markiert. '
    'Die Zukunft hinter der aktuellen Option folgt der gelernten Fortsetzung des echten Logs. '
    'Die aktuelle Online-Policy wird innerhalb dieser Suffixe nicht an jedem späteren Wahlpunkt erneut ausgeführt. [Q5, Q6]')
b.note('Der verwendete Sampler kommt aus option_sampler_class() in cv2_policy.py. Er übernimmt die '
       'olsv-Ziehung, erzeugt hier aber keine zusätzliche Bankmischung.')

# 6 – Zielgrößen
b.page('Was T und D genau messen')
b.h('T: vorhergesagte Restzeit ab der Entscheidung')
b.formula(r'$T_{kj}(a)=\sum_{e\in\mathrm{Suffix}_{kj}(a)}\min\{\max(\Delta t_e,0),c_e\}$',
          'T_kj(a) = Summe der auf [0, c_e] begrenzten Zeitabstände des Suffixes, in Tagen.', height=43)
b.p('Gezählt werden die Suffix-Abstände einschließlich des Abstands bis zum Optionsereignis. '
    'Jeder Abstand wird in Tage umgerechnet und beim größten im echten Trainingslog beobachteten Abstand '
    'für diesen Eventtyp gedeckelt. Unbekannte Typen verwenden den globalen Deckel von etwa 136,126 Tagen. '
    'Die Deckel betreffen die Bewertung; sie werden nicht in die weitere Netzgenerierung zurückgespeist. '
    'T_raw hält zusätzlich die Summe ohne obere Deckel fest. [Q6, Q9]')
b.h('D: Alignment-Abweichungen des gesamten Falls')
b.p('Für jeden gezogenen Suffix wird der beobachtete Prefix vorangestellt. Der vollständige Verlauf wird '
    'auf die Aktivitätsebene projiziert: A_* und O_* werden mit Lifecycle complete, W_* mit Lifecycle start '
    'übernommen. Andere Lifecycle-Ereignisse und Sondertokens fallen heraus. '
    'Der Verlauf wird gegen BPIC17_ToBe_bank.bpmn optimal ausgerichtet. [Q6, Q8]')
b.formula(r'$D_{kj}(a)=\left\lfloor\mathrm{Alignmentkosten}(\mathrm{Prefix}+\mathrm{Suffix}_{kj}(a))/10000\right\rfloor$',
          'D_kj(a) = Alignmentkosten(Prefix + Suffix_kj(a)) // 10000.', height=42)
b.p('Ein sichtbarer Log- oder Modellzug kostet standardmäßig 10.000, ein stiller Modellübergang 1. '
    'Die Ganzzahldivision liefert die verwendete Abweichungszahl. Verwendet wird der exakte Dijkstra-Algorithmus '
    'ohne Heuristik. Für eine Spur gilt ein Zeitlimit von 120 Sekunden; ein Überschreiten wird zum Ziehfehler. [Q8]')
b.note('D ist weder ausschließlich die Zahl neuer Fehler ab jetzt noch eine Konformitätswahrscheinlichkeit. '
       'Bereits beobachtete Abweichungen wirken über den Prefix mit. In der Online-Auswertung bedeutet „konform“: D = 0.')

# 7 – Varianzzerlegung
b.page('Wie Unsicherheit zerlegt wird')
b.p('Für eine Option und ein Ziel Y ∈ {T, D} liegen Werte Y_kj vor. '
    'k indiziert die zehn Encoder-Maskensätze, j die 30 Prozessziehungen darunter. '
    'components() berechnet folgende Stichprobenkennzahlen mit ddof = 1. [Q4]')
b.formula(r'$m_k=\frac{1}{J}\sum_{j=1}^{J}Y_{kj},\qquad \mu=\frac{1}{K}\sum_{k=1}^{K}m_k$',
          'm_k = Mittel der J Ziehungen unter Maske k; μ = Gesamtmittel.', height=44)
b.formula(r'$U_{\mathrm{alea}}=\frac{1}{K}\sum_{k=1}^{K}\mathrm{Var}_{j}(Y_{kj}),\quad U_{\mathrm{epi,obs}}=\mathrm{Var}_{k}(m_k)$',
          'U_alea = mittlere Varianz innerhalb der Gruppen; U_epi,obs = Varianz der Gruppenmittel.', height=45)
b.formula(r'$U_{\mathrm{epi,corr}}=\max\left(0,\ U_{\mathrm{epi,obs}}-\frac{U_{\mathrm{alea}}}{J}\right)$',
          'U_epi,corr = max(0, U_epi,obs − U_alea/J).', height=44)
b.p('Die Gruppenmittel streuen auch wegen der endlichen 30 Prozessziehungen. Der Abzug U_alea/J '
    'korrigiert diesen Monte-Carlo-Anteil. Ein negativer Schätzwert wird auf null gesetzt. '
    'Null bedeutet deshalb, dass nach dieser Korrektur kein positiver Modellanteil übrig bleibt; '
    'es belegt keine fehlerfreie Prognose.')
b.formula(r'$S_T=\frac{\sqrt{U_{\mathrm{epi,corr},T}}}{|\mu_T|},\qquad S_D=\sqrt{U_{\mathrm{epi,corr},D}}$',
          'S_T = korrigierte epistemische Standardabweichung / |mittlere Restzeit|; S_D = korrigierte epistemische Standardabweichung von D.', height=47)
b.p('Zeit wird relativ zur mittleren Restzeit beurteilt, Conformance in absoluten Abweichungseinheiten. '
    'Im Code ist S_T = 0 gesetzt, falls μ_T = 0. Die Option gilt für ein Ziel als sicher, '
    'wenn S_T ≤ τ_T bzw. S_D ≤ τ_D ist.')
b.note('Die Bezeichnung „sicher“ ist hier ein technisches Filterprädikat. Bewertet wird die Stabilität des '
       'verwendeten Prognoseverfahrens, einschließlich seiner festgelegten Maskenarchitektur.')

# 8 – Kalibrierung
b.page('Woher die Sicherheitsschwellen kommen')
b.p('Revision 04 übernimmt die Kalibrierung aus der Vorbereitung von Revision 03, mit demselben Bank-Soll-Modell '
    'wie im Online-Lauf. Die Werte werden vor dem Lauf eingefroren. [Q2, Q9]')
b.table(['Parameter', 'Gespeicherter Wert', 'Bedeutung'], [
    ['τ_T', num(CONFIG['tau_T'], 9), 'Grenze für relative epistemische Zeitstreuung'],
    ['τ_D', num(CONFIG['tau_D'], 9), 'Grenze für absolute epistemische D-Streuung'],
    ['Referenzziehungen', '50 × 100 je Option', 'Zusätzliche Maskengruppen; gekoppelte Prozesszufallszahlen'],
    ['Toleranz / Ziel', 'T: ±10 %; D: ±0,25\nZielabdeckung 75 %', 'Streuung der Referenz-Gruppenmittel um ihr Gesamtmittel'],
], widths=[108, 132, WIDTH - 240], size=9.0)
b.h('Verfahren')
b.p('Es gibt 200 historische Entscheidungen mit Referenzziehungen, je 50 an einem Punkt. '
    'Die Rollen trennen 120 Kalibrier- und 80 Validierungsentscheidungen; mit zwei Optionen entstehen '
    '240 bzw. 160 Optionsbewertungen. Die produktive Schätzung verwendet 10×30 Ziehungen. '
    'Die größere Referenz verwendet weitere 50 Maskengruppen mit je 100 inneren Ziehungen.')
b.p('Für jede Option wird die Abdeckung C als Anteil der 50 Referenz-Gruppenmittel im Toleranzband '
    'um das Referenz-Gesamtmittel gemessen. choose_tau() nimmt die größte beobachtete S-Schwelle, '
    'für die die mittlere Abdeckung der akzeptierten Kalibrieroptionen mindestens 0,75 beträgt. '
    'Die Validierung prüft diese festgehaltene Schwelle. Split-Half-Kennzahlen dienen der Rauschdiagnose. [Q9]')
b.table(['Ziel', 'Validierung: akzeptiert', 'Mittlere Abdeckung akzeptierter Optionen'], [
    ['T', pct(CAL['validation_T']['acceptance_rate'], 3), pct(CAL['validation_T']['mean_coverage_accepted'], 3)],
    ['D', pct(CAL['validation_D']['acceptance_rate'], 3), pct(CAL['validation_D']['mean_coverage_accepted'], 3)],
], widths=[45, 160, WIDTH - 205], size=9.0)
b.note('Diese Abdeckung vergleicht Modellziehungen mit einer größeren Modellreferenz. Sie ist keine '
       'Validierung gegen die tatsächlich eingetretenen Outcomes und keine Garantie, dass jede einzelne '
       'Entscheidung eine 75-%-Sicherheitswahrscheinlichkeit besitzt. Die zusätzlichen 1.000 „kritisch“-Entscheidungen '
       'in kalibrierung.json gehören zur früheren Revision-03-Analyse; deren q_crit wird von Revision 04 nicht benutzt.')

# 9 – ERM
b.page('Mittelwert oder entropisches Risikomaß')
b.p('Für jede Option und jedes Ziel berechnet summarize_option() ein historisch ausgelöstes Risikomaß. '
    'Die 300 Werte werden hierfür gemeinsam betrachtet. P90 ist das empirische Invers-CDF-Quantil '
    'mit Rang ceil(0,9×300) = 270, also der 270. sortierte Wert. [Q4]')
b.formula(r'$\mathrm{ERM}_{\gamma,s}(Y)=\frac{s}{\gamma}\log\left(\frac{1}{N}\sum_{n=1}^{N}e^{\gamma Y_n/s}\right)$',
          'ERM_(γ,s)(Y) = (s/γ) · log(Mittel(exp(γ·Y/s))); N = KJ = 300.', height=51)
b.p('γ = 0,2 ist positiv. Hohe Verluste erhalten dadurch mehr Gewicht als im einfachen Mittelwert. '
    'Die Implementierung nutzt logsumexp zur numerisch stabilen Berechnung. Für T gilt '
    's_T = 21,916021790 Tage, die mittlere historische Restzeit beim ersten Besuch je Fall und Kontrollflusspunkt. '
    'Für D gilt s_D = 1. Der resultierende Wert hat wieder die Einheit des Ziels. [Q4, Q6, Q9]')
b.formula(r'$V_Y(a)=\mathrm{ERM}(Y_a)\ \mathrm{falls}\ P90(Y_a)>q_{Y,\mathrm{hist}}(p);\quad \mathrm{sonst}\ V_Y(a)=\mu_Y(a)$',
          'Wenn P90(Y_a) > q_Y,hist(p): V_Y(a) = ERM(Y_a); andernfalls V_Y(a) = μ_Y(a).', height=43)
b.h('Auslösen und Entscheiden sind verschiedene Schritte')
b.p('Die historische P90-Schwelle entscheidet nur darüber, ob für diese Option und dieses Ziel der Mittelwert '
    'oder ERM verwendet wird. Sie vergleicht nicht unmittelbar die Optionen. '
    'Ein Gleichstand mit der historischen Schwelle aktiviert ERM nicht: Der Code verlangt strikt „>“. '
    'Zwei Optionen derselben Entscheidung können deshalb unterschiedliche Bewertungsmethoden verwenden.')
b.p('Die epistemische Prüfung und der ERM-Schalter haben verschiedene Aufgaben: Die erste fragt, '
    'ob ein Ziel ausreichend stabil beurteilt werden kann. Der zweite bewertet die verlustreiche Seite '
    'der prognostizierten Verteilung stärker. ERM wird über alle gezogenen Werte berechnet; '
    'seine Bezeichnung als aleatorische Bewertung bedeutet keine zusätzliche rechnerische Isolation '
    'eines rein aleatorischen Arrays.')
b.note('ERM bezeichnet hier das entropische Risikomaß, nicht „Empirical Risk Minimization“. '
       'Die Policy minimiert V_T bzw. V_D. Sie minimiert in diesem Lauf kein gewichtetes T-plus-D-Gesamtziel.')

# 10 – Referenzen
b.page('Drei verschiedene Arten von Schwellen')
b.table(['Schwelle', 'Wofür sie verwendet wird', 'Verhalten über P90/P80/P70'], [
    ['τ_T und τ_D', 'Epistemische Entscheidungsberechtigung', 'Unverändert'],
    ['q_T,hist und q_D,hist', 'ERM-Schalter je Option und Ziel', 'Unverändert; immer historisches P90'],
    ['q_constraint', 'Nebenbedingung der zeitbesten Option', 'P90 → 2; P80 → 1; P70 → 0'],
], widths=[112, 204, WIDTH - 316], size=9.0)
b.h('Eingefrorene historische Referenzwerte')
names = {'angebot_nachlegen': 'Nachlegen', 'annehmen_bei_konzept': 'Konzept',
         'annehmen_nach_vervollstaendigung': 'Nach Vervollständigung', 'handle_leads': 'Leads'}
b.table(['Punkt', 'Trainingsbesuche', 'q_T,hist (Tage)', 'q_D,hist'],
        [[names[p], str(h['n']), num(h['q_T'], 6), num(h['q_D'], 0)] for p, h in REF['historical'].items()],
        widths=[169, 112, 126, WIDTH - 407], size=9.0)
b.p('Die Historie stammt aus den Trainingsbesuchen des echten Logs; die 6.301 zurückgehaltenen Testfälle '
    'sind ausgeschlossen. T_hist ist die beobachtete Restzeit nach dem Entscheidungsereignis. '
    'D_hist ist die Abweichungszahl des vollständigen historischen Falls gegen das Bank-Soll-Modell. '
    'Die D-Verteilungen werden je Punkt über Trainingsbesuche gebildet. Bei Punkten mit Wiederholungen '
    'kann ein Fall dadurch mehrfach eingehen. [Q9]')
b.formula(r'$q_{\mathrm{constraint}}(p)=D^{\mathrm{hist}}_{(\lceil r n_p/100\rceil)}$',
          'q_constraint(p) = historische D-Abweichungszahl am Rang ceil(r · n_p / 100).', height=41)
b.p('nearest_rank_from_distribution() bestimmt dieses Quantil aus den gespeicherten D-Häufigkeiten. '
    'Bei r = 90, 80 und 70 ergeben sich an allen vier Punkten die Werte 2, 1 und 0. '
    'Bei P80 und P70 bleibt q_D,hist für den ERM-Schalter weiterhin 2. '
    'Eine niedrigere Nebenbedingung ändert also weder die Modelle noch die ERM-Aktivierung. [Q2–Q4]')
b.note('„Dynamische Nebenbedingung“ bedeutet hier: Die Vorhersage wird bei jedem neuen Prefix geprüft. '
       'Die historische Grenze selbst wird während eines Laufs nicht nachgelernt.')

# 11 – Regel
b.page('Die vollständige Entscheidungsregel')
b.p('Für ein Ziel müssen alle aktuell zulässigen Optionen sicher sein. Eine unsichere Option entzieht '
    'der Policy das Recht, dieses Ziel für die Wahl zu verwenden. Es werden nicht bloß unsichere Optionen '
    'aus der Kandidatenliste entfernt. [Q3]')
b.formula(r'$\mathrm{can\_T}=\bigwedge_{a} (S_T(a)\leq\tau_T),\qquad\mathrm{can\_D}=\bigwedge_{a}(S_D(a)\leq\tau_D)$',
          'can_T = alle Optionen sicher bei T; can_D = alle Optionen sicher bei D.', height=39)
b.table(['can_T', 'can_D', 'Modus', 'Wahl'], [
    ['ja', 'ja', 'T_with_D_constraint', 'Zeitbeste Option, falls V_D(a_T) ≤ q; sonst D-beste Option'],
    ['ja', 'nein', 'T_only', 'Kleinstes V_T; keine D-Nebenbedingung'],
    ['nein', 'ja', 'D_only', 'Kleinstes V_D'],
    ['nein', 'nein', 'abstain', 'None; Bankentscheidung bleibt bestehen'],
], widths=[46, 46, 151, WIDTH - 243], size=8.9)
b.h('Beide Ziele beurteilbar')
b.p('Zuerst wird a_T mit dem kleinsten V_T ermittelt. Bei einem exakten Gleichstand entscheidet '
    'das kleinere V_D. Parallel wird a_D mit dem kleinsten V_D ermittelt; hier löst das kleinere V_T '
    'einen Gleichstand. Ist V_D(a_T) ≤ q_constraint, wird a_T gewählt. '
    'Andernfalls wird a_D gewählt. Ein verbleibender Gleichstand führt zur Bank. [Q3]')
b.h('Die Nebenbedingung ist keine harte Machbarkeitsgarantie')
b.p('Nach einem Verstoß wird die D-beste Option gewählt, auch wenn deren V_D ebenfalls über q liegt. '
    'Es folgt kein zweiter Grenztest und kein zwingender Rückfall zur Bank. '
    'In den Modi T_only und D_only ist jeweils nur das eine Ziel entscheidungsberechtigt; '
    'ein Gleichstand darin wird nicht mit dem unsicheren anderen Ziel aufgelöst.')
b.note('Gleichstände werden mit exakter numerischer Gleichheit geprüft; eine Epsilon-Toleranz ist in '
       'choose_r4 nicht vorgesehen. „Zeitbeste“ und „D-beste“ beziehen sich stets auf V, also auf '
       'Mittelwert oder ERM je nach Schalter.')

# 12 – Diagramm
b.page('Vom Prefix zur ausgeführten Option')
def box(x, y, width, height, text, color=LIGHT):
    b.ax.add_patch(FancyBboxPatch((x, y), width, height, boxstyle='round,pad=3,rounding_size=6',
                                 facecolor=color, edgecolor='#c7d7de', lw=.7))
    b.ax.text(x + width / 2, y + height / 2, text, ha='center', va='center', fontsize=9.5,
              color='white' if color == NAVY else INK, linespacing=1.4)

def arrow(start, end):
    b.ax.add_patch(FancyArrowPatch(start, end, arrowstyle='-|>', mutation_scale=11, lw=1.1, color=TEAL))

cx = W / 2
box(LEFT + 50, 116, WIDTH - 100, 45, 'Prefix + zulässige Optionen', NAVY)
arrow((cx, 164), (cx, 184))
box(LEFT + 50, 187, WIDTH - 100, 52, 'Je Option: 10 × 30 Suffixe\nT und D bewerten; Sicherheit und V bestimmen')
arrow((cx, 242), (cx, 262))
box(LEFT + 108, 265, WIDTH - 216, 37, 'can_T und can_D bestimmen', '#d9ecee')
branches = [(LEFT, 'beide', 'a_T bestimmen\nV_D(a_T) ≤ q?\nja: a_T / nein: a_D'),
            (LEFT + 130, 'nur T', 'kleinstes V_T\nGleichstand → Bank'),
            (LEFT + 260, 'nur D', 'kleinstes V_D\nGleichstand → Bank'),
            (LEFT + 390, 'keines', 'None\nBank entscheidet')]
for x, label, content in branches:
    x = min(x, W - RIGHT - 108)
    arrow((cx, 305), (x + 54, 347))
    b.ax.text(x + 54, 336, label, fontsize=9, color=TEAL, weight='bold', ha='center')
    box(x, 351, 108, 91, content)
b.y = 465
b.md.append('Ablaufdiagramm: Prefix → Optionssuffixe → Kennzahlen und V → can_T/can_D → einer der vier Modi.\n')
b.code('''
    summaries = summarize_option(draws)  # je Option
    can_T = all(s.secure_T for s in summaries)
    can_D = all(s.secure_D for s in summaries)
    if can_T and can_D:
        a_T = argmin_lex(V_T, V_D)
        a_D = argmin_lex(V_D, V_T)
        return a_T if V_D[a_T] <= q else a_D
    if can_T: return unique_argmin(V_T)
    if can_D: return unique_argmin(V_D)
    return None
''', size=9.2)
b.note('Vereinfachter Pseudocode; die Behandlung unaufgelöster Gleichstände, Ziehfehler und Besuchsregeln '
       'steht auf Seiten 11 und 15. Die Bankwahl wird erst nach der internen Entscheidung fürs Audit gelesen. [Q3, Q4]')

# 13 – Beispiel 1
b.page('Audit-Beispiel 1: Die Zeitoption bleibt')
r = EXAMPLES['time_constraint_ok']
b.p('Originalentscheidung: Seed 0, Application_703, Punkt annehmen_bei_konzept, erster Besuch, '
    'raw_index = 2. Zwei Optionen: regulär weiterbearbeiten oder direkt A_Accepted. '
    'Alle folgenden Zahlen stammen aus dem gespeicherten Audit; die Rohmatrizen wurden nachgerechnet. [Q11]')
rows = []
for option, label in [('W_Complete application|start', 'Weiterbearbeiten'), ('A_Accepted', 'Direkt annehmen')]:
    s = r['summaries'][option]
    rows.append([label, num(s['T']['mean']), num(s['T']['V']), num(s['D']['mean']), num(s['D']['V']), num(s['D']['S'])])
b.table(['Option', 'μ_T (d)', 'V_T (d)', 'μ_D', 'V_D', 'S_D'], rows,
        widths=[126, 74, 74, 66, 75, WIDTH - 415], size=9.0, highlight=(1,))
b.h('1. Beide Ziele dürfen entscheiden')
b.p('S_T ist für beide Optionen nach der Varianzkorrektur 0. S_D beträgt 0,120 bzw. 0,151. '
    'Damit liegen alle vier Sicherheitswerte unter τ_T = 0,140547 und τ_D = 0,432162. '
    'Es gilt can_T = can_D = wahr; der Modus ist T_with_D_constraint.')
b.h('2. ERM wird für beide Ziele und beide Optionen aktiv')
b.p('Die P90-Restzeiten betragen 38,156 bzw. 35,935 Tage und überschreiten q_T,hist = 35,805855. '
    'Die P90-Abweichungen betragen 3 bzw. 4 und überschreiten q_D,hist = 2. '
    'Deshalb vergleicht die Policy hier durchgängig ERM-Werte, nicht die reinen Mittelwerte.')
b.h('3. Die schnellere Option erfüllt die Nebenbedingung')
b.p('A_Accepted hat mit V_T = 20,126 Tagen den kleineren Zeitwert. '
    'Ihr D-Wert beträgt V_D = 1,882 ≤ 2. Die Policy wählt A_Accepted, '
    'obwohl Weiterbearbeiten den kleineren D-Wert von 1,130 besitzt. '
    'Der Grund im Audit lautet time_constraint_ok.')
b.p('Die Bank hatte für dieselbe Entscheidung Weiterbearbeiten gezogen. '
    'Hier gilt somit OVERRIDE und changed_simulator_choice = wahr. '
    'Der prognostizierte Zeitunterschied der V-Werte beträgt rund 1,710 Tage; '
    'er ist eine Modellbewertung, kein bereits gemessener Vorteil dieses Einzelfalls.')
b.note('Gleiche gespeicherte Ziehungen, hypothetisch q = 1: Die Policy würde Weiterbearbeiten wählen, '
       'obwohl dessen V_D = 1,130 ebenfalls über 1 liegt. Das illustriert den fehlenden zweiten Grenztest. '
       'Dies ist eine Rechnung mit denselben Ziehungen und kein nachträglicher P80-Online-Lauf.')

# 14 – Beispiel 2
b.page('Audit-Beispiel 2: Conformance entscheidet')
r = EXAMPLES['constraint_violated']
b.p('Originalentscheidung: Seed 0, Application_709, Punkt annehmen_bei_konzept, erster Besuch, '
    'raw_index = 11. Auch hier sind beide Ziele für alle Optionen epistemisch sicher. [Q11]')
rows = []
for option, label in [('W_Complete application|start', 'Weiterbearbeiten'), ('A_Accepted', 'Direkt annehmen')]:
    s = r['summaries'][option]
    rows.append([label, num(s['T']['mean']), num(s['T']['V']), num(s['D']['mean']), num(s['D']['V'])])
b.table(['Option', 'μ_T (d)', 'V_T (d)', 'μ_D', 'V_D'], rows,
        widths=[145, 88, 88, 88, WIDTH - 409], size=9.1, highlight=(0,))
b.h('Die Rechnung der Unsicherheit für T bei A_Accepted')
b.formula(r'$U_{\mathrm{epi,corr},T}=8{,}796277-198{,}185208/30=2{,}190103$',
          'U_epi,corr,T = 8,796277 − 198,185208/30 = 2,190103.', height=41)
b.formula(r'$S_T=\sqrt{2{,}190103}/22{,}842497=0{,}064787 < 0{,}140547$',
          'S_T = sqrt(2,190103) / 22,842497 = 0,064787 < τ_T.', height=41)
b.p('Für D derselben Option ergibt sich U_epi,corr,D = 0,133395 − 3,669770/30 = 0,011069; '
    'S_D = 0,105211 < τ_D. Die Option ist damit in beiden Zielen „sicher“ im Sinn des Filters.')
b.h('Warum trotz kleinerem D-Mittelwert als 2 nicht angenommen wird')
b.p('A_Accepted ist zeitbest: V_T = 23,805 < 25,789 Tage. '
    'Die P90-Abweichung ist aber 5 > q_D,hist = 2, sodass ERM aktiv ist. '
    'Obwohl μ_D = 1,850 < 2 gilt, liegt der maßgebliche Wert V_D = 2,297 über der Nebenbedingung. '
    'Die Policy wählt deshalb Weiterbearbeiten mit V_D = 1,555. '
    'Der Grund lautet constraint_violated, das aktive Ziel D.')
b.p('Die Bank hatte ebenfalls Weiterbearbeiten gezogen. Das Audit kennzeichnet die Auswahl als OVERRIDE, '
    'weil die Policy eine explizite Option zurückgibt. changed_simulator_choice ist trotzdem falsch: '
    'Die tatsächlich ausgeführte Option ändert sich hier nicht.')

# 15 – Randfälle
b.page('Ein sicheres Ziel und der Bankrückfall')
b.h('Echtes Beispiel: Nur D ist sicher')
b.p('Application_806, Seed 0, raw_index = 197: Bei Weiterbearbeiten beträgt S_T = 0,151495 und liegt '
    'über τ_T = 0,140547. Damit ist can_T falsch, obwohl die andere Option bei T sicher ist. '
    'Beide Optionen sind bei D sicher. Der Modus D_only wählt Weiterbearbeiten mit V_D = 1,173 '
    'gegenüber 2,410 für A_Accepted. Das Zeitkriterium ist nicht entscheidungsberechtigt. [Q11]')
b.h('Echtes Beispiel: Nur T ist sicher')
b.p('Application_741, Seed 0, raw_index = 68: S_D von A_Accepted beträgt 0,475670 und überschreitet '
    'τ_D = 0,432162. Bei T sind beide Optionen sicher. Der Modus T_only wählt A_Accepted '
    'mit V_T = 20,201 gegenüber 22,427 Tagen. Die D-Nebenbedingung wird nicht geprüft, '
    'obwohl der auditierte V_D-Wert von A_Accepted mit 2,175 über q = 2 liegt. [Q11]')
b.h('Wann None zurückgegeben wird')
b.table(['Situation', 'Verhalten'], [
    ['Kein Ziel für alle Optionen sicher', 'epistemic_abstention; die gezogene Bankwahl bleibt'],
    ['Gleichstand nach erlaubtem Sekundärkriterium', 'tie; die gezogene Bankwahl bleibt'],
    ['Zieh- oder Alignmentfehler', 'sampling_failed; Bankrückfall; fünf Ziehfehler in Folge brechen den Lauf ab'],
    ['Wiederbesuch bei angebot_nachlegen', 'Kein erneutes Eingreifen; repeated_point_fallback'],
    ['Unbekannter Punkt / kein Kontrollfluss / weniger als 2 Optionen', 'Kein Policy-Vergleich; normale Engine-Entscheidung'],
], widths=[220, WIDTH - 220], size=9.0)
b.note('Im P90-Hauptlauf gab es 6.331 bewertete Entscheidungen, davon 2 epistemische Enthaltungen, '
       'keinen Gleichstand und keinen Ziehfehler. Besuchs- und Einzeloptionsrückfälle werden vor dem '
       'Zähler evaluated_decisions behandelt und sind daher nicht in dessen Nenner enthalten. [Q2, Q3, Q10]')

# 16 – Evaluation
b.page('Wie die Ergebnisse gemessen wurden')
b.h('Online-Simulator mit Ressourcenwechselwirkungen')
b.p('Die acht auf dem echten Log aufgebauten Netze werden online im BPIC17-Simulator ohne künstliche '
    'Optionseffekte bewertet. Verwendet wird Aufbau F mit zufälliger Mitarbeiterzuteilung und dem eingefrorenen '
    'Katalog aus d_oe_zustand_20261115. Die Prognosen stammen also aus dem echten Log; die Endergebnisse '
    'dieser Tabelle stammen aus Simulationen. [Q2, Q5]')
b.p('Jeder Arm umfasst Seeds 0 bis 11. Pro Seed werden 700 Einlauf-, 200 bewertete und 1.300 Auslauffälle '
    'simuliert, insgesamt 2.200. Die Policy greift nur für die 200 bewerteten Fälle ein. '
    'Damit hat jeder ausgewertete Arm 2.400 bewertete Fälle. '
    'Die Bankereignisse stammen aus dem vorhandenen Referenzlauf mit gleichem Seed und werden '
    'gegen dasselbe Bank-Soll-Modell neu bewertet. [Q2, Q5, Q9]')
b.h('Drei getrennte Ergebnisgrößen')
b.table(['Kennzahl', 'Definition und Vorzeichen'], [
    ['Zeitvorteil in Tagen', 'Durchlaufzeit Bank − Durchlaufzeit Policy; positiv bedeutet schneller'],
    ['Δ Abweichungen je Fall', 'D Policy − D Bank; negativ bedeutet weniger Alignment-Abweichungen'],
    ['Δ Anteil konform in Prozentpunkten', '100 × (Anteil D=0 bei Policy − Anteil D=0 bei Bank)'],
], widths=[168, WIDTH - 168], size=9.1)
b.p('Die beobachtete Durchlaufzeit reicht vom ersten bis zum letzten tatsächlichen Event des Falls. '
    'Sie wird nicht wie die prognostizierte Restzeit auf historische Eventabstände gedeckelt. '
    'Die Fallpaarung prüft Fallnummern, Ankünfte und exogene Fallattribute. [Q12]')
b.formula(r'$\overline{\Delta}=\frac{1}{12}\sum_{s=0}^{11}\Delta_s,\quad \mathrm{SE}=\frac{\mathrm{SD}(\Delta_0,\ldots,\Delta_{11})}{\sqrt{12}}$',
          'Mittel = Mittel der 12 Seed-Differenzen; SE = Stichproben-SD dieser Differenzen / sqrt(12).', height=45)
b.note('Die ausgewiesenen ±-Werte sind Standardfehler über Seeds, keine 95-%-Konfidenzintervalle. '
       'Fälle eines Seeds teilen Ressourcen; sie sind keine 200 unabhängigen Versuchsreplikate. '
       'Die folgenden Zahlen wurden mit den gespeicherten summaries und Seed-Ergebnissen abgeglichen.')

# 17 – Ergebnisse
b.page('Ergebnisse des angegebenen Ordners')
b.p('Die folgende Tabelle übernimmt die Werte aus auswertung_rev4.csv. '
    'Alle Arme nutzen dieselbe Bankreferenz mit durchschnittlich 21,251 Tagen, '
    '0,626 Abweichungen je Fall und 72,208 % konformen Fällen. [Q1, Q2]')
short = {'Bank': 'Bank', 'Revision 04 · NB P90': 'Rev. 04 P90', 'Revision 04 · NB P80': 'Rev. 04 P80',
         'Revision 04 · NB P70': 'Rev. 04 P70', 'reine Conformance-Policy': 'Nur D', 'reine Zeit-Policy': 'Nur T'}
rows = []
for row in OUTPUT_ROWS:
    rows.append([short[row['arm']], num(row['abweichungen_je_fall']),
                 num(row['abweichungen_gegen_bank'], 3, True) + '\n± ' + num(row['abweichungen_gegen_bank_se']),
                 num(row['zeitvorteil_tage'], 3, True) + '\n± ' + num(row['zeitvorteil_se']),
                 num(row['konform_pct'], 2) + ' %',
                 num(row['konform_gegen_bank_pp'], 2, True)])
b.table(['Arm', 'D je Fall', 'Δ D\n± SE', 'Zeitvorteil d\n± SE', 'Konform', 'Δ konform\npp'], rows,
        widths=[100, 67, 88, 94, 77, WIDTH - 426], size=8.8, highlight=(2,))
b.h('Was die drei Revision-04-Varianten zeigen')
b.p('P90 lässt den schnellsten der drei mittleren Revision-04-Verläufe zu: +1,234 Tage Zeitvorteil, '
    'bei +0,029 Abweichungen je Fall und −2,00 Prozentpunkten Konformität. '
    'P80 erreicht im beobachteten Mittel +0,459 Tage Zeitvorteil, −0,095 Abweichungen und +6,04 Prozentpunkte. '
    'P70 liegt bei +0,075 Tagen, −0,035 Abweichungen und +4,50 Prozentpunkten.')
b.p('Der Export hebt P80 als bestes Revision-04-Ergebnis hervor. Das bezieht sich auf den beobachteten '
    'Kompromiss dieser ausgewerteten Varianten. Die Resultate belegen keine allgemeine Optimalität '
    'von P80 und keine gesicherte Zeitverbesserung allein aus dem positiven Mittelwert. '
    'Für P80 ist der Zeit-Standardfehler mit 0,391 Tagen groß gegenüber dem mittleren Vorteil.')
b.note('Die Bankzeile hat null Differenz und null Differenz-SE, weil sie gegen sich selbst verglichen wird. '
       'Das bedeutet nicht, dass die Bankdurchlaufzeiten oder die Konformität keine Streuung hätten.')

# 18 – Plot
b.page('Die beobachtete Abwägung', subtitle='Weniger Abweichungen liegt weiter links; ein größerer Zeitvorteil liegt weiter oben.')
ax = b.fig.add_axes([LEFT / W + .025, 292 / H, (WIDTH - 25) / W, 365 / H])
colors = {'Bank': MUTED, 'Revision 04 · NB P90': '#d08921', 'Revision 04 · NB P80': TEAL,
          'Revision 04 · NB P70': '#4570a9', 'reine Conformance-Policy': '#435a48', 'reine Zeit-Policy': '#ab4b52'}
offset = {'Bank': (8, -16), 'Revision 04 · NB P90': (8, 8), 'Revision 04 · NB P80': (9, 10),
          'Revision 04 · NB P70': (-60, 10), 'reine Conformance-Policy': (-39, 15), 'reine Zeit-Policy': (-43, 13)}
for row in OUTPUT_ROWS:
    arm = row['arm']
    x, y = float(row['abweichungen_gegen_bank']), float(row['zeitvorteil_tage'])
    ax.errorbar(x, y, xerr=float(row['abweichungen_gegen_bank_se']), yerr=float(row['zeitvorteil_se']),
                fmt='o', ms=6.5, capsize=3, color=colors[arm], elinewidth=1.1)
    ax.annotate(short[arm], (x, y), xytext=offset[arm], textcoords='offset points', fontsize=8.5, color=colors[arm])
ax.axhline(0, lw=.7, color='#abbcc6')
ax.axvline(0, lw=.7, color='#abbcc6')
ax.set(xlabel='Δ Abweichungen je Fall gegenüber Bank', ylabel='Zeitvorteil gegenüber Bank (Tage)',
       xlim=(-.19, .40), ylim=(-.55, 3.55))
ax.grid(alpha=.14)
ax.tick_params(labelsize=8)
ax.xaxis.label.set_size(9)
ax.yaxis.label.set_size(9)
for spine in ['top', 'right']:
    ax.spines[spine].set_visible(False)
b.y = 611
b.p('Die Fehlerbalken zeigen ±1 Standardfehler über zwölf Seeds, für beide Differenzgrößen getrennt. '
    'Ihre gemeinsame Darstellung bildet kein simultanes Konfidenzgebiet. '
    'Die Grafik wurde direkt aus dem angegebenen Ergebnis-CSV neu erstellt. [Q1]')
b.p('Ein kleineres q_constraint bewirkt nicht automatisch monoton bessere Endergebnisse. '
    'P70 ist strenger als P80, erreicht hier aber einen höheren mittleren D-Wert. '
    'Die Wahl verändert den späteren Fallpfad, erneute Entscheidungssituationen und die gemeinsame '
    'Ressourcennutzung. Zudem beruhen spätere Prognosen auf anderen Prefixen und neuen Ziehungen.')
b.md.append('Grafik: Scatterplot von ΔD und Zeitvorteil, mit marginalen ±1-SE-Balken für alle sechs Arme.\n')

# 19 – Audit-Daten
b.page('Was das Audit über die Entscheidungen zeigt')
b.p('Die Modusanteile beziehen sich auf alle bewerteten Entscheidungen. Ein großer Anteil '
    'T_with_D_constraint bedeutet, dass beide Ziele beurteilbar sind. Er bedeutet nicht, '
    'dass am Ende stets die Zeitoption gewählt wurde. [Q2, Q3]')
mode_rows = []
for label in ['P90', 'P80', 'P70']:
    s = SUMMARY[label]['rates']
    mode_rows.append([label, str(s['decisions']), pct(s['mode_T_with_D_constraint_rate']),
                      pct(s['constraint_violation_rate']), pct(s['active_D_rate']), pct(s['changed_simulator_choice_rate'])])
b.table(['Arm', 'Entschei-\ndungen', 'Beide Ziele\nbeurteilbar', 'NB verletzt\nvon geprüft', 'D aktiv', 'Bankwahl\ngeändert'],
        mode_rows, widths=[44, 80, 99, 99, 77, WIDTH - 399], size=8.8)
b.h('P90: Welche Punkte bremsen die Zeitoption?')
rows = []
for r in POINT_ROWS:
    if r['lauf'] == 'Revision 04, NB P90':
        rows.append([names[r['punkt']], r['entscheidungen'], pct(r['nb_verletzt']),
                     pct(r['regeloption_ausgefuehrt']), pct(r['regeloption_bank'])])
b.table(['Punkt', 'Entschei-\ndungen', 'NB verletzt', 'Regeloption\nausgeführt', 'Bank hätte\nsie gezogen'], rows,
        widths=[169, 71, 84, 87, WIDTH - 411], size=8.8)
b.p('„Regeloption“ bezeichnet senden beim Nachlegen, A_Accepted am Konzept und nach Vervollständigung '
    'sowie withdraw bei Leads. Vor allem am Konzept bremst P90: Bei 64 % der dort geprüften Entscheidungen '
    'verletzt die zeitbeste Option die Grenze. A_Accepted wird deshalb nur in rund 36 % ausgeführt. [Q1]')
b.p('Für P90 lautet die gesamte Override-Rate 99,97 %, die tatsächlich geänderte Bankwahl aber 27,61 %. '
    'Explizit eine Option auszuwählen zählt als Override, auch wenn die Bank dieselbe Option gezogen hat. '
    'Der ERM-Schalter ist bei 90,82 % der Optionsbewertungen für T und bei 87,02 % für D aktiv. '
    'Das sind Optionsanteile, keine Fallanteile. [Q2]')
b.note('„NB verletzt“ hat als Nenner nur Entscheidungen mit geprüftem constraint_ok. '
       'Die Bankoption im Audit ist die gezogene Option am aktuellen Policy-Prefix. '
       'Diese bedingte Vergleichsziehung ist von der vollständigen separaten Banklauf-Trajektorie zu unterscheiden.')

# 20 – reine Arme
b.page('Die beiden reinen Vergleichsvarianten')
b.h('CVDPolicy: ausschließlich Conformance')
b.p('CVDPolicy übernimmt Suffixe, Kennzahlen, ERM-Schalter und Besuchsregel. '
    'Sind alle Optionen bei D sicher, wählt sie das eindeutige Minimum von V_D. '
    'Andernfalls entscheidet die Bank. Ein exakter Gleichstand in V_D führt ebenfalls zur Bank; '
    'T wird nur protokolliert und dient nicht als Sekundärkriterium. [Q13]')
b.p('Der reine D-Arm erreicht im Mittel 0,523 Abweichungen je Fall, 77,17 % konforme Fälle und '
    '+0,480 Tage Zeitvorteil gegenüber der Bank. Dass dieser Arm auch etwas schneller ist, '
    'liegt am beobachteten Ergebnis seiner Optionsauswahl; Zeit wird in der Regel nicht optimiert.')
b.h('CVTPolicy: ausschließlich Zeit')
b.p('CVTPolicy wählt bei can_T das eindeutige Minimum von V_T. '
    'Ist T nicht für alle Optionen sicher oder besteht ein exakter Gleichstand, entscheidet die Bank. '
    'D wird nur protokolliert. Der Arm erreicht +2,742 Tage Zeitvorteil, '
    'aber 0,961 Abweichungen je Fall und 52,46 % konforme Fälle. [Q1, Q13]')
b.h('Warum die Ränder keine exakt identischen Grenzfälle sind')
b.p('Revision 04 mit q = 0 wählt bei einem positiven V_D der Zeitoption in den beidseitig sicheren '
    'Entscheidungen die D-beste Option. Trotzdem ist sie nicht identisch mit CVDPolicy: '
    'Revision 04 kann bei nur sicherem T nach Zeit entscheiden und bei D-Gleichstand T als '
    'Sekundärkriterium einsetzen. CVDPolicy darf beides nicht. Auch P70 und Nur D haben in den '
    'gespeicherten Läufen verschiedene spätere Zustände und Endergebnisse.')
b.p('Ebenso wäre eine sehr große q-Grenze in Revision 04 kein vollständiger Ersatz für CVTPolicy: '
    'Revision 04 entscheidet bei nur sicherem D weiter nach D und verwendet im gemeinsamen Modus '
    'D als Zeit-Gleichstandsregel. CVTPolicy verwendet D überhaupt nicht zur Auswahl. '
    'Die beiden reinen Arme sind gezielt definierte Vergleichsregeln mit gemeinsamer Prognosemechanik.')
b.note('In den reinen Armen ist q_constraint zwar in der wiederverwendeten Konfiguration enthalten, '
       'wird von choose_d bzw. choose_t jedoch nicht als Nebenbedingung verwendet. [Q13]')

# 21 – Einordnung
b.page('Was die Policy leistet – und ihre Grenzen')
b.h('Die Regel priorisiert Zeit unter einer prognostischen D-Bremse')
b.p('Im beidseitig sicheren Modus ist das Standardziel Zeit. Conformance darf die Zeitwahl verwerfen, '
    'wenn deren V_D zu hoch liegt. Die Regel verlangt weder einen positiven Modellvorteil gegenüber '
    'der Bank noch gleichzeitige Verbesserungen in beiden Zielen. Sie benötigt kein gelerntes Bankmodell '
    'und verwendet die Bankziehung nicht zur internen Rangfolge. [Q3]')
b.h('Die Nebenbedingung vergleicht absolute Fallniveaus')
b.p('Geprüft wird V_D(a_T) ≤ q, nicht der Unterschied V_D(a_T) − V_D(a_D) und auch nicht die Differenz '
    'gegen die Bank. Bereits angefallene Abweichungen, unterschiedliche Prefixe und verbleibende natürliche '
    'Prozessstreuung können deshalb die Prüfung beeinflussen. Die Grenze ist keine Aussage darüber, '
    'wie viel zusätzliches Fehlerrisiko genau diese Entscheidung verursacht.')
b.h('Modellsicherheit ist keine Prognoserichtigkeit')
b.p('Der korrigierte Dropout-Wert kann klein sein, obwohl alle Maskensätze einen systematischen Fehler '
    'teilen. Die Decoder-Maske bleibt bei der Unsicherheitszerlegung fest. '
    'Auch die Kalibrierung gegen größere Modellziehungen prüft Stabilität innerhalb des Modells. '
    'Die auf Beobachtungsdaten aufgebauten getrennten Optionsnetze liefern ohne weitere Annahmen '
    'keinen Nachweis identifizierter kausaler Optionseffekte. [Q4, Q6, Q7, Q9]')
b.h('Ein-Schritt-Bewertung trifft auf pfadabhängige Online-Ausführung')
b.p('Suffixe nehmen die gelernte Fortsetzung des Logs an. Im echten Online-Lauf trifft die Policy '
    'später jedoch erneut Entscheidungen. Horizontbegrenzung und Deckel verändern außerdem die '
    'bewerteten Prognosewerte. Die endgültige Durchlaufzeit und das Alignment des tatsächlichen Falls '
    'müssen daher separat gemessen werden. Das geschieht in den Ergebnisläufen. [Q5, Q6, Q12]')
b.h('Was sich aus den vorliegenden Zahlen ableiten lässt')
b.p('P80 zeigt in dieser Versuchsserie den günstigsten beobachteten Revision-04-Kompromiss '
    'zwischen mittleren Abweichungen und Zeit. Die strengere P70-Grenze verbessert das Gesamtergebnis '
    'nicht weiter. Zwölf gepaarte Simulatorseeds quantifizieren die Streuung dieses Experiments; '
    'sie ersetzen keine Überprüfung der Policy in einem anderen Prozess oder an realen Eingriffen.')

# 22 – Reproduzierbarkeit
b.page('Aufrufkette und gespeicherter Nachweis')
b.code('''
    cv4_ol_pipeline.prepare
      -> CV4Config aus Referenz und Kalibrierung
      -> cv4_ol_run: Simulator + CV4Policy
        -> _VisitGuard._enter
        -> OptionLearnerCV2Sampler.sample
          -> cv_option_learner.net_for
          -> cv_encoder._sample
        -> decide_r4
          -> cv2_policy.summarize_option
          -> choose_r4
        -> Bankziehung auditieren, Option zurückgeben
      -> evaluation.case_metrics / compare
      -> cv4_ol_pipeline.aggregate
      -> vergleich4.py -> bilder_rev4.py
''', size=9.1)
b.h('Welche Dateien welchen Teil belegen')
b.table(['Artefakt im Laufordner', 'Praktischer Inhalt'], [
    ['manifest.json / config.json', 'Laufparameter, exakte Schwellen, Quellprüfsummen'],
    ['referenz.json / kalibrierung.json', 'Historische Verteilungen, Deckel, Skala und Sicherheitskalibrierung'],
    ['seedN/online/audit/decisions.json', 'Optionen, Kennzahlen, Modus, Nebenbedingung und Bankvergleich je Entscheidung'],
    ['audit/draws.npz + draw_index.json', 'K×J-Rohmatrizen und Zuordnung über raw_index und variant'],
    ['seedN/paired_cases.csv; summary_all.json', 'Gepaarte Fallwerte; Mittel und SE über die zwölf Seeds'],
], widths=[212, WIDTH - 212], size=8.8)
b.p('Die PDF-Erstellung prüft die Original-CSV-Werte gegen die fünf Laufzusammenfassungen und deren '
    'zwölf Seed-Ergebnisse. Für die vier verwendeten Audit-Entscheidungen werden Mittelwerte, '
    'Varianzanteile, P90 und ERM aus draws.npz neu berechnet. Die fünf ursprünglichen '
    'Exportdateien bleiben unverändert.')
b.note('Dieses Dokument wurde ohne erneutes Modelltraining, ohne Suffix-Neuziehung und ohne neue '
       'Online-Simulation erstellt. Die Dokumentation und ihr Erzeugungsskript liegen im Unterordner dokumentation/.')

# 23 – Quellen
b.page('Quellenverzeichnis: Ergebnisse und Regel')
b.note('Alle Pfade sind relativ zum Repository-Root:')
b.p(str(ROOT), size=8.5, color=MUTED)
source_entries = [
    ('Q1', 'Exportierte Ergebnisse und ihre Erstellung',
     'EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/auswertung_rev4.csv\n'
     'EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/entscheidungen_rev4.csv\n'
     'prescriptive/scripts/results_100k/cv4_revision04_20261208/bilder_rev4.py\n'
     'prescriptive/scripts/results_100k/cv4_revision04_20261208/vergleich4.py'),
    ('Q2', 'Exakte Laufkonfiguration und vollständige Zusammenfassungen',
     'prescriptive/policies/uncertainty_policy/results/\n'
     'Laufunterordner gemäß Seite 3; jeweils manifest.json, config.json, status.json, summary_all.json und seedN/summary.json.'),
    ('Q3', 'Entscheidungsregel von Revision 04',
     'prescriptive/policies/uncertainty_policy/cv4_policy.py\n'
     'Zeile 36: CV4Config; 49: nearest_rank_from_distribution; 61: _lexicographic; '
     '71: choose_r4; 108: decide_r4; 125: CV4Policy.'),
    ('Q4', 'Gemeinsame Statistik und Sampler ohne Bankmischung',
     'prescriptive/policies/uncertainty_policy/cv2_policy.py\n'
     'Zeile 138: p90; 144: entropic_risk; 149: components; 162: summarize_option; 217: option_sampler_class.'),
    ('Q5', 'Pipeline und Online-Ausführung',
     'prescriptive/policies/uncertainty_policy/cv4_ol_pipeline.py\n'
     'Zeile 38: prepare; 105: aggregate.\n'
     'prescriptive/policies/uncertainty_policy/cv4_ol_run.py\n'
     'CV4Policy-Aufbau, Simulationsfenster, Score und Audit. Im Hauptlauf: seed0/online/run.json (design).'),
    ('Q6', 'Optionsnetze, Prognoseaufbau und Zielwertberechnung',
     'prescriptive/policies/uncertainty_policy/cv_option_learner.py\n'
     'Zeile 116: _prepare_net; OptionLearnerCVSampler, net_for.\n'
     'prescriptive/policies/uncertainty_policy/cv_encoder.py\n'
     'Zeile 57: _sample; außerdem real_training_reference für s_T und Eventdeckel.'),
]
for key, title, detail in source_entries:
    b.h(f'[{key}] {title}')
    b.p(detail, size=8.7, gap=7)

# 24 – Quellen II
b.page('Quellenverzeichnis: Bewertung und Prüfung')
source_entries = [
    ('Q7', 'Feste Dropout-Masken',
     'prescriptive/estimators/grouped_dropout.py\n'
     'Moduldokumentation und Zeile 61: FixedMaskSession; Modus decoder_masks = shared.'),
    ('Q8', 'Conformance-Projektion und exakte Alignments',
     'prescriptive/policies/konformanz_policy.py\n'
     'Zeile 42: projektion_events; 47: projektion_tokens; 76: abweichungen. '
     'Das verwendete Soll-Modell wird vom Lauf explizit übergeben: process_models/BPIC17_ToBe_bank.bpmn.'),
    ('Q9', 'Historische Referenz und Kalibrierung',
     'prescriptive/scripts/results_100k/cv3_revision03_20261208/vorbereitung.py\n'
     'prescriptive/scripts/results_100k/cv3_revision03_20261208/kalibrierung.py\n'
     'Dort Zeile 186: coverage; 198: choose_tau. Eingefrorene Kopien: referenz.json und kalibrierung.json im Hauptlauf.'),
    ('Q10', 'Besuchsregel und aktiver Interventionskatalog',
     'prescriptive/policies/uncertainty_policy/policy.py, Zeile 14: _VisitGuard.\n'
     'Im Hauptlauf: catalog.yaml, Abschnitt bpic17.lauf und die aktivierten Wahlpunkte.'),
    ('Q11', 'Echte Beispiele und Rohziehungen',
     'Im P90-Hauptlauf: seed0/online/audit/decisions.json, draw_index.json und draws.npz. '
     'raw_index: 2 (Application_703), 11 (Application_709), 68 (Application_741), 197 (Application_806).'),
    ('Q12', 'Messung und gepaarter Vergleich',
     'prescriptive/policies/uncertainty_policy/evaluation.py\n'
     'Zeile 6: case_metrics; 32: compare. Seed-Aggregation: cv4_ol_pipeline.py, Zeile 105.'),
    ('Q13', 'Reine Vergleichsvarianten',
     'prescriptive/policies/uncertainty_policy/cvd_policy.py, choose_d / decide_d / CVDPolicy.\n'
     'prescriptive/policies/uncertainty_policy/cvt_policy.py, choose_t / decide_t / CVTPolicy.'),
]
for key, title, detail in source_entries:
    b.h(f'[{key}] {title}')
    b.p(detail, size=8.55, gap=6)
b.note('Prüfnachweis: dokumentation/quellen_und_pruefung.json enthält die 19 vollständigen Quellprüfsummen, '
       'die Hashes der unveränderten Ergebnisexporte und die vier Original-Auditbeispiele. '
       'Der Hauptlauf-Snapshot ist über sein manifest.json an genau diese Quellen gebunden.')

b.save()
