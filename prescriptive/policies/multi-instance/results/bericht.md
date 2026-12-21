# Globale Ressourcenoptimierung, Stufe 1: Karte, BILP und Abdeckung (12.12.2026)

BPIC17-Simulator unverändert, Control Flow und Zuteilung der Bank, Berechtigung OrdinoR mit mindestens 30 Ausführungen, PSP ZZ-TF1 Epoche 25.
Zwei Läufe (Seeds 0 und 1) mit je 4.500 Fällen, je 30 Pläne an 5 Werktagen ab Tag 35. Pläne wurden berechnet, aber nicht ausgeführt.
Einzelheiten: `abdeckung.md`, `abdeckung_seed*/potenzial.md`.

## Ergebnis

1. **Mit der Hüllen-Regel bleibt fast alles unbesetzt.** Alle 60 harten BILPs sind bewiesen unlösbar. Im Median sind 9,0 % der rund
   1.140 Sessions besetzt (6,4 bis 11,0 %). Bis zu 708 Fälle überschneiden sich, im Dienst sind 17 bis 27 Mitarbeiter. Eine Hülle ist im Median
   140 h lang, eine Session dauert im Median 1,5 min.
   Gründe: 54 % der Sessions scheitern an Hüllen anderer Fälle, bei 37 % ist am P10-Start niemand Geeignetes im Dienst.
2. **Eine Arbeitszeitgrenze würde die Karte füllen.** Bedingung: Der Mitarbeiter ist irgendwann zwischen P10 und P90 des Starts im Dienst,
   und je Tag wird höchstens seine Dienstzeit verplant. Dann sind rechnerisch praktisch 100 % besetzbar (LP, Obergrenze).
3. **Der Plan hält trotzdem nur 1 bis 2 Anfragen.** Von den Anfragen der nächsten Stunde stehen 47 % in der Karte, von denen der nächsten
   24 h 30 %. Meist ist der Fall bekannt, aber die Session liegt unter 70 %. Bei jeder unbekannten Anfrage verlangt die Spezifikation eine
   Neuplanung. Das sind rund 900 Anfragen je Werktag und etwa 4 s je Plan, also etwa 1 h Rechenzeit je simuliertem Werktag.
4. **Der Spielraum ist klein.** Nachgespielt mit den tatsächlichen Zeiten und Dauern (Sessions bis 12 h):

   | Zuteilung | Seed 0 | Seed 1 |
   | --- | --- | --- |
   | Bank | 46.423 € | 46.757 € |
   | billigster Freier (Cheapest Available) | 37.925 € | 38.002 € |
   | Optimum bei bekannter Zukunft | 36.700 € | 36.598 € |

   Auch perfekte Voraussicht spart gegenüber „billigster Freier“ nur 3,2 % und 3,7 %. Ohne Sessions über 4 h oder über 1 h sind es 2,1 bis 2,5 %.

## Güte der Prognose

- Häufigkeit gut kalibriert: vorhergesagt 78,4 %, eingetreten 78,1 %.
- Starts vor P10 16,0 %, Starts nach P90 11,4 %, Enden nach P90 11,3 % (Soll je 10 %).
- **Sessiondauer deutlich zu lang:** im Mittel 19,8 min vorhergesagt, 4,1 min tatsächlich. D_i im BILP ist damit etwa fünfmal zu groß.

## Einschränkungen

- Die Stundensätze sind künstlich (40, 55, 70 €). Die Prozentwerte gelten für diese Sätze.
- Der Vergleich in Punkt 4 hält Anfragezeiten und Dauern fest; die Dauer hängt nicht vom Mitarbeiter ab. Anfragen ohne Freien (rund 1 %)
  rechnen mit dem billigsten Mitarbeiter im Dienst, Wartezeit ist nicht bewertet.
- In Seed 0 machen 3 Sessions über 12 h 40 % der Arbeitsstunden aus (eine dauert 478 h); sie sind in der Tabelle ausgelassen.

## Nachtrag: weniger Mitarbeiter (`check_scarcity.py`, `knappheit/`)

Ankünfte wie im Log, Mitarbeiter zufällig entfernt; jede Tätigkeit und Lohnstufe behält etwa denselben Anteil der Dienststunden
(größte Abweichung 6,5 Prozentpunkte). 4.500 Fälle, Tage 35 bis 55, Mittel über Seeds 0 und 1, ohne PSP.

| Personal | Mitarbeiter | Auslastung | Bank €/h | billigster Freier €/h | Ersparnis durch perfekte Voraussicht | Schranke | Warten h | Durchlaufzeit Tage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100 % | 101 | 33 % | 55,6 | 46,6 | 4,1 % | 8,3 % | 0,41 | 22,1 |
| 75 % | 76 | 45 % | 55,9 | 48,8 | 4,6 % | 8,9 % | 0,43 | 22,6 |
| 50 % | 50 | 67 % | 55,7 | 52,8 | 2,8 % | 4,9 % | 0,55 | 23,1 |
| 40 % | 40 | 79 % | 54,6 | 52,7 | 2,9 % | 3,9 % | 1,09 | 23,0 |

Auslastung, Warten und Durchlaufzeit gelten für „billigster Freier“. Die Ersparnis ist relativ dazu: gleiche Startzeiten, Zukunft bekannt.
Die Schranke erlaubt, Arbeit innerhalb des Tages beliebig zu verschieben und zu teilen; sie ist nicht erreichbar.

- **Knappheit vergrößert den Spielraum nicht.** Sind fast alle beschäftigt, arbeiten die Teuren ohnehin mit und es gibt kaum noch eine Wahl. Auch
  der Vorteil von „billigster Freier“ gegenüber der Bank schrumpft von 16 % auf 3,5 % je Arbeitsstunde.
- **Auch beim Warten hilft bessere Zuteilung wenig.** Nachgespielt der Reihe nach bei 40 % Personal: 1,10 h; dürfte jeder im Dienst alles, 0,97 h.
- Grenzen: künstliche Stundensätze; Dauer unabhängig vom Mitarbeiter im Optimum; nur eine Auswahl der Mitarbeiter je Stufe.

## Nachtrag 14.12.: Für wie viele Fälle ist die Hüllen-Regel lösbar? (`check_size.py`, `groesse.csv`)

Zufällig n aktive Fälle aus 30 gespeicherten Plänen, je 3 Ziehungen. Anteil lösbarer harter BILPs:

| aktive Fälle | wie in der Spezifikation, alle Mitarbeiter | nur Hüllen, alle Mitarbeiter | nur Hüllen, halb so viele |
| --- | --- | --- | --- |
| 10 | 9 % | 100 % | 92 % |
| 20 | 0 % | 98 % | 88 % |
| 30 | 0 % | 100 % | 69 % |
| 40 | 0 % | 87 % | 53 % |
| 60 | 0 % | 74 % | 17 % |
| 120 | 0 % | 14 % | 0 % |
| 200 | 0 % | 0 % | 0 % |

„Nur Hüllen“ lässt Sessions weg, für die am P10-Start niemand im Dienst ist. Tatsächlich sind rund 1.600 Fälle aktiv. Bei 30 Fällen und 101
Mitarbeitern läge die Auslastung bei etwa 0,6 % (heute 33 %): lösbar ist die Hüllen-Regel nur dort, wo es nichts zu optimieren gibt.

## Nachtrag 14.12.: Mitarbeiter sind verschieden schnell (`check_employee_speed.py`, `check_speed_planning.py`, `tempo/`)

**Unterschiede im echten Log.** Zufall und beobachtbare Fallmerkmale sind herausgerechnet; Dauern bei 60 min gekappt.

| Tätigkeit | Mittel je Session | schnellste 10 % | langsamste 10 % | Korrelation der Zeithälften | Korrelation echt / Simulator |
| --- | --- | --- | --- | --- | --- |
| Validate application | 6,4 min | −53 % | +78 % | 0,81 | 0,91 |
| Complete application | 5,8 min | −32 % | +35 % | 0,83 | 0,70 |
| Call incomplete files | 3,0 min | −43 % | +37 % | 0,68 | 0,79 |
| Call after offers | 2,7 min | −35 % | +61 % | 0,80 | 0,89 |
| Handle leads | 1,9 min | −33 % | +31 % | 0,87 | 0,67 |

Schnelle Mitarbeiter verteilen die Arbeit im echten Log nicht nur auf mehr kurze Sessions: Auch die restliche Arbeit im Fall ist kleiner. Im
Simulator gilt das bei Validate application und Call incomplete files nur abgeschwächt.

**Was lässt sich damit sparen?** Nachspiel der Aufgaben aus `knappheit/` (3 Wochen, Seeds 0 und 1, ohne Aufgaben über 2 h). Gewählt wird mit dem Tempo
der ersten Zeithälfte, abgerechnet mit dem der zweiten. Sofortregel: unter den Freien der mit dem kleinsten Stundensatz x Tempo.

| Personal | Sofortregel gegen „billigster Freier“ | Planung, mittlere Dauer | Planung, typische Dauer | Planung, exakte Dauer | Optimum, ganze Zukunft bekannt |
| --- | --- | --- | --- | --- | --- |
| 100 % | −20,5 % | +2,6 % | +0,9 % | −5,4 % | −6,4 % |
| 75 % | −20,3 % | +3,5 % | +1,9 % | – | −6,2 % |
| 50 % | −8,2 % | +2,6 % | +0,7 % | −5,3 % | −8,0 % (nur Seed 1) |
| 40 % | −3,6 % | +2,0 % | +0,1 % | – | −7,3 % |

Die vier rechten Spalten sind Kosten gegenüber der Sofortregel (minus = billiger). „Planung“ plant bei jeder neuen Aufgabe neu und kennt alle Aufgaben der
nächsten 30 min mit Startzeit. Der Gewinn kommt also nur aus der exakten Dauer der einzelnen Aufgabe, nicht aus dem Wissen, was als Nächstes kommt.
Das PSP kennt beides nicht: Das Startfenster (P10 bis P90) ist im Median 133 h breit und nur bei 0,1 % der Sessions höchstens 4 h.

**Folgerung:** Eine globale Vorausplanung mit PSP-Suffixen hat in BPIC17 keinen erkennbaren Nutzen gegenüber einer Sofortregel. Der Hebel ist das Tempo je
Mitarbeiter und Tätigkeit.

Grenzen: Nachspiel mit festen Ankunftszeiten, keine Rückwirkung auf den Fall; künstliche Stundensätze; Beobachtungsdaten (verdeckt leichtere Fälle möglich);
ob Schnelle mehr Fehler machen, ist nicht geprüft. Der Dienstplan gilt als vorab bekannt.

## Nachtrag 14.12.: Wie breit muss das Startfenster für 90 % sein? (`check_interval.py`, `intervall.csv`)

Nur Aufgaben, die eintreten. Breiten als Median in Tagen; die Dehnung ist an einem Seed bestimmt und am anderen geprüft.

| Aufgabe | tritt ein | P10–P90: Breite / trifft | P5–P95: Breite / trifft | nötig für 90 % | 90 % beginnen innerhalb von … ab jetzt |
| --- | --- | --- | --- | --- | --- |
| Validate application | 70 % | 11,6 / 70 % | 14,7 / 80 % | 15,9 | 13,9 |
| Call incomplete files | 72 % | 5,2 / 55 % | 6,4 / 68 % | 7,2 | 6,9 |
| Call after offers | 89 % | 2,2 / 77 % | 3,0 / 86 % | 3,1 | 4,1 |
| Complete application | 87 % | 1,4 / 80 % | 1,8 / 88 % | 1,8 | 1,3 |

