# Ein vollständiger Fall: Application_709
Revision 04 / P90 / Seed 0. Erstellt am 14. Dezember 2026.


---

## Seite 1: Ein Antrag, vier Entscheidungen

Der vollständige Fall aus dem vorigen Beispiel – mit den echten Zahlen des P90-Laufs.

Application_709 ist ein Kreditantrag über 5.000 Euro für eine Wohnungsverbesserung. Die Policy entscheidet viermal: zuerst über einen Rückruf, dann über die Bearbeitung, später über die Annahme und schließlich über das Versenden des Angebots.

| Lauf | Fall | Beobachtetes Endergebnis |
| --- | --- | --- |
| Revision 04 / P90 / Seed 0 | Application_709 / 54 Ereignisse | 21,945 Tage / 0 Conformance-Abweichungen |

### Die Regel in einem Satz

Nimm die schnellste ausreichend sicher bewertbare Option – solange ihr bewerteter Abweichungswert höchstens 2 beträgt. Sonst nimm die Option mit dem kleinsten Abweichungswert.

In diesem Fall bestehen an allen vier Punkten beide Optionen die Unsicherheitsprüfung. Deshalb wird jedes Mal die Zeitwahl mit der Conformance-Nebenbedingung geprüft.

1. Rückruf? Kein Rückruf: Zeitwert 22,303 und D-Wert 1,891 ≤ 2.

2. Am Konzept direkt annehmen? Weiterbearbeiten: Die Zeitoption hat D-Wert 2,297 > 2.

3. Nach der Vervollständigung annehmen? Annehmen: Zeitwert 19,653 und D-Wert 1,565 ≤ 2.

4. Versenden oder weiteres Angebot? Versenden: Zeitwert 19,101 und D-Wert 0,710 ≤ 2.

Lesepfad: Seite 2 rechnet Punkt 1 durch; Seiten 3–6 vertiefen Punkt 2. Seiten 7–8 behandeln Punkte 3–4. Seiten 9–10 zeigen Fallende und Bankvergleich, Seiten 11–12 alle tatsächlich beobachteten Events.


---

## Seite 2: 1. Rückruf starten oder darauf verzichten?

11.01.2016, 12:41:59 · handle_leads · raw_index 9

Der Antrag ist eingegangen. Zur Wahl stehen „Kein Rückruf“ (withdraw) und „Rückruf starten“ (start). Für jede Option liegen 300 simulierte Fortsetzungen vor: 10 Maskengruppen mit je 30 Ziehungen. T misst die Restzeit in Tagen; D zählt Abweichungen des Prefixes plus Fortsetzung.

### A. Mittelwerte und Unsicherheit aus den Rohwerten

| Option / Ziel | Summe Σ | μ = Σ / 300 | Varianzkorrektur / U_obs − U_alea/30 | S |
| --- | --- | --- | --- | --- |
| Kein Rückruf · T | 6479,3645 | 21,597882 | 4,583117 − 4,981967 | 0,000000 |
| Kein Rückruf · D | 366,0000 | 1,220000 | 0,156099 − 0,142912 | 0,114834 |
| Rückruf starten · T | 7075,5843 | 23,585281 | 4,774834 − 6,215731 | 0,000000 |
| Rückruf starten · D | 322,0000 | 1,073333 | 0,108099 − 0,110023 | 0,000000 |

Negative Werte nach der Varianzkorrektur werden auf 0 gesetzt. S_T ist die Wurzel der korrigierten Varianz geteilt durch μ_T; S_D ist nur deren Wurzel. Alle S_T-Werte liegen hier unter 0,140547 und alle S_D-Werte unter 0,432162: beide Ziele dürfen entscheiden.

### B. Mittelwert oder Risikomaß verwenden?

| Option / Ziel | P90 vs. historische Grenze | Methode | Bewertungswert |
| --- | --- | --- | --- |
| Kein Rückruf · T | 38,496 > 36,299 | ERM | 22,303 |
| Kein Rückruf · D | 4,000 > 2,000 | ERM | 1,891 |
| Rückruf starten · T | 42,699 > 36,299 | ERM | 24,465 |
| Rückruf starten · D | 4,000 > 2,000 | ERM | 1,557 |

