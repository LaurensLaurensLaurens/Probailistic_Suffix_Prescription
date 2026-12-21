"""Bilder EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/ (2026-12-09 vormittags, Nutzer: „die Evaluationsdaten in Form eines Bildes“).
Auswertung von Revision 04 (CV/ERM, olsv 8 Netze auf dem echten Log, Aufbau F, 12 Seeds × 200 bewertete Fälle, gepaart gegen die Bank) im
Stil der Tabellen in EXTRAZWISCHENERGEBNISSE/2017 (zwischenergebnisse.render):
  auswertung_rev4.png/.csv      Bank + Revision 04 P90/P80/P70 + Ränder (immer Conformance / immer Zeit): Abweichungen je Fall (Hauptkennzahl), Zeitvorteil, Anteil konform, je gegen die Bank
  entscheidungen_rev4.png/.csv  Revision-04-Läufe und reine Conformance-Policy je Punkt: Modi, Nebenbedingung, ausgeführte Optionen
  abwaegung_rev4.png            Kopie von abwaegung4_abweichungen.png (Zeitvorteil gegen Abweichungen)
Datenquelle: vergleich4.csv / vergleich4_punkte.csv (vergleich4.py vorher laufen lassen). Erneut aufrufbar, wenn weitere Läufe fertig sind.
Aufruf: process-simulation-engine/.venv/bin/python prescriptive/scripts/results_100k/cv4_revision04_20261208/bilder_rev4.py
"""
import datetime
from pathlib import Path
import shutil
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ZIEL = ROOT/'EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4'
sys.path.insert(0, str(ROOT/'prescriptive/scripts'))
from zwischenergebnisse import number, render  # noqa: E402

# 12-09 Nutzer: im Bild nur Bank und die Revision-04-Läufe (feste Regeln, Rev 02/03 raus); danach: die beiden Ränder von Rev 04
# (immer nach Conformance = reine Conformance-Policy, immer nach Durchlaufzeit = reine Zeit-Policy) wieder hinein
ABSCHNITTE = [('Referenz', ['Bank']),
              ('PSP Revision 04: Zeit mit Conformance-Nebenbedingung (q_D = P90 / P80 / P70 der historischen Abweichungen)',
               ['Revision 04 · NB P90', 'Revision 04 · NB P80', 'Revision 04 · NB P70']),
              ('Ränder von Revision 04: immer nach Conformance bzw. immer nach Durchlaufzeit (ohne Nebenbedingung)',
               ['reine Conformance-Policy', 'reine Zeit-Policy'])]
NAMEN = {'Bank': 'Bank (keine Policy)', 'feste Regel': 'Feste Regel (Fast Track, annehmen, senden, withdraw)',
         'Revision 02': 'Revision 02 (nur Zeit, Bankprognose)', 'Revision 04 · NB P90': 'Revision 04, NB P90 (q_D = 2, Spezifikation)',
         'Revision 04 · NB P80': 'Revision 04, NB P80 (q_D = 1)', 'Revision 04 · NB P70': 'Revision 04, NB P70 (q_D = 0)',
         'reine Conformance-Policy': 'Immer nach Conformance (kleinstes V_D)', 'reine Zeit-Policy': 'Immer nach Durchlaufzeit (kleinstes V_T)',
         **{f'Revision 03 · P{p}': f'Revision 03, P{p}' + (' (Spezifikation)' if p == 90 else '') for p in (50, 70, 80, 90, 95)}}
BESTES = 'Revision 04 · NB P80'
LAEUFE = [('NB P90', 'Revision 04, NB P90'), ('NB P80', 'Revision 04, NB P80'), ('NB P70', 'Revision 04, NB P70'),
          ('reine Conformance', 'Immer nach Conformance'), ('reine Zeit', 'Immer nach Durchlaufzeit')]
PUNKTE = {'angebot_nachlegen': ('nachlegen', 'O_Sent (mail and online)', 'senden'),
          'annehmen_bei_konzept': ('Konzept', 'A_Accepted', 'Fast Track'),
          'annehmen_nach_vervollstaendigung': ('nach Vervollst.', 'A_Accepted', 'annehmen'),
          'handle_leads': ('Leads', 'W_Handle leads|withdraw', 'withdraw')}