## Nachtrag 14.12.: Sagt das PSP am Sonntag die Schritte der nächsten Woche voraus, auch die Schicht? (`check_week_forecast.py`, `woche/`)

Echtes Log, 46 Sonntage (7.2. bis 18.12.2016), 17.971 Fallwochen aus Testfällen, die das PSP im Training nicht gesehen hat. Stand Sonntag 24 Uhr
Ortszeit, Vorhersage für Montag bis einschließlich Sonntag, nur Fälle, die am Sonntag schon offen sind. Der Schritt „kommt vor“, wenn ihn jemand beginnt.

**Ob der Schritt in der Woche vorkommt.** „PSP sagt ja“ heißt: in mindestens 50 von 100 Suffixen. AUC: 0,5 = raten, 1 = perfekt.

| Schritt | kommt vor | PSP sagt ja und hat recht | so viele Vorkommen findet es | AUC PSP | AUC Boosting |
| --- | --- | --- | --- | --- | --- |
| Call after offers | 26 % | 90 % | 94 % | 0,97 | 0,98 |
| Complete application | 7 % | 76 % | 96 % | 0,98 | 1,00 |
| Handle leads | 0,4 % | 100 % | 95 % | 1,00 | 1,00 |
| Call incomplete files | 22 % | 59 % | 41 % | 0,76 | 0,80 |
| Validate application | 32 % | 52 % | 48 % | 0,73 | 0,77 |
| Assess potential fraud | 0,5 % (86) | 100 % | 38 % | 0,73 | 0,81 |

Shortened completion (5) und Personal Loan collection (0) sind zu selten.

**In welcher Schicht** (4 Stunden: 5–9, 9–13, 13–17, 17–21, 21–1, 1–5 Uhr; 42 je Woche). Nur Fallwochen mit dem Schritt; Anteil, in dem die
wahrscheinlichste Schicht stimmt:

| Schritt | zufällig geraten | PSP | übliches Schichtprofil | Boosting |
| --- | --- | --- | --- | --- |
| Call after offers | 3 % | 10 % | 20 % | 39 % |
| Complete application | 3 % | 9 % | 36 % | 34 % |
| Call incomplete files | 5 % | 8 % | 16 % | 27 % |
| Validate application | 4 % | 7 % | 19 % | 26 % |

- Das PSP kennt keine Arbeitszeiten: 41 % seiner Starts liegen nachts (21–5 Uhr) oder am Sonntag, im Log 0,3 %. Es zieht nur den Abstand zum letzten
  Event, mit großer Streuung; Uhrzeit und Wochentag des gezogenen Events gibt der Decoder nicht vor.
- Mit vollen 100 Suffixen gibt es keiner Schicht mehr als 43 %, eine Ansage ab 50 % kommt nie vor. Die wenigen Ansagen ab 50 % stammen aus Fällen mit
  fast keinem gültigen Suffix und stimmen fast nie. Die kleinen Wahrscheinlichkeiten unter 20 % stimmen im Mittel ungefähr.
- Summe je Schicht über alle offenen Testfälle, Summe der Abweichungen durch Summe der Fälle (Validate / Call incomplete / Call after offers /
  Complete): PSP 128 / 127 / 132 / 135 %, PSP-Woche x übliches Profil 43 / 45 / 75 / 71 %, nur Profil 41 / 43 / 75 / 69 %, Boosting 38 / 41 / 75 / 85 %;
  reiner Zufall (Poisson) 23 / 27 / 28 / 47 %.
- Bei der Wochensumme liegt das PSP im Mittel 9 bis 17 % daneben.
- Neue Anträge fehlen: 78 % der Starts von Complete application und 49 % von Call after offers gehören zu Anträgen, die es am Sonntag noch nicht gibt
  (Validate und Call incomplete je 3 %).

Grenzen: Das Vergleichsverfahren lernt aus anderen Fällen derselben Wochen. 183 Fallwochen ohne gültigen Suffix zählen als „kommt nicht vor“.

**Hilft es, Starts außerhalb der Arbeitszeit in die nächste Schicht zu verschieben?** (`check_shift_move.py`, `woche/verschoben.csv`; dieselben
Ziehungen.) Gesperrt sind Schichten mit weniger als 0,5 % aller W_-Starts der Trainingsfälle: alle Nächte, Sonntag, Samstag außer 9–17 Uhr (im Log 0,3 % der
Starts). 46 % der gezogenen Starts werden verschoben, 16 % landen erst in der Woche danach. Anteil, in dem die wahrscheinlichste Schicht stimmt:

| Schritt | PSP roh | verschoben | auch seltene Schichten gesperrt | Tag vom PSP, Schicht aus dem Profil | nur Profil | Boosting |
| --- | --- | --- | --- | --- | --- | --- |
| Call after offers | 10 % | 4 % | 17 % | 26 % | 20 % | 39 % |
| Complete application | 9 % | 6 % | 17 % | 34 % | 36 % | 34 % |
| Call incomplete files | 8 % | 4 % | 19 % | 17 % | 16 % | 27 % |
| Validate application | 7 % | 7 % | 19 % | 18 % | 19 % | 26 % |

- Die Nacht landet in der Schicht 5–9 Uhr, in der nur wenige beginnen. Validate application je Woche, erwartet gegen tatsächlich: 5–9 Uhr 85 / 33,
  9–13 Uhr 53 / 105, 13–17 Uhr 37 / 80, 17–21 Uhr 30 / 10. Ob die Verspätung auch spätere Starts desselben Suffixes verschiebt, ändert nichts.
- „Seltene gesperrt“ sperrt je Schritt zusätzlich alle Schichten mit weniger als 4 % seiner Starts (die Grenze ist gesetzt, nicht optimiert).
- Besser als das bloße Profil ist nur Call after offers mit dem Tag vom PSP (+5,9 Punkte, 95 %: 4,5 bis 7,3) und Call incomplete files mit gesperrten
  seltenen Schichten (+2,8; 1,3 bis 4,6).
- Den Tag trifft das PSP bei Call after offers roh in 72 % (Profil 51 %), bei den anderen nicht klar besser als das Profil.

**Wie breit müssten die Fenster sein, damit 90 % der vorausgesagten Schritte darin beginnen?** (`check_window_width.py`, `woche/fenster*.csv`.)
Vorausgesagt: Beginn in der Woche in mindestens 50 von 100 Suffixen. Ein zusammenhängendes Fenster je Fall, für alle Fälle gleich breit, dort wo das PSP
den ersten Start am ehesten erwartet; Breite in Uhrzeit, Nächte eingeschlossen.

| Schritt | kommt überhaupt in der Woche | 90 % aller Voraussagen | 90 % derer, die kommen | 8-Stunden-Fenster trifft, wenn er kommt | 24 Stunden |
| --- | --- | --- | --- | --- | --- |
| Call after offers | 90 % | unerreichbar (knapp) | 1,7 Tage | 46 % | 67 % |
| Complete application | 76 % | unerreichbar | 1,7 Tage | 55 % | 67 % |
| Call incomplete files | 59 % | unerreichbar | 3,5 Tage | 35 % | 39 % |
| Validate application | 52 % | unerreichbar | 3,5 Tage | 32 % | 37 % |

- 8 und 24 Stunden: Tag vom PSP, übliche Uhrzeit. Breite für 90 %: PSP roh; mit üblicher Uhrzeit 1,5 / 1,7 / 3,7 / 3,5 Tage.
- Gegenprobe (Breite an der einen Hälfte der Sonntage bestimmt, an der anderen geprüft): 86 bis 96 % statt 90.
- Dasselbe feste Fenster für alle Fälle braucht 2,2 / 1,5 / 3,3 / 3,5 Tage, Boosting 1,3 / 1,3 / 3,3 / 3,3. Das PSP verkürzt das Fenster also nur bei Call after offers.
- Nur sicherere Voraussagen: Call after offers ab 70 % braucht 4,5 Tage, ab 80 % 3,2 Tage (dann noch 72 % der Vorkommen). Bei den anderen Schritten
  reicht auch ab 80 oder 90 % die ganze Woche nicht.

## Nachtrag 14.12.: Dieselbe Voraussage für die nächsten 30 Tage (`check_month_forecast.py`, `monat/`)

Dieselben 46 Sonntage und 17.971 Fallwochen, am Sonntag offene Fälle. Vorausgesagt: Beginn im Zeitraum in mindestens 50 von 100 Suffixen.

| Schritt | kommt in 30 Tagen vor | Voraussagen | davon kommt: 7 / 14 / 21 / 30 Tage | gefunden in 30 Tagen | Boosting, 30 Tage: davon kommt / gefunden |
| --- | --- | --- | --- | --- | --- |
| Call after offers | 27 % | 4.930 | 90 / 92 / 93 / 93 % | 93 % | 93 / 95 % |
| Complete application | 7 % | 1.527 | 76 / 78 / 78 / 78 % | 97 % | 81 / 93 % |
| Validate application | 51 % | 12.824 | 52 / 57 / 61 / 63 % | 89 % | 67 / 82 % |
| Call incomplete files | 39 % | 7.137 | 59 / 59 / 53 / 53 % | 55 % | 63 / 43 % |
| Handle leads | 0,4 % | 74 | 100 % durchgehend | 95 % | 100 / 100 % |
| Assess potential fraud | 0,9 % | 35 | 100 / 97 / 94 / 94 % | 22 % | 100 / 24 % |

- Einzeln gezählt (der k-te Beginn eines Schritts im Fall, k bis 15) kommen in 30 Tagen: Call after offers 90 %, Complete 76 %, Validate 58 %, Call
  incomplete 51 %; gefunden werden 82 / 57 / 41 / 26 %.
- Ein Teil davon ist kein Können: Validate application kommt in 30 Tagen ohnehin in 51 % der offenen Fälle vor, Call incomplete files in 39 %.
- Nur Voraussagen ab 90 %: Call after offers 99 % (1.821 Voraussagen), Complete 89 % (288), Call incomplete 83 % (100), Validate 76 % (86).
- Summe der Starts über die offenen Fälle je Zeitraum von 30 Tagen, PSP gegen Log: Validate 661 / 612, Call incomplete 638 / 567, Call after offers 159 / 155,
  Complete 51 / 49; mittlere Abweichung je Zeitraum 24 / 15 / 13 / 23 %.
- Neue Anträge nach dem Sonntag machen in 30 Tagen 94 % der Starts von Complete aus, 86 % von Call after offers, 51 % von Validate, 47 % von Call incomplete.

## Nachtrag 14.12.: Brauchen auch A_- und O_-Schritte eine Zuteilung? (`check_other_steps.py`, `andere_schritte.csv`, `aktionen_ohne_w_schritt.csv`)

Echtes Log, 433.444 A_- und O_-Events. Sie haben nur „complete“, also keine Dauer.

| Wo passiert das Event? | Anteil |
| --- | --- |
| während eines W_-Schritts derselben Person im Fall oder höchstens 1 min daneben | 64 % |
| System (User_1) | 17 % |
| Mensch, ohne laufenden W_-Schritt | 19 % |