P90 ist jeweils der 270. sortierte Wert von 300. Überschreitet P90 die historische Grenze, wird das entropische Risikomaß ERM verwendet. Seine Rechnung wird auf Seite 5 ausführlich gezeigt.

### C. Wahl treffen

Rechnung: 22,303 < 24,465 und 1,891 ≤ 2 → Kein Rückruf.

Die Rückrufoption wäre nach dem Modell konformer (1,557 statt 1,891). Die schnellere Option hält aber die Grenze ein. Deshalb wird „Kein Rückruf“ ausgeführt. Das nächste tatsächliche Event ist W_Handle leads|withdraw um 12:43:17.


---

## Seite 3: 2. Am Konzept: Woher kommen die Zahlen?

11.01.2016, 12:43:18 · annehmen_bei_konzept · raw_index 11

Jetzt kann der Antrag direkt angenommen oder regulär weiterbearbeitet werden. Die folgenden vier Seiten zeigen die ganze Rechnung dieser zentralen Entscheidung. Pro Option werden erneut 300 Fortsetzungen gezogen.

### Ein Blick in die echten Rohwerte

| Ziehung unter Maske 1 | T direkt annehmen (Tage) | D direkt annehmen |
| --- | --- | --- |
| 1 | 8,831635 | 0 |
| 2 | 9,879793 | 1 |
| 3 | 33,813184 | 4 |

Die erste Fortsetzung hat also 8,831635 Tage Restzeit und 0 Abweichungen, die zweite 9,879793 Tage und 1 Abweichung. Für die Rechnung werden alle 30 Fortsetzungen einer Maske und anschließend alle zehn Maskengruppen verwendet.

### Je 30 Ziehungen zusammenfassen: direkt annehmen

| Maske k | T-Mittel m_k | T-Varianz v_k | D-Mittel m_k | D-Varianz v_k |
| --- | --- | --- | --- | --- |
| 1 | 21,41863 | 134,64105 | 2,06667 | 4,96092 |
| 2 | 27,42772 | 194,35455 | 2,00000 | 3,17241 |
| 3 | 20,30368 | 95,85398 | 1,23333 | 1,77126 |
| 4 | 21,80994 | 206,06081 | 2,13333 | 5,15402 |
| 5 | 29,04274 | 430,40205 | 1,90000 | 2,57586 |
| 6 | 20,91875 | 184,33617 | 1,36667 | 2,92989 |
| 7 | 20,90233 | 93,08946 | 2,16667 | 5,86782 |
| 8 | 21,62292 | 191,00828 | 2,23333 | 4,66782 |
| 9 | 23,18120 | 211,54677 | 1,96667 | 3,27471 |
| 10 | 21,79707 | 240,55898 | 1,43333 | 2,32299 |

Rechnung: μ_T = 6.852,749238 / 300 = 22,842497 Tage
μ_D = 555 / 300 = 1,850000 Abweichungen

m_k ist das Mittel der 30 Werte; v_k ihre Stichprobenvarianz mit Divisor 29. Die vollständigen 2.400 Ziehungen aller vier Entscheidungen sind zusätzlich in dokumentation/Rechenbeispiel_Application_709_ziehungen.csv gespeichert.


---

## Seite 4: 2. Reicht die Sicherheit für einen Vergleich?

Dieselbe Entscheidung am Konzept – Schritt 1 der eigentlichen Policy-Rechnung.

Die Policy trennt zwei Arten von Streuung. Innerhalb einer Maskengruppe unterscheiden sich die zufälligen Prozessverläufe. Zwischen den Gruppen unterscheiden sich die Mittelwerte unter anderen Encoder-Dropout-Masken. Der Decoder-Maskensatz bleibt für diese Entscheidung gemeinsam fest.

Rechnung: U_alea = Mittel der 10 Gruppenvarianzen
U_obs = Varianz der 10 Gruppenmittel (Divisor 9)
U_korr = max(0; U_obs − U_alea / 30)

| Option / Ziel | U_obs | U_alea / 30 | U_korr | S |
| --- | --- | --- | --- | --- |
| Weiterbearbeiten / T | 5,254764 | 6,553537 | 0,000000 | 0,000000 |
| Weiterbearbeiten / D | 0,125136 | 0,101211 | 0,023925 | 0,154677 |
| Direkt annehmen / T | 8,796277 | 6,606174 | 2,190103 | 0,064787 |
| Direkt annehmen / D | 0,133395 | 0,122326 | 0,011069 | 0,105211 |

