"""Bank-Soll-Modell für die Conformance-Zielgröße (2026-12-08, Nutzer: „Prozessmodell so anpassen, dass die Policy conformance-technisch
etwas bewirken kann, nicht zu viel und nicht zu wenig; realistisch; Bank nicht komplett unkonform; möglichst so, wie die Bank es gerne
hätte“). Liest process_models/BPIC17_ToBe_angepasst.bpmn (unverändert) und schreibt eine Variante mit wählbaren Regeln.

Regeln (Bausteine, je als Funktion):
- R1 angebot_erst_senden: Jedes erstellte Angebot wird versendet, bevor das nächste erstellt wird (keine unversendeten Varianten;
  Folgeangebote nach dem Versand bleiben erlaubt). Begründung: Varianten vor dem Versand bringen im Simulator-RCT +1,2 stornierte
  Angebote, mehr abgebrochene Anträge und weniger Annahmen; „ein Angebot je Kundenkontakt“.
- C2 fast_track: Ein Antrag braucht vor der Annahme mindestens eine Vervollständigungssitzung (W_Complete application, vor oder nach
  A_Concept) – außer im Fast Track (A_Concept → A_Accepted ohne Vervollständigung). Der Fast Track ist nur zulässig, wenn später keine
  Unterlagen nachgefordert werden (keine W_Call incomplete files / A_Incomplete-Runde). Umsetzung: eigener Fast-Track-Zweig mit einer
  Kopie des Angebots-/Prüfteils ohne Nachforderungsschleife. Ein Fast-Track-Fall mit Nachforderung kostet im Alignment 1 (fehlende
  Vervollständigung).
- R2 vervollstaendigen_streng (Alternative zu C2): wie C2, aber ohne Fast Track – Annahme ohne Vervollständigung ist immer 1 Abweichung.
- L lead_ohne_anruf (nur zum Vergleich): Online-Leads werden nicht telefonisch bearbeitet (W_Handle leads start = Abweichung).
Aufruf: python3 modell_bank.py ZIEL.bpmn [R1] [C2|R2] [L]
Entscheidung 2026-12-08 (bewertung.md, modell.md): V3 = R1 + C2 → process_models/BPIC17_ToBe_bank.bpmn.
"""
import copy
import importlib.util
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
QUELLE = ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn'
_spec = importlib.util.spec_from_file_location('modell_anpassen', ROOT/'prescriptive/scripts/results_100k/kuenstliche_effekte_20261120/modell_anpassen.py')
_ma = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ma)
q = _ma.q
# Nachforderungsschleife (nicht im Fast-Track-Zweig) und gemeinsame Endstücke (Storno/Ablehnung/Ende, ohne Rückweg in die Schleife)
NACHFORDERUNG = {'call_inc', 'incomplete', 'g_inc', 'validate2', 'validating2'}
GEMEINSAM = {'j_cancel', 'j_den', 'end_ok', 'end_denied', 'end_cancel', 'j_end_cancel'}


class Modell(_ma.Modell):
    def _neu(self, art):
        """Eigene Präfixe: die Basisklasse zählt ab anp_*_1, diese Ids gibt es im angepassten Modell schon."""
        self.n += 1
        ident = f'bank_{art}_{self.n}'
        assert not any(e.get('id') == ident for e in self.proc), ident
        return ident

    def entfernen(self, quelle, ziel):
        kante = self.kante(quelle, ziel)
        ident = kante.get('id')
        for knoten, kind in ((quelle, 'outgoing'), (ziel, 'incoming')):
            e = self.element(knoten)
            for c in list(e.findall(q(kind))):
                if c.text == ident:e.remove(c)
        self.proc.remove(kante)

    def nachfolger(self, ident):
        return [(f.get('targetRef'), f.get('name')) for f in self.proc.findall(q('sequenceFlow')) if f.get('sourceRef') == ident]

    def kopie_ab(self, start, ohne, gemeinsam, praefix):
        """Kopiert den von start erreichbaren Teil (ohne Knoten in ohne, gemeinsame Knoten werden nicht kopiert, sondern angebunden)."""
        knoten, offen = [], [start]
        while offen:
            k = offen.pop()
            if k in knoten or k in ohne or k in gemeinsam:continue
            knoten.append(k)
            offen += [z for z, _ in self.nachfolger(k)]
        neu = {}
        for k in knoten:
            alt = self.element(k)
            e = ET.SubElement(self.proc, alt.tag, {a: v for a, v in alt.attrib.items() if a != 'id'})
            e.set('id', f'{praefix}{k}')
            neu[k] = e.get('id')
        for k in knoten:
            for z, name in self.nachfolger(k):
                if z in ohne:continue
                self.verbinde(neu[k], neu.get(z, z), name)
        return neu