Die 19 % sind 36.025 Aktionen (Events derselben Person im selben Fall mit höchstens 10 min Abstand) in 23.827 Fällen; dazu kommen 254.370 W_-Sessions.

| Aktion | Anzahl | Personen | Person hat im Fall auch einen W_-Schritt |
| --- | --- | --- | --- |
| Angebot angenommen (O_Accepted > A_Pending) | 13.816 | 40 | 25 % |
| Antrag angenommen (A_Accepted, oft mit erstem Angebot) | 11.008 | 103 | 97 % |
| weiteres Angebot (ohne A_Accepted) | 6.174 | 109 | 20 % |
| Ablehnung (A_Denied) | 1.994 | 88 | 19 % |
| Abbruch (A_Cancelled) | 1.777 | 105 | 12 % |

- Der Simulator teilt nur für start und resume von W_-Schritten jemanden zu. Diese Aktionen laufen dort ohne Zuteilung auf die Person des letzten Events
  und belegen niemanden. Auch Karte, BILP und alle Auslastungszahlen dieses Berichts enthalten sie nicht.
- Zur Wahl stehen je W_-Schritt mehrere: mindestens 30-mal gemacht haben Call incomplete files 105, Complete application 94, Call after offers 90,
  Validate application 89, Handle leads 38, Assess potential fraud 9 Personen.
- Bindung im Simulator: Eine Person ist von start/resume bis suspend/complete/ate_abort/withdraw belegt, danach frei. Beim nächsten Schritt oder resume wird
  unter allen Berechtigten im Dienst und Freien neu gewählt; die gelernte Zuteilung gewichtet frühere Bearbeiter nur. Anteil gleiche Person, echt / Simulator:
  derselbe Schritt wird fortgesetzt 16 / 18 % (Pause unter 1 h: 44 / 34 %, länger: 7 / 11 %), nächster anderer W_-Schritt 40 / 41 %.

## Nachtrag 14.12.: 7-Tage-Voraussage je einzelner Belegung (`check_week_bindings.py`, `woche/belegungen.csv`)

Jedes start und resume eines W_-Schritts belegt eine Person. Die k-te Belegung eines Schritts im Fall ist vorausgesagt, wenn mindestens 50 von 100 Suffixen
k oder mehr in den nächsten 7 Tagen haben. 46 Sonntage, am Sonntag offene Testfälle (ein Fünftel aller Fälle).

| Schritt | Belegungen im Log | vorausgesagt | davon kommt | gefunden | je Woche: Log / PSP | Abweichung je Woche: PSP / üblicher Durchschnitt | Anteil neuer Anträge |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Validate application | 12.809 | 5.743 | 52 % | 23 % | 278 / 291 | 25 / 27 % | 3 % |
| Call incomplete files | 10.705 | 4.241 | 58 % | 23 % | 233 / 249 | 18 / 20 % | 3 % |
| Call after offers | 6.002 | 5.656 | 85 % | 80 % | 130 / 122 | 16 / 23 % | 47 % |
| Complete application | 2.072 | 1.608 | 75 % | 58 % | 45 / 45 | 22 / 31 % | 78 % |
| Assess potential fraud | 240 | 82 | 77 % | 26 % | 5,2 / 6,5 | 74 / 72 % | 5 % |
| Handle leads | 88 | 78 | 95 % | 84 % | 1,9 / 2,2 | 29 / 75 % | 88 % |
| Shortened completion | 5 | 1 | 0 % | 0 % | 0,1 / 0,2 | – | – |
| Personal Loan collection | 0 | 0 | – | – | 0 / 0 | – | – |
| alle | 31.921 | 17.409 | 66 % | 36 % | 694 / 716 | 14 / 14 % | 30 % |

Üblicher Durchschnitt: offene Fälle mal mittlere Zahl je offenem Trainingsfall. Anteil neuer Anträge: Belegungen der Woche in Fällen, die es am Sonntag noch
nicht gibt (über alle Fälle); sie fehlen in den übrigen Spalten.

Was aus den 17.409 Voraussagen wird (`woche/belegungen_sicherheit.csv`): 66 % kommen in den 7 Tagen, 9 % später, 25 % nie. Im Mittel gibt das PSP ihnen selbst
68 %, ist also insgesamt gut kalibriert. Nur sicherere Voraussagen, alle Schritte zusammen:

| mindestens … der 100 Suffixe | vorausgesagt | davon kommt in 7 Tagen | gefunden |
| --- | --- | --- | --- |
| 50 | 17.409 | 66 % | 36 % |
| 60 | 10.989 | 77 % | 27 % |
| 70 | 7.152 | 86 % | 19 % |
| 80 | 4.867 | 91 % | 14 % |
| 90 | 1.464 | 92 % | 4 % |

Ab 80 sind fast nur noch Call after offers (3.597) und Complete application (945) dabei; von Validate application bleiben 112, von Call incomplete files 105.

## Nachtrag 14.12.: Alle Suffixe aller Fälle in 2-Stunden-Slots zählen (Vorschlag des Nutzers; `check_slot_totals.py`, `woche/slots*.csv`)

Jeder Start aus jedem Suffix zählt in seinem Slot; Summe über alle offenen Testfälle, geteilt durch 100 Suffixe je Fall. 46 Wochen, 84 Slots je Woche.
Abweichung = Summe der Abweichungen durch Summe der echten Starts.

| Schritt | Wochensumme PSP / Log | PSP gezählt | PSP-Menge, übliche Verteilung | nur üblich | reiner Zufall |
| --- | --- | --- | --- | --- | --- |
| alle W_-Schritte | 716 / 694 | 120 % | 40 % | 40 % | 19 % |
| Validate application | 291 / 278 | 134 % | 50 % | 50 % | 28 % |
| Call incomplete files | 249 / 233 | 130 % | 50 % | 51 % | 32 % |
| Call after offers | 122 / 130 | 139 % | 87 % | 90 % | 39 % |
| Complete application | 45 / 45 | 143 % | 84 % | 87 % | 58 % |

- Die Wochensumme stimmt, die Verteilung nicht: Validate application bekommt in jedem Slot 3 bis 4 Starts, auch nachts und sonntags. Tatsächlich sind es
  werktags 9–11 Uhr rund 13 und nachts 0.
- Suffix i aller Fälle zusammen ergibt eine mögliche Woche. Die Spanne P10–P90 dieser 100 Wochen enthält den echten Wert in den Arbeitsslots nur zu 31 %
  (Validate 36, Call incomplete 51, Call after offers 68, Complete 80 %) statt zu 80 %.
- Je Tag statt je Slot: PSP gezählt 46 %, PSP-Menge mit üblicher Verteilung 22 %, nur üblich 22 % (alle Schritte).
- Mehr Fälle oder Suffixe beheben das nicht, der Fehler ist systematisch. Nacht und Sonntag auf den nächsten Arbeitstag zu legen und nur den Tag des PSP zu
  nutzen ist schlechter als die übliche Verteilung (47 gegen 40 %).

## Nachtrag 14.12.: Bringt das PSP irgendwo einen Vorteil beim Wann? (`check_psp_value.py`, `nutzen/`)

Korrektur: Das Boosting kannte bis hierher den Monat und damit über die Trainingsfälle derselben Wochen deren Andrang. Alle Boosting-Zahlen oben sind jetzt ohne
Monat gerechnet (Schicht vorher 51 / 48 / 29 / 27 %, jetzt 39 / 34 / 27 / 26 %).

28 Tage voraus, dieselben Sonntage und Testfälle. Abweichung der Summe über alle offenen Fälle je Zeitraster, jeweils bestes PSP-Verfahren (Menge je Woche vom
PSP, darin verteilt wie üblich) gegen Verfahren ohne PSP. Tabelle = Durchschnitt der Trainingsfälle mit demselben letzten Event und ähnlicher Wartezeit.

| Schritt | Raster | PSP | üblicher Durchschnitt | Tabelle | Boosting |
| --- | --- | --- | --- | --- | --- |
| Validate application | 7 h / Tag / Woche / 4 Wochen | 45 / 36 / 28 / 24 % | 44 / 35 / 28 / 26 % | 44 / 35 / 27 / 25 % | 44 / 35 / 26 / 24 % |
| Call incomplete files | | 45 / 36 / 23 / 15 % | 43 / 33 / 21 / 13 % | 42 / 33 / 19 / 12 % | 43 / 33 / 19 / 11 % |
| Call after offers | | 73 / 47 / 25 / 13 % | 72 / 47 / 28 / 23 % | 68 / 42 / 20 / 14 % | 69 / 42 / 19 / 13 % |
| Complete application | | 73 / 54 / 29 / 23 % | 74 / 57 / 35 / 30 % | 71 / 53 / 26 / 22 % | 73 / 55 / 28 / 23 % |
| Handle leads | | 34 / 30 / 29 / 29 % | 81 / 76 / 75 / 75 % | 22 / 18 / 18 / 18 % | 25 / 20 / 20 / 20 % |

- Gegen Tabelle oder Boosting ist das PSP bei keinem Schritt und in keinem Raster (1 h bis 4 Wochen) gesichert besser, oft gesichert schlechter. Gegen den üblichen
  Durchschnitt gewinnt es bei Handle leads, Complete application (Woche) und Call after offers (4 Wochen).
- Je Fall (AUC PSP / Tabelle / Boosting, 4 Wochen): Call after offers 0,97 / 0,92 / 0,98, Complete 0,98 / 0,99 / 1,00, Validate 0,73 / 0,74 / 0,77, Call incomplete
  0,70 / 0,71 / 0,74. Klar besser als die Tabelle ist es nur bei Call after offers.
- Zusatzwissen: Kombiniert man PSP und Boosting, sinkt der Vorhersagefehler (log-Verlust) um 0,0 bis 0,1 % bei Validate, Call incomplete und Call after offers; bei
  Complete um 0,4 bis 0,8 % (nur beim Tag gesichert, 0,1 bis 1,6 %). Das PSP weiß zum Wann also praktisch nichts, was Boosting nicht schon weiß.

## Nachtrag 14.12.: Eine Woche im Detail, 12. bis 18.9.2016 (`show_one_week.py`, `woche_2016-09-11/schichten.csv`)

Alle 2.325 am Sonntag offenen Fälle des echten Logs (460 davon hat das PSP im Training nie gesehen; bei ihnen dasselbe Bild: 780 Starts, PSP 903). Starts = start und
resume. PSP = Starts aller Suffixe geteilt durch deren Zahl je Fall, ohne Korrektur der Arbeitszeiten. Dazu kamen 1.826 Starts aus neuen Anträgen (nicht in den Tabellen):
Complete application 978, Call after offers 676, Handle leads 83, Call incomplete files 47, Validate application 41, Assess potential fraud 1.
Summe der Abweichungen je 4-Stunden-Schicht über alle W_-Schritte: 115 % der Starts.

**W_Validate application** (tatsächlich / PSP)