### Direkt annehmen: die Zeitunsicherheit vollständig einsetzen

Rechnung: U_korr,T = 8,796277 − 198,185208 / 30
= 8,796277 − 6,606174 = 2,190103
S_T = √2,190103 / 22,842497 = 0,064787

### Direkt annehmen: die D-Unsicherheit vollständig einsetzen

Rechnung: U_korr,D = 0,133395 − 3,669770 / 30
= 0,133395 − 0,122326 = 0,011069
S_D = √0,011069 = 0,105211

0,064787 ≤ 0,140547 und 0,105211 ≤ 0,432162: Direkt annehmen ist in beiden Zielen ausreichend stabil bewertet. Weiterbearbeiten besteht beide Prüfungen ebenfalls. Damit gilt can_T = can_D = wahr. Die Policy darf Zeit und Conformance vergleichen.

„Sicher“ bedeutet hier: Der kalibrierte Unsicherheitsfilter ist bestanden. Es bedeutet nicht, dass die Modellprognose garantiert richtig ist. Gerechnet wurde mit unrundeten Rohwerten; die angezeigten Zahlen sind gerundet.


---

## Seite 5: 2. Warum 1,85 Abweichungen zu 2,297 werden

Dieselbe Entscheidung am Konzept – Schritt 2: die risikobewerteten Werte bestimmen.

Die 300 Abweichungswerte für „Direkt annehmen“ verteilen sich so:

| D-Wert | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Anzahl | 71 | 101 | 49 | 32 | 14 | 13 | 10 | 4 | 4 | 1 | 1 |

Rechnung: Mittelwert: (0·71 + 1·101 + 2·49 + … + 10·1) / 300
= 555 / 300 = 1,850000

Für P90 werden die Werte sortiert. Bis D = 4 liegen 267 Ziehungen. Die Plätze 268 bis 280 haben D = 5. Der 270. Wert ist deshalb 5. Weil 5 > 2 (historische ERM-Grenze) gilt, nimmt die Policy das Risikomaß ERM statt des Mittelwerts.

### Das entropische Risikomaß ausrechnen

Rechnung: ERM(Y) = (s / 0,2) · ln[Summe exp(0,2·Y/s) / 300]

Für D ist s = 1. Große Abweichungen erhalten durch die Exponentialfunktion mehr Gewicht. Die Häufigkeiten aus der Tabelle können direkt eingesetzt werden:

Rechnung: Summe = 71·exp(0) + 101·exp(0,2) + 49·exp(0,4)
+ … + 1·exp(2,0) = 474,936929
ERM_D = 5 · ln(474,936929 / 300) = 2,296998

Für T ist s = 21,916021790 Tage. Damit ist der Faktor s/0,2 = 109,580109. Nach demselben Verfahren ergeben sich für beide Optionen:

| Option / Ziel | P90 > Grenze | Mittel exp(0,2·Y/s) | ERM = Bewertungswert |
| --- | --- | --- | --- |
| Weiterbearbeiten / T | 44,019 > 35,806 | 1,265347058 | 25,789288 |
| Weiterbearbeiten / D | 3,000 > 2,000 | 1,364837087 | 1,555175 |
| Direkt annehmen / T | 40,885 > 35,806 | 1,242643318 | 23,805273 |
| Direkt annehmen / D | 5,000 > 2,000 | 1,583123098 | 2,296998 |

Alle vier ERM-Schalter sind an diesem Punkt aktiv. Für direktes Annehmen bei T beispielsweise: 109,580109 · ln(1,242643318) = 23,805273 Tage.


---

## Seite 6: 2. Jetzt fällt die Entscheidung

Dieselbe Entscheidung am Konzept – Schritt 3: Zeitwahl prüfen und gegebenenfalls wechseln.

| Option | Zeitwert (Tage) | Abweichungswert |
| --- | --- | --- |
| Weiterbearbeiten | 25,789 | 1,555 |
| Direkt annehmen | 23,805 | 2,297 |

### Zuerst: Welche Option ist schneller?