def pm(v, se, digits, faktor=1.0):
    if pd.isna(v):return '–'
    return number(faktor*v, digits, sign=True) + ('' if pd.isna(se) or se == 0 else f' ± {number(faktor*se, digits)}')


def auswertung(t):
    header = ['Arm', 'Seeds', 'Abweichungen\nje Fall absolut', ' Δ Abweichungen \ngegen Bank', 'relativ', 'Zeitvorteil\ngegen Bank (d)', 'konform',
              'Δ konform\ngegen Bank (pp)']
    rows, highlight, sections, data = [], [], [], []
    for abschnitt, arme in ABSCHNITTE:
        sub = [a for a in arme if a in set(t.arm)]
        if not sub:continue
        sections.append(len(rows));highlight.append(len(rows))
        rows.append([abschnitt] + ['']*(len(header)-1))
        for arm in sub:
            r = t[t.arm == arm].iloc[0]
            seeds = 12 if pd.isna(r.seeds) else int(r.seeds)
            rel = '–' if not r.dev_bank else f'{number(100*r.d_dev/r.dev_bank, 0, sign=True)} %'
            if arm == BESTES:highlight.append(len(rows))
            rows.append([NAMEN.get(arm, arm), str(seeds), number(r.dev, 3), pm(r.d_dev, r.d_dev_se, 3), rel, pm(r.gain, r.gain_se, 2),
                         f'{number(r.conformant, 1)} %', pm(r.d_conf, r.d_conf_se, 1)])
            data.append({'abschnitt': abschnitt, 'arm': arm, 'name': NAMEN.get(arm, arm), 'seeds': seeds, 'abweichungen_je_fall': r.dev,
                         'abweichungen_gegen_bank': r.d_dev, 'abweichungen_gegen_bank_se': r.d_dev_se, 'zeitvorteil_tage': r.gain,
                         'zeitvorteil_se': r.gain_se, 'konform_pct': r.conformant, 'konform_gegen_bank_pp': r.d_conf, 'konform_gegen_bank_se': r.d_conf_se})
    pd.DataFrame(data).to_csv(ZIEL/'auswertung_rev4.csv', index=False)
    note = ('BPIC17-Simulator Aufbau F (zufällige Zuteilung, Katalog d_oe_zustand_20261115): je Seed 700 Einlauf-, 200 bewertete, 1.300 Auslauffälle, '
            '12 Seeds; die Policy entscheidet nur für die bewerteten Fälle, gepaart je Seed gegen denselben Bank-Lauf (± = SE über die Seeds). '
            'Abweichungen je Fall = Alignment-Kosten gegen das Soll-Modell BPIC17_ToBe_bank.bpmn (Hauptkennzahl; − = weniger als die Bank, Bank '
            f'{number(float(t.loc[t.arm == "Bank", "dev"].iloc[0]), 3)} je Fall); konform = Anteil Fälle ohne Abweichung; Zeitvorteil + = schneller. '
            'PSP: olsv-Hülle (8 Netze je Wahlpunkt × Option, echter Log), 10 × 30 Ziehungen je Option, keyed noise, epistemischer Filter '
            '(τ_T 0,141, τ_D 0,432), ERM-Schalter je Option (γ 0,2), nachlegen nur erster Besuch. Revision 04: zeitbeste Option, solange ihre '
            'erwarteten Abweichungen ≤ q_D, sonst die konformste; kein Bankmodell. Ränder: dieselbe Mechanik ohne Nebenbedingung, immer die Option '
            'mit dem kleinsten V_D bzw. V_T, wenn alle Optionen bei diesem Ziel epistemisch sicher sind, sonst Bank. Gelb: bestes '
            'Revision-04-Ergebnis (P80). Quelle: '
            'prescriptive/scripts/results_100k/cv4_revision04_20261208/vergleich4.md. '
            f'Stand {datetime.datetime.now():%d.%m.%Y %H:%M}.')
    render('Revision 04 (Run Echt · olsv · ohne RCT): Durchlaufzeit und Abweichungen gegen die Bank', header, rows,
           str(ZIEL/'auswertung_rev4.png'), note, highlight=highlight, span=sections)