| Uhr | Mo | Di | Mi | Do | Fr | Sa | So | Woche |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5-9 | 27 / 44 | 25 / 45 | 44 / 43 | 27 / 41 | 17 / 41 | 0 / 42 | 0 / 40 | 140 / 296 |
| 9-13 | 114 / 44 | 78 / 44 | 146 / 44 | 117 / 41 | 82 / 41 | 12 / 41 | 0 / 39 | 549 / 293 |
| 13-17 | 105 / 45 | 97 / 44 | 121 / 43 | 75 / 42 | 105 / 40 | 16 / 42 | 0 / 39 | 519 / 296 |
| 17-21 | 12 / 45 | 8 / 44 | 3 / 43 | 1 / 42 | 6 / 41 | 0 / 39 | 0 / 37 | 30 / 292 |
| nachts 21-5 | 0 / 98 | 0 / 88 | 0 / 86 | 0 / 83 | 0 / 84 | 0 / 82 | 0 / 68 | 0 / 588 |
| Summe | 258 / 276 | 208 / 264 | 314 / 259 | 220 / 249 | 210 / 247 | 28 / 246 | 0 / 224 | 1238 / 1764 |

**W_Call incomplete files** (tatsächlich / PSP)

| Uhr | Mo | Di | Mi | Do | Fr | Sa | So | Woche |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5-9 | 16 / 37 | 10 / 40 | 10 / 39 | 9 / 38 | 7 / 38 | 0 / 38 | 0 / 37 | 52 / 267 |
| 9-13 | 117 / 37 | 139 / 40 | 141 / 40 | 139 / 37 | 51 / 38 | 33 / 37 | 0 / 39 | 620 / 268 |
| 13-17 | 167 / 38 | 91 / 40 | 203 / 39 | 97 / 39 | 84 / 37 | 35 / 38 | 0 / 37 | 677 / 268 |
| 17-21 | 88 / 40 | 19 / 40 | 16 / 39 | 44 / 39 | 42 / 37 | 0 / 37 | 1 / 36 | 210 / 269 |
| nachts 21-5 | 0 / 81 | 0 / 79 | 0 / 78 | 0 / 75 | 0 / 78 | 0 / 77 | 3 / 64 | 3 / 532 |
| Summe | 388 / 232 | 259 / 239 | 370 / 236 | 289 / 228 | 184 / 229 | 68 / 226 | 4 / 214 | 1562 / 1603 |

**W_Call after offers** (tatsächlich / PSP)

| Uhr | Mo | Di | Mi | Do | Fr | Sa | So | Woche |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5-9 | 2 / 42 | 150 / 34 | 0 / 21 | 2 / 13 | 0 / 10 | 0 / 9 | 0 / 8 | 154 / 136 |
| 9-13 | 30 / 43 | 131 / 30 | 103 / 20 | 12 / 12 | 52 / 9 | 13 / 9 | 0 / 7 | 341 / 129 |
| 13-17 | 26 / 39 | 63 / 28 | 3 / 18 | 4 / 11 | 1 / 8 | 15 / 8 | 0 / 6 | 112 / 118 |
| 17-21 | 95 / 39 | 68 / 26 | 8 / 17 | 0 / 10 | 0 / 9 | 0 / 9 | 0 / 7 | 171 / 116 |
| nachts 21-5 | 1 / 86 | 0 / 59 | 0 / 40 | 0 / 24 | 0 / 19 | 0 / 17 | 0 / 12 | 1 / 256 |
| Summe | 154 / 249 | 412 / 177 | 114 / 116 | 18 / 69 | 53 / 55 | 28 / 50 | 0 / 39 | 779 / 756 |

**W_Complete application** (tatsächlich / PSP)

| Uhr | Mo | Di | Mi | Do | Fr | Sa | So | Woche |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5-9 | 8 / 17 | 0 / 9 | 0 / 6 | 0 / 3 | 0 / 2 | 0 / 1 | 0 / 1 | 8 / 39 |
| 9-13 | 31 / 14 | 71 / 9 | 7 / 5 | 13 / 3 | 1 / 2 | 7 / 1 | 0 / 1 | 130 / 33 |
| 13-17 | 6 / 13 | 6 / 8 | 3 / 5 | 3 / 2 | 3 / 2 | 1 / 1 | 0 / 1 | 22 / 32 |
| 17-21 | 8 / 11 | 3 / 7 | 4 / 4 | 0 / 3 | 3 / 2 | 0 / 1 | 0 / 1 | 18 / 28 |
| nachts 21-5 | 0 / 36 | 0 / 18 | 0 / 10 | 0 / 5 | 0 / 4 | 0 / 3 | 0 / 2 | 0 / 77 |
| Summe | 53 / 91 | 80 / 51 | 14 / 29 | 16 / 16 | 7 / 11 | 8 / 7 | 0 / 5 | 178 / 208 |

**W_Handle leads** (tatsächlich / PSP)

| Uhr | Mo | Di | Mi | Do | Fr | Sa | So | Woche |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5-9 | 8 / 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 8 / 2 |
| 9-13 | 0 / 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 2 |
| 13-17 | 8 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 8 / 1 |
| 17-21 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 |
| nachts 21-5 | 0 / 4 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 5 |
| Summe | 16 / 9 | 0 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 16 / 10 |

**W_Assess potential fraud** (tatsächlich / PSP)

| Uhr | Mo | Di | Mi | Do | Fr | Sa | So | Woche |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5-9 | 0 / 2 | 0 / 2 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 9 |
| 9-13 | 0 / 2 | 0 / 1 | 2 / 1 | 7 / 1 | 2 / 1 | 0 / 1 | 0 / 1 | 11 / 10 |
| 13-17 | 1 / 2 | 4 / 1 | 12 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 17 / 9 |
| 17-21 | 0 / 2 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 1 | 0 / 9 |
| nachts 21-5 | 0 / 5 | 0 / 3 | 0 / 2 | 0 / 2 | 0 / 3 | 0 / 2 | 0 / 2 | 0 / 19 |
| Summe | 1 / 12 | 4 / 8 | 14 / 7 | 7 / 7 | 2 / 8 | 0 / 7 | 0 / 6 | 28 / 56 |

**alle** (tatsächlich / PSP)

| Uhr | Mo | Di | Mi | Do | Fr | Sa | So | Woche |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5-9 | 61 / 144 | 185 / 130 | 54 / 110 | 38 / 95 | 24 / 93 | 0 / 91 | 0 / 87 | 362 / 750 |
| 9-13 | 292 / 141 | 419 / 124 | 399 / 110 | 288 / 94 | 188 / 91 | 65 / 88 | 0 / 87 | 1651 / 735 |
| 13-17 | 313 / 137 | 261 / 121 | 342 / 106 | 179 / 95 | 193 / 89 | 67 / 90 | 0 / 85 | 1355 / 724 |
| 17-21 | 203 / 137 | 98 / 118 | 31 / 105 | 45 / 95 | 51 / 90 | 0 / 87 | 1 / 82 | 429 / 714 |
| nachts 21-5 | 1 / 310 | 0 / 247 | 0 / 216 | 0 / 190 | 0 / 186 | 0 / 180 | 3 / 147 | 4 / 1476 |
| Summe | 870 / 869 | 963 / 740 | 826 / 647 | 550 / 569 | 456 / 549 | 132 / 536 | 4 / 488 | 3801 / 4398 |

## Nachtrag 14.12.: Um wie viele Tage liegt der vorausgesagte Beginn daneben? (`check_start_error.py`, `nutzen/startfehler.csv`)

Nächster Beginn je Fall und Schritt, nur Schritte, die in den 28 Tagen nach dem Sonntag beginnen (21.096 Beginne der Testfälle; 5 % ohne genug passende Suffixe fehlen).
PSP = Median der Suffixe, Tabelle = Median der Trainingsfälle mit demselben letzten Event und ähnlicher Wartezeit.

| Schritt | mittlerer Fehler PSP / Tabelle / üblich (Tage) | höchstens 1 Tag daneben | höchstens 4 h daneben | P10–P90 des PSP: Breite / trifft |
| --- | --- | --- | --- | --- |
| Call after offers | 1,1 / 1,0 / 1,2 | 80 / 87 / 80 % | 20 / 41 / 20 % | 2,3 Tage / 92 % |
| Complete application | 0,9 / 0,8 / 0,9 | 82 / 86 / 86 % | 26 / 37 / 35 % | 1,7 / 85 % |
| Call incomplete files | 3,8 / 3,7 / 4,6 | 23 / 26 / 16 % | 5 / 10 / 5 % | 11,7 / 75 % |
| Validate application | 3,8 / 3,6 / 4,2 | 22 / 31 / 22 % | 4 / 12 / 7 % | 11,6 / 78 % |
| alle | 3,0 / 2,9 / 3,5 | 39 / 45 / 37 % | 9 / 19 / 11 % | 9,9 / 81 % |

In Tagen ist das PSP also etwa so gut wie die Tabelle, und seine Spannen stimmen insgesamt (81 statt 80 %). Schlecht ist die Uhrzeit: Nur 59 % der PSP-Mediane liegen
zwischen 7 und 21 Uhr, im Log praktisch alle. Starts in die Arbeitszeit zu verschieben ändert den Fehler kaum.

## Nachtrag 14.12.: Hilft Nachtrainieren wie in Run_Echt_15_RCT0_Rev4? (`check_retrained_nets.py`, `nachtrainiert/`)

Dort wurden ab ZZ-TF1 Epoche 15 acht Netze (je Wahlpunkt und Option eines) auf dem echten Log weitertrainiert: 40 bzw. 20 Epochen nur ab dem Options-Event, dann 10 bzw. 5
Epochen mit einem Verlust auf die Restzeit des Falls. Hier dieselben Netze gegen ihr Ausgangsnetz an genau diesen Stellen: 6.191 Besuche von Testfällen, 100 Suffixe, kein
neues Training. Nächster W_-Beginn = erster Beginn mehr als 12 Stunden nach dem Options-Event (5.969 Besuche haben einen). Ohne PSP = ein fester Wert je Option (Training).

| alle 8 Netze | Ausgangsnetz | nachtrainiert | ohne PSP | tatsächlich |
| --- | --- | --- | --- | --- |
| Beginne in Stunden, in denen niemand beginnt (54 % der Woche) | 50 % | 50 % | – | 0,65 % |
| nächster W_-Beginn: mittlerer Fehler (Tage) | 1,29 | 1,30 | 1,16 | – |
| nächster W_-Beginn: höchstens 4 h daneben | 10 % | 8 % | 30 % | – |
| mittlere Restzeit des Falls (Tage) | 20,2 | 21,6 | 21,9 | 21,8 |
| Restzeit: mittlerer Fehler je Fall (Tage) | 10,6 | 10,6 | 10,6 | – |

Gepaart je Fall: Fehler des nächsten Beginns nachtrainiert 0,008 ± 0,004 Tage größer, Fehler der Restzeit gleich (0,003 ± 0,036). Das Nachtrainieren korrigiert also nur das
Mittel der Restzeit je Option (dafür war es gebaut), nicht die Uhrzeit und nicht den einzelnen Fall. Grund: Der Aufbau bleibt gleich, der Decoder bekommt keine Uhrzeit und zieht
jeden Abstand aus einer Glocke.

## Nachtrag 14.12.: Ein gemeinsames Budget an Abweichungen statt einer Grenze je Entscheidung (`check_shared_budget.py`, `budget/`)