Rechnung: 25,789288 − 23,805273 = 1,984016 Tage
→ Direkt annehmen hat den kleineren Zeitwert.

### Dann: Hält diese Option die Abweichungsgrenze ein?

Rechnung: D-Wert von direkt annehmen: 2,296998
Grenze: 2,000000
2,296998 > 2,000000 → Grenze überschritten.

### Deshalb: Die konformere Option wählen

Rechnung: 1,555175 < 2,296998
→ Weiterbearbeiten wird ausgeführt.

Genau das steht im Audit: selected = W_Complete application|start; reason = constraint_violated. Das aktive Ziel ist D. Die Policy nimmt den langsameren Zeitwert in Kauf, um den kleineren Abweichungswert zu wählen.

### Was danach tatsächlich passiert

Am 12.01. um 11:15:52 startet W_Complete application. Um 11:17:20 wird die Bearbeitung ausgesetzt. An diesem neuen Prefix entsteht die dritte Entscheidung – mit frisch gezogenen Fortsetzungen und neu berechneten Werten.

Die Differenz von 1,984016 Tagen ist eine Differenz der Modellbewertungen. Sie ist kein gemessener Zeitverlust dieses Falls und wird nicht auf die tatsächliche Durchlaufzeit aufaddiert. Die beiden Alternativwelten wurden an dieser Stelle nicht beide ausgeführt.


---

## Seite 7: 3. Nach der Vervollständigung: annehmen

12.01.2016, 11:17:20 · annehmen_nach_vervollstaendigung · raw_index 173

Der Antrag wurde inzwischen bearbeitet. Zur Wahl stehen Weiterbearbeiten (resume) und Annehmen. Weil der Prefix jetzt anders ist, ändern sich auch die Prognosen. Die vorangegangene Ablehnung des Fast Tracks verbietet die spätere Annahme nicht.

### A. Aus den 300 Werten je Option rechnen

| Option / Ziel | Summe Σ | μ = Σ / 300 | Varianzkorrektur / U_obs − U_alea/30 | S |
| --- | --- | --- | --- | --- |
| Weiterbearbeiten · T | 7251,3684 | 24,171228 | 8,970530 − 7,702869 | 0,046580 |
| Weiterbearbeiten · D | 405,0000 | 1,350000 | 0,191914 − 0,131314 | 0,246169 |
| Direkt annehmen · T | 5895,7553 | 19,652518 | 4,532782 − 4,390993 | 0,019160 |
| Direkt annehmen · D | 297,0000 | 0,990000 | 0,090630 − 0,117759 | 0,000000 |

Alle S_T-Werte ≤ 0,140547 und alle S_D-Werte ≤ 0,432162: beide Ziele dürfen entscheiden. Die Formeln sind dieselben wie auf Seite 4.

### B. Den passenden Bewertungswert bestimmen

| Option / Ziel | P90 vs. historische Grenze | Methode | Bewertungswert |
| --- | --- | --- | --- |
| Weiterbearbeiten · T | 43,087 > 36,527 | ERM | 25,308 |
| Weiterbearbeiten · D | 3,000 > 2,000 | ERM | 1,976 |
| Direkt annehmen · T | 34,714 ≤ 36,527 | Mittelwert | 19,653 |
| Direkt annehmen · D | 3,000 > 2,000 | ERM | 1,565 |

Hier ist der Zeit-Schalter für „Annehmen“ aus: 34,714 ≤ 36,527. Deshalb gilt V_T = μ_T = 19,652518 Tage. ERM wäre 20,280785, wird für diese Option bei T aber nicht verwendet. Für ihre Abweichungen gilt dagegen P90 = 3 > 2; dort wird ERM = 1,565019 benutzt.

### C. Zeitwahl und Grenze vergleichen

Rechnung: 19,652518 < 25,308094 und 1,565019 ≤ 2
→ Annehmen wird ausgeführt.

Das Ereignis A_Accepted tritt tatsächlich am 12.01. um 14:00:35 ein. Der Zeitwert ist eine Restzeitprognose bis zum Fallende, keine Wartezeit bis A_Accepted.


---

## Seite 8: 4. Angebot versenden

12.01.2016, 14:03:16 · angebot_nachlegen · raw_index 249

