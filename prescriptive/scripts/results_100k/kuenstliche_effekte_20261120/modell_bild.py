"""PNG eines BPMN-Modells (2026-12-01, Nutzer: „Erstelle davon ein png: process_models/BPIC17_ToBe_angepasst.bpmn“), im Farbschema von
process_models/BPIC17_ToBe.png (A_ blau, O_ orange, W_ grün, Gateways als Raute, Enden farbig, fünf Phasen als Rahmen). Mit einem
Vergleichsmodell werden neue Knoten und Flüsse violett hervorgehoben (hier: was modell_anpassen.py gegenüber BPIC17_ToBe ergänzt hat).
Layout mit Graphviz (dot), nicht aus den BPMN-Koordinaten (die neuen Elemente haben keine). Keine Häufigkeiten (stehen nicht im Modell).
Aufruf: <python> modell_bild.py [modell.bpmn] [vergleich.bpmn]   → <modell>.png daneben (Standard: BPIC17_ToBe_angepasst gegen BPIC17_ToBe)
"""
from html import escape
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[4]
MODELL = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/"process_models/BPIC17_ToBe_angepasst.bpmn"
VERGLEICH = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT/"process_models/BPIC17_ToBe.bpmn"
NS = "{http://www.omg.org/spec/BPMN/20100524/MODEL}"
FARBE = {"A_": "#dce8f5", "O_": "#fde6cc", "W_": "#dff0d8"}
NEU = "#7b3fbf"
ENDE = {"Bewilligt": "#a5d6a7", "Abgelehnt": "#ef9a9a", "Abgebrochen": "#ffcc80"}
# Beschreibung je Aktivität (wie im Bild BPIC17_ToBe.png), je Knoten überschreibbar
TEXT = {"A_Create Application": "Antrag anlegen", "A_Submitted": "online eingereicht", "W_Handle leads": "Interessent zurückrufen",
        "A_Concept": "Antragsentwurf", "W_Complete application": "Antrag mit Kunde vervollständigen",
        "A_Accepted": "Antrag zur Bearbeitung angenommen", "O_Create Offer": "Angebot erstellen", "O_Created": "Angebot erfasst",
        "O_Sent (mail and online)": "per Post und online", "O_Sent (online only)": "nur online", "W_Call after offers": "beim Kunden nachfassen",
        "A_Complete": "Antrag vollständig, Angebot raus", "O_Cancelled": "Angebot storniert",
        "W_Validate application": "Unterlagen und Identität prüfen", "A_Validating": "Antrag in Prüfung", "O_Returned": "Unterlagen eingegangen",
        "W_Call incomplete files": "Unterlagen anfordern", "A_Incomplete": "Unterlagen fehlen", "W_Assess potential fraud": "Betrugsverdacht prüfen",
        "O_Accepted": "Angebot angenommen", "A_Pending": "bewilligt, Auszahlung", "A_Denied": "abgelehnt", "O_Refused": "Angebot zurückgezogen",
        "A_Cancelled": "Antrag abgebrochen"}
TEXT_KNOTEN = {"cancel_old": "altes Angebot stornieren", "offer2": "neues Angebot erstellen", "validate2": "nachgereichte Unterlagen prüfen",
               "validating2": "erneut in Prüfung", "cancel_other": "übrige Angebote stornieren", "anp_task_3": "Antrag vor dem Konzept bearbeiten",
               "anp_task_35": "offenes Angebot nach Bewilligung stornieren", "anp_task_40": "nach Betrugsverdacht erneut prüfen"}
# Phasen wie in BPIC17_ToBe.png (Knoten-IDs des ToBe-Modells und der Anpassung); fehlende IDs werden übergangen
PHASEN = [("1 Antrag aufnehmen", "create g_src submitted g_lead leads j_src anp_xor_1 anp_xor_2 anp_task_3 concept"),
          ("2 Antrag vervollständigen und Angebot erstellen", "anp_xor_8 anp_xor_9 complete_app g_compl accepted j_offer offer created "
           "anp_xor_13 anp_xor_14 g_chan mail online j_chan anp_xor_18 g_more"),
          ("3 Auf den Kunden warten und nachfassen", "call a_complete j_wait g_cust cancel_old anp_xor_21 offer2 created2 anp_xor_23 "
           "anp_xor_24 g_chan2 mail2 online2 j_chan2 anp_xor_28"),
          ("4 Unterlagen prüfen", "validate validating returned j_val g_val call_inc incomplete g_inc validate2 validating2 fraud g_fraud "
           "anp_task_40"),
          ("5 Entscheiden und abschließen", "j_acc o_accepted j_other g_other cancel_other a_pending anp_xor_33 anp_xor_34 anp_task_35 "
           "j_den denied j_ref refused g_ref j_cancel a_cancelled j_can o_cancelled g_can cancelled_early")]


def lesen(pfad):
    p = ET.parse(pfad).getroot().find(NS + "process")
    knoten = {e.get("id"): (e.tag.replace(NS, ""), e.get("name") or "") for e in p if e.tag not in (NS + "sequenceFlow", NS + "documentation")}
    fluesse = [(e.get("sourceRef"), e.get("targetRef"), e.get("name") or "") for e in p.findall(NS + "sequenceFlow")]
    return p.get("name") or pfad.stem, knoten, fluesse