Vorschlag auf die Frage, wie Transparenz und Unsicherheit des PSP für eine Optimierung über alle Fälle nutzbar sind. Ohne neuen Lauf: 7.844 gespeicherte Entscheidungen des
v5-Laufs (Revision 04, 11 Optionsnetze, 12 Seeds, erste Besuche), bewertet mit der wahren mittleren Wirkung je Gruppe aus den Simulator-Experimenten.

| Regel, bei gleich vielen Abweichungen wie die Bank | Zeit je Entscheidung gegen die Bank |
| --- | --- |
| Grenze je Entscheidung (bisher beste Regel, wie Kontrast delta) | −0,34 Tage |
| gemeinsamer Preis je Abweichung: kleinstes T + Preis x D | −0,46 |
| gemeinsamer Preis, unsichere Unterschiede gedämpft | −0,58 |
| je Wahlpunkt eine feste Option, aus der wahren Wirkung bestimmt (ohne PSP) | −0,68 |
| Orakel: gemeinsamer Preis mit der wahren Wirkung | −0,92 |

- Gedämpft heißt: Unterschied eines Falls zum Mittel am selben Wahlpunkt mal Anteil echter Streuung. Der Anteil folgt aus der Streuung über die 10 Maskengruppen (je Gruppe über
  die Optionen gepaart): Zeit im Mittel 0,67, Abweichungen 0,70. Eine erste Näherung ohne Paarung ergab 0,17 für die Zeit und war falsch.
- Vorsprung vor der Grenze je Entscheidung: 0,24 Tage (Bootstrap über Seeds 0,22 bis 0,27; die Unsicherheit der wahren Wirkung ist darin nicht enthalten).
- Grenzen: je Entscheidung, ohne Folgen für spätere Entscheidungen; die Zahlen sagen nicht sicher, was online herauskommt (bei delta 0,2 lag die Offline-Rechnung schon einmal falsch).
  Im normalen BPIC17-Simulator unterscheiden sich die Fälle kaum, dort ist von der Verteilung zwischen Fällen wenig zu erwarten.

Einwand des Nutzers (14.12.): Mit einem festen Preis entscheidet jeder Fall für sich, das ist keine gleichzeitige Optimierung mehrerer Fälle. Richtig: Der Test oben prüft nur die
Preisregel. Gemeinsam wird optimiert, wenn eine Rechnung über alle offenen Fälle das Budget verteilt; der Preis ist dann ihr Ergebnis.

## Nachtrag 14.12.: Wie stark sind die Fälle an den Wahlpunkten gekoppelt? (`check_coupling.py`, `kopplung/`)

Echtes Log, 4 Wahlpunkte, 116.037 Entscheidungen. Je Arbeitstag im Mittel 378 Entscheidungen in 200 Fällen. In derselben Minute steht meist nur ein Fall an (Median 1, P90 2),
in derselben Stunde 21. Mitarbeiterzeit (W_-Sessions, höchstens 2 h je Session) ab der Entscheidung bis Fallende, je Option (Beobachtung, keine gesicherte Wirkung):

| Wahlpunkt | Stunden je Fall |
| --- | --- |
| Angebot nachlegen | weiteres Angebot 0,48 / senden 0,48 |
| Konzept | annehmen 0,53 / bearbeiten 0,62 |
| nach Vervollständigung | annehmen 0,48 / weiter 0,63 |
| Leads | anrufen 0,74 / zurückziehen 0,60 |

Über die Mitarbeiterzeit sind die Entscheidungen also kaum gekoppelt. Eine echte Kopplung braucht ein gemeinsames Budget oder Kontingent.

## Nachtrag 14.12.: Wo ist sich das PSP sicher, und stimmt es dort? (`check_certainty.py`, `sicherheit/`)

Vorhandene Ziehungen, Testfälle, 46 Sonntage. Spanne = P10 bis P90 des nächsten Beginns über die Suffixe. Nur Schritte, die in 28 Tagen wirklich beginnen (21.096).

| Spanne des PSP | Anteil der Beginne | mittlerer Fehler | richtiger Tag | höchstens 4 h daneben |
| --- | --- | --- | --- | --- |
| unter 2 Tage | 13 % | 0,4 Tage | 75 % | 38 % |
| 2 bis 4 Tage | 14 % | 0,9 | 55 % | 14 % |
| 4 bis 8 Tage | 14 % | 2,1 | 23 % | 7 % |
| über 8 Tage | 59 % | 4,3 | 7 % | 2 % |

- Die Spanne zeigt den Fehler an (Rangkorrelation 0,63). Eng ist sie bei Complete application in 63 % der Beginne, Call after offers 34 %, Call incomplete 4 %, Validate 1 %.
- Ob der Schritt in der Woche kommt, bei mindestens 80 % der Suffixe: Call after offers kommt in 92 % (72 % aller Eintreffenden gefunden), Complete 87 % (66 %),
  Call incomplete 80 % und Validate 86 % (je nur 2 % gefunden). Korrigiert um 16:40 Uhr: Vorher waren hier versehentlich 30 statt 7 Tage gezählt (95 / 87 / 84 / 89 %).
- Beides (mindestens 80 % der Suffixe, Spanne unter 2 Tage): 2.364 Vorhersagen, 92 % kommen in der Woche, 70 % am genannten Tag; das sind 14 % aller eintretenden Schritte (korrigiert, vorher 10 %).
- Boosting auf denselben Fällen: bei Spanne unter 2 Tagen Fehler 0,37 statt 0,43 Tage, richtiger Tag 78 statt 75 %; insgesamt 2,73 statt 3,00 Tage. Nur bei Call incomplete mit
  enger Spanne trifft das PSP den Tag öfter (69 statt 59 %, 231 Beginne, Vorsprung 3 bis 17 Punkte); das ist einer von 16 Vergleichen und der Fehler in Tagen ist gleich.

## Nachtrag 14.12.: In welcher Woche des Monats beginnt der Schritt? (`check_month_week.py`, `monat/welche_woche*.csv`)

Vorhandene Ziehungen, Testfälle. Stand ist der letzte Sonntag vor dem Monatsanfang (10 Monate, 3.811 Fälle), dann vier Wochen; nächster Beginn je Schritt, nur Schritte, die in
diesen vier Wochen beginnen (4.771). PSP nennt die Woche mit den meisten Suffixen.

| Schritt | beginnt wirklich in Woche 1 / 2 / 3 / 4 | PSP richtige Woche | immer Woche 1 | Boosting |
| --- | --- | --- | --- | --- |
| Call after offers | 94 / 4 / 2 / 1 % | 93 % | 94 % | 93 % |
| Complete application | 95 / 5 / 0 / 0 % | 95 % | 95 % | 95 % |
| Call incomplete files | 53 / 32 / 11 / 4 % | 57 % | 53 % | 62 % |
| Validate application | 64 / 24 / 8 / 3 % | 67 % | 64 % | 68 % |
| alle W_ | 69 / 21 / 7 / 3 % | 71 % | 69 % | 73 % |

- Beginnt der Schritt erst in Woche 2 bis 4, nennt das PSP die richtige Woche in 16 % (Boosting 22 %).
- Alle 46 Sonntage (22.263 Beginne): PSP 73 %, immer Woche 1 71 %, Tabelle 74 %, Boosting 75 %. PSP minus immer Woche 1 +1,7 Punkte (1,3 bis 2,1), minus Boosting −1,9 (−2,3 bis −1,5).
- Sicher (mindestens 80 % der Suffixe in derselben Woche): Woche 1 4.780-mal, davon stimmen 91 %; Woche 2 bis 4 nur 21-mal, davon stimmen 6. Ab 50 % Woche 2 bis 4 63-mal, 9 stimmen.

## Nachtrag 14.12.: Call after offers je Tag, Beispielwoche 12. bis 18.9.2016 (`plot_week_days.py`, `woche_2016-09-11/tage_call_after_offers.png`)

2.325 am Sonntag offene Fälle (460 davon hat das PSP im Training nicht gesehen).

| | Mo | Di | Mi | Do | Fr | Sa | So | Summe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tatsächlich | 154 | 412 | 114 | 18 | 53 | 28 | 0 | 779 |
| PSP am Sonntag | 241 | 180 | 118 | 71 | 55 | 50 | 41 | 756 |

Dazu kamen 676 Starts aus Anträgen, die erst in der Woche eingingen.

## Nachtrag 14.12.: Treffen die älteren PSP-Varianten mit Zeitklassen die Starts besser? (`check_time_models.py`, `zeitmodelle/`)

Vier fertige Modelle vom November, auf demselben echten Log und ohne dieselben Testfälle trainiert, kein neues Training. Dieselben 46 Sonntage, 100 Suffixe, 30 Tage.
Der Zieher für diese Modelle ist gegen `draw_cases` geprüft (`tests/check_time_class_sampler.py`). Nächster Beginn je Schritt in 28 Tagen, 20.725 gemeinsame Beginne:

| Modell | mittlerer Fehler (Tage) | richtiger Tag | richtige Woche | höchstens 4 h daneben | Starts in geschlossenen Stunden |
| --- | --- | --- | --- | --- | --- |
| jetziges PSP (ZZ-TF1 Epoche 25) | 2,97 | 25 % | 73 % | 9 % | 52 % |
| Event und Zeitklasse als ein Token, TF1 (Epoche 26) | 2,92 | 23 % | 73 % | 8 % | 52 % |
| Event und Zeitklasse als ein Token | 3,21 | 18 % | 69 % | 6 % | 52 % |
| Zeitklasse getrennt | 3,24 | 18 % | 67 % | 6 % | 51 % |
| Zeitklasse getrennt, TF1 | 3,25 | 21 % | 67 % | 7 % | 52 % |
| Tabelle | 2,83 | 29 % | 73 % | 19 % | – |
| Boosting | 2,70 | 32 % | 75 % | 19 % | – |

- Gepaart gegen das jetzige PSP: bestes Zeitklassen-Modell (ein Token, TF1) Fehler −0,04 Tage (−0,06 bis −0,02), richtiger Tag −1,9 Punkte (−2,4 bis −1,4).
- Tatsächlich liegen 0,5 % der Starts in geschlossenen Stunden (54 % der Woche). Alle Modelle verteilen ihre Starts also wie zufällig über Tag und Nacht. Auch die Zeitklassen kennen beim
  Ziehen weder Uhrzeit noch Wochentag, und ihre Grenzen (1 Tag, 3 Tage, 7 Tage) sind zu grob dafür.
- Das Modell v3zk (Zeitklassen im Zeit-Decoder) ist nur auf dem Simulator v3 trainiert und hier nicht vergleichbar.

## Nachtrag 14.12.: Wie lang sind die Schichten? (`check_shift_length.py`, `schichten/`)

Echtes Log; Dienstpläne enthält es nicht. Schicht = erstes bis letztes Event eines Mitarbeiters am Tag, ohne User_1 und ohne Tage mit weniger als 5 Events (4 %): 11.293 Schichten.
Im Mittel 5,8 Stunden, Median 6,5 (P10 bis P90: 2,2 bis 8,2). Eher zu kurz, weil Arbeit vor dem ersten und nach dem letzten Event fehlt. Der Simulator nimmt dieselbe Spanne.

| Art | Anteil | Beginn / Ende (Median) | Länge (Median) |
| --- | --- | --- | --- |
| ganzer Tag | 51 % | 9:09 / 16:44 | 7,5 h |
| Vormittag | 18 % | 9:08 / 12:42 | 3,5 h |
| Nachmittag | 11 % | 12:59 / 16:41 | 3,5 h |
| Nachmittag bis Abend | 8 % | 13:20 / 20:54 | 7,4 h |
| Abend | 12 % | 17:17 / 20:46 | 3,3 h |