Nach der Annahme wird ein Angebot erstellt. Jetzt kann das vorhandene Angebot versendet oder ein weiteres erstellt werden. Dies ist der erste Besuch dieses Wahlpunkts; damit darf die Policy hier eingreifen.

### A. Aus den Rohwerten rechnen

| Option / Ziel | Summe Σ | μ = Σ / 300 | Varianzkorrektur / U_obs − U_alea/30 | S |
| --- | --- | --- | --- | --- |
| Angebot versenden · T | 5522,7995 | 18,409332 | 4,669823 − 4,816592 | 0,000000 |
| Angebot versenden · D | 213,0000 | 0,710000 | 0,094580 − 0,092441 | 0,046256 |
| Weiteres Angebot · T | 5945,9160 | 19,819720 | 3,551717 − 5,851569 | 0,000000 |
| Weiteres Angebot · D | 636,0000 | 2,120000 | 0,091407 − 0,118506 | 0,000000 |

Auch hier sind Zeit und D für beide Optionen ausreichend sicher: alle Sicherheitswerte liegen unter ihren jeweiligen Grenzen.

### B. Den passenden Bewertungswert bestimmen

| Option / Ziel | P90 vs. historische Grenze | Methode | Bewertungswert |
| --- | --- | --- | --- |
| Angebot versenden · T | 34,642 > 30,955 | ERM | 19,101 |
| Angebot versenden · D | 2,000 ≤ 2,000 | Mittelwert | 0,710 |
| Weiteres Angebot · T | 36,659 > 30,955 | ERM | 20,649 |
| Weiteres Angebot · D | 4,000 > 2,000 | ERM | 2,754 |

Beim Versenden gilt für D genau P90 = 2. Das ist gleich der historischen Grenze. ERM wird aber nur bei einem strikt größeren P90 aktiviert. Daher bleibt V_D = μ_D = 213 / 300 = 0,710000. Der berechenbare ERM-Wert 1,161413 wird hier nicht zur Wahl benutzt.

### C. Entscheiden

Rechnung: 19,101076 < 20,649237 und 0,710000 ≤ 2
→ Das Angebot wird versendet.

O_Sent (mail and online) tritt tatsächlich am 12.01. um 14:03:36 ein. Im restlichen Fall gibt es keine weitere auditierte Policy-Entscheidung. Spätere Validierungen und Nachfragen gehören zur normalen Prozessfortsetzung.


---

## Seite 9: Vom letzten Eingriff bis zum Fallende

### Die tatsächliche Durchlaufzeit

Nach dem Versenden folgen Kundenkontakt, Rückgabe der Unterlagen, Validierung und Nachfragen wegen unvollständiger Unterlagen. Am 02.02. endet der Fall mit A_Pending und dem Abschluss der Validierung. Die vollständigen 54 Events stehen auf Seiten 11–12.

Rechnung: Start: 11.01.2016, 12:41:58,163801
Ende: 02.02.2016, 11:23:21,795667
Differenz: 21 Tage + 22:41:23,631866

Rechnung: Durchlaufzeit = 1896083,631866 Sekunden / 86.400
= 21,945412406 Tage

### Die tatsächliche Konformität

Für das Alignment bleiben A_* und O_* mit Lifecycle complete sowie W_* mit Lifecycle start erhalten. Dadurch werden aus den 54 Events diese 19 Modellaktivitäten:

A_Create Application → A_Submitted → A_Concept → W_Complete application → A_Accepted → O_Create Offer → O_Created → O_Sent (mail and online) → W_Call after offers → A_Complete → W_Validate application → A_Validating → O_Returned → W_Call incomplete files → A_Incomplete → W_Validate application → A_Validating → O_Accepted → A_Pending

Das neu berechnete optimale Alignment ordnet alle 19 Aktivitäten synchron zu. Es benötigt 15 stille Modellübergänge und keinen sichtbaren Log- oder Modellzug. Die stillen Übergänge kosten je 1; sichtbare Abweichungen würden je 10.000 kosten.

Rechnung: Alignmentkosten = 15
D = 15 // 10.000 = 0 → Der Fall ist konform.