def entscheidungen(p, t):
    header = ['Lauf / Punkt', 'Entschei-\ndungen', 'Zeit + NB / nur T /\nnur D / Enthaltung', 'NB verletzt\n(von geprüften)',
              'Conformance\nentscheidet', 'Regeloption\nausgeführt', 'Bank hätte\ngezogen', 'Simulatorwahl\ngeändert']
    pct = lambda v: '–' if pd.isna(v) else f'{number(100*v, 1)} %'
    rows, sections, data = [], [], []
    for lauf, name in LAEUFE:
        g = p[p.lauf == lauf]
        if not len(g):continue
        r = t[t.lauf == lauf].iloc[0] if 'lauf' in t and (t.lauf == lauf).any() else None
        kopf = name + ('' if r is None else f': {number(r.dev, 3)} Abweichungen je Fall, Zeitvorteil {number(r.gain, 2, sign=True)} d')
        sections.append(len(rows))
        rows.append([kopf] + ['']*(len(header)-1))
        for point, (label, option, kurz) in PUNKTE.items():
            q = g[g.point == point]
            if not len(q):continue
            q = q.iloc[0]
            modes = ' / '.join(number(100*q[f'mode|{m}'], 0) for m in ('T_with_D_constraint', 'T_only', 'D_only', 'abstain')) + ' %'
            nb = '–' if pd.isna(q.constraint_violated) else f'{pct(q.constraint_violated)} ({int(q.constraint_checked)})'
            rows.append([f'{label} ({kurz})', str(int(q.decisions)), modes, nb, pct(q.active_D), pct(q[f'exec|{option}']),
                         pct(q[f'bank|{option}']), pct(q.changed)])
            data.append({'lauf': name, 'punkt': point, 'regeloption': option, 'entscheidungen': int(q.decisions),
                         **{f'modus_{m}': q[f'mode|{m}'] for m in ('T_with_D_constraint', 'T_only', 'D_only', 'abstain')},
                         'nb_verletzt': q.constraint_violated, 'nb_geprueft': q.constraint_checked, 'conformance_entscheidet': q.active_D,
                         'regeloption_ausgefuehrt': q[f'exec|{option}'], 'regeloption_bank': q[f'bank|{option}'], 'simulatorwahl_geaendert': q.changed})
    pd.DataFrame(data).to_csv(ZIEL/'entscheidungen_rev4.csv', index=False)
    note = ('Bewertete Entscheidungen der Policy (erster Besuch an nachlegen), alle 12 Seeds. Modi: Zeit + NB = beide Ziele beurteilbar, zeitbeste '
            'Option mit Conformance-Nebenbedingung; nur T / nur D = nur ein Ziel epistemisch sicher; Enthaltung = keines (Bank entscheidet). '
            'NB verletzt = erwartete Abweichungen der zeitbesten Option > q_D (dann wählt die Policy die konformste Option). Regeloption = Option '
            'der festen Regel (nachlegen senden, Konzept Fast Track = A_Accepted, nach Vervollständigung annehmen, Leads withdraw); „Bank hätte '
            'gezogen“ = Anteil derselben Option in der gezogenen Bankwahl an denselben Entscheidungen. Reine Conformance-Policy: immer kleinstes V_D; reine Zeit-Policy: immer kleinstes V_T. '
            'Quelle: prescriptive/scripts/results_100k/cv4_revision04_20261208/vergleich4_punkte.csv. '
            f'Stand {datetime.datetime.now():%d.%m.%Y %H:%M}.')
    render('Revision 04: Entscheidungen je Wahlpunkt', header, rows, str(ZIEL/'entscheidungen_rev4.png'), note, span=sections, highlight=sections)


def main():
    ZIEL.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(HERE/'vergleich4.csv')
    p = pd.read_csv(HERE/'vergleich4_punkte.csv')
    auswertung(t)
    entscheidungen(p, t)
    shutil.copyfile(HERE/'abwaegung4_abweichungen.png', ZIEL/'abwaegung_rev4.png')
    print('\n'.join(sorted(str(x.name) for x in ZIEL.iterdir())))


if __name__ == '__main__':main()
