# Bank-Soll-Modell `process_models/BPIC17_ToBe_bank.bpmn` (2026-12-08)

**Auftrag (Nutzer, 12-08):** Das Prozessmodell, gegen das Conformance geprüft wird, so anpassen, dass die Policy conformance-technisch etwas
bewirken kann, nicht zu viel und nicht zu wenig. Das Modell soll realistisch bleiben, und die Bank soll nicht komplett unkonform werden.
Möglichst soll das Modell so sein, wie die Bank den Prozess gerne hätte.

**Ausgangslage:** Das bisherige Modell (`BPIC17_ToBe_angepasst.bpmn`, 11-20) hält alle vier Wahlpunkte absichtlich neutral. Erlaubt sind
eine Variante vor dem Versand, Annahme mit und ohne Vervollständigung sowie Lead-Anruf ja oder nein. Deshalb liegt die Bank bei 78,6 %
konform. Die beste feste Policy brächte nur etwa +2 pp (`konformanz_spielraum_20261208`).

## Die zwei neuen Regeln (Variante V3 = R1 + C2)

1. **R1 „Erst senden, dann das nächste Angebot“:** Jedes erstellte Angebot wird versendet, bevor das nächste erstellt wird. Folgeangebote
   nach dem Versand bleiben erlaubt (nach Kundenkontakt oder Storno), ebenso mehrere Versände.
   - Unversendete Varianten sind jetzt eine Abweichung, ebenso unversendete Angebote, die storniert und ersetzt werden.
   - Warum die Bank das will: Im Simulator-RCT bringt eine Variante vor dem Versand am Punkt Nachlegen +1,2 stornierte Angebote,
     +4,6 pp abgebrochene Anträge, −3,6 pp Annahmen und +1,75 d.
   - Hinweis: Das nimmt die Entscheidung vom 2026-11-20 zurück, damals war „zwei Angebote erstellen, dann senden“ ausdrücklich konform.
2. **C2 „Fast Track nur für vollständige Anträge“:** Vor der Annahme braucht der Antrag mindestens eine Vervollständigungssitzung
   (W_Complete application, vor oder nach A_Concept).
   - Ausnahme ist der Fast Track: A_Concept → A_Accepted ohne Vervollständigung. Er ist zulässig, solange später keine Unterlagen
     nachgefordert werden (keine W_Call incomplete files / A_Incomplete).
   - Ein Fast Track mit späterer Nachforderung kostet 1 Abweichung (die fehlende Vervollständigung).
   - Warum die Bank das will: Der Fast Track ist am Konzept-Punkt 4,2 d schneller und bringt +6,2 pp Annahmen. Er lohnt sich aber nur
     bei vollständigen Anträgen.
   - Umsetzung: eigener Fast-Track-Zweig mit einer Kopie des Angebots- und Prüfteils ohne Nachforderungsschleife (in der Grafik unten).

Unverändert bleiben:
- die Projektion: A_/O_ complete, W_ start;
- der Simulator;
- die übrigen Teile des Modells.

Die Punkte „nach Vervollständigung“ (resume/suspend sind in der Projektion unsichtbar) und Leads bleiben neutral.

Erzeugung:

```
python3 modell_bank.py process_models/BPIC17_ToBe_bank.bpmn R1 C2
```

Die Datei ist identisch mit `varianten/V3.bpmn`. Dazu gibt es `BPIC17_ToBe_bank.png`.

## Messung (bewertung.md, pruefen.md; Aufbau F, 12 Seeds × 200, gepaart gegen die Bank)

| | bisher (V0) | **Bank-Soll (V3)** |
|---|---|---|
| echter BPIC17-Log (31.509 Fälle) konform | 82,4 % | **72,6 %** |
| Bank-Arm konform / Abweichungen je Fall | 78,6 % / 0,505 | **72,2 % / 0,626** |
| feste Regel (zeitoptimal) | 71,6 % (−7,0 pp) | **52,6 % (−19,6 ± 1,1 pp)** |
| olsv / olsvcf / tlsvk | 72,0 / 72,3 / 73,0 % | 52,5 / 52,7 / 53,0 % |
| cv_olsv / cv2 (Revision 02) | 74,0 / 72,8 % | 54,4 / 54,5 % |
| cv_zztf1 (viele Zusatzangebote) | 67,8 % | 25,8 % (−46,5 pp) |