Die Abweichungswerte während der Entscheidungen waren Prognosen aus vielen möglichen Fortsetzungen. Dass am Ende D = 0 eintritt, steht deshalb nicht im Widerspruch zu einem vorhergesagten Wert von beispielsweise 1,555. „//“ ist Ganzzahldivision.


---

## Seite 10: Was der Bankvergleich bei diesem Fall zeigt

| Gemessene Größe | Policy-Lauf | Banklauf |
| --- | --- | --- |
| Start | 11.01.2016, 12:41:58 | 11.01.2016, 12:41:58 |
| Ende | 02.02.2016, 11:23:21 | 03.02.2016, 15:11:35 |
| Durchlaufzeit | 21,945412406 Tage | 23,103901834 Tage |
| Abweichungen | 0 | 0 |
| Ereignisse | 54 | 66 |

Rechnung: Zeitvorteil = Bankdauer − Policydauer
= 23,103901834 − 21,945412406
= 1,158489428 Tage

### Warum dieser Vorteil nicht allein der Konzeptentscheidung gehört

An allen vier Entscheidungspunkten dieses Falls hatte die Bankziehung im lokalen Audit dieselbe Option wie die Policy. Die Policy wählt also viermal explizit, ändert dabei aber keine der vier lokal gezogenen Bankoptionen. Der vollständige Bankvergleich ist ein eigener Simulationslauf. Dort teilen die Fälle Ressourcen unter einem anderen Gesamtverhalten der Policy. Gleiche lokale Optionen sichern deshalb keine identischen Ereigniszeiten oder Folgeverläufe.

Die 1,158 Tage sind der beobachtete Unterschied des gepaarten Falls zwischen den beiden Gesamtläufen. Daraus lässt sich für diesen Fall keine isolierte Zeitwirkung einer einzelnen Option berechnen.

### Datenbasis und Prüfung

Lauf: prescriptive/policies/uncertainty_policy/results/cv4_c90_12seeds_20261208/
Originalquellen: config.json; seed0/online/audit/{decisions.json, draw_index.json, draws.npz}; seed0/online/events.pkl; seed0/online/cases.csv; seed0/paired_cases.csv; BPIC17_ToBe_bank.bpmn.
Nachgerechnet: alle 16 Option-Ziel-Bewertungen, alle vier Policy-Wahlen, die Falldauer, der gepaarte Vorteil und das exakte End-Alignment. Die Rechnungen verwenden ungerundete Werte.

Begleitdateien unter dokumentation/: Rechenbeispiel_Application_709_ziehungen.csv (2.400 Zeilen), …_kennzahlen.csv (16 Zeilen), …_events.csv (54 Zeilen) und …_pruefung.json mit Daten und Quellprüfsummen. Es wurden keine neuen Suffixe gezogen und kein neuer Online-Fall simuliert. Erstellt am 14.12.2026.


---

## Seite 11: Alle tatsächlichen Events (1/2)

Zeitstempel wie im gespeicherten Lauf; Simulationstermine im Jahr 2016. Markierte Zeilen zeigen die vier ausgeführten Policy-Optionen.

| Nr. | Zeitpunkt | Aktivität | Lifecycle |
| --- | --- | --- | --- |
| 1 | 11.01.2016 12:41:58 | A_Create Application | complete |
| 2 | 11.01.2016 12:41:59 | A_Submitted | complete |
| 3 | 11.01.2016 12:41:59 | W_Handle leads | schedule |
| 4 | 11.01.2016 12:43:17 | W_Handle leads | withdraw |
| 5 | 11.01.2016 12:43:18 | W_Complete application | schedule |
| 6 | 11.01.2016 12:43:18 | A_Concept | complete |
| 7 | 12.01.2016 11:15:52 | W_Complete application | start |
| 8 | 12.01.2016 11:17:20 | W_Complete application | suspend |
| 9 | 12.01.2016 14:00:35 | A_Accepted | complete |
| 10 | 12.01.2016 14:03:14 | O_Create Offer | complete |
| 11 | 12.01.2016 14:03:16 | O_Created | complete |
| 12 | 12.01.2016 14:03:36 | O_Sent (mail and online) | complete |
| 13 | 12.01.2016 14:03:37 | W_Complete application | ate_abort |
| 14 | 12.01.2016 14:03:38 | W_Call after offers | schedule |
| 15 | 12.01.2016 14:03:38 | W_Call after offers | start |
| 16 | 12.01.2016 14:03:39 | A_Complete | complete |
| 17 | 12.01.2016 14:04:15 | W_Call after offers | suspend |
| 18 | 16.01.2016 13:57:05 | W_Call after offers | resume |
| 19 | 16.01.2016 13:57:24 | W_Call after offers | suspend |
| 20 | 22.01.2016 16:12:29 | W_Call after offers | ate_abort |
| 21 | 22.01.2016 16:12:29 | W_Validate application | schedule |
| 22 | 22.01.2016 16:12:30 | W_Validate application | start |
| 23 | 22.01.2016 16:12:31 | A_Validating | complete |
| 24 | 22.01.2016 16:12:39 | O_Returned | complete |
| 25 | 22.01.2016 16:16:34 | W_Validate application | complete |
| 26 | 22.01.2016 16:16:35 | W_Call incomplete files | schedule |
| 27 | 22.01.2016 16:16:36 | W_Call incomplete files | start |