def knoten_dot(i, art, name, neu):
    rand = f'color="{NEU}", penwidth=2.6' if neu else 'color="#333333", penwidth=1'
    if art == "task":
        farbe = next((f for p, f in FARBE.items() if name.startswith(p)), "#eeeeee")
        text = TEXT_KNOTEN.get(i, TEXT.get(name, ""))
        label = f'<<B>{escape(name)}</B><BR/><FONT POINT-SIZE="9">{escape(text)}</FONT>>'
        return f'"{i}" [shape=box, style="rounded,filled", fillcolor="{farbe}", label={label}, width=2.3, height=0.6, {rand}];'
    if art == "exclusiveGateway":
        return f'"{i}" [shape=diamond, label="×", fontsize=14, width=0.45, height=0.45, fixedsize=true, style=filled, fillcolor="#ffffff", {rand}];'
    if art == "startEvent":
        return f'"{i}" [shape=circle, label="", width=0.45, style=filled, fillcolor="#b9e0b9", color="#333333"];'
    if art == "endEvent":
        return (f'"{i}" [shape=doublecircle, label="", width=0.4, style=filled, fillcolor="{ENDE.get(name, "#dddddd")}", color="#333333", '
                f'xlabel=<<B>{escape(name)}</B>>];')
    return f'"{i}" [label="{escape(name or art)}"];'


def main():
    titel, knoten, fluesse = lesen(MODELL)
    alt_knoten, alt_fluesse = set(), set()
    if VERGLEICH and VERGLEICH.exists() and VERGLEICH != MODELL:
        _, k, f = lesen(VERGLEICH)
        alt_knoten, alt_fluesse = set(k), {(a, b) for a, b, _ in f}
    vergleich = bool(alt_knoten)
    neu_k = {i for i in knoten if vergleich and i not in alt_knoten}
    zeilen = ["digraph G {", 'graph [rankdir=TB, fontname="DejaVu Sans", nodesep=0.35, ranksep=0.45, dpi=150, bgcolor="#fcfcfb", '
              'labelloc=t, labeljust=l, fontsize=30, forcelabels=true,',
              f'  label=<<B>{escape(MODELL.stem)}</B><BR/><FONT POINT-SIZE="17">Soll-Modell der Konformitätsaufgabe (Alignment-Maßstab'
              f'{"; violett: neu gegenüber " + escape(VERGLEICH.stem) + " (modell_anpassen.py)" if vergleich else ""})</FONT><BR/> >];',
              'node [fontname="DejaVu Sans", fontsize=11];', 'edge [fontname="DejaVu Sans", fontsize=9, color="#555555", fontcolor="#444444", arrowsize=0.7];']
    vergeben = set()
    for n, (phase, ids) in enumerate(PHASEN):
        drin = [i for i in ids.split() if i in knoten]
        if not drin:
            continue
        zeilen.append(f'subgraph cluster_{n} {{ label="{escape(phase)}"; style="rounded"; color="#b5b5b5"; fontsize=13; labeljust=l; margin=14;')
        zeilen += ["  " + knoten_dot(i, *knoten[i], i in neu_k) for i in drin]
        zeilen.append("}")
        vergeben.update(drin)
    zeilen += [knoten_dot(i, *knoten[i], i in neu_k) for i in knoten if i not in vergeben]
    for a, b, name in fluesse:
        neu = vergleich and (a, b) not in alt_fluesse
        attr = [f'label="{escape(name)}"'] if name else []
        if neu:
            attr += [f'color="{NEU}"', f'fontcolor="{NEU}"', "penwidth=2"]
        zeilen.append(f'"{a}" -> "{b}" [{", ".join(attr)}];')
    if vergleich:
        zeilen.append('legende [shape=plaintext, label=<<TABLE BORDER="1" COLOR="#b5b5b5" CELLBORDER="0" CELLPADDING="5" BGCOLOR="#ffffff">'
                      '<TR><TD COLSPAN="2" ALIGN="LEFT"><B>Legende</B></TD></TR>'
                      f'<TR><TD BGCOLOR="{FARBE["A_"]}">  A_  </TD><TD ALIGN="LEFT">Antragsstatus</TD></TR>'
                      f'<TR><TD BGCOLOR="{FARBE["O_"]}">  O_  </TD><TD ALIGN="LEFT">Angebotsstatus</TD></TR>'
                      f'<TR><TD BGCOLOR="{FARBE["W_"]}">  W_  </TD><TD ALIGN="LEFT">Arbeitsschritt (Beginn)</TD></TR>'
                      f'<TR><TD><FONT COLOR="{NEU}"><B>━━</B></FONT></TD><TD ALIGN="LEFT"><FONT COLOR="{NEU}">neu in der angepassten Kopie '
                      f'({len(neu_k)} Knoten, {sum(1 for a, b, _ in fluesse if (a, b) not in alt_fluesse)} Flüsse)</FONT></TD></TR>'
                      '</TABLE>>];')
    zeilen.append("}")
    ziel = MODELL.with_suffix(".png")
    dot = "\n".join(zeilen)
    MODELL.with_suffix(".dot").write_text(dot) if "--dot" in sys.argv else None
    subprocess.run(["dot", "-Tpng", "-o", str(ziel)], input=dot.encode(), check=True)
    print("geschrieben:", ziel, f"({len(knoten)} Knoten, {len(fluesse)} Flüsse, neu {len(neu_k)} Knoten)")


if __name__ == "__main__":
    main()