Je Schicht 22,5 Starts von W_-Schritten; in W_-Sessions liegen im Mittel 1,8 Stunden (höchstens 2 h je Session gezählt).

## Nachtrag 14.12.: Menge der Starts je 4-Stunden-Schicht (`check_shift_totals.py`, `woche/schicht_mengen.csv`)

Echtes Log, 46 Sonntage, offene Testfälle, ZZ-TF1 ep25. Abweichung = Summe |Vorhersage − Ist| / Summe Ist über alle 42 Schichten der Woche; in Klammern nur Werktage 9–21 Uhr.

| Schritt | Ist je Woche | PSP je Woche | PSP roh | PSP-Menge × übliche Verteilung | nur üblich | Poisson |
| --- | --- | --- | --- | --- | --- | --- |
| alle W_ | 694 | 716 | 114 % (66) | 34 % (31) | 35 % (31) | 14 % (12) |
| Call after offers | 130 | 122 | 130 % (81) | 76 % (72) | 79 % (75) | 28 % (26) |
| Validate application | 278 | 291 | 127 % (77) | 44 % (37) | 44 % (37) | 21 % (19) |
| Call incomplete files | 233 | 249 | 126 % (68) | 42 % (39) | 43 % (40) | 23 % (20) |
| Complete application | 45 | 45 | 132 % (82) | 73 % (70) | 76 % (74) | 43 % (40) |

Mittlere Woche nach Uhrzeit, alle W_, wirklich / PSP: 1–5 0 / 130, 5–9 61 / 122, 9–13 310 / 120, 13–17 246 / 118, 17–21 76 / 116, 21–1 1 / 111. Sonntag 1 / 80.
Das PSP verteilt die Starts gleichmäßig über den Tag; 34 % liegen zwischen 21 und 5 Uhr. Höchstens 25 % daneben (Werktage 9–21 Uhr): roh 10 % der Schichten, mit üblicher Verteilung 44 %, nur üblich 43 %.
Die Wochensumme weicht beim PSP im Mittel 14 % ab (nur üblich 14 %), bei Call after offers 16 statt 23 %, bei Complete application 22 statt 31 %; dieser Vorteil kommt in den Schichten kaum an.

## Nachtrag 14.12.: Was brächten Uhrzeit und Wochentag im Decoder? (`check_clock_input.py`, `uhrzeit/vergleich.csv`)

Abschätzung ohne Training. Ein einfaches Modell zieht Schritt für Schritt aus den Übergängen der Trainingsfälle (nur letztes Event als Zustand), in vier Fassungen.
46 Sonntage, 17.971 Fallwochen, 100 Suffixe, alle W_-Schritte. Fehler: nächster Beginn in 28 Tagen, 20.977 Beginne.

| Modell | Starts in geschlossenen Stunden | richtiger Tag | richtige 4-h-Schicht | Menge je Schicht daneben | Fehler in Tagen | AUC „kommt in der Woche“ |
| --- | --- | --- | --- | --- | --- | --- |
| PSP (ZZ-TF1 ep25) | 52 % | 34 % | 8 % | 114 % | 2,98 | 0,952 |
| einfach, ohne Uhrzeit, normalverteilte Abstände | 53 % | 31 % | 8 % | 110 % | 3,63 | 0,936 |
| einfach, mit Uhrzeit, normalverteilte Abstände | 49 % | 32 % | 10 % | 101 % | 3,48 | 0,939 |
| einfach, ohne Uhrzeit, echte Abstände | 48 % | 42 % | 16 % | 96 % | 3,89 | 0,936 |
| einfach, mit Uhrzeit, echte Abstände | 3,5 % | 48 % | 26 % | 37 % | 3,01 | 0,948 |

Wirklich liegen 0,5 % der Starts in geschlossenen Stunden. Die Uhrzeit allein bringt fast nichts, weil eine Normalverteilung „heute noch oder morgen früh“ nicht abbilden kann; erst beides zusammen wirkt.
Grenzen: Das einfache Modell ist nicht das PSP. Mit Uhrzeit und Normalverteilung war die feinste Einteilung (Wochentag und Stunde) nur bei 51 % der Schritte besetzt, der Gewinn dieser Fassung ist also eher unterschätzt.
Die Wochenmenge wird nicht besser (Abweichung 15 %, PSP 14 %). Die Schichttreffer erreichen etwa das Boosting (Call after offers 35 gegen 39 %, Complete 34/34, incomplete 22/27, Validate 21/26), die Menge je Schicht die übliche Verteilung (37 gegen 34 bis 35 %).

## Nachtrag 14.12.: PSP mit Uhrzeit und Wochentag, 3 Epochen trainiert (`check_calendar_psp.py`, `check_calendar_remaining.py`, `kalender/`)

Grundlage ZZ-TF1 ep25; Encoder und Event-Decoder eingefroren, nur der Zeit-Decoder lernt. Er sieht Uhrzeit und Wochentag und sagt erst den Tag, dann die Stunde vorher.
46 Sonntage, zurückgehaltene Testfälle, 100 Suffixe, alle W_-Schritte. Fehler: nächster Beginn in 28 Tagen, 20.750 Beginne. ep = Epoche.

| Modell | Starts in geschlossenen Stunden | richtiger Tag | richtige 4-h-Schicht | Menge je Schicht daneben | Fehler in Tagen | AUC „kommt in der Woche“ |
| --- | --- | --- | --- | --- | --- | --- |
| PSP bisher (ZZ-TF1 ep25) | 52 % | 34 % | 8 % | 114 % | 2,95 | 0,952 |
| PSP Kalender ep1 | 2,6 % | 50 % | 28 % | 38 % | 2,78 | 0,961 |
| PSP Kalender ep2 | 2,3 % | 50 % | 28 % | 37 % | 2,78 | 0,960 |
| PSP Kalender ep3 | 3,2 % | 51 % | 28 % | 38 % | 2,79 | 0,960 |
| einfaches Modell aus dem Log | 3,5 % | 48 % | 26 % | 37 % | 2,98 | 0,948 |

Gepaart ep3 gegen bisher: Fehler −0,16 Tage (95 % −0,19 bis −0,14), richtige Schicht +19,5 Punkte (18,7 bis 20,3). Wirklich liegen 0,5 % der Starts in geschlossenen Stunden.

| Schritt | richtiger Tag bisher / ep3 / Boosting | richtige Schicht bisher / ep3 / Boosting |
| --- | --- | --- |
| Call after offers | 55 / 75 / 70 % | 10 / 35 / 39 % |
| Complete application | 40 / 68 / 62 % | 9 / 36 / 34 % |
| Call incomplete files | 24 / 36 / 37 % | 8 / 23 / 27 % |
| Validate application | 22 / 37 / 39 % | 7 / 23 / 26 % |

Restzeit vom Sonntag bis zum letzten Event, andere 2.842 Fallwochen als in der ersten Auswertung (dort 8,20 gegen 6,87 Tage):

| Verfahren | Fehler in Tagen | gegen bisher (95 %) | Rangkorrelation | P10–P90 enthält |
| --- | --- | --- | --- | --- |
| PSP bisher | 8,22 | – | 0,35 | 80 % |
| PSP Kalender ep1 | 6,95 | −1,28 (−1,45 bis −1,11) | 0,50 | 75 % |
| PSP Kalender ep3 | 7,00 | −1,23 (−1,41 bis −1,06) | 0,49 | 75 % |
| immer der Median | 8,85 | +0,62 (0,50 bis 0,75) | – | – |
| Tabelle (letztes Event × Wartezeit) | 7,18 | −1,04 (−1,23 bis −0,85) | 0,49 | – |
| Boosting | 6,80 | −1,42 (−1,60 bis −1,25) | 0,53 | – |

Nach Epoche 1 wird nichts mehr besser (auch nicht auf den Validierungsfällen). Das bisherige PSP lag bei der Restzeit hinter der einfachen Tabelle, das neue liegt etwa gleichauf mit ihr und dem Boosting.
Grenzen: Die Menge je Schicht ist nicht besser als die übliche Verteilung (34 bis 35 %). Die P10–P90-Spanne ist etwas zu eng. Der Event-Decoder sieht die Uhrzeit nicht. Die Wirkung auf Entscheidungen ist nicht geprüft.
Tag und Schicht: Treffer beim ersten Beginn der Woche. Die Boosting-Spalte stammt aus `woche/je_schicht.csv`, gleiche Definition und gleiche Fallwochen, aber nicht gepaart gerechnet.

## Nachtrag 15.12.: Werden die echten Schichten getroffen? (`check_real_shifts.py`, `echte_schichten/`)

Raster nach den echten Schichten aus dem Log (Nachtrag „Wie lang sind die Schichten?“): je Tag Vormittag 7–13, Nachmittag 13–17, Abend 17–21:30 Uhr und Nacht, also 28 Felder je Woche.
„Ganzer Tag“ = Vormittag + Nachmittag. Gleiche 46 Sonntage, Testfälle und Ziehungen wie oben. Richtiges Feld = im Feld, das das Modell für den ersten Start am wahrscheinlichsten hält,
beginnt der Schritt wirklich. Tag, Tageszeit und Tagschicht werden am ersten echten Start gemessen. Tageszeit = Vormittag, Nachmittag oder Abend, egal an welchem Tag. Tagschicht = richtiger Tag und
richtig zwischen 7–17 Uhr und Abend unterschieden.

Wohin fallen die Starts? (alle W_-Schritte, Anteil an allen Starts der Woche)

| | Vormittag Mo–Sa | Nachmittag Mo–Sa | Abend Mo–Sa | Sonntag | Nacht |
| --- | --- | --- | --- | --- | --- |
| wirklich | 53 % | 35 % | 11 % | 0,1 % | 0,3 % |
| PSP bisher | 22 % | 15 % | 16 % | 7 % | 40 % |
| PSP Kalender ep1 | 50 % | 35 % | 14 % | 0,1 % | 1,3 % |

Treffer, alle W_-Schritte (9.853 Fallwochen mit einem Start):

| Modell | richtiges Feld | richtiger Tag | richtige Tageszeit | richtige Tagschicht | nennt Feld ohne Schicht |
| --- | --- | --- | --- | --- | --- |
| PSP bisher | 5 % | 30 % | 11 % | 7 % | 79 % |
| PSP Kalender ep1 | 38 % | 60 % | 60 % | 52 % | 0 % |
| PSP Kalender ep3 | 39 % | 59 % | 59 % | 51 % | 0 % |
| einfaches Modell | 37 % | 57 % | 60 % | 50 % | 1 % |
| übliches Profil | 27 % | 48 % | 63 % | 41 % | 0 % |
| Boosting | 41 % | 57 % | 62 % | 50 % | 0 % |

Gepaart, richtiges Feld, ep1 minus …: PSP bisher +32,9 Punkte (32,0 bis 33,8), Boosting −2,5 (−3,4 bis −1,7), übliches Profil +11,3 (10,5 bis 12,2), einfaches Modell +0,8 (0,0 bis 1,6).