def angebot_erst_senden(m):
    """R1: Kante „weitere Variante vor Versand“ in der ersten und in Folgerunden entfernen."""
    for quelle, ziel in (('anp_xor_13', 'j_offer'), ('anp_xor_23', 'anp_xor_21')):
        assert m.element(quelle) is not None
        m.entfernen(quelle, ziel)


def vervollstaendigung_vor_annahme(m, fast_track):
    """C2 (fast_track=True) oder R2 (False): mindestens eine Vervollständigung vor der Annahme; optional Fast-Track-Zweig."""
    s = m.gateway('Diverging')
    m.umlenken(m.kante('j_src', 'anp_xor_1'), ziel=s)
    # (1) zuerst vervollständigen (≥ 1 vor A_Concept), danach die bisherigen Schleifen
    v1 = m.task('W_Complete application')
    m.verbinde(s, v1, 'zuerst vervollständigen')
    m.verbinde(v1, 'anp_xor_1')
    # (2) Konzept, dann vervollständigen (≥ 1 nach A_Concept)
    c2, v2 = m.task('A_Concept'), m.task('W_Complete application')
    m.verbinde(s, c2, 'Konzept, dann vervollständigen')
    m.verbinde(c2, v2)
    m.verbinde(v2, 'anp_xor_8')
    if not fast_track:
        # Abbruch ohne Vervollständigung bleibt erlaubt
        c3, abbruch = m.task('A_Concept'), m.task('A_Cancelled')
        m.verbinde(s, c3, 'Kunde springt nach dem Konzept ab')
        m.verbinde(c3, abbruch)
        m.verbinde(abbruch, 'j_end_cancel')
        return
    # (3) Fast Track: A_Concept → A_Accepted ohne Vervollständigung, Angebots-/Prüfteil ohne Nachforderung
    c3, g = m.task('A_Concept'), m.gateway('Diverging')
    m.verbinde(s, c3, 'Fast Track')
    m.verbinde(c3, g)
    acc, abbruch = m.task('A_Accepted'), m.task('A_Cancelled')
    neu = m.kopie_ab('j_offer', NACHFORDERUNG, GEMEINSAM, 'ft_')
    m.verbinde(g, acc, 'angenommen ohne Vervollständigung')
    m.verbinde(acc, neu['j_offer'])
    m.verbinde(g, abbruch, 'Kunde springt ab')
    m.verbinde(abbruch, 'j_end_cancel')
    m.fast_track_knoten = len(neu)


def lead_ohne_anruf(m):
    """L: Online-Anträge ohne telefonische Lead-Bearbeitung (Zweig „Rückruf nötig“ entfällt)."""
    m.entfernen('g_lead', 'leads')


def bauen(ziel, regeln):
    m = Modell(QUELLE)
    m.proc.set('id', 'bpic17_tobe_bank')
    m.proc.set('name', 'BPIC17 To-Be (Bank-Soll ' + '+'.join(regeln) + ')')
    doku = m.proc.find(q('documentation'))
    doku.text = (doku.text or '') + f" Bank-Soll-Variante 2026-12-08 (prozessmodell_bank_20261208/modell_bank.py), Regeln: {', '.join(regeln)}."
    if 'R1' in regeln:angebot_erst_senden(m)
    if 'C2' in regeln:vervollstaendigung_vor_annahme(m, fast_track=True)
    if 'R2' in regeln:vervollstaendigung_vor_annahme(m, fast_track=False)
    if 'L' in regeln:lead_ohne_anruf(m)
    Path(ziel).parent.mkdir(parents=True, exist_ok=True)
    m.schreiben(ziel)
    return m


if __name__ == '__main__':
    bauen(sys.argv[1], sys.argv[2:])
    print('geschrieben', sys.argv[1])