Die Policy wird vor der Ausführung der Option befragt: bei Event 3 (Leads), 6 (Konzept), 8 (Bearbeitung ausgesetzt) und 11 (Angebot erstellt). Die gewählten Optionen erscheinen anschließend als Events 4, 7, 9 und 12. Die exakten Zeitstempel mit Mikrosekunden stehen in der begleitenden Events-CSV.


---

## Seite 12: Alle tatsächlichen Events (2/2)

Zeitstempel wie im gespeicherten Lauf; Simulationstermine im Jahr 2016. Markierte Zeilen zeigen die vier ausgeführten Policy-Optionen.

| Nr. | Zeitpunkt | Aktivität | Lifecycle |
| --- | --- | --- | --- |
| 28 | 22.01.2016 16:16:37 | A_Incomplete | complete |
| 29 | 22.01.2016 16:17:29 | W_Call incomplete files | suspend |
| 30 | 25.01.2016 20:19:41 | W_Call incomplete files | resume |
| 31 | 25.01.2016 20:20:29 | W_Call incomplete files | suspend |
| 32 | 26.01.2016 08:42:43 | W_Call incomplete files | resume |
| 33 | 26.01.2016 08:44:52 | W_Call incomplete files | suspend |
| 34 | 29.01.2016 11:25:14 | W_Call incomplete files | resume |
| 35 | 29.01.2016 11:29:21 | W_Call incomplete files | suspend |
| 36 | 01.02.2016 07:50:55 | W_Call incomplete files | ate_abort |
| 37 | 01.02.2016 07:50:56 | W_Validate application | schedule |
| 38 | 01.02.2016 07:50:56 | W_Validate application | start |
| 39 | 01.02.2016 07:50:57 | A_Validating | complete |
| 40 | 01.02.2016 07:51:03 | W_Validate application | suspend |
| 41 | 01.02.2016 09:14:55 | W_Validate application | resume |
| 42 | 01.02.2016 09:15:00 | W_Validate application | suspend |
| 43 | 02.02.2016 09:01:04 | W_Validate application | resume |
| 44 | 02.02.2016 09:01:19 | W_Validate application | suspend |
| 45 | 02.02.2016 09:25:46 | W_Validate application | resume |
| 46 | 02.02.2016 09:26:56 | W_Validate application | suspend |
| 47 | 02.02.2016 09:27:50 | W_Validate application | resume |
| 48 | 02.02.2016 09:39:43 | W_Validate application | suspend |
| 49 | 02.02.2016 09:57:51 | W_Validate application | resume |
| 50 | 02.02.2016 10:07:17 | W_Validate application | suspend |
| 51 | 02.02.2016 11:22:09 | W_Validate application | resume |
| 52 | 02.02.2016 11:23:21 | O_Accepted | complete |
| 53 | 02.02.2016 11:23:21 | A_Pending | complete |
| 54 | 02.02.2016 11:23:21 | W_Validate application | complete |

Die letzte Falldauer verwendet den präzisen Zeitstempel von Event 54, einschließlich Mikrosekunden. Mehrere Resume- und Suspend-Events sind Teil der normalen Fortsetzung. In diesem Abschnitt gibt es keine weitere Policy-Entscheidung.