Richtiges Feld je Schritt (PSP bisher / Kalender ep1 / Boosting / übliches Profil): Call after offers 6 / 41 / 43 / 22 %, Complete application 6 / 41 / 41 / 40 %,
Call incomplete files 6 / 25 / 27 / 16 %, Validate application 5 / 26 / 31 / 23 %.

Menge je Feld (Summe |Vorhersage − Ist| / Summe Ist, alle W_): PSP bisher 114 %, Kalender ep1 34 %, übliches Profil 33 %, reiner Zufall 12 %. Je Schritt ist Kalender ep1 gleichauf mit dem üblichen Profil.

Das neue PSP legt keine Starts mehr in Zeiten ohne Schicht und trifft den Tag am besten. Die Tageszeit trifft es aber nicht besser als „immer Vormittag“ (60 gegen 63 %). Abende überschätzt es
leicht (14 gegen 11 %, Freitagabend 17 statt 9 Starts). Insgesamt liegt es beim richtigen Feld knapp hinter dem Boosting.

## Nachtrag 15.12.: Ändern sich die Arbeitszeiten der Mitarbeiter im Lauf des Jahres? (`check_schedule_stability.py`, `schichten/stabilitaet*`)

Schichten wie oben (erstes bis letztes Event am Tag, mindestens 5 Events). Nur 86 Mitarbeiter mit mindestens 50 solchen Tagen (89 % aller Schichttage).

Unterschiede zwischen Mitarbeitern (über Mitarbeiter, P10 / Median / P90): üblicher Beginn 8:42 / 9:46 / 13:05, übliches Ende 15:31 / 16:54 / 17:26, Tage je Woche mit Arbeit 2,1 / 2,9 / 4,2.
Hauptschichtart: ganzer Tag 69, Vormittag 9, Abend 6, Nachmittag bis Abend 2. Die Hauptart macht im Median nur 46 % der Tage aus: Die meisten mischen.

Streuung des Beginns (Standardabweichung gesamt 2,9 h), zerlegt:

| Anteil | Mitarbeiter | Monat (im Mitarbeiter) | Tag (im Monat) |
| --- | --- | --- | --- |
| echte Monate | 28 % | 10 % | 62 % |
| zufällige Gruppen gleicher Größe | 28 % | 6 % | 66 % |

Ende und Länge ähnlich (Monat 10 bzw. 14 % gegen zufällig 7 %). Echte Monatsänderung also etwa 4 % der Streuung, rund 0,6 h Standardabweichung.

Erste gegen zweite Hälfte der Tage je Mitarbeiter (82 Mitarbeiter), daneben gerade gegen ungerade Kalenderwochen als Zufallsmaß:

| | erste/zweite Hälfte | gerade/ungerade Wochen |
| --- | --- | --- |
| Beginn verschoben, Median / P90 | 0,4 / 2,9 h | 0,2 / 1,4 h |
| Ende verschoben, Median / P90 | 0,2 / 2,9 h | 0,1 / 1,0 h |
| Tage je Woche, Median / P90 | 0,4 / 1,2 | 0,2 / 0,4 |
| Mischung der Schichtarten deutlich anders (Abstand > 0,3) | 16 % | 0 % |
| Hauptschichtart wechselt zwischen Quartalen | 47 % | 35 % (zufällige Quartale) |

Beispiele: User_46 erst 10:00–17:18 meist ganzer Tag, ab Juli 13:35–20:53 meist Nachmittag bis Abend oder Abend; User_70 erst Abend, ab Juli Nachmittag; User_27 ab August 4,4 statt 2,6 Tage je Woche.
Fazit: Die meisten Mitarbeiter behalten ihr Muster übers Jahr, etwa jeder sechste wechselt deutlich. Viel größer sind die Schwankung von Tag zu Tag und die Unterschiede zwischen Mitarbeitern.
Grenzen: Schichten nur aus Events abgeleitet; die rund 2,9 Tage je Woche zeigen, dass viele Arbeitstage im Log fehlen (weniger als 5 Events oder andere Arbeit).

## Nachtrag 15.12.: Personaleinsatz der nächsten Woche aus der PSP-Vorhersage (`plan_staff_week.py`, `einsatzplan/`)

Vorgabe des Nutzers: Am Sonntag sagt das PSP (Kalender-Zeit, Epoche 1) für jeden W_-Schritt und jede Stunde der Woche die Arbeit voraus (gezogene Sessions der offenen
Fälle mal gezogene Dauer, gemittelt über die Suffixe; Arbeit neuer Fälle aus dem Mittel der 4 Vorwochen). Ein ganzzahliges Programm setzt Mitarbeiter ein:
- jeder nur mit Schichten, die er in diesem Monat wirklich gearbeitet hat, und nur so oft (11.082 Muster aus 11.293 Mitarbeitertagen); Tag Mo–Sa frei wählbar;
- nur für Schritte, die er im Log mindestens 30-mal gemacht hat;
- jede Stunde Anwesenheit gibt rho × 60 Minuten Arbeit; jede Arbeit spätestens in der nächsten Stunde begonnen; Ziel wenigste Schichtstunden.
Bewertung: Nachspiel mit den echten Aufgaben der Woche (jede an den berechtigten Eingeteilten, der sie am frühesten beginnen kann). 46 Wochen, Februar bis Dezember 2016.

| rho | Verfahren | Schichtstunden je Woche | innerhalb 1 h begonnen | Wartezeit Mittel |
| --- | --- | --- | --- | --- |
| – | Ist (echte Schichten) | 991 | 99,9 % | 0,0 h |
| 0,5 | perfekte Voraussicht | 814 | 99,1 % | 0,08 h |
| 0,5 | üblich (Mittel 4 Vorwochen) | 804 | 98,9 % | 0,08 h |
| 0,5 | PSP | 837 | 98,1 % | 0,19 h |
| 0,75 | perfekte Voraussicht | 543 | 99,6 % | 0,04 h |
| 0,75 | üblich | 537 | 96,4 % | 0,22 h |
| 0,75 | PSP | 557 | 95,0 % | 0,26 h |
| 1,0 | perfekte Voraussicht | 411 | 98,8 % | 0,19 h |
| 1,0 | üblich | 405 | 67,3 % | 2,22 h |
| 1,0 | PSP | 426 | 65,4 % | 2,43 h |

Gepaart über Wochen, PSP − üblich (95 %-Bootstrap): rho 0,5 +33 h (0 bis +69), −0,8 Punkte (−1,8 bis 0); rho 0,75 +19 h (−1 bis +41), −1,4 Punkte (−3,0 bis 0);
rho 1,0 +22 h (+5 bis +38), −1,9 Punkte (−10 bis +6). Perfekte Voraussicht − üblich bei rho 1,0: +6 h, +31 Punkte (+23 bis +40).

Warum: Bedarf der offenen Fälle (nur dort unterscheiden sich PSP und üblich), Abweichung von der echten Arbeit:

| | üblich | PSP |
| --- | --- | --- |
| je Schritt und Tag | 33 % | 38 % |
| je Schritt und Stunde | 59 % | 68 % |
| Schritt-Stunden mit Bedarf (wirklich 18 %) | 26 % | 46 % |

Das PSP verschmiert die Arbeit über zu viele Stunden; der Plan stellt dann zu vielen Stunden Berechtigte hin und verfehlt trotzdem die Spitzen. Die Menge je Woche stimmt
(Testfälle 54 statt 52 h), die Verteilung über die Wochentage auch. Gezogene Dauern seltener Schritte falsch (Personal Loan collection 67 statt 0,6 min, Shortened completion
53 statt 5,6 min; zusammen etwa 3 % der Arbeit). Rund 80 % der offenen Fälle sind Trainingsfälle; für Testfälle allein liegt das PSP je Schritt und Tag 48 % daneben.

Fazit: Kennte man den echten Bedarf, ließe sich bei gleichen Stunden viel besser planen (rho 1,0: 99 statt 67 % rechtzeitig). Das PSP liefert diesen Vorteil nicht; es ist
etwas schlechter als einfach die Arbeit der letzten 4 Wochen zu nehmen.
Grenzen: rho angenommen; nur W_-Arbeit (Ist-Schichten decken mehr ab, der Vergleich mit Ist ist deshalb nicht fair); Löser bei PSP-Bedarf weniger nah am Optimum
(Lücke im Mittel 5–12 % statt 1–4 %), in sauber gelösten Wochen aber gleiches Bild. Erster Lauf behielt nach dem zweiten Lösen immer den zweiten Plan, auch wenn er
schlechter war (Lücke bis 99 %); korrigiert, alter Lauf in `einsatzplan_v1_fehler/`.
Nachtrag 16.12.: Ist 99,9 % innerhalb 1 h gilt per Bau, weil das Nachspiel den echten Start als frühesten Beginn nimmt; alle Wartezeiten sind zusätzliche Wartezeiten.
Echte Wartezeit im Log (schedule → start) sichtbar nur bei Complete application (51 % innerhalb 1 h, Median 0,23 h, P90 44 h) und Handle leads (49 %, P90 17 h);
bei Validate, Call incomplete und Call after offers liegen schedule und start fast gleichzeitig, die echte Bereitzeit steht nicht im Log.
PDF zur Vorgehensweise: `einsatzplan/vorgehen_einsatzplan.pdf` (`describe_staff_planning.py`).

## Nachtrag 16.12.: Personaleinsatz mit Aktionen außerhalb der W_-Sessions (`plan_staff_week.py`, `einsatzplan_aktionen/`)

Wunsch des Nutzers: Auch für die menschlichen A_/O_-Aktionen außerhalb der W_-Sessions (O_Accepted > A_Pending usw.) sollen Berechtigte anwesend sein, damit sie nicht
warten; die Zeit der Aktionen bleibt unverändert. Umsetzung: Aktion = Zeitpunkt ohne Dauer, belegt keine Kapazität (35.921 im Log, 6 Arten; Berechtigte je Art:
Angebot annehmen 36, Antrag annehmen 90, Angebot erstellen und senden 92, Ablehnen 18, Stornieren 87, Rücklauf erfassen 35). Im Programm soll in jeder Stunde mit
erwarteten Aktionen einer Art ein Berechtigter da sein (sonst Strafe 100 je erwarteter Aktion); im Nachspiel ist eine Aktion sofort bedient, wenn zu ihrem echten
Zeitpunkt ein berechtigter Eingeplanter in einem seiner Blöcke ist. PSP-Aktionen: gezogene A_/O_-Events außerhalb gezogener Sessions, gewichtet mit dem Personenanteil
im echten Log (A_Cancelled 0,18, O_Cancelled 0,44, sonst 1). Fallstrick: O_Accepted steht im Log in derselben Sekunde wie das ate_abort eines pausierten W_-Schritts;
zählt jedes W_-Event als Sessiongrenze, verschwinden fast alle Annahmen (0,1 statt 140 je Woche). Grenze ist jetzt nur ein Event, das wirklich öffnet oder schließt.
Korrektur: Die Läufe bis 15.12. zogen 100 Suffixe je Fall (samples in config.yaml), nicht 300; dieser Lauf zieht 300 (45 min GPU, 2,1 GB).