**Wirkung je Wahl im Simulator-RCT** (Option per Zufall, übrige Punkte ebenfalls zufällig):
- Nachlegen: Variante statt Senden +1,41 Abweichungen, −72 pp konform.
- Konzept: Fast Track +0,52 Abweichungen, −18,6 pp. 53–59 % der Fast-Track-Fälle brauchen später Unterlagen.
- nach Vervollständigung: +0,02 (n.s.).
- Leads: withdraw +0,15. Das ist ein Artefakt: Nach withdraw folgt im RCT zur Hälfte ein zufälliger Fast Track.

**Spielraum einer Conformance-Policy gegen die Bank:**
- Mechanik: Immer senden und keinen Fast Track nehmen. Damit entfallen genau die neuen Abweichungen des Bank-Arms. Dort sind dadurch
  154 von 2.400 Fällen unkonform geworden: 133 durch R1, 24 durch C2.
- Eine Policy kommt damit auf ≈ 78,6 % zurück, dazu ≈ +2 pp alter Spielraum → **etwa +6 bis +9 pp gegen die Bank** (≈ 78–81 %).
- Additive Grenze aus RCT-Effekten, ohne das Leads-Artefakt: −0,15 Abweichungen je Fall.
- Zeitoptimale Policies verlieren dagegen ≈ 20 pp, weil sie am Konzept-Punkt den Fast Track wählen. Zeit und Conformance stehen dort
  gegeneinander; zwischen konformster und zeitoptimaler Policy liegen ≈ 26–28 pp.

**Prüfung:**
- Jeder Anstieg der Abweichungen im Bank-Arm gegenüber V0 geht auf ein Regelmuster zurück.
- Im echten Log gibt es zwei Gruppen ohne die erwarteten Muster:
  - 253 von 4.532 sind „O_Created → O_Cancelled → O_Create Offer“, also ein unversendetes Angebot, das ersetzt wird. Das entspricht R1.
  - 4 sind Grenzfälle: Fast Track, danach Abbruch während der Prüfung.
- Häufigkeit der Muster: unversendete Variante in 10,7 % der echten Fälle (Bank 8,6 %); Fast Track in 6,1 % (Bank 2,8 %), davon 53 %
  bzw. 59 % mit späterer Nachforderung.

## Verworfene Varianten

| Variante | echter Log | Bank | Regel | Grund |
|---|---|---|---|---|
| V1 nur R1 | 74,8 % | 73,1 % | 71,6 % | Spielraum ja, aber kein Zielkonflikt mit der Zeit |
| V2 nur C2 | 80,0 % | 77,6 % | 52,6 % | Zielkonflikt ja, aber Spielraum gegen die Bank nur ≈ +1–3 pp |
| V4 R1 + Vervollständigung immer Pflicht | 70,2 % | 71,3 % | 28,3 % | Strafe für Zeit-Policies zu hoch (−43 pp) |
| V5 R1 + C2 + kein Lead-Anruf | 64,3 % | 63,6 % | 52,6 % | mehr Spielraum, aber „Leads nie anrufen“ ist als Bankregel wenig glaubwürdig |

## Grenzen

- Die Wirkung ist je Punkt konstant. Ein T-Learner auf RCT-Daten schlägt an keinem Punkt die beste feste Option, weil die
  Nachforderungen im Simulator gedächtnislos sind.
  - R1 wirkt sofort und deterministisch.
  - C2 wirkt über ein Risiko, das nicht fallweise vorhersagbar ist (mittleres Risiko ≈ 0,5).
  - Die Policy muss also die richtige Option je Punkt wählen und am Konzept-Punkt Zeit gegen Risiko abwägen. Fallweise Zielgruppen gibt
    es nicht.
- RCT-Effekte gelten bei zufälligen Wahlen an den anderen Punkten. Die additive Rechnung unterschätzte im alten Modell den Regel-Arm
  (+0,01 statt +0,11).
- Für den Einsatz in Läufen ist noch nichts umgestellt:
  - q_D (historisches P90 von D) und die Referenz müssen mit dem neuen Modell neu gerechnet werden.
  - Die PSP-Bewertung von D muss den neuen Modellpfad bekommen (`konformanz_policy.abweichungen(spur, pfad)`, `--process-model`).
  - Alle bisherigen Ergebnisse bleiben auf `BPIC17_ToBe_angepasst.bpmn` bezogen.