| rho | Verfahren | Schichtstunden je Woche | W_ innerhalb 1 h | Aktionen sofort bedient | Aktion Wartezeit Mittel |
| --- | --- | --- | --- | --- | --- |
| – | Ist | 991 | 99,9 % | 99,9 % | 0,01 h |
| 0,5 | perfekte Voraussicht | 832 | 99,0 % | 98,7 % | 0,06 h |
| 0,5 | üblich | 821 | 98,9 % | 97,9 % | 0,09 h |
| 0,5 | PSP | 844 | 98,0 % | 96,1 % | 0,17 h |
| 0,75 | perfekte Voraussicht | 557 | 99,5 % | 98,7 % | 0,03 h |
| 0,75 | üblich | 547 | 96,8 % | 98,6 % | 0,06 h |
| 0,75 | PSP | 565 | 95,5 % | 97,7 % | 0,09 h |
| 1,0 | perfekte Voraussicht | 437 | 98,9 % | 98,7 % | 0,03 h |
| 1,0 | üblich | 424 | 75,1 % | 98,4 % | 0,07 h |
| 1,0 | PSP | 443 | 67,6 % | 98,0 % | 0,08 h |

Gepaart über 46 Wochen, PSP − üblich (95 %-Bereich): Stunden +23 (−14 bis +60) / +18 (−3 bis +39) / +19 (+2 bis +35); Aktionen sofort −1,8 (−3,1 bis −0,5) /
−0,9 (−1,6 bis −0,2) / −0,4 (−1,1 bis +0,3) Punkte; W_ innerhalb 1 h −0,9 / −1,3 / −7,5 Punkte. Perfekte Voraussicht − üblich, Aktionen sofort: +0,8 / +0,1 / +0,3 Punkte.
Angebot annehmen sofort: perfekt 98,6 / 98,4 / 98,4 %, üblich 97,0 / 98,2 / 97,9 %, PSP 94,8 / 96,5 / 97,0 %; Ablehnen bei allen am niedrigsten (95–97 %, auch Ist 97,4 %).
Was die Aktionen kosten (gegen Lauf ohne Aktionen, gleiche Woche): perfekt +14 bis +26 h, üblich +10 bis +19 h, PSP +7 bis +16 h je Woche; W_ innerhalb 1 h unverändert,
nur üblich bei rho 1,0 +7,7 Punkte (die zusätzlichen Leute helfen auch der W_-Arbeit).

Aktionen je Woche (alle Fälle): echt 694, üblich 688, PSP 753 (Stornieren 73 statt 39, Ablehnen 45 statt 38). Abweichung je Art und Stunde: üblich 84 %, PSP 84 %;
Art-Stunden mit erwarteten Aktionen: echt 20 %, üblich 30 %, PSP 57 % (wieder verschmiert). Im PSP-Plan bleiben 17–28 erwartete Aktionen je Woche ungedeckt
(perfekt 1–3): viele Stunden mit nur Bruchteilen einer erwarteten Aktion lohnen die Strafe nicht; 7,8 PSP-Aktionen je Woche fallen in Stunden ohne möglichen Berechtigten.
Der Plan zählt eine Person als anwesend, wenn sie irgendwann in der Stunde da ist (anteilig); deshalb erreicht auch perfekte Voraussicht nur 98,7 %, 0,4 % der Aktionen
finden in der ganzen Woche keinen Berechtigten mehr.
Treffer W_-Bedarf mit 300 statt 100 Suffixen fast gleich (offen: je Schritt und Tag 38 %, je Stunde 68 %, Schritt-Stunden mit Bedarf 52 statt 46 %).
Lücke zur unteren Schranke jetzt bei allen Verfahren im Mittel 4–10 % (Höchstwert 43 %), Stundenunterschiede von ±20 h liegen damit im Rauschen des Lösers.

Fazit: Die Aktionen sind fast umsonst gedeckt: Die Leute, die für die W_-Arbeit ohnehin da sind, sind meist auch für die Aktionen berechtigt; schon der
4-Wochen-Durchschnitt erreicht 98–99 %, echtes Wissen bringt höchstens +0,8 Punkte. Das PSP ist auch hier etwas schlechter als der Durchschnitt (bis −1,8 Punkte),
weil es die Aktionen über zu viele Stunden verteilt und Stornierungen fast doppelt so oft erwartet.
PDF (aktualisiert, 300 Suffixe, Aktionen): `einsatzplan_aktionen/vorgehen_einsatzplan.pdf`.

## 2026-12-19: Einsatzpläne im Simulator (geschlossene Schleife), Endstand

`simulate_staff_week.py` (Läufe über `run_staff_sim.py`, Auswertung `evaluate_staff_sim.py`, Ordner `einsatz_sim/`): Simulator unverändert; jede Woche
ab 8.2.2016 plant das Verfahren am Montag 0:00 aus dem simulierten Stand, im Dienst ist nur, wer im Plan steht. PSP: 300 Suffixe der offenen Simulatorfälle +
Arbeit neuer Fälle als Mittel der 4 Vorwochen (≈ 32 % der W_-Arbeit); üblich: Mittel der 4 Vorwochen; perfekt: Raster des Laufs ohne Planung (gleicher Seed).
Fälle mit Beginn 8.2.–27.11. (rund 26.100 je Seed), Seeds 0 und 1. Bis 8.2. sind alle Läufe gleich (1.204 vorher fertige Fälle identisch).
Kontrollen: „alle" = jede echte Schicht an ihrem echten Tag, eingegeben wie ein Plan; „stoerung" = ohne Planung, nur am 8.2. eine Stunde niemand im Dienst.

| rho | Verfahren | Std./Woche | Warten auf MA je Fall | Schritte > 1 h | DLZ Mittel | DLZ Median | DLZ − ohne Planung (95 %) |
|---|---|---|---|---|---|---|---|
| – | ohne Planung (Dienstplan des Simulators) | – | 3,97 h | 4,9 % | 23,06 d | 20,79 d | – |
| – | Kontrolle stoerung | – | 4,05 h | 5,0 % | 23,08 d | 20,76 d | +0,02 (−0,12 bis +0,16) |
| – | Kontrolle alle | 988 | 4,68 h | 5,0 % | 23,13 d | 20,74 d | +0,06 (−0,07 bis +0,20) |
| 0,75 | perfekt | 544 | 4,37 h | 5,1 % | 22,92 d | 20,30 d | −0,15 (−0,28 bis −0,01) |
| 0,75 | üblich | 541 | 4,50 h | 5,3 % | 22,86 d | 20,27 d | −0,21 (−0,33 bis −0,07) |
| 0,75 | PSP | 563 | 4,56 h | 5,6 % | 22,73 d | 20,01 d | −0,34 (−0,48 bis −0,20) |
| 1,0 | perfekt | 419 | 6,51 h | 9,0 % | 22,93 d | 20,18 d | −0,13 (−0,28 bis +0,02) |
| 1,0 | üblich | 417 | 7,66 h | 11,6 % | 23,04 d | 20,36 d | −0,02 (−0,18 bis +0,13) |
| 1,0 | PSP | 437 | 7,09 h | 10,8 % | 22,91 d | 20,28 d | −0,15 (−0,29 bis −0,02) |

PSP − üblich, beide rho zusammen: DLZ −0,13 d (−0,24 bis −0,02), Warten −0,26 h (−0,62 bis +0,12), Stunden +22 (+9 bis +35) bei 0,75 und +21 (+12 bis +30) bei
1,0. PSP − perfekt: DLZ −0,11 d (−0,23 bis +0,01). Das PSP liegt also nicht schlechter als „perfekt", sein kleiner DLZ-Vorsprung kann damit nicht von einer
besseren Vorhersage kommen. Lücke zur unteren Schranke: PSP 7–9 %, üblich 3 %, perfekt 2–3 %; ein Teil der Mehrstunden des PSP ist Rest des Lösers.

Korrektur zum Zwischenstand vom 17.12.: Dort stand, die Minuswerte gegen „ohne Planung" seien Zufall. Das stimmt nicht. Die Kontrollen liegen im Mittel bei
+0,02 und +0,06 d (einzelne Seeds −0,12 bis +0,16), alle Pläne zusammen bei −0,23 d (−0,36 bis −0,10) gegen „alle"; der Median sinkt in allen 12 Plan-Läufen
um 0,2 bis 0,8 d (Kontrollen −0,11 bis +0,05). Der Rückgang ist ein kleiner Effekt der ausgedünnten Besetzung, bei jedem Verfahren, trotz mehr Warten.

Ursache (geklärt 19.12., `decompose_staff_sim.py`, dieselben Pläne mit allen Events noch einmal abgespielt, `einsatz_sim_events/`, DLZ je Fall zu 100 % gleich):
Unterschied zu „ohne Planung" in Tagen je Fall; „liegen" = Abstände ohne offene W_-Session (Frist bis Stornierung, Kundenantwort, Schließen offener Schritte).

| Plan | Warten auf MA | Pause vor W_-Schritt | Arbeit | liegen | DLZ |
|---|---|---|---|---|---|
| PSP 0,75 | +0,02 | +0,04 | +0,00 | −0,41 (−0,51 bis −0,30) | −0,34 |
| üblich 0,75 | +0,02 | +0,11 | +0,00 | −0,34 (−0,44 bis −0,24) | −0,21 |
| PSP 1,0 | +0,13 | +0,19 | +0,01 | −0,47 (−0,57 bis −0,37) | −0,15 |

Größter Einzelposten: Zeit bis A_Cancelled −0,16 bis −0,21 d je Fall. Versuch Ersatzperson (`--ersatzperson`, `einsatz_sim_ersatzperson/`): Dienstplan, Zuteilung und
Warten echt, aber das Verlaufsmodell des Simulators sieht statt des wirklichen Bearbeiters eine vom Plan unabhängige zufällige Person. DLZ gegen ohne Planung dann
PSP 0,75 −0,05 (−0,15 bis +0,07), üblich 0,75 −0,03 (−0,13 bis +0,08), PSP 1,0 +0,09 (−0,05 bis +0,22), liegen −0,01 bis −0,06. Der Rückgang kommt also daher, WER
arbeitet (andere Personen, mehr verschiedene je Fall), nicht von der Planung der Mengen. Der Simulator hat diese Zusammenhänge aus dem Log gelernt; ob sie in echt
ursächlich sind, ist offen. Ohne den Personeneffekt verlängert Planung die DLZ um etwa das zusätzliche Warten.
Die Paarung je Fall greift weiterhin nicht (SD 16 d, < 1 % gleiche DLZ).

Aktionen mit Berechtigtem im Dienst überall 0,89–0,90 (auch ohne Planung). Vom Warten sind ≈ 3,7 h je Fall „niemand im Dienst".

Fazit: Im Simulator reichen 540–560 statt 988 Schichtstunden je Woche (−43 bis −45 %), ohne dass Fälle länger dauern; auch bei rho 1,0 (−56 bis −58 %) steigt nur das
Warten um 2,5–3,7 h je Fall. Das leistet der einfache 4-Wochen-Durchschnitt genauso; das PSP braucht dafür rund 21 h je Woche mehr. Nicht im Modell: Arbeit
außerhalb des Logs, Pausen, Einarbeitung; A_/O_-Aktionen warten im Simulator nie.

Technik: Ein PSP-Lauf belegt beim Ziehen bis 23 GB GPU-Speicher, PSP-Läufe also nur nacheinander (je 2 h 15 min); `expandable_segments` scheitert an der
Adressraumgrenze von 56 GB.
