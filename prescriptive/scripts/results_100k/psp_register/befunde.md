# Befunde zu den BPIC17-PSP-Konfigurationen (von Hand geführt, neueste oben)

Zahlen stehen in `register.md` / `register.csv` (erzeugt von `register_erstellen.py`). Hier stehen nur Deutungen,
Schlussfolgerungen und offene Fragen, jeweils mit Datum. Bei jedem neuen Ergebnis: Register neu erzeugen und hier einen
Eintrag ergänzen. Feste Regeln für PSP-Änderungen: Loss Attenuation, Dropout-Maske und im Decoder gezogene Suffixe mit
Event und Zeit je Schritt bleiben; Bewertung über einen Restzeitkopf ist verboten.

## Ziel des Nutzers (2026-11-26 13:00) – ein Modell für alle Ziele

„Ein Modell, das nicht für jedes Ziel neu kalibriert werden muss: die richtigen Events an den richtigen Positionen zu den richtigen
Zeitpunkten aufgrund der Effekte aus dem Prefix, und es muss zwischen Optionen unterscheiden können. Der Outcome (Conformance,
Durchlaufzeit, …) ist Sache der Policy.“ Folgen für die Bewertung: zuerst zielfreie Maßstäbe (Verteilung der Suffixe je Option und
Optionswirkung auf Events / Reihenfolge / Zeiten gegen die Simulator-Wahrheit, Gültigkeit), dann mehrere Ziele mit DEMSELBEN Modell.
Zielspezifische Teile (Kalibrierung je (Punkt, Option) auf die Restzeit wie bei tlsvk) gehören nicht zum Ziel; Gewinne, die daher
kommen, sind entsprechend zu kennzeichnen.

## Aktueller Stand: beste Konfiguration

- **Ergänzung 2026-11-25 22:35 (Konformität):** PSP mit Rückwärtsinduktion (konformanz_rw) 74,7 % / 0,520 Abweichungen, Wahlen zu 81 %
  wie die optimale Kombi (sw0 73 %, Forest 84 %); gegen sw0 −1,2 ± 1,1 pp n.s. → sw0 bleibt beim Konform-Anteil vorn, rw hat die
  wenigsten Abweichungen. Hebel b (konformanz_hb) 74,3 %, schlechter als sw0 (−1,5 ± 0,7).
- **Stand 2026-11-24 21:50 (Konformität, Simulator mit Effekten v3, Aufbau F, 12 × 200): bestes PSP ist konformanz_sw0 (8 Option-Netze,
  Statik-Abbildung im Decoder nur über den Event-Verlust trainiert): 75,9 % konform, 0,522 Abweichungen; gegen Regel +3,9 ± 0,8 pp,
  gegen ol300 +3,1 ± 1,1; gleichauf mit dem Forest mit Rückwärtsinduktion (76,4 %, Abstand 0,5 ± 0,8 n.s.).** (Eintrag 21:50)
- **Stand 2026-11-20 01:45 (Aufbau F, korrigierter Simulator, 12 × 200): bestes PSP online ist der T-Learner mit Suffix-Verlust
  + Kalibrierung je (Punkt, Option) und Zufallszahlen je Ereignis (tlsvk_fest300): +2,61 ± 0,47 gegen die Bank, Regel +2,63
  (Abstand 0,02 ± 0,29) – gleichauf mit der Regel.** Abweichungen 0 / 6 / 1 / 1 %. Vorher tlsv +2,23, tlcrn +2,29, (c) 300 +1,97
  (Einträge 01:45, 00:55, 20:10). Vorbehalt: Kalibrierung in der jetzigen Form schrumpft fallabhängige Unterschiede (Eintrag 01:45).
- **Stand 2026-11-19 20:10 (Aufbau F, korrigierter Simulator, 12 × 200): bestes PSP online ist der T-Learner mit Suffix-Verlust
  und Zufallszahlen je Ereignis (tlsv_fest300): +2,23 ± 0,50 gegen die Bank, bereinigt ≈ +2,2; Regel +2,63 (Abstand 0,40 ± 0,32, n.s.).**
  tlcrn (ohne Suffix-Verlust) +2,29, bereinigt ≈ +2,0; (c) 300 +1,97. Fehler an nachlegen 34 → 10 %, Rest-Rückstand jetzt aus konzept /
  nach V. (Einträge 20:10, 18:30, 12:55).
- **Offline-Entscheidungssignal: (c)** (`real_alle_s60_normal`): AIPW-Vorzeichen 84/96/80/80 %, kleinstes Rauschen
  (gepaarter SE 1,29 Tage, Optionskorrelation 0,64), unter den fertigen Modellen an 4 von 5 Gruppen am nächsten an der Simulator-Wahrheit.
- **Online:** im älteren Simulator (c) +1,84 Tage gegen die Bank (10 Seeds); im korrigierten Simulator (3 × 200) (c) adaptiv
  ohne Rückfall +0,88 und D ohne Rückfall +0,82, beide innerhalb des Rauschens (SE 0,5–0,9).
- **Kein PSP erreicht Causal Forest / X-Learner / feste AIPW-Regel** (+2,85 / +2,71 / +2,97 im älteren Simulator; Forest
  +2,62 im korrigierten). Grund: kaum fallindividuelle Effekte (Screening: kein Policy-Gewinn an allen vier Punkten), die
  Verfahren gewinnen über einen präzisen Mittelwert je Punkt, PSP verliert über 100 verrauschte Ziehungen je Entscheidung
  plus fehlendes Langzeitgedächtnis.
- **Suffixgüte** (Abläufe) ist mit Teacher Forcing 1 am besten (DLS 0,39–0,40), das verbessert die Entscheidungen aber nicht.
- **Mehr Ziehungen helfen (c) deutlich**: mit 300 statt 100 Ziehungen +2,45 Tage (5 fertige Seeds, gerundete Werte) gegen
  Causal Forest +2,69 auf denselben Seeds; mit 100 Ziehungen +1,84. Für OE bringen 300 Ziehungen nur +1,12 (Forest +2,94).
  → Für die beste PSP-Konfiguration ist die Ziehungszahl ein Hebel mindestens so groß wie die Architektur.
  Gepaart auf denselben Seeds 0–4 (nachgerechnet 2026-11-17; 300er-Werte nur auf 0,1 Tage gerundet im Log, Lauf brach nach 5 Seeds ab):
  (c) 300 minus (c) 100 +0,72 ± 0,26 Tage (4 von 5 Seeds besser); Causal Forest minus (c) 300 +0,24 ± 0,13; Regel minus (c) 300 +0,39 ± 0,17.
  Mittel Seeds 0–4: Regel 2,83, Forest 2,69, X-Learner 2,46, (c) 300 2,45, XGB 1,92, (c) 100 1,73.

## Nächste Schritte (Empfehlung 2026-11-16, nach erwartetem Outcome-Gewinn je Aufwand)

Woher die Lücke von (c) zur Regel (−1,14 Tage, 10 Seeds) kommt: (1) Rauschen – das Signal von (c) stimmt, wo es sicher ist
(97–100 % AIPW-Vorzeichen), ist aber bei 100 Ziehungen nur in 15–32 % der Entscheidungen sicher; 300 Ziehungen schlossen den Abstand
zum Forest weitgehend (+2,45 vs. +2,69). (2) Zu kleine Effekte – Konzept nur 58 % der Simulator-Wahrheit; der Endzustand-Kanal
(Option ändert, wie der Fall endet), der im Simulator 15–33 % der Effekte trägt (Konzept 0,42, nach V. 0,29, Nachlegen 0,70 Tage),
fehlt in allen Modellen (≈ 0), weil 47 % der (c)-Ziehungen gar keinen Endzustand erreichen (A_Pending 15 % statt ~55 %).
(3) Nachlegen ab dem 2. Besuch falsches Vorzeichen (−1,9 statt +0,4) → zu viele Angebote (2,3–2,4 je Fall statt 1,3).

1. **Rauschen senken bei (c)** (kein Training nötig): (a) offline aus `psp_rauschen_*/entscheidungen.csv` durchrechnen, was
   mehr Ziehungen (Poolen je Punkt vom Nutzer gestrichen) an Vorzeichen bringen (Minuten); (b) Kopplung der Optionen verbessern
   (gemeinsames Gumbel-Rauschen je Schritt und Token für die Eventwahl, gemeinsames Normalrauschen je Schritt für die Zeiten),
   messen mit psp_rauschen (Optionskorrelation 0,64 → ?, gepaarter SE); (c) online (c) adaptiv bis |z| > 2 (max. 300–500) im
   Standardaufbau, 10 Seeds gepaart mit Bank/Regel/Forest.
2. **Endzustände in den Ziehungen reparieren** (die Ziehgüte, die für das Outcome zählt): erst Ursache der 47 % ohne Ende
   bestimmen (EOS zu früh / Schrittgrenze 60 / Schleifen; aus `psp_zerlegung/ziehungen.csv.gz`), dann gezielt beheben (z. B.
   EOS beim Ziehen erst nach einem Endzustand zulassen, Wahrscheinlichkeiten des Netzes renormiert; oder längerer Decoder);
   prüfen mit Zerlegung (Endzustand-Anteile, Endzustand-Kanal), psp_rauschen, punkte_alle. TF1 zeigt, dass realistische Enden
   allein nicht reichen (Kopplung bricht dort ein) → mit Punkt 1 (b) kombinieren.
3. **Konzept: Dauer-Anteil verfolgen** – Simulator 2,36 Tage aus der Dauer, (c) 1,48: Abschnitt für Abschnitt gegen die
   Simulator-Wahrheit wie bei leads_meilensteine (≈ 30 min).
4. **ZZ abschließen** (Ep. 9 / final), danach Ablation „nur Zähler“ ohne Zeit je Event, falls das Gedächtnis hält, aber die
   Streuung (SD 26 Tage) bleibt – Zeit je Event ist der wahrscheinlichste Grund der Streuung.
5. **Simulator neu vermessen** (KPIs und Screening-Validierung sind vom 06.11., vor gelernter Zuteilung und korrigierter
   Optionsprüfung), damit die Simulator-Spalten aktuell sind.
6. Später/niedriger: first_only beim Nachlegen (bei s40 online ohne Gewinn: 1,30 vs. 1,39), Simulator-Verbesserungen.

Nicht weiter verfolgen: Varianten nur für bessere Suffixähnlichkeit (TF1: beste DLS, schwächstes Signal); Modellauswahl über den
Validierungsverlust; absolute Zeitgenauigkeit an Wahlpunkten (Grenze: naiv 10,3–10,9 Tage MAE, selbst mit bekanntem Endzustand
7,1–7,7; alle Modelle ≈ naiv); 3 × 200-Onlineläufe für Unterschiede < 1,5 Tage.

**Simulator als Ursache?** Für die Lücke von PSP zur Regel nein: Forest, X-Learner und Regel (alle aus dem echten Log) erreichen im
selben Simulator +2,7 bis +3,0 Tage; XGB aus dem echten Log +5,2 vs. PSP +0,6 (06.11.). Schwächen des Simulators (Abschnitt
„Simulator“ in register.md): Effekte nur ~64 % der echten Größe bei Konzept, nach Vervollständigung, Leads (z 2–5; Nachlegen
gleich groß); Zustände an Konzept/Nachlegen/Leads von echten unterscheidbar (AUC 0,76–0,80, v. a. Fallalter); nur 47 % der
simulierten Fälle haben eine echte Variante; Wartezeit auf den Start 70 % zu kurz; Mitarbeitereffekte nicht nachgebildet. Folge:
absolute Online-Gewinne sind kleiner als in der Wirklichkeit, die Rangfolge der Verfahren bleibt fair, Mitarbeiterpunkte sind
online nicht aussagekräftig.

## 2026-12-19: Screening nachgerechnet (AIPW + DR-Learner, echtes Log) – zwei Schwächen der Punktdefinition

- PDF zum Verfahren: `screening/Screening_DR-Learner.pdf`. Die sechs Control-Flow-Punkte neu gerechnet (evaluation.evaluate, 5 Folds,
  Seed 0, Katalog catalog_screening_alle.yaml): identisch mit dem Lauf vom 06.11. (`screening_alle`).
- **annehmen_bei_konzept: in 7.313 von 24.296 Fällen (30 %) gibt es keine Wahl** – W_Complete application läuft schon, es folgt zu 100 %
  A_Accepted. Effekt (Mittel von Γ, Hilfsmodelle nicht neu angepasst): alle +5,37 [4,81; 5,92]; ohne diese Fälle +4,89 [4,11; 5,67]; nur
  Propensity 0,05–0,95 +4,65 [3,94; 5,37].
- **handle_leads: Option 0 (withdraw) bucht zu 99,5 % der Systemnutzer User_1**, Median 1,0 Minute nach schedule. Ob das eine Wahl der
  Bank ist, ist offen. „Anteil System“ im Screening zählt nur Option 1 und zeigt es deshalb nicht.
- DR-Learner: weicht in 12 / 23 / 38 / 31 % der Fälle von der festen Regel ab (konzept / nach V. / nachlegen / leads) und ist dort 5,0 / 2,9 /
  1,4 / 1,9 Tage schlechter. Der gemessene Effekt hat in allen Fünfteln von τ̂ dasselbe Vorzeichen wie der mittlere Effekt.

## 2026-11-16: Ist die Optionsprüfung des Simulators (15.11.) sinnvoll? Prüfung am echten Log

- Regel (`interventions/work_state.py`): W_-Arbeit darf nicht „start“en, wenn sie aktiv oder pausiert ist, und nur „resume“n, wenn
  sie pausiert oder unbeobachtet ist. Im echten Log verletzen das nur 1.017 von 128.227 Starts (0,8 %, alle „start“ bei aktiver
  Arbeit) und 0 von 127.160 Resumes → die Regel beschreibt die Wirklichkeit; der alte Simulator ließ unmögliche Aktionen zu.
- Wirkung an den Wahlpunkten (echter Log): nach Vervollständigung, Nachlegen, Leads 100 % beider Optionen zulässig → **die Prüfung
  kann den Unterschied beim Nachlegen nicht erklären** (O_-Events sind immer zulässig). Bei **Konzept** ist W_Complete application
  in **35 %** der Besuche schon aktiv → „W_Complete application|start“ unzulässig, der neue Simulator lässt dann nur A_Accepted zu
  (siehe Korrektur unten: das betrifft nur die Besuche, an denen der Wahlpunkt überhaupt feuert).
- Echter Log in genau diesen Zuständen: danach 66 % A_Accepted, 34 % W_Complete application|suspend.
- **Korrektur (gleicher Tag, nach Blick in den Code):** Der Wahlpunkt feuert nur, wenn das Simulator-Modell eine der Optionen als
  nächstes Event zieht (`drawn in point_control_flow[1]`). Zieht es bei aktiver Arbeit „suspend“ (echt 34 %), gibt es gar keine
  Entscheidung, der Fall läuft normal weiter → die Bank wird NICHT zum Annehmen gezwungen. Betroffen sind nur Entscheidungen, bei
  denen das Modell A_Accepted (oder selten einen doppelten Start) zieht. Im echten Log sind das ≈ 30 % der Konzept-Entscheidungen
  (≈ 7.300 von 24.300) und dort wurde immer angenommen – eine echte Alternative wurde nie beobachtet (passt zur niedrigen
  Überlappung 0,56 bei Konzept). → **Die Korrektur entfernt nur eine unrealistische Option und ist sinnvoll.**
- Warum es sie braucht: Der Simulator lässt nur Übergänge zu, die im echten Log direkt aufeinander folgten (`allowed[a, b]` in
  `next_event_prediction/event_time_model.py`, nur das vorige Token). A_Concept → W_Complete application|start ist ein häufiger echter
  Übergang (wenn die Arbeit geplant ist), die Maske kennt aber den Arbeitszustand nicht; die Wahl der Policy ersetzt das gezogene
  Event ohne weitere Prüfung → im alten Simulator konnten Policy und RCT-Zufallswahl einen doppelten Start erzeugen.
- Folge: Die RCT-Wahrheit vom 14.11. (Konzept +2,79) enthält im Zufallsarm „start“ doppelte Starts in den ≈ 30 % aktiven
  Entscheidungen → Konzept-Wahrheit mit dem korrigierten Simulator neu messen. Zustandsabhängige Optionen ({A_Accepted, suspend} bei
  aktiver Arbeit) wären eine neue Intervention, keine Fehlerbehebung.
- Die Simulatoränderungen sind uncommittet und stammen aus einer anderen Sitzung → vor Änderungen mit dem Nutzer abstimmen.

## 2026-11-16: Warum (c) im korrigierten Simulator nur +0,02 statt +1,84 Tage (Indizien, nicht bewiesen)

- Nachtrag: Die Optionsprüfung betrifft nur Konzept (siehe oben), nicht das Nachlegen. Die stärkere Angebotsschleife muss also aus der
  gelernten Zuteilung, dem kleinen Laufumfang oder Zufall kommen; offen.

- Unterschiedliche Aufbauten: der 10-Seed-Lauf nutzte die Katalogkopie mit zufälliger Zuteilung und den Simulator vor dem 15.11.;
  der korrigierte Lauf gelernte Bank-Zuteilung (Standard seit 08.11.) und die Optionsprüfung vom 15.11. (nicht zulässige Optionen
  werden für Bank und Policy vor dem Ziehen entfernt, wiederholtes Öffnen gilt nicht als neue Aufgabe; uncommittete Änderungen in
  `case_engine_lifecycle_aware.py`, `interventions/__init__.py`, `resources/case_allocation.py`). Bank 21,14 statt 22,33 Tage.
- Rauschen: 3 × 200 Fälle, SE 0,74; je Seed −0,68 / −0,75 / +1,51; zwei fast gleiche (c)-Policies (fest 100 vs. adaptiv ohne)
  liegen 0,86 Tage auseinander. Der Abstand 1,84 → 0,02 ist ≈ 2,4 SE, also vermutlich nicht nur Rauschen.
- Muster: wer beim Nachlegen in die Angebotsschleife gerät, verliert im korrigierten Simulator: Causal Forest (1,27 Angebote je
  Fall, Bank 1,31) 2,85 → 2,62; XGB (2,23 Angebote) 1,92 → 1,18; (c) (2,44 Angebote) 1,84 → 0,02 bzw. 0,88 (adaptiv). Im alten
  Lauf erzeugte (c) nur +1,6 Events je Fall gegenüber der Bank (≈ +0,4–0,5 Angebote), XGB +0,45 Events; im korrigierten +1,13 bzw.
  +0,92 Angebote je Fall → die Schleife ist dort mehrfach stärker. Wahlanteile sonst gleich ((c) alt: A_Accepted 89 / 92 %,
  Create Offer 50 %, Leads withdraw 82 %; korrigiert regelkonform 90 / 88 / 52 / 82 %).
- Prüfung (billig): (c) im korrigierten Simulator mit `first_only` beim Nachlegen (spätere Besuche folgen der Bank); springt der
  Gewinn deutlich, ist die Schleife bestätigt. Danach gehört das falsche Vorzeichen bei späteren Besuchen (−1,9 statt +0,4) in die
  Liste der Modellfehler mit höchster Priorität.

## 2026-11-16: Querschnitt aus dem Register (alle vorhandenen Messungen zusammengeführt)

- **Effektgrößen offline** (Optionsunterschied / AIPW-Effekt auf dem echten Log 5,37 / 2,94 / −1,46 / −2,22 Tage): (c) erreicht
  27 / 71 / 83 / 56 %, s40 45 / 89 / 102 / 36 %, alle anderen fertigen Modelle höchstens 20 % bei Konzept. Konzept wird von allen
  Modellen stark unterschätzt (auch gegen die Simulator-Wahrheit 2,79: (c) 1,61). AIPW-Effekte sind auf dem echten Log größer als im
  Simulator (Konzept 5,37 vs. 2,79).
- **Entscheidungssicherheit**: bei (c) sind mit 100 Ziehungen nur 15–32 % der Entscheidungen sicher (|z| > 2), diese aber zu
  97–100 % mit AIPW-Vorzeichen; nötige Ziehungen für |z| = 2 im Median 160–390 (s40 230–850, die übrigen meist 500–1.000). Passt zum Online-Gewinn
  mit 300 Ziehungen. → Bei (c) ist das Signal richtig und nur verrauscht; bei den übrigen Modellen fehlt eher das Signal selbst.
- **AIPW-Details**: KIs eng, Policy-Gewinn einer Einzelfall-Policy an allen vier Punkten −0,5 bis −0,7 Tage (feste Regel besser),
  BLP-p 0,05–0,50, E-Werte 1,45–2,25.

- **Zerlegung Pfad/Zeit**: In allen Modellen kommt der Optionsvorteil fast nur aus den Abständen (Pfadanteil |≤ 0,26| Tage,
  Ausnahme OE beim Nachlegen −0,51). Im echten Log hat der beobachtete Unterschied deutliche Pfadanteile (Konzept 1,41 von
  2,41 Tagen, Nachlegen −0,97 von −4,56; beobachtet, nicht kausal). → Die Modelle lassen die Option kaum andere Abläufe erzeugen.
- **Ziehungen ohne Endzustand**: (c) 47 %, (d) 39 %, OE 36 %, (c)-TF1 1 %; normale Abstände mit TF1 (Piloten) 15 %. Teacher
  Forcing 1 beendet die Fälle sauber, nimmt aber das Optionssignal (siehe TF1-Befund).
- **Diagnose an echten Entscheidungen**: Fehler der gezogenen Durchlaufzeit ≈ 10 Tage bei (c), (d), s40, 10k (≈ naive
  Vorhersage), Korrelation mit der echten Durchlaufzeit nur 0,02–0,11; Log-Abstände ((a), (b)) 21–23 Tage.
- **Online-Übersicht je Aufbau** steht jetzt vollständig in register.md / online.csv (7 Aufbauten A–G, 49 Policy-Varianten,
  inkl. ERM-Ziel und Eventkosten-Ziel der anderen Sitzung). Innerhalb jedes Aufbaus ist (c) bzw. D die beste PSP-Variante;
  OE liegt online überall darunter.
- Lücken im Register (nicht gemessen): Suffixgüte für (b) und 10k; Diagnose für OE, (e), TF1-Modelle; Zerlegung für D, (e),
  D-TF1, s40; Online für (d) 1 ms, (e) und TF1 nur 1 × 200; Simulator-Wahrheit/Gedächtnistests nur für (c), D, OE, OE-TF1, ZZ.

## 2026-11-17 03:05: ZZ Epoche 11 + Suffixgüte Ep. 9 / 11; ZZ-TF1 Epoche 1

- ZZ Ep. 11 (freier Lauf): Entscheidungsrichtung wie Ep. 9 (AIPW-Vorzeichen 74 / 96 / 82 / 78 %; Simulator richtig 80 / 92 / 72 / 15 /
  77 %), Lead-Gedächtnis 2,77 (echt 2,83), eingefügtes Angebot erstmals richtige Richtung (+0,29). Aber die Zeitskala bläht weiter
  auf: Effekte 3,5 / 8,7 / 3,8 / −7,6 / 2,8 (Wahrheit 2,8 / 2,4 / 2,1 / 0,4 / 1,3), SD der Durchlaufzeit 41 Tage, Rauschen 4,3,
  ungültige Übergänge 44 + 25 je 100. Kein Trend zur Besserung im freien Lauf.
- Suffixgüte ZZ Ep. 9 / 11: DLS 0,27 / 0,27 (Ep. 3 noch 0,34; (c) 0,25), Schritt 10 10 / 11 %, Restzeit-MAE 8,92 / 9,10 ((c) 8,13),
  Bias +3,6 / +4,2 Tage, erster Abstand 14,5 / 15,4 h ((c) 13,1) → mit dem freien Lauf verliert ZZ den Vorsprung bei den Abläufen und
  wird bei den Zeiten schlechter als (c).
- ZZ-TF1: Epoche 1 fertig 02:34 (~75 min je Epoche bei zwei Läufen auf der GPU → Ende ≈ 20 Uhr; ZZ Ende ≈ 7:15). Verluste Ep. 1
  identisch mit ZZ Ep. 1 (1,4038 / 9,4796 / 323,36) – erwartet (gleicher Seed, Ep. 1 hat in beiden TF 1) und bestätigt gleichen Aufbau.

## 2026-11-17 11:15: Lernrate? – kein Hinweis auf falsche Lernrate, aber eine Auffälligkeit bei ZZ / ZZ-TF1

- Alle Vollmodelle: AdamW, Lernrate 1e-4, Gradient-Clipping 1,0, ReduceLROnPlateau (Faktor 0,1, patience 15 → greift in 15 Epochen
  nie; die letzten Epochen laufen mit voller Lernrate). Trainingsverluste fallen glatt: (c)-TF1 −0,73 → −4,24, D-TF1 0,11 → −5,90,
  OE-TF1 0,28 → −5,08 (26 Ep.). Mit 1e-5 (alte 10k-Modelle) lernte das Netz viel langsamer (Validierung nach 100 Ep. noch fallend).
  ZZ-TF1 erreicht nach 6 Epochen die Suffixgüte von OE-TF1 nach 26 → 1e-4 lernt schnell genug.
- Auffällig: Trainingsverlust (attenuiert) von **ZZ-TF1 fällt nicht**: 1,40 / 0,86 / 1,33 / 1,59 / 1,64 / 1,59 / 1,43 / 1,44 (Ep. 1–8),
  bei (c)-TF1 im selben Zeitraum −0,73 → −3,79. Auch ZZ blieb in der TF-Phase bei 1,4–1,7 und fiel erst im freien Lauf. Also hängt es an
  Zählern und/oder Zeit je Event unter Teacher Forcing – möglich: Varianzköpfe je Event schwingen (Lernrate für die neuen Gewichte zu
  hoch) oder die Verlustzusammensetzung (GradNorm-Gewichte) ändert sich. Die Prüfmaße (Suffixgüte, Zeiten, Gültigkeit) sind trotzdem
  gut. Offen; Diagnose: Verlust je Ausgabe (Event, Fallzeit, Abstand; Mittel und Varianz) für ZZ-TF1 ep6 vs. (c)-TF1 auf echten Prefixen
  mit TF 1. Betrifft auch ZZU-TF1.
- **Diagnose 11:35 (`verlust_diagnose_20261117/verlust_je_ausgabe.py`, 300 Testfälle, Teacher Forcing 1, nächste 10 echte Events, rohe
  Verluste ohne GradNorm-Gewichte):** ZZ-TF1 ep6 lernt normal – Aktivität Kreuzentropie 0,355 / Treffer 87,6 % ((c)-TF1 0,339 / 87,7 %),
  Fallzeit attenuiert −2,28 (−2,30), Abstand attenuiert −2,16 (−2,08), MAE Abstand 0,53 Tage (0,53). Der stehende Wert im Log ist also ein
  Artefakt der Verlustzusammensetzung (GradNorm-Gewichte je Lauf verschieden; Logit-Varianz der Aktivität bei ZZ-TF1 höher, −6,6 statt −7,3),
  kein Lernproblem. Kein Neustart von ZZU-TF1 nötig; die Lernrate ist nicht das Problem.
- Nebenbefund (passt zur Deutung „Randverteilung je Position“): Bei echter Vorgeschichte sagen die frei trainierten Modelle das nächste Event
  nur zu 73 % richtig voraus ((c) 73,5 %, ZZ final 73,2 %), die TF1-Modelle zu 86–88 % (ZZ ep3 mit TF 0,73: 85 %) – im freien Lauf verlernt
  das Netz, die tatsächliche Vorgeschichte zu nutzen.
- Mögliche kleine Verbesserung unabhängig davon: Lernrate am Ende absenken (z. B. ×0,1 ab Epoche 12 oder Kosinus), da der Plateau-
  Scheduler in 15 Epochen nie greift.

## 2026-11-17 11:08: Frage „TF langsamer abfallen lassen?“ – Zwischenwerte von ZZ werden nachgemessen

- Überlegung: Der Versatz entsteht an jedem Schritt mit eigener Eingabe (Anteil 1 − TF); entscheidend ist der TF-Wert am Ende des
  Trainings, nicht die Geschwindigkeit. Endet der Plan bei 0, landet man wieder bei (c)/ZZ. Bisher monotoner Zielkonflikt: ZZ ep3 / ep7 /
  ep9 (TF 0,73 / 0,20 / 0) ungültig 7+5 / 23+15 / 42+24 je 100, Lead-Gedächtnis 0,51 / 1,49 / 3,70; Piloten mit fester Untergrenze
  0 / 0,5 / 0,8 / 1,0: Konzept-Vorzeichen 85 / 71 / 63 / 59 %, ohne Ende 40 / 40 / 34 / 24 %.
- Prüfreihe für die fehlenden ZZ-Zwischenstände ep4 / ep5 / ep6 (TF 0,60 / 0,47 / 0,33) gestartet (tmux psp_zz_ep456, ~35 min) – Frage:
  gibt es einen Wert mit wenig Ungültigem und schon brauchbarem Fernsignal? Dann wäre ein langsamer Plan mit Stopp dort ein Training.
- **Ergebnis 11:45 (ZZ ep3–ep7, TF 0,73 / 0,60 / 0,47 / 0,33 / 0,20): kein günstiger Zwischenwert.** Ungültig (zwischen Events) 7 / 10 / 13 /
  17 / 23 je 100, steigt gleichmäßig; das Entscheidungssignal ist in der Übergangsphase schlechter als an beiden Enden: Konzept 69 / 58 / 57 /
  59 / 55 % AIPW-Vorzeichen, gegen Simulator 78 / 60 / 70 / 50 / 52 %; Nachlegen 55 / 60 / 58 / 53 / 56 %; Leads 40 / 42 / 56 / 57 / 76 %;
  Lead-Gedächtnis 0,51 / 0,25 / 0,53 / 0,98 / 1,49; Nachfassen nach Extra-Angebot 0,24 / 0,18 / −0,16 / −0,29 / −1,18 (Simulator +1,92).
  Das Fernsignal kommt sprunghaft erst bei TF 0 (ep9: Konzept 82 %, Nachlegen 87 %, Gedächtnis 3,70, Nachfassen +2,37). Einschränkung: die
  Zwischenstände sind nicht bei festem TF ausgelernt; die Piloten mit fester Untergrenze zeigen aber denselben monotonen Zielkonflikt.
  → Langsamer Plan mit Stopp bei einem Zwischenwert nicht weiterverfolgen.

## 2026-11-17 10:20: Uhren umgesetzt und Training ZZU-TF1 gestartet

- Uhren (params `clocks`, Flag `--clocks`, nur mit `--counters` und stetigen Abständen): je Aktivität|Lifecycle-Token die Tage seit
  seinem letzten Auftreten, log(1 + Tage) / 4, 0 vor dem ersten Auftreten; aus den Abständen (Feature event_elapsed_time, Standardisierung
  aus dem Training), im Decoder je Schritt fortgeschrieben (Training: echte Abstände; Ziehen: gezogene). Code: `clock_days` und
  `clock_weight` im Encoder, Zustand (Zähler, Tage, aufgetreten) in `dropout_uncertainty_model.py` (`_state_of_prefix`, `_advance`,
  `_count_kwargs`: Zähler und Uhren als ein Vektor für den Decoder, count_size dort 2K), `psp_model.py` (`clocks()`, clock_stats aus dem
  StandardScaler), `train_psp_real.py --clocks`.
- Prüfungen: alte Modelle ziehen bitgleich (Referenz 24 / 24), ZZ Ep. 9 bitgleich (Schnelltest); Mechanik an einem Probemodell
  (300 Fälle, 1 Epoche, gelöscht): 10 / 10 OK (`zaehler_uhren_tf1_20261117/uhren_pruefen.py`).
- Training 10:19: `data/bpic17_psp_real_zaehler_uhren_tf1.sh`, TAG `real_alle_s60_normal_zaehler_uhren_tf1` = (c)-Einstellungen +
  Zähler + Uhren + Zeit je Event + Teacher Forcing 1; tmux psp_zzu / psp_zzu_begleiter (Prüfreihe nach Ep. 3 / 6 / 9 / 12 / final) /
  psp_zzu_sg (Suffixgüte); Register-Beschriftung „ZZU-TF1 <Stand>“. Parallel zu ZZ-TF1 auf der GPU.
- Erfolgskriterien zusätzlich zu ZZ-TF1: Abstand vor A_Cancelled ≈ 21 Tage (echt 20,7; ZZ-TF1 14,0), Restzeit storniert ≈ 28 Tage,
  Nachlegen und Leads deutlich über 50 %, Lead-Gedächtnis und Nachfassen nach Extra-Angebot in richtiger Größe.

## 2026-11-18 20:05: RCT-Basis Ep. 5 geprüft – Frist steckt in den Trainingsdaten, wird aber nicht gelernt; Fernpunkte Richtung besser, Größe weit zu klein

Prüfreihe „ZZ-TF1 (RCT) Ep. 5“ (Training auf 32.000 randomisierten Simulatorfällen, Prüfung auf echten Testprefixen bzw. Simulatorzuständen;
Vergleich ZZ-TF1 ep6 / final vom echten Log; Wahrheit = Simulator):
- **Storno-Frist:** in den RCT-Trainingsdaten selbst Median 30,7 d nach letztem O_Sent, 67 % in 29–32 d (echter Log 30,7 / 73 %). Das
  RCT-Modell zieht Median 11,2 d, 3,8 % im Fenster – wie alle Modelle vom echten Log. → Die Frist fehlt nicht wegen Confounding oder Daten,
  das Netz lernt sie aus vorhandenen Daten nicht (passt zur Zeitkopf-Sonde 16:50: Varianz schluckt den Fehler).
- Gegen Simulator (Effekt / richtig): Konzept +1,01 / 73 % (ep6 1,75 / 87 %, final 1,36 / 80 %; Wahrheit 2,79), nach V. +1,69 / 78 %
  (3,43 / 97 %; 2,29 / 77 %; 2,40), **Nachlegen 1. Besuch +0,38 / 60 %** (−0,27 / 43 %; 0,12 / 52 %; 2,11), später +1,84 / 77 % (0,42),
  **Leads +0,22 / 58 %** (−0,96 / 27 %; −0,03 / 52 %; 1,32). Richtung an den Fernpunkten besser als ZZ-TF1, an den Nahpunkten schlechter;
  die Größe der Fernwirkungen bleibt weit unter der Wahrheit (Nachlegen 18 %, Leads 17 %). 60 Zustände je Punkt → ±6 Prozentpunkte.
- AIPW-Vorzeichen am echten Log 68 / 80 / 56 / 56 % (ZZ-TF1 final 74 / 96 / 49 / 51) – am echten Log gemessen, für ein Simulatormodell nur
  eingeschränkt aussagekräftig (10 % unbekannte Mitarbeiter, s. u.).
- Eingefügtes Angebot +0,63 d Restzeit (richtiges Vorzeichen wie (c) +0,51; ZZ-TF1 −0,01); nach Extra-Angebot versendet 0,77 (Simulator 1,07),
  Nachfassen 0,43 (1,92); Lead-Gedächtnis 0,23. Gültig 0,38 + 0,31 je 100. Rauschen SE 1,88, Kopplung 0,21 (ZZ-TF1 1,85 / 0,16).
- → Zwischenfazit: unverzerrte Daten aus der Bewertungsumgebung helfen bei der Richtung an Nachlegen/Leads etwas, lösen aber das
  Hauptproblem (lange Wartezeiten, Fristen) nicht. Epoche 5 von 15, ZZ-TF1 bewegte sich zwischen ep6 und final noch stark.

## 2026-11-18 19:50: RCT-Lauf Zwischenstand – Basis Epoche 5/15; Prüfreihe auf Checkpoint Ep. 5 gestartet; Vokabular-Lücke

- Basis „ZZ-TF1 (RCT)“ (32.000 Simulatorfälle, 1,41 Mio. Events): Trainingsverlust (attenuiert) −1,46 / −3,11 / −3,28 / −3,52 / −3,73, Standard-
  Validierungsverlust 9,52 / 10,45 / 11,21 / 11,59 / 11,89 (Ep. 1–5) – steigt wie bei ZZ-TF1 auf dem echten Log (9,48 → 12,87), dort am 17.11.
  als Artefakt der Verlustzusammensetzung erkannt (Verlust je Ausgabe normal). ~1,9 h je Epoche mit zwei Trainings auf der GPU.
- Checkpoint Ep. 5 als `rct_tlearner_20261118/modelle/psp_zzrct_ep5.pkl` gebaut (Testfälle wie (c), echte Prefixe), Prüfreihe + Storno laufen
  (tmux psp_rct_ep5, Register-Label „ZZ-TF1 (RCT) Ep. 5“).
- **Vokabular-Lücke bei der Offline-Prüfung auf echten Prefixen:** der Simulator nutzt nur 106 der 149 Mitarbeiter; 10,2 % der Events in
  den echten Testfällen haben einen dem RCT-Modell unbekannten Mitarbeiter (2.440 von 6.301 Testfällen betroffen) → kodiert als 0 (Padding).
  Event-Typ fehlt nur W_Personal Loan collection|resume (7 Events, kein Testfall). Die Offline-Maße des RCT-Modells sind daher leicht
  verzerrt; online im Simulator kommen nur bekannte Mitarbeiter vor.

## 2026-11-26 10:10: Abschwächung der Aktivitäten kann strukturell nicht wirken – Mittel vom Log statt Log vom Mittel

- Gefunden beim Schreiben des Notebooks `miscellaneous/AI knowledge/Loss_Attentuation/Approach.ipynb` (Codeanalyse, kein Training).
- `losses.py` `loss_attenuation_cross_entropy` (T = 30) rechnet `1/T Σ_t CE(f + σ ε_t)`, also das **Mittel der Kreuzentropie** über
  verrauschte Logits. Kendall & Gal (2017) nehmen `−log(1/T Σ_t softmax(f + σ ε_t)_c)`, also den **Log der gemittelten Wahrscheinlichkeit**.
- Kreuzentropie ist konvex in den Logits → nach Jensen ist das Mittel über Rauschen nie kleiner als ohne Rauschen: σ kostet bei jedem
  Token, auch bei falsch vorhergesagten → keine Abschwächung möglich, optimal ist σ an der unteren Klemme.
- Monte Carlo (`ce_abschwaechung_20261126/pruefung.py` → `pruefung.txt`, 3 Klassen): falsch und sicher (Logits 3/0/0) Kendall 3,10 → 1,27
  bei σ 0 → 8 (Abschwächung), Code-Form 3,10 → 7,96 (steigt); richtig und sicher steigt in beiden; unsicher und falsch Kendall 1,29 → 1,14,
  Code-Form 1,29 → 7,05.
- Erklärt die Messung vom 24.11. 11:55 (Logit-Varianz am unteren Anschlag, logvar −6 / σ 0,05, Gradient mit = ohne Rauschen) und die rohen
  Werte −6,6 / −7,3 vom 17.11. (unter der Klemme: dort kein Gradient, der Ausgang driftet weiter). Für die Aktivitäten ist der Verlust
  damit praktisch die normale Kreuzentropie, das Logit-Rauschen beim Ziehen (σ 0,05) vernachlässigbar. Gilt für alle bisherigen PSP-Läufe.
- Die Zeit-Verluste (`loss_attenuation_mse`, Gauß-NLL mit s = log σ²) entsprechen Kendall & Gal und sind nicht betroffen.
- Möglicher Hebel (zulässig nach der Regel vom 24.11.: Ausgestaltung offen, Abschaffen verboten; braucht OK): Kendall-Form
  `−(logsumexp_t log_softmax(x̂_t)_c − log T)`. Erwartung offen: Dann lernt das Netz σ groß an schwer vorhersagbaren Schritten, die Ziehungen
  werden dort flacher (mehr Streuung der Events); ob das Entscheidungen hilft, ist unklar.

## 2026-11-29 11:10: Diagnose (Zusammenschau, keine neue Messung) – warum ein Netz die Optionswirkung nicht lernt und warum Aufteilen „hilft“

Nutzerfrage: ein Netz für Konformität und Durchlaufzeit; warum muss das Netz an den Wahlpunkten aufgeteilt werden; warum lernt es nicht.
- Kern: Die Information ist da (Gruppenmittel im v3-Log konzept < 11k +0,54, kein Confounding, 23.11. 23:00; der Forest lernt die Teilgruppen aus
  dem 1-fach-Log, 24.11. 10:30), das Netz lernt sie aber nicht, weil der Verlust je Schritt sie kaum belohnt: Fokus-Schritte 3 % der Token,
  möglicher Gewinn ≈ 1 % des Event-Verlusts (24.11. 11:55). Für den Forest ist derselbe Effekt ein großes Signal auf einer Zielgröße je Fall.
- Drei Mechanismen: (1) Abkürzung unter TF 1: das echte vorige Event sagt das nächste fast allein voraus, Option / Betrag werden nicht gebraucht
  und verblassen (Sonde AUC 0,93 → 0,51 bis Schritt 15, 23.11. 23:30; unter TF nie gelernt, 24.11. 01:40; auch die Simulator-Basis von Grund auf,
  24.11. 08:50). (2) Gradientenkonkurrenz in geteilten Gewichten: der Zeitverlust bestimmt die Richtung der Statik-Gewichte und zieht gegen den
  Übergang (Betragsspalte Zeit 1,38 gegen Fokus 0,19); sobald nur der Event-Verlust den Pfad trainiert, wird gelernt (sw0, 24.11. 14:30).
  (3) Zeitverlust mit gelernter Varianz: σ schluckt Mittelwertverschiebungen langer Wartezeiten (Frist 30 Tage in den Daten, gezogen Median 11 d,
  18.11.; Nachfassen bis Validierung 0,1–0,26 statt 1,92 d) → die Zeitseite trägt die Optionswirkung am wenigsten, daher trifft es die Durchlaufzeit
  härter als die Konformität.
- Aufteilen: Im einzelnen Netz ist die Option ein Token im Zustand und schrumpft (S-Learner-Verzerrung; plsv nachlegen 0,02 statt 2,11, 22.11.).
  Netze je Option legen die Option in die Parameter → das Gruppenmittel je (Punkt, Option) ist ohne Gedächtnis gelernt; mit Suffix-Verlust zusätzlich
  verdeckte Kalibrierung (26.11. 18:15). Preis: jedes Netz hat eigenen Zeitfehler (dlz_sw0: 1,4 d Versatz an nachlegen, 26.11. 08:40), der sich
  beim Vergleich nicht aufhebt → dieselbe Hülle taugt für die Konformität (Events), nicht für die Durchlaufzeit (Summen der Zeiten).
- Erwartung v3zsw0 (läuft): kann konzept auf der Event-Seite verbessern (Mechanismus 2), Durchlaufzeit nicht (Zeitseite unberührt), weiter Effekte weit
  hinten nur teilweise (Mechanismus 1; sw0 W_Validate ≥ 11k 0,34 statt 0,71).
- Vorschlag (braucht OK): Option (letztes Prefix-Event am Wahlpunkt) und Statik als Bedingung in jedem Schritt beider Decoder, je Decoder nur über
  den eigenen Verlust trainiert (sw0-Prinzip, auch für die Option) – Gegenstück zum Aufteilen in einem Netz (TARNet-Idee, Shalit et al. 2017);
  Unterschied zu decoder_context (11.11., ohne Gewinn): dort Encoder-Zustand statt Option und gemeinsamer GradNorm-Verlust. Checkpoints nach dem
  Prüfstand statt nach der letzten Epoche wählen.

## 2026-12-16: Personaleinsatz mit A_/O_-Aktionen außerhalb der W_-Sessions – fast umsonst gedeckt, PSP wieder etwas schlechter als der Durchschnitt

- Wunsch des Nutzers: Für menschliche A_/O_-Aktionen außerhalb der W_-Sessions (35.921 im Log; Angebot annehmen 13.516, Antrag annehmen 10.985, Angebot erstellen und
  senden 6.099, Ablehnen 1.969, Stornieren 2.016, Rücklauf erfassen 1.336) sollen Berechtigte anwesend sein; Zeitpunkte bleiben, keine Dauer, keine Kapazität.
  `plan_staff_week.py`: weiche Bedingung je Art und Stunde (Strafe 100 je erwarteter Aktion), Nachspiel: sofort bedient, wenn ein berechtigter Eingeplanter im Block ist.
  PSP-Aktionen aus 300 gezogenen Suffixen (gewichtet mit Personenanteil; die Läufe bis 15.12. hatten 100, nicht 300 Suffixe). Ergebnis `einsatzplan_aktionen/`.
- Aktionen sofort bedient (rho 0,5 / 0,75 / 1,0): perfekt 98,7 / 98,7 / 98,7 %, üblich 97,9 / 98,6 / 98,4 %, PSP 96,1 / 97,7 / 98,0 %; Ist 99,9 %.
  PSP − üblich −1,8 (−3,1 bis −0,5) / −0,9 (−1,6 bis −0,2) / −0,4 (n. s.) Punkte; echtes Wissen bringt höchstens +0,8 Punkte.
- Schichtstunden: perfekt 832 / 557 / 437, üblich 821 / 547 / 424, PSP 844 / 565 / 443 (Kosten der Aktionen gegen Lauf ohne: +7 bis +26 h je Woche).
  W_ innerhalb 1 h: PSP 98,0 / 95,5 / 67,6 %, üblich 98,9 / 96,8 / 75,1 %, perfekt 99,0 / 99,5 / 98,9 %.
- Grund: Die für W_ ohnehin Anwesenden sind meist auch für die Aktionen berechtigt. PSP erwartet 753 statt 694 Aktionen je Woche (Stornieren 73 statt 39) und verteilt
  sie auf 57 % der Art-Stunden (echt 20 %); je Art und Stunde liegen PSP und üblich beide 84 % daneben.
- Fallstrick (behoben): O_Accepted > A_Pending stehen im Log in derselben Sekunde wie das ate_abort eines pausierten W_-Schritts. Zählt jedes W_-Event als
  Sessiongrenze, findet das PSP fast keine Annahmen (0,1 statt 140 je Woche); nur echtes Öffnen/Schließen zählen.
- Lücke zur Schranke jetzt bei allen Verfahren 4–10 % im Mittel → Stundenunterschiede um ±20 h liegen im Rauschen des Lösers.
- Durchlaufzeit (17.12., nur Überschlag, nicht gemessen): Wartezeit je Aufgabe × 8,1 W_-Sessions je Fall + Aktionswartezeit × 1,1 Aktionen je Fall, unter der Annahme, dass jede Wartezeit den Fall um genau so viel verlängert. rho 0,5 / 0,75: alle Verfahren unter +0,1 d (Mittel 21,9 d); rho 1,0: perfekt +0,05 d, üblich +0,59 d, PSP +0,74 d (+3,4 %). Das Nachspiel schiebt Verzögerungen nicht an spätere Schritte weiter und lässt nichts früher als in echt beginnen → Planung kann die Durchlaufzeit hier nur verlängern, nie verkürzen.
- Durchlaufzeit im Simulator (Endstand 19.12., geschlossene Schleife, 2 Seeds, `policies/multi-instance/simulate_staff_week.py`): ohne Planung 23,06 d / 3,97 h Warten je Fall; DLZ-Änderung rho 0,75 perfekt −0,15, üblich −0,21, PSP −0,34 d; rho 1,0 −0,13 / −0,02 / −0,15 d (Warten +2,5 bis +3,7 h). Kontrollen (alle echten Schichten 988 h/Woche; eine Stunde Störung) +0,06 / +0,02 d → der kleine Rückgang ist ein Effekt der ausgedünnten Besetzung bei jedem Verfahren, kein Zufall (Korrektur zum 17.12.). Ursache: Warten auf Mitarbeiter +0,02 bis +0,13 d, aber Liegezeit ohne offene Session −0,34 bis −0,47 d (vor allem bis A_Cancelled); sieht das Verlaufsmodell eine vom Plan unabhängige Ersatzperson, verschwindet der Rückgang (−0,05 / −0,03 / +0,09 d, n.s.) → gelernter Personeneffekt des Simulators, nicht die Planung (`decompose_staff_sim.py`). Stunden 541–563 (0,75) bzw. 417–437 (1,0) statt 988. PSP − üblich: DLZ −0,13 d (−0,24 bis −0,02), aber auch −0,11 d gegen perfekt, also keine Folge besserer Vorhersage; +21 h/Woche. Details `policies/multi-instance/results/bericht.md`.

## 2026-12-16: Echte Wartezeiten im Log (schedule → start der W_-Schritte) – nur bei Complete application und Handle leads sichtbar

- Complete application: 51 % innerhalb 1 h begonnen, Median 0,23 h, Mittel 14,9 h, P90 44 h (29.669 Paare). Handle leads: 49 %, Median 1,05 h, P90 16,9 h.
- Validate, Call incomplete, Call after offers, Shortened completion: schedule und start fast gleichzeitig (100 % innerhalb 1 h) – der Log zeigt nicht, wann die Arbeit
  wirklich bereitlag. Alle 127.210 Paare: 87 % innerhalb 1 h, Mittel 3,7 h.
- Folge für `plan_staff_week.py`: Das Nachspiel nimmt den echten Start als frühesten Beginn; „Ist 99,9 % innerhalb 1 h“ gilt also per Bau. Alle Wartezeiten dort
  sind zusätzliche Wartezeiten gegenüber dem echten Ablauf, keine Gesamtwartezeiten.

## 2026-12-15: Personaleinsatz der nächsten Woche aus dem PSP – nicht besser als der Durchschnitt der 4 Vorwochen (echtes Log)

- `policies/multi-instance/plan_staff_week.py` (Vorgabe des Nutzers): Kalender-PSP ep1 sagt Arbeit je W_-Schritt und Stunde voraus (gezogene Sessions × gezogene Dauer / Suffixe,
  nur offene Fälle; neue Fälle aus dem Mittel der 4 Vorwochen). Ganzzahliges Programm (HiGHS) setzt nur Berechtigte (≥ 30 Sessions je Schritt) mit ihren eigenen Schichten
  des Monats ein (so oft wie wirklich gearbeitet), wenigste Stunden, jede Arbeit spätestens in der nächsten Stunde begonnen; Nachspiel mit den echten Aufgaben. 46 Wochen.
- Ergebnis (Schichtstunden je Woche / innerhalb 1 h begonnen): rho 1,0 perfekte Voraussicht 411 / 98,8 %, üblich 405 / 67,3 %, PSP 426 / 65,4 %; rho 0,75 543 / 99,6, 537 / 96,4,
  557 / 95,0; rho 0,5 814 / 99,1, 804 / 98,9, 837 / 98,1. Ist (echte Schichten) 991 / 99,9 %. PSP − üblich gepaart: +19 bis +33 h je Woche, −0,8 bis −1,9 Punkte.
- Wissen um den echten Bedarf wäre viel wert (rho 1,0: +31 Punkte, 95 % +23 bis +40, bei gleichen Stunden); das PSP fängt davon nichts ein.
- Grund: Bedarf der offenen Fälle je Schritt und Tag PSP 38 % daneben, üblich 33 % (je Stunde 68 gegen 59 %); PSP verteilt Arbeit auf 46 % der Schritt-Stunden (wirklich 18 %).
  Gezogene Dauern seltener Schritte falsch (Personal Loan collection 67 statt 0,6 min). Wochenmenge stimmt (Testfälle 54 statt 52 h).
- Grenzen: rho (nutzbarer Anteil der Schicht) angenommen; nur W_-Arbeit; Löser bei PSP weniger nah am Optimum (Lücke im Mittel 5–12 % statt 1–4 %), in sauber gelösten Wochen
  gleiches Bild. Erster Lauf hatte einen Planer-Fehler (schlechterer Plan behalten), `results/einsatzplan_v1_fehler/`.

## 2026-12-15: Echte Schichten (Vormittag 7–13, Nachmittag 13–17, Abend 17–21:30) – Kalender-PSP trifft Tag, nicht Tageszeit (echtes Log)

- `policies/multi-instance/check_real_shifts.py`, 28 Felder je Woche, gleiche Ziehungen wie am 14.12. Alle W_-Schritte, richtiges Feld: PSP bisher 5 %, Kalender ep1 38 %, Boosting 41 %
  (ep1 −2,5 Punkte, 95 % −3,4 bis −1,7), übliches Profil 27 %. Richtiger Tag 30 → 60 % (Boosting 57 %).
- Starts in Feldern ohne Schicht (Nacht, Sonntag): bisher 47 % aller Starts, neu 1,4 % (wirklich 0,4 %).
- Tageszeit (Vormittag/Nachmittag/Abend) beim ersten Start: neu 60 %, „immer Vormittag“ 63 %. Der Gewinn kommt also aus dem Tag, nicht aus der Uhrzeit. Abende leicht überschätzt (14 statt 11 %).
- Menge je Feld 34 % daneben = übliches Profil 33 % (Zufall 12 %).

## 2026-12-14: PSP mit Kalender-Zeit trainiert (3 Epochen auf ZZ-TF1 ep25) – Termine und Restzeit deutlich besser (echtes Log)

- Modell `psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1_kalender.pkl`, Code `estimators/kalender_zeit.py`, Schalter `--calendar-time`. Nur der Zeit-Decoder lernt (Uhrzeit + Wochentag als Eingabe, Verteilung Tag → Stunde); Events sind Zug für Zug die von ZZ-TF1 ep25.
- W_-Starts der Woche ab Sonntag: geschlossene Stunden 52 → 3 % (wirklich 0,5), richtiger Tag 34 → 51 %, richtige 4-h-Schicht 8 → 28 %, Fehler 2,95 → 2,79 Tage (−0,16, 95 % −0,19 bis −0,14).
- Restzeit: Fehler 8,22 → 6,95–7,00 Tage (zweite, andere Stichprobe; erste 8,20 → 6,87), Rangkorrelation 0,35 → 0,50. Vergleich: Tabelle aus letztem Event × Wartezeit 7,18, Boosting 6,80. Das bisherige PSP lag also hinter der Tabelle.
- Nicht besser: Menge je Schicht 38 % daneben (übliche Verteilung 35 %); P10–P90 enthält nur 75 % (bisher 80). Epochen 2 und 3 ohne Gewinn.
- Offen: Wirkung auf die Entscheidungen (offline/online) ungeprüft; Ziehen mit Zufallszahlen je Ereignis (keyed_noise) für dieses Modell nicht eingebaut. Aus besseren Terminen folgt kein Online-Gewinn.

## 2026-12-14: Uhrzeit/Wochentag im Decoder – lohnt nur zusammen mit einer anderen Abstandsverteilung (Abschätzung ohne Training, echtes Log)

- Einfaches Ziehmodell aus den Log-Übergängen, gleiche 46 Sonntage. Ohne Uhrzeit und normalverteilt verhält es sich wie ZZ-TF1 ep25 (Starts in geschlossenen Stunden 53 gegen 52 %, richtige Schicht 8/8 %).
- Nur Uhrzeit dazu: richtige Schicht 10 %, geschlossen 49 % → fast nichts. Uhrzeit und echte (mehrgipflige) Abstände: 26 %, 3,5 %, richtiger Tag 31 → 48 %, Menge je Schicht 110 → 37 % daneben, Fehler 3,63 → 3,01 Tage.
- Nicht besser: ob und wie oft ein Schritt in der Woche kommt. Obergrenze ist etwa das Boosting (26–39 % richtige Schicht, 2,70 Tage).
- Folge: Nur die Uhrzeit als Eingabe nachzurüsten lohnt kein Training. Zeitklassen ohne Uhrzeit (November) halfen ebenfalls nicht; die Kombination ist am PSP noch nie trainiert worden. Wirkung auf Entscheidungen ungetestet.
- Quelle: `policies/multi-instance/check_clock_input.py`, `results/uhrzeit/vergleich.csv`.

## 2026-12-14: Menge der W_-Starts je 4-Stunden-Schicht – PSP roh unbrauchbar, mit üblicher Verteilung wie der Durchschnitt (ZZ-TF1 ep25, echtes Log)

- Abweichung je Schicht, alle W_: PSP roh 114 %, PSP-Wochenmenge × übliche Verteilung 34 %, nur üblich 35 %, reiner Zufall 14 %. Ursache: Starts gleichmäßig über 24 Stunden
  (9–13 Uhr 120 statt 310 je Woche, 34 % zwischen 21 und 5 Uhr).
- Wochensumme je Schritt ist die Stärke: Call after offers 16 % Abweichung (nur üblich 23 %), Complete 22 % (31 %); je Schicht bleibt davon kaum etwas (76 gegen 79 %, 73 gegen 76 %).
- Quelle: `policies/multi-instance/check_shift_totals.py`, `results/woche/schicht_mengen.csv`.

## 2026-12-14: Zeitklassen-Modelle vom November treffen die W_-Starttermine nicht besser als ZZ-TF1

- policies/multi-instance/check_time_models.py, results/zeitmodelle: (d) klassen, D-TF1, OE token, OE-TF1 ep26 gegen ZZ-TF1 ep25, 46 Sonntage, Testfälle, 20.725 Beginne in 28 Tagen.
- Fehler des nächsten Beginns: ZZ-TF1 2,97 d, OE-TF1 2,92 (−0,04 ± 0,01), OE 3,21, (d) 3,24, D-TF1 3,25; Tabelle 2,83, Boosting 2,70. Richtiger Tag 25 / 23 / 18 / 18 / 21 %; 29, 32.
- Starts in geschlossenen Stunden bei allen 51–52 % (tatsächlich 0,5 %): Ohne Uhrzeit und Wochentag im Decoder hilft die Form der Zeitverteilung nicht.
- Fehler behoben: check_month_forecast.py setzte WEEK beim Import auf 30 Tage; betroffen war nur ein Teil von check_certainty.py (korrigiert).

## 2026-12-14: Am Monatsanfang die Woche des nächsten W_-Starts nennen: PSP 71 %, aber „immer Woche 1“ schafft 69 %

- policies/multi-instance/check_month_week.py, results/monat/welche_woche*.csv (ZZ-TF1 ep25, Testfälle, vier Wochen ab Sonntag vor Monatsanfang, 10 Monate).
- Richtige Woche PSP / immer Woche 1 / Boosting: alle 71 / 69 / 73 %; Call incomplete 57 / 53 / 62, Validate 67 / 64 / 68, Call after offers 93 / 94 / 93, Complete 95 / 95 / 95.
- Beginnt der Schritt erst in Woche 2–4: nur 16 % richtig (Boosting 22 %). Sicher festgelegt (≥ 80 % der Suffixe) wird fast nur Woche 1 (4.780-mal, 91 % stimmen).

## 2026-12-14: Die Unsicherheit des PSP ist bei den Startzeiten brauchbar: enge Spanne = kleiner Fehler (aber Boosting gleich gut oder besser)

- policies/multi-instance/check_certainty.py, results/sicherheit (ZZ-TF1 ep25, echte Sonntage, Testfälle, 21.096 Beginne in 28 Tagen).
- P10–P90-Spanne < 2 / 2–4 / 4–8 / > 8 Tage: Fehler 0,4 / 0,9 / 2,1 / 4,3 d, richtiger Tag 75 / 55 / 23 / 7 %; Anteil 13 / 14 / 14 / 59 %. Rangkorrelation 0,63.
- Sicher vor allem Complete application (63 % der Beginne eng) und Call after offers (34 %), kaum Call incomplete (4 %) und Validate (1 %).
- Mindestens 80 % der Suffixe und Spanne < 2 d: 92 % kommen in der Woche, 70 % am genannten Tag, aber nur 14 % aller eintretenden Schritte (16:40 korrigiert, vorher 10 %).
- Boosting bei enger Spanne 0,37 statt 0,43 d, Tag 78 statt 75 %; einzig Call incomplete eng: PSP 69 statt 59 % (n 231, einer von 16 Vergleichen).

## 2026-12-14: Kopplung der Fälle an den Wahlpunkten (echtes Log) – kaum über Mitarbeiterzeit, nur über ein gemeinsames Budget

- policies/multi-instance/check_coupling.py, results/kopplung: 378 Entscheidungen in 200 Fällen je Arbeitstag; in derselben Minute meist nur 1 Fall, je Stunde 21.
- Mitarbeiterzeit bis Fallende je Option 0,48–0,74 h, Unterschied zwischen den Optionen höchstens 0,15 h (Beobachtung).
- Nutzer: Preisregel (Eintrag darunter) ist mit festem Preis eine Einzelfallregel, er will mehrere Fälle gleichzeitig optimieren → gemeinsame Rechnung über alle offenen Fälle.

## 2026-12-14: Vorschlag Optimierung über alle Fälle: gemeinsamer Preis je Abweichung statt Grenze je Entscheidung – offline in v5 besser

- policies/multi-instance/check_shared_budget.py, results/budget; 7.844 Audit-Entscheidungen aus cv4v5_q3 (11 Optionsnetze, erste Besuche), Wahrheit = RCT-Gruppenmittel.
- Bei gleich vielen Abweichungen wie die Bank, Zeit je Entscheidung: Kontrast-Grenze −0,34 d, gemeinsamer Preis (min T + λ·D) −0,46, dazu unsichere Unterschiede
  gedämpft (Schrumpfung mit Maskenstreuung) −0,58; feste Option je Punkt aus der Wahrheit −0,68; Orakel −0,92.
- Nur offline, keine Pfadabhängigkeit. Online-Lauf vorgeschlagen, Freigabe offen. Im normalen BPIC17 kaum Unterschiede zwischen Fällen → dort wenig zu erwarten.

## 2026-12-14: Nachtrainieren wie Run_Echt_15_RCT0_Rev4 (olsv, 8 Netze) verbessert die Zeiten NICHT – Uhrzeit und Einzelfall unverändert

- Nutzerfrage, ob solches Nachtrainieren dem PSP bei den Zeiten hilft. policies/multi-instance/check_retrained_nets.py, results/nachtrainiert: olsv-Netze
  (ohne keyed_noise) gegen ZZ-TF1 ep15 am Options-Event, 6.191 Besuche von Testfällen, 100 Suffixe, kein Training.
- Beginne in Stunden, in denen niemand beginnt (54 % der Woche): 50 % vorher und nachher, tatsächlich 0,65 %.
- Nächster W_-Beginn (> 12 h nach dem Options-Event): Fehler 1,29 → 1,30 d (fester Wert je Option 1,16), höchstens 4 h daneben 10 → 8 % (30 %).
- Restzeit: Mittel 20,2 → 21,6 d (tatsächlich 21,8), Fehler je Fall 10,6 d unverändert. Der Suffix-Verlust korrigiert nur das Gruppenmittel.

## 2026-12-14: Zeiten des PSP: Tage brauchbar, Uhrzeit nicht (nächster Beginn je W_-Schritt, ZZ-TF1 ep25, echtes Log)

multi-instance/check_start_error.py, results/nutzen/startfehler.csv; 21.096 Beginne in 28 Tagen. Mittlerer Fehler PSP / Tabelle / üblich: alle 3,0 / 2,9 / 3,5 Tage,
Call after offers 1,1 / 1,0 / 1,2, Complete 0,9 / 0,8 / 0,9, Call incomplete 3,8 / 3,7 / 4,6, Validate 3,8 / 3,6 / 4,2. Höchstens 4 h daneben 9 / 19 / 11 %.
P10–P90 trifft 81 % (Soll 80), Breite im Median 9,9 Tage. 59 % der PSP-Mediane zwischen 7 und 21 Uhr, im Log ~100 %.

## 2026-12-14: Beispielwoche 12.–18.9.2016, alle 2.325 offenen Fälle, Starts je Schritt und 4-Stunden-Schicht (ZZ-TF1 ep25)

multi-instance/show_one_week.py, results/woche_2016-09-11. Wochensumme tatsächlich / PSP: Validate 1.238 / 1.765, Call incomplete 1.562 / 1.603, Call after offers 779 / 755,
Complete 178 / 209; je Schicht 115 % Abweichung (PSP flach über Tag und Nacht). Dazu 1.826 Starts aus neuen Anträgen (32 %).

## 2026-12-14: Kein Vorteil des PSP beim Wann der W_-Schritte, in keinem Zeitraster (ZZ-TF1 ep25, echtes Log)

multi-instance/check_psp_value.py, results/nutzen; 46 Sonntage, 28 Tage voraus, Raster 1/2/4/7 h, Tag, Woche, 4 Wochen; gegen üblichen Durchschnitt, Nachschlagetabelle
(letztes Event × Wartezeit) und Boosting, alles aus Trainingsfällen.
- Summen: gegen Tabelle/Boosting nirgends gesichert besser, oft schlechter (Call incomplete, Call after offers, Handle leads). Gegen den bloßen Durchschnitt besser bei
  Handle leads, Complete (Woche), Call after offers (4 Wochen: 13 gegen 23 %).
- Je Fall: klar besser als die Tabelle nur bei Call after offers (AUC 0,97 gegen 0,92), Boosting 0,98. Zusatzwissen des PSP zum Boosting ≈ 0 (Complete, Tag: 0,8 % weniger Verlust).
- Korrektur: Boosting in den Einträgen vom 14.12. darunter ohne das Merkmal Monat neu gerechnet (kannte sonst den Andrang derselben Wochen): Schicht 51/48/29/27 → 39/34/27/26 %.

## 2026-12-14: Alle Suffixe aller Fälle in 2-Stunden-Slots gezählt (Vorschlag des Nutzers; ZZ-TF1 ep25, echtes Log)

multi-instance/check_slot_totals.py, results/woche/slots*.csv. Wochensumme stimmt (716 gegen 694), die Verteilung auf die Slots nicht.
- Abweichung je Slot, alle W_-Schritte: PSP gezählt 120 %, PSP-Menge mit üblicher Slot-Verteilung 40 %, nur üblicher Durchschnitt 40 %, reiner Zufall 19 %.
- P10–P90 aus 100 möglichen Wochen (Suffix i aller Fälle) enthält den echten Wert in Arbeitsslots nur zu 31 % statt 80. Ursache wie oben: PSP-Zeiten ohne Kalender.

## 2026-12-14: 7-Tage-Voraussage je einzelner Belegung (start/resume, alle W_-Schritte; ZZ-TF1 ep25, echtes Log)

multi-instance/check_week_bindings.py, results/woche/belegungen.csv. Alle zusammen: 31.921 Belegungen, 17.409 vorausgesagt, davon kommen 66 %, gefunden 36 %.
- Davon kommt / gefunden: Validate 52 / 23, Call incomplete 58 / 23, Call after offers 85 / 80, Complete 75 / 58, Handle leads 95 / 84, Fraud 77 / 26 %.
- Voraussagen ≥ 50 %: 66 % kommen in 7 Tagen, 9 % später, 25 % nie; PSP selbst sagt im Mittel 68 % (kalibriert). Ab 80 %: 91 % kommen, aber nur 14 % gefunden.
- Wochensumme 716 gegen 694 (+3 %), mittlere Abweichung 14 % = üblicher Durchschnitt je offenem Fall (14 %). 30 % aller Belegungen der Woche kommen aus neuen Anträgen.

## 2026-12-14: A_- und O_-Schritte – 36.025 menschliche Aktionen außerhalb jedes W_-Schritts (Frage des Nutzers)

multi-instance/check_other_steps.py, echtes Log. A_/O_-Events: 64 % während eines W_-Schritts derselben Person (±1 min), 17 % System, 19 % Mensch ohne W_-Schritt.
- Die 19 % sind 36.025 Aktionen (neben 254.370 W_-Sessions): O_Accepted > A_Pending 13.816 (40 Personen, nur 25 % mit W_-Schritt im Fall), A_Accepted 11.008 (97 %),
  weiteres Angebot 6.174, A_Denied 1.994, A_Cancelled 1.777. Keine Dauer im Log.
- Der Simulator teilt dafür niemanden zu (letzte Person des Falls, keine Belegung); Auslastung und Planung enthalten sie nicht.
- Keine feste Person je Fall: gleiche Person setzt denselben W_-Schritt fort in 16 % (echt) / 18 % (Simulator), macht den nächsten anderen W_-Schritt in 40 / 41 %.

## 2026-12-14: Voraussage der W_-Schritte für 30 Tage statt einer Woche (ZZ-TF1 ep25, echtes Log)

multi-instance/check_month_forecast.py, results/monat; dieselben 46 Sonntage und Testfälle, vorausgesagt = ≥ 50 von 100 Suffixen.
- Davon kommt in 7 → 30 Tagen: Call after offers 90 → 93 %, Complete 76 → 78 %, Validate 52 → 63 %, Call incomplete 59 → 53 % (mehr Voraussagen: 2.777 → 7.137).
  Gefunden in 30 Tagen 93 / 97 / 89 / 55 %. Boosting: 93 / 81 / 67 / 63 % bei 95 / 93 / 82 / 43 % gefunden.
- Grundhäufigkeit Validate 51 %, Call incomplete 39 % → dort wenig Trennschärfe (AUC 0,73 / 0,70). Das Problem ist das Ob, nicht nur das Wann.
- Monatssumme der offenen Fälle: PSP 3–13 % zu hoch. Neue Anträge: 94 % der Starts von Complete, 86 % Call after offers, 51 % Validate, 47 % Call incomplete.

## 2026-12-14: Fensterbreite, damit 90 % der für die Woche vorausgesagten W_-Schritte eintreffen (ZZ-TF1 ep25, echtes Log)

multi-instance/check_window_width.py, results/woche/fenster*.csv; vorausgesagt = ≥ 50 von 100 Suffixen (Call after offers / Complete / Call incomplete / Validate).
- Schritt kommt überhaupt in der Woche: 90 / 76 / 59 / 52 % → 90 % aller Voraussagen sind auch mit der ganzen Woche als Fenster nicht erreichbar.
- Nur wenn er kommt: 1,7 / 1,7 / 3,5 / 3,5 Tage für 90 %; 8 h treffen 46 / 55 / 35 / 32 %. Gegenprobe über Wochenhälften 86–96 %.
- Festes Fenster für alle Fälle 2,2 / 1,5 / 3,3 / 3,5 Tage, Boosting 1,3 / 1,3 / 3,3 / 3,3 → PSP verkürzt nur bei Call after offers.

## 2026-12-14: PSP-Starts außerhalb der Arbeitszeit in die nächste Schicht verschieben (Vorschlag des Nutzers) – hilft nicht

multi-instance/check_shift_move.py, results/woche/verschoben.csv; dieselben Ziehungen. Wahrscheinlichste Schicht stimmt (Call after offers / Complete / Call incomplete / Validate):
- roh 10 / 9 / 8 / 7 %, verschoben 4 / 6 / 4 / 7 %, Profil allein 20 / 36 / 16 / 19 %. Grund: die Nacht landet in 5–9 Uhr, dort beginnt kaum jemand.
- Auch seltene Schichten gesperrt 17 / 17 / 19 / 19 %. Tag vom PSP × Profil 26 / 34 / 17 / 18 %: nur Call after offers klar besser als das Profil (+5,9 [4,5; 7,3]).
- Tag allein: Call after offers PSP 72 % gegen Profil 51 %, sonst kein klarer Vorteil. Boosting 39 / 34 / 27 / 26 %.

## 2026-12-14: Wochenvorhersage der W_-Schritte je Fall und 4-Stunden-Schicht (ZZ-TF1 ep25, echtes Log, Testfälle)

multi-instance/check_week_forecast.py, results/woche; 46 Sonntage, 17.971 Fallwochen, Vorhersage Mo–So für am Sonntag offene Fälle.
- Ob der Schritt vorkommt (AUC PSP / Boosting): Call after offers 0,97 / 0,98, Complete 0,98 / 1,00, Call incomplete 0,76 / 0,80, Validate 0,73 / 0,77.
- Welche Schicht (wahrscheinlichste von 42 stimmt; PSP / übliches Profil / Boosting): Validate 7 / 19 / 26 %, Call incomplete 8 / 16 / 27, Call after offers
  10 / 20 / 39, Complete 9 / 36 / 34; zufällig 3–5 %. Nie eine Schicht ≥ 50 % bei vollen 100 Suffixen.
- Ursache: PSP-Starts sind über 24 h und 7 Tage fast gleich verteilt, 41 % nachts (21–5) oder sonntags, im Log 0,3 %. Die Abstände kennen keinen Kalender.
- PSP-Woche × übliches Schichtprofil ist je Schicht nicht besser als das Profil allein; 78 % der Starts von Complete und 49 % von Call after offers kommen aus neuen Anträgen.

## 2026-12-14: Breite des Startfensters für 90 % Trefferquote (ZZ-TF1 ep25, Simulator, Aufgaben ≥ 70 %)

multi-instance/check_interval.py, results/intervall.csv; nur eingetretene Aufgaben, Median der Breite in Tagen.
- P5–P95 aus 100 Suffixen trifft nur 82 % statt 90 (Validate 80, Call incomplete 68, Call after offers 86, Complete 88) → PSP-Intervalle zu eng.
- Nötig für 90 %: Validate 15,9, Call incomplete 7,2, Call after offers 3,1, Complete 1,8 Tage. Einseitig ab jetzt: 90 % beginnen in 13,9 / 6,9 / 4,1 / 1,3 Tagen.

## 2026-12-14: Mitarbeiter sind verschieden schnell; Vorausplanung bringt trotzdem nichts gegenüber einer Sofortregel

multi-instance/check_employee_speed.py + check_speed_planning.py, results/tempo, Bericht results/bericht.md. Echtes Log und Nachspiel der Simulationen aus knappheit.
- Echte Unterschiede je Tätigkeit (Zufall und Fallmerkmale herausgerechnet): SD 26–57 % des Mittels, Zeithälften r 0,68–0,87, Simulator gegen echt r 0,67–0,91.
- Sofortregel Stundensatz × Tempo gegen „billigster Freier“ (Tempo aus Hälfte 1, Abrechnung Hälfte 2): −20,5 / −20,3 / −8,2 / −3,6 % bei 100/75/50/40 % Personal.
- Planung bei jeder Aufgabe neu, Aufgaben der nächsten 30 min bekannt, gegen die Sofortregel: mittlere Dauer +2,0…+3,5 % teurer, Median-Dauer +0,1…+1,9 %,
  exakte Dauer −5,3 % (Kontrolle, Code stimmt); Optimum mit ganzer Zukunft −6…−8 %. Gewinn steckt nur in der exakten Dauer der Einzelaufgabe.
- PSP-Startfenster P10–P90 im Median 133 h (Validate 280 h), ≤ 24 h nur 4 %, ≤ 4 h 0,1 %; tatsächlicher Start in 73 % im Fenster (Soll 80).
- Auslastung Simulator 34–35 % (echt 38 %), 89 % der Anfragen sofort bedient. Dienstplan = erstes bis letztes Event je Tag, kaum feste Schichten (häufigster Dienst 19 % der Tage).
Folge: Stufe 2 (globale Planung mit PSP) nicht empfohlen; Hebel ist das Tempo je Mitarbeiter. Noch nicht im laufenden Simulator getestet.

## 2026-12-14: Ab welcher Größe ist die Hüllen-Regel lösbar? (Frage des Nutzers)

multi-instance/check_size.py (n aktive Fälle zufällig aus 30 gespeicherten Plänen, je 3 Ziehungen). Nach Spezifikation schon bei 10 Fällen nur 9 % lösbar
(am P10-Start oft niemand im Dienst). Ohne diese Sessions, alle Mitarbeiter: 30 Fälle 100 %, 40: 87 %, 60: 74 %, 120: 14 %, 200: 0 %; halb so viele
Mitarbeiter: 10 Fälle 92 %, 20: 88 %, 40: 53 %. Tatsächlich ~1.600 aktiv; bei 30 Fällen Auslastung ~0,6 % → lösbar nur ohne Optimierungsbedarf.
Nicht die Fallzahl, sondern Hülle (140 h) statt Arbeitszeit (Minuten) ist das Problem. Rechenzeit des BILP bei voller Größe nur 1–5 s.

## 2026-12-12: Ressourcenoptimierung mit weniger Mitarbeitern – Knappheit vergrößert den Spielraum nicht (Vorschlag des Nutzers)

prescriptive/policies/multi-instance/check_scarcity.py, results/knappheit (16 Simulationen: 100/75/50/40 % Personal × Bank / billigster Freier × Seeds 0, 1;
Ankünfte wie im Log, Simulator-Dateien unverändert, künstliche Sätze, ohne PSP).
- Auslastung 33 / 45 / 67 / 79 %. Perfekte Voraussicht bei gleichen Startzeiten gegen „billigster Freier“: −4,1 / −4,6 / −2,8 / −2,9 % Kosten;
  nicht erreichbare Tagesschranke 8,3 / 8,9 / 4,9 / 3,9 %.
- „billigster Freier“ gegen Bank je Arbeitsstunde: −16 / −13 / −5 / −3,5 %. Bei Knappheit arbeiten alle, die Wahl verschwindet.
- Mittleres Warten 0,41 / 0,43 / 0,55 / 1,09 h, Durchlaufzeit 22–23 Tage in allen Stufen. Dürfte jeder alles: bei 40 % nur 1,10 → 0,97 h.
Folge: Mit D_i unabhängig vom Mitarbeiter und diesen Sätzen gibt es für globale Planung in BPIC17 wenig zu holen, mit viel wie mit wenig Personal.

## 2026-12-12 15:40: Ressourcenoptimierung Stufe 1 (Karte + BILP gebaut, nicht ausgeführt) – Hüllen-Regel trägt nicht, Spielraum klein

Code und Bericht: prescriptive/policies/multi-instance (results/bericht.md). Simulator unverändert, ZZ-TF1 ep25, Seeds 0 und 1, 60 Pläne im
eingeschwungenen Zustand (Median 1.603 aktive Fälle, 1.142 Sessions je Plan). Stundensätze künstlich (40/55/70 €).
- Hartes BILP 60 von 60 bewiesen unlösbar; besetzt im Median 9,0 % (6,4–11,0). 54 % scheitern an Hüllen anderer Fälle, 37 % an niemand im Dienst am P10.
- Arbeitszeitgrenze je Mitarbeiter und Tag + Dienst irgendwann im Startfenster: ~100 % besetzbar (LP-Obergrenze).
- Unabhängig davon: nur 47 % der Anfragen der nächsten Stunde stehen in der Karte (24 h: 30 %) → Plan hält 1–2 Anfragen, Neuplanung fast je Anfrage (~4 s).
- Höchstmöglicher Gewinn: Optimum bei bekannter Zukunft nur 3,2 / 3,7 % billiger als „billigster Freier“ (Sessions ≤ 12 h), 2,1–2,5 % ohne die langen;
  „billigster Freier“ selbst −18 / −19 % gegen die Bank-Zuteilung.
- PSP: Häufigkeit kalibriert (78,4 vs. 78,1 %), P10/P90 nahe Soll (16,0 / 11,4 / 11,3 %), aber Sessiondauer 19,8 statt 4,1 min im Mittel.
- Technik: BILP zuerst mit dichten Cliquenzeilen nach 60 s ohne Lösung; als fortgeschriebene Belegung 0,6–5 s, gleiche Ergebnisse (27 Tests).
Offen (Nutzer): Stufe 2 bauen oder hier abschließen; Knappheit über weniger Mitarbeiter geprüft (Eintrag darüber).

## 2026-12-12: Vorprüfung der Spezifikation „Globale Ressourcenoptimierung v2.2“ (nur Messung, nichts implementiert)

Näherung am echten Log: Auftreten und Startzeit der nächsten Work Sessions nur nach dem letzten Event geschätzt, nicht mit dem PSP.
- Ein Werktag 10 Uhr UTC (Median über 40 Tage): 2.120 offene Fälle, 252 davon mit einer Session ≥ 70 % in den nächsten 10 Events; bis zu 248 Fälle
  überlappen gleichzeitig in ihren Hüllen. Im Dienst sind an Werktagen 7–16 Uhr UTC im Median 26, höchstens 45 Mitarbeiter → hartes BILP praktisch
  immer unlösbar. Ursache: Startfenster P10–P90 im Median 28 h breit, eine Session dauert im Median 1,7 min.
- 926 start/resume-Anfragen je Werktag; nur 59 % gehören zu einer Tätigkeit, die beim Event davor ≥ 70 % hatte → etwa 41 % ungeplant = Neuplanung.
- Kalenderregel (im Dienst am P10-Start) ist brauchbar: 0,3 % der Items ohne Kandidaten, 91 % sind beim echten Start noch im Dienst (ohne Belegung).
- Simulator-Log rct_bpic17_channel_delta50_W_Validate (5.000 Fälle): 4 von 52.281 Beginnen bei schon offener anderer Session → Sequenzialität hält.
- PSP (ZZ-TF1 ep21, CPU, Server stark belegt): 20 Fälle × 100 × 10 Events 17 s → ~2.000 Fälle ~30 min je Batch; draw_cases läuft nicht ohne Anpassung auf der GPU.
- Keine Stundensätze je Mitarbeiter für BPIC17 vorhanden (nur je Tätigkeit in event_costs.yaml, beispielhaft; je Mitarbeiter nur für repair).

## 2026-12-11: Echtes BPIC17-Log – Arbeitsschritte im selben Fall laufen praktisch nacheinander (Frage des Nutzers, Datenbefund)

Messung im Roh-Log (eventlog/bpic2017/eventlog.xes.gz, 31.509 Fälle, keine Datei gespeichert): W_-Intervalle von start/resume bis
suspend/complete/ate_abort/withdraw (255.387), Paare mit Überlappung > 1 min im selben Fall.
- Überlappung > 1 min in 806 Fällen (2,6 %), > 1 h in 110 (0,3 %); 1,7 % aller Beginne finden einen anderen offenen Arbeitsschritt vor.
- Davon über die Hälfte dieselbe Tätigkeit doppelt (2.672 Paare, 745 Fälle), meist derselbe Mitarbeiter mit P90 ~236 h → fehlende
  suspend/resume-Events (2.883× suspend auf suspend), keine echte Parallelarbeit.
- Verschiedene Tätigkeiten, verschiedene Mitarbeiter: 1.503 Paare in 371 Fällen (1,2 %), Median 3,9 min; in 1.141 davon ist der frühere
  Schritt bis Fallende nie geschlossen (Log-Lücke). Sauber geschlossen und echt parallel: nur 362 Paare.
- ate_abort folgt fast immer auf suspend (84.847), withdraw auf schedule (21.844): kein offener Schritt.
Folge: Im echten Prozess bindet ein Fall zur Zeit höchstens einen Mitarbeiter; die Bindungsannahme der psp_lookahead-Policy passt dazu.
- Nachtrag (Frage „wie viele Fälle laufen maximal parallel“): offene Fälle (erstes bis letztes Event) höchstens 2.706 (22.09.2016),
  Mär–Dez 2016 zeitgewichtet Median 1.973, P95 2.426 (Monatsmaxima 1.577 im Mai bis 2.706 im Sept.). Gleichzeitig in einem
  W_-Arbeitsschritt: höchstens 39 Fälle, Median 10 / P95 20 rund um die Uhr, Tageshöchststand an Werktagen Median 23 / P95 31.
  Mitarbeiter: 149 im Log, gleichzeitig arbeitend höchstens 34 (Median 9, Tageshöchststand Median 20). Ankünfte ~104 je Werktag
  (max. 178), Durchlaufzeit Median 19,1 / Mittel 21,9 Tage.

## 2026-12-09 17:02 / 18:52 (eingetragen 12-11): ERGEBNIS Rev 04 v5 Kontrast-NB – δ 0,1 +1,85 d bei Bank-Konformität; δ 0,2 schlechter

- Quelle cv4_v5_20261209/kontrast_auswertung.py/.md; Läufe results/cv4v5_kontrast010_/020_12seeds_20261209, Bank in allen drei Armen identisch.
- δ 0,1: +1,85 ± 0,64 d gegen Bank, Abweichungen +0,008 ± 0,048, konform +0,3 ± 1,5 pp (46,3 vs 46,0 %) → so konform wie die Bank,
  knapp 2 d schneller. NB verletzt 54 % (dann konformste Option), Simulatorwahl geändert 40 %.
- δ 0,2: +0,92 ± 0,55 d, +0,158 ± 0,031 Abw., −3,5 pp.
- Gepaart je Seed: δ 0,1 − q 3: Zeit −0,27 ± 0,45 d (n.s.), Abw. −0,366 ± 0,045, +16,5 ± 1,5 pp → δ 0,1 dominiert q 3.
  δ 0,1 − δ 0,2: +0,92 ± 0,47 d, −0,149 ± 0,040 Abw. → δ 0,2 auf beiden Zielen schlechter. Offline (Erstbesuche, RCT-Gruppenwahrheit)
  wäre δ 0,2 je Entscheidung schneller (−0,45 vs −0,31 d); online umgekehrt, ~2 SE – Ursache offen (Folgebesuche/Pfad oder Paarungsrauschen).
- Ausgeführte Wahl vs. wahr konformste Option: Bank 65 %, q 3 38 %, δ 0,1 67 %, δ 0,2 60 %. δ 0,1 gewinnt gegen die Bank bei
  nach Vervollst. Auto/Umschuldung (87 vs 10 %), Leads < 11k (85 vs 21 %), Konzept ≥ 11k (52 vs 6 %), nachlegen klein jung (42 vs 2 %);
  verliert bei nach Vervollst. „anderer Zweck“ (32 vs 91 %) und „≥ 1 Tag“ (19 vs 89 %) = bekannter D-Richtungsfehler der Netze, und
  Konzept < 11k (62 vs 94 %, wahre Spanne nur 0,07).
- Nächster Hebel: Vervollständigungs-Fehler (Modellseite, z. B. sw0) – würde dort ~0,3–0,4 Abw. je betroffener Entscheidung sparen.

## 2026-12-09 15:10: GESTARTET Rev 04 v5 mit Kontrast-Nebenbedingung δ 0,1 und δ 0,2 (Nutzer: „ja“)

- Neue Datei policies/uncertainty_policy/cv4k_policy.py (CV4KConfig.contrast_delta, choose_r4k/decide_r4k, CV4KPolicy; cv4_policy.py
  unverändert): a_T bleibt, wenn V_D(a_T) − min V_D ≤ δ, sonst a_D; can_T/can_D, Mittel/ERM, Gleichstände, Audit wie Rev 04
  (Audit-Felder D_contrast, contrast_delta). cv4_v5_run.py/cv4_v5_pipeline.py: Option --contrast-delta (ohne sie unverändert).
- Prüfung: choose_r4k auf den 9.332 Audit-Entscheidungen = Offline-Regel für δ 0/0,1/0,2 (27.996/27.996); choose_r4 q 3 reproduziert
  alle ausgeführten Wahlen; Pipeline-Smoke (1 Seed × 2 Fälle) ok.
- tmux cv4v5_kontrast (kette_kontrast.sh): results/cv4v5_kontrast010_12seeds_20261209, danach …kontrast020…; je 12 Seeds × 200 gegen
  dieselbe Bank (gleiche Saat), 2 parallel × 14 Ziehprozesse, je ≈ 2¼ h → fertig ≈ 17:30 / 19:45. Offline-Erwartung je Entscheidung:
  δ 0,1 −0,22 d / −0,014 Abw., δ 0,2 −0,38 d / +0,006 (gegen Bank).

## 2026-12-09 15:00: Wie wird Rev 04 in v5 konformer? Offline-Varianten auf den Audit-Entscheidungen – Kontrast-NB statt Niveau-NB (Nutzer: „was könnte man machen, damit es konformer ist“)

- cv4_v5_20261209/offline_varianten.py/.md: 7.844 Erstbesuch-Entscheidungen des Laufs cv4v5_q3_12seeds, Wahrheit = RCT-Gruppenmittel
  (D, T je Punkt × Effektgruppe × Option, laurens_1tf1_ep15_20261208/online_gegen_wahrheit.json), je Entscheidung gegen die Bankziehung;
  ohne Pfadabhängigkeit/Folgebesuche → nur Rangfolge der Varianten, kein Online-Ersatz.
- Die Bank wählt in v5 schon in 65 % die wahr konformste Option; Orakel „konform“ holt nur −0,085 Abw./Entscheidung (+0,59 d).
  KORREKTUR 12-11: Das unterschätzt den Spielraum. Online-Orakel vom 07.12. (Simulatorregeln, meidet das eingespielte Fehlerrisiko,
  nur Erstbesuche, 5 × 200, ToBe_angepasst; online_joint_5x200_ep12_20261206/conformance_diagnosis_20261207/oracle_summary.json):
  Bank 44,2 → 70,2 % konform (+26 pp, Seed 21: D 0,91 → 0,49) bei +4,0 d. Die RCT-Gruppenmittel verdünnen die Optionseffekte
  (spätere Zufallswahlen, natürliche Abweichungen). Die Bank ist also deutlich vom Konformitätsoptimum entfernt; sie wählt in vier
  Gruppen systematisch die riskante Option (nach Vervollst. Auto/Umschuldung, nachlegen klein jung, Leads < 11k, Konzept ≥ 11k).
- Rev 04 q 3 (ausgeführt) −1,06 d / +0,098 Abw. je Entscheidung (online je Fall −2,12 d / +0,375). Niveau-NB V_D(a_T) ≤ q misst die
  Fall-Abweichungen (~1,8, meist natürlich/Rauschen), nicht den Beitrag der Entscheidung (wahre Spannen 0,07–1,2) → bremst ungezielt.
  q 2,0: −0,74 / +0,059; q 1,75: −0,44 / +0,031; q 1,5: −0,09 / −0,005.
- Kontrast-NB (Zeitoption, außer sie hat > δ mehr V_D als die konformste): δ 0,3: −0,54 / +0,027; δ 0,2: −0,38 / +0,006 (≈ Bank-Konformität);
  δ 0,1: −0,22 / −0,014 (schneller UND konformer als Bank); δ 0 = nur D: −0,03 / −0,029 (Netze holen 1/3 des Konformitäts-Orakels).
  Kontrast-NB liegt bei gleicher D überall vor der Niveau-NB.
- Modellgrenze: Orakel T + 10·D −0,67 d / −0,025; PSP bei gleicher D −0,03 d. D-Richtung der Netze falsch an annehmen_nach_vervollst.
  „anderer Zweck“ (nur D wählt richtig 47 %) und „≥ 1 Tag“ (33 %) – derselbe Fehler wie am 08.12.; PSP-D-Spannen ~0,12 vs wahr ~0,35.
  Nachfassen „< 7 Tage, anderer Typ“: resume ist wahr schneller UND konformer (Bank 90 %), Rev 04 nur 53 %.
- Vorschlag (braucht OK, Spezifikationsänderung): Rev 04 mit Kontrast-NB δ 0,1/0,2 online (12 Seeds); Modellseite: Statik in den Decoder (sw0) gegen den Vervollst.-Fehler.

## 2026-12-09 13:46: ERGEBNIS Revision 04 in v5 (Laurens-1TF1 ep15, 11 Optionsnetze, q_D fest 3) – +2,12 d, aber −16 pp / D +0,375

- Lauf results/cv4v5_q3_12seeds_20261209 (12 Seeds × 200 gegen die v5-Bank, Soll-Modell BPIC17_ToBe_angepasst; τ_T 0,221 / τ_D 0,610):
  Zeitvorteil +2,12 ± 0,39 d (Bank 22,30 → 20,18 d), Abweichungen je Fall 1,002 → 1,377 (+0,375 ± 0,045), konform 46,0 → 29,8 %
  (−16,2 ± 0,9 pp). 11 von 12 Seeds schneller, alle 12 weniger konform.
- 9.332 Entscheidungen, alle beurteilbar (Enthaltung 0 %), 99,6 % Modus „Zeit + NB“; NB verletzt 20 % → dann konformste Option.
  Simulatorwahl geändert 63 %. ERM-Schalter T an 97 % der Optionen (T-Bias der Netze, wie im Smoke), D an 38 %.
- Je Punkt (ausgeführt vs. Bankziehung): Konzept A_Accepted 44 vs 6 % (NB verletzt 35 %); nach Vervollst. annehmen 84 vs 11 %;
  nachlegen online only 74 vs 2 % (Bank mail+online 90 %); Leads start 73 vs 21 %; Nachfassen neues Angebot 51 vs 15 %.
  Die Policy weicht an allen fünf Punkten stark von der Bank ab, Richtung „schnell“; die NB (q_D 3 aus Bank-P90 je Fall) bremst
  nur teilweise. Kosten gegen Nutzen passen zum v5-Design (schnelle Option = Fehlerrisiko).
- Noch kein Vergleichsarm in v5 mit 12 Seeds (feste Regel/Zufall/Orakel in dieser Bewertung); Einordnung daher nur gegen die Bank.

## 2026-12-09 12:23: ERGEBNIS reine Zeit-Policy (Revision 04 „immer nach Durchlaufzeit“) = feste Regel

- Lauf results/cvt_12seeds_20261209 (12 Seeds × 200, gepaart gegen dieselbe Bank wie Rev 04): Zeitvorteil +2,74 ± 0,47 d,
  Abweichungen je Fall 0,961 (+0,335 ± 0,024 gegen Bank 0,626, +54 %), konform 52,5 % (−19,7 ± 0,8 pp).
- Modi: 98,4 % „nur T“ (kleinstes V_T), 1,6 % Enthaltung (Bank); Conformance entscheidet nie; Gleichstände 0. Ausgeführte Regeloption:
  nachlegen 99,4 %, Konzept Fast Track 98,1 %, nach Vervollst. annehmen 97,4 %, Leads withdraw 100 % → die PSP findet die feste Regel.
- Gepaart je Seed gegen die feste Regel (potenzial_20261209/regeln_seeds.csv): +0,11 ± 0,28 d, Abweichungen +0,016 ± 0,036, −0,2 ± 1,1 pp
  → kein Unterschied. Gegen die reine Conformance-Policy (cvd): +2,26 ± 0,36 d für +0,438 ± 0,029 Abweichungen je Fall (−24,7 pp).
- Damit stehen beide Ränder von Rev 04: immer Conformance (−0,103 D, +0,48 d) und immer Zeit (+0,335 D, +2,74 d); P90/P80/P70 liegen
  dazwischen auf der Linie der festen Regeln. Die PSP-Policy reproduziert an beiden Rändern im Wesentlichen eine feste Regel
  (Zeit: Regel; Conformance: senden + kein Fast Track, bei gleicher D ~1 d schneller).
- Bilder: EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4 (auswertung_rev4.png mit beiden Rändern, entscheidungen_rev4.png, abwaegung_rev4.png);
  vergleich4.md/csv aktualisiert.

## 2026-12-09 09:45: GESTARTET reine Zeit-Policy (Revision 04 „immer nach Durchlaufzeit“) – Gegenstück zur reinen Conformance-Policy

- Nutzer: „lass den Durchlaufzeit-Run laufen“. Neue Dateien policies/uncertainty_policy/cvt_policy.py, cvt_ol_run.py, cvt_ol_pipeline.py
  (Kopien der cvd-Dateien; cv2/cv4/cvd bleiben unverändert): can_T (alle Optionen bei T sicher) → kleinstes V_T (Mittel/ERM je Option),
  sonst Bank; Gleichstand → Bank; Conformance nur im Audit. Entspricht Rev 04 mit q_D = ∞ ohne den Zweig „nur can_D → Conformance“.
- Lauf results/cvt_12seeds_20261209, 12 Seeds × 200, gepaart gegen dieselbe Bank wie Rev 04; tmux cvt_kette (kette_zeit.sh: Lauf,
  vergleich4.py, bilder_rev4.py), Ende ≈ 11:30. Erwartung (Audit 10:10): ≈ feste Regel, +2,5 d, Abweichungen ≈ +0,30 je Fall.
- „Immer nach Conformance“ gibt es schon: reine Conformance-Policy (cvd, −0,103 je Fall, +0,48 d); Rev 04 P70 trifft dieselben
  Entscheidungen. Beide Ränder stehen jetzt in EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/auswertung_rev4.png (Zeitzeile nach dem Lauf).

## 2026-12-09 09:40: Revision-03-Läufe auf Wunsch des Nutzers abgebrochen – P50 mit 8 Seeds als letzter Stand, P70/P80/P95 entfallen

- tmux potenzial_kette beendet während results/cv3_p50_12seeds_20261208 (Seeds 0–7 fertig, seed8/seed9 unvollständig, status.json = aborted).
- P50, 8 Seeds gegen die Bank: Zeitvorteil +1,77 ± 0,49 d, Abweichungen +0,085 ± 0,026 je Fall, konform −3,8 ± 1,0 pp.
  Gleiche Seeds: Rev 03 P90 +2,75 d / +0,280; Rev 04 P90 +1,61 d / +0,061; Rev 04 P80 +0,77 d / −0,069; Rev 04 P70 +0,39 d / −0,005.
- Gepaart: P50 − Rev 03 P90 −0,98 ± 0,39 d, D −0,195 ± 0,056; P50 − Rev 04 P90 +0,16 ± 0,43 d, D +0,024 ± 0,036 (n.s.);
  P50 − Rev 04 P80 +1,00 ± 0,35 d, D +0,154 ± 0,027.
- Fazit: Rev 03 P50 liegt wie im Zwischenstand von 09:30 auf Revision 04 P90 (gleicher Punkt der Abwägung); die Perzentil-Regel bringt
  gegenüber Rev 04 nichts Neues. Das Bild EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/auswertung_rev4.png zeigt nur Bank + Rev 04.

## 2026-12-09 09:30: ZWISCHENSTAND Revision 03 P50 (Seeds 0–5) – landet bei Revision 04 P90

- results/cv3_p50_12seeds_20261208, 6 von 12 Seeds: Zeitvorteil +1,75 ± 0,67 d, Abweichungen +0,098 ± 0,033 je Fall, konform −3,4 ± 1,4 pp.
  Gleiche Seeds: Rev 03 P90 +2,65 d / +0,240; Rev 04 P90 +1,74 d / +0,038; Rev 04 P80 +0,88 d / −0,069.
- Gepaart: P50 − Rev 03 P90 −0,90 ± 0,51 d, D −0,142 ± 0,050, +11,0 pp; P50 − Rev 04 P90 +0,01 ± 0,55 d, D +0,061 ± 0,034 (n.s.).
- D-Modus 46–60 % je Punkt (P90: 6–53 %); Fast Track am Konzept 52,5 % (P90 89 %, Rev 04 P90 36 %).

## 2026-12-09 10:10: Revision 04 „nur nach Zeit“ wäre die feste Regel – best_T ist an allen Punkten zu 96–99 % die Regeloption

- Audit Rev 04 NB P90 (best_T = zeitbeste Option, lexikographisch V_T dann V_D): Regeloption bei nachlegen 97,5 %, Konzept 98,1 % (Fast Track),
  nach Vervollst. 96,4 %, Leads 98,8 %; can_T 98–99 %; vorhergesagter Zeitvorteil der Regeloption im Median 2,0 / 2,4 / 2,9 / 2,3 d. Gleich in P80
  und cvd (97–99,9 %). Ausgeführt wurde die Regeloption in P90 nur zu 100 / 36 / 88 / 95 % (Konzept: Nebenbedingung).
- Erwartung für Rev 04 ohne Nebenbedingung: ≈ feste Regel, Zeitvorteil ≈ +2,5 d (Regel +2,63; Fehlwahlen in 2–3 % der Entscheidungen ≈ −0,1 d wie
  cv_olsv), Abweichungen ≈ +0,30 je Fall (≈ 53 % konform), dazu doppelte Annahme wie bei der Regel (≈ 3 % der Fälle) ohne Sperre.
- Lauf (≈ 1,7 h, nach der Rev-03-Kette) braucht OK.

## 2026-12-09 10:00: Durchlaufzeit – Lücke der Zeit-Policies zur Regel kommt aus fehlendem Eingriff (cv_olsv, Rev 02) oder gewollter Conformance (Rev 03/04), kaum aus falschen Entscheidungen

- potenzial_20261209/diagnose_zeit.py (diagnose_zeit.md, diagnose_zeit_faelle.csv): Besuche mit Entscheider + ausgeführter Option, jeder Fall gepaart
  mit demselben Fall im Regel-Lauf (Δ Durchlaufzeit), Gruppen nach Abweichung von der Regeloption. Obergrenze Zeit = feste Regel +2,63 d (Regeloption
  im Simulator für praktisch jeden Fall schneller, 11-19; frühere PSP tlsvk +2,61 / olsvcf +2,64 erreichten sie).
- Beiträge zur Lücke (d je Fall): cv_olsv (Lücke 0,24): kein Eingriff +0,30 (bank_best an Konzept/nach Vervollst./Leads, Bank zieht dann zu 86–95 %
  bzw. 20 % die langsame Option), eigene langsame Wahl +0,14 (≈ 2,7 % der Fälle), Rest −0,20. Rev 02 (0,52): kein Eingriff +0,84 (no_change: Leads
  1.438 und nachlegen 2.251 Besuche der Bank überlassen, 21 % bzw. 7 % langsam), eigene +0,04, Rest −0,36. Rev 03 P90 (0,52): eigene +0,23, davon 92 %
  der langsamen Wahlen im D-Modus (gewollt), kein Eingriff +0,02, Rest +0,27. Rev 04 P90 (1,40): eigene +1,45, fast ganz Konzept ohne Fast Track wegen
  Nebenbedingung (97 % der langsamen Wahlen constraint_violated/conformance_only), kein Eingriff −0,01.
- „Rest“ = Fälle ohne Abweichung von der Regel (±0,2–0,4 d): Paarungsrauschen zwischen Läufen; Gruppenbeiträge daher nur grob (≈ ±0,3 d).
- Folgerung: Falsch entscheidet keine Zeit-Policy nennenswert (≤ 0,14 d). Wo nicht gewollt, verliert sie durch Nichteingreifen (Bank zieht die
  langsame Option); Rev 03/04 setzen immer durch und haben das Problem nicht. Zeit-Obergrenze +2,6 d nur mit Fast Track (−20 pp Konformität).

## 2026-12-09 09:40: Greift die Conformance-Policy zu wenig ein oder entscheidet falsch? Beides nur ≈ 0,02 Abweichungen je Fall; Grenze über die Punkte realistisch ≈ −22 %

- potenzial_20261209/diagnose_eingriffe.py (diagnose_eingriffe.md, diagnose_besuche.csv): jeder Besuch mit ≥ 2 Optionen in den bewerteten Fällen,
  Entscheider aus dem Audit, ausgeführte Option aus den Events (choices.pkl hat nur die Rückgabe der Policy), „schädlich“ nach bekanntem Mechanismus.
- Zu wenig Eingriff (reine Conformance, je 100 Fälle): nachlegen 21,0 von 117,6 Besuchen nicht abgedeckt (first_only: spätere Angebotsrunden →
  Bank, 3 % neues Angebot ohne Senden → 0,54 schädlich); Enthaltungen selten (63 von ≈ 5.000 Besuchen, epistemisch) → 0,33 schädlich. Summe ≈ 0,9.
- Falsche eigene Entscheidungen: nachlegen 0 (immer senden); Konzept Fast Track 1 % → 0,08 (P80 0,29); nach Vervollst. A_Accepted trotz schon
  angenommen 0,67 (P80 0,50) – der PSP erkennt die doppelte Annahme nicht; Leads start 45 % → doppelter W_Handle-leads-Start (Simulator, ≈ 4 % je
  Start, auch Bank) 0,58 statt 0,29 bei der Bank. Summe ≈ 1,3.
- R1-Züge „−O_Sent“: reine Conformance 3,0 je 100 Fälle, davon nur 0,7 in Fällen mit neuem Angebot an nachlegen; 2,2 (feste Regel 1,8) entstehen,
  wo kein Entscheidungspunkt ein neues Angebot erzeugt (z. B. nach A_Incomplete). Ebenso Rest der abgebrochenen Angebote und C2-Züge der festen Regel.
- Folgerung: Die gebundenen Züge, die die beste feste Regel noch hat (4,2 je 100), liegen fast alle außerhalb der Punkte → realistische Grenze über
  die vier Entscheidungen ≈ 0,48 Abweichungen je Fall (≈ −22 %), nicht −29 %. Perfekte Entscheidungen der Policy brächten ≈ −0,02 je Fall (im Rauschen).
  Kleine Hebel: Policy an jedem nachlegen-Besuch (statt first_only) ≈ −0,005; Sperre doppelter Annahme ≈ −0,006 (deckt die Simulatorkorrektur ab).

## 2026-12-09 09:10: Was ist maximal herauszuholen? Nur ≈ 0,18 der 0,626 Abweichungen je Fall hängen an den vier Entscheidungspunkten

- potenzial_20261209/maximum.py (maximum.md/.csv, maximum_faelle.csv): Alignment-Züge je 100 Fälle, Bank und fünf Arme, 12 Seeds × 200 Fälle.
- An Entscheidungen gebunden (Bank → senden + ohne FT → reine Conformance): fehlendes Senden vor neuem Angebot (R1) 11,0 → 1,8 → 3,0; abgebrochene
  Angebote 4,6 → 1,8 → 2,7; Fast Track trotz späterem A_Incomplete (C2) 1,9 → 0,2 → 0,4 (feste Regel 34,5); Leads doppelt 0,5 → 0,5 → 1,0 (Leads start
  mit Sperre 2,1); A_Accepted doppelt 0 → 0 → 0,6. Summe 18,0 → 4,2 → 7,7.
- Rest (Rückläufer O_Returned, Unvollständig-Schleifen, neue Angebote nach A_Incomplete, Validierung …) 44,6 bei der Bank, 44,6–48,6 in allen Armen
  ohne Fast Track (feste Regel 54,9): kein Entscheidungspunkt steuert ihn.
- Obergrenze über die vier Entscheidungen: ≈ 0,45 Abweichungen je Fall (−0,18, −29 %), falls alle gebundenen Züge verschwänden und der Rest gleich
  bliebe. Erreicht: beste feste Regel −0,111 (−18 %); Rest der Lücke ≈ 0,04 gebundene Züge + ≈ 0,03 Anstieg im Rest.
- Zeit: Obergrenze bisher +2,6 d (Fast Track, feste Regel); ohne Fast Track ≈ +0,9 d. Fast Track: 81,8 % der Fälle, davon 52,8 % später A_Incomplete
  → mit Vorauswissen bliebe etwa die Hälfte des Fast-Track-Gewinns konform; am Konzept nicht vorhersagbar (Rev 04 AUC 0,52). Orakel-Lauf möglich (braucht OK).

## 2026-12-09 10:20: Revision 04 in v5 mit den 11 Laurens-1TF1-Optionsnetzen gestartet (Kalibrierung, dann 12 Seeds)

- Nutzerwunsch: „das selbe wie Run_Echt_15_RCT0_Rev4“ für Laurens-1TF1. Entscheidungen: Soll-Modell BPIC17_ToBe_angepasst (wie alle
  v5-Läufe), P90 mit 12 Seeds × 200 gegen die Bank, Rev-03-Kette abgebrochen (war es schon, 09:40).
- Vorbereitung (cv4_v5_20261209/vorbereitung.md): v5-RCT60k, 191.339 historische Besuche (Nicht-Testfälle), 32.023 Spuren ausgerichtet.
  q_D = 4 an allen 5 Punkten (mittl. D ≈ 1,5–1,6; zufällige Wahlen), q_T 39–42 d. Die v5-Bank hat dagegen mittl. D ≈ 1,0 und
  Fall-P90 = 3 (1.200 Bankfälle) → Nutzer: Nebenbedingung q_D fest 3 (Bank-Verhalten, inhaltlich wie im echten Lauf). ERM-Schalter
  q_T/q_D bleiben aus dem Trainingslog.
- Kalibrierung τ: Verfahren Rev 02/03 (Referenz 50 × 100, ±10 % / ±0,25, Ziel 0,75) auf dem v5-Sampler, 250 Entscheidungen
  (tmux cv4v5_kalib, ETA ≈ 12:05). Smoke (5 Entscheidungen): Decoder-Masken prod = ref in 11/11 Optionen.
- Online: cv4_v5_run.py (CV4Policy unverändert, Ziehungen wie der CV/ERM-Lauf der 11 Netze, ohne Bank-Mischung), Bank-Arm
  run.py --policy cv --mode bank mit gleicher Saat; Pipeline cv4_v5_pipeline.py → results/cv4v5_q3_12seeds_20261209 (tmux cv4v5_kette,
  startet nach der Kalibrierung, ≈ 5 h). Smoke (3 Fälle, q 4): 15 Entscheidungen, NB 1× verletzt, ERM_T bei 97 % der Optionen.

## 2026-12-09 09:55: ERGEBNIS (nachgetragen) Laurens-1TF1 ep15 → 11 Optionsnetze + CV/ERM (Rev 01) in v5 – +2,38 d, −4,5 pp, D +0,16 (1 Seed, n.s.)

- laurens_1tf1_ep15_ol11_20261208_105536 (gestartet 08.12. 11:10, fertig 09.12. 08:50): 11 Netze (Punkt × Option, v5 hat 5 Punkte,
  channel+angebot_nachlegen mit 3 Optionen), je warm von Laurens-1TF1 ep15, v5-RCT60k (Train 39.001 / Val 8.999 / Test 12.000),
  Rezept wie olsv (Stufe A 40/20, Stufe B Suffix-Verlust 10/5, LR 3e-5, TF 1, nur Proben am eigenen Punkt).
- Policy CV/ERM (cv_policy, feste Schwellen epi/alea 0,3, Grenze 2, γ 0,2), 1 Seed × 200, Konformanz gegen BPIC17_ToBe_angepasst:
  Bank 23,03 d / 47,0 % / D 0,91; Policy 20,65 d / 42,5 % / D 1,07 → +2,38 ± 1,42 d (deskriptiv, je Fall), −4,5 pp, D +0,16 ± 0,12.
- Modus: Conformance 63 %, Zeit 37 %, Eingriff 77 %. Kalibrierung: T-Bias +4,1 d, D-Bias +0,54 (PSP überschätzt Abweichungen wie
  im echten Log), Spearman T 0,22 / D 0,28. Diagnose: laurens_1tf1_ep15_ol11_20261208_105536/diagnose/diagnose.md.

## 2026-12-09 08:55: ERGEBNIS Revision 04 NB P70 (q_D = 0) – gleiche Entscheidungen wie P80 und reine Conformance-Policy, aber D nur −0,035; Unterschied ist Laufrauschen

- results/cv4_c70_12seeds_20261208: Abweichungen je Fall 0,591 (−0,035 ± 0,029, −6 %), konform 76,7 % (+4,5 ± 1,2 pp), Zeitvorteil +0,08 ± 0,43 d.
  Doppelt angenommen 0,7 %.
- Entscheidungen: NB verletzt 100 %, Conformance aktiv 98,8 % → dieselbe Regel wie cvd (kleinstes V_D). Je Punkt fast gleich wie P80/cvd: senden
  100 %, kein Fast Track 97,9 %, nach Vervollst. A_Accepted 64,3 % (P80 66,4, cvd 62,5), Leads start 44,1 % (44,1 / 45,0).
- Gepaart: P70 − cvd D +0,068 ± 0,036, Zeit −0,40 ± 0,28; P70 − P80 D +0,060 ± 0,027; P80 − cvd D +0,007 ± 0,023. Je Seed schwankt dieselbe Regel
  um bis zu 0,3 Abweichungen je Fall (Seed 5: P70 +0,09, P80 −0,16, cvd −0,235) → Unterschiede zwischen Einzelläufen unter ≈ 2,5 SE nicht deuten.
- Gepoolt über die drei gleichwertigen Läufe (P70, P80, cvd): Zeit +0,34 ± 0,39 d, D −0,078 ± 0,024 (−12 %), konform +5,2 ± 1,0 pp; gegen die beste
  feste Regel (senden + ohne FT) +0,92 ± 0,24 d schneller, D +0,033 ± 0,038 (n.s.), −2,0 ± 1,0 pp. Korrektur zu 05:05: Der D-getriebene PSP liegt
  in der Punktschätzung etwas unter der besten festen Regel (nicht signifikant), ist aber rund 0,9 d schneller.
- Revision-04-Kurve: P90 (+1,23 d, D +0,029) → P80/P70 (≈ +0,3–0,5 d, D ≈ −0,08); weiter auf der Linie der festen Regeln.
- Nachtrag 09:05 (gepaart je Seed, Pool aus P70/P80/cvd): gegen „Regel ohne FT, Leads bearbeiten, mit Sperre“ Zeit −0,59 ± 0,30 d bei
  gleichem D (−0,002 ± 0,034); gegen „Regel ohne FT, mit Sperre“ −0,42 ± 0,31 d, D −0,021 ± 0,021. → Bei gleicher Konformität ist eine feste
  Regel (≈ 2 SE) schneller als der D-getriebene PSP; der PSP schlägt nur „senden + ohne FT, sonst Bank“. Kein Beleg für Fallsteuerung über die
  festen Regeln hinaus.
- Kette: Rev-03-Läufe P50/P70/P80/P95 seit 08:28 (cv3 kette.sh), ETA ≈ 10:10 / 11:55 / 13:40 / 15:25.

## 2026-12-09 06:50: ERGEBNIS Revision 04 NB P80 (q_D = 1) – landet auf der reinen Conformance-Policy: D −15 %, +0,46 d; zwischen q_D = 2 und 1 kippt die Policy

- results/cv4_c80_12seeds_20261208, 12 Seeds × 200 Fälle, gepaart gegen dieselbe Bank: Abweichungen je Fall 0,530 (−0,095 ± 0,025, −15 %),
  konform 78,2 % (+6,0 ± 1,0 pp), Zeitvorteil +0,46 ± 0,39 d. Doppelt angenommen 0,5 %.
- Entscheidungen: NB verletzt 71,2 % der geprüften (P90: 19,7 %), Conformance aktiv 70,9 %, Zeit aktiv 29,0 %. Je Punkt: nachlegen O_Sent 100 %
  (NB verletzt 39,6 %); Konzept kein Fast Track 98,5 % (NB verletzt 99,9 % – Fast Track hat fast immer V_D > 1); nach Vervollst. A_Accepted
  66,4 % (cvd 62,5); Leads start 44,1 % (cvd 45,0).
- Gepaart (P80 − Arm): reine Conformance −0,02 ± 0,38 d, D +0,007 ± 0,023, +1,1 ± 0,6 pp (gleich); NB P90 −0,78 ± 0,38 d, D −0,124 ± 0,041,
  +8,0 ± 1,0 pp; senden + ohne FT +1,04 ± 0,28 d, D +0,016 ± 0,040 (gleich); ohne FT + Leads start mit Sperre −0,47 ± 0,36 d, D −0,019 ± 0,037.
- Fazit: Mit q_D = 1 bindet die Nebenbedingung fast überall; die Zeit holt innerhalb von D ≤ 1 nichts zusätzlich heraus (P80 = cvd). Der
  Übergang q_D = 2 → 1 tauscht 0,78 d gegen 0,124 Abweichungen je Fall (8 pp), fast nur über den Fast Track am Konzept (36 % → 1,5 %).
  Die Revision-04-Kurve liegt damit auf der Linie der festen Regeln; P70 (q_D = 0) läuft, ETA ≈ 08:30.

## 2026-12-09 05:05: ERGEBNIS reine Conformance-Policy (cvd) – PSP erreicht das Potenzial der besten festen Regel (D −16 % gegen −18 %, gepaart gleich) und ist dabei 1,07 d schneller als diese

- results/cvd_12seeds_20261209 (CVDPolicy: can_D → kleinstes V_D, Mittel/ERM je Option, epistemischer Filter bei D; sonst Bank), 12 Seeds × 200 Fälle,
  gepaart gegen dieselbe Bank: Abweichungen je Fall 0,523 (−0,103 ± 0,034, −16 %), konform 77,2 % (+5,0 ± 1,2 pp), Zeitvorteil +0,48 ± 0,47 d.
- Entscheidungen: 99,1 % nur D, 0,9 % Enthaltung, Simulatorwahl geändert 31,3 %. Je Punkt (ausgeführt, Bank in Klammern): nachlegen O_Sent 99,7 %
  (91,3), Konzept W_Complete application|start 99,1 % (95,1) – also selbst „immer senden“ und „kein Fast Track“ gefunden; nach Vervollst.
  A_Accepted 62,5 % (21,0) und Leads start 45,0 % (20,6) – dort fallweise. Doppelt angenommen 0,7 % der Fälle (Rev 04 1,1 %, feste Regeln 3–5 %).
- Gepaart (cvd − Arm, gleiche Seeds): senden + ohne FT: Zeit +1,07 ± 0,38 d, D +0,008 ± 0,037, konform −2,2 ± 1,1 pp; Regel ohne FT mit Sperre:
  −0,28 ± 0,30 d, D −0,046 ± 0,022; ohne FT + Leads start mit Sperre: −0,45 ± 0,37 d, D −0,027 ± 0,026; Rev 04 P90: −0,75 ± 0,39 d, D −0,132 ± 0,031,
  +7,0 ± 1,1 pp.
- Fazit: Das maximale Conformance-Potenzial des PSP (≈ −0,10 Abweichungen je Fall, +5 pp) entspricht dem der besten festen Regel; der PSP findet
  die beiden Hebel selbst und entscheidet an den anderen beiden Punkten fallweise so, dass er bei gleicher Abweichungszahl 1,07 d schneller ist.
  Gegen die Linie der festen Regeln (senden + ohne FT ↔ ohne FT + Leads start mit Sperre) liegt cvd ≈ 0,017 Abweichungen besser (im Rauschen).
  Rev 04 P90 schöpft davon nichts aus (D +0,029); NB P80/P70 laufen (ETA 07:00 / 08:45).

## 2026-12-09 03:20: ERGEBNIS Revision 03 P90 online – +2,11 d wie Revision 02, Abweichungen +0,253 je Fall (+40 %); liegt bei der festen Regel

- results/cv3_p90_12seeds_20261208, 12 Seeds × 200 Fälle, gepaart gegen dieselbe Bank: Zeitvorteil +2,11 ± 0,49 d, Abweichungen je Fall 0,878
  (+0,253 ± 0,046, +40 %), konform 56,5 % (−15,7 ± 1,4 pp). Revision 02: +2,11 d, +0,287, 54,5 %; feste Regel +2,63 d, +0,319, 52,6 %.
- Entscheidungen: D-Modus 28,1 %, Policy setzt durch 97,1 % (davon 29,7 % gegen die Bankprognose), Simulatorwahl geändert 35,1 %.
- Doppelt angenommene Fälle 1,2 % (Artefakt, siehe 02:45) → ohne Artefakt höchstens ≈ +1 pp.
- Fazit: Die Perzentil-Regel für „kritische“ Fälle (Rev 03) verschiebt den Punkt nur wenig von Rev 02 weg Richtung Konformität; sie liegt wie
  Rev 02/04 auf der Linie der festen Regeln. Restliche Perzentile P50/P70/P80/P95 laufen nach der Potenzial-Kette (kette5.sh).
- vergleich.py (cv3) scheiterte am selben itertuples-Fehler wie vergleich4 (Spalten mit '|'); auf iterrows umgestellt, nachgeholt (vergleich.md).

## 2026-12-09 03:00: ERGEBNIS feste Regeln mit Sperre – Zeitvorteil der Regel hängt nicht am Artefakt; „Leads bearbeiten“ ist mit Sperre so konform wie withdraw; feste Regel schlägt die Bank in beiden Zielen

Lauf potenzial_20261209/regeln.py, Arme *_g (GuardedRulePolicy), 12 Seeds × 200 Fälle, Aufbau F, gepaart gegen dieselbe Bank (Bankprüfung ok).

| Arm | Zeitvorteil (d) | Abweichungen je Fall (Δ, relativ) | konform |
|---|---|---|---|
| feste Regel, mit Sperre | +2,48 ± 0,47 | 0,919 (+0,293 ± 0,040, +47 %) | 55,4 % (−16,8 pp) |
| Regel ohne FT, mit Sperre | +0,76 ± 0,51 | 0,569 (−0,057 ± 0,027, −9 %) | 77,8 % (+5,6 pp) |
| ohne FT, Leads start, mit Sperre | +0,93 ± 0,30 | 0,550 (−0,076 ± 0,043, −12 %) | 77,5 % (+5,3 pp) |
| (senden + ohne FT, sonst Bank, ohne Sperre nötig) | −0,59 ± 0,46 | 0,515 (−0,111 ± 0,040, −18 %) | 79,4 % (+7,2 pp) |

- Sperre gepaart (gleiche Seeds, mit − ohne): feste Regel −0,15 ± 0,39 d, +2,8 ± 1,0 pp, D −0,026 ± 0,020; Regel ohne FT +0,50 ± 0,29 d,
  +1,0 ± 1,1 pp, D +0,028 ± 0,027 (Rauschen durch entkoppelte Zufallsströme); Leads start +0,03 ± 0,30 d, +4,2 ± 1,1 pp, D −0,033 ± 0,030.
- Doppelt angenommene Fälle (bewertete Fälle): feste Regel 3,5 %, Regel ohne FT 3,1 %, Leads start 5,3 %, senden + ohne FT 0 %, Bank 0 %;
  mit Sperre 0,1 / 0,04 / 0 %. PSP-Läufe: Revision 02 4,2 %, Revision 03 P90 1,3 % (6 Seeds), Revision 04 P90 1,1 % → Rev 04 ohne Artefakt
  höchstens ≈ +1 pp; liegt weiter auf der Linie der festen Regeln, nicht darüber.
- Folgerungen: (1) Der Zeitvorteil der festen Regel stammt nicht aus dem Artefakt. (2) „Leads bearbeiten ist weniger konform“ (02:20) war das
  Artefakt: mit Sperre gegen withdraw −0,2 ± 1,3 pp, D −0,020 ± 0,042, Zeit +0,17 ± 0,36 d. (3) Korrigiertes Potenzial: bestes Conformance-Ergebnis
  bleibt senden + ohne FT (D −18 %, 79,4 %, Bankzeit); „ohne FT, Leads start, mit Sperre“ ist schneller als die Bank (+0,93 ± 0,30 d) UND hat
  weniger Abweichungen (−12 %, +5,3 pp) – gegen senden + ohne FT gepaart +1,51 ± 0,27 d bei D +0,035 ± 0,040 (n.s.).
- Vergleich: cv4_revision04_20261208/vergleich4.md (Hauptkennzahl Abweichungen je Fall), abwaegung4_abweichungen.png, abwaegung4.png
  (Beschriftungen jetzt ohne Überlappung).

## 2026-12-09 02:45: Simulatorartefakt „zweites A_Accepted“ an annehmen_nach_vervollstaendigung; Hauptkennzahl jetzt mittlere Abweichungen je Fall

- Herkunft der Abweichungen bei „Leads bearbeiten“ (potenzial_20261209/leads_abweichungen.md): größter Unterschied zu withdraw ist der Zug
  „+A_Accepted (nach A_Accepted)“, +4,5 je 100 Fälle mit Leads-Entscheidung (1,1 → 5,6), danach „+W_Handle leads (nach W_Handle leads)“ +3,4.
- Ursache: Der Simulator bietet an annehmen_nach_vervollstaendigung (W_Complete application|resume gegen A_Accepted) A_Accepted auch an, wenn der
  Fall schon angenommen ist (typisch W_Complete application|start → A_Accepted → W_Complete application|suspend → Punkt). Wer dort A_Accepted
  erzwingt (feste Regeln, zeitgetriebene Policies), nimmt doppelt an; das Soll-Modell zählt das als Abweichung. Realer Log: 0 von 31.509 Fällen
  mit zweitem A_Accepted; Bank 0 %. Das Normmodell ist richtig, das Artefakt liegt im Simulator.
- D-bewusste Policies sehen es im Alignment (Prefix + Optionssuffix) und meiden es überwiegend → laufende PSP-Läufe (cvd, Rev 04 P80/P70) bleiben.
- Gegenprobe läuft: feste Regeln mit Sperre (regel_g, regel_ohne_ft_g, ohne_ft_leads_start_g; GuardedRulePolicy in regeln.py: zweites
  A_Accepted → die andere Option). Sperren je Seed 1–27 (über den ganzen Simulatorlauf).
- Nutzer: mittlere Abweichungszahl statt Anteil konformer Fälle betrachten. Umgesetzt in cv4_revision04_20261208/vergleich4.py: Hauptspalten
  Abweichungen je Fall / Δ / relativ zur Bank, neue Abbildung abwaegung4_abweichungen.png (Zeitvorteil gegen „Abweichungen weniger als die Bank“);
  Anteil konform bleibt Nebenkennzahl. Bank 0,626 je Fall; senden + ohne FT −0,111 ± 0,040 (−18 %), Regel ohne FT −0,084 ± 0,028 (−13 %),
  Leads start −0,044 ± 0,034 (−7 %), Rev 04 P90 +0,029 ± 0,044 (+5 %), Rev 02 +0,287 (+46 %), feste Regel +0,319 (+51 %). Reihenfolge wie beim
  Anteil konform; die Abweichungszahl streut stärker (schwerer Schwanz: t 2,8 statt 8 beim besten Arm).
- Vorschlag (braucht OK, nicht während laufender Läufe): A_Accepted an annehmen_nach_vervollstaendigung nur anbieten, wenn noch nicht angenommen.

## 2026-12-09 02:20: ERGEBNIS feste Regeln – echtes Conformance-Potenzial ≈ +7 pp (79,4 % statt 72,2 %) bei Bankzeit; Regel ohne Fast Track +4,6 pp

Lauf potenzial_20261209/regeln.py (regeln.md, regeln.csv, regeln_seeds.csv, regeln_faelle.csv): 12 Seeds × 200 Fälle, Aufbau F,
Regel an jedem Besuch, gepaart gegen dieselbe Bank (Bankprüfung: Seed 0 reproduziert die Referenz vom 15.11. exakt).

| Arm | Zeitvorteil (d) | konform | Δ konform (pp) | Δ Abweichungen je Fall |
|---|---|---|---|---|
| Bank | 0 | 72,2 % | 0 | 0 |
| feste Regel (Probe) | +2,63 ± 0,37 | 52,6 % | −19,6 ± 1,1 | +0,319 ± 0,039 |
| Regel ohne Fast Track | +0,26 ± 0,47 | 76,8 % | +4,6 ± 0,9 | −0,084 ± 0,028 |
| immer senden + nie Fast Track, sonst Bank | −0,59 ± 0,46 | 79,4 % | +7,2 ± 0,9 | −0,111 ± 0,040 |
| Regel ohne Fast Track, Leads bearbeiten | +0,90 ± 0,48 | 73,3 % | +1,1 ± 1,0 | −0,044 ± 0,034 |
| Revision 04 NB P90 (zum Vergleich) | +1,23 ± 0,49 | 70,2 % | −2,0 ± 1,2 | +0,029 ± 0,044 |

- Gepaarte Unterschiede zwischen den Armen (je Seed, SE zwischen Seeds):
  - Fast Track am Konzept (feste Regel − Regel ohne Fast Track): +2,37 ± 0,43 d für −24,2 ± 1,4 pp, also ≈ 10 pp je Tag.
  - Regelwahl an Leads und nach V. statt Bank (Regel ohne FT − senden + ohne FT): +0,85 ± 0,37 d für −2,5 ± 1,0 pp.
  - Leads bearbeiten statt withdraw (bei sonst Regel ohne FT): +0,64 ± 0,38 d, −3,5 ± 0,9 pp. Gegen das Simulator-RCT
    (Einzelwahl, Bank danach: „start“ 7,2 pp konformer): Die Wirkung eines Punkts hängt davon ab, wer danach entscheidet.
- Das echte Potenzial fester Regeln: ≈ +7 pp (79,4 %) bei etwa Bankzeit (−0,6 ± 0,5 d, n.s.). Meine Schätzung vom 08.12. 20:05
  (+6 bis +9 pp) stimmt. Die Hochrechnung aus analyse4 (≈ +0,6 d / 78 % für „Regel ohne Fast Track“) lag nahe am Messwert
  (+0,26 d / 76,8 %).
- Revision 04 liegt auf der Linie zwischen den festen Regeln („Regel ohne FT, Leads bearbeiten“ → feste Regel: bei +1,23 d
  ≈ 69,4 %), nicht darüber. Passt zu „Vetos nicht gezielt“.
- Maßstab für die reine Conformance-Policy: 79,4 %. Im Kurztest wählte sie an Leads „start“ und nach V. „A_Accepted“; genau
  diese Wahlen sind hier (mit Regel danach) die weniger konformen. Folgt sie dem, landet sie eher unter 79 %.
- vergleich4.py/abwaegung4.png enthalten die festen Regeln (grün).

## 2026-12-09 02:10: Verbesserungspotenzial der Conformance – feste Regeln, reine Conformance-Policy, Revision 04 mit NB P80/P70 gestartet

Nutzerauftrag (nach der Frage „sagtest du nicht, die Conformance könnte stark angehoben werden?“): diese Läufe durchführen und
zusätzlich eine reine Conformance-Policy evaluieren, um das Optimierungspotenzial des PSP unabhängig von der Durchlaufzeit zu bestimmen.
Epistemische Filterung und Mittel/ERM je Option bleiben. „Erstmal gucken, was wirklich das Verbesserungspotenzial ist.“

| Variante | Entscheidungsregel | Erkenntnis |
|---|---|---|
| feste Regel ohne Fast Track | deterministisch | Referenz für das erreichbare Potenzial |
| Revision 04, P90 | q_D = 2 | schon gemessen (+1,23 d, 70,2 %) |
| Revision 04, P80 | q_D = 1 | strengere Nebenbedingung |
| Revision 04, P70 | q_D = 0 | sehr strenge Nebenbedingung |
| reine Conformance-Policy | min V_D | maximales Conformance-Potenzial des PSP |

- Feste Regeln (potenzial_20261209/regeln.py, tmux potenzial_regeln, ohne PSP, Aufbau F wie die feste Regel, Regel an jedem Besuch):
  - regel_ohne_ft: Nutzerreferenz (Konzept immer W_Complete application, sonst feste Regel).
  - senden_ohne_ft: nur die beiden Hebel des Bank-Soll-Modells (immer senden, nie Fast Track), sonst Bank. Prüft meine Schätzung
    „+6 bis +9 pp“ vom 08.12. 20:05.
  - ohne_ft_leads_start: wie regel_ohne_ft, aber Leads bearbeiten (laut Simulator-RCT 7,2 pp konformer je Wahl).
  - Nicht dabei: nach Vervollständigung immer „resume“ (RCT n.s., als feste Regel eine Endlosschleife).
  - Bewertung wie Revision 04 (Bank-Soll-Modell, dijkstra, gepaart gegen dieselbe Bank); die feste Regel läuft als Probe mit.
- Reine Conformance-Policy: cvd_policy.py (CVDPolicy), cvd_ol_run.py, cvd_ol_pipeline.py (Kopien, cv4_* bleiben unverändert).
  - Entscheidung: alle Optionen bei D sicher (S_D ≤ τ_D) → kleinstes V_D (Mittel oder ERM je Option); sonst Bank; Gleichstand → Bank.
    Die Zeit entscheidet nie (best_T nur im Audit). Sonst wie Revision 04 (Ziehungen, τ, q_D, first_only beim Nachlegen).
  - Tests: tests/test_cvd_policy.py 9 ok (+ 22 von Revision 04). Kurztest 3 Fälle: an Leads „start“ statt des schnelleren
    „withdraw“, beim Nachlegen senden, keine Ziehfehler.
- Reihenfolge (jeder PSP-Lauf füllt mit 2 × 14 Prozessen die CPU, parallel brächte nichts):
  - Rev 03 P90 läuft weiter (seit 01:45).
  - Die Rev-03-Läufe P50/P70/P80/P95 sind über leere Platzhalter zurückgestellt, damit das Potenzial zuerst kommt.
  - potenzial_20261209/kette5.sh (tmux potenzial_kette) wartet auf das Ende von cv4_kette. Dann: reine Conformance-Policy →
    Revision 04 NB P80 → NB P70 → Rev 03 P50/P70/P80/P95. Nach jedem Lauf vergleich4.py.
  - vergleich4.py kennt jetzt auch die festen Regeln und die reine Conformance-Policy (Familien „Feste Regel (Potenzial)“,
    „Conformance-Policy“).
- Erwartete Zeiten: feste Regeln ≈ 02:45, Rev 03 P90 ≈ 03:30, reine Conformance ≈ 05:15, NB P80 ≈ 07:00, NB P70 ≈ 08:45,
  Rev 03 Rest ≈ 15:30.

## 2026-12-09 01:50: ERGEBNIS Revision 04 online – +1,23 d gegen Bank bei −2,0 pp Konformität (n.s.); Fast Track am Konzept nur ausgedünnt, nicht gezielt (AUC 0,52)

- Lauf results/cv4_c90_12seeds_20261208: 12 Seeds × 200 Fälle, gepaart gegen die Bank, bewertet mit dem Bank-Soll-Modell (V3).
  - Fertig 01:45. Keine Ziehfehler, die Alignment-Notbremse hat nie gegriffen.
- Ergebnis (cv4_revision04_20261208/vergleich4.md, abwaegung4.png):

  | Arm | Zeitvorteil (d) | konform | Δ konform (pp) | Δ Abweichungen je Fall |
  |---|---|---|---|---|
  | Bank | 0 | 72,2 % | 0 | 0 |
  | feste Regel | +2,63 ± 0,37 | 52,6 % | −19,6 ± 1,1 | +0,319 ± 0,039 |
  | Revision 02 | +2,11 ± 0,48 | 54,5 % | −17,7 ± 0,8 | +0,287 ± 0,026 |
  | Revision 04 | +1,23 ± 0,49 | 70,2 % | −2,0 ± 1,2 | +0,029 ± 0,044 |

- Entscheidungen (6.331 bewertete):
  - Modus Zeit mit Nebenbedingung 97,3 %, nur T 1,0 %, nur D 1,7 %, Enthaltung 0,0 %.
  - Nebenbedingung verletzt in 19,7 %; Simulatorwahl geändert in 27,6 %.
- Ausgeführte Option je Punkt (gezogene Bankwahl in Klammern):
  - Nachlegen: O_Sent 100 % (92,4 %), Nebenbedingung verletzt 5,7 %.
  - Konzept: Fast Track A_Accepted 36,0 % (5,2 %), Nebenbedingung verletzt 64,0 %.
  - Nach Vervollständigung: A_Accepted 87,6 % (26,7 %), verletzt 11,8 %.
  - Leads: withdraw 95,1 % (79,4 %), verletzt 5,3 %.
  - Außerhalb des Konzept-Punkts also praktisch die feste Regel.
- Zielgenauigkeit am Konzept-Punkt (cv4_revision04_20261208/analyse4.md, analyse4_faelle.csv).
  - Vorgehen: je Fall gepaart mit demselben Fall im Regel-Arm (Fast Track für alle). Die Abweichungen der Regel-Fälle sind neu
    gerechnet (dijkstra). Prüfung: Regel +2,63 d / 52,6 % wie Referenz, Bank-Abweichungen zu 100 % gleich dem Lauf.

  | Gruppe (was Rev 04 am Konzept tat) | Anteil | Rev 04: Δ Zeit / Δ konform | Regel: Δ Zeit / Δ konform |
  |---|---|---|---|
  | Fast Track | 21 % | +3,00 d / −29,1 pp | +3,97 d / −27,2 pp |
  | Veto (Nebenbedingung verletzt) | 37 % | +0,05 d / +9,6 pp | +3,90 d / −33,8 pp |
  | kein Konzept-Punkt | 41 % | +1,42 d / +1,5 pp | +0,88 d / −2,7 pp |

  - In den durchgelassenen Fällen kostet der Fast Track so viel Konformität wie unter der Regel.
  - Die vetoierten Fälle wären unter der Regel kaum riskanter gewesen: −33,8 gegen −27,2 pp, Unterschied −6,6 ± 3,7 pp.
  - AUC von V_D(A_Accepted) für „unter der Regel nicht konform“ 0,524 (μ_D 0,528, Differenz der V_D 0,502): Die D-Vorhersage ordnet
    die Fälle nicht.
  - Die Vorhersage überschätzt D: μ_D(A_Accepted) 1,50–1,69 gegen realisiert 1,09–1,22. V_D(A_Accepted) liegt im Mittel bei 1,9–2,3,
    die Schwelle q = 2 schneidet mitten hindurch. Folge: hohe Vetoquote, die praktisch zufällig auf die Fälle fällt.
- Deutung:
  - Revision 04 liegt auf der Linie zwischen „am Konzept nie Fast Track, sonst Regel“ und der festen Regel.
  - Diesen Punkt erreicht auch eine feste Zufallsregel mit ≈ 36 % Fast Track am Konzept (gefolgert aus AUC ≈ 0,5, nicht gelaufen).
  - Die Abwägung kommt aus der Vetoquote, nicht aus fallgenauer Auswahl.
  - Grobe Hochrechnung aus den Gruppenwerten (kein Lauf): „am Konzept nie Fast Track, sonst Regel“ ≈ +0,6 d bei ≈ 78 % konform,
    passt zum Spielraum des Bank-Soll-Modells (+6–9 pp).
- vergleich4.py: Die Punkttabelle scheiterte an itertuples mit Spaltennamen mit „|“ (KeyError). Behoben, neu gerechnet.
- Rev-03-Kette läuft seit 01:45 (P90, P50, P70, P80, P95), je ≈ 1 h 50, Ende ≈ 11 Uhr. Danach rechnet kette4.sh vergleich4.py neu.

## 2026-12-09 00:05: Lauf Revision 04 hängt im GLPK-Simplex des Alignments; exaktes Dijkstra ohne LP liefert identische Abweichungen, 5–7× schneller

- Seed 0 von cv4_c90_12seeds_20261208 hängt seit 23:04 an einer Entscheidung.
  - gdb: Alle Stack-Proben liegen in glp_simplex/spx_primal (cvxopt). pm4py nutzt GLPK in der LP-Heuristik des state-equation A*.
  - Speicher seit über 30 min konstant aufs Kilobyte: wahrscheinlich zykelt ein einzelnes LP.
  - pm4pys Zeitlimit wird nur zwischen zwei LPs geprüft und greift daher nicht.
- Prüfung der Alternativen (cv4_revision04_20261208/loeser_pruefung*.md). Testsätze:
  - 1.132 verschiedene simulierte vollständige Spuren (cv_olsv, Bank- und Policy-Arm, 12 Seeds);
  - 600 Stress-Spuren mit verdoppelten, vertauschten und eingefügten Events und wiederholten Schleifen, bis 108 Events, mittleres D 15.

  | Variante | Ergebnis |
  |---|---|
  | scipy-Löser statt GLPK | um Größenordnungen langsamer (> 10 min statt 12 s), verworfen |
  | dijkstra_less_memory | in 2 von 1.132 Spuren zu hohe Kosten (5 statt 3, 7 statt 5; nicht optimal), verworfen |
  | dijkstra_no_heuristics | in allen 1.732 Spuren dieselben Abweichungen wie A* mit GLPK |

- Laufzeit dijkstra_no_heuristics gegen A* mit GLPK:
  - simuliert: Median 0,004 gegen 0,031 s, Maximum 0,09 gegen 1,2 s;
  - Stress: Median 0,026 gegen 0,13 s, Maximum 0,16 gegen 5,3 s.
  - Ohne LP kann kein Simplex hängen, und pm4pys Zeitlimit greift in der Schleife.
- Panne: Der erste Test lief ohne Thread-Begrenzung (BLAS), dazu blieben 8 verwaiste Worker zurück. Die Maschine war etwa 20 min
  überlastet (Last ~260), bis 00:01. Am Lauf ändert das nur die Laufzeit, nicht die Ergebnisse.
- Stand der Seeds: Seed 1 fertig (+0,59 d, 75,5 % gegen 74,0 % konform, ein Seed), Seed 2 läuft.
- 00:07, mit Freigabe des Nutzers: Lauf abgebrochen, Ordner in cv4_c90_12seeds_20261208_abgebrochen_glpk umbenannt (Seeds 1 und 2
  fertig, nur zur Ansicht).
- konformanz_policy.abweichungen rechnet ab jetzt mit dijkstra_no_heuristics.
  - Notbremse ZEITLIMIT_ALIGNMENT 120 s: AlignmentZeitlimit führt im Lauf zu einem Ziehfehler, die Bank entscheidet, im Audit
    gezählt. Gilt auch für die späteren Rev-03-Läufe.
  - Gegenprobe: 1.132 von 1.132 gespeicherten A*-Werten gleich; die Notbremse greift.
- 00:08: Neustart der Kette (tmux cv4_kette).
  - Seed 0 läuft über die alte Hängestelle hinaus.
  - Median je Entscheidung 1,9 s statt 3,6 s, keine Ziehfehler.
  - Erwartete Dauer etwa 1 h 50 (≈ 500 Entscheidungen je Seed, 2 parallel); Rev 03 danach je ≈ 1 h 50.

## 2026-12-08 23:05: Kalibrierung mit Bank-Soll-Modell fertig; Vorschau Revision 04 – praktisch feste Regel mit Veto gegen 2/3 der Konzept-Fast-Tracks

Kalibrierung (cv3_revision03_20261208/kalibrierung.md, 1.200 Entscheidungen, davon 200 mit Referenzziehungen):
- τ_T 0,1405: gleich Revision 02, die T-Ziehungen sind identisch (400 Optionen, 0,0 d).
- τ_D 0,4322 (Revision 02: 0,4255).
- Akzeptanz ≈ 100 %, Abdeckung 0,997–0,999: Der Filter trennt weiterhin nicht.
- Das PSP überschätzt die Abweichungen gegen die Historie (gewählte Option, Referenzziehungen, μ_D − D_hist):

  | Punkt | μ_D − D_hist |
  |---|---|
  | Nachlegen | +0,73 ± 0,11 |
  | Konzept | +0,42 ± 0,20 |
  | nach V. | +0,51 ± 0,22 |
  | Leads | +0,39 ± 0,16 |

  Folge für Revision 04: Geprüft wird V_D (meist ERM, also noch höher) gegen das P90 realisierter Werte (2). Vetos fallen daher
  eher zu häufig aus.
- q_crit von Revision 03 (nur noch Vergleich), P90 je Punkt: 2,49 / 1,82 / 1,32 / 1,27.
- Anteil der Entscheidungen, bei denen best_D ≠ best_T: Konzept 98 %, Leads 44 %, nach V. 31 %, Nachlegen 2 %.

Vorschau Revision 04 (cv4_revision04_20261208/vorschau.md): offline, 300 historische Entscheidungen je Punkt, τ wie oben, q = 2.
- Modi: Zeit + Nebenbedingung 98–99 %; nur T und nur D je ≤ 1,3 %; Enthaltung 0 %; Gleichstand 0 %.
- Nebenbedingung verletzt: Konzept 67 %, sonst 5–7 %.
- Wahl je Punkt (in Klammern historisch):
  - Nachlegen: O_Sent 100 % (90 %).
  - Konzept: W_Complete 67 %, Fast Track 33 % (Fast Track historisch 12 %).
  - nach V.: A_Accepted 93 % (41 %).
  - Leads: withdraw 94 % (83 %).
- Die zeitbeste Option ist zu 98–99 % die Option der festen Regel (O_Sent / A_Accepted / A_Accepted / withdraw). Revision 04 ist hier
  also praktisch die feste Regel mit Veto gegen 2/3 der Konzept-Fast-Tracks.
- Offline-Sensitivität: D ist ganzzahlig. Die Perzentile ergeben nur q = 0 (P70), 1 (P80), 2 (P90) und 4 (P95).
  - q ≤ 1: fast reine Conformance-Optimierung (Konzept 100 % Veto, Leads 94 %, nach V. 78 %).
  - q = 4: fast nie ein Veto (≈ Regel).
  - P90 ist damit die einzige Zwischenstufe.
- Grobe Erwartung aus der Zerlegung von Revision 03: zwischen der Regel (+2,63 d, 52,6 % konform) und „Konzept immer schützen“
  (≈ +1,4 d, ≈ 73 %).
  - Würden die 2/3 zufällig gewählt: ≈ +1,8 d / ≈ 66 %.
  - Besser, wenn das PSP die Fälle mit späterem A_Incomplete trifft.
- Online-Lauf NB P90 seit 23:01 (results/cv4_c90_12seeds_20261208).

## 2026-12-08 22:56: Revision 04 gestartet – ohne Bankmodell, Entscheidungsberechtigung je Zielgröße, Zeit mit Conformance-Nebenbedingung

Nutzerspezifikation (eingefügter Text, 2026-12-08 spätabends), ersetzt Revision 03:
- Kein Bankmodell, keine vorgelagerte globale Zielpriorisierung.
- Epistemische Sicherheit weiter je Option und Ziel (S_T ≤ τ_T, S_D ≤ τ_D). Neu: Ein Ziel darf nur entscheiden, wenn beide
  Optionen dort sicher sind (can_T, can_D). Keine Option wird mehr ganz ausgeschlossen.
- Modi: beide Ziele → Zeit mit Nebenbedingung; nur T → nur Zeit; nur D → nur Conformance; keins → Bank.
- Nebenbedingung: zeitbeste Option a_T, wenn V_D(a_T) ≤ q_D,hist(p), sonst die Option mit dem kleinsten V_D.
  - q_D,hist = historisches P90 der Abweichungen vollständiger Fälle des Trainingslogs; 2 an allen Punkten.
  - V_D = Mittel oder ERM je Option (ERM-Schalter unverändert, γ 0,2).
- Gleichstand in V_T → V_D als zweites Kriterium (falls D entscheiden darf), sonst Bank.
- Eigene Präzisierung: Gleichstand in V_D nach verletzter Nebenbedingung → V_T als zweites Kriterium (selten).

Umsetzung (Revision 02/03 unverändert):
- policies/uncertainty_policy/cv4_policy.py, cv4_ol_run.py, cv4_ol_pipeline.py.
- tests/test_cv4_policy.py: 22 ok, darunter das Beispiel aus Abschnitt 5 der Spezifikation (A 15 d / 2,8, B 22 d / 1,4 → B).
  cv2/cv3-Tests weiter ok. Der Test-Runner kann jetzt mehrere parametrize-Namen.
- τ_T/τ_D aus der Rev-03-Kalibrierung (Verfahren von Revision 02 mit dem Bank-Soll-Modell, unabhängig von der Entscheidungsregel).
- Skripte in results_100k/cv4_revision04_20261208/:
  - vorschau.py: offline auf den 1.192 historischen Entscheidungen, mit Offline-Sensitivität der Nebenbedingung P70/80/90/95;
  - vergleich4.py;
  - kette4.sh.
- Online-Probe mit 3 Fällen (τ von Revision 02): 10 Entscheidungen, alle im Modus Zeit + Nebenbedingung.
  - Konzept: Fast Track 1× erlaubt (V_D 1,82), 2× abgelehnt (V_D 2,40 bzw. 2,58 > 2).
  - Nachlegen: immer O_Sent (O_Create Offer V_D 2,4–3,3).
  - ERM bei T für 95 %, bei D für 80 % der Optionen.

Reihenfolge:
- Rev-03-Online-Läufe zurückgestellt: leere Platzhalterordner, die die Rev-03-Kette überspringt. Deren Kalibrierung läuft zu Ende.
- tmux cv4_kette: wartet auf die Kalibrierung, dann Vorschau, NB P90 (12 × 200, ≈ 1 h 40), vergleich4.
- Danach die Rev-03-Läufe P90, P50, P70, P80, P95 (≈ 8 h) als Vergleich.

## 2026-12-08 21:16: Revision 03 gestartet – kritisch = Perzentil der vorhergesagten R, PSP-Wahl immer durchsetzen (Bank-Soll-Modell)

Nutzerentscheidung (eingefügter Text, 2026-12-08 abends), beide Änderungen gegenüber Revision 02 ausdrücklich gewollt:
- Kritische Entscheidung: R_i = max über die sicheren Optionen von μ_D (ganzer Fall). Modus D (Abweichungen minimieren), wenn
  R > q_crit(p), sonst Modus T. q_crit(p) = Perzentil (Hauptlauf P90) von R über historische, ungesehene Entscheidungen.
- ERM-Schalter unverändert über das historische P90 der realisierten Werte (q_D = 2 auch mit dem neuen Modell).
- Beide Optionen sicher → beste Option durchsetzen, auch wenn sie der Bankprognose entspricht. Weniger als zwei sichere
  Optionen oder Gleichstand → Bank. Bankmodell nur noch Prognose und Auswertung; gezogene Simulatorwahl bleibt der Policy unbekannt.
- Danach Sensitivität P50, P70, P80, P95.

Umsetzung (Revision 02 unverändert):
- policies/uncertainty_policy/cv3_policy.py, cv3_ol_run.py, cv3_ol_pipeline.py.
- Tests: tests/test_cv3_policy.py (10 ok, cv2-Tests weiter 10 ok), Runner ohne pytest in tests/ohne_pytest/.
- Skripte: results_100k/cv3_revision03_20261208/ (vorbereitung, kalibrierung, vergleich, kette.sh).

Vorbereitung (vorbereitung.md):
- q_D = 2 an allen Punkten (mittleres D 0,61–0,65).
- Bank-Arm (cv_olsv-Ereignisse, 12 Seeds) neu bewertet: 72,2 % konform, 0,626 Abw./Fall.
- Für q_crit 300 Entscheidungen je Punkt: 50 Kalibrierfälle + 250 weitere aus den ungesehenen Testfällen (Saat 20261209).
  Abweichung von der Vorlage (nur Kalibrierfälle): Bei 50 wäre P95 der drittgrößte Wert.

Tests:
- Kalibrierung mit 8 Entscheidungen: T-Ziehungen identisch mit Revision 02 (0,0 d).
- Das PSP sieht die Regeln des neuen Modells (Mittel über diese 8 Entscheidungen, vorläufig):
  - Nachlegen: O_Create Offer μ_D 2,31 gegen O_Sent 0,78 (RCT-Wahrheit +1,41).
  - Konzept: A_Accepted 1,67 gegen W_Complete application 0,98 (Wahrheit +0,52).
- Online-Probe mit 3 Fällen (Platzhalter q_crit 1,0) lief fehlerfrei. Ein gezogener Konzept-Fast-Track und ein gezogenes Angebot vor dem Versand wurden durch das Durchsetzen abgewendet.

Kette (tmux cv3_kette, Fortschritt cv3_revision03_20261208/verlauf.md):
- volle Kalibrierung (≈ 90 min), dann P90 → P50 → P70 → P80 → P95, je 12 Seeds × 200 (≈ 1 h 40 je Lauf).
- vergleich.py nach jedem Lauf (vergleich.md, abwaegung.png).

## 2026-12-08 20:05: Neues Bank-Soll-Modell BPIC17_ToBe_bank.bpmn – Policy kann Conformance jetzt bewegen (≈ +6–9 pp gegen Bank, Zeit-Policies −20 pp)

Nutzerauftrag: Das Modell soll so angepasst werden, dass die Policy Conformance bewirken kann, nicht zu viel und nicht zu wenig. Es soll realistisch bleiben, die Bank nicht komplett unkonform machen und möglichst dem Wunschprozess der Bank entsprechen.
Dateien: `prozessmodell_bank_20261208/` mit modell_bank.py, erkunden.py, bewerten.py, pruefen.py sowie modell.md, bewertung.md, pruefen.md und varianten/V0–V5.
Neue Datei process_models/BPIC17_ToBe_bank.bpmn (+ .png). BPIC17_ToBe_angepasst.bpmn ist unverändert.
- Regeln (V3):
  - R1 „erst senden, dann nächstes Angebot“: Keine unversendete Variante vor dem Versand. Das nimmt die 11-20-Entscheidung zurück.
  - C2 „Fast Track nur für vollständige Anträge“: Annahme ohne Vervollständigung kostet 1 Abweichung, wenn später Unterlagen nachgefordert werden.
  - Projektion, Simulator und die Punkte nach Vervollständigung und Leads bleiben neutral.
- Messung:
  - Echter Log 82,4 → 72,6 % konform, Bank-Arm 78,6 → 72,2 %.
  - Zeit-Policies: Regel 71,6 → 52,6 % (−19,6 pp gegen Bank), olsv/olsvcf/tlsvk/cv2 ≈ 53–55 %, cv_zztf1 25,8 %.
  - RCT je Wahl: Variante +1,41 Abweichungen (−72 pp konform); Fast Track +0,52 (−18,6 pp, 53–59 % brauchen später Unterlagen); nach V. n.s.
  - Spielraum einer Conformance-Policy (immer senden, kein Fast Track): ≈ +6 bis +9 pp gegen die Bank, dazu ein Zielkonflikt mit der Zeit am Konzept-Punkt.
- Prüfung: Alle Anstiege im Bank-Arm gehen auf die Regelmuster zurück. Im echten Log bleiben 4 Grenzfälle (Fast Track, dann Abbruch während der Prüfung).
- Verworfen:
  - V1 (nur R1): kein Zielkonflikt.
  - V2 (nur C2): Spielraum ≈ +1–3 pp.
  - V4 (Vervollständigung immer Pflicht): Regel −43 pp.
  - V5 (+ kein Lead-Anruf): Bank 63,6 %, Regel unglaubwürdig.
- Grenzen: Die Wirkung ist je Punkt konstant (T-Learner schlägt nirgends die beste feste Option). Für Läufe sind q_D, Referenz und der PSP-D-Pfad noch nicht umgestellt.
- 20:20 (qd_neu.md): q_D bleibt mit dem neuen Modell an allen Punkten 2. Das mittlere historische D steigt von 0,45 auf 0,62–0,65.
  - Revision 02 schaltet nur bei μ_D > q_D in den D-Modus. Der Fast-Track-Aufschlag (+0,5) bleibt darunter, also würde die Policy weiter den Fast Track wählen.
  - Erwartung wie in der Nachauswertung: cv2 ≈ 54–55 % konform (−17,7 pp gegen Bank), Zeitvorteil unverändert.
  - Für einen Conformance-Gewinn braucht es eine Policy, die D tatsächlich optimiert oder gewichtet.
  - D-Werte der gespeicherten Kalibrier-Ziehungen sind mit dem alten Modell gerechnet (keine Tokens gespeichert) → τ_D bräuchte einen neuen Kalibrierlauf (≈ 65 min).
- 20:35 (prozessmodell_bank_20261208/zerlegung_cv2.md): cv2 gegen Bank, je Fall gepaart, nach Eingriffsart zerlegt.
  - Fälle mit Fast Track am Konzept (48,8 %): +3,16 d, konform −8,6 pp (altes Modell) bzw. −33,0 pp (neues Modell). Das sind +1,54 d und −16,1 pp der Summe.
  - Fälle nur mit Annahme nach V. (24,7 %): +1,62 d, −5,9 bzw. −6,7 pp (+0,40 d / −1,7 pp).
  - Sonst (26,4 %): +0,64 d, ±0 pp.
  - Schätzung für eine Schwelle, die nur den Fast Track abschaltet: ≈ +1,0–1,2 d, ≈ −4 pp gegen Bank (≈ 68 %) statt +2,1 d / −17,7 pp.
  - Über Bankniveau kommt Revision 02 nicht: Der Hebel liegt in den Minderheitswahlen der Bank (Varianten, Fast Track). Die sagt das Bankmodell nie voraus, also greift die Policy dort nie ein.
- 20:55 (cv2-Audit, seed*/online/audit/decisions.json, altes Prozessmodell): vorhergesagtes max μ_D der sicheren Optionen je Entscheidung.
  - Median 0,91 / 0,89 / 1,06 / 0,86 (Leads / Konzept / Nachlegen / nach V.), P90 1,06 / 1,06 / 1,42 / 1,84; Anteil > q_D = 2: 0 / 0,2 / 5,2 / 5,2 %.
  - Grund für nur 2,8 % D-Modus: Revision 02 vergleicht einen Mittelwert über 300 Ziehungen mit dem P90 einzelner realisierter Fälle. Für „kritisch = oberste X %“ muss das Perzentil über die vorhergesagten μ_D gebildet werden.
  - Optionsunterschied |Δμ_D| im Median 0,11 / 0,09 / 0,32 / 0,08 → an Leads und nach V. kaum D-Unterschied zwischen den Optionen.

## 2026-12-08 19:30: Spielraum für Conformance im BPIC17-Simulator (Aufbau F) – Bank liegt nahe am Optimum, ≈ −0,04 Abw./Fall (+2 pp) möglich

Nutzerfrage: „Ist an Conformance überhaupt so viel zu rütteln?“ Skript `konformanz_spielraum_20261208/spielraum.py`, Ausgaben spielraum.md, arme_je_seed.csv, zuege.csv, rct_effekte.csv.
Grundlage: 8.642 Spuren gegen BPIC17_ToBe_angepasst.bpmn ausgerichtet; Bank-Abweichungen stimmen mit cases.csv überein.
- Arme (12 Seeds × 200, gepaart): Bank 0,505 Abw./Fall bzw. 78,6 % konform. Jede Zeit-Policy liegt darunter:
  - Regel +0,113 (−7,0 pp)
  - olsv +0,119
  - olsvcf +0,097
  - tlsvk +0,087
  - cv_zztf1 +0,196 (−10,8 pp)
  - cv_olsv +0,075
  - cv2 +0,080
- Züge im Bank-Arm: fast nur Angebots-, Rückgabe- und Validierungsschleifen. Beispiele je Fall:
  - −O_Returned 0,084
  - +O_Created nach O_Create Offer 0,055
  - +O_Returned nach A_Validating 0,05
  - +O_Create Offer nach A_Incomplete 0,046
  - +O_Cancelled 0,05
  Diese Züge liegen nicht an den Wahlpunkten. Der Regel-Arm hat zusätzlich +A_Accepted nach A_Concept (0,021 statt 0,001) und +W_Complete application nach A_Accepted (0,029 statt 0,002). Das sind direkte Folgen von A_Accepted am Konzept-Punkt.
- Simulator-RCT (26.400 Fälle, Option 50/50, Ergebnis = Abweichungen des ganzen Falls):
  - Nachlegen: Senden statt Nachlegen −0,302 ± 0,016 Abw. (+15,6 pp konform), dabei −1,75 d.
  - Leads: withdraw −0,081 ± 0,021 (+3,3 pp), −1,70 d.
  - Konzept: A_Accepted +0,056 ± 0,028 (−2,2 pp), aber −4,22 d.
  - nach V.: A_Accepted +0,020 ± 0,022 (n.s.), −2,56 d.
  → Zielkonflikt Zeit gegen Conformance nur an Konzept und nach V.
- Zielgruppenwahl: T-Learner (LightGBM, Bankmodell-Merkmale, Cross-Fitting, IPW) ist an allen Punkten schlechter als die beste feste Option (−0,036 / −0,004 / −0,003 / −0,039) → keine nutzbare Heterogenität.
- Die Bank wählt mehrheitlich schon die konformere Option: Nachlegen 91,5 % Senden, Leads 79 % withdraw, Konzept 94,5 % weiter vervollständigen, nach V. 74 % resume.
  Obergrenze mit fester bester Option (additiv aus RCT-Effekten): −0,040 Abw./Fall (0,505 → ≈ 0,465) bzw. ≈ +2 pp konform (78,6 → ≈ 80,6 %). Davon Nachlegen 0,025, Leads 0,010.
- Vorbehalt: Das additive RCT-Modell sagt für den Regel-Arm ≈ +0,01 voraus, gemessen sind +0,113 ± 0,036. Die Punkteffekte hängen also davon ab, wer stromabwärts entscheidet. Belastbar wäre erst ein direkter Lauf „konformste feste Policy“: Senden, withdraw, Bank an Konzept/nach V. Dieser Lauf ist nicht gestartet.
- Gegenwelt v3 (injizierte Effekte): dort +4,4 pp möglich, weil Effekte eingebaut waren. Der echte Log liegt mit 80,6 % konform nahe am Bank-Arm.

## 2026-12-08 18:55: ERGEBNIS Revision 02 online – +2,11 d gegen Bank; Altpolicy cv_olsv n.s. (−0,27), Regel 0,52 d vorn (1,9 SE)

`cv2_olsv_12seeds_20261208/summary_all.md` + `cv2_revision02_20261208/online_ergebnis.md`, online_entscheidungen.csv.
12 Seeds × 200 Fälle, Aufbau F, Bank-Arm aus cv_olsv. Laufzeit 17:07–18:47, keine Quellen während des Laufs geändert.
- **+2,11 ± 0,48 d gegen Bank.** Abweichungen +0,080 ± 0,024 (konform 78,6 → 72,8 %). P90 37,5 → 33,9 d, P95 45,2 → 43,1 d.
- Gepaart auf denselben Seeds:
  - gegen Altpolicy cv_olsv: −0,27 ± 0,21 d, Abweichungen +0,005 ± 0,027 → beides n.s.
  - gegen cv_zztf1: +0,76 ± 0,31 d schneller, −0,116 Abweichungen.
  - hinter fester Regel 0,52 ± 0,28, olsv_fest300 0,34 ± 0,31, olsvcf 0,52 ± 0,34, tlsvk 0,49 ± 0,31.
- Entscheidungen (5.730): Eingriff 32 %, wie Bankprognose 66 %, Enthaltung 2,3 % (unsichere Optionen 1,3 %), Modus D 2,8 %, ERM T 92 % / D 74 % der Optionen.
  Bankprognose falsch in 10,5 % (Leads 20,6 %, nach V. 11 %, Nachlegen 6,7 %, Konzept 5,4 %).
- Je Punkt (Eingriff / ausgeführt Regeloption):
  - Nachlegen 0,4 % / 93 %
  - Konzept 98 % / 98 %
  - nach V. 89 % / 91 %
  - Leads 0,1 % / 79 %
  Das PSP will zu 93–99 % die Regeloption.
- Rückstand zur Regel, zerlegt mit den Simulator-Wahrheitseffekten je Entscheidung (Konzept 2,79, nach V. 2,40, Nachlegen 1,55, Leads 1,32 d):
  - erwartet 0,37 d je Fall (gemessen 0,52 ± 0,28). Davon Leads 0,17, Nachlegen 0,11, nach V. 0,07, Konzept 0,03.
  - 463 der 556 Nicht-Regel-Ausführungen sind gewollte Prognosefehler: Bankmodell sagt Regel, PSP will Regel, Simulator zieht die andere Option.
  - 46 sind Enthaltungen, 11 Eingriffe gegen die Regel.
  - Altpolicy cv_olsv: erwartet 0,24. Die neue Regel gewinnt an Konzept/nach V. (mehr Regel ausgeführt) und verliert an Leads/Nachlegen (kein Eingriff, weil Prognose = Regel).
- Fazit: Der Filter ist praktisch offen (siehe 17:15), ERM ändert kaum Präferenzen. Das Ergebnis bestimmen PSP-Präferenz und Bankprognose.
  Der Prognosefehler des Bankmodells kostet etwa 0,28 d je Fall gegen die Regel.

## 2026-12-08 17:15: Revision 02 – Kalibrierung fertig: τ_T 0,141, τ_D 0,425; Filter trennt nicht (Abdeckung ≈ 100 % bei jedem S)

`cv2_revision02_20261208/kalibrierung.md/.json/_optionen.csv`: 200 Entscheidungen, 400 Optionen, Referenz K_ref 50 × J_ref 100, gekoppelt (CRN),
Decoder-Maske je Job per Prüfsumme identisch zur produktiven. Laufzeit 65 min mit 28 Prozessen.
- T (±10 %): Abdeckung der Referenz-Maskenmittel im Mittel 0,999, Minimum 0,94, keine Option unter 0,75. Jede Schwelle erfüllt das Ziel.
  Deshalb τ_T = größtes beobachtetes S = 0,141. Validierung: 99,4 % freigegeben, Abdeckung 0,999.
- D (±0,25): Abdeckung 0,997, Minimum 0,62 (eine Konzept-Option, 1 %). τ_D = 0,425; Validierung 100 % freigegeben, Abdeckung 0,995.
- Grund: Die Toleranz ist weit gegen die epistemische Streuung.
  - T: Varianz der Maskenmittel (Split-Half) 0,052 ± 0,009 d² (SD 0,23 d ≈ 1 % von μ) gegen ±2,18 d halbe Breite.
  - D: 0,0009 (SD 0,03) gegen ±0,25.
  - Das gekoppelte Restrauschen beträgt 0,17 d; unabhängig gezogen wären es 1,34 d. Bei D sind es 0,025 statt 0,153.
  - Die Abdeckung ist über K_ref 10 bis 50 flach.
  → Die Masken verschieben μ messbar (> 0), aber weit unterhalb jeder Toleranz. S aus 10 × 30 sagt die Abdeckung nicht vorher.
- PSP gegen Historie (genommene Option, Referenzziehungen):
  - T: Abweichung −2,3 / −1,5 / +2,1 / −0,1 d, alle n.s. T_hist ≤ P90_T in 94 / 86 / 96 / 90 % der Fälle → P90_T ist ordentlich kalibriert.
  - D: um +0,61 / +0,47 / +0,52 / +0,40 Abweichungen je Fall zu hoch (jeweils 3–6 SE). Daher P90_D > q_D bei 58–80 % der Optionen → ERM für D wird oft durch den D-Bias ausgelöst.
- Replay mit kalibrierten τ (replay_kalibriert.md, 5.786 Zustände cv_olsv):
  - Enthaltung 2,4 % (Nachlegen 3,5 %, Konzept 1,6 %, nach V. 3,2 %, Leads 1,1 %).
  - Eingriffe 0,6 / 98,2 / 82,4 / 0 %; sonst wie τ = ∞.
- Online-Lauf `results/cv2_olsv_12seeds_20261208` gestartet 17:07 (tmux cv2_online, 2 Seeds parallel × 14 Prozesse).

## 2026-12-08 16:05: CV/ERM Revision 02 (Nutzerspezifikation) – Vorbereitung, Abnahmetests, Offline-Replay; Kalibrierung und 12 Seeds laufen

Die Spezifikation stammt vom Nutzer (PDF „online_lauf_cv_olsv_ueberarbeitet.pdf“, Antworten 12-08). Die Kernpunkte:
- Ein eigenes Bankmodell (XGBoost je Punkt) gibt die prognostizierte Bankwahl. Die Policy vergleicht ihre Präferenz damit. Bei NO_OVERRIDE bleibt die gezogene Simulatorwahl; ein Prognosefehler ist gewollt.
- Epistemischer Filter je Option: S_T ≤ τ_T und S_D ≤ τ_D, kalibriert auf 75 % Abdeckung der Referenz-Maskenmittel (±10 % bzw. ±0,25). Sind weniger als zwei Optionen sicher, enthält sich die Policy.
- ERM je Option und Ziel, wenn P90 > historisches P90 q(p), sonst Mittel.
- Modus D, wenn ein sicheres μ_D > q_D(p) ist, sonst T.

Code (nur neue Dateien; cv_* und psp_model/grouped_dropout bleiben unverändert, weil laurens_1tf1_ep15_ol11 Prüfsummen hält):
- policies/uncertainty_policy/cv2_policy.py, cv2_ol_run.py, cv2_ol_pipeline.py
- tests/test_cv2_policy.py: 10 Abnahmetests aus Abschnitt 11, alle grün.
- Skripte in results_100k/cv2_revision02_20261208/: vorbereitung.py, kalibrierung.py, replay.py, vergleich.py.

Vorbereitung (echter Log, Training ohne die 6.301 Testfälle; 99.825 relevante Besuche, 80.035 davon im Training):
- q_D = 2 an allen vier Punkten. Das historische Mittel von D liegt bei ≈ 0,45; 4–5 % der Besuche liegen genau auf q_D.
- q_T = 31,0 (Nachlegen), 35,8 (Konzept), 36,5 (nach Vervollst.), 36,3 (Leads) Tage.
- Das Bankmodell ist gut kalibriert (Zuverlässigkeitsdiagramm nahe der Diagonale), trennt aber kaum: AUC 0,62 / 0,55 / 0,79 / 0,65, Brier nur knapp unter dem Prior außer nach Vervollst. (0,165 gegen 0,215). Seine Wahl ist fast immer die Mehrheitsoption.
- 200 Kalibrierfälle (50 je Punkt, 30 + 20) wurden aus den Testfällen genommen; Restliste testfaelle_rest.json.

Offline-Replay auf den 5.786 Zuständen von cv_olsv, τ = ∞ (alle sicher) – replay_alle_sicher.md:
- Das PSP will zu 94–100 % die Regeloption.
- Das Bankmodell sagt an Leads und Nachlegen zu 100 % die Regeloption voraus. Dort greift die Policy praktisch nie ein (0 / 0,6 %; Altpolicy 92 / 76 %). Zieht die Bank dort die andere Option (Leads ~22 %, Nachlegen ~6 %), bleibt das so.
- Konzept 99,8 % Eingriff, nach Vervollst. 85 %.
- ERM für T bei 86–100 % der Optionen (PSP-P90 > q_T), für D bei ~70–76 %. Modus D in 2 % der Entscheidungen.
- ERM nur bei einer von zwei Optionen in 12,8 % der Entscheidungen; dreht die Präferenz nur in 0,7 % davon.
- Erwartung: Gegen die Altpolicy fehlen die Gewinne an Leads und Nachlegen.

Kalibrierungstest (4 Entscheidungen, J_ref 300): Die gekoppelte Referenz hat Restrauschen 0,09 d je Maskenmittel; unabhängig gezogen wären es 0,77 d, bei einer Toleranz von ±2,15 d. Deshalb läuft J_ref 100.
Ein Fund aus dem Test: Eine 60-Satz-Sitzung erzeugt eine andere Decoder-Maske als die produktive 10-Satz-Sitzung. Behoben per Patch, der die Decoder-Maske immer in der 10-Satz-Form erzeugt; Prüfsumme je Job (kontrolle.json).
Laufend: tmux cv2_kalibrierung (200 Entscheidungen, 28 Prozesse), danach automatisch tmux cv2_online (launch_cv2/launch.sh; Policy-Arm, 2 Seeds parallel, Bank-Arm aus cv_olsv übernommen).

## 2026-12-08 14:10: Masken-Probe olsv – Maske je k (ganzes Teilnetz) ändert nichts, Masken streuen nicht über das Ziehungsrauschen

`masken_probe_olsv_20261208/` (probe.py, ergebnis.md, ergebnisse.csv): Nutzerfrage „wieso nicht im T-Learner eine Maske wieder pro k?“.
48 Entscheidungen aus cv_olsv (Seeds 0/1, je Punkt 12), gleiche Saat und Netze wie im Lauf, K 10 × J 30, drei Decoder-Maskenmodi.
- Gültig: Modus shared reproduziert die gespeicherten Ziehungen exakt (T, D, T_roh 96/96).
- U_epi,T (korrigiert) Median 0 in allen Modi (shared / per_suffix / per_position: Mittel 1,21 / 1,45 / 1,25 d², Anteil 0: 53/53/56 %);
  CV_epi,T > 0,3 nie; Ausschluss 2–3 % (nur über D). Roh-Streuung der Maskenmittel / Rauschboden U_alea/J: Median 0,90 (unter H0 ≈ 0,9),
  p < 0,05 bei 7 / 12 / 7 % der Optionen (5 % erwartet) → die Dropout-Masken (Rate 0,1) verschieben die mittlere Restzeit kaum messbar;
  epistemische SD je Arm ≲ 0,7 d gegen ~14 d Fallstreuung. Der blinde CV-Filter liegt nicht an der gemeinsamen Decoder-Maske.
- Entscheidungen: per_suffix 40/48 wie shared (bank_best 9 statt 5), per_position 44/48 – Unterschiede = Ziehungsrauschen.
- Folgerung für den Nutzerentwurf (Bank nur bei zu hoher epistemischer Unsicherheit aller Arme): mit J 30 und unabhängigen Zufallszahlen
  je Maske nicht messbar. Hebel: gleiche Zufallszahlen über alle Masken (Rauschen hebt sich in Maskendifferenzen auf; Opt-in-Änderung
  in psp_model/grouped_dropout nötig) oder viel größeres J. Höhere Dropout-Rate nur beim Ziehen würde das Modell verändern.

## 2026-12-08 13:25: ERGEBNIS CV/ERM mit 8 olsv-Netzen – +2,39 d gegen Bank, 1,0 d besser als cv_zztf1, Regel n.s. vorn

`cv_olsv_12seeds_20261208/summary_all.md` (12 Seeds × 200, Bank-Arm identisch zu f_zwoelf und cv_zztf1, keine geänderten Quellen):
- **+2,39 ± 0,41 d gegen Bank**; Abweichungen +0,075 ± 0,032 (78,6 → 74,0 % konform). cv_zztf1 +1,36 / +0,196.
- Gepaart (gleiche Seeds): **vs cv_zztf1 +1,03 ± 0,30 d schneller, −0,121 ± 0,022 Abweichungen**; hinter Regel 0,24 ± 0,24, olsv_fest300
  0,07 ± 0,26, olsvcf 0,25 ± 0,29, tlsvk 0,22 ± 0,21 (alle n.s.). → Die 8 Netze heben CV/ERM auf das Niveau der einfachen olsv-Policy;
  CV-Filter/ERM bringen keinen Zusatzgewinn.
- Je Punkt: Eingriffe 76 / 95 / 87 / 92 % (nachlegen / konzept / nach V. / leads), dabei 95–99 % die Regeloption. Rückstand zur Regel kommt
  aus den Nicht-Eingriffen (bank_best), wo die Bank die langsame Option wählt (konzept 96 %, nach V. 90 %): erwarteter Verlust aus
  Simulator-Wahrheit je Punkt 0,24 d/Fall = beobachtet 0,24. Abweichungen kommen laut Modell vom Konzept-Punkt (A_Accepted ΔD −0,08 bis −0,11
  je Entscheidung, übrige Punkte +0,02–0,04); Modell sagt netto ≈ 0 vorher, gemessen +0,075 → D-Kosten unterschätzt.
- Diagnose der Schwellen (Offline-Nachrechnung, 13:10): CV_epi korrigiert im Median 0 an allen Punkten (Niveaustreuung je Maske ±2,3 d =
  Ziehungsrauschen bei J 30) → Filter blind; ERM 100 % an; Grenze 2 bindet nie (97,6 % Zeitmodus). Vorschlag (braucht OK): gepaarter
  Kontrast zur Bank S = ΔT + λ·ΔD, Eingriff nur bei S̄ − κ·SE > m, λ aus Conformance-Nebenbedingung, κ an RCT-Wahrheit prüfen,
  Bankgewichte aus dem PSP statt aus den Simulator-Logits.

## 2026-12-08 10:56: CV/ERM-Policy mit den 8 olsv-Netzen (T-Learner je Wahlpunkt × Option) – 12 Seeds gestartet

Nutzer: „run neu starten aber mit mehreren Netzen und T-Learner bei olsvcf“, bestätigt: Policy genau wie cv_zztf1, nur mit 8 Netzen.
- Gleich wie `cv_zztf1_ep25_12seeds_20261208`: cv_policy.CVPolicy, Schwellen 0,3/0,3, Grenze 2, γ 0,2, s_T 21,92 d (neu berechnet, identisch),
  Abstandsdeckel identisch, K 10 × J 30, eine Decoder-Maske je Entscheidung, Horizont 100, Bank als Rückfall/Vergleich, Aufbau F, Seeds 0–11,
  700/200/1.300, nachlegen nur erster Besuch.
- Anders: jede Option zieht aus ihrem olsv-Netz (Hülle `models/psp_model_durchlaufzeit_option_learner_sv_crn.pkl`), gleiche Saat für alle Optionen
  (gleiche Masken und Zufallszahlen). Causal Forest von olsvcf **nicht** enthalten.
- Schlanke Hülle im Laufordner (event_log geleert, encoder_decoder geteilt): 43 MB statt 1,25 GB (sonst ~3,9 GB je Prozess × 14);
  Ziehungen an je einem Prefix pro Punkt für alle 8 Netze identisch zum Original (`checkpoint/slim.json`).
- Code (neue Dateien): `policies/uncertainty_policy/cv_option_learner.py`, `cv_ol_run.py`, `cv_ol_pipeline.py`; Smoke `results/cv_olsv_smoke_20261208` ok.
- Lauf `policies/uncertainty_policy/results/cv_olsv_12seeds_20261208` (tmux cv_olsv, `results/launch_cv_olsv/launch.sh`), Ende erwartet ~13:30.
  Vergleich: cv_zztf1 +1,36 ± 0,40 d, olsv_fest300 +2,46, olsvcf +2,64, Regel +2,63 (alle gegen Bank, Aufbau F, 12 Seeds).
- Zwischenstand 12:40 (Seeds 0–7, Bank identisch zu f_zwoelf und cv_zztf1): +2,70 ± 0,42 d gegen Bank, Abweichungen +0,095
  (79,0 → 74,9 % konform). Gepaart gleiche Seeds: vs cv_zztf1 +0,99 ± 0,40 d schneller und −0,10 ± 0,02 Abweichungen; hinter Regel
  0,33 ± 0,15 (Regel auf diesen Seeds +3,04), hinter olsv_fest300 0,20 ± 0,22 n.s., hinter olsvcf 0,38 ± 0,27 n.s.
  Eingriffe 85 %, epistemisch ausgeschlossen 3 %, Zeitmodus 97 %.

## 2026-12-08 10:45: Feste Abweichungsschwelle – Sweep (laurens_1tf1_ep15_20261208/schwellen_sweep.md)

Nutzer: „wenn du die Schwelle fest neu setzen würdest, wo?“ Sweep über die Grenze an den 828 Online-Entscheidungen, Wahl nach
CV/ERM-Regel aus gespeicherten V_T/V_D, bewertet mit RCT-Gruppenwahrheit (Bank = Bankgewichte; je Entscheidung, ohne Folgeeffekte,
RCT-Fortsetzung, in-sample → nur Richtwert). Grenze 2,0: 19 % Zeitmodus, −0,22 d / +0,006 Abw. je Entscheidung; 2,5: 51 %,
−0,42 / +0,05; 2,6: 57 %, −0,46 / +0,06; 3,0: 81 %, −0,69 / +0,11; ohne Grenze −1,07 / +0,20. Unter 2 gibt es keinen
Konformitätsgewinn gegenüber der Bank (Abweichungsmodus kauft mit diesem Modell nichts) → die Grenze wirkt nur als
Wechselkurs Zeit gegen Abweichungen. V_D der Bank-Mischung: q40 2,49, Median 2,64 (je Punkt 2,37–3,00). Empfehlung: Grenze
≈ 2,5 = q40 der Bank-V_D auf der Modellskala (die 40-%-Idee des Nutzers, richtig skaliert); modellabhängig – ZZ-TF1 ep25
(echter Log): q40 der Bank-V_D 0,96, Median 1,02 (dort lief mit Grenze 2 alles im Zeitmodus).

## 2026-12-08 10:15: Warum CV/ERM auf Laurens-1TF1 ep15 in v5 nichts bringt – Entscheidungen gegen RCT-Wahrheit je Gruppe

laurens_1tf1_ep15_20261208/online_gegen_wahrheit.md (828 Online-Entscheidungen, Wahrheit = Gruppenmittel der v5-RCT-Testfälle):
1. Falscher Modus: Modell überschätzt D (1,86 vorhergesagt vs 1,21 realisiert), ERM hebt weiter → V_D > 2 in 81 % → die Policy
   optimiert nur Abweichungen und ignoriert Zeit (daher kein Zeitgewinn). Kalibriert (D ≈ 1,2, ERM ≈ D + 0,1·Var ≈ 1,5) läge
   meist der Zeitmodus vor.
2. Im Abweichungsmodus trifft die Wahl nur in 60 % die wirklich konformere Option (503 Eingriffe). D-Reihenfolge des Modells
   insgesamt 77 % richtig, aber systematisch falsch bei annehmen_nach_vervollstaendigung „< 1 Tag, anderer Zweck“ und
   „Dauer ≥ 1 Tag“ (Modell 42–45 % richtig, gewählt 23–28 % richtig: A_Accepted statt resume, wahr 0,3–0,4 Abw. mehr) und
   nachlegen „< 1,71 d, Betrag < 11k“ (38 %). Modell-D-Spannen dort zu klein (0,11–0,14 vs wahr 0,27–0,43). Derselbe Fehler bei
   Vervollständigung war schon bei Laurens-1 bekannt (12-07 18:15).
3. Zeit: Reihenfolge nur 59 % richtig, Spannen 2,0 vs wahr 3,2 d; im Zeitmodus wählt die Policy in 43 % die schnellste Option.
4. (10:25) Offline ist TF1 ep15 das beste Laurens-Modell (Effekt-Diagnose laurens_1tf1_ep15_20261208/diagnose_effekte, dieselben
   520 RCT-Testprefixe wie ep15/ep20): Abweichungsrichtungen 13/15 klare Kontraste (wie ep15/ep20), MAE 0,20 (0,29 / 0,42);
   Zeitrichtungen 15/17 (11 / 12), MAE 1,7 d (2,9 / 5,1). TF 1 ist also nicht das Problem.
5. Niveau: RCT-Wahrheit D 1,54 / Restzeit 22,5 d, Modell offline 2,0 / 29,0 d (ungedeckelt); online realisiert 0,91 (Bank) bzw.
   1,21 – das Modell lernt die RCT-Fortsetzung (später zufällige Wahlen, mehr Abweichungen), online entscheidet danach die Bank.
   Beides zusammen schiebt V_D über 2.
6. Rauschen je Entscheidung (draws.npz, gepaart): D-Kontraste |Δ| Median 0,11–0,17 bei SE 0,11–0,13 (ρ ~0,55) → an konzept,
   Vervollständigung, Leads, Nachlegen 60–89 % innerhalb 2·SE; wahre Gruppenunterschiede nur 0,07–0,47. Ausnahme Nachfassen
   (31 %, dort Modell 94–98 % richtig). Die D-Wahlen sind also großteils Zufall, plus die zwei systematischen Richtungsfehler.

## 2026-12-08 10:05: Ergebnisse CV/ERM-Policy – ZZ-TF1 ep25 +1,36 d (Regel +2,63), Laurens-1TF1 ep15 ±0

**ZZ-TF1 ep25, Aufbau F, 12 Seeds × 200** (cv_zztf1_auswertung_20261208/auswertung.md; Bank reproduziert F exakt):
- Gewinn gegen Bank +1,36 ± 0,40 d; Abweichungen 0,50 → 0,70, konform 78,6 → 67,8 %. Gegenüber ZZ-TF1 fest100 (Mittelwert,
  ep15) +1,43 ± 0,33 d schneller bei gleichen Abweichungen; hinter Regel/tlsvk/olsvcf um 1,27 ± 0,35 / 1,25 ± 0,29 / 1,28 ± 0,32 d
  und +0,08 bis +0,11 Abweichungen (−4 bis −5 pp konform).
- Wo der Gewinn entsteht: konzept und nach Vervollständigung – gepaarte Optionsdifferenz im Median 2,1 / 2,4 d bei SE 0,49
  (ρ 0,76), 98 % der Entscheidungen außerhalb des MC-Rauschens, Wahl fast immer A_Accepted (= Regel).
- Wo er verloren geht: angebot_nachlegen – |Δ| im Median 0,37 d, 91 % innerhalb 2·SE, trotzdem 77 % Eingriffe (Spezifikation
  ohne Toleranz), davon 2/3 O_Create Offer → 1,93 Angebote je Fall (Regel 1,26, Bank 1,37). Wahrheit im Simulator: Senden
  +2,11 d (1. Besuch). Gleiches Muster wie Regelabweichungsanalyse 19.11. handle_leads: 51 % innerhalb 2·SE.
- Der CV-Filter greift nicht: CV ist relativ zur Lage (μ ≈ 20 d), 0,5 d Unsicherheit = CV 0,025 ≪ 0,3 → 2,2 % Ausschlüsse,
  0,4 % Enthaltungen; er prüft nie die Differenz zwischen Optionen. Grenze 2 im echten BPIC17 bedeutungslos (Bank 0,5 Abw.)
  → 98 % Zeitmodus; ERM immer aktiv (CV_alea,T ~0,6).
- Naheliegende Korrektur (braucht OK, ändert die Spezifikation): Kontrastprüfung |ΔV_T| > 2·gepaarte SE, sonst Bank – wie
  olsvcf (Forest bei |Δ| < 1,96·SE, +2,64).

**Laurens-1TF1 ep15, Sim v5, 1 Seed × 200** (cv_auto_20261208/cv_online_200_tf1ep15_20261208/diagnose.md): +0,07 ± 1,53 d,
Abweichungen +0,27 ± 0,13 (konform 47 → 43,5 %), obwohl 81 % der Entscheidungen im Modus „Abweichungen minimieren“. Vorhersage
D +0,64 zu hoch, Restzeit +3,8 d zu hoch, Rangkorrelation Restzeit je Entscheidung 0,01. Kein Abkürzen über frühe Fallenden
(Enden Pending/Cancelled/Denied 116/63/21 vs Bank 119/67/14), mehr Angebote (1,61 vs 1,40). Zum Vergleich alter q80-Lauf
ep20 +3,68 d.
- Laufzeit-Korrektur: 828 Entscheidungen (alter Lauf 904), nicht ~420 wie um 02:11 hochgerechnet – die damals „gesehenen“
  169 Fälle liefen noch, ihre Schleifenbesuche kamen später. Schneller nur je Entscheidung (3,6 statt 4,8 s; Horizont 100,
  kein Neuziehen) → 57 statt 73 min.

## 2026-12-08 02:08: CV/ERM-Policy auf ZZ-TF1 ep25 (echter BPIC17-Log, TF 1) – gebaut, geprüft, 12 Seeds gestartet

Nutzer (schließt die Sitzung): „stattdessen diese Policy auf dem TF-1-Lauf vom echten BPIC17-Trainingslauf versuchen“.
- Modell: ZZ-TF1 weiter51, letzte archivierte Epoche ep004 = ZZ-TF1 ep25 (TF 1), option_as encoder, Testfälle von ZZ-TF1.
  Neue Dateien (die laufende Laurens-Variante prüft ihre Quell-Hashes, daher nichts Bestehendes geändert):
  policies/uncertainty_policy/cv_encoder.py (Sampler: Option im Encoder über option_suffixes_many, Abstand des
  Options-Events vom Decoder gezogen, Horizont 100 inkl. Options-Event; Checkpoint-Bau; Referenz aus echtem Log),
  cv_real_run.py (ein Arm im normalen BPIC17-Simulator), cv_real_pipeline.py (Seeds nacheinander, Diagnose je Seed).
- Aufbau F: Katalog d_oe_zustand_20261115 (zufällige Zuteilung), 700/200/1.300, keine künstlichen Effekte, vier
  Kontrollflusspunkte (handle_leads, annehmen_bei_konzept, annehmen_nach_vervollstaendigung, angebot_nachlegen nur
  1. Besuch), Bank als Kandidat/Rückfall/Vergleichsarm. Spezifikation unverändert (0,3/0,3, Grenze 2, γ 0,2, K 10 × J 30,
  eine Decoder-Maske je Entscheidung).
- Referenz aus 25.208 echten Trainingsfällen: s_T 21,92 d (73.376 erste Besuche; je Punkt 20,5–23,3 d), Deckel je
  Event-Typ (A_Cancelled 31 d, O_Create Offer 48 d, W_Call after offers|resume 61 d, max 136 d).
- Probelauf 3 Fälle (results/cv_zztf1_smoke_20261208): anders als Laurens-1 hält V_D ≤ 2 fast immer → alle
  Entscheidungen im Zeitmodus; vorhergesagt T 16–22 d, D 0,5–1,0 (p konform ~0,65), CV_alea,T ~0,6 → ERM immer an,
  CV_epi,T meist < 0,1 (kaum Ausschlüsse), 0,8 % Suffixe ohne EOS. Eingriffe auch bei 0,05 d Unterschied
  (Spezifikation ohne Toleranz) → viel Rauschen in den Wahlen zu erwarten. Pipeline-Probe 2 Seeds × 3 Fälle durchgelaufen.
- Fehler unterwegs behoben: Worker fanden relativen Checkpoint-Pfad nicht (add_paths wechselt den Arbeitsordner) → alle
  Wahlen fielen still auf die Bank; jetzt absolute Pfade und Abbruch nach 5 Ziehfehlern in Folge.
- Volllauf results/cv_zztf1_ep25_12seeds_20261208 (tmux cv_zztf1, launch_cv_zztf1/launch.sh), Seeds 0–11 nacheinander,
  14 Prozesse; Zusammenfassung über Seeds nach jedem Seed in summary_all.md, Diagnose je Seed in seed<s>/diagnose/.
  Vergleichswerte Aufbau F (12 Seeds, gegen Bank): Regel +2,61, tlsvk +2,61, ZZ-TF1 fest100 −0,08 d.
- 02:09: Bank-Arm Seed 0 reproduziert bank_reference_seed0 aus Aufbau F exakt (200/200 Fälle, max. Differenz 0) → Ergebnisse
  direkt mit den F-Armen derselben Seeds vergleichbar. Tempo ~2,5 s je Entscheidung, ~20 min je Seed, Ende ~06–07 Uhr.
  Bank Seed 0: 20,37 d, 0,48 Abweichungen, 80 % konform (Grenze 2 also weit weg vom Normalfall).

## 2026-12-08 01:50: Volllauf CV/ERM-Policy mit Laurens-1TF1 ep15 gestartet; danach automatische Diagnose/Korrektur

Nutzer: „ja“ zum Volllauf und „danach vollautomatisch Anpassungen … automatisch gucken, woran es liegen könnte, und
korrigieren“. Lauf policies/uncertainty_policy/results/cv_online_200_tf1ep15_20261208 (tmux cv_tf1ep15): 200 Fälle,
Ein-/Auslauf 700/1300, Seed 2026120521, Bank- und Policy-Arm parallel, 15 Prozesse, Spezifikation unverändert (0,3/0,3,
Grenze 2, γ 0,2, s_T 22,63 d, Deckel je Event-Typ, Horizont 100). Diagnose-Skript cv_auto_20261208/diagnose.py (am Probelauf
getestet). Ablauf und Regeln der automatischen Runden: Gedächtnis cv-auto-loop.

## 2026-12-08 01:48: CV/ERM-Policy auf Laurens-1TF1 ep15 – Abweichungen und Zeitausläufer deutlich realistischer

Nutzer: „nimm die letzte fertige Epoche“ / „es gibt doch auch einen Run mit TF 1 auf dem simulierten Datensatz“. Letzter
fertiger Stand Laurens-1TF1 = ep15 (TF 1, Zweig von Laurens-1 bei ep10, v5 RCT60k). Inferenz-Checkpoint
laurens_1tf1_ep15_20261208/checkpoint_inference (Gewichte ep015, Inferenz-Metadaten von Laurens-1 wiederverwendet; Skalierer
und Kategorien gleich, geprüft). Vergleich an denselben 10 Entscheidungen (vergleich.py/json; eine Decoder-Maske je
Entscheidung, Horizont 100):

| | Laurens-1 ep20 (TF 0,5) | Laurens-1TF1 ep15 | echt |
|---|---|---|---|
| Abweichungen je Fall (beobachtete Option) | 5,08 | 2,15 | 1,20 |
| Anteil konform | 3,1 % | 29,1 % | 40 % |
| T Median / Q99 / Q99,9 / Max ungedeckelt | 17 / 213 / 690 / 2 636 d | 18 / 173 / 284 / 357 d | Restzeit Q99,9 109, Max 188 |
| T gedeckelt Q99 / Q99,9 / Max | 92 / 135 / 159 d | 90 / 126 / 147 d | |
| Suffixlänge Mittel, ohne EOS nach 100 | 34,0, 0,8 % | 39,5, 2,7 % | |

TF 1 behebt den Großteil der Reihenfolge-/Zählfehler; Abweichungen noch ~1,8× zu hoch, Zeitausläufer kleiner, Deckel bleibt
sinnvoll. Probelauf results/cv_smoke_tf1ep15_20261208 (3 Fälle): 12 Entscheidungen, 0 Ausschlüsse/Enthaltungen, ERM immer an,
2× Zeit- und 10× Abweichungsmodus (V_D meist 2,1–3,7), 9 Eingriffe, Deckel > 1 d bei 7 % der Suffixe (Mittel 3,9 d).
Volllauf (200 Fälle) nicht gestartet, braucht OK.

## 2026-12-08 01:37: CV/ERM-Policy gebaut und im Probelauf geprüft; Laurens-1 sagt ~4× zu viele Abweichungen vorher

Umsetzung (Nutzer „ja“ zu: Deckel je Event-Typ, s_T 22,6 d, Bank als zusätzlicher Kandidat, Gleichstand → Bank):
policies/uncertainty_policy/cv_policy.py (Zerlegung, ERM über 300, Entscheidung, Audit, Kennzahlen Abschnitt 8),
cv_sampler.py (eine Decoder-Maske je Entscheidung = neuer Modus decoder_masks='shared' in grouped_dropout.py, Horizont 100,
gekürzte Suffixe bewertet, Abweichungszahl ganzer Fall, Zeitdeckel nur in der Bewertung), cv_pipeline.py (Bank- und
Policy-Arm parallel, gleicher Seed, gepaarter Vergleich), run.py --policy cv; Tests tests/test_cv_policy.py + Masken-Tests
(63 Tests ok). s_T = 22,63 d über alle 60k RCT-Fälle (Trainings-/Testschnitt von Laurens-1 nicht im Checkpoint gespeichert).
Standard-Vergleichsarm der alten Pipeline wieder Bank.

Probelauf results/cv_smoke_20261208 (3 Fälle, Ein-/Auslauf 20): läuft durch; 10 Entscheidungen, 0 Ausschlüsse, 0 Enthaltungen,
ERM bei Zeit und Abweichungen immer an, 10/10 im Modus „Abweichungen minimieren“ (V_D 3,4–9,1), 9 Eingriffe. Zeitdeckel:
greift bei 67 % der Suffixe, aber meist um Minuten; > 1 d bei 8 %, im Mittel 5,7 d je Suffix (Audit zählt jetzt beides).
Ursache für V_D > 2 (abweichungen_laurens1_20261208/ergebnis.md): Modell-Suffixe 5,1 Abweichungen je Fall statt echt 1,2
(konform 3 % statt 40 %), Reihenfolge-/Zählfehler im Angebotsblock; Übergangsregeln senken nur auf 3,8. Korrektur zu 01:23:
„Ereignisseite brauchbar“ gilt nur für die Länge, nicht für Reihenfolge und Anzahl. Volllauf nicht gestartet; Nutzer muss
entscheiden, wie die absolute Grenze 2 mit diesem Modell behandelt wird.

## 2026-12-08 01:23: Zeitausreißer von Laurens-1 kommen aus dem Zeitabstand vor A_Cancelled, nicht aus Schleifen

Messung zeitausreisser_laurens1_20261208 (analyse.md): ep20, 10 Entscheidungen, 6 600 Suffixe, Horizont 512; Kontrolle gegen die
gespeicherten Ziehungen passt. Suffixlängen realistisch (Median 32 vs. echt 34, > 100 Events 0,9 vs. 1,7 %) → Horizont 100 hilft
nicht. Bei T > 100 d trägt in 93 % ein einziger Abstand mehr als die Hälfte, meist der vor A_Cancelled (228/303): gezogen 28,7 %
davon > 30 d bis 943 d, echt 11,3 % > 30 d, Max 58 d (zweigipflig durch die 30-Tage-Frist; Normalverteilung mit großem σ).
Deckel je Event-Typ beim größten Trainingsabstand (allgemein aus den Daten): T Q99/Q99,9/Max 91/137/273 d (echt 71/109/188),
Mittel 24,0 d (echt 22,6, ungedeckelt 29,4), ERM-Aufschlag Median 2,2 / Q90 2,5 d statt 23,1 / 119,6 d. Ereignisseite des
Modells also brauchbar, Zeitseite an zweigipfligen Abständen falsch (wie 11-18 / 12-01 beschrieben; Zeitklassen v3zk lösten das in v3).

## 2026-12-08 01:10: ZZ-TF1 weiter – erste Probe ep24 (Trainingsepoche 3): kein Zuwachs

Event-TF-Probe Nachfassen (zztf1_weiter51_20261207/event_probe_lernkurve.md), Anteil am echten Effekt, A ep21 → ep24:
zweites O_Sent 90 → 82 %, Abbruch nach suspend 99 → 104 %, O_Cancelled nach A_Complete 63 → 51 %, neues Angebot nach suspend
10 → 16 %. Alles im Schwankungsbereich von ep19–21 (O_Cancelled dort 44–63 %); Fernwirkungen wachsen bisher nicht. Vorbehalt:
AdamW/GradNorm sind beim Warmstart neu gestartet. Nächste Probe ep27.

## 2026-12-08 01:05: Neue Unsicherheits-Policy (CV-Filter, ERM, Conformance-Grenze) – Nutzerentscheidungen und Vorabprüfung

Spezifikation vom Nutzer (12-07/08): je Entscheidung und Option 10 Encoder-Masken × 30 Suffixe, eine Decoder-Maske je
Entscheidungspunkt gezogen und konstant (Dropout an), Horizont 100 Events, gekürzte Suffixe werden bewertet. Zielgrößen T
(Summe der Zeitabstände) und D (Abweichungen des ganzen Falls, Präfix + Suffix). CV_epi = σ_epi/|μ| (D: /max(|μ|,1)),
σ_epi um Ziehungsrauschen korrigiert (Audit korrigiert + unkorrigiert); Option raus bei CV_epi,T oder CV_epi,D > 0,3; keine
übrig → Enthaltung, Bank entscheidet. Bewertung je Zielgröße: Mittelwert über alle 300 Suffixe, wenn CV_alea ≤ 0,3, sonst ERM
über alle 300 Suffixe mit γ = 0,2 (Skala T: mittlere Restdurchlaufzeit im Training, D: 1). Unter V_D ≤ 2 kleinstes V_T, sonst
kleinstes V_D. Bank wieder als Vergleichsarm und Rückfall (Entscheidung „Zufall statt Bank“ vom 12-07 18:50 zurückgenommen);
Abgleich gegen den Vergleichsarm wieder nötig. Angebot nachlegen nur erster Besuch. Modell Laurens-1 ep20, Simulator v5.

Vorabprüfung an den gespeicherten Ziehungen (Kalibrierung online_200_ep22_q80_20261207_1144, 3 240 Optionsbewertungen,
Decoder-Masken je Position, nur T, da D dort nur konform ja/nein):
- CV_alea,T Median 1,22, bei 100 % > 0,3 → das ERM ist für die Zeit praktisch immer an.
- CV_epi,T unkorrigiert Median 0,23 ≈ 1,22/√30 (reiner Rauschboden), 26 % > 0,3; korrigiert Median 0, 3 % > 0,3.
- ERM-Aufschlag (ERM − Mittel, 300 Suffixe, γ 0,2): Skala 22,6 d → Median 6,0 d, 90-%-Quantil 355 d; Skala 14,0 d → 13,9 / 594 d.
  Ursache: gezogene T mit Ausreißern (Q99 161 d, Q99,9 616 d, Max 4 836 d; 72 % der Optionen haben mindestens einen Suffix
  > 200 d), echte v5-Durchlaufzeit Q99,9 110 d, Max 188 d. Das ERM wird damit von wenigen unrealistischen Zeitziehungen
  bestimmt. Horizont 100 statt 512 kann einen Teil kappen (Suffixlängen waren nicht gespeichert).
- Kandidaten für die Skala im v5-RCT-Log (60k Fälle): alle Event-Positionen 14,0 d; Fallbeginn 23,3 d; Entscheidungspunkte alle
  Besuche 22,2 d, erster Besuch 22,6 d (je Punkt 21,1–24,1 d).
- Realisierte Abweichungen im Bankarm desselben Laufs: Mittel 0,91, 87 % der Fälle ≤ 2.
- Nachtrag 01:13 (Nutzerfrage „TF 1 oder nicht?“): Die ep22-Ziehungen stammen NICHT aus einem TF1-Modell. Laurens-1 =
  v5 tf10_step005: TF 1,0 in Epoche 1–10, danach −0,05 je Epoche → ep20 mit TF 0,5, ep22 mit TF 0,4 trainiert (Ziehen selbst
  immer frei). Laurens-1TF1 (TF fest 1) ist ein eigener Lauf. Gegenprobe am gewählten Modell ep20 (online_200_ep20_q80_20261206_1228,
  3 220 Optionsbewertungen, Decoder-Maske je Maskensatz): Ausläufer noch schwerer – T Q99 218 d, Q99,9 974 d, Max 7 407 d; 93 %
  der Optionen mit einem Suffix > 200 d; ERM-Aufschlag (γ 0,2, s 22,6) Median 31,5 d, 90-%-Quantil 871 d.
- Nachtrag 01:16 (Nutzer: „dann ist das Modell vielleicht einfach kacke“): Zeitausläufer über alle gespeicherten Laurens-1-Stände
  (Kalibrierungsziehungen der Policy-Läufe): ep12 (TF 0,9) Q99,9 342 d / Max 1 393; ep20 (0,5) 974 / 7 407; ep22 (0,4) 616 / 4 836;
  ep23 (0,35) 791 / 4 999; ep26 (0,2) 984 / 9 131. Median der Ziehungen überall 16–17 d, Mittel 26–31 d (echte Restzeit an
  Entscheidungspunkten im Mittel 22,6 d). ep20: 4,4 % der Ziehungen > 100 d, 1,2 % > 200 d (echte Fälle: Durchlaufzeit Q99,9 110 d).
  Die Ausreißer liegen nicht an einzelnen Dropout-Masken (je Option in Median 4 von 10 Masken, schlechteste Maske 33 % der
  Ausreißer) → sie entstehen beim Ziehen selbst (Schleifen oder Zeitabstände, noch nicht getrennt) und werden vom epistemischen
  Filter nicht erfasst. Mit sinkendem TF schwerer, aber schon bei ep12 vorhanden.

## 2026-12-07 20:12: Laurens-1-Training bei Epoche 28 gestoppt; ZZ-TF1 auf dem echten Log 30 Epochen weiter gestartet (Nutzer: „stoppe den Prozess und starte den ZZ-TF1 auf dem Originaldatensatz“)

- Laurens-1 (v5 tf10_step005, geplant 30 Epochen) um ~20:10 gestoppt: Epoche 28 fertig (18:08), Epoche 29 halb verloren. Voller
  Stand für Ep. 29/30 liegt in `bpic17_sim_v5_kontext_20261203/tf10_step005/checkpoints/ep028/resume.pt` (Weitermachen mit
  `--resume-from`, TF-Plan läuft weiter). Vermerkt in `laurens_1.json` → `training_stopped`.
- ZZ-TF1 weiter: warm von A ep21 (`…_tf1_weiter21_lr1e4`), 30 Epochen → ZZ-TF1 ep22–51, LR 1e-4 fest, TF 1, Einstellungen wie
  ZZ-TF1. AdamW/GradNorm starten neu (ep21 hat kein resume.pt; gleicher Störfaktor wie am 02.12.). Skript
  `data/bpic17_psp_zztf1_weiter51.sh`, tmux `psp_zztf1_weiter51`, Tag `real_alle_s60_normal_zaehler_zeit_tf1_weiter51`,
  Log `data/PSP_real_alle_s60_normal_zaehler_zeit_tf1_weiter51.log`. Ordner `results_100k/zztf1_weiter51_20261207/`: Archiv jeder
  Epoche (`checkpoints/ep001–ep030` = ZZ-TF1 ep22–51, mit resume.pt), Begleiter: jede dritte Epoche Modell + Event-TF-Probe
  Nachfassen → `event_probe_lernkurve.md` (Kennzahlen wie 02.12.: O_Cancelled nach A_Complete, neues Angebot nach suspend).
- Vorwissen: ep15 → 18 holte einen Teil der Schleifen/O_Sent zurück, ep18 → 21 nichts; Held-out-Verlust stagnierte ab ep12.
  Läuft parallel zu Laurens-1TF1 (GPU); erwartet ~70–90 min/Epoche → ~35–45 h, fertig etwa Mittwoch 9.12. nachmittags.

## 2026-12-07 18:50: Zufall statt Bank in der uncertainty_policy – eingebaut, Lauf Ep. 20 gestartet (Nutzer: „nimm Bank raus. Zufall zählt nur noch“)

- Gilt jetzt überall, wo vorher die Bank stand (`--baseline random`, Standard in `pipeline.py`; `bank` bleibt für alte Läufe):
  Vergleichsarm in der Entscheidung = gleichgewichtete Mischung der Optionssuffixe (statt Bankgewichte); ohne Eingriff
  (Filter, kein Zeitvorteil, Wiederholungsbesuch Nachlegen, Ziehungsfehler) wählt der Zufall; Kalibrierung/Validierung laufen
  mit Zufallsfortsetzung; Vergleichslauf = reiner Zufallsarm (`run.py --mode random`). Passt zum Training: das v5-RCT hat an
  allen Punkten bei jedem Besuch gleichverteilt randomisiert.
- Zufallswahl an (Saat = Simulatorseed, Fall, Punkt, Besuchsnummer) gebunden, nicht an einen fortlaufenden Strom → Zufallsarm
  und Policy-Rückfall wählen bei gleicher Fallgeschichte gleich. Geprüft am echten Simulator (260 Fälle, Fenster 200):
  nie eingreifender Kollektor = Zufallsarm Ereignis für Ereignis, 1.268 Zufallswahlen, Gewichte gleichverteilt. 49 Tests grün.
- Die Zufallsläufe in `zufall_lauf_20261207/` nutzten noch einen fortlaufenden Strom → nicht mit dem neuen Zufallsarm gepaart.
- Lauf `policies/uncertainty_policy/results/online_200_ep20_q80_zufall_20261207_1850/` (tmux `laurens1_ep20_zufall`): Ep. 20,
  Regel unverändert (epi-Filter q90, Konformitäts-Untergrenze q80, schnellste Option gegen Zufallsmischung, δ 0), Masken je
  Position (neu seit 18:45), Seeds 19/20/21 → gleiche Ankünfte wie die Bank-Läufe. Gegenüber dem Ep.-20-Banklauf (+3,68 d)
  zwei Änderungen zugleich (Baseline, Masken). Erwartet fertig ~22–23 Uhr.
- **Abgebrochen 18:54** vom Nutzer („nein stoppe den“) in der Kalibrierung (50 Entscheidungen, 27 Fälle), kein Ergebnis. Der Code-Umbau (Zufall statt Bank) bleibt drin.

## 2026-12-07 19:20: Ist BPIC17_ToBe plausibel? Kernaussagen am echten BPIC17-Log (31.509 Fälle, Projektion) (Nutzer: „ist das BPIC2017-To-be-Modell plausibel?“)

- `results_100k/zufall_lauf_20261207/tobe_plausibilitaet.py` → `tobe_plausibilitaet.json`.
- Im echten Log zu ~100 % eingehalten: A_Concept genau einmal (100), A_Complete genau einmal (100 von 31.362), W_Call after offers vor A_Complete (100),
  W_Validate application vor A_Validating (100), O_Returned nach A_Validating (100), A_Incomplete nach W_Call incomplete files (100), O_Accepted vor A_Pending (100),
  W_Handle leads nur nach A_Submitted (100), A_Cancelled vor allen O_Cancelled (94,5).
- Widerspricht der Praxis: W_Complete application beginnt vor A_Concept 37,5 %; zweites Angebot vor Versand des ersten 41,1 % (der 27,2 % Fälle mit ≥ 2 Angeboten);
  neues Angebot nach A_Complete ohne vorheriges O_Cancelled 95,0 %; O_Cancelled nach A_Pending 25,7 % → genau diese Regeln lockert BPIC17_ToBe_angepasst.
- Die v5-Abweichungen (A_Complete doppelt, A_Concept doppelt, Prüfung übersprungen, W_Call after offers fehlt) verletzen gerade die zu 100 % eingehaltenen Regeln.

## 2026-12-07 19:05: Bank und Zufall gegen das ursprüngliche BPIC17_ToBe (statt angepasst), 5 Seeds × 200 (Nutzer: „wie hoch ist die Conformance der Bank und des Zufalls, wenn BPIC17_ToBe genutzt wird? … oder erstellen wir ein eigenes Conformance-Modell?“)

- `results_100k/zufall_lauf_20261207/konformitaet_tobe.py` → `konformitaet_BPIC17_ToBe.json` (pm4py, Zeitlimit 60 s/Spur, 0 Zeitüberschreitungen).
- BPIC17_ToBe: Bank 19,4 % konform, 2,59 Abw./Fall, Fitness 0,893; Zufall 3,8 %, 6,03, 0,802.
  (angepasst: Bank 44,2 % / 1,01; Zufall 32,8 % / 1,42; Orakel angepasst 70,2 %.)
- Häufigste Züge Bank (Anteil Fälle): A_Complete zu viel 28,8 (eingespielt), W_Complete application fehlt/zu viel 23,3/22,4 und A_Concept zu viel/fehlt
  19,8/13,8 (Reihenfolge Konzept–Vervollständigung, im echten Log normal), O_Cancelled fehlt/zu viel 20,2/16,3, A_Validating zu viel 14,0.
  Zufall: Angebotsmuster explodieren (O_Cancelled fehlt 51 %, Zusatzangebote/-versände 24–30 %).
- Fitness je Fall gegen BPIC17_ToBe (Quantile 10/25/50/75/90): Bank 0,783 / 0,842 / 0,898 / 0,950 / 1,0, Mittel der unteren 75 % 0,861;
  Zufall 0,680 / 0,735 / 0,800 / 0,867 / 0,929, Mittel der unteren 75 % 0,762. Abweichungen Bank: 25-%-Quantil 1, 75-%-Quantil 4 (Zufall 3 / 8).
- Einordnung: der zusätzliche Spielraum gegen das ursprüngliche Modell kommt überwiegend aus Mustern, die im echten Log normal sind
  (Grund für die Anpassung am 20.11.: echter Log dort 0 % konform); gegen das angepasste Modell bleibt Spielraum 44 → 70 % (Orakel).

## 2026-12-07 18:45: Decoder-Masken je Suffix-Position eingebaut (Standard im uncertainty_policy-Sampler); Ep.-26-Gemeinsam-Lauf von anderer Sitzung abgebrochen

- Ep.-26-Lauf `online_joint_5x200_ep26_20261207` um 18:18 auf Nutzerwunsch beendet (andere Sitzung): beide Online-Arme hingen 79 / 109 min
  in einem Worker im GLPK-Simplex des pm4py-Alignments (kein Zeitlimit; `stall_diagnosis_20261207/`). Kein Online-Ergebnis.
- Danach eingebaut (Nutzerentscheidung 12-07): `estimators/grouped_dropout.py` (decoder_masks per_suffix|per_position, Standard im Modul
  weiter per_suffix), `policies/uncertainty_policy/sampler.py` (Laurens1Sampler Standard per_position, sampling_version v2),
  `run.py --decoder-masks` (Standard: wie Referenz, sonst per_position), rerun.py/joint_run.py übernehmen den Modus aus der Referenz.
  Abzug ale/J bleibt. Tests: 11 in tests/test_grouped_dropout.py (4 neu) + 33 Policy-Tests grün. overview.html angepasst.
- Achtung: Referenzen sind an den Hash von grouped_dropout.py gebunden (mask_backend_sha256) → alte Referenzen (Ep. 12/20/22) lassen sich
  mit dem aktuellen Code nicht mehr wiederverwenden (lauter Abbruch); Reproduktion alter Läufe über deren `source_snapshot/`. Neue Läufe brauchen neue Kalibrierung.
  Sicherung der Vorfassungen: scratchpad decmask/*.repo_backup_20261207.py.

## 2026-12-07 18:15: Kann Laurens-1 die Konformität erhöhen? – Gruppen-Vorzeichen der Abweichungen größtenteils richtig (Korrektur zu 17:10) (Nutzer: „du meinst aber, das Modell wäre in der Lage, die Anzahl der konformen Fälle zu erhöhen?“)

- Quelle: vorhandene `tf10_step005/diagnose_ep{12,15,20}_*/effektkontraste.csv` (Optionskontrast je Gruppe, Modell vs RCT-Wahrheit, 520 Präfixe).
- Abweichungen je Fall, RCT-klare Kontraste (15): richtige Richtung Ep. 12: 12, Ep. 15: 13, Ep. 20: 13. Falsch nur annehmen_nach_vervollständigung
  (Ep. 12 alle drei Gruppen, Ep. 15/20 „anderer Zweck < 1 Tag“ und „Dauer ≥ 1 Tag“: Modell hält A_Accepted für konformer, Wahrheit +0,43 / +0,28 Abw.).
  Beträge oft zu klein (z. B. nachlegen ≥ 11.000 online-only vs mail+online 0,08 statt 0,45; neues_angebot ≥ 7 Tage 0,58 statt 1,23).
- Zeit (rest_tage): richtig 13 / 11 / 12 von 17 → für die Zeit eher schlechter als für Abweichungen.
- Korrektur zu 17:10: „Modell kennt Gruppenvorzeichen nicht“ gilt so nicht; der gemeinsame Lauf Ep. 12 wählte gezielt dort, wo das Modell
  fälschlich „beides besser“ sieht (Auswahl auf Modellfehler, v. a. annehmen_nach_vervollständigung). Für eine reine Konformitäts-Policy mit
  erwarteten Abweichungen (statt binärem p_conform) sind 4 von 5 Punkten brauchbar; annehmen_nach_vervollständigung der Bank überlassen. Online nicht geprüft.

## 2026-12-07 18:00: Warum nur ~1 Abweichung je Fall? Zerlegung eingespielt / natürlich (Seed 21, Bank und Zufall mit Effektprotokoll; Nutzer: „wieso ist die Anzahl der Abweichungen so niedrig?“)

- `results_100k/zufall_lauf_20261207/effektprotokoll.py`, Ausgaben `effektprotokoll_{bank,zufall}_s21/` (Ergebnisse identisch zu den Läufen: 0,91 / 47 %, 1,68 / 29,5 %).
- Kette Bank: 1,70 riskante Wahlen je Fall (Regel mit Abweichung trifft zu, nur erster Besuch) × Münze 30–45 % → 0,56 gezogen →
  ~17 % nie angewandt (Zielaktivität kommt danach nicht mehr vor, v. a. A_Validating doppeln) → 41,5 % der Fälle mit ≥ 1 eingespielter Abweichung.
  Jede eingespielte = genau ein Alignment-Zug (doppeln = 1 Logzug, W_ auslassen = 1 Modellzug, nur W-Start projiziert); mehrere offene
  „A_Complete doppeln“ verdoppeln nur das nächste Auftreten.
- Natürliche Abweichungen gering: Bank-Fälle ohne eingespielte Abweichung 0,43 Abw./Fall, 80 % konform (Modell an echtes Log angepasst,
  Projektion A_/O_ complete + W_ start). Mit eingespielter: 1,59.
- Zufall: eingespielt kaum mehr (45,5 % der Fälle), aber natürliche Abweichungen 1,16 je Fall ohne Einspielung (54 % konform):
  zusätzliche O_Cancelled (0,32/Fall), O_Created, O_Returned, O_Create Offer – Zufallswahl bei jedem Nachlegen-Besuch erzeugt Angebotsschleifen,
  die das Modell an der Stelle nicht erlaubt. Häufigste Züge Bank: zu viel A_Complete 26,5 % der Fälle, zu viel A_Validating 15,5 %, O_Returned 10 %.

## 2026-12-07 17:40: Zufallslauf (gleichverteilt an allen 5 Punkten, jeder Besuch) gegen Bank, 5 Seeds × 200 – Zufall 1,81 ± 0,54 d schneller, aber 11 pp weniger konform; dazu Fitness gezogener Suffixe (Nutzer: „ein Random-Lauf … sag Durchlaufzeit und mittlere Fitness“; „die Fitness der Suffixe ist schon sehr hoch?“)

- `results_100k/zufall_lauf_20261207/` (`zufall_lauf.py`, `vergleich_bank.py`, `vergleich_bank.csv/json`): gleicher Aufbau wie Bank
  (v5-Effekte, Einlauf 700, Auslauf 1300, Seeds 2026120521 + 2026120621–24, gleiche Fälle/Attribute geprüft), ~45 s je Seed.
- Mittel 5 Seeds: Durchlaufzeit Bank 23,63 → Zufall 21,83 d (gepaart −1,81, SE zwischen Seeds 0,54); konform 44,2 → 32,8 %;
  Abweichungen 1,01 → 1,42; Fitness 0,957 → 0,950 (Fitness = 1 − Abw./(projizierte Länge + 3)). Seed 21: Zufall 22,49 d, 29,5 %, Fitness 0,945.
- Seed 21 gepaart gegen Zufall: uncertainty_policy Ep. 12 / 20 / 22 schneller um 2,05 ± 1,49 / 3,14 ± 1,36 / 1,70 ± 1,35 d,
  bei 42 / 42,5 / 45 % konform (Zufall 29,5 %) → Policy schlägt Zufall in der Zeit nur ein Seed, n.s. bis knapp; in der Konformität klar.
  Die Bank ist in v5 also langsamer als Zufall (Zeitgewinn der Policy gegen Bank teils „billig“), aber deutlich konformer.
- Fitness gezogener Suffixe (Laurens-1 Ep. 12, Diagnose-Ziehungen, 520 Präfixe × 20, gewählte Option = beobachtete; `suffix_fitness.py`):
  gezogen Fitness 0,922 (q25 0,885), 2,21 Abw., 21 % konform; echt 0,950 (q25 0,925), 1,50 Abw., 36 % konform → Modell zieht ~0,7 Abw./Fall zu viel;
  52 % der Präfixe liegen mit der vorhergesagten Fitness unter dem echten 25-%-Quantil; Rangkorrelation je Fall nur 0,14 (Fitness) / 0,09 (Abw.).
  Fitness ist allgemein hoch, weil auf ~24 projizierte Aktivitäten normiert (1 Abweichung ≈ 0,04).

## 2026-12-07 17:10: Zeit und Konformität zugleich? – v5 ist je Kontext als Zielkonflikt gebaut; Laurens-1 (Ep. 12) sieht die Gruppenvorzeichen nicht (Quelle: `policies/uncertainty_policy/results/online_joint_5x200_ep12_20261206/conformance_diagnosis_20261207/`, andere Sitzung)

- `specified_tradeoffs.json`: in allen 10 Zwei-Optionen-Kontexten (konzept, nach_vervollst., leads, neues_angebot je Gruppe) trägt die
  schnellere Option 30–45 % eingespeistes Fehlerrisiko, die langsamere 0 → je Entscheidung kein „beides besser“ möglich.
  Nur bei nachlegen (3 Optionen) gibt es dominierte Optionen. Zeitvorteil je Risikoeinheit schwankt zwischen Gruppen (~7–17 d)
  → gegen die Bank-Mischung lassen sich beide Kennzahlen nur durch Umverteilen des Risikos über Gruppen schlagen (Wechselkurs nötig).
- Orakel nur Konformität (Simulatorregeln, 5 × 200): 44,2 → 70,2 % konform (+26 pp) bei +4,0 d.
- Gemeinsame Policy Ep. 12 (5 × 200): −0,07 d / +0,4 pp, 14 Eingriffe je Seed. `rct_group_diagnosis.json`: Modell sagt bei den gewählten
  Optionen überall „beides besser“ (C +0,04–0,06, Zeit +2,7–3,9 d), Wahrheit je Gruppe Konflikt (beide positiv 1 von 64) → Modell kennt
  die gruppenabhängigen Vorzeichen (Betrag, Zweck, Dauer) nicht; Engpass ist das Modell, nicht die Regel.

## 2026-12-07 16:50: Vorschlag Nutzer „Fall im unteren 20-%-Konformitätsquantil → Entscheidungen, die die Konformität maximieren“ – Vorabschätzung aus dem Ep.-22-Audit (keine neue Simulation)

- Maß „Fall gesamt“ = p_conform des Bank-Arms an der Entscheidung, Schwelle = 20-%-Quantil der Kalibrierung je Punkt:
  0 bei konzept/nach_vervollst./neues_angebot, 0,0033 handle_leads, 0,0133 nachlegen (Bank-p_conform = 0 in 12–43 % der Kalibrierzeilen).
- Ep.-22-Online: 243 von 915 Entscheidungen wären „unten“ (119 von 200 Fällen). Davon 155 mit p_conform = 0 für alle Optionen
  (104 davon neues_angebot_beim_nachfassen) → nichts zu maximieren; diese Fälle enden real nur zu 9 % konform (1,65 Abw.),
  meist schon im Präfix verloren (C ist binär über den ganzen Fall). Restliche 88: Optionsunterschied in p_conform Median 0,0067
  (2 von 300 Suffixen, Rauschen), real 46 % konform = Rest (47 %) → Einstufung trennt darüber hinaus nicht; konformste Option im Mittel 0,87 d langsamer als schnellste.
- Ohne bisherigen Konformitätsfilter in den übrigen 80 %: 655 statt 158 Eingriffe (Nachrechnung 16:00) → Erwartung wie Ep. 12 q 0,3 (mehr Zeit, weniger Konformität).
- Voraussetzung für Sinn: abgestuftes Maß (Abweichungen im Suffix statt 0/1 über den ganzen Fall); Sampler liefert bisher nur binäres C.

## 2026-12-07 15:50: Laurens-1 Epoche 22 (TF 0,4) mit uncertainty_policy, q 0,8 – +2,24 d gegen Bank; gegen Ep. 12 −0,36 ± 1,26 d, gegen Ep. 20 −1,44 ± 1,16 d, beides n.s. (Nutzer: „gib mir eine Auswertung von Epoche 22. Brich Auswertung 23 ab“)

- Lauf `policies/uncertainty_policy/results/online_200_ep22_q80_20261207_1144` (11:44–15:46, parallel zum Ep.-26-Gemeinsam-Lauf der
  anderen Sitzung): neue Kalibrierung (200) + Validierung (100) mit Gewichten Ep. 22, Bank/Online je 200; gleiche Seeds/Fälle/K 10 × J 30
  wie Ep. 12/20. Checkpoint `results_100k/laurens_1_ep22_20261207/checkpoint_inference`. Bank identisch zu Ep. 12/20 (geprüft).
- Durchlaufzeit Bank 23,03 → Policy 20,79 d (+2,24 d, 9,7 %, SE 1,23); Ep. 12 +2,60 (SE 1,20), Ep. 20 +3,68 (SE 1,33).
- Konform: Bank 47 % → Policy 45 % (Ep. 12/20: 42 / 42,5 %); Abweichungen 0,985 (Ep. 12 1,04, Ep. 20 0,98).
- Entscheidungen: 916 bewertet, 158 Eingriffe (Ep. 12 166, Ep. 20 205), „kein Kandidat“ 646 (627 / 580), Bank gewinnt 111 (98 / 102),
  Konformitätsfilter in 791 Entscheidungen (769 / 754), epistemischer Filter 293 (327 / 344).
- Gepaart (gleiche 200 Online-Fälle): Ep. 22 gegen Ep. 12 0,36 ± 1,26 d langsamer, gegen Ep. 20 1,44 ± 1,16 d langsamer → beides n.s.
  Reihenfolge Ep. 12 < Ep. 20 > Ep. 22 ist mit einem Seed nicht von Rauschen zu trennen (Paarungsrauschen ~1 d); kein Trend über die TF-Absenkung belegbar.
- Validierung (beobachtete Aktion, 487 Zeilen/99 Fälle): Brier 0,325 (Ep. 20 0,313), Zeit-MAE 14,2 d (Ep. 20 16,1), Abdeckung 50/80/90/95 %
  = 47/84/92/97 % (Ep. 20 51/86/94/98 %). p_conform weiter ~15× zu niedrig (Klasse 0–0,1: vorhergesagt 1,6 %, beobachtet 33 %;
  0,1–0,2: 11,7 % vs 56 %). Ablehnung nach epi_C senkt Brier (0,325 → 0,197 bei 50 %), nach epi_T steigt die MAE (14,2 → 15,2) –
  epi_T zeigt die schwierigen Zeitfälle nicht an (passt zum Maskenbefund 12:30).
- Nachtrag 16:20 (Nutzer: „vom Bank-Lauf, was ist die durchschnittliche Konformität pro Fall?“): Bank 200 Fälle: 47 % voll konform,
  0,91 Abweichungen/Fall (Verteilung 0:94, 1:66, 2:19, 3:13, 4:2, 5:5, 6:1), mittlere Alignment-Fitness 0,960 (pm4py, ganzer Fall,
  = 1 − Abw./(Spurlänge + 3), Minimum 0,75, projizierte Spurlänge 18,2); Policy Ep. 22: 45 %, 0,985, Fitness 0,958.
  Skript `results_100k/laurens_1_ep22_20261207/fitness_je_fall.py`.

## 2026-12-07 12:30: Decoder-Masken je Suffix-Position – vorbereitet und am echten Modell geprüft, Einbau nach Ende der laufenden Policy-Läufe; Nebenbefund Konformität stark unterschätzt (Nutzer: „Ziehe mehrere Maskensätze … je eine Decoder-Maske für jede mögliche Position … aleatorisch = mittlere Varianz innerhalb, epistemisch = Varianz der Mittel zwischen den Sätzen“; Abzug ale/J bleibt: Nutzer „Nein“)

- Bisher (uncertainty_policy, `grouped_dropout.FixedMaskSession`): je Satz eine Encoder- und EINE Decoder-Maske für alle Positionen (gecacht je Schicht).
  Original-Paper: neue Decoder-Maske je Schritt und je Suffix. Neu `decoder_masks='per_position'`: je Satz Encoder-Maske fest, Decoder-Maske je
  Position aus (Saat, Schicht, Position) erzeugt, gleich für alle J Suffixe und alle Aktionen; Position = Decoder-Schritte seit der letzten Encoder-Anfrage.
  Alter Modus bleibt Standard in `grouped_dropout` (andere Skripte), der Sampler der uncertainty_policy bekommt `per_position` als Standard.
- Dateien vorbereitet in `results_100k/decoder_masken_je_position_20261207/` (grouped_dropout.py, sampler.py, Tests). Bestehende 7 Tests + 3 neue
  bestehen (Masken wechseln je Position, gleich innerhalb Satz, verschieden zwischen Sätzen; wiederholter Rollout = gleiche Masken; Blöcke = Gesamtziehung).
  Mini-Testmodell reagiert gar nicht auf Decoder-Masken (auch Null-Masken ändern nichts) → Wirkung nur am echten Modell prüfbar.
- Echtes Modell (Ep. 22, 11 Präfixe aus diagnose_ep12 × 2 Optionen, 10 × 30 Ziehungen, gleiche Saat; `real_probe.json`): 93–133 Positionsmasken je
  Rollout, gleiche Laufzeit (~19 s / 300 Ziehungen, 1 Prozess). Mittlere Restzeit gleich (Median 23,4 → 23,1 d). **Epistemische Zeitvarianz fällt:
  Median 8,9 → 0,0 d², Mittel 12,3 → 2,6; Anteil > 0 68 → 41 %** (Rohwert Median −1,9). Erwartbar: wechselnde Masken je Schritt mitteln die
  systematische Abweichung eines Satzes über die Schritte weg. Epistemische Konformitäts-Entropie unverändert (0,016 Bit ≈ Rauschboden).
- **Nebenbefund (Ep.-20-Validierung, schon vorhanden):** vorhergesagte Konformität fast immer ~2 % (Referenz-Median je Punkt 0,017–0,040),
  beobachtet 30 % (Vorhersage < 0,1) bzw. 60 % (0,1–0,2); Brier 0,31. Die Rangfolge trägt Signal, das Niveau ist um Faktor ~15 zu niedrig.
  Die Konformitätsschwelle der Policy ist relativ (Quantil der Kalibrierung) und vergleicht damit sehr kleine Zahlen.

## 2026-12-07 09:25: Laurens-1 Epoche 20 (TF 0,5) mit uncertainty_policy, q 0,8 – +3,68 d gegen Bank, gegen Epoche 12 +1,08 ± 1,11 d n.s. (Nutzer: „Starte Laurens1 mit Epoche 20 mit Decision Policy uncertainty_policy“)

- Lauf `policies/uncertainty_policy/results/online_200_ep20_q80_20261206_1228` (fertig 2026-12-06 15:41): neue Kalibrierung (200) +
  Validierung (100) mit Gewichten Ep. 20, dann Bank/Online je 200 Fälle; gleiche Seeds/Fälle/K 10 × J 30 wie Ep.-12-Lauf
  `online_200_q80_20261206_0003`. Checkpoint `results_100k/laurens_1_ep20_20261206/checkpoint_inference`.
- Durchlaufzeit Bank 23,03 → Policy 19,35 d (+3,68 d, 16,0 %, SE 1,33); Ep. 12 bei q 0,8: 20,43 d (+2,60, SE 1,20); Ep. 12 bei q 0,3: +4,15 d.
- Konform: Bank 47 % → Policy 42 % (Ep. 12 q 0,8 ebenfalls 42 %; q 0,3: 35 %). Abweichungen 0,98 (Ep. 12: 1,04).
- Eingriffe 205 statt 166 bei 904 bewerteten Entscheidungen; Rückfall „kein Kandidat“ 580 statt 627.
- Gepaart Ep. 20 gegen Ep. 12 (gleiche 200 Online-Fälle): 1,08 ± 1,11 d schneller → nicht signifikant; ein Simulatorseed,
  Paarungsrauschen ~1 d (Eintrag Simulator-Paarung). Explorativ, kein unberührter Abschlusstest.

## 2026-12-01 19:40: Online konformanz_v3zsg 73,6 % – konzept jetzt richtig gewählt, online trotzdem nur = kurzsichtiges Orakel; Regel +1,6 ± 1,1 n.s.

12 Seeds × 200, 300 Ziehungen, Aufbau F (`hebel2_20261201/online_konformanz_v3zsg.log`, Tabelle `kuenstliche_effekte_20261120/online_konformanz.md`,
Wahlen `hebel2_20261201/wahlen_v3zsg.md`), fertig 19:08. konformanz_v3zsg 73,6 % konform, 0,578 Abweichungen, DLZ 20,79 d.
Gepaart (konform, positiv = v3zsg besser): gegen Regel +1,6 ± 1,1 pp (n.s.), Orakel +0,5 ± 0,8, v3zsi +0,3 ± 0,8, v3zdms +0,3 ± 1,1, Bank +8,2 ± 1,0;
v3ztl vorn 1,5 ± 0,8 (knapp n.s.), sw0sv vorn 3,2 ± 1,1 (sig.), cf_rueckwaerts vorn 2,8 ± 1,1 (sig.). Abweichungen gegen Regel −0,008 ± 0,025 n.s.

Wahlen je Teilgruppe (Anteil „andere“, Ziel = beste Konformitäts-Kombination): konzept ≥ 11k **0,69** (Ziel andere; v3zsi 0,16, v3zdms 0,08,
sw0sv 0,65, Forest 0,67) – der Hebel-2-Gewinn kommt online an; konzept < 11k 0,00 (richtig); nachlegen ≥ 1,71 d 0,80 (Ziel andere, sw0sv 0,55,
Forest 0,88); nachlegen 0,84–1,71 d 0,36 (Ziel Regel, sw0sv 0,03); nach V. keine 0,24 / Car 0,16 (Ziel andere; sw0sv 0,20 / 0,35, Forest 0,15 / 0,16);
**leads < 11k 0,99 start** (Ziel withdraw = Regel; Orakel 1,00, sw0sv 0,46, Forest 0,00). Anteil wie Konformitäts-Ziel 0,619 (v3zsi 0,528,
v3zdms 0,470, Orakel 0,635, sw0sv 0,746, Regel 0,773, Forest 0,838).
Deutung: v3zsg entscheidet jetzt fast wie das kurzsichtige Orakel (Bank danach) und erreicht dessen Niveau (73,6 gegen 73,1 %). Der Gewinn an konzept
≥ 11k wird aufgezehrt durch leads < 11k (start ist nur mit Bank danach besser, mit guter Folgeentscheidung withdraw – Abstimmung zwischen Punkten,
kein Lernfehler) und nachlegen 0,84–1,71 d (36 % falsch). Die Lücke zu sw0sv / Forest (≈ 3 pp) liegt damit überwiegend in der Kurzsichtigkeit
der Bewertung (gelernte Fortsetzungen mit Bank danach), nicht mehr an konzept.

## 2026-12-03 02:10: „länger trainieren“ abgeschlossen – Lernrate egal (A = B), längeres Training holt Schleifen/O_Sent teilweise, Restzeit-Effekt bleibt falsch (`batch_besetzung_20261202/freies_ziehen_weiter_auswertung.md`, `zztf1_weiter_20261202/event_probe_lernkurve.md`)

- Event-Probe Ep. 21: A (1e-4) O_Cancelled nach A_Complete 63 %, neues Angebot nach suspend 10 %; B (1e-5) 48 % / 5 % (B Ep. 19–21: 49 / 45 / 48 %).
  Das A-Plus bei Ep. 21 ist ein einzelner Stand (~1,5× Unsicherheit).
- Freies Ziehen, beobachtete Option, extra − senden (echt | ZZ-TF1 Ep. 15 | Ep. 18 | A Ep. 21 | B Ep. 21):
  Phasen-Schritte +1,11 | +0,16 | +0,33 | +0,37 | +0,33 (± 0,03); O_Sent +1,06 | +0,54 | +0,80 | +0,83 | +0,89 (± 0,01);
  Phasen-Dauer +1,82 | +0,03 | +0,27 | +0,22 | +0,21 d (± 0,10); Restzeit +3,30 | −0,32 | −0,23 | −0,20 | −0,16 d (± 0,13);
  cancelled +0,09 | +0,04 | +0,04 | +0,04 | +0,04. Gegenfaktisch je Fall gleich. Gültigkeit 0,5 / 0,35 je 100 (unverändert gut).
- Lesart: (1) **Lernrate:** A und B sind bei gleicher Länge praktisch gleich (nur O_Sent B +0,06 ± 0,01) → eine kleinere Lernrate am Ende
  bringt nichts. (2) **Länger trainieren** (Ep. 15 → 18, Warmstart mit zurückgesetzten AdamW-Momenten/GradNorm-Gewichten als Störgröße): das
  zweite Angebot wird öfter verschickt (51 → 75–84 % der echten Differenz), die Nachfass-Schleifen verdoppeln sich (14 → 30–33 %), die
  Phasen-Dauer kommt von 0 auf ~0,25 d zurück (Ep. 12 hatte schon +0,34). Ep. 18 → 21 ändert nichts mehr. (3) Der **Restzeit-Effekt bleibt
  negativ** (−0,2 statt +3,3 d) → für die Durchlaufzeit-Entscheidung beim Nachlegen ist kein Gewinn zu erwarten; Engpass bleibt das
  neue Angebot während des Nachfassens (5–10 %) und die Zeit danach.

## 2026-12-03 01:55: „länger trainieren“ – A Ep. 20/21, B Ep. 20; Begleiter war um 00:23 mit tmux beendet, Rest läuft nach (`zztf1_weiter_20261202/event_probe_lernkurve.md`)

Event-TF-Probe, Anteil der echten Differenz extra − senden (Unsicherheit ~12 % bei O_Cancelled, ~18 % bei neuem Angebot), Ep. 18 → A (1e-4) 19 / 20 / 21
bzw. B (1e-5) 19 / 20:
- zweites O_Sent: 89 → A 96 / 95 / 90, B 94 / 95 % (gesättigt).
- Abbruch nach suspend: 90 → A 90 / 99 / 99, B 87 / 89 %.
- **O_Cancelled nach A_Complete: 44 → A 45 / 44 / 63, B 49 / 45 %** – A springt erst bei Ep. 21 (ein Stand, ~1,5× Unsicherheit).
- **neues Angebot nach suspend: 5 → A 10 / 8 / 10, B 5 / 6 %** – bleibt in beiden Armen fern der Wahrheit.
- Lernrate: bisher kein klarer Unterschied A gegen B; die kleinere LR bringt nichts Sichtbares. B Ep. 21 fehlt noch.
- Panne: `bpic17_psp_zztf1_weiter.sh` startete den Begleiter mit `&`, wartete aber nur auf die Trainings → nach 00:23 endete tmux und mit
  ihm der Begleiter (B Ep. 21 ungeprüft, freies Ziehen nicht gestartet). Skript korrigiert (`wait $PW`). Nachholen: B Ep. 21 aus last.pt
  (00:23 = Ep. 21), Event-Probe, dann freies Ziehen Ep. 18 / A ep21 / B ep21 (`begleiter_nachholen.py`, tmux psp_weiter_rest, ab 01:54).

## 2026-12-02 16:13: ZZ-TF1 Training vs. Validierung je Epoche, Event und Zeit getrennt – keine Überanpassung; der Trainer-Validierungsverlust läuft immer frei (`verlust_train_val_20261202/auswertung.md`; Nutzer: „trifft das LSTM die Zeiten der Trainingsfälle immer genauer, während es auf neuen Fällen schlechter wird?“)

- Checkpoints Ep. 3/6/9/12/15, je 1.500 Fälle aus Training / Validierung (Split exakt nachgebaut, Skalierer gleich) / Test, nächste 10
  Events, gepaart über Epochen.
- **Teacher Forcing 1 (wie der Trainingsverlust): alle Mengen werden gleich viel besser.** Ep. 3 → 15 Event-CE −0,064 / −0,065 / −0,062
  (± 0,003), Fallzeit-MAE −0,09 / −0,08 / −0,08 d, Abstand-MAE −0,010 / −0,011 / −0,012 d. Lücke Training − Test bei Ep. 15 ≈ 0 (CE 0,331 /
  0,328, Abstand-MAE 0,523 / 0,513). Ab Ep. 9 flach. Nebenbefund: Abstand-σ halbiert sich (Logvar −1,4) bei nur −2 % MAE; der attenuierte
  Abstandsverlust ist auf den Validierungsfällen flach (n. s.).
- **Ursache des steigenden Validierungsverlusts:** net.eval() schickt das Modell immer in den Validierungszweig (dropout_uncertainty_model.py
  forward, `if validation:`), also frei laufend mit argmax, egal welche TF-Quote. Frei gerechnet steigt die Event-CE auf Training,
  Validierung und Test gleich (+0,84 ± 0,05) bei leicht steigenden Treffern (schärfere Logits); die Zeit bleibt fast gleich.
- **Korrektur 15:30:** „gleiche TF-Quote“ war falsch. Der Anstieg ist keine Überanpassung, „fertige Modelle = schlechteste Val-Epoche“ ist
  ohne Belang. Der Trainer-Validierungsverlust taugt nicht zur Checkpoint-Wahl bei TF1-Modellen. Batchgröße und Lernrate lassen sich von
  dieser Seite nicht begründen.
- Nachtrag 22:20 (Nutzer: „wurde bei TF die Lernrate angepasst?“): ZZ-TF1 lief alle 15 Epochen mit 1e-4. Der Plateau-Scheduler (×0,1,
  patience 15, psp_model.py ~1364) hängt am Trainer-Validierungsverlust, also am frei laufenden Verlust, und kann in 15 Epochen nie
  greifen. Wo die LR in längeren TF1-Läufen fiel (wp150: 1e-5 ab Ep. 22, 1e-6 ab 38, 1e-7 ab 54; OE-TF1: 1e-5 ab Ep. 18), war der Auslöser
  das Minimum des frei laufenden Verlusts (wp150 Ep. 5, OE-TF1 Ep. 1) plus 15 Epochen, nicht ein Stillstand des TF-Lernens. Ein
  sauberer LR-Vergleich läuft in psp_weiter (A 1e-4 / B 1e-5 ab Ep. 18): nach Ep. 19 gleich.

## 2026-12-02 15:30: Verlustverläufe aus den Trainingslogs (Nutzer: „Ist der Trainingsverlust von Epoche zu Epoche stark gesprungen?“; Zusammenschau, keine neue Messung)

- **Trainingsverlust (attenuiert) springt unter festem TF nicht.** ZZ-TF1 1,40 / 0,86 / 1,33 / 1,59 / 1,64 / 1,59 / 1,43 … 1,47 (ab Ep. 4 ±0,1;
  das Stehen ist laut 11-17 die GradNorm-Zusammensetzung), (c)-TF1 −0,73 → −4,24 glatt, RCT-Basis −1,46 → −5,33 glatt, Basis simv3
  −1,14 → −4,70 glatt, v3zsg (warm) −3,549 … −3,558 praktisch konstant; wp150 nach LR-Senkung (Ep. 22) ±0,05, ein Ausreißer Ep. 45 (−1,98).
  Große Sprünge nur Ep. 1 → 2 und in Abfall-Läufen beim Übergang (ZZ Ep. 3 → 5: 1,52 / −0,14 / −2,36) – dort ändert sich das Ziel, kein
  Instabilitätszeichen; attenuierte Verluste sind über TF-Stufen nicht vergleichbar.
- **Auffällig ist der Validierungsverlust** (Korrektur: er läuft immer frei mit argmax, nicht bei der TF-Quote – siehe Eintrag darüber): in jedem TF1-Lauf steigt der Standard-Validierungsverlust ab Ep. 1
  (bzw. Ep. 5 bei wp150) monoton: ZZ-TF1 9,48 → 12,87, (c)-TF1 9,59 → 13,13, RCT-Basis 9,52 → 12,58, Basis simv3 9,81 → 12,27, wp150 9,02 (Ep. 5)
  → 11,30, ED25 12,19 → 12,74; der attenuierte Val-Verlust steigt mit (ZZ-TF1 323 → 402). Der Trainer speichert die **letzte** Epoche
  (trainer.py ~350–357), der Plateau-Scheduler (patience 15) greift in 15 Epochen nicht → alle fertigen TF1-Modelle stammen aus der Epoche mit
  dem schlechtesten Val-Verlust.
- **Korrektur zur Deutung vom 11-18 („Artefakt der Verlustzusammensetzung“):** der Standard-Val-Verlust ist die ungewichtete Summe aus CE und MSE der
  Mittelwerte je Ausgabe (validation_epoch, keine GradNorm-Gewichte). Die Verlust-je-Ausgabe-Diagnose vom 11-17 verglich Modelle bei Ep. 6,
  nicht Epochen. Der Anstieg ist also nicht erklärt – möglich: Zeit-μ driftet, weil σ den Fehler aufnimmt, oder echte Überanpassung.
  Prüfung (nicht gestartet): verlust_je_ausgabe.py auf ZZ-TF1 Ep. 3/6/9/12/15 → welche Ausgabe steigt.
- Für die TF-Sweep-Idee des Nutzers (Abfall 1 → Untergrenze, beste Epoche wählen): Sprünge sind kein Problem für die Checkpoint-Wahl, die
  Epochenzahl aber schon (Val-Verlust steigt je Epoche) → Läufe mit fester Untergrenze und TF1-Kontrolle bei gleicher Epochenzahl statt langem
  Abfall. Vorwissen 11-17 11:08: ZZ-Zwischenstände 0,73 … 0,20 und Piloten 0 / 0,5 / 0,8 / 1,0 ohne günstigen Zwischenwert; offen ist nur der
  Bereich 0,9–0,95, ausgelernt, volle Daten, mit Prüfstand-Wahrheit in v3.

## 2026-12-03 18:45: ZZ mit TF-Stufen – Ep. 13 / 14 (TF 0,76 / 0,74)

- Gezogen Δ Nachfass-Schritte +1,07 / +0,75 (echt +1,11), Δ O_Sent +1,24 / +0,76 (+1,06), Δ Restzeit +0,85 / +0,90 (+3,30); Restzeit-Effekt
  steigt seit Ep. 10 stetig (0,13 / 0,36 / 0,59 / 0,85 / 0,90). Ungültig 4,8 / 5,0 je 100 (innerhalb 3,5 / 3,8), ohne Ende 16 / 19 %.
- Event-TF-Probe: O_Cancelled 132 / 22 % (schwankt weiter stark), neues Angebot 18 / 13 %, Abbruch 55 / 46 %, zweites O_Sent 84 / 73 %.

## 2026-12-03 16:30: ZZ mit TF-Stufen – Zwischenstand Ep. 8–12 (TF 0,86 → 0,78): gezogene Effekte wachsen deutlich, Gültigkeit sinkt mit

- Gezogen (extra − senden, echt +1,11 / +1,06 / +3,30) Ep. 8 / 9 / 10 / 11 / 12: Nachfass-Schritte +0,27 / +0,36 / +0,16 / +0,28 / **+0,69**,
  O_Sent +0,55 / +0,96 / +0,67 / +0,69 / **+0,97**, Restzeit +0,16 / +0,05 / +0,13 / +0,36 / **+0,59** – ZZ-TF1 erreichte bei keiner Epoche mehr als
  +0,25 / +0,72 / −0,10. Ungültig je 100 2,8 / 3,0 / 3,3 / 3,6 / 4,4 (innerhalb 2,0 … 3,2), ohne Ende 6 / 11 / 11 / 10 / 16 % (ZZ-TF1 0,7 / 2 %).
- Event-TF-Probe: zweites O_Sent 57–84 %, Abbruch 31 → 46 %, neues Angebot 8 → 18 % (ZZ-TF1 nie > 13 %), O_Cancelled springt 84 / 11 / 10 / 61 %
  (instabil).
- Deutung (vorläufig): Bei TF ~0,8 entsteht der Zielkonflikt wie erwartet, aber die Effekte wachsen früher und stärker als bei den
  ZZ-Zwischenständen. Offen, ob der Restzeit-Effekt über gültige Pfade entsteht oder über ungültige Schritte / fehlende Enden (bei ZZ trugen
  ungültige Schritte bis 43 % der Restzeit) – prüfbar durch freies Ziehen mit Kennzahlen nur über gültige Ziehungen.

## 2026-12-03 10:30: ZZ mit TF-Stufen – Zwischenstand Ep. 1–7 (TF 1,00 → 0,88) + Vergleichswerte der Gültigkeit (`zz_tfstufen_20261202/verlauf.md`, `batch_besetzung_20261202/freies_ziehen_gueltig_basis_*`)

- Vergleich (gleiches freies Ziehen, 650 / 1.300 Testprefixe, neue Gültigkeits-Kennzahl): echt 0,0 / 0,0 ungültig je 100, 0 % ohne Ende;
  ZZ-TF1 Ep. 6 0,7 / 0,4, 1 % ohne Ende; ZZ-TF1 final 0,7 / 0,5, 2 %; **ZZ Ep. 9 (TF 0) 37,1 / 20,9, 47 % ohne Ende, aber Δ Nachfass-Schritte
  +3,39 (echt +1,11), Δ O_Sent +1,13 (+1,06), Δ Restzeit +4,89 (+3,30)** – Effekte da, überzeichnet, bei ungültigen Abläufen.
- TF-Stufen Ep. 1 / 2 / 3 / 4 / 5 / 6 / 7: ungültig zwischen 11,7 / 3,4 / 2,2 / 2,0 / 1,9 / 2,0 / 2,5 je 100 (innerhalb 6,8 … 1,2 … 1,7), ohne Ende
  17 / 5 / 4 / 4 / 4 / 5 / 6 % → schon bei TF 0,90–0,88 rund dreimal so viele ungültige Übergänge wie ZZ-TF1 nach gleich vielen Epochen (0,7),
  Tiefpunkt Ep. 5, danach steigend.
- Gezogene Effekte Ep. 6 / 7: Δ Nachfass-Schritte +0,08 / +0,12, Δ O_Sent +0,33 / +0,37, Δ Restzeit +0,02 / +0,13 ≈ ZZ-TF1 Ep. 6 (+0,09 / +0,31 / −0,10).
  Event-TF-Probe Ep. 6: zweites O_Sent 60 % (ZZ-TF1 Ep. 6 53 %), Abbruch 11 % (16 %), O_Cancelled 3 % (4 %), neues Angebot 4 % (8 %) → lernt bisher
  im Tempo von ZZ-TF1. Noch kein Unterschied außer der früh steigenden Ungültigkeit; aussagekräftig wird der Bereich TF 0,7–0,5 (Ep. 16–26).

## 2026-12-03 02:05: ZZ mit TF-Stufen vorbereitet und getestet – **Teil 1 gestartet 02:04 (tmux psp_tfstufen, 51 Epochen, kalt; Nutzer: „ja“)** (Nutzer: „ZZ, TF und 1e-4, jede Epoche mit 0,02 TF weniger, Rest auf 0; wenn es anhält, kann ich nachtrainieren“)

- Neu im Code (abwärtskompatibel): trainer.py `tf_step` / `epoch_offset` (TF = max(Untergrenze, 1 − 0,02 · (Gesamtepoche − 1))) und je Epoche
  voller Stand `resume.pt` (Gewichte, AdamW, Scheduler, GradNorm-Gewichte + Optimierer + Anfangsverluste l0, Zufallszustände, Gesamtepoche;
  wird jetzt in jedem Training geschrieben); psp_model `_resume_trainer` (resume_from), `lr_plateau` False = feste Lernrate;
  train_psp_real.py `--tf-step`, `--resume-from`, `--constant-lr`.
- Rauchtest (300 Fälle, CPU): TF 1,00 / 0,98 / 0,96 mit „Gesamtepoche“-Zeilen; 2 Epochen + 1 Epoche weiter mit --resume-from ist **bitgleich**
  zu 3 Epochen am Stück (max. Gewichtsdifferenz 0,0, GradNorm-Gewichte gleich, Validierung 8,3144 = 8,3144). Testordner gelöscht.
- Lauf: `data/bpic17_psp_zz_tfstufen.sh <teil> <epochen> [resume_ep<N>.pt]`, Tag ..._zaehler_zeit_tfstufen_teil<k>, kalt (wie ZZ / ZZ-TF1),
  LR 1e-4 fest, TF 0 ab Ep. 51. Begleiter `zz_tfstufen_20261202/begleiter_tfstufen.py`: je Epoche Checkpoint + resume_ep<N>.pt + Modell
  (~156 MB), Event-Probe, freies Ziehen mit Gültigkeit (neu in freies_ziehen_nachfassen.py: ungültige Übergänge zwischen / innerhalb je 100
  gegen die Übergänge aller Nicht-Testfälle) → verlauf.md.
- Prognose vorab (12-02 abends): ähnlich ZZ-TF1 bis TF ~0,7, dann steigende Ungültigkeit, Fernsignal erst nahe TF 0 mit ~40 + 25 ungültigen
  je 100; überraschend wäre eine Epoche mit < 2 ungültigen je 100 bei gezogenen Nachfass-Schritten ≥ +0,5 (echt +1,1) und O_Sent ≈ +1,0.

## 2026-12-02 22:05: Zwischenstand „länger trainieren“ (Ep. 16–18, A / B Ep. 19) – O_Cancelled verdoppelt sich, neues Angebot bleibt flach (`zztf1_weiter_20261202/event_probe_lernkurve.md`)

Event-TF-Probe, Anteil der echten Differenz extra − senden, ZZ-TF1 Ep. 15 → 16 / 17 / 18 → A (1e-4) / B (1e-5) Ep. 19:
- zweites O_Sent: 91 → 93 / 96 / 89 → 96 / 94 % (gesättigt).
- Abbruch nach suspend: 78 → 81 / 93 / 90 → 90 / 87 % (jetzt ~gesättigt).
- **O_Cancelled nach A_Complete: 23 → 21 / 41 / 44 → 45 / 49 %** (+0,012 → +0,022–0,024; Kriterium „deutlich über ~12 %“ erfüllt).
- **neues Angebot nach suspend: 2 → 6 / 4 / 5 → 10 / 5 %** (kein Wachstum).
- Deutung: Der Nutzer hatte für O_Cancelled recht – weiteres Training bringt dort noch etwas (Sprung bei Ep. 17). Einschränkung: Der Warmstart
  setzt AdamW-Momente und GradNorm-Gewichte zurück; ob der Sprung von der Länge oder vom Neustart kommt, trennt dieser Aufbau nicht. Das neue
  Angebot während des Nachfassens bleibt auch nach 3–4 Zusatz-Epochen bei ~5 %. A vs. B nach einer Epoche noch gleich. Offen: A / B Ep. 20 / 21
  und das freie Ziehen am Ende (~00:30).

## 2026-12-02 16:20: ZZ-TF1 länger trainieren gestartet (Plan des Nutzers; `data/bpic17_psp_zztf1_weiter.sh`, tmux psp_weiter)

- Abschnitt 1: warm vom fertigen ZZ-TF1 (= Netz nach Ep. 15, kein Bestwert-Stand) 3 Epochen mit 1e-4 → Ep. 16–18 (TAG ..._tf1_weiter18).
- Abschnitt 2 ab Ep. 18 parallel: Lauf A 3 Epochen 1e-4 (..._weiter21_lr1e4, Kontrolle, insgesamt 6 Zusatz-Epochen), Lauf B 3 Epochen 1e-5
  (..._weiter21_lr1e5, Lernratenvergleich bei gleicher Dauer). Sonst wie ZZ-TF1; Plateau-Scheduler greift in 3 Epochen nicht.
- Einschränkung: Warmstart setzt AdamW-Momente und GradNorm-Gewichte zurück (last.pt hat nur Gewichte) – betrifft Abschnitt 1 und beide Äste gleich.
- Begleiter `zztf1_weiter_20261202/begleiter_weiter.py`: je Epoche Checkpoint + Event-TF-Probe (Labels „ZZ-TF1 ep16–18“, „A (1e-4) ep19–21“,
  „B (1e-5) ep19–21“) → `event_probe_lernkurve.md` (dort und in batch_besetzung_20261202/); am Ende freies Ziehen für Ep. 18 / A ep21 / B ep21
  (`batch_besetzung_20261202/freies_ziehen_weiter_auswertung.md`). Dauer ~3,5 h Abschnitt 1 + ~4 h Abschnitt 2 (parallel zu v3zsgb).
- Erfolgskriterium (vorab): O_Cancelled nach A_Complete (Ep. 15: 23 %, SE der echten Differenz 0,006 ≈ 12 %) und neues Angebot nach suspend
  (2 %, SE ≈ 18 %) wachsen deutlich über diese Unsicherheit; dazu mehr gezogene Nachfass-Schritte (Ep. 15 +0,16, echt +1,11).

## 2026-12-02 16:30: Event-TF-Probe als Lernkurve – häufige Abhängigkeit sättigt bei Ep. 9, seltene bleiben ab Ep. 9 stehen (`batch_besetzung_20261202/event_probe_lernkurve.md`; Nutzer: „Es sieht doch viel mehr so aus, als müsste man einfach länger trainieren?“)

Nachgerechnet ZZ-TF1 ep6 / ep9 und der Parallellauf ZZU-TF1 ep3 … final (gleiche Probe, 1.500 / 1.500 Trainingsfälle). Anteil der echten
Differenz extra − senden, ZZ-TF1 ep3 / 6 / 9 / 12 / 15 | ZZU-TF1 ep3 / 6 / 9 / 12 / 15 | T-Learner:
- zweites O_Sent (echt +0,118 ± 0,018): 3 / 53 / 94 / 87 / 91 % | 5 / 64 / 87 / 89 / 96 % | 93 % → bei Ep. 9 gesättigt.
- Abbruch nach suspend (−0,050 ± 0,013): −12 / 16 / 56 / 59 / 78 % | −12 / 19 / 42 / 34 / 37 % | 86 % → bei ZZ-TF1 bis Ep. 15 steigend, bei ZZU ab Ep. 9 flach.
- O_Cancelled nach A_Complete (+0,049 ± 0,006): 0 / 4 / 23 / 17 / 23 % | 0 / 2 / 13 / 7 / 9 % | 67 % → ab Ep. 9 flach.
- neues Angebot nach suspend (+0,038 ± 0,007): 2 / 8 / 11 / 5 / 2 % | 2 / 8 / 13 / 12 / 9 % | 27 % → Höhepunkt Ep. 9, danach wieder weniger.
- Deutung: Lernen in Ep. 3 → 9 deutlich (Nutzer hat recht, dass Epochen dort viel bringen); von Ep. 9 bis 15 (~22.000 Updates, LR 1e-4 konstant)
  wachsen die beiden seltenen Übergänge in beiden Läufen nicht weiter, nur „Abbruch“ in ZZ-TF1. Der T-Learner-Gewinn (67 / 27 %) kommt
  vermutlich aus der Aufteilung (Aktions-Arm sieht nur Aktions-Fälle, braucht kein Fernsignal), nicht aus der Länge – ungeprüft.
  Sauberer Test für „länger trainieren“: ZZ-TF1 ab Ep. 15 weiter (z. B. 6 Ep. 1e-4, dann 3 Ep. 1e-5), Event-Probe je Epoche (~5 min je Stand).

## 2026-12-02 16:00: Event-TF-Probe Nachfassen – häufige Abhängigkeiten werden über die Epochen gelernt, seltene (neues Angebot im Nachfassen, O_Cancelled) nicht (`batch_besetzung_20261202/event_probe_nachfassen.py/.md`; Nutzer: „ja, halte beide an und mach die Event-Probe“)

L2-Test und tlsvk-Kette ab Ep. 6 um ~15:35 angehalten (tmux psp_l2 / psp_tl6 beendet, Prozesse beendet; Ordner psp_training_..._ep3_l2null /
_l2kontrolle bleiben liegen). Probe: unter TF 1 an jeder Entscheidungs-Stelle der Nachfass-Phase die vorhergesagte Verteilung des nächsten
Events (Logit-Rauschen wie beim Ziehen, 8 MC-Durchläufe) vs. echte Häufigkeit an denselben Stellen; 1.500 / 1.500 Nicht-Testfälle (Training)
und die 413 / 1.200 Testfälle der TF-Probe (gleiches Bild). Werte Training, Differenz extra − senden (echt | ZZ-TF1 ep3 / ep12 / final | T-Learner | tlsvk):
- nach W_Call after offers|suspend: **O_Create Offer +0,038** | +0,001 / +0,002 / +0,001 | +0,010 | +0,020 → von ZZ-TF1 nie gelernt;
  ate_abort −0,050 | +0,006 / −0,029 / −0,039 | −0,043 | +0,010 → über die Epochen gelernt (bis ~80 %).
- nach A_Complete: **O_Cancelled +0,049** | 0,000 / +0,009 / +0,012 | +0,033 | +0,009; suspend −0,049 | 0,000 / −0,008 / −0,006 | −0,039.
- nach O_Sent in der Phase: **zweites O_Sent +0,118** | +0,004 / +0,103 / +0,108 | +0,109 | +0,097 → bei Ep. 3 noch nicht, ab Ep. 12 ~90 %;
  ate_abort −0,071 | −0,020 / −0,062 / −0,069.
- ZZ final (freier Lauf) unter TF verzerrt (resume nach suspend 0,23 / 0,40, suspend nach resume 0,70–0,76) – passt zu den ungültigen Übergängen.
- Deutung: Der Event-Decoder lernt die Abhängigkeit „zwei Angebote“ dort, wo sie häufig vorkommt (zweites O_Sent, weniger Abbrüche), und
  zwar mit mehr Epochen (Ep. 3 → 12); die seltenen Übergänge (neues Angebot während des Nachfassens, ~4 pp; O_Cancelled nach A_Complete,
  ~5 pp) lernt ZZ-TF1 nicht, der T-Learner-Arm O_Cancelled zu ~⅔, neues Angebot zu ~¼. Gleiches Muster wie die v3-TF-Proben K1–K4
  („in Reihenfolge der Häufigkeit gelernt“). Passt zum freien Ziehen: ZZ-TF1 ep12 +0,25 Nachfass-Schritte / O_Sent +0,72, T-Learner +0,35 / +0,99
  (echt +1,11 / +1,06). Für die Event-Seite hat längeres Training bis Ep. 12 also geholfen – Gegenteil der (falschen) Lesart der Zeit-Probe.

## 2026-12-02 15:25: Freies Ziehen auf denselben Testprefixen – der Nachfass-Effekt steckt im Event-Pfad (mehr Nachfass-Schleifen), nicht in der Zeit je Schritt; **Korrektur der TF-Probe-Deutung von 15:00** (`batch_besetzung_20261202/freies_ziehen_auswertung.md`)

650 extra + 1.300 senden echte Testfälle (Nachlegen-Entscheidung, ohne Auswahl nach der Zukunft), beide Optionen je 20 Ziehungen.
Korrektur im Skript (15:30): gezogene Suffixe beginnen mit dem Options-Event (option_as encoder), die echten Verläufe zuerst erst danach →
echte Seite neu ab dem Options-Event; Phasen-Größen davon unberührt.
- **Echt** (beobachtet, extra − senden): Nachfass-Dauer +1,82 ± 0,47 d (Fälle mit Phase +2,32), Phasen-Schritte +1,11 ± 0,17, O_Sent +1,06
  (Simulator 1,07), Validierung erreicht −0,09, Restzeit +3,30 ± 0,64. **Zerlegung echt: Dauer = 1,07 + 1,16·Schritte + 0,22·extra** → der Effekt
  ist fast ganz „mehr Nachfass-Schleifen“ (je ~1,2 d), bei gleicher Schrittzahl nur +0,22 d.
- **Gezogen** (beobachtete Option, extra − senden): Nachfass-Dauer ZZ-TF1 ep3 / ep6 / ep12 / final −0,00 / +0,04 / +0,34 / +0,03, T-Learner +0,02,
  tlsvk −1,97; Phasen-Schritte +0,00 / +0,09 / +0,25 / +0,16, T-Learner +0,35 (echt +1,11); O_Sent +0,26 / +0,31 / +0,72 / +0,54, T-Learner +0,99
  (richtig!), tlsvk +0,53; Restzeit −0,27 / −0,10 / −0,15 / −0,32, T-Learner +0,02, tlsvk +1,83. Gegenfaktisch je Fall (beide Optionen) gleich.
  → Selbst wenn das zweite Angebot richtig verschickt wird (T-Learner), zieht kein Netz nach dem Extra-Angebot mehr Nachfass-Schleifen:
  der Effekt geht im **Event-Decoder** verloren (Fortsetzungswahrscheinlichkeit der Schleife hängt nicht an der Option / den zwei Angeboten).
- **tlsvk**: Extra-Arm erreicht nur in 10 % der Ziehungen das Nachfassen und in 7 % die Validierung (senden 100 / 73 %), Zeit bis Nachfassen
  12,2 d → die Restzeit-Differenz +1,83 entsteht über unrealistische Pfade (verdeckte Kalibrierung, vgl. olsv-Realismus 23.11.).
- **Korrektur TF-Probe (15:00):** Unter TF bekommt das Netz die echten Phasen-Events, also auch die zusätzlichen Schleifen. Zerlegung der
  TF-Vorhersage: ZZ-TF1 ep3 gez = −3,07 + 1,65·Schritte − 0,23·extra, final −0,41 + 1,32·Schritte − 0,39·extra, T-Learner 1,36 / −0,50,
  tlsvk 1,56 / −0,25 (echt 1,16 / +0,22). → Die TF-Probe misst vor allem die Zeit je Schleifen-Schritt mal die echte Schrittzahl, **nicht**
  Optionswissen; der Options-Anteil ist bei allen Netzen negativ. Der „Abbau über die Epochen“ (Ep. 3 − 15 = 0,49 d) ist zu ~⅔ die Steigung je
  Schritt, die sich der echten nähert (1,65 → 1,32, echt 1,16), zu ~⅓ der Options-Anteil (−0,23 → −0,39). Die Schlüsse „früh gelernt, später
  verloren“ und „frühere Basis behält den Effekt“ sind damit hinfällig; das freie Ziehen zeigt auch keinen Vorteil von ep3 / ep6.
- Folge für die 15:10 gestarteten Läufe: L2-Test und tlsvk-Kette ab Ep. 6 beruhen auf der falschen Deutung (Empfehlung an den Nutzer: anhalten).
  Passende Messung stattdessen: Event-TF-Probe – unter TF je Schleifen-Schritt die vorhergesagte Fortsetzungswahrscheinlichkeit
  (z. B. nach W_Call after offers|suspend: resume vs. Validierung / Ende) extra vs. senden gegen die echten Häufigkeiten.

## 2026-12-02 15:10: Drei Folgeschritte gestartet (Nutzer: freies Ziehen auf denselben Testprefixen, frühere Checkpoints als Basis, L2-Test)

- **Freies Ziehen** (`batch_besetzung_20261202/freies_ziehen_nachfassen.py`, tmux psp_freies_ziehen, CPU 12 Prozesse): 650 extra + 1.300
  senden echte Testfälle mit Nachlegen-Entscheidung (ohne Auswahl nach der Zukunft; 684 davon in der TF-Probe), beide Optionen je 20
  Ziehungen, Modelle ZZ-TF1 ep3 / ep6 / ep12 / final, T-Learner (ZZ-TF1), tlsvk. Auswertung `freies_ziehen_auswerten.py` (beobachtete Option
  echt vs. gezogen, TF-Fälle, gegenfaktisch je Fall, kumulierte Zeit nach k Schritten).
- **L2-Test** (`data/bpic17_psp_l2_test.sh`, tmux psp_l2; Begleiter `l2_test_20261202/begleiter_l2.py`): zwei Läufe warm vom ZZ-TF1 Ep. 3,
  6 Epochen, sonst wie ZZ-TF1 – l2null (`--regularization 0`, neuer Schalter in train_psp_real.py → params regularization_term) und
  l2kontrolle (1e-4; Kontrolle für den Neustart von Optimierer/GradNorm). Je Epoche Checkpoint + TF-Probe → `l2_test_20261202/tf_probe_l2.md`.
- **tlsvk-Kette ab Ep. 6** (`data/bpic17_psp_tl_ep6.sh`, tmux psp_tl6, startet nach dem Laden der L2-Läufe): T-Learner-Arme (40/20 Ep.) →
  Suffix-Verlust (10/5) → Kalibrierung c = 3 (10/5), Rezept unverändert, nur Basis ZZ-TF1 Ep. 6; Hülle `t_learner_ep6_svk(_crn).pkl`; danach
  TF-Probe, freies Ziehen, Prüfreihe (Label „T-Learner ep6 Suffix-Verlust + Kalibrierung (Zufallszahlen je Event)“) und online Arm
  `tlsvk6_fest300` (12 Seeds, gegen tlsvk_fest300 in f_zwoelf_auswerten). Fortschritt `tl_ep6_20261202/fortschritt.log`.
- Hilfen: tf_probe_nachfassen.py mit PROBE_NAME (Ausgabename) und festen Fällen aus tf_probe_faelle.pkl; freies_ziehen mit ZIEH_NAME.

## 2026-12-02 15:00: TF-Probe Nachfassen nach Extra-Angebot je Checkpoint – ZZ-TF1 kennt den Effekt nach Ep. 3 fast ganz und verliert ihn mit jeder weiteren Epoche (`batch_besetzung_20261202/tf_probe_nachfassen.py/.md/.csv`; Nutzer: „ja, mach die TF-Probe auf den Checkpoints“)

Feste echte Testfälle (kein Modell hat sie gesehen): 413 extra, 1.200 senden (zufällig); Prefix bis Options-Event, Decoder mit den echten
Events (TF 1), Summe der vorhergesagten Abstände von W_Call after offers|start bis W_Validate application|start, 4 MC-Durchläufe;
„mu“ = Summe der Mittel, „gez.“ = Erwartung mit Abschneiden bei 0 wie beim Ziehen. Prüfsumme der echten Abstände exakt (0,0000 d).
Echt auf diesen Fällen: extra 11,25, senden 9,84 → **+1,41 d**.
- ZZ-TF1 Ep. 3 / 6 / 9 / 12 / 15: gez. +1,46 / +1,34 / +1,26 / +1,18 / +0,97 (104 / 95 / 90 / 84 / 69 %), mu +1,12 / 1,09 / 0,96 / 0,85 / 0,62
  (SE je Wert 0,17–0,29). Gepaart auf denselben Fällen: Ep. 3 − Ep. 15 = +0,49 ± 0,11 (gez.), +0,50 ± 0,10 (mu); Ep. 12 − 15 +0,21 ± 0,06.
  → **Der Effekt ist unter TF früh gelernt und wird mit mehr Epochen systematisch kleiner** – längeres TF1-Training würde ihn nicht
  deutlicher machen, sondern weiter abbauen. Vermutung (ungeprüft): der L2-Term im Verlust (regularization_term 1e-4, dropout-skaliert auf
  die LSTM-Zellen, trainer.py:607; AdamW selbst mit weight_decay 0 laut Log) und lokale Eingaben (Event, Zähler) verdrängen das schwache
  Fernsignal, sobald der Datenverlust flach ist.
- ZZU-TF1 final +1,13 (80 %), + Restzeit-Hilfsziel +0,93, ZZ-TF1 (RCT) +1,27 (90 %), T-Learner (ZZ-TF1) +0,89 (63 %), tlsv +1,32, tlsvk +1,35
  (96 %; tlsvk − T-Learner gepaart +0,46 ± 0,09 → der Suffix-Verlust holt den TF-Effekt zurück).
- ZZ (freier Lauf): mu ≈ 0 (Zeit steckt fast ganz in σ, unter TF nicht ihr Arbeitsbereich); gez. +0,83 … +1,38, final +2,19 (156 %, aufgebläht wie in der Prüfreihe).
- Vergleich mit dem Ziehen (Prüfreihe, Simulatorzustände, Wahrheit 1,92): ZZ-TF1 gezogen 0,37 / 0,29 / 0,50 / 0,53 / 0,49 gegen TF 1,46 … 0,97
  → der größte Teil des Effekts geht erst beim freien Ziehen verloren (Event-Pfad: zweites Angebot verschicken, Schleifen, Exposure), nicht
  im Zeitwissen. Einschränkung: andere Fälle (echte Testprefixe vs. Simulatorzustände); sauber wäre freies Ziehen auf denselben Testprefixen.

## 2026-12-02 14:55: online konformanz_v3zsgk (12 Seeds) – 74,1 % konform, = v3zsg (+0,5 ± 1,1 pp n.s.); nachlegen besser getrennt, konzept ≥ 11k schlechter

Fertig 14:48 (`zeitklassen_20261201/online_konformanz_v3zsgk.log`, Wahlen `zeitklassen_20261201/wahlen_v3zsgk.md`). konformanz_v3zsgk 0,590 Abweichungen,
74,1 % konform, DLZ 20,53 d. Gepaart (konform, positiv = v3zsgk besser): gegen v3zsg +0,5 ± 1,1 pp (n.s.), Regel +2,1 ± 1,0 (knapp sig.), Orakel +1,0 ± 0,6,
Bank +8,7 ± 1,1; v3ztl vorn 1,0 ± 1,0 (n.s.), cf_rueckwaerts vorn 2,3 ± 0,9 (sig.), **sw0sv vorn 2,7 ± 0,8 (sig.)**. Abweichungen gegen Regel −0,005 ± 0,026 n.s.
DLZ gegen Regel 0,30 ± 0,43 d kürzer (n.s.).
Wahlen je Teilgruppe (Anteil „andere“; Ziel = beste Konformitäts-Kombination; v3zsgk / v3zsg / sw0sv / Forest rückwärts):
nachlegen 0,84–1,71 d 0,25 / 0,36 / 0,03 / 0,00 (Ziel Regel) besser; ≥ 1,71 d 0,85 / 0,80 / 0,55 / 0,88 (Ziel andere) besser; < 0,84 d 0,01 / 0,03 (Ziel Regel);
**konzept ≥ 11k 0,51 / 0,69 / 0,65 / 0,67 (Ziel andere) schlechter**; < 11k 0,00; nach V. keine 0,20 / 0,24 und Car 0,11 / 0,16 (Ziel andere) etwas schlechter;
leads < 11k 1,00 / 0,99 / 0,46 / 0,00 (Ziel Regel) unverändert falsch; leads keine 0,16 / 0,10. Anteil wie Konformitäts-Ziel 0,598 (v3zsg 0,619, sw0sv 0,746,
Forest 0,838, Regel 0,773).
Deutung: Die Konformitäts-Bewertung zählt nur Events; der neue Zeit-Decoder wirkt hier nur über die Rückkopplung der gezogenen Zeiten (Uhren/Zähler)
in den Event-Decoder. Er verschiebt Gewinne (nachlegen) und Verluste (konzept ≥ 11k, K1-Gewinn aus Hebel 2 halb weg) – netto gleich. Bemerkenswert:
nach Konformität trennt dasselbe Modell die nachlegen-Teilgruppen gut (< 0,84 d: 1 % Zusatzangebot), nach Durchlaufzeit nicht (83 %) → die
Event-Seite kennt K4 in der Richtung, die Restzeit-Wirkung des Zusatzangebots (Abbruch-Senkung überall) überdeckt das.
Ausgleichs-Kette: Training v3zsgb läuft seit 14:49.

## 2026-12-02 14:30: Batch-Besetzung „Nachfassen nach Extra-Angebot“ – Batches nicht einseitig, Daten enthalten den Effekt klar (`batch_besetzung_20261202/`)

Anregung des Nutzers: je Batch zählen, wie viele verschiedene Fälle mit / ohne Extra-Angebot vorkommen (Prefixe desselben Falls sind
kaum unabhängig); bei einseitigen Batches Batchgröße verdoppeln. Nachbau der ZZ-TF1-Proben (Prefixe k = 1 … n, Fenster 60, nachlegen-
Wahlpunkt ×3, Gesamtzahl wie im Training; Trainingsfälle zufällig statt Loader-Saat; Grundproben 783.882 vs. echt 782.630).
- Fälle mit Phase (erstes W_Call after offers|start → erstes W_Validate application|start nach der Entscheidung): extra 1.306, senden
  12.525 (1 : 9,6); ohne Phase extra 823, senden 5.199. Jeder Fall steckt in ~23 (senden) bzw. ~28 (extra) Proben je Epoche.
- Batch 256: je Batch 9,8 verschiedene Extra-Fälle (5–95 %: 5–15), 79 senden-Fälle; 0 % Batches ohne Extra-Fall, 0,3 % mit ≤ 2;
  doppelte Fälle im selben Batch 0,4 % (gemischt über 935k Proben). Batch 512: 19,6 / 158. → **nicht einseitig**; die Wiederholung
  desselben Falls passiert über die Epoche (~28× je Epoche), nicht im Batch.
- Echter Log (Trainingsfälle): Nachfassen bis Validierung extra 11,32 d, senden 9,69 d → **+1,63 ± 0,22 d** (Simulator-RCT +1,92;
  nicht randomisiert). Gezogen ZZ-TF1 0,29–0,53 d je Epoche. → Die 1.306 Extra-Fälle reichen für den Gruppenunterschied (7 SE);
  Datenmenge und Batch-Besetzung sind nicht der Engpass.
- Batch verdoppeln senkt nur das Gradientenrauschen je Update (≈ wie Lernrate halbieren, lineare Skalierungsregel) – also derselbe Test
  wie „Lernrate am Ende senken“. Vorschlag zum Verfolgen auf festen Validierungsfällen: TF-Probe der Phase (Summe der vorhergesagten
  Abstände unter TF 1, extra − senden gegen +1,63) je Checkpoint – trennt Zeitseite vom Event-Pfad (ob das 2. Angebot verschickt wird).

## 2026-12-02 14:05: Effekte je Epoche ZZ (TF fällt) vs. ZZ-TF1 (Zusammenschau aus register.csv, keine neue Messung; Nutzer: „Kannst du pro Epoche gucken, wie gut Effekte gelernt werden?“)

Simulator-Vorteil der Regel-Option (Tage; Wahrheit konzept 2,79 / nach V. 2,40 / nachlegen 1. 2,11 / später 0,42 / leads 1,32), Lead-Gedächtnis
(echt 2,83), Nachfassen nach Extra-Angebot (Simulator 1,92), ungültige Übergänge zwischen Events je 100:
- ZZ Ep. 3/4/5/6/7 (TF 0,73…0,20) → 9/11/13/15 (TF 0): konzept 1,30/0,61/0,79/0,06/0,05 → 3,61/3,54/3,79/4,24; nach V. 2,45/3,13/1,84/0,95/1,21 →
  6,71/8,67/6,71/6,07; nachlegen 1. 0,30/0,69/1,01/−0,22/0,15 → 3,76/3,81/1,43/2,74; später immer falsch (−0,06 … −7,60); leads −0,37/−0,38/0,44/
  1,48/1,22 → 3,52/2,75/2,17/3,40; Lead-Gedächtnis 0,51 … 1,49 → 3,70/2,77/2,78/2,19; Nachfassen 0,24 … −1,18 → 2,37/1,27/1,25/2,63; ungültig
  7 … 23 → 42 … 47; MC-SE je Entscheidung 1,6–2,7 → 4,1–5,0.
- ZZ-TF1 Ep. 3/6/9/12/15: konzept 1,77/1,74/2,02/1,61/1,36; nach V. 2,92/3,43/2,86/3,04/2,29; nachlegen 1. −0,36/−0,27/−0,30/−0,13/0,12; später
  −1,64/−0,10/0,35/1,44/0,54; leads −1,02/−0,96/−0,27/0,32/−0,03; Lead-Gedächtnis 0,44/0,65/0,53/0,45/0,21; Nachfassen 0,37/0,29/0,50/0,53/0,49;
  ungültig 0,6–1,2; MC-SE 1,7–1,8.
- Lesart: unter TF 1 sind die Nahpunkte nach Ep. 3 auf ~60–120 % der Wahrheit und wachsen nicht mehr; Fernpunkte und Gedächtnis bleiben bei
  0–25 % (leads/nachlegen später nur kurz Ep. 9–12). In ZZ schrumpfen die Nahpunkt-Effekte während des Abfalls, alle Fernwirkungen erscheinen
  zusammen zwischen Ep. 7 und Ep. 9 (~7.300 Updates, Ep. 8 nicht gemessen) – 1,3–3-fach zu groß (aufgeblähte Zeitskala, Wartezeit auf
  ungültigen Schritten) und zusammen mit dem Sprung der Ungültigkeit; nach Ep. 9 kein Fortschritt. Offene Frage für den Vorschlag des Nutzers
  (fertiges ZZ-TF1 → TF 0 mit kleiner LR, Zwischenstände alle paar hundert Updates): kommt das Fernsignal auf diesem Weg vor der Ungültigkeit?
- Nachtrag 14:30 (Nutzer: Zwischendaten von OE-TF1?): OE-TF1 hat nur zwei Checkpoints (best_val.pt = Ep. 1, last.pt = Ep. 26, je Epoche
  überschrieben) → Effekte nur für Ep. 1 und 26 messbar; je Epoche nur Verluste (`verlustkurven.csv`, tag oe_tf1_100). Korrektur zu „LR nie
  gesenkt“: gilt für ZZ-TF1; bei OE-TF1 senkte der Plateau-Scheduler die LR ab Ep. 18 auf 1e-5 (ausgelöst vom steigenden Val-Verlust im
  freien Lauf), 9 Epochen mit 1e-5 → Ep. 26 trotzdem nachlegen 1. 0,19, leads −0,43, Lead-Gedächtnis 0,31 (Ep. 1: −0,14 / −0,10 / −0,22).
  Einschränkung: OE ohne Zähler / Zeit je Event, also kein sauberer Test für ZZ-TF1.

## 2026-12-02 12:45: Einordnung 8-Netz-Modell (sw0sv) als Vorbild für v3zsgb – volle Trennung der Optionen hat K4 nur zu etwa einem Drittel gelernt (Zusammenschau, keine neue Messung; Nutzer: „und das Modell mit 8 Netzen? Das hat mit TF rein auf den Effekten nachtrainiert, oder?“)

- sw0sv: je (Wahlpunkt, Option) ein Netz, Teacher Forcing 1, nur Wahlpunkt-Suffixe der eigenen Option (`--only-points --point --option`), warm aus den
  T-Learner-Armen; sw0 = Statik-Abbildung im Decoder nur mit Event-Verlust; sv = Suffix-CRPS auf frei gezogenen Zeiten (Events ohne Gradient).
  Damit 100 % des Verlusts im Effektbereich und Optionen vollständig getrennt – v3zsgb macht dasselbe weich in einem Netz (b = 6,17 für Zusatzangebot).
- TF-Proben (11-30): K4 P(O_Created direkt) < 0,84 / 0,84–1,71 / ≥ 1,71 d: Log 0,37 / 1,00 / 1,00; sw0sv 0,66 / 0,86 / 0,92 (Lücke ≈ 0,23),
  v3zsg 0,78 / 0,89 / 0,92 (Lücke ≈ 0,11), v3zdms 0,73 / 0,83 / 0,92. K1 auch bei sw0sv nicht gelernt (−0,04 statt −0,37), K2 / K3 schlechter als Einzelnetz.
- Online: konformanz_sw0sv 76,8 % (bestes PSP), aber dlz_sw0sv 20,89 d = Regel, nachlegen ohne Trennung der Teilgruppen (55 / 54 % andere);
  Prüfstand v3 Korrelation 0,43 (v3zsgk 0,75). Sein Konformitäts-Vorsprung kommt aus getrennten Niveaus je Netz beim Ziehen, nicht aus besser
  gelernten Effekten (Eintrag 11-30 10:25).
- Folgerung für v3zsgb: volle Optionsbalance hat die K4-Lücke etwa verdoppelt, aber nur auf ~1/3 der wahren 0,63 gebracht. Unterschied zu sw0sv:
  Basis v3zsgk mit Zeitklassen und C50-Gewichten, ein Netz (geteilte Darstellung). Messlatte für die K4-Probe nach v3zsgb: Lücke deutlich über 0,23.

## 2026-12-02 12:20: online dlz_v3zsgk (12 Seeds) – Durchlaufzeit genau wie v3zsg (20,70 d), Wahlen wie DLZ-Ziel schlechter (56 statt 63 %)

Fertig 12:17 (`zeitklassen_20261201/online_dlz_v3zsgk.log`, Wahlen `zeitklassen_20261201/wahlen_dlz_v3zsgk.md`). dlz_v3zsgk 20,697 d, 0,418 konform,
1,393 Abweichungen. Gepaart DLZ (positiv = v3zsgk kürzer): gegen dlz_v3zsg −0,00 ± 0,24, Regel +0,14 ± 0,37, v3zdms +0,14 ± 0,35, sw0sv +0,19 ± 0,34,
Bank −0,25 ± 0,41 (alle n.s.); orakel_dlz vorn 1,43 ± 0,45 (sig.). Der Zeit-Decoder allein bringt online in der DLZ nichts.
Wahlen je Teilgruppe (Anteil „andere“, erste Besuche; Ziel nach DLZ-Wahrheit; v3zsgk / v3zsg / orakel_dlz):
nachlegen 0,84–1,71 d 0,85 / 0,38 / 0,99 (Ziel andere, n 487) und ≥ 1,71 d 0,76 / 0,23 / 0,95 (Ziel andere, n 162) – besser;
**nachlegen < 0,84 d 0,83 / 0,45 / 0,00 (Ziel Regel, n 1679, größte Gruppe)** – viel schlechter; nach V. keine 0,42 / 0,16 (Ziel Regel) schlechter,
Car 0,99 / 0,75 (Ziel andere) besser; leads < 11k 0,79 / 0,69 und keine 0,45 / 0,23 (Ziel Regel) schlechter; konzept ≥ 11k 0,69 / 0,71, < 11k 0,02 / 0,09.
Anteil wie DLZ-Ziel 0,557 (v3zsg 0,631, sw0sv 0,615, Regel 0,763, orakel_dlz 0,970). Deutung: Mit den Zeitklassen wählt das Modell in fast allen
Zellen öfter die andere Option; richtig in den ≥ 0,84-Zellen und Car, falsch in der großen Gruppe nachlegen < 0,84 d (K4) und bei leads / nach V. keine.
Gewinne und Verluste heben sich in der DLZ auf. konformanz_v3zsgk läuft seit 12:17 (Ende ~15:10), danach startet die Ausgleichs-Kette.

## 2026-12-02 11:50: Zwischenstand online dlz_v3zsgk (2 von 12 Seeds) – Zeit-Decoder verschiebt die Wahlen stark zum Zusatzangebot (Nutzer: „gibt es Zwischenergebnisse?“)

Seeds 1 und 3 fertig (je ~2,8 h, übrige 10 laufen, Start 08:52). DLZ (d) Seed 1 / 3: dlz_v3zsgk 19,88 / 20,70 (Mittel 20,29), dlz_v3zsg 19,60 / 22,00
(20,80), Regel 21,32 / 21,19 (21,26), Bank 20,39 / 19,67 (20,03), orakel_dlz 20,29 / 18,48 (19,39). Bei ~1 d Streuung je Seed nicht deutbar.
Wahlen (Summe beider Seeds, Anteil „andere“): nachlegen Zusatzangebot **84 %** (422/501; v3zsg 50 %, orakel_dlz 29 %, Regel 0);
nach V. resume 78 % (v3zsg 54 %, orakel_dlz 77 %); konzept W_Complete 38 % (v3zsg 41 %, orakel_dlz 54 %); leads start 52 % (v3zsg 37 %, orakel_dlz 0).
Abweichungen 1,39–1,61 (v3zsg 0,93–1,02) – folgt aus den vielen Zusatzangeboten. Einziger Unterschied zu v3zsg ist der Zeit-Decoder:
die Zeitklassen machen das Zusatzangebot in den gezogenen Restzeiten günstiger, fast überall statt nur in der Gruppe ≥ 0,84 d (passt zum
Prüfstand 08:55: nachlegen < 0,84 d mit falschem Vorzeichen). Endauswertung nach allen 12 Seeds.

**12:05 Zerlegung am Prüfstand (Nutzer: „Liegt also der höhere Fehler an den neu gezogenen Zeiten?“):** Event-Seite in v3zsg und v3zsgk gleich
(Zusatzangebot: +1,21 O_Create Offer, Abbruch-Ende −0,10 in ALLEN nachlegen-Zellen; wahr −0,22 bei ≥ 0,84 d, +0,04 bei < 0,84 d, ~0 ab 2. Besuch –
dieser Event-Fehler steckt schon in v3zsg). Unterschied nur in den Zeiten: (1) Abbruch jetzt richtig spät (t:A_Cancelled v3zsgk 27–30 d, wahr
28–31, v3zsg 21–24) → die (zu gleichmäßig) gelernte Abbruch-Senkung ist mehr wert; (2) die Verzögerung durch das Zusatzangebot bis Annahme/Validierung
geht teils verloren (t:O_Accepted andere − Regel: wahr +0,9 … +2,4 d, v3zsg +0,8 … +1,5, v3zsgk 0,0 … +0,8). Restzeit-Wirkung nachlegen
(wahr / v3zsg / v3zsgk): ≥ 0,84 −1,35 / +0,12 / −1,06; ≥ 1,71 −1,58 / +0,39 / −0,75; < 0,84 +1,81 / +0,11 / −0,80; ab 2. Besuch +1,10 / +0,80 / −0,20.
|Fehler| damit besser in den ≥-Zellen (1,47 → 0,29, 1,97 → 0,83), schlechter in < 0,84 (1,70 → 2,61) und ab 2. (0,30 → 1,30); über alle Zellen
1,73 gegen 1,79 d. Deutung: Die Zeiten sind nicht schlechter, sie machen aus einer flachen Wirkung (Münzwurf-Wahlen 50 %) eine gleichgerichtete
(84 %); falsch ist das dort, wo schon die Event-Seite die Untergruppen nicht trennt (K4, spätere Besuche).

## 2026-12-02 11:00: Masken beim Ziehen – Encoder je Suffix, Decoder je Suffix UND je Schritt neu (Nutzer: „Wird pro Suffix eines Arms eine neue Maske gezogen oder einmal für alle?“)

Code: draw_cases verwirft das z des ersten inference-Aufrufs (psp_model.py:2065) und ruft danach inference(last_event, hx) ohne z auf
(2224) → z=None → DropoutUncertaintyLSTMCell zieht in jedem Decoder-Schritt neue Masken für jede Zeile; zwei_decoder leitet die Masken des
Zeit-Decoders je Schritt aus denen des Event-Decoders ab. Encoder: eine Maske je Zeile, über den Prefix gehalten. Nicht eine Maske für alle
Suffixe. Arme/Optionen: gleiche torch-Saat je Option → Suffix k bekommt in Schritt t in beiden Armen dieselben Zufallszahlen (gepaart,
solange der Strom gleich läuft). Training dagegen hält die Decoder-Maske über die ganze Sequenz (dropout_uncertainty_model.py:671/690 z=z);
das Original hat dafür den Schalter variational_dropout_sampling (Standard False = je Schritt neu), das PSP folgt dem Standard.
Formal: θ ist entlang eines Suffix nicht konstant; die Decoder-Masken wirken wie zusätzliches Schritt-Rauschen (aleatorisch verbucht),
systematische Abweichungen eines Netzes summieren sich nicht über die Schritte → unterschätzt W strukturell; erklärt mit, warum an/aus
(11-19) ≈ 0 war. Für die M × K-Zerlegung muss die Decoder-Maske je Suffix gehalten werden (z durchreichen wie im Training).
Meine Aussage in 10:40 bzw. im Chat („Maske je Ziehung für den ganzen Verlauf“, auch im Docstring von dropout_anteil.py) war falsch.

## 2026-12-02 10:40: Wissensunsicherheit der Masken ist nicht gemessen, nur nach oben grob begrenzt (Nutzer: „und bei mir gibt es keine Unsicherheit durch die Maske derzeit?“)

Formale Nachlese von 11-19 10:00 (dropout_anteil/): Ziehung mit je eigener Maske (K = 1) → Var_an = E_θ v(θ) + W, „aus“ (Masken = 1) misst
v(θ̄). Der Anteil 1 − Var_aus/Var_an = [W + (E v(θ) − v(θ̄))]/Var_an mischt W mit der Änderung der Datenstreuung durch die Masken; gemessen
−10 … +1,5 %, meist negativ → der zweite Term überwiegt, W ist so nicht bestimmbar. Für den Effekt: Rauschen je Entscheidung bei 100 Ziehungen
an/aus 1,70–1,93 / 1,70–1,98 d; Differenzen der SE² (×100) ergeben W_τ ≈ −13 d² im Mittel, Streuung je Gruppe ±20–30 d² → eine
Wissens-SD des Effekts von einigen Tagen (W_τ ≲ 10–30 d²) wäre unsichtbar geblieben, obwohl die Effekte selbst 0–2,5 d groß sind (A_D je
gepaarter Differenz ≈ 300–370 d²). Auch v3 (Zeit-Sonde 11-30: Effekte mit/ohne Dropout ≤ 0,1 d gleich) vergleicht nur E_θ τ(θ) mit τ(θ̄),
nicht Var_θ τ(θ). Heute steckt W_τ unerkannt im Entscheidungsrauschen ((W_τ + A_D)/n). Messbar mit verschachtelten Ziehungen M × K
(Schätzer Ŵ = B̂ − Â/K): 20 × 15 je Zustand, 60 Zustände je Gruppe → W_τ auf etwa ±1–2 d² (rechnerisch, nicht gelaufen).

## 2026-12-02 10:05: Unsicherheit im PSP – Nachmessung am Zeitklassen-Kopf (Nutzer: „In welcher Form liegt Unsicherheit vor beim PSP?“)

v3zk, TF auf 100 Bank-Fällen: log-Varianz der Klassen-Logits bei 100 % der Schritte an der Klemme −6 (σ 0,05) → wie bei den Aktivitäten keine
Abschwächung (gleiche Form der attenuierten Kreuzentropie, Mittel von −log p über verrauschte Logits; siehe 11-26 10:10). σ_k in der Klasse
(u-Einheiten) Median 1,24 (10/90 % 0,16 / 2,58) → dort wirkt die Abschwächung (Normal-NLL, Kendall-Form). Zusammen mit 11-19 10:00 (MC-Dropout
−10 … +2 % der Varianz eines Verlaufs): die Streuung der gezogenen Suffixe ist fast ganz aleatorisch (Softmax-Ziehung der Events/Klassen,
Zeit-Rauschen), epistemische Unsicherheit trägt praktisch nichts bei.

## 2026-12-02 09:50: Ausbalancieren der Optionen vorbereitet und eingeplant (v3zsgb + Kontrolle v3zsgc) – dabei Skalierer-Falle der Zeitklassen gefunden (Nutzer: „ja, mach das Ausbalancieren nach den Online-Läufen“)

- Tabelle `hebel3_20261202/gewichte_C50_ausgeglichen.csv` (`ausgleich_tabelle.py/.md`): Gewicht = C50 × b(Punkt, Option), b = 0,5 / Anteil der Option
  (nachlegen Zusatzangebot 6,17 / senden 0,54; konzept annehmen 1,46 / vervollständigen 0,76; nach V. annehmen 1,79 / 0,69; leads start 2,45 /
  withdraw 0,63), über alle vorigen Token (488 Zeilen, 0,27 … 52,6). Faktoren C50 → C50 × b: K1 10,4 → 14,6, K2 6,2 → 4,5, K3 0,80 → 0,42,
  **K4 1,35 → 7,97**, alle Schritte nach Zusatzangebot 1,10 → 6,54 (Anteil am Verlust 3,0 → 17,7 %).
- **Skalierer-Falle:** Der Zeitklassen-Kopf speichert die Grenzen auch kodiert (edges_scaled, Skalierer des Lauf-Logs von v3zk). Ein Warmstart auf
  anderen Daten kodiert die Ziele mit eigenem Skalierer; die Grenze 0 s / 1 min ist kodiert nur 0,0004 breit → schon ~1 % Unterschied schiebt kurze
  Abstände in falsche Klassen. Rauchtest (300 Fälle, 1 Ep.) damit: Klassen-Kreuzentropie 3,16, Klasse richtig 0,35; mit umgerechneten Grenzen
  (`quelle_umskalieren.py`) 0,54 / 0,78. Ziehen nutzt edges_seconds → nicht betroffen. v3zsgk (v3zsg-Skalierer, Abstand 0,1 % anders): TF-Sonde
  Klasse richtig 0,773 wie v3zk 0,775 → online-Läufe unberührt. Offen (nach den Online-Läufen, psp_model.py wird von ihnen importiert): edges_scaled
  im fit beim Warmstart aus edges_seconds mit dem Skalierer des Laufs neu rechnen.
- Rauchtest frozen + Gewichte: läuft; der Sprung der frei laufenden Validierung (7,37 → 9,47 nach 5 Batches, 69 Fälle) ist kein Schaden: unter TF
  P(echtes nächstes Event) 0,837 → 0,832.
- Kette `prescriptive/data/bpic17_psp_v3_ausgleich.sh` (tmux psp_v3ausgleich, Start 09:49, Log `hebel3_20261202/fortschritt.log`): wartet auf das Ende
  der v3zsgk-Kette, dann v3zsgb (C50 × b) und v3zsgc (nur C50) je warm aus v3zsgk (Startdatei mit v3zsg-Skalierer), Wahlpunkt-Proben 4-facher Log,
  two_decoders frozen (Event-LSTM lernt), 4 Ep.; Skalierer-Prüfung, keyed-Kopien; TF-Proben K1–K4, Prüfstand, Suffixgüte; kein Online.

## 2026-12-02 09:30: Hebel 3 Schritt 1 – Zeitbedingung in den Schrittgewichten hebt K4 kaum (Faktor 1,35 → 2,13), K1 halbiert sich → nicht trainieren (Nutzer: „ja, mach Schritt 1 schon parallel“)

`hebel3_20261202/gewichte_zeit.py/.md`, `gewichte_C50T.csv` (4-facher v3-Log, 486.210 Proben, 15,1 Mio. Decoder-Schritte; Zeitklasse = Zeit seit
Fallbeginn am Eingabe-Event, 8 Quantilklassen je Kontext, Miller-Madow; Gegenprobe C50 = gewichte_C50.csv von Hebel 2 auf 1,8e-15 genau).
- MI je Effekt-Kontext Fallmerkmale / Zeitklasse (nats): K1 0,178 / 0,363, K2 0,103 / 0,098, K3 0,005 / 0,157, K4 0,015 / 0,173.
- Faktor C50 → C50T: K1 10,4 → 5,2, K2 6,2 → 2,2, K3 0,80 → 1,90, **K4 1,35 → 2,13**; Anteil am Verlust K4 0,03 → 0,05 %, K1 0,87 → 0,44 %.
- Grund: Die Zeit seit Fallbeginn verrät in fast allen Kontexten viel über das nächste Event (normaler Prozesstakt: nach O_Sent MI 0,43 – Warten,
  Annahme oder Storno nach Frist), also ist die Zeit-Information nicht spezifisch für eingebaute Effekte; die Normierung verdünnt dann K1/K2.
  Der K4-Kontext (nachlegen, weiteres Angebot, erster Schritt) liegt mit 0,17 unter vielen gewöhnlichen Kontexten.
- Prüfschwelle aus der Planung („bekommt K4 kein deutlich größeres Gewicht, abbrechen“) verfehlt → C50T nicht trainieren.
- Nebenbefund für eine Alternative: Das zusätzliche Angebot ist selten – 8,1 % der nachlegen-Proben (erster Besuch < 0,84 d 7,9 %, ≥ 0,84 d 9,7 %);
  annehmen bei konzept 34 %, nach V. 28 %, leads start 20 %. Optionen je Wahlpunkt auszubalancieren (Gewicht ∝ 1 / Anteil der Option, hängt nur
  von Punkt und Option ab → weiter zulässig) gäbe allen Schritten nach einem Zusatzangebot ≈ Faktor 6, leads start ≈ 2,5 (nicht gerechnet: Wirkung).

## 2026-12-02 09:10: Warum nachlegen < 0,84 d falsch liegt – das Modell lernt EINE mittlere Wirkung des Zusatzangebots, wahr sind zwei entgegengesetzte (Nutzer: „Wieso werden Effekte falsch gelernt?“)

Prüfstand-Merkmale (`pruefstand_v3_merkmale_mit_v3zsgk.csv`, Wirkung andere − Regel), nachlegen 1. Besuch < 0,84 d / ≥ 0,84 d, wahr gegen v3zsgk:
- Position des ersten A_Pending / O_Accepted: wahr **+5,7 / −4,7** Events, Modell +1,1 / +1,5 (v3zsg +1,2 / +1,2); Zeit bis A_Pending wahr +2,4 d (< 0,84), Modell +0,02.
- Ereignisse insgesamt (≥ 0,84 d): wahr +1,8, Modell +5,2; Position O_Cancelled wahr +2,2, Modell +6,3 / +7,3.
→ Das Modell zieht nach dem Zusatzangebot in beiden Gruppen denselben „+1 Angebotsrunde“-Ablauf; im Simulator verschiebt K4 (< 0,84 d: O_Created
vertauscht) die Annahme weit nach hinten, ab 0,84 d kommt sie früher. Mit gestauchten Zeiten (v3zsg) war diese Mittelung ≈ 0 d und fiel kaum auf;
mit richtigen Zeiten wird sie zu −0,8 … −1,1 d überall.
Warum K4 nicht gelernt wird: (1) selten – 3.843 von 15,1 Mio. Decoder-Schritten im 4-fachen v3-Log (0,025 %, gewichte_analyse.md); (2) unter TF 1
liefern die echten Folge-Events den abweichenden Verlauf als Eingabe, zu lernen ist nur der eine vertauschte Schritt (TF-Probe: P(O_Created direkt)
< 0,84 d 0,73–0,78 gegen Log 0,37, 0,84–1,71 d 0,83–0,88 gegen 1,0 → Lücke 0,08–0,11 von 0,63 in allen Varianten); (3) die Bedingung ist eine Schwelle
auf der Falldauer (Option × Zeit seit Fallbeginn), kein Fallmerkmal – die Schrittgewichte C50 (Hebel 2) messen nur Information über Fallmerkmale und
geben K4 deshalb nur Faktor 1,35 (K1 10,4).

## 2026-12-02 08:55: v3zsgk Prüfstand + Suffixgüte – bester Prüfstand bisher (Korrelation 0,75, Ziel-Zellen 1,65 d), nachlegen ≥ 0,84 d jetzt richtig, aber < 0,84 d kippt

Prüfstand v3 (`zeitklassen_20261201/pruefstand_v3_mit_v3zsgk.md`), Restzeit-Wirkung |Fehler| alle / Ziel-Zellen, Korrelation, Vorzeichen, mittlere |Wirkung|
(wahr 2,14): v3zsg 1,79 / 2,23, 0,59, 8/10, 0,72 → **v3zsgk 1,73 / 1,65, 0,75, 8/10, 0,90** (sw0sv 1,72 / 1,97, 0,43; v3ztl Korrelation 0,68).
Je Zelle (sw0sv / v3zsg / v3zsgk / wahr, Tage):
- nachlegen ≥ 0,84 d: −0,09 / +0,12 / **−1,06** / −1,35; ≥ 0,84 | ≥ 1,71: 0,13 / 0,39 / **−0,75** / −1,58 → Vorzeichen jetzt richtig (Storno-Zeitpunkt).
- nach V. Car/Übernahme: −2,72 / −0,51 / **−2,04** / −2,78; konzept < 11k: 0,21 / 0,48 / 1,11 / 4,12 (besser).
- aber nachlegen < 0,84 d: 0,00 / 0,11 / **−0,80** / +1,81 und nachlegen ab 2.: 0,21 / 0,80 / −0,20 / 1,10 → falsche Richtung; das Modell gibt dem
  zusätzlichen Angebot jetzt überall ≈ −0,8 … −1,1 d, ohne Unterschied nach Falldauer (K4 ist auf der Event-Seite nicht gelernt). nach V. keine 1,43 → 0,20
  (2,75), leads keine 0,47 → 0,19 (2,16), leads < 11k −0,88 → −0,51 (−3,08), konzept ≥ 11k −2,00 → −2,10 (−0,65).
Suffixgüte (`suffixguete_v3_20261130/v3zsgk/`, 1.000 Zustände, 50 Ziehungen) v3zsg → v3zsgk: Länge 33,7 → **32,5** (echt 32,3), DLS 0,386 → 0,389,
Restzeit-Fehler +1,03 → **+0,60**, MAE 11,30 → 11,16, CRPS 7,42 → **7,24**, Abdeckung 0,81 → 0,76, Abstand Schritt 1 0,26 → 0,12 h, Verstöße je 100
0,44 → **0,17**. Gleicher Event-Decoder → Länge und Gültigkeit bessern sich allein durch die zurückgeführten Zeiten (wie v3zd/v3zdb1).
Erwartung online (keine Vorhersage des Gewinns): bei nachlegen < 0,84 d (größte Gruppe, 1.742 erste Besuche) droht jetzt häufiger das zusätzliche Angebot.

## 2026-12-02 08:38: v3zsgk gestartet – Event-Seite v3zsg + Zeit-Decoder v3zk, Prüfstand, Suffixgüte, online dlz + konformanz (Nutzer: „ja, starte das“)

Modell `models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsgk_crn.pkl` (kein Training): Encoder + Event-Decoder von v3zsg (gleicher Encoder wie v3zk,
74/74 Tensoren geprüft), Zeit-Decoder (mit Klassenkopf) von v3zk; keyed_noise; Kurzprüfung Ziehen wiederholbar, Abstände in den Klassengrenzen.
Arme dlz_v3zsgk / konformanz_v3zsgk in `kuenstliche_effekte_20261120/online_konformanz.py` (Sicherung `zeitklassen_20261201/sicherung/online_konformanz.py.vor_v3zsgk.bak`), Paare gegen bank/regel/orakel(_dlz)/v3zsg/v3ztl/v3zdms/sw0sv/cf_rueckwaerts.
Kette `prescriptive/data/bpic17_psp_v3_zsgk_online.sh` (tmux psp_v3zsgk, Start 08:37, Log `zeitklassen_20261201/fortschritt_zsgk.log`):
Prüfstand v3 (→ `pruefstand_v3_mit_v3zsgk.md`), Suffixgüte v3zsg/v3zsgk (→ `suffixguete_v3_20261130/v3zsgk/`), online dlz_v3zsgk, dann
konformanz_v3zsgk (je 12 Seeds, ≈ 2,5 h), Wahlen (`wahlen_v3zsgk.md`). Einziger Unterschied zu v3zsg = Zeit-Decoder. Erwartetes Ende ≈ 14:30.

## 2026-12-02 08:36: Hybrid Event-Decoder v3zd + Zeit-Decoder v3zk – frei gezogene Restzeit +0,29 d, Länge richtig: die +2 Events kamen vom Event-Decoder

`zeitklassen_20261201/hybrid_v3zd_ereignis_v3zk_zeit_crn.pkl` (Encoder identisch, Event-Decoder von v3zd eingesetzt; Statik-Abbildung muss danach auf den
Encoder des Netzes zeigen: `decoder.input_proj.__dict__["encoder"] = net.encoder`, sonst fehlen die Fallmerkmale). Suffixgüte gleiche 1.000 Zustände /
50 Ziehungen (`suffixguete_v3_20261130/zeitklassen_hybrid/`), v3zd / v3zdb1 / v3zk / **Hybrid**:
- Länge 32,7 / 31,9 / 34,3 / **31,8** (echt 32,3); DLS 0,389 / 0,389 / 0,381 / 0,391; Verstöße je 100 0,37 / 0,19 / 0,13 / 0,16.
- Restzeit-Fehler −0,73 / +5,18 / +1,32 / **+0,29 d**; MAE 11,05 / 12,53 / 11,39 / 11,16; CRPS 7,46 / 8,01 / 7,40 / **7,28**; Abdeckung 0,78 / 0,62 / 0,76 / 0,76;
  Abstand Schritt 1 MAE 0,28 / 2,27 / 0,14 / 0,14 h.
Folge: Mit den Zeitklassen ist die Zeitseite gelöst (TF Σ +0,62 d, frei +0,29 d). Die überlangen Suffixe von v3zk sind Trainingsrauschen des Event-Decoders
(gleiches Rezept, anderer Zufallsstrom): Event-Decoder gleichen Rezepts streuen in der gezogenen Länge um ≈ 2 Events.

## 2026-12-02 08:35: Zeitklassen v3zk – Zeiten unter TF fast exakt, frei gezogene Restzeit +1,3 statt +5,2 d; Suffixe aber 2 Events zu lang

Training 22:55–01:45 (Kreuzentropie 0,58, NLL in der Klasse −3,60, Klasse richtig 0,754 im Training). TF-Sonde `bnll_v3_20261201/zeit_je_event.md`
(1.500 Bank-Fälle, gleiche Fälle wie simv3/v3zd/v3zdb1/v3zdms), v3zd → v3zdb1 → **v3zk** (Tage):
- gezogenes Mittel je Schritt −0,04 → +0,18 → **+0,03**; Σ gezogen über den echten Pfad −1,06 → +3,44 → **+0,62** (echt 13,92); Σ MAE 7,01 → 6,83 → **4,60**.
- CRPS je Schritt 0,377 → 0,372 → **0,242**; Abdeckung 80 % 97,5 → 89,5 → **83,3 %**; μ-MAE 0,57 → 0,58 → 0,39.
- Streuung der Event-Mittel 0,83 → 2,38 → **2,50** (echt 2,44), Korrelation 1,000. A_Cancelled gezogen 10,2 → 18,8 → **19,6** (echt 19,2), CRPS 9,05 → 6,05 → 3,43.
- Je Klasse vorhergesagte = echte Häufigkeit (z. B. 0,584/0,579, 0,227/0,232, …, 26,1–27,7 d 0,005/0,005); Klasse richtig 77 %, P(echte Klasse) 0,70.
Frei gezogen (`suffixguete_v3_20261130/zeitklassen/`, 1.000 Zustände, 50 Ziehungen): Restzeit-Fehler −0,73 / +5,18 / **+1,32** (je Punkt +0,9 … +1,6),
MAE 11,05 / 12,53 / 11,39, CRPS 7,46 / 8,01 / **7,40**, Abdeckung 0,78 / 0,62 / 0,76; Abstand Schritt 1 MAE 0,28 / 2,27 / **0,14 h**;
Verstöße zwischen Events je 100: 0,368 / 0,192 / **0,128**. Aber Suffixlänge gezogen 32,7 / 31,9 / **34,3** (echt 32,3), DLS 0,389 / 0,389 / 0,381.
- Nebenbefund: Event-Decoder von v3zd und v3zdb1 sind bitgleich (frozen-Modus, gleicher Zufallsstrom) → deren Unterschiede beim Ziehen (Länge 32,7 /
  31,9, Verstöße 0,37 / 0,19) kommen nur von den zurückgeführten Zeiten. Der Event-Decoder von v3zk weicht ab (76/93 Tensoren; der Klassenverlust zieht
  T = 30 Rauschwerte und verschiebt den Zufallsstrom) → ob die +2 Events vom Event-Decoder (Trainingsrauschen) oder von den Zeiten kommen, ist offen.

## 2026-12-02 08:35: v3-Kontrolle Eingabe-Dropout – mehr Dropout hilft in v3 nicht; ohne Dropout lernt der Event-Decoder K1/K2 am besten

Trainings v3ze0 01:55–04:39, v3ze75 04:39–07:23 (v3zd-Rezept, nur Dropout-Anteil 0 / 0,5 / 0,75 verschieden).
- K1 (annehmen ≥ 11k → Prüfung in 40 % ausgelassen, P(Validate) wahr ≈ 0,6 × Wert bei < 11k), `zwei_decoder_20261126/tf_sonde_ed.md`: P(Validate) bei
  annehmen 11–15k / 15–25k / ≥ 25k: **v3ze0 0,93 / 0,85 / 0,76**, v3zd 0,97 / 0,94 / 0,93, v3ze75 0,98 / 0,95 / 0,96 (bei < 11k alle ≈ 0,95–0,99).
- K2 (vervollständigen < 11k → zweites A_Complete, Log 0,25 / 0,28 / 0,34): v3ze0 0,29 / 0,38 / 0,29, v3zd 0,25 / 0,29 / 0,23, v3ze75 0,21 / 0,24 / 0,19;
  Durchsickern bei 11–15k (wahr 0): 0,17 / 0,11 / 0,13. P(wahres nächstes Event) 0,817 / 0,817 / 0,811.
- K3 (senden ≥ 1,71 d → W_Call in 50 % fehlt, Log 0,54): 0,59 / 0,55 / 0,52 – alle gelernt. K4 (weiteres Angebot < 0,84 d → O_Created vertauscht,
  Log 0,37 gegen 1,0): 0,77 / 0,73 / 0,78 gegen 0,88 / 0,83 / 0,86 → Lücke 0,11 / 0,11 / 0,08 von 0,63, bei keinem gelernt (`tf_sonde_nachlegen_ed.md`).
- Prüfstand v3 (`eingabe_dropout_v3_20261201/pruefstand_v3_mit_ed.md`), Restzeit-Wirkung |Fehler| alle / Ziel-Zellen, Korrelation, Vorzeichen, mittlere
  |Wirkung| (wahr 2,14): v3ze0 1,96 / 3,06, 0,41, 5/10, 0,71; v3zd 2,05 / 3,35, 0,24, 6/10, 0,65; v3ze75 2,09 / 3,04, 0,25, 5/10, 0,76 – alle drei ähnlich und
  schwächer als v3zdms 1,84 / 2,52 (gleicher Event-Decoder wie v3zd, Zeit-Decoder mit Suffix-/Meilenstein-Verlust), v3zsg 1,79 / 2,23, sw0sv 1,72 / 1,97.
Folge: anders als in BPIC17 (Angebots-Gedächtnis kam vom Dropout) bringt mehr Dropout in v3 keine Wirkung auf die Event-Seite; die fallmerkmalsabhängigen
Effekte (K1/K2) lernt der Event-Decoder ohne Dropout sogar am deutlichsten.
Suffixgüte (08:30, `suffixguete_v3_20261130/eingabe_dropout/`, gleiche Zustände/Ziehungen wie die übrigen v3-Läufe; v3zd-Werte identisch reproduziert)
v3ze0 / v3zd / v3ze75: DLS 0,392 / 0,389 / 0,378, Länge 32,5 / 32,7 / 33,2 (echt 32,3), Verstöße zwischen / innerhalb je 100 0,48 / 0,37 / 0,42 und
0,11 / 0,09 / 0,17, Restzeit-Fehler −0,15 / −0,73 / −0,12, CRPS 7,49 / 7,46 / 7,43, Abdeckung 0,80 / 0,78 / 0,82 → praktisch gleich, 0,75 bei Gültigkeit
und DLS etwas schlechter.

## 2026-12-01 23:45: v3-Kontrolle Eingabe-Dropout eingeplant – v3ze0 (aus) und v3ze75 (0,75) gegen v3zd (0,5) (Nutzer: „ja, mach danach die v3-Kontrolle ohne Dropout und mit 0,75“)

Anlass: Eingabe-Dropout ist der einzige Hebel, der unter TF 1 nachweislich Gedächtnis/Optionswirkung auf die Event-Seite bringt (BPIC17:
ED0-Kontrolle +0,03, ED25 +0,21, ED50 +0,82 Angebots-Gedächtnis; nachlegen 0,82 von 2,11), aber alle v3-Netze laufen mit 0,5 ohne v3-Kontrolle.
`prescriptive/data/bpic17_psp_v3_eingabe_dropout.sh` (tmux psp_v3ed, Start 23:43, Log `eingabe_dropout_v3_20261201/fortschritt.log`):
wartet auf das Ende der v3zk-Kette, dann nacheinander v3ze0 / v3ze75 = genau v3zd-Stufe 1 (warm simv3, zwei Decoder frozen, Statik im
Event-Decoder LR 1e-2, 4 Ep., LR 1e-4, TF 1, ohne β/Klassen), nur der Dropout-Anteil anders; keyed-Kopien; TF-Proben K1/K2
(`zwei_decoder_20261126/tf_sonde_ed.md`) und K3/K4 (`tf_sonde_nachlegen_ed.md`); Prüfstand v3 für v3zd/v3ze0/v3ze75 (`pruefstand_v3_mit_ed.md`,
kanonische pruefstand_v3.md dann mit allen neun Modellen); Suffixgüte (`suffixguete_v3_20261130/eingabe_dropout/`). Erwartetes Ende ≈ 08:30.

## 2026-12-01 23:40: Fallänge zum Nachschlagen (Nutzer: „Was ist die durchschnittliche Fallänge eigentlich?“)

Events je Fall (Mittel / Median / 10–90 %) und Durchlaufzeit (Mittel / Median / 10–90 %):
- BPIC17 echt (31.509 Fälle, nach Preprocessing): 38,2 / 35 / 21–60 Events (max 180); 21,9 / 19,1 / 7,9–35,1 d.
- Simulator v3, Trainingslog (32.000): 40,1 / 35 / 19–66 (max 200); 21,9 / 18,5 / 7,7–36,9 d.
- Simulator v3, Bank-Läufe (2.400 Testfälle): 40,0 / 36 / 20–65 (max 176); 20,4 / 15,7 / 7,1–37,0 d.
Ab der ersten Wahl (Suffixgüte v3): im Mittel 32,3 Events und 20,1 d Rest. Decoder-Fenster im Training 60 Schritte (≈ 90-%-Quantil der Fallänge).

## 2026-12-01 22:55: Zeitklassen im Zeit-Decoder gebaut und gestartet – v3zk = v3zdb1 + Klassenkopf (Nutzer: „ja, bau die Zeitklassen so um und starte“)

Code (Sicherungen `zeitklassen_20261201/sicherung/*.vor_zeitklassen.bak`): `zwei_decoder.py` gap_class_edges / GapClassHead /
gap_class_loss / draw_gap_class_seconds, TwoDecoderNet sammelt je Schritt die Kopf-Ausgaben, Trainer ersetzt den MSE des Abstands durch
gap_class_loss; `psp_model.py` Parameter gap_class_head (Grenzen aus den Abständen der Trainingsfälle, Kopf anlegen), draw_cases-Zweig
(_head_class_gaps, auch keyed_noise mit Schlüsseln 4/5/6); `train_psp_real.py` --gap-class-head (--gap-long-classes, --gap-top-quantile);
TF-Sonde `bnll_v3_20261201/zeit_je_event_v3.py` rechnet Klassenmodelle (Mischungsmittel, Abdeckung/CRPS aus 64 Zügen, je_klasse_<name>.csv).
- Grenzen (v3-Log): 0 | 1 min | 1 h | 1 d | 2,18 | 3,79 | 4,87 | 7,80 | 14,54 | 26,13 | 27,67 | **30,38 d** (99,9-%-Quantil, oben geschlossen); 11 Klassen,
  Anteile 0,586 / 0,238 / 0,083 / 0,026 / 0,023 / 0,017 / 0,012 / 0,0065 / 0,0034 / 0,0026 / 0,0023.
- Kopf: [Zustand Zeit-Decoder, Einbettung 32 des Events desselben Schritts] → ReLU(128) → je Klasse Logit, Logit-log-Varianz, μ_k, log σ²_k
  (u-Koordinaten); Ausgang mit 0 begonnen (Start = Klassenhäufigkeiten). Verlust = attenuierte Kreuzentropie + beschnittene Normal-NLL
  (β 1). Kopf der Zeit seit Fallbeginn unverändert; zurück ins Netz geht beim Ziehen die Summe der Abstände.
- Prüfungen `zeitklassen_20261201/test_zeitklassen.py` 22/22 (NLL = scipy truncnorm, Gradienten endlich im Schwanz, Ziehen = Softmax/
  Klassenmittel, Gradient nur im Zeit-Decoder, draw_cases mit/ohne keyed, Speichern/Laden, attach_matching); alte Zwei-Decoder-Tests
  68/68 (test_zwei_decoder 24, suffixverlust 8, meilensteine 6, anschluesse 5, interaktion 6, statik_zwei 6, zeit_statik 7, gewichte 6).
  Rauchtest 300 Fälle / 1 Ep. (`rauchtest.log`): läuft, Kreuzentropie 1,28, Klasse richtig 0,55; Sonde und Suffixgüte (keyed) laufen; Rauchdateien gelöscht.
- Lauf: `prescriptive/data/bpic17_psp_v3_zeitklassen.sh` (tmux psp_v3zk, Start 22:55, Log `zeitklassen_20261201/fortschritt.log`):
  Training 4 Ep. (≈ 2¾ h, Ende ≈ 01:45), keyed-Kopie, TF-Sonde 1.500 Bank-Fälle (→ bnll_v3_20261201/zeit_je_event.md neben simv3/v3zd/v3zdb1/
  v3zdms), Suffixgüte v3 für v3zd / v3zdb1 / v3zk (→ suffixguete_v3_20261130/zeitklassen/). Einziger Unterschied zu v3zdb1: die Zeitklassen.

## 2026-12-01 22:45: Abstände im v3-Trainingslog – Klassen müssen nach Zeitmasse geschnitten werden, nicht nach Anzahl (Nutzer: „wie würdest du die Zeitklasse erstellen?“)

log_effekte_v3/log_raw.pkl, 1,25 Mio. Abstände (32.000 Fälle): ≤ 1 s 37 %, ≤ 1 min 59 %, ≤ 1 h 82 %, ≤ 1 d 91 %. Anteil an der Zeitsumme:
≤ 1 h 0,3 %, 1 h–1 d 5 %, 1–7 d 42 %, 7–20 d 20 %, > 20 d 32 %. Dezile nach Anzahl (Abstände > 1 min) liegen alle unter 4 d (7 von 9 unter
1 h) → Anzahl-Quantile treffen die Summe nicht. Grenzen nach gleicher Zeitmasse (8 Klassen über > 1 min): 2,2 / 3,8 / 4,9 / 7,8 / 14,5 /
26,1 / 27,7 d; die Spitze der 30-Tage-Frist erscheint von selbst als eigene Klasse 26,1–27,7 d (SD 0,39 d). A_Cancelled Quantile 10/25/50/75/90 %:
0,02 / 5,1 / 26,7 / 27,7 / 30,5 d. (d) hatte feste Grenzen 0 s/10 min/4 h/1 d/3 d/7 d/14 d/30 d (aus BPIC17), eine Normalverteilung für
alle Klassen und die Klasse unabhängig vom Event gezogen.
Rolle von β bei Klassen (22:55, Nutzer: „Spielt β-NLL dann noch eine Rolle?“): schlimmster Fall, σ schluckt innerhalb jeder Klasse alles
(gezogen ≈ gleichverteilt über die Klasse): Verzerrung je Schritt +0,117 d, davon fast alles aus der offenen obersten Klasse 27,7–109 d
(Mitte 68,6 statt echt 30,2 d); ohne sie +0,027 d je Schritt (≈ 0,8 d über 30 Schritte; heute v3zdb1 +0,18 / +5,2 d). β wird damit Nebensache,
wichtiger: oberste Klasse schließen (Obergrenze bei einem hohen Quantil).

## 2026-12-01 22:20: Tobit (bei 0 abgeschnittene Normal-Likelihood) behebt die Abschneide-Verzerrung nur zu ~40 % – Kern ist Schiefe/Zweigipfligkeit (Nutzer: „Erkläre das genauer: … Tobit-artig“)

`bnll_v3_20261201/tobit_pruefung.py/.md`, ohne Netz an den echten Abständen der TF-Sonde (30.559 Schritte; ≤ 1 min 58 %, ≤ 1 h 81 %).
Verzerrung gezogen − echt je Schritt: je Event Normal +0,193 (≈ v3zdb1 +0,184 → das Netz nutzt für die Abstandsgröße kaum mehr als das Event),
Tobit +0,118; je (vorheriges Event, Event) Normal +0,083, Tobit +0,065. Tobit behebt nur Events, die wirklich fast immer 0 sind
(W_Validate schedule 97 % ≤ 1 min: Normal 0,75 / Tobit 0,23 / echt 0,24); bei schiefen, zweigipfligen Abständen kaum (O_Create Offer Median
4 min, q90 6 d: echt 1,74 / Normal 2,86 / Tobit 2,75; A_Accepted 0,25 / 0,68 / 0,67). Log-Normal sprengt A_Cancelled (Mittel 803 d bei echt 19,
zweigipflig: frühe Stornos + 30-Tage-Frist) → erklärt die verdoppelte Durchlaufzeit von loggaps (BPIC17 11-09). Folge: Tobit wäre ein Teilschritt
(~3,5 statt ~5,8 d über 30 Schritte); die eigentliche Form ist „sofort oder Warten“ (Mischung, nahe an den Abstandsklassen (d) real_alle_s60_klassen, BPIC17 11-11; online als D in F +0,82 gegen (c) +1,78 d).

## 2026-12-01 22:00: Freie Suffixgüte v3zdb1 – Restzeit +5,2 d zu lang (v3zd −0,7), Events gleich, Gültigkeit besser

`suffixguete_v3_20261130/bnll_v3/suffixguete_v3.md` (1.000 Zustände, erste Wahl je Punkt in den Bank-Läufen, 50 Ziehungen, keyed-Kopien).
v3zd → v3zdb1: DLS 0,389 = 0,389, Länge 32,7 / 31,9 (echt 32,3) → Events unverändert. Restzeit gezogen 19,43 → **25,31 d** (echt 20,13),
Fehler −0,70 → **+5,19** (je Punkt +4,4 … +5,7), MAE 11,09 → 12,57, CRPS 7,50 → 8,07, Abdeckung 80 % 0,78 → 0,62; Abstand Schritt 1 MAE
0,28 → 2,20 h. Verstöße zwischen Events je 100: 0,375 → 0,182 (innerhalb 0,091 → 0,063).
Deutung: Das passt zum Abschneiden aus der TF-Sonde (+0,18 d je Schritt, über ~30 gezogene Schritte ≈ +5 d; auf dem echten Pfad Σ μ +0,37,
Σ gezogen +3,44 → ~90 % der Verzerrung kommt vom max(0, ·)). v3zds gute freie Restzeit war Ausgleich zweier Fehler (μ zu klein + Abschneiden).
Gleiches Muster wie BPIC17 tlkb 11-19 (β 1: Restzeit +3,2 d). Kein Online-Lauf; Gewinn daraus nicht vorhersagbar.

## 2026-12-01 21:55: β-NLL 1 in v3 (v3zdb1) – μ je Event unter TF fast exakt (Storno 18,7 statt 3,5 d), jetzt verzerrt das Abschneiden bei 0 nach oben

v3zdb1 = v3zd + `--beta-nll 1.0` (sonst gleich, 4 Ep., 19:10–21:52). TF-Sonde `bnll_v3_20261201/zeit_je_event.md` (1.500 Bank-Fälle, 30.559
Schritte, gleiche Fälle wie die Basis 18:35), Gewichte `eventzeit_20261201/eventzeit_simv3_zaehler_zeit_tf1_v3zdb1.md`.
v3zd → v3zdb1 (Tage):
- μ-Fehler je Schritt −0,27 → **+0,02**; Σ μ über den echten Pfad −5,64 → **+0,37** (echt 13,92).
- Streuung der Event-Mittel von μ 0,83 → **2,38** (echt 2,44), Korrelation 0,76 → **0,999**.
- A_Cancelled: μ 3,53 → **18,65** (echt 19,23), σ 20,8 → 9,7, Abdeckung 0,97 → 0,79, CRPS 9,05 → 6,05. O_Create Offer μ 0,94 → 1,65 (echt 1,74).
- Abdeckung 80 % gesamt 97,5 → 89,5 %; σ-Median 0,08 → 0,23; CRPS 0,377 → 0,372; μ-MAE 0,569 → 0,581 (≈ gleich).
- **Aber:** gezogenes Mittel max(0, μ+σz) jetzt zu hoch: je Schritt −0,04 → +0,18, Σ gezogen −1,06 → **+3,44** (MAE 7,01 → 6,83). Ursache: μ stimmt
  jetzt, σ ist bei kurzen Abständen aber größer als μ (A_Denied μ 0,45 / σ 0,96 → gezogen 0,74, echt 0,28), das Abschneiden hebt sie an.
  Vorher hat genau dieses Abschneiden das zu kleine μ ausgeglichen.
- Gewichte: SD des Mittel-Versatzes je Event 0,05 → 2,59 d (wahr 1,94); Validierung „event_elapsed_time“ 2,21 → 3,39 (NLL-Seite, erwartbar bei β 1).
Folge: β-NLL behebt den Kern (σ schluckt den Fehler, μ zur Mitte gestaucht). Offener Rest ist die Verteilungsform bei 0 (Normal + Abschneiden).
Freie Suffixgüte v3zd/v3zdb1 läuft (suffixguete_v3_20261130/bnll_v3).

## 2026-12-01 19:45: Online konformanz_v3zsg 73,6 % – konzept online jetzt richtig, aber = Regel/v3zsi (n.s.); sw0sv bleibt 3,2 pp besser

12 Seeds, 300 Ziehungen, Aufbau F (`hebel2_20261201/online_konformanz_v3zsg.log`, Wahlen `hebel2_20261201/wahlen_v3zsg.md`).
konformanz_v3zsg 73,6 % konform, 0,578 Abweichungen, 20,79 d. Gepaart (v3zsg − andere, pp konform): Regel +1,6 ± 1,1 (n.s.), Orakel
+0,5 ± 0,8, v3zsi +0,3 ± 0,8, v3zdms +0,3 ± 1,1 (alle n.s.), v3ztl −1,5 ± 0,8 (Grenze), cf_rueckwaerts −2,8 ± 1,1, **sw0sv −3,2 ± 1,1** (sig.).
Wahlen wie das Konformitätsziel 61,9 % (v3zsi 52,8, v3zdms 47,0, sw0sv 74,6, Regel 77,3, cf_rueckwaerts 83,8):
- konzept ≥ 11k: 69 % andere Option (Ziel ja; v3zsi 16 %, sw0sv 65 %) → der Hebel-2-Gewinn kommt online an.
- handle_leads < 11k: 99 % start (Ziel = Regel withdraw; v3zsi 96 %, sw0sv 46 %, cf 0 %) → größter Verlust, unverändert.
- nachlegen ≥ 0,84 (nur erste Gruppe): 36 % zusätzliches Angebot (Ziel nein; v3zsi 10 %, sw0sv 3 %) → schlechter als v3zsi.
- nach Vervollst. Car/Übernahme: 16 % (Ziel ja; sw0sv 35 %), keine: 24 % (Ziel ja; sw0sv 20 %).
Folge: konzept ist behoben, aber leads und nachlegen fressen den Gewinn; netto = v3zsi/v3zdms. Für Konformität bleibt sw0sv das beste PSP.

## 2026-12-01 19:35: Obergrenze am echten BPIC17-Log – etwas mehr Struktur als im Simulator, aber Länge/Restzeit je Fall bleiben kaum vorhersagbar (Nutzer: „ja, miss die Obergrenze am echten BPIC17-Log“)

`laenge_diagnose_20261201/obergrenze_bpic17.py/.md/.csv` (Log load_dataset + preprocess mit Lifecycles, 31.509 Fälle, 91.734 Zustände
erster Besuch je Punkt; GB auf den Trainingsfällen, Test = 6.301 Testfälle der PSP-Trainings, 18.358 Zustände).
- Identische Token-Folgen: R² max Länge 0,2–1,9 %, Restzeit 0,3–4,4 % (nach V. 4,4 %).
- GB A+B: Länge r 0,27, R² 6,9 %, innerhalb Punkt × Option r 0,18 (Simulator 0,12); Restzeit r 0,22, R² 4,5 %, innerhalb 0,195 (Simulator 0,12);
  MAE Restzeit 10,30 gegen naiv 10,64 d (passt zu „alle Modelle ≈ naiv“). Angebot/Monat bringen wenig (Länge innerhalb 0,16 → 0,18).
- Dieselben zwei Schleifen tragen die Streuung (Incomplete Files 0,40–0,43, Validate 0,35–0,37 der Varianz innerhalb Punkt × Option); auch echt
  nahezu gedächtnislos (P(weitere Validate-Sitzung | k) 0,67–0,74 für alle k). Ob Incomplete Files kommt: AUC 0,58 (Simulator 0,55); Anzahl
  Validate innerhalb r 0,22 (Simulator 0,125), Incomplete Files 0,19 (Simulator 0,035).
- Nebenbefund Simulator-Treue: zu viele Validate-Sitzungen je Fall (3,46 ± 4,58 gegen echt 2,33 ± 2,71; Weiter-Wahrscheinlichkeit 0,76–0,81 statt
  0,67–0,74); Incomplete-Files-Runden passen (2,13 gegen 1,98).
- Folge: Auch echt ist die fallgenaue Länge zu ≥ 93 % Zufall; die Simulatorschlüsse von 19:15 gelten sinngemäß. Der kleine vorhersagbare Teil ist
  echt etwas größer (vor allem Restzeit), ein PSP auf echten Daten könnte also bestenfalls r ≈ 0,2 innerhalb Punkt × Option erreichen.
  Noch nicht gemessen: wie nah ein PSP auf echten Daten an diese Grenze kommt.

## 2026-12-01 19:15: Fallgenaue Länge ist im Simulator v3 kaum vorhersagbar – v3zsg liegt an der Obergrenze, kein PSP-Fehler (Nutzer: „prüfe lieber, warum das Bestimmen der fallgenauen Länge so schlecht ist“)

Ordner `scripts/results_100k/laenge_diagnose_20261201/` (zustaende.py, vorhersagbarkeit.py/.md, ziehungen_split.py, auswertung_split.py/.md,
schleifen_gb.py/.md). Zustände = erster Besuch je Wahlpunkt; Training 372k aus dem 4-fachen v3-Log (Trainingslog v3zsg), Test Bank-Läufe
(Auswahl 1600 wie suffixguete_v3, dazu alle 6.865).
- Obergrenze ohne Modellannahme: Zustände mit identischer Token-Folge bis zur Option (98–100 % liegen in Gruppen ≥ 2) erklären
  höchstens 0,2–2,4 % der Varianz der Länge (r max 0,04–0,16), der Restzeit 0–1,6 %.
- Gradient Boosting auf allen Merkmalen, auch denen nur des Simulators (Angebotsattribute, Monat): Länge r 0,19 (alle Test 0,23), R² 0,03–0,05,
  innerhalb Punkt × Option r 0,11–0,12; naiv (Mittel je Punkt × Option) r 0,16. Simulator-Merkmale bringen nichts dazu.
- v3zsg: r 0,185 / innerhalb 0,111 (suffixguete-Lauf, 50 Ziehungen); Neuziehung 2×50: innerhalb 0,047, ohne Ziehungsrauschen 0,063
  (Split-Half-Reliabilität der Fallmittel innerhalb nur 0,55 bei 100 Ziehungen). Gezogene Fallmittel korrelieren mit GB r 0,72. Streuung der
  Ziehungen je Zustand 19,6 Events ≈ echte Streuung innerhalb Punkt × Option 18,7 → Verteilung richtig breit.
- Ursache: ≈ 80 % der Varianz der Länge nach dem Wahlpunkt stammen aus zwei Schleifen, W_Validate application (≈ 0,41–0,44) und W_Call
  incomplete files (≈ 0,37–0,38). Im Simulator sind sie gedächtnislos: P(weitere Validate-Sitzung | k) 0,76–0,81 für jedes k (geometrisch), ob
  Incomplete Files überhaupt kommt, ist am Wahlpunkt Zufall (GB-AUC 0,55, Anzahl r 0,05; PSP r ≈ 0). Jede Runde zieht das Simulator-LSTM neu
  aus dem Zufallsstrom des Falls; im Prefix steht dazu nichts.
- Restzeit: GB innerhalb r 0,11 (R² ≈ 1,5 %), v3zsg ≈ 0 (−0,01 … 0,03) bei zu breiten Ziehungen (SD 16,6 d gegen echt 13,3) → kleiner
  vorhersagbarer Rest, den der PSP nicht trifft (passt zu 17:13: Event verschiebt Abstand nur in der Streuung).
- Folge: Fallgenaue Länge/Restzeit ist kein brauchbarer Gütemaßstab in v3 (jedes Modell ≈ naiv); Maßstab bleiben Verteilungen je Option und
  Effekte (Prüfstand). Offen: Obergrenze am echten BPIC17-Log (dort könnte mehr fallbezogene Struktur sein als im Simulator-LSTM).

## 2026-12-01 18:20: β-NLL in v3 gestartet – v3zdb1 = v3zd + β 1 (Nutzer: „trenne simv3 auf zwei Decoder, einen für Event-, einen für Zeitverlust, dann β-NLL und sieh nach, wie gut die Zeiten vorhergesagt werden“)

- Bisher lief β-NLL nur in BPIC17 (β 0,5 allein: Storno-Kopf 3,6 → 6,8 d nach 3 Ep., abgebrochen; β 1 nur mit Steigung je Event). In der
  ganzen v3-Kette (simv3, v3zd, v3zdms, v3zsi, v3zsi2, v3zsg, simv3x2) nie gesetzt. In v3zsg (static_map) würde β nichts tun: dort lernt
  kein Zeit-Teil (zwei_decoder.py:490), der Zeit-Decoder kommt eingefroren aus v3zdms.
- Aufbau: `data/bpic17_psp_v3_zwei_decoder_bnll.sh` (tmux psp_v3zdb1) = genau v3zd (warm aus simv3, --two-decoders frozen, Eingabe-
  Dropout 0,5 + Statik nur im Event-Decoder, 4 Ep., LR 1e-4, TF 1) plus `--beta-nll 1.0`. v3zd ist die Kontrolle ohne β (Zeit-Decoder
  lernt unter TF nur aus echten Events und Zeitverlust). Rauchtest 300 Fälle ok (Zeitverlust → 541.736 Gewichte des Zeit-Decoders).
  Wartet auf ≥ 36 GB frei (Online konformanz_v3zsg läuft bis ~19 Uhr), Training ~2¾ h.
- Messung neu: `bnll_v3_20261201/zeit_je_event_v3.py` – Teacher Forcing auf 1.500 Bank-Fällen v3 (zufälliger Schnitt), je echtem Schritt
  μ, σ, gezogenes Mittel max(0, μ+σz), Abdeckung 80 %, CRPS, je Event; Streuung der Event-Mittel; Summe über den echten Pfad
  (Restzeitfehler ohne Pfadfehler). Basis simv3 / v3zd / v3zdms läuft schon (tmux bnll_v3_basis). Nach dem Training: eventzeit.py,
  zeit_je_event für v3zdb1, Suffixgüte v3 (frei gezogen) für v3zd und v3zdb1 → suffixguete_v3_20261130/bnll_v3/.
- **Basis gemessen (18:35, 1.500 Bank-Fälle, 30.559 TF-Schritte; simv3 / v3zd / v3zdms):** μ je Schritt zu klein (Fehler −0,26 / −0,27 /
  −0,28 d, MAE 0,57 / 0,57 / 0,56), das gezogene Mittel max(0, μ+σz) aber fast unverzerrt (−0,02 / −0,04 / −0,01) → **das Abschneiden bei 0
  gleicht das zu kleine μ aus**; Abdeckung 80 %: 97,5 / 97,5 / 97,7 % (zu breit); CRPS 0,378 / 0,377 / 0,370. Event-Mittel: Streuung echt
  2,44 d, μ 0,82 / 0,83 / 0,87 (Korrelation 0,76–0,78; mehr als der reine Event-Versatz 0,05, weil h den nächsten Abstand aus dem Kontext
  mitliest). Über den echten Pfad (1.460 Fälle, Σ echt 13,9 d): Σμ −5,6 / −5,6 / −5,9 d, Σ gezogen −0,79 / −1,06 / −0,47 d, MAE 7,1 / 7,0 /
  6,6. A_Cancelled (n 463, echt 19,2 d, Median 26,5): μ 3,5 / 3,5 / 3,8 d, σ 21 / 21 / 25, gezogen 10,4 / 10,2 / 12,0, Abdeckung 98–99 %.
  → Aufteilen allein (v3zd) ändert an den Zeiten nichts; der Suffix-Verlust (v3zdms) hebt Σ gezogen über breiteres σ, nicht über μ.
  Datei `bnll_v3_20261201/zeit_je_event.md`.

## 2026-12-01 17:13: Das gezogene Event verschiebt seinen Abstand nur in der Streuung, nicht im Mittel (Nutzer: „zieht der Zeit-Decoder in Abhängigkeit vom Event-Decoder? ein spezifisches Event hat ja tendenziell andere Zeit“)

`eventzeit_20261201/eventzeit.py` (nur Gewichte, kein Ziehen) + `eventzeit_<netz>.md/.csv`. Aufbau (zwei_decoder.py, decoder.numeric_prediction): Der
Zeit-Decoder sieht als LSTM-Eingabe das zuletzt gezogene Event (Schritt t−1); das Event von Schritt t kommt nur über einen additiven Term
emb(Event)·w + b in die Zeitköpfe, getrennt für μ und log σ². Den Zustand des Event-Decoders sieht er nicht.
- v3zsg = v3zdms (Zeit-Decoder seit v3zdms eingefroren): Versatz von μ über die Events mit > 1.000 Vorkommen −0,14 … +0,17 d, SD **0,05 d**; σ-Faktor **0,02 … 5,8**.
  Wahre Abstands-Mittel je Event im v3-Log: SD **1,94 d** (Gesamt-SD 2,65 d). Korrelation wahres Mittel ~ μ-Versatz 0,16.
- Beispiele (wahr Mittel / Median → Modell μ-Versatz, σ-Faktor): A_Cancelled 19,9 / 26,7 d → −0,03 d, ×2,6; O_Accepted 0,97 / 0,04 d → −0,09 d, ×2,6;
  O_Sent 0,002 d → −0,09 d, ×0,02. Ob Storno oder Annahme gezogen wird, ändert das Mittel des Abstands also nicht, nur die Breite.
- Einzel-Decoder simv3-Basis (ZZ-TF1): gleiches Bild (μ-Versatz SD 0,04 d, σ-Faktor 0,03 … 4,5) → nicht durch die zwei Decoder entstanden;
  wie BPIC17 18.11. (Kopf-Mittel vor A_Cancelled 3,6 statt 20,6 d).
- Deutung: Das ereignisspezifische Mittel kann nur über h_t kommen, also über das Vorhersehen des nächsten Events aus dem Kontext. Wo das
  offen ist (Storno gegen Annahme), wird μ ein Mittel über die Kandidaten, und die genauen kurzen Abstände ziehen es nach unten. Passt zur
  Stauchung des Abstands Storno ↔ Annahme (wahr 10–11 d, Modell ≈ 3 d, Eintrag 14:05). Mechanismus wie bekannt: Unter der abgeschwächten
  Normal-NLL ist es billiger, σ je Event zu vergrößern, als μ zu verschieben (der μ-Gradient wird durch σ² geteilt).
- Bisher dagegen versucht nur in BPIC17 mit einem Decoder (18./19.11.): Kopf je Event mit Versatz und Steigung (Steigung trifft das Storno-Mittel,
  online kein Gewinn), β-NLL. `--time-event-head` hängt die Parameter an net.decoder, nicht an den Zeit-Decoder → für v3zsg nicht nutzbar ohne Anpassung.

## 2026-12-01 17:05: Zwei Decoder gegen einen – Belege (Zusammenschau, keine neue Messung) (Nutzer: „gibt es denn überhaupt einen Hinweis darauf, dass zwei Decoder besser sind als einer?“)

- Sauberer Vergleich (nur die Decoder-Zahl verschieden) gibt es nicht. Am nächsten: ED50 gegen ZD50 (BPIC17, beide warm aus ZZ-TF1,
  Eingabe-Dropout 0,5, 4 Epochen TF1; ZD50 mit eigenem Zeit-Decoder **ohne** Dropout → zwei Dinge zugleich verändert). Keiner von beiden
  ist mit einem Ein-Decoder-Zwilling online getestet; ED50 gar nicht online.
- Für zwei Decoder: gezogene Restzeit −1,94 → −0,20 d (ZZ-TF1 +0,35), Übergangsverstöße 0,50 / 0,47 → 0,34 / 0,30 je 100 Events, leads
  Tage bis O_Accepted 0,44 → 1,31 (wahr 1,30), Prüfstand Restzeit-Wirkung |Fehler| 1,38 → 1,16 (ZZ-TF1 1,30; SE der Wahrheit je Zelle 0,23–0,32).
- Gegen: Angebotsgedächtnis +0,5–0,7 → +0,15, Restzeit-Wirkung nachlegen 1. Besuch 0,77 → 0,12 (wahr 1,78) – genau die Wirkung, an der die
  Durchlaufzeit-Policy online verliert. Erst Zeit-Dropout + Suffix-Verlust (ZDSVTD) holt sie teilweise zurück (0,50–0,68).
- v3: v3zdms gegen simv3-Basis besser (DLS +0,012 ± 0,001, Verstöße 0,61 → 0,42, Restzeit-Verzerrung 0,77 → 0,55, Prüfstand 2,08 → 1,84,
  Korrelation 0,21 → 0,48), aber v3zdms bringt zugleich Statik im Decoder, Eingabe-Dropout, Suffix- und Meilenstein-Verlust mit.
  sw0sv (ein Decoder je Option-Netz) ist auf dem Prüfstand v3 besser (1,72) und online in der Konformität (76,8 gegen 73,3 %).
- Online: ZZ-TF1 −0,08 gegen ZD50 +2,01 verzerrt (100 Ziehungen ohne keyed gegen 300 keyed). Bester Zwei-Decoder-PSP BPIC17 ZDSVTD +2,31
  (tlsvk, ein Decoder + Kalibrierung, 0,30 ± 0,14 schneller); v3 Durchlaufzeit v3zdms 20,83 = sw0sv 20,89 = Regel.
- Schluss: Belegt ist nur, dass der eigene Zeit-Decoder die **Abläufe gültiger und die Zeitlage richtiger** macht (Ziel „ein Modell“, kein
  Kalibrieren). Für bessere **Optionswirkungen auf die Zeit** oder bessere Entscheidungen gibt es keinen Beleg; der einzige nahe Vergleich
  verliert die nachlegen-Wirkung. Fehlender Versuch: Ein-Decoder-Zwilling von v3zdms mit gleichem Rezept (gleicher Warmstart, Dropout,
  Statik, Suffix-/Meilenstein-Verlust – Meilenstein-Verlust läuft bisher nur im Zwei-Decoder-Trainer) → Prüfstand v3 + Suffixgüte + online.

## 2026-12-01 16:10: Prefix → Restzeit je Fall – alle v3-Netze ≈ naiv (r 0,04–0,07, innerhalb Punkt × Option ≈ 0) (Nutzer: „die Modelle stellen keinen Zusammenhang zwischen Prefix und Suffixverlauf her?“)

`suffixguete_v3_20261130/praefix_zusammenhang.py/.md` (keine neuen Ziehungen; dieselben 1.600 Zustände × 50 Ziehungen wie die Suffixgüte v3, Option der Bank):
- Korrelation gezogenes Fallmittel ↔ echte Restzeit 0,04–0,07 bei allen 10 Netzen (sw0sv 0,036, v3zdms 0,054); innerhalb Punkt × Option −0,01 … 0,06.
- MAE Modell 11,18–11,45 d, naives Mittel je Punkt 11,01 d → kein Netz schlägt das Punktmittel.
- Streuung der gezogenen Fallmittel 2,3–2,8 d gegen echte Restzeit SD 12,7–14,4 d → jeder Fall bekommt fast dieselbe Restzeit.
- Suffixlänge: r 0,13–0,18 (innerhalb Punkt × Option 0,02–0,11) – etwas Fallbezug auf der Event-Seite, kaum auf der Zeitseite.
- Deutung: Der Prefix steuert die nächsten Schritte (Schritt 1/2/3 richtig 85/74/68 %, unter TF gelernte Merkmalsabhängigkeiten K2/K3), aber nicht den
  weiteren Verlauf bis zum Fallende. Ein Teil ist echter Zufall (30-Tage-Frist, BPIC17 alle Modelle ≈ naiv), aber der Prüfstand zeigt systematische
  Teilgruppen-Unterschiede von 2–5 d, die ein Modell zumindest teilweise treffen könnte. Gleiche Ursache wie die flachen Optionswirkungen.

## 2026-12-01 13:49: Suffixgüte v3 für v3zsg – gezogene Restzeit-Verzerrung halbiert (+0,71 statt +1,37 d), DLS 0,381 statt 0,374

`suffixguete_v3_20261130/v3zsg/suffixguete_v3.md` (1.600 Zustände, 50 Ziehungen, gleiche Zustände für beide): DLS v3zsi2 0,374 / v3zsg 0,381; Suffixlänge
gezogen 34,3 / 33,7 (echt 32,7); Restzeit gezogen 21,86 / 21,20 d (echt 20,48), MAE 11,33 / 11,26, CRPS 7,44 / 7,46, Abdeckung 80 % 0,83 / 0,83.
Online dlz_v3zsg läuft seit 13:49.

## 2026-12-01 16:35: Online dlz_v3zsg 20,70 d – bester Durchlaufzeit-PSP in v3, aber = Regel (n.s.); v3zsi −1,11 ± 0,34 d geschlagen

12 Seeds, 300 Ziehungen, Aufbau F (`hebel2_20261201/online_dlz_v3zsg.log`, Tabelle `kuenstliche_effekte_20261120/online_konformanz.md`).
dlz_v3zsg 20,696 d, 0,971 Abweichungen, 56,2 % konform. Gepaart (andere − dlz_v3zsg, Tage): Regel +0,14 ± 0,41 (n.s.), Bank −0,25 ± 0,43,
orakel_dlz −1,42 ± 0,49, dlz_v3zsi +1,11 ± 0,34 (sig.), dlz_v3zdms +0,14 ± 0,23, dlz_v3ztl +0,36 ± 0,35, dlz_sw0sv +0,19 ± 0,39.

Wahlen je Teilgruppe (`hebel2_20261201/wahlen_v3zsg_dlz.md`, Anteil „andere“ = nicht Regel; Ziel nach dlz_wahrheit, Regel an den übrigen Punkten):
konzept ab 11k 0,71 (Ziel andere; v3zsi 0,47, orakel_dlz 0,81), nach V. Car 0,75 (Ziel andere; v3zsi 0,52), konzept unter 11k 0,09 (Ziel Regel),
nach V. ohne 0,16 (Ziel Regel; v3zsi 0,01); nachlegen ab 0,84 d 0,38 / ab 1,71 d 0,23 (Ziel andere), unter 0,84 d 0,45 (Ziel Regel, n = 1.724);
leads unter 11k 0,69 / ohne 0,23 (Ziel Regel). Anteil wie dlz-Ziel 0,631 (v3zsi 0,594, v3ztl 0,617, Regel 0,763, orakel_dlz 0,970).
Gewinn kommt aus den merkmalsabhängigen Zellen (konzept ab 11k, nach V. Car); Verluste bei nachlegen (dauerabhängig, Vorzeichen im Prüfstand falsch)
und leads.

**Korrektur Begriff bei leads:** Regel-Option bei handle_leads ist **withdraw** (online_konformanz PUNKTE, d_ohne_ziehungen.RULE), „andere“ = start.
Nachgezählt in choices.csv: cf_rueckwaerts withdraw 1.439 / start 20, konformanz_v3zdms start 1.262 / withdraw 190, dlz_v3zsg start 641 / withdraw 818.
Der Forest bleibt also bei withdraw (Regel), die PSP-Arme wählen start. Frühere Angaben „withdraw 0,1 % / 100 %“ (z. B. Eintrag 2026-11-24 zu
cf_rueckwaerts) meinen den Anteil start. Wahrheit leads unter 11k je nach späterer Entscheiderin verschieden: Prüfstand (Bank an den übrigen Punkten)
Restzeit start − withdraw −3,08 d; dlz_wahrheit (Regel an den übrigen Punkten) +2,03 ± 1,43 d, Abweichungen +0,15 ± 0,08.

## 2026-12-01 14:05: Wo die Zeitseite verliert – Abstand Storno ↔ Annahme gestaucht (Nutzer: „Wo ist das Problem bei der zeit eigentlich?“)

Aus `hebel2_20261201/pruefstand_v3_merkmale_mit_v3zsg.csv` (v3zsg, Regel-Option, Tage ab dem Options-Event bis zum ersten Auftreten):
- A_Cancelled wahr 25–34 d (30-Tage-Frist), Modell 21–27 d → 3–8 d zu früh in allen Zellen.
- O_Accepted wahr 16–21 d, Modell 18–23 d → 1–5 d zu spät.
- Abstand Storno − Annahme also wahr ≈ 10–11 d, im Modell ≈ 3 d. Jede Verschiebung des Ausgangs (D1, D3) ist im Modell nur ≈ ein Drittel wert.
- Die Verschiebung selbst ist nur halb gelernt: nachlegen ab 0,84 d Storno-Anteil wahr 0,30 → 0,08 (−22 pp), Modell 0,30 → 0,19 (−11 pp).
- Zusammen ≈ ein Sechstel des Ablauf-Effekts; die zusätzlichen Schritte des weiteren Angebots bleiben → Vorzeichen kippt
  (nachlegen ab 0,84 d wahr −1,35 / −1,58, v3zsg +0,12 / +0,39; grobe Rechnung −0,11 × 3 d + Mehrschritte ≈ +0,2 … +0,4 passt).
- Gleiches Muster wie BPIC17 am 18.11. (Kopf-Mittel vor A_Cancelled 3,6 statt 20,6 d, σ schluckt den Fehler). In v3 bisher keine Zeitverteilungs-Variante
  erprobt (alle v3-Netze: Normal-NLL mit Abschwächung). β-NLL / Kopf je Event halfen in BPIC17 beim Storno-Mittel, aber nicht online.

## 2026-12-01 13:50: Prüfstand v3 für v3zsg – Zielzellen besser (2,23 statt 2,74 d), konzept ab 11k richtig, nachlegen weiter falsch

Pipeline `prescriptive/data/bpic17_psp_v3_hebel2_online.sh` (tmux psp_v3zsg_online, Nutzer: „Ja aber was ist mit der durchlaufzeit“), Prüfstand v3
(pruefstand_v3_20261130, 300 Zustände je Zelle, 50 Ziehungen) für v3zsi2 und v3zsg. Kopie `hebel2_20261201/pruefstand_v3_mit_v3zsg.md` / `..._merkmale_mit_v3zsg.csv`.

| Modell | Restzeit-Wirkung \|Fehler\| alle Zellen | Zielzellen (nach V. Car, leads < 11k) | Korrelation | Vorzeichen | mittlere \|Wirkung\| (wahr 2,14) |
|---|---|---|---|---|---|
| v3zdms | 1,84 | 2,52 | 0,48 | 5/10 | 0,75 |
| v3zsi2 (ohne Gewichte) | 1,82 | 2,74 | 0,45 | 7/10 | 0,61 |
| **v3zsg** | **1,79** | **2,23** | 0,59 | **8/10** | 0,72 |
| sw0sv | 1,72 | 1,97 | 0,43 | 7/10 | 0,60 |
| v3ztl | 1,83 | 2,67 | 0,68 | 8/10 | 0,44 |

Restzeit-Wirkung (andere − Regel, Tage) je Zelle, wahr / v3zsi2 / v3zsg:
- konzept ab 11k −0,65 / −0,24 / **−2,00** (Richtung richtig, zu groß); Ablauf A_Pending am Ende +0,57 / 0,13 / **0,29** (D1 halb, sw0sv 0,28).
- konzept unter 11k +4,12 / 0,28 / 0,48 (alle Modelle weit zu klein).
- leads unter 11k −3,08 / −0,79 / −0,88 (Verlust über eigene Zeiten, unverändert); leads ohne +2,16 / 0,07 / 0,47.
- nach V. Car −2,78 / +0,41 / **−0,51** (Vorzeichen jetzt richtig, klein; sw0sv −2,72); nach V. ohne +2,75 / 1,89 / 1,43.
- nachlegen ab 0,84 d −1,35 und −1,58 / +0,53, +0,51 / **+0,12, +0,39** (weiter falsches Vorzeichen); unter 0,84 d +1,81 / 0,31 / 0,11; ab 2. Besuch +1,10 / 1,05 / 0,80.

Lesart: Die Gewichte verbessern die von Fallmerkmalen abhängigen Zellen (konzept ab 11k, nach V. Car), nicht die dauerabhängigen (nachlegen) und nicht
den Zeitverlust bei leads. Wirkungen bleiben im Mittel ein Drittel der wahren. Online dlz_v3zsg läuft (≈ 16:30), danach konformanz_v3zsg.

## 2026-12-01 13:05: Hebel 2 (v3zsg) fertig – K1 zur Hälfte gelernt, K2 fast richtig, K3 gleich, K4 unverändert; Wahl bei konzept 61 → 76 % richtig

Lauf v3zsg (10 Epochen, v3zsi2-Rezept + Schrittgewichte C50; einziger Unterschied zu v3zsi2 = Gewichte), fertig 12:58.
Modelle `psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsg.pkl` / `_v3zsg_crn.pkl`. Dateien: `zwei_decoder_20261126/tf_sonde_sg_verlauf.md`,
`sonde_v3_zsg.md`, `tf_sonde_nachlegen_sg.md`.

**Teacher-Forcing-Probe K1/K2 (Epoche 10)**

| | v3zsi | v3zsi2 Ep. 10 | **v3zsg Ep. 10** | wahr |
|---|---|---|---|---|
| V annehmen < 5k / 5–8k / 8–11k | 0,979 / 0,962 / 0,942 | 0,969 / 0,961 / 0,944 | 0,976 / 0,976 / 0,961 | ≈ 0,99 |
| V annehmen 11–15k / 15–25k / ≥ 25k | 0,961 / 0,925 / 0,911 | 0,960 / 0,933 / 0,937 | **0,818 / 0,766 / 0,729** | 0,60 |
| Lücke unter − ab 11k | 0,03 | 0,01 | **0,20** | 0,39 |
| A vervollst. < 5k / 5–8k / 8–11k (Log 0,25 / 0,28 / 0,34) | 0,236 / 0,268 / 0,193 | 0,264 / 0,321 / 0,235 | 0,218 / 0,328 / 0,312 | |
| A vervollst. 11–15k / 15–25k / ≥ 25k (wahr 0) | 0,095 / 0,038 / 0,010 | 0,127 / 0,048 / 0,009 | **0,021 / 0,007 / 0,006** | 0 |
| P(wahr) | 0,818 | 0,816 | 0,818 | |

- Verlauf der Lücke über die Epochen: 0,11 / 0,11 / 0,16 / 0,16 / 0,17 / 0,14 / 0,15 / 0,08 / 0,11 / 0,20. Schwankt (LR 1e-2), Richtung aber stetig;
  unter 11k bleibt V in allen Epochen bei 0,96–0,99 (kein Gleichtakt mehr wie bei v3zsi2). K1 ist zur Hälfte gelernt und hatte am Ende noch kein Plateau.
- Ungewichtete Validierung concept:name je Epoche 9,49 / 9,38 / 9,32 / 9,56 / 9,43 / 9,60 / 9,43 / 9,59 / 9,47 (Warmstart 9,42; v3zsi2 9,38–9,59, Ende 9,53): keine Verschlechterung.

**K3 / K4 (Teacher-Forcing-Probe nachlegen)**: K3 (senden ≥ 1,71 d, P(W_Call) Log 0,54): v3zsg 0,565, v3zsi2 0,507; Mittelgruppe 0,84–1,71 d (Log 1,0)
0,79 statt 0,74, also leicht besser. K4 (weiteres < 0,84 d, P(O_Created) Log 0,37): v3zsg 0,78, v3zsi2 0,74, andere Gruppen 0,89 / 0,92 (Log 1,0):
Lücke 0,11 wie vorher, K4 weiter nur angedeutet (Gewicht nur ×1,35). Mittlere P(wahr) dort 0,873 statt 0,866.

**Gezogene Suffixe bei konzept (sonde_v3_zsg)**: W_Validate fehlt unter annehmen ≥ 11k 0,39 / 0,41 / 0,38 (v3zsi2 0,29 / 0,29 / 0,27; < 11k beide ≈ 0,25;
Trainings-Log 0,25–0,30 bzw. 0,67–0,70): in den Ziehungen etwa ein Drittel des Effekts. Zweites A_Complete unter vervollständigen ≥ 11k 0,025 / 0,012 / 0,015
(v3zsi2 0,129 / 0,046 / 0,015), 8–11k 0,27 (v3zsi2 0,19, Log 0,31).
Wahl (weniger gezogene Abweichungen) bei konzept, kurzsichtig richtig = unter 11k annehmen, ab 11k vervollständigen:
v3zsg unter 11k 89 %, ab 11k 64 % (53 / 80 / 56 %), gesamt **76 %**; v3zsi2 96 % / 27 %, gesamt 61 %.
Bei leads (keine eigenen Konformitätseffekte, nur nachgelagerte) verschieben sich die Unterschiede ab 11k um 0,3–0,4 Abweichungen; ohne Wahrheit hier nicht beurteilt.

**Schranke** (K1 V ab 11k deutlich unter 0,91, K2–K4 / P(wahr) nicht schlechter): erfüllt. Kein Online-Lauf ohne OK
(online konformanz + dlz mit 12 Seeds dauerte bei v3zsi ≈ 4,5 h).

## 2026-12-01 11:35: Hebel 2 (v3zsg) nach Epoche 1 – K1 beginnt sich zu trennen, ohne Gleichtakt

Lauf v3zsg (v3zsi2-Rezept + Schrittgewichte C50, einziger Unterschied zu v3zsi2), Teacher-Forcing-Probe nach Epoche 1
(`zwei_decoder_20261126/tf_sonde_sg_verlauf.md`). V = P(W_Validate) an der ersten Prüfung nach konzept annehmen (wahr: < 11k ≈ 0,99, ≥ 11k 0,60).

| | v3zsi (Start) | v3zsi2 Ep. 1 | v3zsi2 bestes Ep. (4) | **v3zsg Ep. 1** |
|---|---|---|---|---|
| V < 5k / 5–8k / 8–11k | 0,979 / 0,962 / 0,942 | 0,978 / 0,973 / 0,950 | 0,947 / 0,920 / 0,882 | **0,975 / 0,981 / 0,966** |
| V 11–15k / 15–25k / ≥ 25k | 0,961 / 0,925 / 0,911 | 0,965 / 0,915 / 0,876 | 0,911 / 0,888 / 0,845 | **0,935 / 0,832 / 0,823** |
| Lücke (Mittel < 11k − Mittel ≥ 11k) | 0,03 | 0,05 | 0,04 | **0,11** |
| A (2. A_Complete) < 5k / 5–8k / 8–11k (Log 0,25 / 0,28 / 0,34) | 0,236 / 0,268 / 0,193 | 0,255 / 0,282 / 0,201 | | 0,179 / 0,270 / 0,196 |
| A 11–15k / 15–25k / ≥ 25k (wahr 0) | 0,095 / 0,038 / 0,010 | 0,085 / 0,028 / 0,006 | | **0,020 / 0,004 / 0,004** |
| P(wahres nächstes Event) | 0,818 | 0,815 | 0,819 | 0,818 |
| Validierung concept:name (ungewichtet) | 9,42 (Warmstart) | 9,40 | 9,38 | 9,49 |

- K1: Zum ersten Mal sinkt V nur über 11k (bis 0,82), unter 11k bleibt es bei 0,97–0,98. Bei v3zsi2 bewegten sich alle Klassen gemeinsam (Gleichtakt).
  Die Lücke ist nach einer Epoche etwa doppelt so groß wie je bei v3zsi2, aber noch weit von 0,60 entfernt; 11–15k (0,935) hinkt nach.
- K2: Über 11k fast richtig (0,02 / 0,004 statt 0,10 / 0,04). Unter 11k unverändert zu niedrig, < 5k etwas schlechter (0,18 statt 0,24).
- P(wahr) unverändert. Die ungewichtete Validierung steigt um 0,07, liegt aber im Bereich, in dem v3zsi2 zwischen den Epochen schwankte (9,38–9,59).
- Validierung läuft über die ursprüngliche (ungewichtete) Verlustfunktion (`validation_epoch` → super()), daher vergleichbar.
- Stand: nur Epoche 1 von 10. Bei LR 1e-2 schwankte v3zsi2 stark zwischen den Epochen; erst der Verlauf zeigt, ob die Trennung bleibt.
  Ende ≈ 12:45, danach gezogene Probe (sonde_v3_zsg) und K3/K4 (tf_sonde_nachlegen_sg). Kein Online-Lauf ohne OK.

## 2026-12-01 11:25: Drei Konformitäts-Bilder in EXTRAZWISCHENERGEBNISSE/2017/conformance (Nutzer: „oky und mein bestes conformance modell?“)

- `psp_register/konformanz_bilder.py` (nur vorhandene Daten, 8 s): online_konformanz_v3.png (alle 28 Arme, gepaart gegen Regel),
  wahlen_konformanz_v3.png (Gegenstück zum AIPW-Richtungsbild: je Teilgruppe der Effekte v3 Anteil Wahlen wie das Konformitäts-Ziel,
  Kopfzeile wahre Wirkung aus wahrheit_f_regel.csv), suffix_vorhersage_v3.png (suffixguete_v3_20261130 inkl. v3ztl / v3zts).
- Bestes PSP sw0sv: 76,8 % konform, gegen Regel +4,8 ± 0,9 pp, zugleich 0,64 ± 0,36 d schneller; Wahlen wie Ziel 75 % (Regel 77 %,
  Forest rückwärts 84 %). sw0sv trifft Konzept < 11k (90 %), Nachlegen < 1,71 d (98–100 %), Leads ≥ 11k (97 %), verfehlt aber nach V.
  (Car 35 %, übrige 20 % – Ziel „andere“), Konzept ≥ 11k nur 65 %, Nachlegen ≥ 1,71 d 55 % und Leads < 11k 54 %. Gegen die Regel (dort
  0 %) gewinnt sw0sv an Konzept ≥ 11k, Nachlegen ≥ 1,71 d und nach V.; es verliert an Leads < 11k (54 gegen 100 %) und Konzept < 11k
  (90 gegen 100 %). Über alle Wahlen 75 gegen 77 % wie Ziel, trotzdem +4,8 pp konform, weil die gewonnenen Teilgruppen größere Wirkung haben.
- Suffixgüte v3: sw0sv DLS 0,384 (= v3zdms), Restzeit-Bias +0,45 d, ungültig 0,78 je 100 (v3zdms 0,50, v3ztl 0,42).

## 2026-12-01 11:30: olsv / olsvcf in den drei BPIC17-Bildern (Nutzer: „hast du von olsvcf diese Daten und kannst die dort eintragen?“)

- Bilder liegen jetzt in `EXTRAZWISCHENERGEBNISSE/2017/durchlaufzeit/` (vom Nutzer verschoben); Ziel-Pfade in aipw_richtung_bild.py,
  suffix_tabelle_bild.py, online_tabelle_bild.py angepasst. Online-Bild hatte olsvcf schon (Abschnitt L, +2,64 ± 0,35).
- **AIPW-Richtung** (psp_rauschen.py auf der Hülle option_learner_sv_crn, 200 Testentscheidungen je Punkt, 100 Ziehungen; neu
  `option_learner_20261122/rauschen_ol_sv_crn`): olsv 94 / 98 / 94 / 98 % in AIPW-Richtung, Effekt +2,2 / +2,8 / −2,1 / −2,2 d
  (AIPW +5,2 / +3,0 / −1,4 / −2,2), SE je Entscheidung 1,1–1,2 d, ρ 0,68, |z| > 2 bei 41–65 %. Neben tlsvk (97/98/88/95 %) das
  richtungstreueste PSP, an nachlegen und leads klar vorn.
- **olsvcf** (`psp_cf_20261123/olsvcf_richtung.py`, dieselben Entscheidungen, Forest bei |Diff| < 1,96 SE): 100 % an allen vier Punkten;
  der Forest entscheidet bei 100 Ziehungen 34–57 % der Fälle und wählt dort immer die AIPW-Richtung (online mit 300 Ziehungen nur 19 von
  6.632 Wahlen geändert, weil olsv dort schon fast immer wie die Regel wählt). Effekt und Rauschen = olsv.
- **Suffixgüte** (neuer Abschnitt C, `suffix_realismus_20261123/olsv_suffixguete.py` aus olsv_realismus.csv: 400 erste Besuche der
  Wahlpunkte in Bank-Läufen Aufbau F, 30 Ziehungen, echt = Simulator): olsv gegen Semi-Markov Schritt 1 86/74 %, Schritt 5 55/41 %,
  DLS 0,41/0,31, Restzeit-MAE 11,0/11,4 d, Bias +0,4/0,0, CRPS 7,6/7,8, Abdeckung 80 % 77/89 %, ungültig 0,7 je 100. In Aufbau A nicht
  gemessen (Netze kennen nur Wahlpunkt-Proben); C nicht mit A/B vergleichbar.
- Register: staende.json in option_learner_20261122 und psp_cf_20261123, Texte in register_erstellen.t_learner_staende; 74 Zeilen.

## 2026-12-01 10:15: Basis auf dem doppelten v3-Log fertig – K1 auch mit doppelter Datenmenge nicht gelernt, K2 etwas stärker; Hebel 2 gestartet

- Lauf simv3x2_s60_zaehler_zeit_tf1 fertig 08:03 (3 Epochen, 1,98 Mio. Proben, davon 157.929 am Wahlpunkt), TF-Probe 08:13
  (`basis_x2_20261201/tf_sonde_basis_x2.md`, alte Basis simv3 gegen neue simv3x2, beide ohne Statik im Decoder). Validierung je Epoche
  12,73 / 12,88 / 13,11 (steigt).
- K1 (P(W_Validate) nach annehmen, wahr ≈ 0,99 / 0,60): alt 0,96 / 0,97 / 0,96 | 0,98 / 0,96 / 0,97, neu 0,94 / 0,95 / 0,94 | 0,97 / 0,95 / 0,96 –
  kein Abstand zwischen unter und ab 11k, **nicht gelernt**. K2 (Log 0,25 / 0,28 / 0,34 | 0): alt 0,09 / 0,10 / 0,11 | 0,07 / 0,06 / 0,06, neu
  0,10 / 0,13 / 0,14 | 0,07 / 0,06 / 0,06 – etwas stärker getrennt, weit unter dem Log (v3zdms mit Statik im Decoder 0,25 / 0,29 / 0,23).
  P(wahr) 0,814 → 0,821.
- Deutung: Mehr Daten erhöhen die Zahl der K1-Übergänge, nicht ihren Anteil am Verlust (weiter ≈ 0,1 % der Schritte) – passt dazu, dass
  der Anteil entscheidet; genau den ändert Hebel 2. Für Hebel 2 bleibt der Ausgangspunkt daher v3zsi (alte Kette); ein Neuaufbau der Kette auf
  der neuen Basis lohnt erst, wenn die Gewichte wirken.
- Nutzer „ja“ (10:10): Lauf v3zsg (`data/bpic17_psp_v3_hebel2.sh`, tmux psp_v3zsg) seit 10:11, Laden ≈ 1 h, dann 10 Epochen à ≈ 8 min mit
  TF-Probe je Epoche; Ende mit Proben ≈ 12:30.

## 2026-12-01 06:30: Hebel 2 vorbereitet – Schrittgewichte nach Information der Fallmerkmale (C50), Code + Prüfungen, Lauf v3zsg bereit (Start braucht OK)

- Nutzer „ja, fang mit der Vorbereitung an“. Schritt 1 `hebel2_20261201/gewichte_analyse.py` (`gewichte_analyse.md`): 486.210 Wahlpunkt-Proben
  des 4-fachen v3-Logs, 15,1 Mio. Decoder-Schritte. Gewichte nur nach Kontext (Wahlpunkt, Option, voriges Event) – das Optimum je Schritt bleibt
  die wahre Verteilung. Faktor, um den die Effekt-Schritte stärker zählen als heute (K1 / K2 / K3 / K4):
  A H(nächstes | voriges) 1,04 / 1,55 / 0,95 / 0,12; B H(nächstes | Punkt, Option, voriges) 1,42 / 1,88 / 0,92 / 0,68 → Entropie hilft K1 nicht
  (die echten Zufallsschritte bekommen das Gewicht); C Σ I(nächstes; Fallmerkmal | Kontext) 19,7 / 11,4 / 0,60 / 1,69; **C50 = 0,5 + 0,5 · C
  10,4 / 6,2 / 0,80 / 1,35** (K1-Anteil am Event-Verlust 0,08 → 0,9 %, kein Schritt unter halbem Gewicht). Der K1-Kontext (annehmen nach
  W_Call after offers|ate_abort) ist der Kontext mit dem höchsten Gewicht; C ist generisch (alle Fallmerkmale), K3 hängt an der Dauer, nicht an
  Fallmerkmalen, und verliert etwas Gewicht (K3 ist schon gelernt).
- Schritt 2 Code (Sicherungen `hebel2_20261201/sicherung/*.vor_hebel2.bak`): psp_model `step_weights` (Pfad der Tabelle `gewichte_C50.csv`,
  `_step_weight_settings`), zwei_decoder `step_weight_grid` / `weighted_attenuated_ce` / `two_decoder_trainer(step_weights=)` (nur concept:name,
  Zeitverlust und Validierung ungewichtet; Loss Attenuation und Dropout unverändert), train_psp_real `--step-weights CSV` (nur mit --two-decoders).
  Prüfungen `hebel2_20261201/test_gewichte.py` 6/6 (w ≡ 1 bitgleich zum Original; Tabelle 408 Kontexte; Gewicht je Schritt nachgerechnet;
  Gradient skaliert; Trainerschritt nur Statik + Interaktion, ohne Gewichte bitgleich zum alten Trainer; CLI-Prüfung). Regression:
  test_zwei_decoder 24/24, test_interaktion 6/6, test_suffixverlust 8/8, test_meilensteine 6/6, test_statik_zwei 6/6, test_anschluesse 5/5.
  Rauchtest 500 Fälle, 1 Epoche (`rauchtest.log`): Tabelle geladen, nur Statik-Abbildung + Interaktion geändert; Modell wieder gelöscht.
- Lauf bereit, nicht gestartet: `data/bpic17_psp_v3_hebel2.sh` (Tag v3zsg) = Hebel-1-Rezept v3zsi2 + `--step-weights gewichte_C50.csv`, sonst
  gleich → v3zsg gegen v3zsi2 trennt die Wirkung der Gewichte. Je Epoche TF-Probe K1/K2 (`tf_sonde_sg_verlauf.md`), am Ende sonde_v3 und
  TF-Probe nachlegen K3/K4 (tf_sonde_nachlegen.py kann jetzt TF_SONDE_MODELLE). Wartet auf basis_x2 (fortschritt.fertig) und ≥ 30 GB frei.
  Prüfkriterium: K1 V(≥ 11k) deutlich unter 0,91 Richtung 0,60, K2–K4 und P(wahr) nicht schlechter.

## 2026-12-01 00:05: Basis auf dem doppelten v3-Log gestartet (simv3x2_s60_zaehler_zeit_tf1), neues Laden in Stücken mit allen Prefixen

- Nutzer: „über Nacht … das Basismodell auf dem vierfachen Eventlog trainieren“; 4-fach mit allen Prefixen ≈ 3,4 Mio. Proben × Fenster 226
  ≈ 40 GB Tensoren + Validierung, passt nicht unter 56 GB → Nutzer „dann mach halt doppelten“.
- Log: Läufe K0–K15 des 4-fachen Logs (`basis_x2_20261201/log_x2_basisvokabular.pkl`, 63.997 Fälle, 2,56 Mio. Events; 1-fach-Basis
  32.000 / 1,28 Mio.). Rezept wie die Basis simv3_s60_zaehler_zeit_tf1 (ZZ-TF1, point-weight 3, Katalog zuteilung_random), Warmstart aus
  ihr, 3 Epochen (≈ 2,6 h je Epoche), Ende ≈ 9–10 Uhr.
- Code (`basis_x2_20261201/anschluss.py`, Sicherungen in sicherung/): TRAIN load_share / `--load-share s` mit `--load-chunks N` ohne
  only_points – je Stück alle Wahlpunkt-Proben (im Training gleich point_weight-mal) und Anteil s der übrigen Prefixe, Zusammenfügen
  Tensor für Tensor (Spitze ≈ Datensatz + ein Tensor; vorher doppelt, und _weight_points legte noch eine Kopie an); `_point_hits` aus
  `_weight_points` herausgezogen. Prüfung (400 Fälle): _weight_points unverändert, Stücke mit s = 1 / Gewicht 3 identisch zu ohne Stücke
  bzw. _weight_points(…, 3), s = 0,25 hält alle Treffer – OK.
- Pipeline `data/bpic17_psp_v3_basis_x2.sh` (tmux psp_basis_x2, Protokoll `basis_x2_20261201/fortschritt.log`): Prüfung → Rauchtest →
  Training → TF-Probe alte vs. neue Basis (tf_sonde: K1 Prüfung auslassen nach annehmen ≥ 11k, K2 doppeltes A_Complete).

## 2026-11-30 23:55: Online konformanz_v3ztl – 75,1 %, signifikant besser als Regel und v3zdms; zweitbestes PSP nach sw0sv

- `kuenstliche_effekte_20261120/online_konformanz.md`, 12 Seeds × 200 Fälle, 300 Ziehungen. konformanz_v3ztl 75,1 % konform,
  Abweichungen 0,542 (Regel 72,0 % / 0,586, v3zdms 73,3 / 0,608, sw0sv 76,8 / 0,517, Wald rückwärts 76,4 / 0,536, Orakel kurzsichtig
  73,1). Gepaart konform: vs Regel +3,1 ± 0,9 pp, vs v3zdms +1,8 ± 0,7, vs Orakel +2,0 ± 0,9, vs sw0sv −1,7 ± 0,9 (n.s.), vs Wald −1,3 ± 0,9 (n.s.).
- Wahlen (`t_learner_v3_20261130/wahlen_v3ztl.md`, Anteil andere Option, Ziel konf): konzept ≥ 11k 30 % (Ziel ja; v3zdms 8, sw0sv 65),
  nachlegen ≥ 1,71 d 87 % (ja; v3zdms 66), leads ohne Effekt 24 % (nein; v3zdms 75), leads < 11k 78 % (nein; kurzsichtig richtig),
  nach V. sonst 14 % (Ziel ja; sw0sv 20). Wie Konformitäts-Ziel 0,617 (v3zdms 0,470, sw0sv 0,746, Regel 0,773).
- Zusammen mit dlz_v3ztl (21,05 d, kein Gewinn): T-Learner aus v3zdms (zwei Arm-Netze statt 8 Option-Netze) bringt bei Konformanz (Event-
  Seite) einen klaren Gewinn gegenüber dem Einzelnetz, bei der Durchlaufzeit (Zeitseite) nicht – passt zur Zeit-Sonde.

## 2026-11-30 23:45: hybrid_kum – stimmige Fallzeit beim Ziehen ändert nichts; (A) widerlegt, es ist (B)

- `zeit_sonde_20261130/zeit_sonde_hybrid_kum.md` (zeit_sonde_hybrid.py --kumuliert): wie hybrid, aber case_elapsed = Fallzeit am
  Options-Event + Summe der gezogenen Abstände. Ergebnis = hybrid: Steigung auf tf_mc 0,86 / 0,84 / 0,87 (hybrid 0,86 / 0,83 / 0,88),
  leads < 11k −0,50 / −1,08 / −0,24 (hybrid −0,83 / −1,13 / −0,37, tf −2,46 / −2,71 / −1,82), nach V. Car 2,36 / 1,53 / 1,59 (hybrid
  2,12 / 1,06 / 1,25). Die unabhängig gezogene Fallzeit in draw_cases ist nicht die Ursache – keine Änderung am Ziehen nötig.
- Also (B): unter TF liest das Netz die über mehrere Abstände verteilte Verkürzung aus den wahren vorigen Zeiten ab (Autokorrelation der
  Abstände); aus eigener Kraft trägt der Zeit-Decoder die Option × Teilgruppe nur bis zum Effekt-Spalt, nicht in die Folgeabstände.
  Der Schritt-Verlust unter TF belohnt das Ablesen; der Suffix-Verlust (_sequence_draws: frei gezogene Events und Zeiten, CRPS der Restzeit,
  Gradient über den Zeit-Decoder-Zustand) wäre der Verlust, der das Tragen verlangt – er steckt in v3zdms schon drin, reicht aber nicht.
- Hebel (brauchen OK): Zeit (kleiner, sauber messbar, Zeit-Anteil Mittel 0,4–0,5 d, leads < 11k 1,6 d): (T1) Suffix-Verlust an den
  Wahlpunkten höher gewichten, nur Zeit-Decoder, warm aus v3zdms; (T2) Scheduled Sampling der Zeit-Eingänge (eigene gezogene Zeiten statt
  wahrer mit Anteil p, neuer Code). Event-Pfad (größer, Mittel ≈ 1,0 d je Zelle, v. a. konzept < 11k): Teilgruppen-Flüsse im Event-Decoder,
  bisher nicht gelernt (TF-Proben K1–K4, Hebel 2 Entropie-Schrittgewichte offen).

## 2026-11-30 23:20: Hybrid-Probe v3 – Verlust überwiegend im Event-Pfad; Zeit-Exposure kostet die eingebaute Verkürzung (leads < 11k, nach V. Car)

- `zeit_sonde_20261130/zeit_sonde_hybrid.py/.md` (Nutzer „ja, mach die Hybrid-Probe“). Gleiche 3.000 Zustände; hybrid = wahre Events, aber
  eigene gezogene Zeiten (case_elapsed und event_elapsed je aus ihrem Kopf, wie draw_cases) zurück ins Netz, MC-Dropout, 4 Durchläufe. 25 min CPU.
- Gesamt: hybrid ≈ tf_mc (Steigung auf tf_mc 0,86 / 0,83 / 0,88, Korrelation 0,92–0,94; mittlere |Wirkung| 1,35 / 1,15 / 1,17 vs tf_mc
  1,48 / 1,25 / 1,20), frei weit darunter (Steigung 0,28 / 0,22 / 0,23). Zerlegung tf_mc → frei, Mittel über Zellen: Zeit-Anteil
  |tf − hybrid| 0,49 / 0,38 / 0,37 d (SE 0,2), Event-Anteil |hybrid − frei| 1,10 / 1,04 / 1,00 d (SE 1,0 je Zelle) – v3zdms / v3zts / v3ztl.
- Event-Pfad: konzept < 11k +2,65 / +2,04 / +1,72 (SE 0,9; Fluss-/Abweichungseffekt wird frei nicht gezogen), nachlegen 0,84–1,71 d
  −1,3 bis −1,9 (SE 1,05). Überlänge der freien Suffixe kommt vollständig aus dem Event-Pfad (Lage Regel-Option hybrid ≈ tf_mc, frei +1–2 d).
- Zeit-Exposure, deutlich in genau den Zellen mit eingebauter Verkürzung: leads < 11k −1,63 / −1,58 / −1,45 (SE 0,28) – tf −2,46, hybrid
  −0,83 ≈ frei −0,86, d. h. dort geht die ganze Wirkung schon mit wahren Events über die eigenen Zeiten verloren; nach V. Car −0,98 / −0,52 /
  −0,53 (SE 0,29). Effekt-Spalt selbst unverändert (hybrid = tf); verloren geht die Verkürzung der Folgeabstände.
- Zwei Erklärungen für den Zeit-Anteil: (A) Im freien Ziehen wird case_elapsed unabhängig aus dem eigenen Kopf gezogen und zurückgegeben,
  nicht als Summe der gezogenen Abstände – die Fallzeit im Netz weiß nichts von der gezogenen Verkürzung (im Training unter TF ist sie
  stimmig); (B) unter TF liest das Netz die Verkürzung aus den wahren Zeiten ab, aus eigener Kraft trägt es sie nicht über den Spalt hinaus.
  Trennbar mit Variante hybrid_kum (case_elapsed = Summe der gezogenen Abstände).

## 2026-11-30 21:35: Online dlz_v3ztl – 21,05 d, kein Gewinn (Regel 20,84, v3zdms 20,83; beide Unterschiede n.s.)

- `kuenstliche_effekte_20261120/online_konformanz.md`, 12 Seeds × 200 Fälle, 300 Ziehungen (18:45–21:26, langsamer durch parallele Zeit-Sonde).
  dlz_v3ztl Durchlaufzeit 21,05 d, Konformanz 57,0 %, Abweichungen 0,945. Gepaart (erste − zweite, negativ = erste kürzer):
  Regel − v3ztl −0,21 ± 0,36, dlz_v3zdms − v3ztl −0,22 ± 0,33, dlz_sw0sv − v3ztl −0,17 ± 0,47, orakel_dlz − v3ztl −1,78 ± 0,48, bank − v3ztl
  −0,60 ± 0,44. Die bessere Richtung im Prüfstand (Korrelation 0,68) reicht bei Wirkungen von 0,44 d nicht für bessere Entscheidungen.
- konformanz_v3ztl läuft seit 21:26 (≈ 00:00), danach Wahlen je Teilgruppe (`t_learner_v3_20261130/wahlen_v3ztl.md`).

## 2026-11-30 21:30: Zeit-Sonde v3 – Verzögerung am Effekt-Spalt sitzt richtig (auch frei gezogen), MC-Dropout unschuldig; verloren geht die Wirkung im späteren Verlauf

- Ordner `zeit_sonde_20261130/` (zeit_sonde_v3.py/.md, spalt_zusammenfassung.py/.md). 3.000 Zustände aus dem Prüfstand v3 (300 je Zelle,
  gleiche Auswahl), jeweils wahre gelöste Option mit wahrer Fortsetzung; v3zdms, v3zts, v3ztl je (a) Teacher Forcing mit MC-Dropout
  (4 Durchläufe), (b) Teacher Forcing ohne Dropout (Masken = 1), (c) frei gezogen (30 Ziehungen). Gemessen: Restzeit ab Options-Event und
  Effekt-Spalt = Abstand vor dem ersten W_* start/resume nach der Option (dort legt der Simulator die Verzögerung ab). Laufzeit 76 min (CPU).
- **MC-Dropout verkleinert nichts:** (a) und (b) gleich in allen Modellen und Zellen (Abweichung ≤ 0,1 d; Spalt-Steigung 0,91 vs 0,95).
- **Effekt-Spalt wird gelernt und überlebt das freie Ziehen:** Spalt-Wirkung |Fehler| TF 0,24–0,27 d, frei 0,21–0,23 d, Korrelation über
  Zellen 0,91–0,95, Steigung 0,88–0,95 (wahre mittlere |Spalt-Wirkung| 0,63). Z. B. leads < 11k wahr −1,87, v3zdms frei −1,66;
  nach V. Car −1,75, frei −1,33 / −1,48 / −1,68 (v3zdms / v3zts / v3ztl); nach V. sonst +0,22, frei +0,35. Teilgruppen-Trennung am Spalt
  bei nach V. gelernt (frei 1,7 d, wahr 2,0), bei leads nicht (beide Zellen ≈ −1,65, wahr −0,98 / −1,87), bei konzept nicht.
- **Restzeit-Wirkung frei zu klein:** Steigung frei 0,20 / 0,16 / 0,05, mittlere |Wirkung| 0,5–0,6 d (wahr hier 1,91, Prüfstand 2,14).
  Der größere Teil der wahren Restzeit-Wirkung liegt nicht im ersten Spalt, sondern danach (negative Verzögerungen auf Folgeabstände
  verteilt, Fluss-Effekte): leads < 11k Spalt frei −1,66, aber Restzeit nur −0,86 (Prüfstand wahr −3,08); nach V. Car Spalt −1,33, Restzeit
  +0,58 (wahr −2,78); konzept < 11k Spalt klein, Restzeit wahr +4,12, frei ≈ 0. Event-Seite (Prüfstand n_events): Durchschnittswirkung der
  Option getroffen, Teilgruppen-Unterschiede nicht (konzept < 11k wahr 0,3 mehr Events, Modelle 1,3–2,7; leads beide Zellen gleich).
- Vorbehalt: Restzeit-Wirkung unter TF ist kein sauberer Test – sie folgt der wahren Fortsetzung (Zustandsebene corr 0,62–0,68 mit der
  wahren Restzeit, SE 1,0 d je Zelle wie die Wahrheit hier 1,4–1,6), daher die hohen TF-Korrelationen (0,66–0,86) nur eingeschränkt
  aussagekräftig. Sauber sind der Dropout-Vergleich (gepaart) und der Spalt (SE 0,05–0,16).
- Lage: frei gezogene Restzeit unter der Regel-Option liegt 0,3–4 d über der Wahrheit und über TF (z. B. v3zdms konzept < 11k 21,5 / TF 18,3 /
  wahr 17,4) – das bekannte Überlängen der freien Suffixe.
- Folgerung: Hebel „Masken weg vom Statik-/Optionspfad“ entfällt. Die Zeitseite setzt die Verzögerung an der richtigen Stelle; verloren
  geht der spätere Verlauf im freien Lauf. Offen, ob Event-Pfad (Teilgruppen-Flüsse nicht gelernt, vgl. TF-Proben K1–K4) oder Zeit-Exposure
  (eigene gezogene Zeiten als Eingabe) – trennbar mit einer Hybrid-Probe (wahre Events, eigene gezogene Zeiten; gepaart zu TF, rauscharm).

## 2026-11-30 19:50: v3ztl Prüfstand + Suffixgüte – Richtung der Zeitwirkungen am besten, Größe am kleinsten; gültigste Suffixe bisher

- Training: Aktion 67.098 Proben, 3 Ep. (15:29–16:47), Validierung case_elapsed 1,440 → 1,399, event_elapsed 2,855 → 2,812, concept
  7,459 → 7,449; Referenz 248.464 Proben, 2 Ep. (–18:31), case_elapsed 1,785 → 1,864 (schlechter), event_elapsed 3,064 → 3,035, concept
  9,565 → 9,514. Gezogene Restzeit entlang echter Events +0,3 d (beide Arme). Encoder unverändert, je Arm 165 Tensoren geändert.
- Prüfstand v3 (`t_learner_v3_20261130/pruefstand_v3_mit_v3ztl.md`), Restzeit-Wirkung: |Fehler| alle Zellen 1,83 (= v3zdms 1,84; sw0sv
  1,72), Ziel-Zellen 2,67 (v3zdms 2,52, sw0sv 1,97); **Korrelation über Zellen 0,68** (v3zdms 0,48, sw0sv 0,43, bisher bestes),
  **Vorzeichen richtig 8/10** (v3zdms 5, sw0sv 7), aber mittlere |Wirkung| 0,44 d (wahr 2,14; v3zdms 0,75) – Richtung stimmt öfter, die
  Wirkungen sind noch kleiner. Lage Restzeit unter der Regel-Option |Fehler| 0,76 d (bestes; v3zdms 1,02).
  Je Zelle wahr / v3zdms / v3ztl: nach V. Car −2,78 / +0,35 / −0,26, leads < 11k −3,08 / −1,17 / −0,27, leads sonst +2,16 / −0,41 / +0,23,
  konzept < 11k +4,12 / 0,63 / 0,83, nachlegen ≥ 1,71 d −1,58 / +0,48 / −0,21, nachlegen ab 2. Besuch +1,10 / 1,27 / −0,46 (falsch).
  Teilgruppen-Trennung: leads 0,5 d (wahr 5,2), nach V. 1,9 d (wahr 5,5; v3zdms 1,6).
- Event-Seite: Ende A_Pending konzept ≥ 11k +0,16 (wahr 0,57; v3zdms 0,07, sw0sv 0,28); Events mehr konzept ≥ 11k 3,4 (wahr 4,2, v3zdms 1,4),
  aber konzept < 11k 2,7 (wahr 0,3).
- Suffixgüte v3 (`suffixguete_v3_20261130/v3ztl/`): DLS 0,387 (v3zdms 0,383), **Verstöße 0,36 / 0,06 je 100 Events** (v3zdms 0,41 / 0,09;
  bisher gültigstes Netz), Suffixlänge 34,8 (echt 32,7, v3zdms 33,1), gezogene Restzeit +1,12 d (v3zdms +0,63), CRPS 7,43 (= 7,45).
- Online dlz_v3ztl läuft seit 18:45, konformanz_v3ztl danach (≈ 23:30). Erwartung vorsichtig: Wirkungen 0,2–0,8 d liegen im Bereich des
  Ziehungsrauschens bei 300 Ziehungen (≈ 0,6 d), zwei Netze koppeln schwächer.

## 2026-11-30 15:30: T-Learner aus v3zdms (v3ztl) gestartet – zwei Arm-Netze über alle Wahlpunkte

- Nutzer: „Mach mal aus v3zdms einen T-Learner. Aber nicht pro Option“ → zwei Netze wie der T-Learner vom 17.11. (t_learner_policy.ARME:
  Aktion = A_Accepted an konzept und nach V., O_Create Offer, W_Handle leads|start; Referenz = W_Complete application start/resume,
  O_Sent, W_Handle leads|withdraw), nicht die 8 Netze je Punkt × Option wie sw0sv.
- Rezept je Arm: warm aus v3zdms, nur Proben am Options-Event des Arms (`--arm`), 4-facher v3-Log, `--two-decoders frozen` (Encoder fest;
  Event-Decoder über Event-Verlust mit Eingabe-Dropout 0,5 wie v3zd; Zeit-Decoder über Zeit-, Suffix- und Meilenstein-Verlust mit
  Zeit-Eingabe-Dropout 0,5 wie v3zdms; beide Stufen von v3zdms in einem Lauf, ohne Kalibrierung), LR 1e-4, Aktion 3 / Referenz 2 Epochen
  (Aktion ≈ 21 % der Wahlpunkt-Proben). Rauchtest (3k Fälle) ok: Encoder unverändert, Event- und Zeit-Decoder sowie embeddings_dec ändern sich.
- Hülle `models/psp_model_durchlaufzeit_t_learner_v3ztl_schlank_crn.pkl` (t_learner_policy.bauen, schlank, keyed_noise in beiden Netzen;
  `t_learner_v3_20261130/huelle_bauen.py`). Behoben: suffixguete_v3.py rief `model_for(punkt, option)` auch für T-Learner-Hüllen auf
  (dort `model_for(option)`).
- Pipeline `data/bpic17_psp_v3_t_learner.sh` (tmux psp_v3ztl, 15:29): Arme → Hülle → Prüfstand v3 (ohne Tor) → Suffixgüte v3 → online
  dlz_v3ztl, konformanz_v3ztl (Arme in online_konformanz.py, Sicherung in `t_learner_v3_20261130/sicherung/`) → Wahlen je Teilgruppe.
  Protokoll `t_learner_v3_20261130/fortschritt.log`. Erwartung: Training ≈ 2,5–3 h, Prüfstand ≈ 18:45, online fertig ≈ 23:30.

## 2026-11-30 14:50: v3zts (Statik im Zeit-Decoder) fällt durchs Tor – Wirkungen stehen klar im Trainings-Log, das Netz lernt sie nicht

- Training (2 Ep., 12:39–14:31): Validierung case_elapsed 1,715 → 1,633, event_elapsed 3,023 → 3,004, concept:name unverändert (9,12;
  Event-Seite eingefroren, Rest Dropout-Rauschen). Suffix-CRPS 7,40 d, gezogene Restzeit entlang echter Events 21,20 / echt 20,91 d.
  Prüfung: nur `time_decoder.*` neu (7) oder geändert (86); |Zeit-Statik| 0,41, |Interaktion aus| 0,85 (klein).
- **Tor nicht bestanden** (`zeit_statik_20261130/pruefstand_v3_mit_v3zts.md`): Restzeit-Wirkung |Fehler| in den Zielzellen 2,42 d
  (v3zdms 2,52; nötig ≤ 2,22), über alle 10 Zellen 1,83 = v3zdms 1,84. Kein Online-Test (fortschritt.fertig = tor).
  Je Zelle wahr / v3zdms / v3zts: nach V. Car/Ablösung −2,78 / +0,35 / −0,15 (Richtung um 0,5 d besser), leads < 11k −3,08 / −1,17 /
  −0,87 (schlechter), konzept < 11k +4,12 / +0,63 / +0,39, leads sonst +2,16 / −0,41 / −0,38, nach V. sonst +2,75 / 1,97 / 2,00,
  nachlegen ab 2. Besuch +1,10 / 1,27 / 0,29 (schlechter). Vorzeichen richtig 7/10 (v3zdms 5), Korrelation 0,53 (0,48), aber mittlere
  |Modellwirkung| 0,52 d statt 0,75 (wahr 2,14): die Statik trennt die Teilgruppen kaum (leads: 0,5 d Abstand statt 5,2 d).
- Lage: Restzeit-Lage unter der Regel-Option |Fehler| 1,28 d (v3zdms 1,02). Suffixgüte v3 (`suffixguete_v3_20261130/v3zts/`): DLS
  0,383 = v3zdms 0,382, Verstöße 0,42 / 0,09 = v3zdms, aber gezogene Restzeit **+1,81 d** zu lang (v3zdms +0,61) – frei gezogen
  verschiebt die Zeit-Statik die Restzeit um +1,2 d, entlang echter Events im Training nur +0,3 d.
- **Gegenprobe Trainings-Log** (`zeit_statik_20261130/gruppenmittel_restzeit.py/.md`, 13 s): einfache Gruppenmittel der Restzeit je Zelle ×
  Bank-Option im 4-fachen v3-Log (400.738 Entscheidungen, Tausende je Zelle und Option) treffen die Wahrheit in 8 von 10 Zellen:
  leads < 11k −3,01 (wahr −3,08), nach V. Car −2,65 (−2,78), leads sonst +2,63 (+2,16), konzept < 11k +3,82 (+4,12), nachlegen
  −1,22 / −1,62 / +2,26 (−1,35 / −1,58 / +1,81). Abweichend nur konzept ≥ 11k (−2,35 statt −0,65, Confounding der Bank) und nach V.
  sonst (+1,61 statt +2,75).
- Deutung: Wie bei Conformance (23.11.) liegt es nicht an den Daten – die Wirkung steht im Log als Gruppenunterschied von 3–5 d bei ±0,2 d
  SE. Es liegt am Lernen der Zeitseite: Statik und Option kommen jetzt in jeden Schritt des Zeit-Decoders, die neuen Gewichte bleiben
  aber klein und der Schrittverlust (Zeitabstand je Event, σ kann Fehler aufnehmen) zieht kaum an einer Verzögerung, die auf einem
  einzigen Wartespalt liegt. Ein Netz, das die Gruppenmittel nicht trifft, kann online nicht besser entscheiden als die Regel.
- Offen (braucht OK): Teacher-Forcing-Probe auf dem Effekt-Spalt (lernt der Zeit-Decoder die Verzögerung im Schritt, geht sie erst beim
  freien Ziehen verloren?), dann gezielter Hebel auf der Verlustseite.

## 2026-11-30 12:40: Statik im Zeit-Decoder (time_static) umgesetzt, geprüft, Lauf v3zts gestartet

Nutzer: „ja, mach das mit der Statik im Zeit-Decoder“. Ordner `zeit_statik_20261130/` (Sicherungen in `sicherung/`).
- Code: psp_model `time_static` (Statik-Abbildung vor dem Zeit-Decoder, _StaticProjection, mit 0 begonnen), `time_static_interaction` (Breite:
  [Fallmerkmale, letztes Prefix-Event = Option] → tanh → Zeit-Decoder), `time_static_learning_rate`; gehört zum Zeit-Decoder und lernt damit nur
  über den Zeitverlust; Warmstart / _load_net erkennen sie; Hooks nicht doppelt. CLI `--time-static`, `--time-static-interaction`,
  `--time-static-learning-rate`. Generisch (alle Fallmerkmale, letztes Event jedes Prefix).
- Prüfungen `test_zeit_statik.py/.log` 7 / 7 (u. a. Ausgänge 0 → bitgenau wie ohne; ≠ 0 → Event-Ausgaben unter TF und im ersten Ziehschritt
  bitgenau, Zeiten anders – ab dem zweiten Ziehschritt ändern sich auch Events, weil die gezogenen Zeiten zurückgehen; nur Zeitverlust erreicht
  die neuen Gewichte; Checkpoint / Speichern gleich; time_only ändert nur den Zeit-Decoder). Regression: zwei_decoder 24/24, statik_zwei 6/6,
  interaktion 6/6, suffixverlust 8/8, meilensteine 6/6, anschluesse 5/5, test_rollout GLEICH. Rauchtest (3.000 Fälle, 1 Epoche) ok: 12.400 neue
  Gewichte, Event-Seite und Encoder bitgenau wie v3zdms.
- Lauf v3zts (`data/bpic17_psp_v3_zeit_statik.sh`, tmux psp_v3zts, seit 12:39, Protokoll `zeit_statik_20261130/fortschritt.log`): warm aus v3zdms,
  time_only (nur Zeit-Decoder), Suffix- + Meilenstein-Verlust, Zeit-Eingabe-Dropout 0,5 (wie v3zdms Stufe 2), Zeit-Statik + Interaktion 64 (LR 1e-3,
  Rest 1e-4), Wahlpunkt-Proben des 4-fachen v3-Logs, 2 Epochen. Danach Prüfung + keyed-Kopie, Prüfstand v3, Suffixgüte, **Tor**: Restzeit-Wirkung an
  nach V. Car/Ablösung und leads < 11k im Mittel ≥ 0,3 d näher an der Wahrheit als v3zdms (v3zdms 2,52 d); nur dann online dlz_v3zts, danach
  konformanz_v3zts (Arme in online_konformanz.py), Wahlen je Teilgruppe.

## 2026-11-30 12:20: Prüfstand v3 – wahre Zeitwirkungen groß und je Teilgruppe gegenläufig; kein Netz trennt die Teilgruppen, v3zdms trifft nur die fallunabhängigen Wirkungen

Nutzer: „Durchlaufzeit: an der Zeitseite ansetzen. Vorher sollte ein Prüfstand in v3 messen, wie groß die Zeitwirkungen je Option wirklich
sind“. `pruefstand_v3_20261130/pruefstand_v3.py/.md` (+ csv, lauf.sh, tmux psp_pruefstand_v3, 11:43–12:19): Wahrheit 80 Läufe (16 Seeds × 5
Gruppen, 3.000 Ankünfte, Effekte v3, je Fall eine geloste Entscheidung, Bank sonst) = 94.960 Zustände; Zelle = Gruppe / Teilgruppe der
Effektregeln; Modelle je Zelle 300 Zustände × 2 Optionen × 50 Ziehungen.

| Restzeit-Wirkung andere − Regel (Tage) | wahr ± SE | v3zdms | sw0sv | simv3 Basis | v3zsw0 |
|---|---|---|---|---|---|
| konzept ≥ 11k (Ablauf-Effekt: Storno ↔ Annahme) | −0,65 ± 0,31 | +0,24 | −0,47 | +0,64 | +0,20 |
| konzept < 11k | +4,12 ± 0,31 | +0,63 | +0,21 | +0,53 | +0,80 |
| leads < 11k (Verzögerung withdraw +0,6 / start −2,4 d) | −3,08 ± 0,29 | −1,17 | +0,79 | −0,39 | −0,82 |
| leads ≥ 11k | +2,16 ± 0,28 | −0,41 | +1,12 | +0,15 | −0,14 |
| nach V. Car / Ablösung (Verzögerung annehmen +2,9 / weiter −1,1 d) | −2,78 ± 0,29 | +0,35 | **−2,72** | +1,14 | +0,13 |
| nach V. keine | +2,75 ± 0,30 | **+1,97** | +0,31 | +2,56 | +1,98 |
| nachlegen 1. < 0,84 d | +1,81 ± 0,25 | +0,37 | −0,00 | −0,14 | +0,32 |
| nachlegen 1. 0,84–1,71 d (Ablauf: weiteres → Annahme) | −1,35 ± 0,32 | +0,58 | −0,09 | +0,31 | +0,42 |
| nachlegen 1. ≥ 1,71 d | −1,58 ± 0,29 | +0,48 | +0,13 | +0,53 | +0,55 |
| nachlegen ab 2. | +1,10 ± 0,33 | +1,27 | +0,21 | −0,26 | +1,46 |

- Zusammenfassung (Mittel über 10 Zellen): |Wirkung| wahr 2,14, Modelle 0,60–0,75 d; |Fehler| v3zdms 1,84 / sw0sv 1,72 / Basis 2,08 / v3zsw0 1,82;
  Korrelation über Zellen 0,48 / 0,43 / 0,21 / 0,57; Vorzeichen (wahr |z| > 2) 5 / 7 / 4 / 5 von 10; Meilenstein-Wirkung |Fehler| 1,69 / 1,59 / 2,06 /
  1,69; Lage Ereigniszeiten unter Regel 1,37 / 1,54 / 1,69 / 1,55; Lage Restzeit ≈ 1 d bei allen.
- Endzustände (Ablauf-Effekte): konzept ≥ 11k andere → A_Pending +0,57 / A_Cancelled −0,55 (wahr); v3zdms +0,07 / −0,07, sw0sv +0,28 / −0,27,
  Basis 0. nachlegen ≥ 0,84 d weiteres → A_Pending +0,24–0,25 (wahr), v3zdms +0,04–0,05, sw0sv +0,13–0,14, aber sw0sv auch +0,13 bei < 0,84 d (wahr −0,03).
- Lage: A_Cancelled bei allen 4–8 d zu früh (Frist 30 d; v3zdms am nächsten), konzept A_Validating unter Regel 11–14 statt 8,4–10,5 d,
  Restzeit konzept < 11k 2–3,7 d zu lang (Betrag ändert die Lage nicht).
- Deutung: Die Zeitwirkungen in v3 sind groß und kippen an jedem Punkt mit der Teilgruppe das Vorzeichen; kein Netz trennt die Teilgruppen
  (Trennung konzept / leads / nach V. / nachlegen wahr 4,8 / 5,2 / 5,5 / 3,2 d, v3zdms 0,4 / 0,8 / 1,6 / −0,2). Zwei Ursachen getrennt:
  (1) Verzögerungs-Effekte abhängig von Fallmerkmalen (nach V. Ziel, leads Betrag): v3zdms trifft die fallunabhängige Wirkung (nach V. keine
  1,97 von 2,75; ab 2. Besuch), nicht die merkmalsabhängige – sein Zeit-Decoder hat keine Statik-Abbildung (zwei_decoder: Statik nur im
  Event-Decoder), sw0sv (Statik + Netz je Option + Suffix-Verlust) trifft nach V. Car genau, verliert dafür „keine“. (2) Ablauf-Effekte auf
  den Endzustand (konzept ≥ 11k, nachlegen ≥ 0,84 d) sind ein Problem der Event-Seite weit hinten im Suffix: v3zdms 10–20 % der Wahrheit,
  sw0sv ≈ 50 % ohne Teilgruppen-Trennung. (3) Abhängigkeit von der Falldauer (nachlegen) trifft kein Netz.
- Nächster Hebel (braucht OK): Statik (und Option) in den Zeit-Decoder, nur über den Zeitverlust trainiert (sw0-Prinzip auf der Zeitseite,
  allgemein), Erfolgsmaß dieser Prüfstand (nach V. Car, leads < 11k), dann online dlz.

## 2026-11-30 11:30: Suffixgüte und Gültigkeit in v3 gemessen – v3zdms und sw0sv gleiche DLS, v3zdms deutlich gültiger; Erweiterungen verschieben die Restzeit

Nutzer: „ja, miss DLS und Verstöße in v3“. `suffixguete_v3_20261130/suffixguete_v3.py/.md` (+ csv; tmux psp_suffix_v3, 11:13–11:27): erste Entscheidung je
Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, 400 Zustände je Punkt (1.600), 50 Ziehungen (option_suffixes wie online);
Suffix ab dem Options-Event gegen die echte Fortsetzung. Gültigkeit gegen Übergänge aus 80 % des 4-fachen v3-Logs (Fehlalarm 0 auf den übrigen 20 %
und auf den echten Fortsetzungen). Nur an Wahlpunkten → absolut nicht mit BPIC17 (zufällige Prefixe) vergleichbar.

| Netz | DLS | Verstöße zwischen / innerhalb je 100 Events | Suffixlänge (echt 32,7) | Restzeit-Fehler (Tage) | CRPS | MAE |
|---|---|---|---|---|---|---|
| simv3 (Basis ZZ-TF1) | 0,373 | 0,61 / 0,16 | 34,7 | +0,77 | 7,42 | 11,21 |
| **v3zdms** | 0,384 | **0,42 / 0,09** | **33,2** | +0,55 | 7,42 | 11,21 |
| v3zsw0 | 0,385 | 0,42 / 0,09 | 34,4 | +1,27 | 7,45 | 11,40 |
| v3zsi | 0,382 | 0,42 / 0,09 | 34,4 | +1,28 | 7,41 | 11,32 |
| v3zsi2 | 0,376 | 0,50 / 0,12 | 34,3 | +1,27 | 7,43 | 11,37 |
| sw0 (Option-Netze) | 0,373 | 0,67 / 0,17 | 34,8 | +0,44 | 7,44 | 11,18 |
| sw0sv (Option-Netze) | 0,384 | 0,62 / 0,16 | 35,1 | +0,45 | 7,46 | 11,23 |

- Gepaart (gleiche Zustände; Fall-IDs über Seeds zusammengefasst, n = 712): DLS v3zdms − sw0sv +0,001 ± 0,001 (gleich), v3zdms − Basis +0,012 ± 0,001,
  sw0sv − sw0 +0,010 ± 0,001 (Suffix-Verlust verbessert die Events der Option-Netze), v3zdms − v3zsi2 +0,008 ± 0,001; CRPS / MAE alle innerhalb des
  Rauschens, nur v3zsw0 / v3zsi2 MAE 0,13–0,17 ± 0,05 schlechter als v3zdms.
- Deutung: (1) **Bei gleicher Event-Güte (DLS) ist v3zdms gültiger als sw0sv** (Verstöße −1/3 zwischen, −1/2 innerhalb; Suffixlänge näher) – die
  zwei Decoder halten die Abläufe sauberer, Option-Netze sind auf Basis-Niveau. Mit den TF-Proben (Eintrag 11:05: K2 / K3 bei v3zdms besser, K4 bei
  sw0sv) lernt v3zdms die Effekte bei gleicher Suffixgüte mindestens so gut; sw0sv gewinnt online über das Ziehen getrennter Netze. (2) Die
  Erweiterungen v3zsw0 / v3zsi / v3zsi2 lassen DLS und Gültigkeit gleich (v3zsi2 schlechter), verschieben aber die gezogene Restzeit um +0,7 Tage
  (Fehler 0,55 → 1,27) – passt zur schlechteren Durchlaufzeit online (20,83 → 21,40 / 21,81). Ursache: geänderte Event-Ziehungen füttern den
  eingefrorenen Zeit-Decoder (Suffixe 1,2 Events länger). (3) Zeitgüte je Fall (CRPS, MAE) ist für alle gleich.
- Weiter offen für die volle Tabelle: Optionswirkung auf Zeiten / Meilensteine gegen die Wahrheit (Prüfstand in v3, braucht Wahrheitsläufe).

## 2026-11-30 11:05: v3 – Effekte je Netz aus den Teacher-Forcing-Proben zusammengefasst (nachgerechnet aus tf_sonde*.md, keine neue Messung)

- In v3 nie gemessen: DLS, Übergangsverstöße, Prüfstand (Restzeit-/Meilenstein-Wirkung, Lage der Zeiten) – Prüfstand und Suffixgüte liefen nur
  im BPIC17-Simulator. Vorhanden: TF-Proben K1–K4 (`zwei_decoder_20261126/tf_sonde.md`, `tf_sonde_sw0sv.md`, `tf_sonde_nachlegen.md`), online.
- Mittlerer Betragsfehler der Wahrscheinlichkeit an der Effektstelle gegen den Log (K2 6 Betragsklassen, K3 / K4 3 Dauerklassen), K1 als Abstand
  ≥ 11k − < 11k (wahr −0,37); v3zdms / v3zsw0 / v3zsi / sw0sv: K1 −0,02 / −0,03 / −0,03 / −0,04; **K2 0,048** / 0,064 / 0,052 / 0,081;
  **K3 0,057** / 0,068 / 0,074 / 0,089; K4 0,201 / 0,200 / 0,198 / **0,170**. P(wahres nächstes Event) konzept 0,817 / 0,820 / 0,818 / 0,816,
  nachlegen 0,875 / 0,881 / 0,878 / **0,906**.
- Deutung: Unter wahrer Vorgeschichte lernt v3zdms (ZDMS-Rezept, Einzelnetz) K2 und K3 am besten, sw0sv nur K4 etwas besser; die Erweiterungen
  v3zsw0 / v3zsi verschlechtern K2 / K3 leicht. Der Online-Vorsprung von sw0sv (76,8 gegen 73,3 %) kommt nicht aus besser gelernten Effekten.

## 2026-11-30 11:00: Einschätzung (Zusammenschau, keine neue Messung) – welches Netz ist das beste, welches lernt Effekte bei gleicher Suffixgüte

Nutzerfrage nach sw0sv-Schwächen: „Welches Netz ist das beste? Welches lernt die Effekte am besten bei gleicher Suffixgüte?“
- Gleiche Suffixgüte: alle TF1-Netze liegen bei DLS 0,41–0,43 und 0,3–0,7 Übergangsverstößen je 100 Events (ZZ-TF1 0,68 / 0,47, ED50 0,50 / 0,47,
  ZD50 0,34 / 0,30, ZDSV 0,36 / 0,29, ZDSVTD 0,41 / 0,32, ZDMS 0,39 / 0,30; OLSV ≈ 0,66 anders gemessen, Aufbau F online). ZD50 / ZDSV / ZDSVTD / ZDMS
  teilen den Event-Decoder (time_only) → sauberer Vergleich der Zeitseite.
- Prüfstand BPIC17 (Gruppenwirkungen gegen Simulator-Wahrheit): Restzeit-Wirkung |Fehler| OLSV 0,91 < ZDSV 1,13 ≈ ZDMS 1,15 ≈ ZD50 1,16 ≈ ZDSVTD 1,17
  < ZZ-TF1 1,30 < ED50 1,38; Meilensteine ZD50 0,84 = OLSV 0,84 ≈ ZDMS 0,85 < ZDSVTD 1,04; Lage der Ereigniszeiten ZDMS 1,32 (Rest 1,66–1,86).
  OLSVs Vorsprung sitzt an konzept / nachlegen 1. (Verschiebung je Netz = verdeckte Kalibrierung), dafür überschießt es an leads (2,28 statt 1,48) und
  ab dem 2. Besuch (2,20 statt 0,85). Fallgenau schlägt kein Modell das Gruppenmittel.
- v3 (fallabhängige Effekte): K1 lernt kein Netz; K2 unter TF trifft v3zdms besser als sw0sv; Suffixgüte von sw0sv in v3 nicht gemessen.
- Einschätzung: Nach dem Ziel „ein Modell“ ist ZDMS das beste Netz (beste Suffixgüte, beste Lage der Zeiten, Wirkungen wie die besten Einzelnetze,
  Meilensteine = OLSV, ohne Kalibrierung); Lücken nachlegen 1. (0,68 statt 1,78) und leads (0,88 statt 1,48); nicht online getestet (nächster Verwandter
  zdsvtd +2,31, Regel n.s.). Bestes Online-Ergebnis: sw0sv (Konformität v3), tlsvk / olsv (Durchlaufzeit BPIC17) – beide über Aufteilen / Kalibrierung.

## 2026-11-30 10:55: Teacher-Forcing-Probe nachlegen (K3 / K4) – K3 gelernt, K4 halb; Häufigkeit erklärt die Reihenfolge K1 < K4 < K2 ≈ K3

- Neues Skript `zwei_decoder_20261126/tf_sonde_nachlegen.py` (wie tf_sonde.py, erste Besuche angebot_nachlegen der Bank-Läufe v3, Gruppe nach
  dauer_tage aus effekte.csv, sw0sv mit Netz je Option), 2.330 Fälle (senden 1.075 / 637 / 417, weiteres 86 / 70 / 45 je < 0,84 / 0,84–1,71 /
  ≥ 1,71 d). Ergebnis `tf_sonde_nachlegen.md/.csv`.
- K3 (senden ≥ 1,71 d → W_Call after offers in 50 % ausgelassen): Übergang vom Vorgänger zu W_Call im Log 1,00 / 1,00 / **0,54** (angewandt 46,5 %);
  Netze an der Stelle des W_Call v3zdms 0,98 / 0,85 / **0,55**, v3zsw0 0,99 / 0,91 / 0,64, v3zsi 0,98 / 0,86 / 0,61, sw0sv 0,97 / 0,88 / 0,66;
  Kontrolle weiteres ≥ 1,71 d (kein Effekt, Log 1,00): 0,93–0,99 → **gelernt, optionsabhängig**, etwas Übertrag auf 0,84–1,71 d (0,85–0,91 statt
  1,00). Vorgänger in der ≥ 1,71-Gruppe meist W_Complete application|ate_abort (sonst …|complete): die Gruppe ist auch an einem Event erkennbar.
- K4 (weiteres < 0,84 d → O_Created in 60 % vertauscht): O_Created direkt nach der Option im Log **0,37** / 1,00 / 1,00; Netze v3zdms 0,73 / 0,83 /
  0,92, v3zsi 0,76 / 0,87 / 0,93, sw0sv 0,66 / 0,86 / 0,92 → **halb gelernt**: Richtung stimmt, aber gleitend über die Dauer (zu hoch darunter,
  zu niedrig darüber), wie K2 über den Betrag.
- Häufigkeit in denselben Bank-Läufen (Fälle mit angewandtem Effekt): K1 36, K4 54, K2 154, K3 194 → gelernt wird in der Reihenfolge der
  Häufigkeit (K1 nicht, K4 halb, K2 gleitend, K3 fast genau). Im Trainings-Log (4-fach) entsprechend etwa K1 1.800, K4 ≈ 2.700, K2 8.700,
  K3 ≈ 9.700 (hochgerechnet). Zweiter möglicher Faktor: bei K3 kennzeichnet ein Event (ate_abort) die Gruppe, bei K1 nur der Betrag – mit vier
  Effekten nicht zu trennen.
- sw0sv (Option-Netze) ist auch hier nicht besser als das Einzelnetz (K3 0,66 gegen 0,55, K4 0,66 gegen 0,73); P(wahr) sw0sv 0,906,
  Einzelnetze 0,875–0,881.

## 2026-11-30 10:25: Teacher-Forcing-Probe auf sw0sv (Option-Netze) – K1 auch dort nicht gelernt, K2 flacher als im Einzelnetz

- `tf_sonde.py` mit den beiden konzept-Netzen von sw0sv (`TF_SONDE_NAME=tf_sonde_sw0sv`, annehmen-Netz für annehmen-Fälle, vervollständigen-
  Netz für vervollständigen-Fälle, wie beim Ziehen der Hülle), dieselben 1.681 Fälle; zusammengeführt mit tf_sonde.csv in `tf_sonde_mit_sw0sv.csv`.
- K1 (P(W_Validate) an der ersten Prüfung nach annehmen; wahr ≈ 0,99 unter / 0,60 ab 11k): sw0sv 0,95 / 0,92 / 0,90 | 0,93 / 0,89 / 0,83 –
  etwas steiler über den Betrag als die Einzelnetze (v3zdms 0,97 … 0,93, v3zsi 0,98 … 0,91), Abstand ab − unter 11k −0,04 (Einzelnetze −0,03,
  wahr −0,37) → **auch die Option-Netze lernen das Auslassen nicht**. Vorbehalt: ab 11k nur 67 Fälle mit Prüfung (11–15k nur 5).
- K2 (P(zweites A_Complete) nach vervollständigen; Log 0,25 / 0,28 / 0,34 | 0): sw0sv 0,23 / 0,19 / 0,16 | 0,09 / 0,07 / 0,04 – gleitend und
  schwächer getrennt als im Einzelnetz v3zdms (0,25 / 0,29 / 0,23 | 0,11 / 0,05 / 0,01). Kontrolle A nach annehmen (wahr 0): sw0sv 0,001,
  Einzelnetze 0,01–0,02 bei kleinen Beträgen (etwas Übertrag des Doppelns auf die falsche Option). P(wahr) 0,816 (Einzelnetze 0,817–0,820).
- Deutung: Unter wahrer Vorgeschichte ist sw0sv bei K1 / K2 nicht besser als das Einzelnetz. Sein Vorsprung an konzept ≥ 11k (65 % gegen 16 %
  andere) entsteht beim freien Ziehen: dort steigen beim annehmen-Netz die fehlenden Prüfungen mit dem Betrag (0,31 → 0,40), beim Einzelnetz
  flach (0,20–0,28), und die Abweichungsdifferenz kreuzt zufällig nahe 11k (Eintrag 29.11.). Der Unterschied kommt also aus dem Ziehen getrennter
  Netze (je eigenes Niveau), nicht aus besser gelerntem Effekt.
- Korrektur zur Unterhaltung: v3 hat vier eingebaute Conformance-Effekte (K1/K2 an konzept, K3 Auslassen W_Call after offers bei nachlegen
  ≥ 1,71 d nach senden, K4 Vertauschen O_Created bei nachlegen < 0,84 d nach weiterem Angebot) und Zeit-/Ablauf-Effekte an allen vier Punkten
  (`process-simulation-engine/kuenstliche_effekte/effekte_v3.yaml`); geprobt sind bisher nur K1 / K2.

## 2026-11-30 09:20: Hebel 1 (v3zsi2) gescheitert – auch 10 Epochen mit 10-facher Lernrate lernen das Auslassen der Prüfung nicht

- Lauf fertig 01:50 (`zwei_decoder_20261126/v3/fortschritt_si2.log`). Warmstart geprüft (Validierung concept vor Epoche 1 9,4209, v3zsi 9,4238).
  Validierung concept je Epoche 9,40 / 9,45 / 9,38 / 9,46 / 9,52 / 9,53 / 9,50 / 9,59 / 9,53 / 9,28 (unruhig, kein Trend). Gegenüber v3zsi nur
  Statik-Abbildung und Interaktion geändert; |interaction_out| 0,017 → 0,087 (die Interaktion wird also genutzt).
- Teacher-Forcing-Probe je Epoche (`tf_sonde_si2_verlauf.md`): V annehmen ≥ 11k 0,85–0,97 in allen 10 Epochen (v3zsi 0,91–0,96, richtig 0,60).
  Die Werte schwanken von Epoche zu Epoche um ±0,05, aber in allen Betragsklassen gemeinsam; der Abstand V(≥ 11k) − V(< 11k) bleibt bei
  −0,05 … 0,00 (v3zsi −0,03, v3zdms −0,03, Wahrheit −0,37), ohne Trend. A (Doppeln) schwankt um das Niveau von v3zsi (Ep. 10: 0,26 / 0,32 / 0,24
  < 11k, Log 0,25 / 0,28 / 0,34), P(wahr) 0,815–0,820 unverändert.
- Gezogene Probe (`sonde_v3_zsi2.md`, v3zsi2 gegen v3zsi): Prüfung fehlt nach annehmen 0,26–0,31 in allen Klassen (Wahrheit 0,25–0,30 / 0,67–0,70),
  Abweichungen andere − Regel bei ≥ 11k weiter positiv (+0,10 … +0,29; richtig negativ); Doppeln gezogen etwas höher (0,13–0,28 < 11k, v3zsi
  0,11–0,22, Wahrheit ≈ 0,3); Abweichungen je Fall insgesamt etwas höher (leads 1,06–1,47 gegen 0,95–1,37).
- Deutung: nicht „lernbar, nur zu langsam“. Mehr Lernrate bewegt die Wahrscheinlichkeit an der Stelle sichtbar, aber nur gemeinsam für alle
  Fälle; der fallabhängige Teil (≈ 1.800 Übergänge unter ≈ 19 Mio. Schritten) bekommt im Schritt-Mittel des Event-Verlusts zu wenig Gewicht.
  Nächster Hebel ist die Gewichtung (Hebel 2) oder der Ausgleich der Proben (Hebel 3), beides braucht OK.
- Zu Hebel 2 wichtig: Gewichte, die nur vom Kontext abhängen (z. B. bedingte Entropie des nächsten Events gegeben das vorige Token im
  Trainings-Log), lassen das Optimum jedes Schritts bei der wahren Verteilung (gewichtete Summe echter Bewertungsregeln). Focal Loss hängt von
  der vorhergesagten Wahrscheinlichkeit des wahren Events ab, ist keine echte Bewertungsregel und verzerrt die Wahrscheinlichkeiten – passt
  nicht zum Ziel „richtige Events an den richtigen Positionen“. Daher Entropie-Gewichte vor Focal Loss.

## 2026-11-29 23:25: Online v3zsi (Interaktion Statik × Option, 2 Epochen) – kein Gewinn bei Konformität, Durchlaufzeit schlechter

- Simulator v3, Aufbau F, 12 × 200 (`kuenstliche_effekte_20261120/online_konformanz.md`, Wahlen `zwei_decoder_20261126/wahlen_v3.md`, Sicherung der
  alten Fassung in `sicherung/wahlen_v3.*.vor_v3zsi.bak`):
  - konformanz_v3zsi 73,3 % / 0,576 Abweichungen; gegen v3zsw0 +0,1 ± 0,8 pp (n.s.), v3zdms ±0,0 ± 1,0, Regel +1,3 ± 1,3 (n.s.); sw0sv 3,5 ± 0,9 pp
    und cf_rueckwaerts 3,1 ± 1,0 pp besser.
  - dlz_v3zsi 21,81 d; v3zsw0 0,41 ± 0,24 d kürzer, v3zdms 0,97 ± 0,35, Regel 0,97 ± 0,32 (signifikant), orakel_dlz 2,53 ± 0,31.
- Wahlen je Teilgruppe (Anteil andere Option): annehmen_bei_konzept ≥ 11k 15,9 % (v3zsw0 17,3 %, Ziel 80 %) – der Hauptpunkt bewegt sich nicht,
  passt zur Teacher-Forcing-Probe (Auslassen nicht gelernt). Etwas mehr bei nachlegen ≥ 1,71 d (74 % gegen 64 %, orakel 81 %). Im Durchlaufzeit-Arm
  mehr Abweichungen ohne Grund: nachlegen < 0,84 d 62 % andere (Wahrheit Regel; v3zsw0 33 %), annehmen < 11k 17 % (8 %), handle_leads betrag < 11k
  39 % (69 %). Anteil Wahlen wie Ziel: konformanz 52,8 % wie Konf.-Ziel (v3zsw0 51,1, Regel 77,3), dlz 59,4 % wie DLZ-Ziel (56,9, Regel 76,3).
- Deutung: Die Interaktion ändert an den Konformitäts-Wahlen fast nichts (der Fehler liegt im Training, nicht im Ziehen); auf der Durchlaufzeit macht
  sie die Optionsunterschiede unruhiger (mehr Wechsel ohne Wahrheit), vermutlich weil der Zeitdecoder die geänderten Eventfolgen nicht mitträgt
  (Zeitseite unberührt). Kein Grund für weitere Online-Läufe mit diesem Rezept; Hebel 1 (v3zsi2) prüft nur noch, ob V mit mehr Training fällt.

## 2026-11-29 21:05: Hebel 1 gestartet – Interaktion 10 Epochen mit LR 1e-2 (v3zsi2), Teacher-Forcing-Probe je Epoche

- Nutzer „ja“ (21:00) zu Hebel 1. Lauf `data/bpic17_psp_v3_si2.sh` (tmux psp_v3zsi2, seit 21:04; wartet auf ≥ 30 GB frei, also bis online v3zsi fertig
  ist): wie v3zsi, aber warm aus v3zsi (Interaktion mitgeladen, strict), Lernrate der Interaktion 1e-2 statt 1e-3 (`--learning-rate`; in static_map lernen
  nur Statik-Abbildung und Interaktion), 10 statt 2 Epochen; Statik-Abbildung weiter 1e-2. Laden ≈ 60 min, Epoche ≈ 8 min.
- Je Epoche: last.pt nach `zwei_decoder_20261126/v3/si2_epochen/epK` (Nummer = Zahl der „saving model“ im Log), `tf_sonde.py` darauf
  (`tf_sonde_si2_epK.md/.csv`), Verlauf `tf_sonde_si2_verlauf.md` (`tf_sonde_verlauf.py`; Bezug v3zdms / v3zsw0 / v3zsi und Log). tf_sonde lädt jetzt
  auch Checkpoint-Ordner (PSPModel.load_checkpoint); geprüft: Checkpoint von v3zsi und Modelldatei geben bitgleiche Werte.
- Danach: Prüfung des Warmstarts (Validierung concept vor Epoche 1 ≈ 9,42), keyed-Kopie (gegenüber v3zsi nur Statik-Abbildung + Interaktion geändert,
  nichts neu), Probe sonde_v3 (v3zsi2 gegen v3zsi). **Kein Online-Lauf** (braucht OK). Protokoll `v3/fortschritt_si2.log`.
- Prüfkriterium: V (P(W_Validate) an der Prüfstelle, annehmen ≥ 11k) fällt deutlich unter 0,91 Richtung 0,60, ohne dass V < 11k, A (Doppeln) und
  P(wahr) (0,82) schlechter werden. Bleibt V nach 10 Epochen bei ≈ 0,9: Hebel 2 (Gewichtung der Schritte).

## 2026-11-29 19:45: Teacher-Forcing-Probe – das Auslassen der Prüfung lernt keines der Netze, auch nicht unter wahrer Vorgeschichte

- `zwei_decoder_20261126/tf_sonde.py` (neu, ohne Training): 1.681 erste konzept-Besuche der Bank-Läufe v3 (nicht im Training); Prefix bis zur Option
  kodiert, dann der wahre Rest Schritt für Schritt mit wahren Zeiten zurück ins Netz (inference wie draw_cases), Mittel der Softmax über 8
  Dropout-Masken (das MC-Dropout wirkt auch im eval-Modus, so zieht auch draw_cases). Plausibilität: P(wahres nächstes Event) 0,82 bei allen drei.
  Ergebnis `tf_sonde.md` / `.csv`.
- **V – P(W_Validate) an der Stelle der ersten Prüfung im Log** (Fälle mit Prüfung; dort steht im Trainings-Log nach annehmen ≥ 11k in 39 % sofort
  A_Validating statt W_Validate, sonst in 99,5 % W_Validate): annehmen < 11k / ≥ 11k – v3zsi 0,98 / 0,96 / 0,94 | 0,96 / 0,93 / 0,91; v3zsw0 0,96 … 0,89;
  v3zdms 0,97 … 0,93. Richtig wäre ≈ 0,60 bei ≥ 11k. vervollständigen ≥ 11k (ohne Effekt) 0,96–0,97. → **nicht gelernt**, nur ein Hauch in der
  richtigen Richtung (≥ 25k −0,05 gegen vervollständigen). Es liegt also am Training, nicht am Ziehen.
- **A – P(zweites A_Complete) direkt nach dem ersten** (vervollständigen; Log 0,25 / 0,28 / 0,34 bei < 11k, 0 darüber): v3zdms 0,25 / 0,29 / 0,23 →
  0,11 / 0,05 / 0,01; v3zsw0 0,20 / 0,20 / 0,13 → 0,04 / 0,01 / 0,00; v3zsi 0,24 / 0,27 / 0,19 → 0,10 / 0,04 / 0,01. → **gelernt** (schon im Basisnetz
  v3zdms), gleitend statt Stufe. Gezogen (sonde_v3_zsi) nur 0,11–0,22: ein Teil geht beim freien Ziehen verloren.
- Trainings-Log (`sim_basis_20261123/log_x4_basisvokabular.pkl`, 128k Fälle, 91.700 konzept-Entscheidungen): annehmen < 11k 18.134 (Prüfung fehlt
  0,28), annehmen ≥ 11k 13.116 (0,68), vervollständigen < 11k 29.125 (A_Complete doppelt 0,30), ≥ 11k 31.325. Nach dem ersten
  W_Call after offers|ate_abort folgt bei annehmen ≥ 11k (4.598 Fälle) in 39,3 % A_Validating, in allen anderen Gruppen 99,4–99,7 % W_Validate.
  Der Effekt steckt also sauber im Log, als **≈ 1.800 Übergänge unter ≈ 19 Mio. Decoder-Schritten** (doppeltes A_Complete ≈ 8.700).
- Deutung: Das Signal ist ein einzelner Schritt etwa 11 Schritte nach der Option, ein Bruchteil von 0,01 % des Event-Verlusts. Im Schritt-Mittel
  geht es unter (vgl. Diagnose 11:10: Fokus-Token ≈ 1 % des Verlusts). Die Interaktion (Zugriff auf Option × Betrag in jedem Schritt) beseitigt nur
  die Frage des Zugriffs, nicht die des schwachen Gradienten; nach 2 Epochen |interaction_out| 0,017. Das doppelte A_Complete hat ≈ 5-mal mehr
  Ereignisse und wurde im vollen Training von v3zd (alle Prefixe, 4 Epochen) gelernt.
- Nebenbefund: static_map mit LR 1e-2 (v3zsw0) senkt das gelernte Doppeln (0,25–0,29 → 0,20; die Stufe wird schärfer, das Niveau zu tief) – der
  Anstieg der Validierung ist also nicht nur der Unterschied der Verlustformen (17:25 zu stark formuliert).
- Generische Hebel (keine Auswahl nach Datensatz): (1) dieselbe Interaktion länger / mit höherer LR trainieren und mit tf_sonde prüfen, ob V Richtung 0,6
  fällt (klärt „lernbar, nur zu langsam“); (2) Gewichtung der Decoder-Schritte nach Informationsgehalt, z. B. Schritte mit fast sicherem Übergang
  (Entropie des nächsten Events gegeben das vorige Token im Trainings-Log ≈ 0) fast ohne Gewicht, oder Focal Loss; (3) Proben je Wahlpunkt nach
  Option ausgleichen (annehmen 34 % der konzept-Proben). Neue Trainings brauchen OK.

## 2026-11-29 18:50: v3zsi trainiert und geprobt – die Interaktion bringt das Auslassen der Prüfung nicht

- Training 17:23–18:40 (`data/PSP_simv3_zaehler_zeit_tf1_v3zsi.log`, 315.562 Wahlpunkt-Proben): Validierung concept vor / ep1 / ep2 **9,12 / 9,48 /
  9,42** (v3zsw0 9,12 / 9,54 / 9,45; Standard-CE, siehe 17:25), Zeitverluste unverändert. Keyed-Kopie geprüft: von v3zdms nur die Statik-Abbildung
  geändert, neu die 4 Interaktions-Tensoren; mittlerer Betrag interaction_out 0,017 (Start 0).
- Probe (`zwei_decoder_20261126/sonde_v3_zsi.md`, v3zsi gegen v3zsw0, gleiche Zustände, 30 Ziehungen):
  - konzept, W_Validate fehlt nach annehmen: v3zsi 0,23 / 0,29 / 0,28 (< 11k) und 0,27 / 0,29 / 0,30 (≥ 11k) → **keine Stufe** (wahr 0,25–0,30 → 0,67–0,70;
    v3zsw0 gleich flach).
  - A_Complete doppelt nach vervollständigen: v3zsi 0,11 / 0,22 / 0,15 → 0,10 / 0,04 / 0,01 (v3zsw0 0,08 / 0,15 / 0,09 → 0,06 / 0,02 / 0,01; wahr 0,27–0,31 → 0)
    → unten etwas näher an der Wahrheit, weiter gleitend statt Stufe.
  - Abweichungen andere − Regel: +0,31 / +0,31 / +0,27 / +0,21 / +0,07 / +0,15 → **kreuzt nicht** (v3zsw0 in diesem Lauf +0,46 … +0,18).
  - leads andere − Regel: −0,17 / −0,25 / −0,17 / −0,13 / −0,02 / +0,07 (v3zsw0 −0,12 … −0,03).
- Rauschen der Probe: dasselbe Modell v3zsw0 gibt hier andere Werte als in sonde_v3_zsw0 (12:22; andere Saat je Modellnummer), z. B. leads 11–15k
  +0,01 → −0,12, konzept 15–25k +0,20 → +0,10. Unterschiede um 0,1 in den Abweichungsspalten sind also Rauschen; die „Stufe bei 11k“ bei leads (12:50)
  war wohl zum Teil Zufall. Stabil sind die Raten validate_fehlt und a_complete_doppelt.
- Prüfkriterium der Probe (17:25) **nicht erfüllt**. Online konformanz_v3zsi + dlz_v3zsi läuft seit 18:45 (≈ 23:30). Nächster Schritt ohne Training:
  Teacher-Forcing-Probe `zwei_decoder_20261126/tf_sonde.py` – gibt das Netz unter wahrer Vorgeschichte an der Stelle der Prüfung bei annehmen ≥ 11k
  weniger Wahrscheinlichkeit für W_Validate? (gelernt, aber nicht gezogen) oder nicht (nicht gelernt).

## 2026-11-29 17:25: static_interaction (Option × Fallmerkmale in jedem Decoder-Schritt) umgesetzt, geprüft, Lauf v3zsi gestartet

- Nutzer „ja“ (17:00) zu „Option in jedem Decoder-Schritt“. Umsetzung (psp_model `static_interaction`, `_StaticProjection.add_interaction`,
  Hook `_keep_last_event`, `_attach_interaction`; `_load_net` und Warmstart bauen sie aus dem Checkpoint wieder auf; static_map trainiert sie mit;
  train_psp_real `--static-interaction BREITE`): zusätzlich zur linearen Statik-Abbildung geht tanh(Linear([kodierte Fallmerkmale, Einbettung (16)
  des letzten Prefix-Events])) → Linear (Ausgang mit 0) in jeden Schritt des Event-Decoders. An Wahlpunkten ist das letzte Prefix-Event die Option
  (option_as encoder), sonst das letzte Event – generisch, alle Fallmerkmale. Zeit-Decoder unverändert. Breite 64 → 10.992 Gewichte.
- Prüfungen `zwei_decoder_20261126/test_interaktion.py` 6/6 (Ausgang 0 bitgenau; Prefixe rechtsbündig; Wirkung des Events hängt von der Statik ab;
  Gradient nur aus dem Event-Verlust; Checkpoint und PSPModel speichern / laden; beim Ziehen sieht die Interaktion die Optionen; static_map ändert nur
  Statik + Interaktion). Regression: test_zwei_decoder 24/24, test_suffixverlust 8/8, test_meilensteine 6/6, test_statik_zwei 6/6,
  test_anschluesse 5/5, test_rollout vergleich GLEICH. Sicherungen `sicherung/*.vor_interaktion.bak`, `online_konformanz.py.vor_v3zsi.bak`.
- Rauchtests (3.000 Fälle, 1 Epoche): Validierung concept 9,15 → 9,35 (Statik-LR 1e-2) bzw. 9,46 (1e-3) – der Anstieg kommt also nicht von der
  Lernrate. Die ausgegebene Validierung je Aufgabe ist die Standard-Kreuzentropie auf den mittleren Logits im eval-Modus, trainiert wird die
  abgeschwächte mit verrauschten Logits (vgl. 26.11. 10:10 „Mittel vom Log statt Log vom Mittel“) – die beiden Größen laufen auseinander; der
  Anstieg bei v3zsw0 ist daher kein Beleg für ein Problem der Lernrate.
- Lauf v3zsi (`data/bpic17_psp_v3_si.sh`, tmux psp_v3zsi, seit 17:23): wie v3zsw0 (warm aus v3zdms, static_map, Statik-LR 1e-2, Wahlpunkt-Proben
  des 4-fachen v3-Logs, 2 Epochen) + `--static-interaction 64` (LR 1e-3) – einziger Unterschied zu v3zsw0. Danach keyed-Kopie mit Prüfung, Probe
  `sonde_v3_zsi.md` (v3zsi gegen v3zsw0), online konformanz_v3zsi + dlz_v3zsi (12 Seeds × 200, 300 Ziehungen). Protokoll
  `zwei_decoder_20261126/v3/fortschritt_si.log`. Erwartet: Training ≈ 18:45, Probe ≈ 18:55, online ≈ 23:30.
- Prüfkriterium: Probe – W_Validate fehlt nach annehmen ≥ 11k deutlich über < 11k (wahr 0,25–0,30 → 0,67–0,70), Abweichungsdifferenz konzept
  kreuzt bei 11k; online – Konformität über v3zsw0 (73,4 %), Richtung sw0sv (76,8 %), Durchlaufzeit nicht schlechter als v3zsw0.

## 2026-11-29 16:45: v3zsw0 online Konformität – 73,4 % = v3zdms; sw0-Rezept im einzelnen Netz bringt online nichts

- konformanz_v3zsw0 (12 Seeds × 200, 300 Ziehungen, keyed_noise, first_only; `kuenstliche_effekte_20261120/online_konformanz/`): konform **73,4 %**,
  0,598 Abweichungen je Fall. Gepaart (v3zsw0 minus …, konform): Regel +1,4 ± 1,2 pp, Orakel (kurzsichtig) +0,3 ± 1,0, v3zdms **+0,1 ± 1,0**, sw0
  −2,5 ± 1,1, **sw0sv −3,4 ± 0,9**, cf_rueckwaerts −3,0 ± 1,3, Bank +8,0 ± 1,2. Abweichungen: sw0sv 0,081 ± 0,032 besser.
- Wahlen je Teilgruppe (`zwei_decoder_20261126/wahlen_v3.md`, Vorgänger in `sicherung/wahlen_v3.*.v3zdms.bak`), Anteil „andere Option“ v3zsw0 / v3zdms /
  Orakel / sw0sv: konzept ≥ 11k **0,17** / 0,08 / 0,81 / 0,65; konzept < 11k 0,00 / 0,00 / 0 / 0,10; leads < 11k 0,97 / 0,99 / 1,00 / 0,46; leads ≥ 11k
  **0,59** / 0,75 / 0 / 0,03; nachlegen 0,84–1,71 d 0,64 / 0,66 / 0,81 / 0,55. Wie das Konformitäts-Ziel 0,511 (v3zdms 0,470, sw0sv 0,746, Regel 0,773).
- Deutung: die Probe hat sich bestätigt – leads ≥ 11k ist jetzt gleichgültig, die Wahl dort Zufall (59 % statt 75 % andere), konzept ≥ 11k nur 8 → 17 %.
  Beides bewegt die Konformität nicht messbar. Der entscheidende Fehler bleibt: das einzelne Netz zieht das Auslassen der Prüfung nach annehmen ≥ 11k
  nicht, also gibt es an konzept keinen Grund, von der Regel abzuweichen. Die Statik-Abbildung (linear, 1.408 Gewichte, nur Eingang des Event-Decoders)
  reicht dafür im gemeinsamen Netz nicht. Auch sw0sv zieht das Auslassen nur schwach (+5–9 pp statt +40), dort kreuzt aber die Differenz der Abweichungen
  bei 11k; warum, ist nicht gemessen (Vermutung: je Option ein eigenes Netz, die Statik wirkt nicht gemeinsam mit dem Options-Token).
- **dlz_v3zsw0** (fertig 16:49, gleiche Datei, Policy nach Durchlaufzeit): **21,40 d** – schlechter als Regel (+0,56 ± 0,25 d), v3zdms 20,83
  (+0,56 ± 0,37 n.s.), Bank 20,45 (+0,95 ± 0,31), DLZ-Orakel 19,27 (+2,13 ± 0,34). Konformität dieses Arms 57,2 % (Konformitäts-Arm +16,1 ± 1,2 pp).
  Wahlen wie v3zdms (wie DLZ-Ziel 0,569 / 0,555): nachlegen 0,84–1,71 d nur 34 % andere (Orakel 99 %), ≥ 1,71 d 14 % (95 %), < 0,84 d 33 % (0 %);
  nach V. Car / Übernahme 49 % (100 %); leads < 11k 69 % andere (DLZ-Orakel 0 %). Die Zeit-Seite wurde in v3zsw0 nicht trainiert (eingefroren), die
  Zeiteffekte stammen weiter aus v3zdms; die Verschlechterung kommt aus geänderten Event-Ziehungen, die den Zeit-Decoder füttern (wie olsw0 in BPIC17:
  Statik im Decoder schadet der Durchlaufzeit, Regel 0,55 d vorn).
- **Fazit v3zsw0:** das sw0-Rezept im einzelnen Netz hilft keinem der beiden Ziele (Konformität = v3zdms, Durchlaufzeit schlechter). Ein Netz für beide
  Ziele bleibt in v3 bei Regel-Niveau; der Abstand zu sw0sv (Option-Netze) ist bei Konformität signifikant (−3,4 pp), bei Durchlaufzeit nicht.

## 2026-11-29 12:50: v3zsw0 (sw0-Rezept im einzelnen Netz) trainiert und geprobt – leads jetzt mit Stufe bei 11k, konzept nur teilweise

- Training 10:56–12:13 (`data/PSP_simv3_zaehler_zeit_tf1_v3zsw0.log`): 83.192 Trainingsfälle des 4-fachen v3-Logs, 315.562 Wahlpunkt-Proben, nur die
  1.408 Gewichte der Statik-Abbildung. Validierung (72.922 Wahlpunkt-Proben) vor / ep1 / ep2: concept **9,12 / 9,54 / 9,45** (schlechter; eingefrorene
  Zeitverluste 1,715 / 1,718 / 1,721 → kein Rauschen). Vermutung: LR 1e-2 bei ≈ 2.500 Schritten zu hoch für eine Abbildung, die in jedem Schritt wirkt
  (sw0: Validierung ebenfalls +0,2 bis +1,1, online trotzdem bestes PSP). Online konformanz_v3zsw0 + dlz_v3zsw0 seit 12:13.
- Probe (`sonde_v3_zsw0.md`, gleiche Zustände und Einstellungen wie sonde_v3): konzept – W_Validate fehlt nach annehmen 0,23 / 0,30 / 0,28 (< 11k) und
  0,30 / 0,30 / 0,28 (≥ 11k) → weiter keine Stufe (wahr 0,25–0,30 → 0,67–0,70); A_Complete doppelt nach vervollständigen 0,08 / 0,15 / 0,10 → 0,06 / 0,02 /
  0,01 (oben jetzt fast 0, unten zu niedrig; wahr 0,27–0,31 → 0); Abweichungen andere − Regel +0,43 / +0,30 / +0,26 / +0,23 / +0,20 / +0,13 → fällt mit dem
  Betrag, kreuzt aber nicht (v3zdms +0,72 … +0,25, sw0sv +0,37 … −0,20). **leads** – andere − Regel −0,27 / −0,23 / −0,21 (< 11k) und +0,01 / −0,02 / +0,05
  (≥ 11k) → **Stufe bei 11k** (v3zdms gleitend bis ≥ 25k): < 11k wie das kurzsichtige Orakel, ≥ 11k gleichgültig.
- Deutung (vorläufig): Fokus auf Wahlpunkt-Proben und 4-fache Daten bringen die Schwelle bei leads; bei konzept fehlt weiter das Auslassen der Prüfung
  (beide Modelle) und die Wechselwirkung auf der annehmen-Seite. Erwartung online: leads ≥ 11k richtig (dort bisher 75 % falsch), konzept ≥ 11k weiter
  meist Regel.

## 2026-11-29 11:30: Probe v3 – Betrag wirkt gleitend statt als Stufe; die ausgelassene Prüfung lernt keines der Modelle

Nutzer: „ja, lass die Probe laufen“. `zwei_decoder_20261126/sonde_v3.py/.md/.csv`: erste Besuche konzept / leads aus den v3-Bank-Läufen, 36–40 Zustände
je Betragsklasse (leads < 5k: 10), 30 Ziehungen je Option, keyed_noise; Abweichungen wie KonformanzPolicy.bewerten. Dazu die Analyse der Wahlen gegen
das kurzsichtige Orakel (wahlen_v3.md, 11:10): v3zdms entscheidet bei nach V. und leads < 11k wie das Orakel (Bank danach), konform 73,3 % ≈ Orakel 73,1 %;
die Lücke zur besten Kombination (≈ 76,3 %) liegt dort in der Policy (Abstimmung zwischen Punkten), echte Modellfehler bei konzept ≥ 11k und leads ≥ 11k.

| konzept, je Betragsklasse | < 5k | 5–8k | 8–11k | 11–15k | 15–25k | ≥ 25k |
|---|---|---|---|---|---|---|
| Wahrheit (Log): W_Validate fehlt nach annehmen | 0,25 | 0,30 | 0,26 | 0,70 | 0,68 | 0,67 |
| v3zdms gezogen | 0,20 | 0,24 | 0,24 | 0,23 | 0,23 | 0,28 |
| sw0sv gezogen | 0,31 | 0,31 | 0,33 | 0,34 | 0,36 | 0,40 |
| Wahrheit (Log): A_Complete doppelt nach vervollständigen | 0,27 | 0,31 | 0,31 | 0 | 0 | 0 |
| v3zdms gezogen | 0,10 | 0,23 | 0,17 | 0,13 | 0,06 | 0,02 |
| sw0sv gezogen | 0,23 | 0,18 | 0,11 | 0,09 | 0,06 | 0,04 |
| Abweichungen andere − Regel, v3zdms | +0,72 | +0,40 | +0,42 | +0,34 | +0,27 | +0,25 |
| Abweichungen andere − Regel, sw0sv | +0,37 | +0,17 | +0,15 | −0,06 | −0,15 | −0,20 |

| leads (kein Conformance-Effekt eingebaut), andere − Regel | < 5k | 5–8k | 8–11k | 11–15k | 15–25k | ≥ 25k |
|---|---|---|---|---|---|---|
| v3zdms | −0,13 | −0,20 | −0,21 | −0,21 | −0,09 | −0,01 |
| sw0sv | −0,15 | +0,03 | +0,06 | +0,13 | +0,24 | +0,39 |

- **Ausgelassene Prüfung** (annehmen ≥ 11k, +40 pp): v3zdms flach (0,20–0,28), sw0sv kaum (+0,05 bis +0,09) – keines der Modelle lernt das
  Auslassen eines Events.
- **Doppeltes A_Complete** (vervollständigen < 11k, Stufe 0,3 → 0): beide als gleitender Abfall über den Betrag (v3zdms 0,23 → 0,02, sw0sv 0,23 → 0,04),
  keine Stufe.
- Entscheidungsrelevant: bei sw0sv kreuzt die Differenz bei ≈ 11k die Null (annehmen-Abweichungen steigen mit dem Betrag, vervollständigen-
  Abweichungen fallen) → richtige Wahl ab 11k; bei v3zdms bleibt sie überall positiv (annehmen-Abweichungen zu niedrig und flach) → fast immer annehmen
  (8 % „andere“). Leads: v3zdms gleitend, Nulldurchgang erst bei ≥ 25k statt um 11k → Fehler bei leads ≥ 11k (75 % „andere“); sw0sv kreuzt um 5–8k.
- Deutung: Beide Vermutungen gestützt – (1) der Betrag wirkt als gleitende, keine stufige Größe (eine standardisierte Zahl über eine lineare Abbildung;
  bei sw0sv liegt der Nulldurchgang zufällig nahe 11k), (2) das Auslassen eines Events wird nicht gelernt. Bei v3zdms fehlt zusätzlich die Wechselwirkung
  Option × Betrag auf der annehmen-Seite (die Option-Netze brauchen sie nicht). Der laufende Versuch v3zsw0 wird mit derselben Probe gemessen.

## 2026-11-29 11:00: sw0-Rezept im einzelnen Netz (v3zsw0) – Modus static_map umgesetzt, geprüft, Pipeline gestartet

- Nutzer (29.11.): „okay. Probieren wir erstmal das“ – sw0-Rezept auf das einzelne Netz: Event-Decoder einfrieren, nur die Abbildung der
  Fallmerkmale trainieren, nur über den Event-Verlust, Proben an den Wahlpunkten des 4-fachen v3-Logs. Zweck: trennen, was an Datenmenge /
  Rezept liegt und was an den Netzen je Option; weiter ein Netz, keine Kalibrierung. (Nutzerfragen davor: gekoppelte Zufallszahlen und
  Suffix-Verlust waren in v3zdms beide aktiv – keyed_noise True, Suffix- + Meilenstein-Verlust nur im Zeit-Decoder, der für die Konformität
  nichts bewirkt; sw0 erklärt: Statik-Pfad nur über den Event-Verlust, Befunde 23.–24.11.)
- Code (Sicherungen `sicherung/*.vor_static_map.bak`): zwei_decoder Modus `static_map` (Event-Gewichte = nur die Statik-Abbildung, kein Zeit-
  Teil, Zeitverlust wirkt nicht; Suffix-Verlust damit abgelehnt); psp_model verlangt dafür static_in_decoder; `--two-decoders static_map`.
- Prüfungen: test_statik_zwei 6 / 6 (neu S6: ein Trainerschritt ändert nur `decoder.input_proj.static_projection.weight`; ohne Abbildung
  abgelehnt), test_zwei_decoder 24 / 24, test_suffixverlust 8 / 8, test_meilensteine 6 / 6.
- Rauchtest (3.000 Fälle des 4-fachen Logs, nur Wahlpunkt-Proben, 1 Epoche, `rauchtest_v3zsw0.log`): 1.408 lernende Gewichte, 1.663.852
  eingefroren; nur die Abbildung geändert (mittlere Änderung 0,027); Validierung concept 9,15 → 9,51 bei 2.633 Proben (Zeitverluste schwanken
  ebenfalls, obwohl eingefroren → Rauschen der Masken), keine Aussage.
- Pipeline `data/bpic17_psp_v3_sw0.sh` (tmux psp_v3zsw0, 10:56): Training 2 Epochen (warm aus v3zdms, `--two-decoders static_map
  --static-in-decoder --static-learning-rate 1e-2 --only-points --only-points-validation --load-chunks 16`, log_x4_basisvokabular), Prüfung
  „nur Abbildung geändert“, keyed-Kopie, online `konformanz_v3zsw0` + `dlz_v3zsw0` (in online_konformanz.py eingetragen, Sicherung
  `sicherung/online_konformanz.py.vor_v3zsw0.bak`).

## 2026-11-27 20:30: Ein Modell, zwei Ziele (v3zdms) – beide Policies laufen mit derselben Datei; Konformität knapp über Regel, Durchlaufzeit = Regel; Teilgruppen nicht gelernt

`kuenstliche_effekte_20261120/online_konformanz.md` (Aufbau F, Simulator v3, 12 × 200, 300 Ziehungen, keyed_noise, first_only; 16:02–20:29),
Wahlen je Teilgruppe `zwei_decoder_20261126/wahlen_v3.md` (Kopie von ein_modell_20261125/wahlen.py).

| Arm | Abweichungen je Fall | konform | Durchlaufzeit (Tage) |
|---|---|---|---|
| **konformanz_v3zdms** (Bewertung nach Konformität) | 0,608 | **73,3 %** | 20,91 |
| **dlz_v3zdms** (dieselbe Datei, Bewertung nach Durchlaufzeit) | 0,907 | 58,0 % | **20,83** |
| Regel | 0,586 | 72,0 % | 20,84 |
| Bank | 0,666 | 65,4 % | 20,45 |
| Orakel (Konformität) / Orakel DLZ | 0,577 / 0,583 | 73,1 / 71,9 % | 20,49 / 19,27 |
| konformanz_sw0sv / dlz_sw0sv (Option-Netze, 4-fache Daten) | 0,517 / 1,089 | 76,8 / 50,8 % | 20,20 / 20,89 |
| cf_rueckwaerts (Forest) | 0,536 | 76,4 % | 19,61 |

- Gepaart konform (Arm minus konformanz_v3zdms, pp): Regel −1,3 ± 0,8 (n.s.), Bank −7,9 ± 1,3, Orakel −0,2 ± 1,0, konformanz_sim −0,3 ± 0,9,
  **sw0sv +3,5 ± 0,9, cf_rueckwaerts +3,1 ± 0,7, sw0 +2,6 ± 0,8**. Durchlaufzeit dlz_v3zdms: gegen Regel 0,00 ± 0,44, dlz_sw0sv −0,05 ± 0,47,
  dlz_tlsvk +0,02 ± 0,43, Bank 0,38 ± 0,40 schneller (n.s.), Orakel DLZ 1,56 ± 0,51 schneller. Nach Durchlaufzeit bewertet sinkt der Konform-
  Anteil auf 58 % (wie dlz_sw0sv 51 %), nach Konformität bewertet ist die Durchlaufzeit gleich der Regel.
- Wahlen je Teilgruppe (Anteil „andere Option“, Ziel Konformität): nachlegen ≥ 1,71 d **66 %** (Ziel andere; sw0sv 55 %, Forest 88 %), übrige
  nachlegen-Gruppen 1 / 8 % (Ziel Regel) richtig; **konzept ≥ 11k nur 8 %** (Ziel andere; sw0sv 65 %, Forest 67 %), konzept < 11k 0 % richtig;
  nach V. 3–4 % (Ziel andere; sw0sv 20 / 35 %); leads < 11k 99 % und leads ohne Effekt 75 % andere (Ziel Regel; sw0sv 46 / 3 %). Anteil wie das
  Konformitätsziel 47 % (Regel 77, sw0sv 75, Forest 84); wie das Durchlaufzeit-Ziel (dlz-Arm) 56 % (Regel 76, Orakel 97).
- Deutung: Technisch erfüllt das Netz die Trennung (eine Datei, beide Policies, ohne Kalibrierung). Inhaltlich trifft es nur den Nachlegen-
  Effekt der Konformität; den betragsabhängigen konzept-Effekt lernt es trotz Fallmerkmalen im Event-Decoder nicht (wie die sim-Basis vor sw0),
  und bei leads folgt es der kurzsichtigen Wirkung (andere Option bei < 11k, mit der Bank danach günstiger, in der besten Kombination aber die
  Regel). Unterschiede zu sw0sv: 1-facher statt 4-facher v3-Log (20.801 statt ≈ 83.000 Trainingsfälle), ein Netz statt Netze je Option, Event-
  Decoder mit Dropout mittrainiert (Event-Verlust nach Epoche 1 am besten, gespeichert Epoche 4) statt nur der Statik-Abbildung über den
  Event-Verlust. Für die Durchlaufzeit zeigt v3 wie zuvor: alle PSP = Regel, die Bank ist hier schneller als die Regel.

## 2026-11-27 16:05: v3 Stufe 2 (v3zdms) fertig – Zeitverluste besser als die Basis; Online beider Ziele läuft

`data/PSP_simv3_zaehler_zeit_tf1_v3zdms.log` (13:14–16:02, 2 Epochen, nur Zeit-Decoder). Validierung vor / ep1 / ep2: case_elapsed 1,89 / 1,63 /
**1,62**, event_elapsed 2,33 / 2,09 / **2,09** (Basis simv3 1,79 / 2,33), concept 8,07 / 8,12 / 8,12 (eingefroren, Rauschen der Masken);
Suffix-Verlust 6,04 → 5,95 d, gezogene Restzeit 14,38 / echt 14,42; Meilenstein-CRPS 3,11 → 3,07 d (242 Paare je Batch). Anders als auf dem
echten Log (zdsvtd: case_elapsed 1,62 → 2,24) werden hier auch die Zeitverluste je Schritt besser. Online `konformanz_v3zdms` + `dlz_v3zdms`
seit 16:02 (24 Läufe, 12 Prozesse).

## 2026-11-27 13:15: v3 Stufe 1 (v3zd) fertig – Event-Verlust nach Epoche 1 am besten, dann zurück auf den Ausgangswert

`data/PSP_simv3_zaehler_zeit_tf1_v3zd.log` (10:43–13:14, 4 Epochen ≈ 37 min). Validierung je Aufgabe vor / ep1 / ep2 / ep3 / ep4: concept 8,10 /
**7,80** / 7,86 / 8,08 / 8,10; case_elapsed 1,79 / 1,83 / 2,02 / 1,96 / 2,04; event_elapsed 2,33 / 2,19 / 2,21 / 2,21 / 2,22 (gesamt 12,22 /
11,82 / 12,09 / 12,25 / 12,36). Gleiches Muster wie ED25 / ED50 / zd50 auf dem echten Log (Event-Verlust steigt unter Eingabe-Dropout nach
Epoche 1 wieder; dort blieben Gedächtnis und Lead-Wirkung trotzdem). Gespeichert ist Epoche 4 (keine Checkpoints je Epoche gesichert). Stufe 2
(v3zdms) läuft seit 13:14.

## 2026-11-27 10:30: Ein Modell, zwei Ziele in v3 – Fallmerkmale im Event-Decoder umgesetzt, geprüft, Pipeline gestartet

- Nutzer (10:20): „ja, mach das“; Test-Aufbau bestätigt: dasselbe Netz unverändert online einmal nach Konformität (KonformanzPolicy) und einmal
  nach Durchlaufzeit (Erwartungswert der gezogenen Restzeit), beides im Simulator v3 (Training und Test in derselben Welt; v3-Netze im
  BPIC17-Simulator scheitern, Befund der anderen Sitzung 27.11.).
- Code (Sicherungen `zwei_decoder_20261126/sicherung/*.vor_statik.bak`): psp_model – bei zwei Decodern wird der Zeit-Decoder vor der
  Statik-Abbildung angelegt (Warmstart, fit, `_load_net`), die Abbildung der Fallmerkmale sitzt nur im Event-Decoder; eigene Lernrate
  `static_learning_rate` für sie im Optimierer der zwei Decoder; `--two-decoders` jetzt mit `--static-in-decoder`.
- Prüfungen `test_statik_zwei.py/.log` **5 / 5** (Abbildung 0 → bitgenau wie ohne; Abbildung ≠ 0 → Event-Ausgaben anders, Zeit-Ausgaben
  bitgenau; Event-Verlust erreicht die Abbildung, Zeitverlust nicht; Checkpoint und PSPModel speichern / laden mit gleichen Gewichten,
  Ausgaben und Ziehungen). Wiederholt: test_zwei_decoder 24 / 24, test_suffixverlust 8 / 8, test_meilensteine 6 / 6, test_anschluesse 5 / 5,
  test_rollout vergleich GLEICH.
- Rauchtest v3 (500 Fälle, je 1 Epoche, `rauchtest_v3.log`): Stufe 1 lernt die Abbildung (|w| bis 0,58), Event-Verlust 7,94 → 7,22; Stufe 2
  ändert nur den Zeit-Decoder (Encoder, Event-Decoder, Abbildung bitgenau gleich; bekanntes Einschwingen des Zeit-Dropouts bei 94 Batches).
- Pipeline `data/bpic17_psp_v3_zwei_decoder.sh` (tmux psp_v3zd, 10:27): Stufe 1 v3zd (warm aus simv3_s60_zaehler_zeit_tf1, zwei Decoder,
  Eingabe-Dropout 0,5, Fallmerkmale im Event-Decoder, 4 Epochen), Stufe 2 v3zdms (time_only, Suffix- + Meilenstein-Verlust, Zeit-Dropout 0,5,
  2 Epochen), keyed-Kopie, online `konformanz_v3zdms` und `dlz_v3zdms` (in online_konformanz.py eingetragen, Sicherung
  `sicherung/online_konformanz.py.vor_v3zdms.bak`). Vergleich: konform Regel 72,0 %, cf_rueckwaerts 76,4, sw0sv 76,8; Durchlaufzeit Bank 20,45,
  Regel 20,84, sw0sv 20,89, Orakel 19,27 Tage. Ende ≈ 20 Uhr.

## 2026-11-27 10:15: Online zdsvtd +2,31 (ein Netz, keine Kalibrierung) – Nachlegen-Abweichungen halbiert; zdms: Ereigniszeiten am besten getroffen

**Online zdsvtd_fest300** (Aufbau F, 12 × 200, 300 Ziehungen, keyed_noise, first_only; 00:56–04:32; `online_zdsvtd/`):
- **+2,31 ± 0,43 Tage gegen die Bank** (zd50 +2,01, olsv +2,46, tlsvk +2,61, Regel +2,63). Gepaart: Regel schneller um 0,32 ± 0,24 (n.s.),
  olsv um 0,15 ± 0,23 (n.s.), tlsvk um 0,30 ± 0,14 (z 2,1; tlsvk mit Kalibrierung), zdsvtd schneller als zd50 um 0,31 ± 0,34 (n.s.).
  Angebote je Fall 1,43 (zd50 1,60, Regel 1,26), Anteil Regel-Option 93,8 %.
- Abweichungen von der Regel konzept / nach V. / nachlegen (1.) / leads **1 / 0 / 14 / 2 %** (zd50 2 / 0 / 28 / 4, olsv 0 / 3 / 0 / 0);
  erwarteter Nachteil 0,23 d, beobachtet 0,32 ± 0,24, Fälle ohne Abweichung −0,12 ± 0,32.
- Deutung: Der Suffix-Verlust im einzelnen Netz (mit Eingabe-Dropout im Zeit-Decoder) halbiert die Nachlegen-Abweichungen; ohne Kalibrierung und
  mit einem Netz für beide Optionen liegt das PSP damit statistisch gleichauf mit Regel und Option-Learner.

**Pilot zdms** (= zdsvtd + Meilenstein-Verlust; Training 04:07–07:18; `pilot_zdms/pruefung_final.md`): Validierung je Aufgabe vor / ep1 / ep2
case_elapsed 1,62 / 2,12 / **1,72** (zdsvtd ep2 2,24), event_elapsed 2,59 / 2,38 / 2,36; Meilenstein-CRPS 2,96 → 2,91 d; Restzeit gezogen 14,73 /
echt 14,85.
- Prüfreihe final (zdsvtd final / Wahrheit): konzept 1,54 (2,22 / 2,79), nach V. **3,68** (4,77 / 2,40), nachlegen 1. 0,54 (0,50 / 2,11), ab 2.
  2,34 (2,33 / 0,42), leads **1,34** (1,93 / 1,32). Suffixgüte: Restzeit-Fehler −0,28 (+0,76), **MAE 8,01** (bester Wert; ZZ-TF1 8,50), CRPS 5,38,
  Abstand Schritt 1 MAE 11,3 h (11,8), Abdeckung 0,82. Lead-Gedächtnis 0,69 (bestes bisher, echt 2,83), Angebote +0,51. Nachfassen bis
  Validierung 0,12 (1,92). Gültigkeit 0,39 / 0,30.
- Prüfstand (alle 7 Modelle neu ausgewertet 10:08): **Lage der Ereigniszeiten unter der Regel-Option, mittlerer Betragsfehler über alle
  Zeit-Merkmale: ZDMS 1,32 Tage** (ZD50 1,66, ED50 1,69, ZDSVTD 1,70, ZZ-TF1 1,78, OLSV 1,85, ZDSV 1,86). Wirkungen: Restzeit-Fehler 1,15
  (ZD50 1,16, ZDSVTD 1,17, OLSV 0,91); 4 Meilensteine × 5 Gruppen 0,85 (ZD50 0,84, ZDSVTD 1,04, OLSV 0,84); nach V. überschießt weniger
  (Restzeit 3,02 statt 4,07), leads jetzt zu klein (0,88, wahr 1,48), nachlegen 1. 0,68 (wie ZDSVTD). Fallgenau Meilenstein-CRPS-Skill −0,73
  (ZD50 −0,66, ZDSVTD −0,94).
- Deutung: Der Meilenstein-Verlust macht die Zeitpunkte der Events im Ganzen deutlich richtiger (Ziel „richtige Events zu richtigen Zeiten“)
  und dämpft das Überschießen des reinen Suffix-Verlusts; die Optionswirkungen (für die Entscheidung) verbessert er gegenüber ZD50 nicht,
  die Wartezeit nach einem Zusatzangebot fehlt weiter. Nicht online getestet.

## 2026-11-27 01:45: Meilenstein-Verlust umgesetzt und geprüft; Online zdsvtd läuft; Pilot zdms wartet auf Speicher

- Nutzer (00:55): „okay“ zu (1) Zeitverlust je Meilenstein und (2) Online-Test zdsvtd.
- Online zdsvtd_fest300 seit 00:56 (`data/bpic17_psp_zdsvtd_online.sh`, tmux psp_zdsvtd_online, Aufbau F, 12 × 200, 300 Ziehungen,
  keyed_noise, first_only; Arm in f_zwoelf_seeds / f_zwoelf_auswerten / abweichungen_regel / online_sammeln eingetragen).
- Meilenstein-Verlust (Sicherungen `zwei_decoder_20261126/sicherung/*.vor_meilensteine.bak`): `psp_model._milestone_targets` (je Probe und
  Aktivität echte Tage vom Prefix-Ende bis zum ersten Auftreten danach, aus dem ganzen Fall, −1 = keins; als zweiter Zusatz-Tensor),
  `two_decoder_sequence_draws` liefert zusätzlich die gezogenen Tage bis zum ersten Auftreten jeder Aktivität (mit Gradient über die Zeiten),
  `milestone_crps` (fairer CRPS je Paar Prefix × Aktivität, nur wo die Aktivität echt auftritt und ≥ 2 Ziehungen sie haben), im Trainer
  zum Suffix-Verlust addiert (Gewicht `--milestone-loss`, Standard 1); alle 26 Aktivitäten gleich behandelt, keine Auswahl, keine Kalibrierung.
- Prüfungen `test_meilensteine.py/.log` **6 / 6** (Restzeiten mit Buchführung bitgenau wie ohne; erste Auftreten wie aus der Spur nachgerechnet;
  CRPS wie numpy; Gradient nur im Zeit-Decoder; echte Ziele für 64 Proben × 26 Aktivitäten wie unabhängig aus dem Log, 0 Abweichungen;
  Trainerschritt time_only ändert nur den Zeit-Decoder). Wiederholt: test_suffixverlust 8 / 8, test_rollout vergleich GLEICH,
  test_zwei_decoder 24 / 24 – dort lief die Gradienten-Prüfung seit dem neuen Modus time_only (26.11. 14:45) über alle Modi und brach ab;
  jetzt nur frozen / event (time_only prüft test_suffixverlust S5). Der Hinweis „24 / 24 wiederholt“ im Eintrag 14:45 galt vor time_only.
- Rauchtests (500 Fälle, 1 Epoche): mit `--time-input-dropout 0.5` steigt der Zeitverlust je Schritt auf ≈ 6 und die gezogene Restzeit auf
  ≈ 20 Tage – genauso **ohne** Meilenstein-Verlust (Kontrolle `rauchtest_td.log` 6,37 / 20,3), also Einschwingen des Dropouts bei nur 88
  Batches (im vollen zdsvtd-Lauf nach Epoche 1: 2,35 / 15,05). Fair ohne Dropout (`rauchtest_ms_ohne.log`): case_elapsed 1,38 → 1,72 (zdsv-
  Rauchtest 1,48), gezogen 14,39 / echt 14,50 (zdsv 13,90 / 14,57), Meilenstein-CRPS 3,09 d, 236 Paare je Batch.
- Pilot zdms (tmux psp_zdms, `bpic17_psp_zwei_decoder_sv.sh zdms 2 --time-input-dropout 0.5 --milestone-loss`): = zdsvtd + Meilenstein-Verlust,
  warm aus zd50, 2 Epochen; Begleiter `begleiter_zd.py zdms 2`, Prüfstand `bpic17_pruefstand_zdsv.sh zdms`. Startet, sobald ≥ 24 GB frei sind
  (01:45: 22 GB, zwei Online-Läufe laufen, der eigene endet ≈ 02:45).

## 2026-11-27 00:55: zdsvtd (Suffix-Verlust + Eingabe-Dropout im Zeit-Decoder) – mehr Zeit-Gedächtnis, aber die Wartezeit nach dem Zusatzangebot fehlt weiter

`zwei_decoder_20261126/pilot_zdsvtd/pruefung_{ep1,final}.md` (Training 18:30–21:29, 2 Epochen), Prüfstand `pruefstand_20261126/pruefstand.md`
(22:02, jetzt mit ZDSVTD). Validierung vor / ep1 / ep2: case_elapsed 1,62 / 2,35 / 2,24, event_elapsed 2,59 / 2,39 / 2,39; Suffix-Verlust 5,59 /
5,55 d (gezogen 14,90, echt 14,86).
- Prüfreihe final (zdsv final / Wahrheit): konzept 2,22 (2,10 / 2,79), nach V. 4,77 (4,27 / 2,40), nachlegen 1. **0,50** (0,49 / 2,11; ep1 0,60),
  ab 2. 2,33 (2,59 / 0,42), leads 1,93 (2,06 / 1,32). Gedächtnis Angebote Restzeit **+0,53** (ep1 +0,66; zdsv +0,35; ED50 +0,82); Nachlegen-
  Zerlegung Restzeit 0,98 (0,69; Sim. 1,55), aber **Nachfassen bis Validierung 0,09** (0,15; 1,92). Suffixgüte Fehler +0,76, CRPS 5,36,
  MAE 8,19, Abdeckung 0,85; Gültigkeit 0,41 / 0,32 (zdsv 0,36 / 0,29).
- Prüfstand Restzeit-Wirkung (wahr / ZD50 / ZDSV / ZDSVTD / OLSV): konzept 3,93 / 1,29 / 1,81 / 1,84 / 2,21; nach V. 2,18 / 2,67 / 3,65 / **4,07**
  / 2,67; nachlegen 1. 1,78 / 0,12 / 0,51 / **0,68** / 1,96; ab 2. 0,85 / 1,32 / 1,42 / 1,58 / 2,20; leads 1,48 / 0,95 / 1,73 / **1,44** / 2,28.
  Mittlerer Betragsfehler Restzeit: ZD50 1,16, ZDSV 1,13, ZDSVTD 1,17, OLSV 0,91; Meilensteine (A_Validating, O_Accepted): 0,86 / 1,00 /
  0,99 / 0,78. Tage bis O_Accepted nachlegen 1. 0,61 (wahr 2,02). Lage unter der Regel ähnlich zdsv (Restzeit 21,9 / 21,0 / 20,1 / 19,3 /
  23,8 gegen wahr 19,5 / 21,0 / 20,9 / 21,5 / 23,1). Fallgenau Storno-Zeitpunkt −43 … −64 % (bestes bisher, weiter weit unter dem Gruppenmittel).
- Deutung: Der Eingabe-Dropout gibt dem Zeit-Decoder etwas Gedächtnis (Angebote +0,35 → +0,53), insgesamt bleibt das Bild von zdsv: die
  Zeitwirkungen wachsen eher gleichmäßig (nach V. überschießt weiter), und die eigentliche Lücke – die Wartezeit zwischen Nachfassen und
  Validierung nach einem Zusatzangebot – entsteht nicht. Der Suffix-Verlust bewertet nur die Summe aller Abstände; wann innerhalb des Suffix
  die Zeit vergeht, prägt er kaum. Nicht online getestet.

## 2026-11-26 18:15: Option-Netze + Suffix-Verlust = verdeckte Kalibrierung; Pilot zdsvtd (Eingabe-Dropout im Zeit-Decoder) gestartet

- Nutzer (18:12): „Aber das ist doch dann wieder mit Kalibrierung?“ – ja, im Ergebnis: ein Netz je (Wahlpunkt, Option) sieht nur seine Gruppe,
  der Suffix-Verlust kann es nur als Ganzes verschieben, bis das Gruppenmittel der Restzeit stimmt (Befunde 19.11. 20:45, 22.11. 17:40: „mit
  einem Netz je Gruppe ist die Kalibrierung überflüssig“). OLSV ist damit Vergleich, nicht Weg zum Ziel; Vorschlag „Option-Netze aus zd50
  mit Suffix-Verlust“ zurückgezogen. Der Suffix-Verlust im einzelnen Netz (zdsv) bewertet jeden Prefix gegen seine eigene Fortsetzung und ist
  keine Kalibrierung.
- Pilot zdsvtd (Nutzer: „ja“, 18:15, tmux psp_zdsvtd): wie zdsv (warm aus zd50, `--two-decoders time_only --sequence-loss`, 2 Epochen) plus
  `--time-input-dropout 0.5` – der Zeit-Decoder muss Zustand und Option aus dem Prefix tragen (bei ED50 brachte Eingabe-Dropout die stärkste
  prefixabhängige Zeitwirkung ohne Kalibrierung), der Suffix-Verlust hält die Lage. Begleiter `begleiter_zd.py zdsvtd 2` → `pilot_zdsvtd/`,
  danach Prüfstand (`data/bpic17_pruefstand_zdsv.sh zdsvtd`, tmux psp_pruefstand_zdsvtd). Ende ≈ 21:00.

## 2026-11-26 18:10: zdsv final + Prüfstand – Suffix-Verlust im einzelnen Netz verstärkt alle Zeitwirkungen gleichmäßig statt gezielt

`zwei_decoder_20261126/pilot_zdsv/pruefung_final.md` (Training fertig 17:31, 2 Epochen) und `pruefstand_20261126/pruefstand.md` (jetzt mit
ZDSV). Validierung je Aufgabe vor / ep1 / ep2: case_elapsed 1,62 / 1,79 / 1,93, event_elapsed 2,59 / 2,43 / 2,46, Suffix-Verlust 5,56 / 5,54 d
(gezogen = echt 14,80).
- Prüfreihe (zd50 final / Wahrheit): konzept 2,10 (1,40 / 2,79), nach V. 4,27 (3,27 / 2,40), nachlegen 1. Besuch **0,49** (0,15 / 2,11), ab 2.
  2,59 (2,26 / 0,42), leads 2,06 (1,34 / 1,32); Nachlegen-Zerlegung Restzeit 0,69 (0,44; Sim. 1,55), Nachfassen bis Validierung 0,15 (1,92);
  Gedächtnis Angebote +0,35; Suffixgüte Restzeit-Fehler +0,53, **CRPS 5,34** (bester Wert), MAE 8,18, Abdeckung 0,85; Gültigkeit 0,36 / 0,29.
- Prüfstand, Restzeit-Wirkung (wahr / ZZ-TF1 / ZD50 / **ZDSV** / OLSV): konzept 3,93 / 1,15 / 1,29 / **1,81** / 2,21; nach V. 2,18 / 2,66 /
  2,67 / **3,65** / 2,67; nachlegen 1. 1,78 / 0,01 / 0,12 / **0,51** / 1,96; ab 2. 0,85 / 0,92 / 1,32 / **1,42** / 2,20; leads 1,48 / 0,10 /
  0,95 / **1,73** / 2,28. Mittlerer Betragsfehler über die 5 Gruppen: ZZ-TF1 1,30, ED50 1,38, ZD50 1,16, ZDSV 1,14, OLSV 0,91.
  Meilensteine ähnlich: Tage bis O_Accepted konzept 1,59 (wahr 3,25), nachlegen 1. 0,44 (2,02), leads 2,17 (1,30), nach V. 3,57 (2,42);
  Tage bis O_Sent nach V. 3,43 (1,16), leads 1,22 (0,34).
- Lage unter der Regel-Option jetzt am nächsten an der Wahrheit (Restzeit ZDSV / wahr: 21,5 / 19,5; 21,0 / 21,0; 19,8 / 20,9; 19,0 / 21,5;
  23,2 / 23,1). Fallgenau: Restzeit-CRPS-Skill −1,9 … +2,3 % (etwas besser), Storno-Zeitpunkt −49 … −68 % (ZD50 −56 … −83 %), Zeit bis
  O_Accepted schlechter (−6 … −16 %).
- Deutung: Im einzelnen Netz verstärkt der Suffix-Verlust die vorhandenen Zeitunterschiede zwischen den Optionen etwa gleichmäßig – hilfreich,
  wo sie zu klein waren (konzept, nachlegen 1.), schädlich, wo sie stimmten oder schon zu groß waren (nach V., leads, ab 2. Besuch). Die
  Verbesserung im Ganzen (Lage, CRPS) ist echt, die Wirkung nach einem Zusatzangebot entsteht nicht gezielt. Die Option-Netze (OLSV) treffen
  die Zeitwirkungen am besten; ihr Muster (Verschiebung je Netz) überschießt aber ebenfalls an leads und ab dem 2. Besuch.

## 2026-11-26 17:15: zdsv nach Epoche 1 – Zeiten insgesamt besser kalibriert, aber keine Nachlegen-Wirkung

`zwei_decoder_20261126/pilot_zdsv/pruefung_ep1.md` (zd50 warm, nur der Zeit-Decoder lernt, Zeitverlust + Suffix-Verlust; Epoche 1 ≈ 75 min auf
der GPU, 3.647 Batches mit Suffix-Verlust, CRPS 5,56 d, gezogene Restzeit im Mittel 14,85 = echte 14,85). Werte ep1 (zd50 final / Wahrheit):
- Suffixgüte: **Restzeit-Fehler +0,26** (−0,20), **CRPS 5,39** (5,51; ZZ-TF1 5,53, bester Wert bisher), Restzeit-MAE 8,23 (8,36), Abdeckung
  80 % 0,83; Events unverändert (Event-Decoder eingefroren): DLS 0,424, Gültigkeit 0,34 / 0,29.
- Wahrheit: konzept 1,71 (1,40 / 2,79), nach V. 3,66 (3,27 / 2,40, überschießend), **nachlegen 1. Besuch 0,12** (0,15 / 2,11), ab 2. Besuch
  2,28 (2,26 / 0,42), leads 1,76 (1,34 / 1,32, jetzt überschießend). Nachlegen-Zerlegung Restzeit 0,41 (0,44; Simulator 1,55), Nachfassen bis
  Validierung 0,10 (0,26; 1,92). Gedächtnis für Angebote +0,22 (+0,15). AIPW-Vorzeichen 0,74 / 0,915 / 0,62 / 0,78.
- Validierung je Aufgabe: concept 8,92 (eingefroren), case_elapsed 1,62 → 1,79, event_elapsed 2,59 → 2,43.
- Deutung (vorläufig): Im einzelnen Netz kalibriert der Suffix-Verlust die gezogenen Restzeiten im Ganzen (Lage und CRPS besser), erzeugt aber
  die Zeitwirkung nach einem Zusatzangebot nicht; vorhandene Wirkungen werden eher größer (leads, nach V.). Damit bestätigt sich der Vorbehalt:
  bei OLSV kam die Wirkung über die getrennten Netze je Option. Möglicher Grund: der Suffix-Verlust zieht 32 zufällige Prefixe je Batch aus
  allen Proben, Prefixe am Nachlegen-Punkt sind darunter selten. Epoche 2 läuft (Ende ≈ 17:30), danach Prüfreihe final und Prüfstand ZDSV
  (`data/bpic17_pruefstand_zdsv.sh`, tmux psp_pruefstand_zdsv).

## 2026-11-26 15:10: Zielfreier Prüfstand, erster voller Lauf – Event-Wirkungen meist richtig, Zeit-Wirkungen der Ein-Netz-Modelle zu klein

`pruefstand_20261126/pruefstand.md` (+ `pruefstand_merkmale.csv`, `_skill.csv`, `_teilgruppen.csv`). Wahrheit: 52.057 geloste Zustände (konzept
8.424, nach V. 9.485, nachlegen 1. 15.320, ab 2. 8.562, leads 10.266; 0 ausgelassen). Modelle (keyed_noise, 500 Zustände je Gruppe, 50
Ziehungen je Option): ZZ-TF1, ED50, ZD50, OLSV. Wirkung = andere Option − Regel-Option (Tage bzw. Anteile).

| Wirkung | konzept wahr / ZZ / ED50 / ZD50 / OLSV | nachlegen 1. | nachlegen ab 2. | leads | nach V. |
|---|---|---|---|---|---|
| Restzeit | 3,93 / 1,15 / 1,28 / 1,29 / 2,21 | 1,78 / 0,01 / 0,77 / 0,12 / 1,96 | 0,85 / 0,92 / 1,49 / 1,32 / 2,20 | 1,48 / 0,10 / 0,48 / 0,95 / 2,28 | 2,18 / 2,66 / 3,76 / 2,67 / 2,67 |
| Tage bis A_Validating | 2,82 / 1,14 / 1,27 / 1,10 / 2,13 | 1,74 / 0,11 / 0,37 / 0,39 / 1,29 | 1,22 / 1,30 / 1,33 / 1,52 / 2,32 | 0,85 / 0,06 / 0,31 / 0,60 / 1,28 | 1,97 / 2,71 / 3,46 / 2,63 / 2,52 |
| Tage bis O_Accepted | 3,25 / 1,00 / 1,28 / 1,12 / 2,33 | 2,02 / 0,04 / 0,04 / 0,07 / 2,22 | 1,37 / 1,00 / 0,79 / 1,29 / 2,86 | 1,30 / 0,14 / 0,44 / **1,31** / 3,02 | 2,42 / 2,77 / 3,58 / 2,54 / 2,19 |
| Zahl der Events | 1,47 / 2,48 / 2,32 / 2,66 / 0,71 | 4,49 / 3,49 / 4,89 / 4,04 / 4,76 | 3,87 / 2,92 / 4,21 / 4,27 / 4,19 | 5,36 / 3,26 / 3,78 / 4,23 / 4,04 | 2,99 / 2,61 / 2,66 / 3,05 / 1,71 |
| Anzahl O_Create Offer | 0,04 / … | 1,30 / 1,11 / 1,15 / 1,14 / 1,27 | 1,25 / 1,13 / 1,14 / 1,17 / 1,28 | – | – |
| Anzahl W_Validate application | −1,04 / −0,21 / −0,13 / 0,00 / −0,96 | −0,33 / −0,20 / 0,21 / −0,19 / −0,39 | – | 1,10 / 0,28 / 0,16 / 0,20 / 0,45 | – |

(SE der Wahrheit: Restzeit 0,23–0,32, Zeiten 0,16–0,40, Anzahlen 0,01–0,5.)
- **Events, Reihenfolge**: Wirkungen auf Auftreten, Anzahl und Position stimmen bei allen Modellen weitgehend (Korrelation über die
  Merkmale 0,9–1,0 an nachlegen und nach V.; Vorzeichen fast immer richtig). Schwächen: konzept (Auftreten / Positionen bei ZZ-TF1 0,84 /
  0,89, Anzahl W_Validate nur OLSV), leads (ZZ-TF1 Auftreten 0,37, Positionen 0,38; **ZD50 0,89 / 0,56**, OLSV 0,86 / 0,87), Zahl der Events
  bei leads zu klein (wahr 5,4, Modelle 3,3–4,2).
- **Zeiten**: die Ein-Netz-Modelle (ZZ-TF1, ED50, ZD50) treffen die Zeitwirkung an konzept und nachlegen 1. Besuch nicht (Meilensteine
  0–1,3 statt 1,7–3,3 Tage); ZD50 trifft leads (O_Accepted 1,31 gegen 1,30). **OLSV (Option-Netze + Suffix-Verlust) bewegt die Zeiten aller
  Meilensteine, nicht nur das Ende**: konzept / nachlegen 1. nahe der Wahrheit, aber überschießend an leads (O_Accepted 3,0 statt 1,3),
  nachlegen ab 2. (2,3–2,9 statt 1,2–1,4) und beim Storno-Zeitpunkt an nachlegen 1. (1,07 statt 0,01). nach V.: alle Modelle zu groß,
  v. a. Tage bis O_Sent (2,7–3,3 statt 1,2).
- **Lage unter der Regel-Option**: Restzeit ZD50 18,3–21,2 gegen wahr 19,5–23,1 (am stärksten zu kurz ab dem 2. Nachlegen-Besuch, −3,9),
  OLSV am nächsten (20,1–22,4), ED50 am kürzesten (15,5–18,8); alle Modelle ziehen 1–4 Events zu wenig.
- **Fallgenau** (gewählte Option gegen ihre echte Fortsetzung, Skill gegen das Gruppenmittel ohne Prefix): durchweg −1 bis −5 % (kein
  Modell schlägt das Gruppenmittel), Storno-Zeitpunkt −55 bis −92 % (bekannt: Frist von 30 Tagen nicht gelernt); einzige Ausnahme
  nachlegen ab 2. Besuch Auftreten +17–20 %. Vorbehalt: Wahrheit ist der Simulator, Lagefehler zählen mit.
- **Teilgruppen** (Betrag, Fallalter, Antragsart): im korrigierten Simulator kaum Unterschiede der Wirkung (meist innerhalb 1 SE, Ausnahme
  nach V. bei mittlerem Betrag 1,0 statt 2,6–2,8); kein Modell folgt ihnen (Korrelation −0,18 … 0). Für fallabhängige Wirkungen braucht
  der Prüfstand den Simulator v3 mit eingebauten Effekten.
- Folgerung für den nächsten Schritt: die Lücke der Ein-Netz-Modelle liegt bei den Zeitwirkungen; der Suffix-Verlust (bei OLSV) bewegt
  die Zeitpunkte der Meilensteine mit, nicht nur das Ende → spricht für den laufenden Pilot zdsv (Suffix-Verlust nur auf dem Zeit-Decoder
  von ZD50). Darauf achten: Überschießen wie bei OLSV (leads, nachlegen ab 2., Storno-Zeitpunkt).

## 2026-11-26 14:45: Suffix-Verlust nur auf dem Zeit-Decoder umgesetzt, geprüft, Pilot zdsv gestartet

- Nutzer (14:30): „Probiere das schon mal“ (Suffix-Verlust nur auf dem Zeit-Decoder); dazu die Trennung bestätigt: das PSP ist die
  Vorhersageschicht (Events und Zeiten je Option), die Policy (Konformität oder Durchlaufzeit per Erwartungswert) entscheidet mit den
  gezogenen Suffixen; das Modell soll 1:1 an jede Policy übergebbar sein.
- Code (Sicherungen `zwei_decoder_20261126/sicherung/*.vor_suffixverlust.bak`): `zwei_decoder.two_decoder_sequence_draws` (Events aus dem
  Event-Decoder ohne Gradient, Zeiten aus dem Zeit-Decoder mit Gradient), `two_decoder_trainer(..., sequence=)` (CRPS / scale_days ·
  weight zum Zeitverlust, nur Zeit-Gewichte; Kalibrierung abgelehnt), neuer Modus `time_only` (Encoder und Event-Decoder eingefroren);
  psp_model.fit erlaubt sequence_loss mit two_decoders, train_psp_real `--two-decoders time_only`, `--sequence-loss` mit zwei Decodern
  (ohne `--sequence-calibration`).
- Prüfungen `zwei_decoder_20261126/test_suffixverlust.py/.log` **8 / 8**: mit festen Masken zieht die Zeit-Decoder-Kopie bitgenau wie
  `_sequence_draws`; CRPS-Gradient nur im Zeit-Decoder; Trainerschritt mit / ohne Suffix-Verlust: Encoder und Event-Decoder bitgenau gleich,
  Zeit-Decoder anders; time_only ändert nur den Zeit-Decoder; Kalibrierung abgelehnt. Wiederholt: test_zwei_decoder 24 / 24,
  test_rollout vergleich GLEICH. Rauchtest (500 Fälle, 1 Epoche, GPU, `rauchtest_sv.log`): Suffix-Verlust über 88 Batches, CRPS 5,58 d,
  gezogen 13,90 / echt 14,57 d; Encoder unverändert, Zeit-Decoder gelernt, Laden aus dem Checkpoint gleich.
- Pilot zdsv (14:42, tmux psp_zdsv, `data/bpic17_psp_zwei_decoder_sv.sh zdsv 2`): warm aus zd50, `--two-decoders time_only --sequence-loss`
  (Standard: Gewicht 1, 16 Ziehungen, 32 Prefixe je Batch), 2 Epochen, alle Fälle; Begleiter `begleiter_zd.py zdsv 2` (Prüfreihe nach
  Epoche 1 und am Ende → `zwei_decoder_20261126/pilot_zdsv/`). Erwartung ≈ 1 h je Epoche. Danach Prüfstand mit zdsv.

## 2026-11-26 14:25: Online zd50_fest300 (S-Learner, zwei Decoder) +2,01 – auf T-Learner-Niveau, Rest-Rückstand nur aus nachlegen

Aufbau F, 12 Seeds × 200, 300 Ziehungen, keyed_noise, first_only (`modellvergleich_20261116/f_zwoelf_auswertung.md`, `abweichungen_regel.md`,
Pipeline-Log `zwei_decoder_20261126/online_zd50/`). Ein Netz, keine Kalibrierung, kein Suffix-Verlust.
- **Gewinn gegen die Bank +2,01 ± 0,59 Tage** (Regel +2,63, tlsvk +2,61, olsv +2,46, tlcrn +2,29, tlsv +2,23, tl +1,52, ZZ-TF1 −0,08).
- Gepaart: gegen ZZ-TF1 (S-Learner, 100 Ziehungen, ohne keyed_noise) **+2,08 ± 0,43 (z 4,9)**; gegen tl_fest300 +0,49 ± 0,40 (n.s.); Regel
  schneller um 0,62 ± 0,49 (n.s.), olsv um 0,45 ± 0,47 (n.s.), tlsvk um 0,60 ± 0,27 (z 2,2). Angebote je Fall 1,60 (Regel 1,26), Anteil
  Regel-Option 86,9 %.
- Abweichungen von der Regel konzept / nach V. / nachlegen (1.) / leads **2 / 0 / 28 / 4 %** (tlcrn 1 / 3 / 34 / 8, olsv 0 / 3 / 0 / 0).
  Erwarteter Nachteil aus den Abweichungsraten 0,49 d, beobachtet 0,62 ± 0,48; Fälle ohne Abweichung +0,34 ± 0,35 (Paarungsrauschen).
  Der Rückstand zur Regel kommt fast ganz aus den zusätzlichen Angeboten am ersten Nachlegen-Besuch (26 % der Fälle, je ≈ 0,8 d).
- Deutung: Der S-Learner mit zwei Decodern und Eingabe-Dropout entscheidet an konzept, nach V. und leads fast wie die Regel – das alte
  S-Learner-Problem von ZZ-TF1 ist dort gelöst – und liegt insgesamt auf Höhe der T-Learner ohne Suffix-Verlust (tl / tlcrn). Vorbehalt:
  der Abstand zu ZZ-TF1 vermischt Modell, 300 statt 100 Ziehungen und keyed_noise; eine saubere Kontrolle wäre ZZ-TF1 mit 300 Ziehungen und
  keyed_noise online (ohne Training). Offen bleibt nachlegen: dort fehlt die Zeitwirkung (Prüfreihe: Nachfassen bis Validierung 0,26 statt
  1,92 d), passend zu den 28 % Abweichungen. Register neu erzeugt.

## 2026-11-26 13:50: Zielfreier Prüfstand gebaut (Rauchtest ok), voller Lauf wartet auf den Online-Test

- Nutzer (13:10): T-/Option-Learner in Ordnung (Wahlpunkte bleiben im Unternehmen weitgehend gleich); Suffix-Verlust auf die Restzeit in
  Ordnung, solange er allgemein die zeitliche Einschätzung der Events verbessert; „Fang mit Punkt 1 an“.
- `pruefstand_20261126/pruefstand.py` (wahrheit | modell | auswerten). Wahrheit: je Gruppe (konzept, nach V., nachlegen 1. / ab 2. Besuch,
  leads) eigene Simulatorläufe (Aufbau-F-Katalog, zufällige Zuteilung), je Fall genau EINE geloste Entscheidung, sonst Bank → unverzerrte
  Gruppen- und Teilgruppenmittel je Option, und je Zustand eine echte Fortsetzung als Ziehung aus der wahren bedingten Verteilung.
  Modell: an 500 Zuständen je Gruppe je Option 50 Suffixe (option_suffixes wie online). Merkmale je Suffix: je Aktivität Auftreten, Anzahl,
  Tage bis zum ersten Auftreten, Position; Zahl der Events, Restzeit, Endzustand. Auswertung: Optionswirkung je Merkmal Modell gegen
  Wahrheit (z, Korrelation über Merkmale, Vorzeichen), Lage je Option, fallgenaue Güte der gewählten Option gegen die echte Fortsetzung
  (Brier unverzerrt, CRPS fair) als Skill gegenüber dem Gruppenmittel ohne Prefix, Optionswirkung in Teilgruppen (Betrag, Fallalter,
  Antragsart).
- Rauchtest (600 Ankünfte, 20 Zustände, 10 Ziehungen, `pruefstand_20261126/rauchtest/`): läuft durch, 0 Zustände ausgelassen (die Option
  ist immer das nächste Event); Werte ohne Aussage.
- Voller Lauf `data/bpic17_pruefstand.sh` (tmux psp_pruefstand, 13:49): nach dem Online-Test zd50 Wahrheit Seeds 0–7 (+ 8–15 für nachlegen
  ab 2. Besuch), dann ZZ-TF1, ED50, ZD50, OLSV (alle mit keyed_noise), Auswertung `pruefstand_20261126/pruefstand.md`.

## 2026-11-26 12:40: zd50 mit keyed_noise – Rauschen halbiert, konzept / nach V. / leads klar, nachlegen bleibt unsicher

`zwei_decoder_20261126/online_zd50/rauschen_crn/rauschen.csv` (200 Testentscheidungen je Punkt, 100 Ziehungen; Punkte konzept / nach V. /
nachlegen / leads). Ohne keyed_noise = `pilot_zd50/rauschen_final`; Bezug tlsv / tlsvk mit keyed_noise (`suffix_verlust_20261119/rauschen_t_sv(k)_crn`):

| | zd50 ohne | **zd50 keyed** | tlsv keyed | tlsvk keyed (online +2,61) |
|---|---|---|---|---|
| Korrelation der Optionen | 0,10–0,19 | **0,70–0,73** | 0,70–0,73 | 0,34–0,67 |
| SE gepaart (Tage) | 1,74–1,84 | **0,98–1,08** | 1,03–1,15 | 1,04–1,58 |
| Vorzeichen wie AIPW | 67,5 / 90 / 63,5 / 69,5 % | **84,5 / 99,5 / 58 / 85,5 %** | 66 / 89,5 / 75 / 94 % | 97 / 98 / 88,5 / 95 % |
| Anteil \|z\| > 2 | 13,5 / 28,5 / 5 / 7,5 % | 17 / 67,5 / 4,5 / 17 % | 13 / 26,5 / 9 / 28,5 % | 59,5 / 79 / 27 / 27,5 % |
| Anteil Aktion nach Mittel | 67,5 / 90 / 36,5 / 30,5 % | 84,5 / 99,5 / 42 / 14,5 % | – | – |

- Diff Mittel 1,16 / 2,91 / −0,19 / −1,05 Tage (ohne keyed 1,04 / 2,69 / −0,51 / −1,05) – Mittel kaum verändert, wie erwartet.
- Deutung: Die Kopplung wirkt bei zwei Decodern wie bei den T-Learnern (ρ 0,1 → 0,7, SE fast halbiert). Bei konzept, nach V. und leads
  liegt zd50 als ein Netz vor tlsv; bei nachlegen nicht (58 % AIPW-Vorzeichen, Diff ≈ −0,2 bei SE 1,0, 42 % „weiteres Angebot“ nach
  Mittel) – genau die Abweichungen ohne Signal, die online am meisten kosten (Befund 19.11. 01:05). Erwartung online: konzept / nach V. /
  leads nahe der Regel, Verlust an nachlegen (first_only begrenzt ihn auf den ersten Besuch). Online läuft seit 12:34 (12 Prozesse).

## 2026-11-26 12:25: zd50 ohne Training – Rauschen mit keyed_noise und Online-Test Aufbau F gestartet

- Nutzer (12:22): „Mach erstmal nur das“ – zd50 mit keyed_noise auf Entscheidungsrauschen prüfen, dann online wie der Option-Learner.
- Kopie `models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1_zd50_crn.pkl` (nur params keyed_noise). Ziehzeit gemessen
  (8 Entscheidungszustände, 300 Ziehungen, 1 Thread): ZZ-TF1 6,0 s, zd50 8,3 s je Entscheidung (Faktor 1,4 durch den zweiten Decoder).
- Pipeline `data/bpic17_psp_zd50_online.sh` (tmux psp_zd50_online, Protokoll `zwei_decoder_20261126/online_zd50/fortschritt.log`):
  psp_rauschen auf der Kopie → Arm `zd50_fest300` in `f_zwoelf_seeds.py` (12 Seeds × 200, 300 Ziehungen, keyed_noise, first_only,
  12 Prozesse; Arm auch in f_zwoelf_auswerten.py mit Paaren gegen regel / zztf1_fest100 / tl_fest300 / olsv_fest300 / tlsvk_fest300,
  abweichungen_regel.py, online_sammeln.py eingetragen) → Auswertung, Abweichungen, Register.

## 2026-11-26 12:20: Zwei Decoder zd50 final (Epoche 4) – Zeitproblem gelöst, Leads getroffen, Nachlegen fällt zurück

`zwei_decoder_20261126/pilot_zd50/pruefung_final.md` (Training fertig 11:44, Prüfung 12:15; Modell
`models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1_zd50.pkl`). Werte final (ep3 / ED50 final / ZZ-TF1 / Wahrheit):
- **leads 1,34** (1,55 / 0,12 / −0,03 / **1,32**), Anteil Zustände richtig 0,78; AIPW-Vorzeichen leads 0,695 (ZZ-TF1 0,505).
- **Restzeit-Fehler gezogen −0,20 Tage** (−0,42 / −1,94 / +0,35), CRPS 5,51 (ZZ-TF1 5,53), Abdeckung 80 % 0,83, Restzeit-MAE 8,36,
  DLS 0,425, Suffixlänge-MAE 10,8; Gültigkeit 0,34 / 0,30 je 100 Events (ZZ-TF1 0,68 / 0,47).
- nachlegen 1. Besuch **0,15** (0,39 / 0,82 / 0,12 / 2,11), ab 2. Besuch 2,26 (1,70 / 2,01 / 0,54 / 0,42), konzept 1,40 (2,79), nach V.
  3,27 (2,40); Anteil richtig 0,80 / 0,87 / 0,55 / 0,87 / 0,78.
- Gedächtnis für Angebote Restzeit +0,15 ± 0,07, Events +0,89 (ED50 final +0,82 / 1,96); Lead-Gedächtnis 0,57 (echt 2,83). Nachlegen-
  Zerlegung: Restzeit 0,44 (Simulator 1,55), versendet 0,85 (1,07), storniert 1,06 (1,25), Nachfassen bis Validierung 0,26 (1,92).
- Optionssignal: AIPW-Vorzeichen 0,675 / 0,90 / 0,635 / 0,695, Korrelation der Optionen 0,10–0,19 (ohne keyed_noise), SE ≈ 1,8.
- Validierung je Aufgabe vor dem Training → final: concept 8,57 → 8,97 (steigt ab Epoche 2), case_elapsed 1,71 → 1,71, event_elapsed
  2,61 → 2,44.
- **Ergebnis zd50:** Der getrennte Zeit-Decoder beseitigt die Zeitdrift des Eingabe-Dropouts (−0,20 statt −1,94) bei bester Gültigkeit
  und guter Kalibrierung; der Event-Decoder mit Dropout trifft den Lead-Effekt (erstes TF1-artiges Netz). Nachlegen 1. Besuch und das
  Angebots-Gedächtnis auf der Zeitseite fehlen – sie kamen bei ED50 über den gemeinsamen Decoder; ohne Dropout lernt der Zeit-Decoder
  die Wartezeit nach dem Zusatzangebot nicht. Überschießend weiter: nach V. und nachlegen ab 2. Besuch (online durch first_only entschärft).
  Nicht online getestet. Offene, früher wirksame Hebel (Antwort an den Nutzer 12:00): Option-Learner (8 Netze) mit Suffix-Verlust auf dem
  Zeit-Decoder, beim Ziehen keyed_noise + 300 Ziehungen + first_only. Nutzer: erst auf zd50 warten (12:05).
- Register neu erzeugt (12:16).

## 2026-11-26 11:50: Zwei Decoder zd50 nach Epoche 1–3 – Leads erstmals richtig, Gültigkeit am besten, Restzeit nähert sich; Nachlegen schwächer als ED50

`zwei_decoder_20261126/pilot_zd50/pruefung_ep{1,2,3}.md` (ZZ-TF1 warm, zwei Decoder, Encoder eingefroren, Eingabe-Dropout 0,5 nur im
Event-Decoder; Epoche ≈ 40 min auf der GPU). Vergleich ED50 gleiche Epoche, ZZ-TF1 final, Wahrheit:

| | ZD50 ep1 | ep2 | ep3 | ED50 ep1 / ep3 | ZZ-TF1 | Wahrheit |
|---|---|---|---|---|---|---|
| Gedächtnis Angebote: Restzeit | +0,05 | +0,15 | +0,12 | +0,71 / +0,49 | −0,01 | – |
| Gedächtnis Angebote: Events mehr | 1,05 | 1,39 | 1,17 | 1,62 / 1,74 | 0,98 | – |
| Lead-Gedächtnis (echt 2,83) | 0,41 | 0,51 | 0,62 | 0,54 / 0,41 | 0,21 | – |
| konzept | 1,59 | 1,18 | 1,44 | 1,43 / 1,43 | 1,36 | 2,79 |
| nach V. | 4,09 | 3,59 | 3,71 | 2,34 / 3,78 | 2,29 | 2,40 |
| nachlegen 1. Besuch | 0,32 | 0,31 | 0,39 | 0,54 / 0,60 | 0,12 | 2,11 |
| nachlegen ab 2. Besuch | 1,48 | 2,21 | 1,70 | 2,21 / 1,68 | 0,54 | 0,42 |
| **leads** | 0,64 | 0,84 | **1,55** | −0,59 / −0,20 | −0,03 | **1,32** |
| Anteil Zustände richtig leads | 0,67 | 0,70 | 0,72 | 0,40 / 0,52 | 0,52 | – |
| Restzeit-Fehler gezogen (Tage) | −1,15 | −1,09 | **−0,42** | −1,74 / −2,17 | +0,35 | 0 |
| Verstöße je 100 Events | **0,35 / 0,27** | 0,34 / 0,28 | 0,32 / 0,29 | 0,74 / 0,55 | 0,68 / 0,47 | – |
| DLS / Suffixlänge-MAE | 0,428 / 10,0 | 0,427 / 10,2 | 0,423 / 10,9 | 0,427 / 9,9 | 0,411 / 11,4 | – |
| CRPS / Abdeckung 80 % | 5,51 / 0,80 | 5,57 / 0,80 | 5,53 / 0,81 | 5,63 / 5,77 | 5,53 / 0,80 | – |

- Nachlegen-Zerlegung (extra − senden): Restzeit 0,41 / 0,42 / 0,45 (Simulator 1,55; ED50 ep3 1,07), versendet 0,85 / 0,83 / 0,94
  (1,07), Nachfassen bis Validierung 0,14 / 0,09 / 0,24 (1,92) → die Zeit zwischen Nachfassen und Validierung, in der der echte
  Effekt liegt, erzeugt der getrennte Zeit-Decoder nicht.
- Optionssignal: AIPW-Vorzeichen leads 0,61 / 0,59 / 0,69 (ZZ-TF1 0,505, ED50 0,425–0,54), sonst wie ED50; Korrelation der Optionen
  0,09–0,21, SE unverändert.
- Validierung je Aufgabe (vor dem Training → ep1 → ep2 → ep3): concept 8,57 / 8,38 / 8,69 / 8,87, case_elapsed 1,71 / 1,79 / 1,85 /
  1,71, event_elapsed 2,61 / 2,44 / 2,43 / 2,43 → Event-Verlust steigt nach Epoche 1 (wie ED25 / ED50), Zeitverlust sinkt.
- Deutung: Getrennte Zeit-Decoder verhindern die Zeitdrift weitgehend (Epoche 3 −0,42 statt −2,17) und die Gültigkeit ist die beste
  aller TF1-artigen Netze. Leads sind zum ersten Mal in der richtigen Größe (1,55 gegen 1,32). Das Angebots-Gedächtnis und der
  Nachlegen-Effekt kamen bei ED50 aber großenteils über die Zeitseite des gemeinsamen Decoders: hier reagiert der Event-Decoder etwas
  (mehr Events), der Zeit-Decoder kaum. nach V. und nachlegen ab 2. Besuch überschießen weiter. Epoche 4 läuft, Prüfung am Ende ≈ 12:30.

## 2026-11-26 08:55: Zwei Decoder – Anschlüsse angewendet, Tests und Rauchtest bestanden, Pilot zd50 läuft

- 08:40 `anschluesse.py anwenden` (14 / 14 Stellen; Stand vorher in `zwei_decoder_20261126/sicherung/*.bak`, md5 in md5.txt).
  `test_anschluesse.py` 5 / 5: Zeit-Decoder-Kopie mit gleichen Masken zieht bitgenau wie ZZ-TF1 (8 Zustände, 11.291 Suffixe, auch
  mit keyed_noise), eigene Masken andere Werte bei gleicher Form, PSPModel.save / load und _load_net geben TwoDecoderNet mit gleichen
  Ziehungen / Gewichten. `rollout_cf_20261123/test_rollout.py vergleich`: GLEICH (bitgenau) – bestehende Modelle unverändert.
- Rauchtest 1. Versuch gescheitert (Testskript): 500 Fälle → kleineres Vokabular (59 statt 68 Aktivitäten), strenger Warmstart aus
  ZZ-TF1 passt nicht. Mit `--vocab-from` ZZ-TF1 (08:44) **bestanden** (8 / 8, `rauchtest.log`): A (frozen) Encoder und ungenutzte
  Zeitköpfe des Event-Decoders unverändert, beide LSTMs gelernt; B (event, Dropout 0,25 / 0,1) Encoder gelernt, beide Masken-Vektoren;
  Laden aus last.pt gleich. Validierung je Aufgabe wird geschrieben (A vorher / nachher: concept 8,50 / 8,75, case_elapsed 1,54 / 1,48,
  event_elapsed 2,22 / 2,12). Suffixgüte läuft (40 × 10, Werte ohne Aussage). Pilot ist nicht betroffen (alle Fälle, wie ED25 / ED50).
- 08:52 Pilot zd50 gestartet (tmux psp_zd50, Log `data/PSP_real_alle_s60_normal_zaehler_zeit_tf1_zd50.log`; Begleiter tmux
  psp_zd50_begleiter → `zwei_decoder_20261126/pilot_zd50/`). 09:07 Validierung vor dem Training: concept 8,573, case_elapsed 1,710,
  event_elapsed 2,612 (gesamt 12,895 ≈ ZZ-TF1 12,87). Der Zeit-Decoder trägt eine ungenutzte Kopie des Masken-Vektors (19 Gewichte, ohne
  Gradient bei time_input_dropout 0).

## 2026-11-26 08:30: Pilot zwei Decoder zd50 freigegeben – Kette aus Anschlüssen, Tests, Rauchtest und Pilot gestartet

- Nutzer „okay“ (08:28) zum Vorschlag: warm aus ZZ-TF1, `--two-decoders frozen` (Encoder eingefroren), `--input-dropout 0.5` nur im
  Event-Decoder, Zeit-Decoder ohne Dropout, TF 1, alle Fälle, 4 Epochen, GPU (`data/bpic17_psp_zwei_decoder.sh zd50 …`). Erfolg:
  Gedächtnis / Nachlegen-Effekt wie ED50 final (+0,82 / 0,82) bei gezogener Restzeit nahe ZZ-TF1 (Fehler +0,35; ED50 −1,94).
- Kette `zwei_decoder_20261126/kette.sh` (tmux zd_kette, Protokoll kette.log, Ende kette.fertig = ok | abbruch): wartet auf das
  Ende der Pipeline „ein Modell“ und aller Prozesse, die psp_model importieren → `anschluesse.py anwenden` → `test_anschluesse.py`
  und `test_rollout.py vergleich` (schlägt einer fehl: Dateien aus sicherung/ zurück) → `rauchtest.sh gpu` (schlägt er fehl: kein
  Pilot) → ≥ 24 GB frei → Pilot (tmux psp_zd50) und Begleiter `begleiter_zd.py zd50` (tmux psp_zd50_begleiter; Prüfreihe wie
  ED25 / ED50 nach Epoche 1, 2, 3 und am Ende, Ergebnisse `zwei_decoder_20261126/pilot_zd50/pruefung_*.md`).

## 2026-11-26 08:20: Kontrolle ED0 und ED50 final – das Angebots-Gedächtnis kommt vom Eingabe-Dropout, die Zeitdrift zum Teil vom Neustart

`eingabe_dropout_20261125/pilot_ed0/pruefung_ep1.md` (ZZ-TF1 warm + 1 Epoche TF 1 ohne Dropout, sonst wie ED25) und
`pilot_ed50/pruefung_final.md` (Epoche 4). Alle drei Läufe samt Prüfreihen fertig (ED25 02:24 / 03:37, ED50 04:55 / 05:26,
ED0 05:38 / 06:08).

| | ZZ-TF1 | ED0 ep1 | ED25 ep1 | ED25 final | ED50 ep1 | ED50 final | Wahrheit |
|---|---|---|---|---|---|---|---|
| Gedächtnis für Angebote (± ≈ 0,08) | −0,01 | **+0,03** | **+0,66** | +0,21 | +0,71 | **+0,82** | – |
| Lead-Gedächtnis (echt 2,83) | 0,21 | 0,43 | 0,48 | 0,38 | 0,54 | 0,58 | – |
| konzept | 1,36 | 1,62 | 1,43 | 1,56 | 1,43 | 1,65 | 2,79 |
| nach V. | 2,29 | 2,39 | 2,43 | 3,26 | 2,34 | 4,56 | 2,40 |
| nachlegen 1. Besuch | 0,12 | 0,07 | 0,28 | 0,34 | 0,54 | **0,82** | 2,11 |
| nachlegen ab 2. Besuch | 0,54 | 1,28 | 1,55 | 1,52 | 2,21 | 2,01 | 0,42 |
| leads | −0,03 | 0,23 | −0,35 | 0,09 | −0,59 | 0,12 | 1,32 |
| Nachlegen-Zerlegung Restzeit (Sim. 1,55) | 0,34 | 0,38 | 0,59 | 0,69 | 1,01 | 1,29 | – |
| Restzeit-Fehler gezogen (Tage) | +0,35 | **−0,62** | −0,86 | −1,31 | −1,74 | −1,94 | 0 |
| Verstöße je 100 Events (zwischen / innerhalb) | 0,68 / 0,47 | 0,52 / 0,36 | 0,71 / 0,54 | 0,38 / 0,34 | 0,74 / 0,66 | 0,50 / 0,47 | – |
| DLS / Suffixlänge-MAE | 0,411 / 11,4 | 0,423 / 11,2 | 0,426 / 10,3 | 0,428 / 10,3 | 0,427 / 9,9 | 0,426 / 9,8 | – |

- **Kontrolle:** Eine Epoche ohne Dropout bringt kein Angebots-Gedächtnis (+0,03 gegen +0,66 / +0,71) und keinen Nachlegen-Effekt
  (0,07) → der Sprung in Epoche 1 kommt vom Eingabe-Dropout, nicht vom Neustart von Optimierer / GradNorm. Kürzere Suffixlängen-MAE
  ebenfalls Dropout-Effekt.
- **Zeitseite:** Schon der Neustart allein verschiebt die gezogene Restzeit um ≈ −1 Tag (+0,35 → −0,62); Dropout fügt in Epoche 1
  wenig hinzu (−0,86), in weiteren Epochen aber mehr (ED50 bis −2,2). Gültigkeit wird auch ohne Dropout besser (0,52 / 0,36).
  Validierungsverlust ED0 13,12 (ED25 ep1 12,19, ED50 ep1 11,85) – wegen der GradNorm-Gewichte nur bedingt vergleichbar.
- **ED50 final:** stärkstes Gedächtnis und größter Nachlegen-Effekt aller TF1-artigen Netze (0,82, 39 % der Wahrheit; Anteil Zustände
  richtig 0,78 / 0,90 / 0,67 / 0,83 / 0,57), aber nach V. (4,56 gegen 2,40) und nachlegen ab 2. Besuch (2,01 gegen 0,42) überschießen,
  leads ohne Effekt, Restzeit −1,9 Tage zu kurz. Verlauf des Gedächtnisses nicht gleichmäßig (0,71 / 0,61 / 0,49 / 0,82).
- Deutung: Eingabe-Dropout ist der erste Hebel, der unter TF 1 nachweislich Prefix-Information in die Optionswirkung bringt, ohne
  die Gültigkeit zu verlieren; die Zeitseite leidet. Das spricht für die zwei Decoder (Dropout nur im Event-Decoder, Zeit-Decoder
  getrennt). Anschlüsse werden angewendet, sobald `online_konformanz.py dlz_*` der Sitzung „ein Modell“ fertig ist (08:15: 44 / 48
  Läufe, danach wahlen.py), dann Tests und Rauchtest.

## 2026-11-27 10:15: sw0sv-Hülle im BPIC17-Simulator (Durchlaufzeit, Aufbau F) – schlechter als die Bank

- Nutzer: „und dieses Netz nun, bei der Durchlaufzeit an diesen 4 Punkten? Also dort, wo +2,6 Tage das Optimum war“. Arm olsw0sv_fest300
  (Hülle option_learner_k3x4sw0sv_schlank_crn.pkl, 300 Ziehungen, first_only; Aufsatz `ein_modell_20261125/bpic17_dlz/olsw0sv_f.py`,
  f_zwoelf_seeds.py unverändert, weil zdsvtd darin lief), 12 Seeds, 01:00–06:04.
- **Ergebnis: 22,29 Tage, gegen die Bank −1,04 ± 0,49 (langsamer); Regel 3,67 ± 0,49 schneller, tlsvk 3,64 ± 0,39, olsv 3,50 ± 0,47,
  olsw0 3,12 ± 0,55.** Angebote je Fall 1,99 (Regel 1,26). Abweichungen von der Regel: nachlegen 61 %, konzept 52 %, nach V. 69 %,
  leads 20 % (olsv 2 / 0 / 2 / 0 %, tlsvk 4 / 0 / 3 / 1 %).
- Deutung: Die Netze tragen das Weltwissen des Simulators v3 (dort ist z. B. bearbeiten an konzept ≥ 11k und weiter an nach V. für Auto/
  Ablösung schneller, Effekte, die es im BPIC17-Simulator nicht gibt; dort ist die Regel je Fall optimal). Das ist ein Übertragungstest
  zwischen zwei Welten, kein Test „ein Modell, zwei Ziele“ in derselben Welt; der fällt im v3-Simulator aus (Eintrag 01:00).
- Folgerung: Ein Modell gilt nur für die Welt, aus deren Log es gelernt hat. Für die BPIC17-Durchlaufzeit bleiben tlsvk / olsv / olsvcf.
  Register: online_sammeln.py um olsw0sv_fest300 ergänzt, f_zwoelf_auswerten.py um Arm und Paare (Sicherung in bpic17_dlz/).

## 2026-11-27 01:00: Ein Modell, Schritt 2 fertig – Suffix-Verlust behebt den Zeitversatz, konformanz_sw0sv bestes PSP (76,8 %), DLZ-Bewertung nur = Regel

- Training 08:54–20:18 (8 Netze nacheinander). Gezogene gegen echte Restzeit je Netz nach dem Training (letzte Epoche): Versatz ≤ 0,6 Tage
  überall (nachlegen weiteres 19,26 / 19,55, senden 20,11 / 20,09; vorher im Rauchtest 19,67 / 21,36). Val-Verlust praktisch unverändert.
- Online (Simulator v3, 12 × 200, 300 Ziehungen), DLZ / konform / Abweichungen:
  **konformanz_sw0sv 20,20 / 76,8 % / 0,517**; dlz_sw0sv 20,89 / 50,8 % / 1,089; zum Vergleich konformanz_sw0 20,64 / 75,9 % / 0,522,
  cf_rueckwaerts 19,61 / 76,4 % / 0,536, dlz_sw0 21,85 / 38,1 %, regel 20,84 / 72,0 %, bank 20,45 / 65,4 %, orakel_dlz 19,27 / 71,9 %.
- **Konformität: konformanz_sw0sv ist das beste PSP bisher** – gegen Regel +4,8 ± 0,9 pp, gegen sw0 +0,9 ± 0,9 (n.s.), gegen Forest rückwärts
  +0,4 ± 0,9 (n.s., gleichauf). Der Suffix-Verlust hat die Konformitäts-Entscheidungen also nicht beschädigt. Nebenbei 0,64 ± 0,36 Tage
  schneller als die Regel.
- **Durchlaufzeit: dlz_sw0sv 0,96 ± 0,41 Tage besser als dlz_sw0**, aber nur gleichauf mit Regel (−0,05 ± 0,52) und tlsvk (−0,07 ± 0,52),
  gegen die Bank −0,44 ± 0,59 (n.s.), Orakel 1,61 ± 0,60 schneller. Mittlerer Optionsunterschied bei nachlegen 1,40 → 0,13 Tage (Versatz weg),
  aber die Wahl trennt die Teilgruppen nicht: Nachlegen in < 0,84 d 55 % (richtig 0), in 0,84–1,71 d 54 % (richtig: ja). nach V. Ziel Auto/
  Ablösung 99 % richtig, nach V. „keine“ 51 % falsch, leads 27 / 15 % falsch. Wie DLZ-Ziel 0,62, wie Konformitäts-Ziel 0,61.
- **Auffällig: dieselbe Hülle ist nach der Konformität bewertet schneller (20,20) als nach der Durchlaufzeit bewertet (20,89; Abstand
  0,68 ± 0,51).** Die Event-Seite trägt Signal (die Ziele sind zu 7/9 einig), die Zeit-Bewertung ist trotz behobenem Mittelwert-Versatz
  zu verrauscht bzw. fallweise nicht getroffen.
- Folgerung: Ein Modell für beide Ziele ist damit näher (dieselbe Hülle: bestes PSP bei der Konformität, nach Konformität sogar schneller
  als die Regel), aber die Durchlaufzeit-Bewertung aus den gezogenen Zeiten nutzt das Wissen der Netze nicht.

## 2026-11-26 09:00: Ein Modell, Schritt 2 aufgesetzt – sw0-Netze + Suffix-Verlust (olsv-Rezept Stufe B)

- Nutzer: „ja, setz das auf“ nach dem Hinweis, dass olsv ohne Kalibrierung auskam: beim Option-Learner ist jedes Netz eine Gruppe
  (Punkt, Option), die Verschiebung, die der Suffix-Verlust je Netz lernt, wirkt wie eine Kalibrierung je Gruppe. Den Konformitätsnetzen
  fehlt genau diese Stufe B.
- Pipeline `data/bpic17_psp_ein_modell_sv.sh` (Ordner `ein_modell_20261125/suffix_verlust/`): 8 Netze k3x4sw0sv_<kurz>, warm von
  k3x4sw0 (Statik-Abbildung mitgeladen, geprüft), alle Gewichte, GradNorm, LR 3e-5, --sequence-loss ohne Kalibrierung, v3-Log ×4,
  Aktion 3 / Referenz 2 Epochen (≈ so viele Schritte wie olsv mit 10 / 5 auf dem echten Log), eine zur Zeit (≈ 12 GB GPU), nachlegen zuerst.
  Danach Hülle option_learner_k3x4sw0sv_schlank_crn.pkl, online dlz_sw0sv + konformanz_sw0sv (dieselbe Hülle, beide Bewertungen).
- Rauchtest (2.000 Fälle, nachlegen weiteres, 1 Epoche): läuft, Statik-Abbildung geladen (|W| 0,025, Änderung 3e-5); erster Suffix-Verlust
  zeigt den Versatz: gezogene Restzeit 19,67 statt echt 21,36 Tage.
- Vorbehalt: der Suffix-Verlust ändert auch das Decoder-LSTM → die Konformitäts-Entscheidungen können sich verschieben (deshalb beide Arme).

## 2026-11-26 08:40: Ein Modell für beide Ziele – fertig (48 Läufe): Konformitätsnetze taugen nicht für die Durchlaufzeit

Simulator v3, Aufbau F, 12 × 200 (Zwischenstand 08:20, endgültig 08:37). Mittel je Arm (DLZ Tage / konform / Abweichungen):
bank 20,45 / 65,4 % / 0,666; regel 20,84 / 72,0 % / 0,586; **orakel_dlz 19,27 / 71,9 % / 0,583**; konformanz_sw0 20,64 / 75,9 % / 0,522;
cf_rueckwaerts 19,61 / 76,4 % / 0,536; **dlz_sw0 21,85 / 38,1 % / 1,493**; dlz_ol300 21,88 / 36,0 % / 1,580; dlz_tlsvk 20,82 / 71,3 % / 0,614.

- **dlz_sw0 ist katastrophal:** gegen die Bank 1,40 ± 0,43 Tage langsamer und 27 pp weniger konform; gegen dieselben Netze mit
  Konformitäts-Bewertung (konformanz_sw0) 1,21 ± 0,33 Tage langsamer. dlz_ol300 genauso (gegen dlz_sw0 +0,04 ± 0,32 Tage) → **nicht sw0
  ist schuld, sondern die Zeitseite der Konformitätsnetze.**
- Ursache fast ganz angebot_nachlegen: die Netze sagen für „weiteres Angebot“ im Mittel 1,4 Tage (sw0) bzw. 1,1 Tage (ol300) kürzere
  Durchlaufzeit voraus als für „senden“ und legen beim ersten Besuch in 87–89 % nach – auch in der großen Gruppe < 0,84 Tage (1.670 Fälle),
  wo Nachlegen laut Wahrheit +1,19 Tage und +0,84 Abweichungen kostet. Das ist der bekannte Versatz je Netz: jedes Options-Netz hat eigene
  Zeitfehler, und die k3x4ol-Netze wurden ohne Suffix-Verlust und ohne Kalibrierung trainiert (für die Konformität waren die Zeiten egal).
- Wahlen wie das DLZ-Ziel: dlz_sw0 0,55, dlz_ol300 0,54, dlz_tlsvk 0,75, Regel 0,76, orakel_dlz 0,97 (wahlen.md).
- dlz_tlsvk (BPIC17-Modell, kennt die Effekte nicht) entscheidet fast wie die Regel (nachlegen 98 % senden, konzept 100 % annehmen) →
  DLZ wie die Regel (Abstand 0,02 ± 0,34), gegen die Bank 0,37 ± 0,45 langsamer (n.s.); orakel_dlz 1,55 ± 0,31 schneller als dlz_tlsvk.
- **Spielraum:** orakel_dlz 1,18 ± 0,32 Tage schneller als die Bank und 1,57 ± 0,29 schneller als die Regel, bei gleicher Konformität wie die
  Regel. Auch der Konformitäts-Forest cf_rueckwaerts ist 0,84 Tage schneller als die Bank (Ziele zu 7/9 einig).
- Folgerung: Mit den jetzigen Netzen ist es kein Modell für beide Ziele – die Event-Seite trägt die Konformität, die Zeit-Seite ist
  zwischen den Options-Netzen verzerrt. Naheliegende Reparatur (nicht freigegeben): die sw0-Netze zusätzlich mit Suffix-Verlust bzw.
  Kalibrierung je (Punkt, Option) auf dem v3-Log nachtrainieren und beide Bewertungen erneut testen.

## 2026-11-26 03:55: Eingabe-Dropout ED50 Epoche 3 – Gedächtnis hält besser als bei ED25, Restzeit weiter zu kurz; ED0 läuft

`eingabe_dropout_20261125/pilot_ed50/pruefung_ep3.md` (Verlauf ED50 ep1 → ep2 → ep3; Wahrheit in Klammern):
- Gedächtnis für Angebote +0,71 → +0,61 → **+0,49 ± 0,08** (ED25 zur selben Epoche +0,32); Lead-Gedächtnis 0,41 (echt 2,83).
- Wahrheit: konzept 1,43 (2,79), nach V. 3,78 (2,40, überschießend), nachlegen 1. Besuch 0,54 → 0,35 → **0,60** (2,11), ab 2. Besuch
  1,68 (0,42), leads −0,20 (1,32); Anteil richtig 0,80 / 0,92 / 0,63 / 0,75 / 0,52. Nachlegen-Zerlegung Restzeit 1,07 (Simulator
  1,55), versendet 0,58 (1,07), Nachfassen bis Validierung 0,27 (1,92).
- Optionssignal: AIPW-Vorzeichen 0,80 / 0,95 / 0,595 / 0,48, Korrelation der Optionen 0,07–0,19, SE ≈ 1,9.
- Suffixgüte: DLS 0,427, Suffixlänge-MAE 9,9, Restzeit-MAE 8,08, CRPS 5,77, Abdeckung 0,82, **Restzeit-Fehler −2,17** (ep1 −1,74,
  ep2 −2,02); Gültigkeit 0,55 / 0,48 je 100 Events. Validierungsverlust 11,85 / 12,56 / 12,45.
- Deutung: Mit Anteil 0,5 bleibt mehr Gedächtnis als mit 0,25, der Nachlegen-Effekt am ersten Besuch ist der größte unter den
  TF1-artigen Netzen, aber weit unter der Wahrheit; der Fehler der Zeitseite wächst weiter. ED0 (Kontrolle) läuft seit 03:39.

## 2026-11-26 03:40: Eingabe-Dropout ED25 final (Epoche 4) – Lauf abgeschlossen, Gedächtnis fast weg

`eingabe_dropout_20261125/pilot_ed25/pruefung_final.md` (Verlauf ep1 → ep2 → ep3 → final; ZZ-TF1 final / Wahrheit):
- Gedächtnis für Angebote +0,66 → +0,41 → +0,32 → **+0,21 ± 0,07** (ZZ-TF1 −0,01); Lead-Gedächtnis 0,38 (echt 2,83).
- Wahrheit: konzept 1,56 (2,79), nach V. 3,26 (2,40), nachlegen 1. Besuch **0,34** (2,11), ab 2. Besuch 1,52 (0,42), leads 0,09
  (1,32); Anteil richtig 0,82 / 0,92 / 0,62 / 0,75 / 0,52. Nachlegen-Zerlegung Restzeit 0,69 (Simulator 1,55), versendet 0,76 (1,07),
  Nachfassen bis Validierung 0,31 (1,92).
- Optionssignal: AIPW-Vorzeichen 0,705 / 0,965 / 0,565 / 0,595, Korrelation der Optionen 0,09–0,16, SE ≈ 1,8.
- Suffixgüte: DLS 0,428, Schritt 1 0,884, Suffixlänge-MAE 10,3, Restzeit-MAE 8,21, CRPS 5,64, Abdeckung 0,81, Restzeit-Fehler −1,31
  (ZZ-TF1 +0,35); Gültigkeit **0,38 / 0,34** je 100 Events (bester TF1-artiger Wert nach den RCT-Netzen; ZZ-TF1 0,68 / 0,47).
  Validierungsverlust 12,74.
- Ergebnis ED25: Eingabe-Dropout 0,25 verbessert die Event-Seite dauerhaft, aber das Optionssignal bleibt auf ZZ-TF1-Niveau; der
  Gedächtnis-Sprung nach Epoche 1 baut sich in drei weiteren Epochen fast ganz ab. ED50 Epoche 3 in Prüfung, ED0 wartet auf Speicher.

## 2026-11-26 03:10: Eingabe-Dropout ED25 ep3 / ED50 ep2 – Gedächtnis schwindet mit den Epochen, Validierungsverlust steigt

`eingabe_dropout_20261125/pilot_ed25/pruefung_ep3.md` und `pilot_ed50/pruefung_ep2.md` (Werte ED25 ep3 | ED50 ep2, in Klammern
frühere Stände ED25 ep1 → ep2 bzw. ED50 ep1; ZZ-TF1 final zum Vergleich):
- Gedächtnis für Angebote: ED25 **+0,32 ± 0,08** (+0,66 → +0,41) | ED50 **+0,61 ± 0,08** (+0,71); ZZ-TF1 −0,01. Lead-Gedächtnis
  0,37 | 0,38 (0,48 → 0,54 | 0,54; echt 2,83).
- Wahrheit (Vorteil Regel-Option; wahr in Klammern): konzept 1,73 | 1,45 (2,79), nach V. 2,83 | 2,79 (2,40), nachlegen 1. Besuch
  **0,18 | 0,35** (2,11; ED50 ep1 0,54), ab 2. Besuch 1,38 | 2,37 (0,42, überschießend), leads −0,02 | −0,15 (1,32). Anteil richtig
  0,88 / 0,93 / 0,58 / 0,63 / 0,60 | 0,77 / 0,92 / 0,53 / 0,73 / 0,53. Nachlegen-Zerlegung Restzeit 0,72 | 1,14 (Simulator 1,55),
  versendet 0,85 | 0,53 (1,07), Nachfassen bis Validierung 0,48 | 0,39 (1,92).
- Optionssignal: AIPW-Vorzeichen 0,755 / 0,965 / 0,555 / 0,585 | 0,705 / 0,92 / 0,61 / 0,455; Korrelation der Optionen 0,08–0,20,
  SE gepaart ≈ 1,85–1,95 (unverändert).
- Suffixgüte: DLS 0,430 | 0,428 (ZZ-TF1 0,411), Suffixlänge-MAE 10,3 | 9,8 (11,4), Restzeit-MAE 8,23 | 8,05 (8,50), CRPS 5,60 |
  5,73 (5,53), Abdeckung 80 % 0,81 | 0,78; **Restzeit gezogen 13,2 | 12,3 gegen echt 14,3 (Fehler −1,11 | −2,02**; ZZ-TF1 +0,35).
  Gültigkeit 0,44 / 0,36 | 0,57 / 0,49 Verstöße je 100 Events (ZZ-TF1 0,68 / 0,47).
- Validierungsverlust je Epoche: ED25 12,19 / 12,49 / 12,68 / 12,74 (ep4 = final), ED50 11,85 / 12,56 – steigt nach Epoche 1
  (ZZ-TF1 letzte Epoche 12,87).
- Deutung: Der Gewinn kommt fast ganz in Epoche 1. Danach geht das Angebots-Gedächtnis zurück, die Fernpunkte bleiben klein
  (nachlegen 1. Besuch, leads weit unter der Wahrheit), und die Zeitseite driftet bei ED50 weiter zu kurz. Event-Seite (DLS, Gültigkeit)
  wird dagegen weiter besser. Ob der Sprung in Epoche 1 am Dropout liegt oder am Neustart von Optimierer / GradNorm, klärt ED0
  (wartet seit 02:24 auf ≥ 24 GB frei; daneben läuft `online_konformanz.py dlz_*` der Sitzung „ein Modell“ mit 7 Arbeitern).

## 2026-11-26 01:00: Zwei Decoder (Event / Zeit) umgesetzt und auf Netzebene geprüft – Anschlüsse vorbereitet

- Anlass (Nutzer: „ja, fang mit den zwei Decodern an“): Gradienten-Zerlegung (11-24) und sw0 / Hebel b zeigen, dass der Zeitverlust den
  gemeinsamen Decoder bestimmt; wird er abgeschnitten, verlieren die Zeiten ihren Zustand (olhb). Eingabe-Dropout bringt Gedächtnis,
  aber die gezogenen Restzeiten driften (ED25 / ED50). Zwei Decoder geben jeder Aufgabe einen eigenen rekurrenten Zustand. Bisher nie
  probiert (befunde, Ideenliste, Gedächtnis).
- Code `estimators/zwei_decoder.py` (neu, keine geteilte Datei geändert): `attach_time_decoder(net)` legt nach dem Warmstart eine Kopie
  des Decoders als Zeit-Decoder an (eigene Embeddings, LSTM, Zähler-Gewichte, Köpfe), das Netz wird `TwoDecoderNet` (Unterklasse:
  forward für Training / Validierung, inference fürs Ziehen, time_prediction = Zeitköpfe des Zeit-Decoders zum gezogenen Event).
  Encoder-Zustand geht ohne Gradient in den Zeit-Decoder; Encoder eingefroren („frozen“) oder nur über den Event-Verlust („event“).
  `two_decoder_groups` (Event-Decoder ohne Zeitköpfe / Zeit-Decoder ohne Event-Köpfe), `two_decoder_trainer` (Verluste wie das
  Original, feste Aufgabengewichte statt GradNorm, Gradienten und Clipping je Decoder, Validierung je Aufgabe, einmal vor dem
  Training). Eingabe-Dropout je Decoder (input_dropout / time_input_dropout). Loss Attenuation, MC-Dropout-Masken (eigene je
  Decoder) und gezogene Suffixe mit Event und Zeit je Schritt bleiben.
- Prüfungen auf Netzebene `zwei_decoder_20261126/test_zwei_decoder.py/.log` (ZZ-TF1, 64 Proben × 60 Schritte): **24 / 24** – mit
  gleichen Masken bitgenau wie ZZ-TF1 (Training TF 1 und 0,5, Validierung, inference über 8 Schritte samt Zeitköpfen); eigene Masken:
  Events bitgenau, Zeiten anders; Event-Verlust erreicht nur den Event-Decoder (+ Encoder bei „event“), Zeitverlust nur den
  Zeit-Decoder; ein Trainerschritt ändert genau die vorgesehenen Gewichte; Eingabe-Dropout je Decoder unabhängig, Validierung
  maskiert nie; Checkpoint und pickle laden. Gewichte: Event-Decoder 558.604, Zeit-Decoder 542.804, eingefroren 570.337.
- Anschlüsse in psp_model.py (fit, _load_net, draw_cases / _keyed_draw über `_time_heads`) und train_psp_real.py (`--two-decoders
  [frozen|event]`, `--time-input-dropout`) als `zwei_decoder_20261126/anschluesse.py` vorbereitet (alle 14 Stellen eindeutig), werden
  erst angewendet, wenn ED25 / ED50 / ED0 samt Prüfreihen fertig sind (die importieren laufend psp_model). Danach: `test_anschluesse.py`
  (Ziehen mit Zeit-Decoder-Kopie bitgenau wie ZZ-TF1, auch keyed_noise; Speichern / Laden), `rollout_cf_20261123/test_rollout.py
  vergleich` (Hülle k3x4ol unverändert), Rauchtest `rauchtest.sh` (500 Fälle, 1 Epoche, frozen und event + Eingabe-Dropout).
  Pilot braucht ein eigenes OK.

## 2026-11-26 00:30: Eingabe-Dropout ED50 (Anteil 0,5) nach Epoche 1 – Nachlegen am weitesten, Restzeit noch kürzer

`eingabe_dropout_20261125/pilot_ed50/pruefung_ep1.md` (Werte ED50 ep1, in Klammern ED25 ep1 / ZZ-TF1 final):
- Gedächtnis für Angebote **+0,71 ± 0,06** (+0,66 / −0,01), Lead-Gedächtnis 0,54 (0,48 / 0,21; echt 2,83).
- Wahrheit: konzept 1,43 (1,43 / 1,36; wahr 2,79), nach V. 2,34 (2,43 / 2,29; wahr 2,40), **nachlegen 1. Besuch 0,54** (0,28 / 0,12;
  wahr 2,11), ab 2. Besuch 2,21 (1,55 / 0,54; wahr 0,42 → überschießend), leads −0,59 (−0,35 / −0,03; wahr 1,32); Anteil richtig
  0,83 / 0,95 / 0,55 / 0,82 / 0,40. Nachlegen-Zerlegung Restzeit **1,01** (0,59 / 0,34; Simulator 1,55), aber versendet 0,27 (0,67 /
  0,55; 1,07) → der Restzeit-Unterschied kommt nicht über mehr versendete Angebote.
- Optionssignal: AIPW-Vorzeichen 0,77 / 0,95 / 0,62 / 0,425, Korrelation der Optionen 0,11–0,23, SE ≈ 1,74.
- Suffixgüte: DLS 0,427, Suffixlänge-MAE **9,87** (10,29 / 11,39), Restzeit-MAE 8,10, **Restzeit gezogen 12,60 gegen echt 14,34
  (Fehler −1,74**; ED25 ep1 −0,86, ep2 −1,37), CRPS 5,63, Abdeckung 0,785; Gültigkeit 0,74 / 0,66 je 100 Events.
  Validierungsverlust 11,85 (ED25 ep1 12,19, ZZ-TF1 12,87).
- Deutung: mehr Dropout → stärkeres Gedächtnis und Nachlegen-Effekt näher an der Wahrheit, aber Leads schlechter, zweiter
  Nachlegen-Besuch überschießt und die gezogenen Restzeiten werden mit Anteil und Epochen kürzer (Zeitseite). Leads bleiben bei
  allen Varianten ohne Effekt.

## 2026-11-26 00:00: Eingabe-Dropout ED25 nach Epoche 2 – Gedächtnis geht teils zurück, Abläufe besser, Restzeit zu kurz

`eingabe_dropout_20261125/pilot_ed25/pruefung_ep2.md` (Werte ep2, in Klammern ep1 / ZZ-TF1 final):
- Gedächtnis für Angebote **+0,41 ± 0,06** (+0,66 / −0,01), Lead-Gedächtnis 0,54 (0,48 / 0,21; echt 2,83).
- Wahrheit (Vorteil Regel-Option): konzept 1,59 (1,43 / 1,36; wahr 2,79), nach V. 2,44 (2,43 / 2,29; wahr 2,40), nachlegen 1. Besuch
  0,14 (0,28 / 0,12; wahr 2,11), ab 2. Besuch 0,87 (1,55 / 0,54; wahr 0,42), leads −0,11 (−0,35 / −0,03; wahr 1,32); Anteil richtig
  0,83 / 0,90 / 0,52 / 0,57 / 0,53. Nachlegen-Zerlegung Restzeit 0,71 (0,59 / 0,34; Simulator 1,55), versendet 0,78 (0,67 / 0,55; 1,07).
- Optionssignal: AIPW-Vorzeichen 0,78 / 0,935 / 0,565 / 0,46; Korrelation der Optionen 0,09–0,18 (ep1 0,10–0,23), SE ≈ 1,75.
- Suffixgüte: DLS 0,430 (0,426 / 0,411), Schritt 1 0,881, Suffixlänge-MAE 10,3 (11,4), Restzeit-MAE 8,08 (8,19 / 8,50), aber
  **Restzeit gezogen 12,96 gegen echt 14,34 (Fehler −1,37; ep1 −0,86, ZZ-TF1 +0,35)**, CRPS 5,59 (5,53), Abdeckung 80 % 0,79.
  Gültigkeit 0,51 / 0,36 Verstöße je 100 Events (0,71 / 0,54; ZZ-TF1 0,68 / 0,47). Validierungsverlust 12,49 (ep1 12,19).
- Deutung: Event-Seite wird weiter besser (DLS, Gültigkeit), das Gedächtnis für Angebote bleibt, aber schwächer; Fernpunkte (nachlegen
  1. Besuch, leads) wieder auf ZZ-TF1-Niveau; die gezogenen Restzeiten werden kürzer (Zeitseite driftet). Kontrolle ED0 und ED50
  stehen aus.

## 2026-11-25 22:45: Eingabe-Dropout ED25 nach Epoche 1 – Angebots-Gedächtnis entsteht, Suffixgüte und Gültigkeit bleiben

Prüfreihe `eingabe_dropout_20261125/pilot_ed25/pruefung_ep1.md` (ZZ-TF1 warm + 1 Epoche TF 1 mit input_dropout 0,25; Bezug ZZ-TF1
final aus `zaehler_zeit_tf1_20261117/pruefung_final.md`, freier Lauf ZZ final aus `zaehler_zeit_20261116/pruefung_final.md`):
- **Gedächtnis für Angebote** (eingefügtes zweites Angebot minus ohne, Restzeit): ZZ-TF1 −0,55 / −0,17 / −0,13 / −0,06 / −0,01 nach
  Epoche 3 / 6 / 9 / 12 / 15, **ED25 ep1 +0,66 ± 0,08**, freier Lauf ZZ +1,12 ± 0,30. Sprung in einer Epoche, während 12 Epochen TF 1
  zusammen nur +0,5 brachten → kaum bloß „eine Epoche mehr“ (Kontrolle ohne Dropout fehlt noch; Optimierer und GradNorm starten neu).
- **Lead-Gedächtnis** (Restzeit ab erstem O_Sent, bearbeitet minus zurückgezogen; echt 2,83 ± 1,11): ZZ-TF1 0,21 (Epochen 0,2–0,65),
  ED25 0,48, ZZ frei 2,19 → noch nichts.
- **Gegen die Simulator-Wahrheit** (Vorteil Regel-Option; Wahrheit / ZZ-TF1 / ED25 / ZZ frei): konzept 2,79 / 1,36 / 1,43 / 4,24;
  nach V. 2,40 / 2,29 / 2,43 / 6,07; nachlegen 1. Besuch 2,11 / 0,12 / 0,28 / 2,74; ab 2. Besuch 0,42 / 0,54 / 1,55 / −3,18; leads
  1,32 / −0,03 / −0,35 / 3,40. Anteil Zustände richtig ED25 0,82 / 0,88 / 0,57 / 0,75 / 0,42 (ZZ-TF1 0,80 / 0,77 / 0,52 / 0,68 / 0,52).
  Nachlegen-Zerlegung Restzeit extra − senden: Simulator 1,55, ZZ-TF1 0,34, ED25 0,59, ZZ frei 2,31 (Nachfassen bis Validierung
  1,92 / 0,49 / 0,66 / 2,63). → Fernpunkte bewegen sich in die richtige Richtung, aber klein; Leads unverändert.
- **Optionssignal** (psp_rauschen): Diff 1,54 / 2,96 / −0,55 / 0,18, AIPW-Vorzeichen 0,755 / 0,935 / 0,635 / 0,445 (ZZ-TF1 0,74 /
  0,96 / 0,49 / 0,505); Korrelation der Optionen unverändert ≈ 0,14 (SE gepaart ≈ 1,8).
- **Suffixgüte** (1.000 Testprefixe × 100, ZZ-TF1 final daneben): Schritt 1 0,878 / 0,875, DLS 0,426 / 0,411, Suffixlänge-MAE
  10,3 / 11,4, Restzeit-MAE 8,19 / 8,50, CRPS 5,54 / 5,53, Restzeit gezogen 13,5 / 14,7 (echt 14,3; Fehler −0,86 / +0,35), Schritt 10
  0,259 / 0,287. Validierungsverlust 12,19 (ZZ-TF1 letzte Epoche 12,87). **Gültigkeit**: 0,71 / 0,54 Verstöße je 100 Events
  (ZZ-TF1 final 0,68 / 0,47; freier Lauf ≈ 47 / 26) → Suffixgüte und Gültigkeit von TF 1 bleiben erhalten.
- Deutung (vorläufig, eine Epoche): Eingabe-Dropout schafft unter TF 1 den Anreiz, Prefix-Information weiterzutragen (Angebots-
  Gedächtnis), ohne die Abläufe zu verderben. Für das Lead-Gedächtnis und den Nachlegen-Effekt reicht es (noch) nicht. Weiter:
  Epochen 2–4 von ED25, ED50 (läuft seit 22:33, psp_rw fertig). Kontrolle ED0 (Nutzer: „ja“, 23:29): ZZ-TF1 warm + 1 Epoche
  ohne Dropout, sonst gleich (`data/bpic17_psp_eingabe_dropout_kontrolle.sh`, tmux psp_ed0, Begleiter `kontrolle_begleiter.py`
  → `pilot_ed0/pruefung_ep1.md`); startet, wenn ED25 fertig ist und ≥ 24 GB frei sind (23:57 umgestellt; vorher nach ED50 Epoche 1 – hätte neben
  ED25 + ED50 gestartet, Speicher zu knapp).

## 2026-11-25 23:40: Ein Modell für beide Ziele? – Versuch aufgesetzt, Durchlaufzeit-Wahrheit im Simulator v3

- Nutzer: „ja, setz das auf“ (Frage: Sind Durchlaufzeit und Konformität nicht mit demselben Modell zu machen?). Im Simulator v3 (Aufbau F,
  12 × 200) entscheiden dieselben Netze nach der Durchlaufzeit statt nach der Konformität. Neue Arme in `online_konformanz.py`:
  dlz_sw0 (sw0-Netze), dlz_ol300 (k3x4ol vor sw0), dlz_tlsvk (bestes BPIC17-Durchlaufzeit-PSP), orakel_dlz (Wahl nach DLZ-Wahrheit);
  je 300 Ziehungen, PSPPolicy mit Werten je Entscheidung (entscheidungen.csv). Pipeline `data/bpic17_psp_ein_modell.sh`, Ordner
  `results_100k/ein_modell_20261125/` (dlz_wahrheit.md, wahlen.py). Rauchtest (40 Fälle, 30 Ziehungen) bestanden. Start wartet auf OK.
- **Durchlaufzeit-Wahrheit je Teilgruppe** (aus den vorhandenen Läufen von wahrheit_f_regel, Regel an den anderen Punkten, SE über Seeds;
  `ein_modell_20261125/dlz_wahrheit.md`): andere − Regel-Option in Tagen: konzept ≥ 11k −1,09 ± 0,44, < 11k +4,08 ± 0,77;
  nach V. keine +3,91 ± 1,33, Ziel Auto/Ablösung −5,48 ± 0,99; nachlegen 0,84–1,71 d −1,11 ± 1,05, ≥ 1,71 d −8,59 ± 2,54, < 0,84 d +1,19 ± 0,50;
  leads < 11k +2,03 ± 1,43, keine +0,10 ± 0,68.
- **Beide Ziele wollen in 7 von 9 Teilgruppen dieselbe Option.** Widerspruch nur bei nach V. „keine“ (Konformität: andere −0,17 ± 0,13,
  DLZ: andere +3,9 ± 1,3) und nachlegen 0,84–1,71 d (Konformität: Regel, +0,37 ± 0,08; DLZ: andere −1,1 ± 1,05, n.s.). Ein Modell, das die
  Effekte richtig vorhersagt, müsste also für beide Ziele weitgehend gleich entscheiden.
- Bisherige Wahlen gegen die beiden Ziele (wahlen.py): konformanz_sw0 wie DLZ-Ziel 0,69 / wie Konformitäts-Ziel 0,73; konformanz_rw 0,73 / 0,81;
  Regel 0,76 / 0,77.

## 2026-11-25 22:35: Online konformanz_rw (PSP mit Rückwärtsinduktion) – Wahlen näher am Optimum, online gleichauf mit sw0

- **konformanz_rw** (12 × 200, 300 Ziehungen): **74,7 % konform, 0,520 Abweichungen** (wenigste Abweichungen aller Arme; sw0 0,522,
  Forest rückwärts 0,536). Gepaart: gegen Regel +2,8 ± 1,0 pp konform (Abw. −0,066 ± 0,041), gegen sw0 −1,2 ± 1,1 pp (Abw. −0,002 ± 0,037,
  n.s.), gegen Forest rückwärts −1,7 ± 1,0 pp (Abw. −0,016 ± 0,038 zugunsten rw, n.s.), gegen hb +0,4 ± 1,3.
- Wahlen je Teilgruppe: **Anteil wie die Kombi 0,81** (sw0 0,73, hb 0,77, Regel 0,77, Forest rückwärts 0,84) – das PSP mit
  Rückwärtsinduktion entscheidet fast so wie der Forest. Gewinne gegen sw0: leads < 11k 0,20 statt 0,46 zurückziehen (richtig: nicht),
  konzept < 11k 0,01 annehmen (richtig), konzept ≥ 11k 0,61 statt 0,54 (Forest 0,67, Orakel 0,81). nach V. kaum verändert
  (Wahrheit mit PSP danach dort ≈ 0, Wahl fast egal).
- Deutung: Die Rückwärtsinduktion wirkt auf die Entscheidungen wie beim Forest (kurzsichtige Bewertung behoben), aber der Gewinn beim
  Konform-Anteil ist kleiner als das Rauschen (SE ≈ 1 pp); bei den Abweichungen gleichauf mit sw0 und dem Forest.
- **Aktuelle Bestenliste Konformität:** Forest rückwärts 76,4 % / 0,536, sw0 75,9 % / 0,522, rw 74,7 % / 0,520, hb 74,3 % / 0,548,
  Regel 72,0 % / 0,586. Untereinander (Forest, sw0, rw) nicht signifikant verschieden.

## 2026-11-25 20:25: Online konformanz_hb (Hebel b, alle 8 Netze) – schlechter als sw0; Rückwärtsinduktion fertig trainiert, online läuft

- **konformanz_hb** (Hebel b auf allen 8 Konformitätsnetzen, ohne Tor weitergeführt auf Wunsch „mach trotzdem weiter“; 12 × 200, 300 Ziehungen):
  **74,3 % konform, 0,548 Abweichungen**. Gepaart: gegen Regel +2,4 ± 1,2 pp konform (Abw. −0,038 ± 0,030), gegen ol300 +1,5 ± 1,2,
  **gegen sw0 −1,5 ± 0,7 pp** (Abw. +0,026 ± 0,030), gegen Forest rückwärts −2,0 ± 0,9. → sw0 bleibt das beste PSP.
- Validierung je Aufgabe (vorher → nachher): nachlegen-Netze Event-Verlust fast unverändert (senden 7,75 → 7,73, weiteres 7,44 → 7,29);
  leads-Netze Event-Verlust **schlechter** (Rückruf 9,08 → 9,42, zurück 10,42 → 10,59), nur die Fallzeit sinkt (2,88 → 1,55, 2,22 → 1,47).
  Diagnose: 51 % nicht unterscheidbar (sw0 66 %), 15 % sicher andere besser, 35 % sicher Regel besser.
- Wahlen je Teilgruppe (`rollout_cf_20261123/forest_wahlen.md`, Anteil Ziel-Option; Kombi = richtige Wahl):
  konzept ≥ 11k 0,81 (sw0 0,54, Orakel 0,81 – richtig), aber **konzept < 11k 0,19 falsch annehmen (sw0 0,04)**; nach V. 0,51 / 0,29
  (näher an der Kombi als sw0); leads „keine“ 0,00 (sw0 0,18, richtig). Anteil wie Kombi 0,77 (sw0 0,73, Regel 0,77, Forest 0,84).
  → hb trifft öfter die Kombi, verliert aber an konzept < 11k, wo eine falsche Annahme teuer ist (Wahrheit mit PSP danach −0,54).
- **Rückwärtsinduktion (psp_rw)** fertig trainiert: Stufe-3-Netze (konzept, je ~1.700–2.800 Proben) annehmen Event 6,53 → 6,42,
  bearbeiten 12,13 → 9,07. Stufe 4 Log 126 min (6.123 zufällige Wahlen an leads, 20.868 PSP-Entscheidungen); Wahrheit mit PSP danach
  (W_Handle leads withdraw − start): Betrag < 11k +0,058 ± 0,043, keine +0,137 ± 0,046. Stufe-4-Netze Rückruf Event 9,66 → 7,88,
  zurück 11,09 → 7,04. Endhülle `option_learner_k3x4rw_schlank_crn.pkl` (nachlegen sw0, sonst rw). Diagnose: 66 % nicht unterscheidbar,
  7 % sicher andere besser, 26 % sicher Regel besser. **Online konformanz_rw läuft seit 20:09 (12 Seeds, Ergebnis ≈ 22:30).**

## 2026-11-25 15:35: Rückwärtsinduktion – Stufe 2 (nach V.) trainiert, Stufe 3 (konzept) Log und Wahrheit

- **Stufe 2 Log** (13:32, 53 min): 9.600 Fenster-Fälle, 8.842 zufällige Wahlen an nach V., 9.226 PSP-Entscheidungen an nachlegen.
  Wahrheit mit PSP danach (Abw. A_Accepted − W_Complete resume): keine −0,068 ± 0,046, Ziel Auto/Ablösung +0,028 ± 0,049 – beide nahe
  null wie beim Forest (+0,007 / +0,015). An nach V. ist die Wahl fast egal, wenn danach gut entschieden wird.
- **Stufe-2-Netze** (je ~2.870 Proben, 3 Epochen, Hebel b, warm von sw0; Validierung auf dem Stufen-Log):
  nachv_annehmen Event 8,05 → 7,73, Fallzeit 2,32 → 2,68 (schlechter), Ereigniszeit 2,56 → 2,55;
  nachv_weiter Event 11,55 → 10,03, Fallzeit 2,29 → 1,73, Ereigniszeit 2,68 → 2,68. Der Event-Verlust sinkt in beiden Netzen
  (Anpassung an PSP-Entscheidungen weiter hinten); für die Konformität zählt nur er.
- **Stufe 3 Log** (15:33, 111 min, doppelt so lang, weil das PSP jetzt an zwei Punkten entscheidet): 9.600 Fälle, 4.962 zufällige
  Wahlen an konzept (nur dort zwei Optionen zulässig), 15.700 PSP-Entscheidungen.
  Wahrheit mit PSP danach (Abw. A_Accepted − W_Complete start): Betrag ≥ 11k +0,181 ± 0,053, < 11k −0,544 ± 0,053.
  Forest-Stufe 3 (Forests danach): +0,198 / −0,399. Gleiche Richtung und Größe ≥ 11k; < 11k wirkt annehmen mit PSP danach noch stärker
  (vermutlich entscheidet das PSP auf dem Bearbeiten-Pfad weiter hinten schlechter als der Forest).
- Weiter: Stufe-3-Netze, Stufe 4 (leads) Log ~2,5 h, dann Endhülle, Diagnose, Online konformanz_rw (wartet auf konformanz_hb).

## 2026-11-25 14:20: Eingabe-Dropout (input_dropout) umgesetzt und geprüft – TF 1 bleibt, Anreiz für Zustand und Option

- Anlass (Gespräch mit dem Nutzer): TF 1 liefert stimmige Abläufe, aber das echte vorige Event sagt das nächste fast allein voraus →
  die Option weit vorn wird nicht gebraucht und vergessen (Anreizproblem, Eintrag 11-17 00:45). Freier Lauf behebt das nur über das
  versetzte Ziel (ungültige Übergänge). Eingabe-Dropout (word dropout, Bowman et al. 2016) bleibt beim konsistenten TF-1-Ziel: in
  einem Teil der Teacher-Forcing-Schritte bekommt der Decoder statt des echten vorigen Events einen lernbaren Masken-Vektor, das Ziel
  bleibt das echte nächste Event. Bisher nie probiert (befunde, Ideenliste, Gedächtnis durchgesehen).
- Code (Sicherungen `eingabe_dropout_20261125/sicherung/*.bak`): Decoder `add_input_dropout()` (Vektor in Eingangsgröße, mit 0
  begonnen; ersetzt Einbettung + Zeiten des Events zusammen), forward-Argument `input_mask`; Modell `_input_dropout_mask` (je Fall
  und Schritt gelost, nur Teacher-Forcing-Schritte im Training, nicht Schritt 0) und `_masked_count_kwargs` (maskierte Zeilen
  bekommen Zähler/Uhren vom Stand vor dem Event, fortgeschrieben wird mit ihm); psp_model param `input_dropout` (Warmstart von
  Netzen mit und ohne Vektor, `_load_net` erkennt ihn; nicht mit head_only / static_only / route_gradients), train_psp_real
  `--input-dropout`. Loss Attenuation, Dropout-Masken, Ziehen und Validierung unverändert (dort nie maskiert).
- Prüfungen (`test_eingabe_dropout.py/.log`, Netz von ZZ-TF1, 64 Proben × 60 Schritte): alter = neuer Code bitgenau (TF 1 und TF 0,5;
  auch mit angelegtem Vektor bei Anteil 0); mit 0,25: 24,7 % der Zeilen maskiert, Schritt 0 nie, maskierte Zeilen bekommen genau
  den Vektor, übrige das echte Event, Zähler wie vorgesehen, Gradient am Vektor, eval maskiert nie, `_load_net` lädt ihn → 13 / 13.
  Ziehungen der Hülle k3x4ol bitgenau wie die Referenz vom 23.11. (`rollout_cf_20261123/test_rollout.py vergleich`).
- Rauchtest bestanden (15:36, `eingabe_dropout_20261125/rauchtest.sh/.log`, Modelle in `rauchtest_modelle/`): drei Trainings à
  500 Fälle / 1 Epoche, Einstellungen wie ZZ-TF1, auf der CPU (A ohne, B warm von A mit 0,25, C warm von B mit 0,25). Alle drei
  laufen durch; Prüfung 6 / 6 (A ohne Vektor; B, C mit Vektor, params 0,25, Netz nach dem Training wieder 0; Vektor lernt,
  |v| 0,017 → 0,024, und wird beim Warmstart mitgeladen; Laden aus last.pt gleich); Suffixgüte A / B läuft (40 Prefixe × 10
  Ziehungen). Werte ohne Aussage (500 Fälle, B hat eine Epoche mehr als A). 1. Versuch 14:22 (2.000 Fälle, GPU) brach in Training A
  im Encoder ab, Meldung vom Log-Filter verschluckt, vermutlich CUDA-Speicher (fremder ComfyUI-Prozess hatte 20 von 24,5 GB).
  Dauer auf der CPU bei gleicher Arbeit 46 / 18 / 7 min (A / B / C) je nach Last durch psp_hb_konf2 / psp_rw → Pilot mit allen
  Fällen (≈ 50 × so viele Proben) nur auf der GPU sinnvoll.
- Piloten gestartet 20:34 (Nutzer: „starte den Prozess mit 4 Epochen“; Anteil 0,5 als zweiter Lauf auf meinen Vorschlag):
  `data/bpic17_psp_eingabe_dropout.sh <Anteil> <Kürzel>`, warm aus ZZ-TF1, alle Fälle, 4 Epochen, LR 1e-4, TF 1, GPU, sonst wie
  ZZ-TF1. ED25 (0,25, tmux psp_ed25) sofort; ED50 (0,5, tmux psp_ed50) wartet, bis ED25 geladen hat und ≥ 24 GB frei sind
  (psp_rw online belegt ~27 GB). Begleiter `eingabe_dropout_20261125/begleiter.py <Kürzel>` (tmux psp_ed25_begleiter /
  psp_ed50_begleiter): Checkpoint je Epoche, Prüfreihe nach Epoche 1, 2, 3 und am fertigen Modell (Optionssignal, Wahrheit
  punkte_alle, Nachlegen, Gedächtnis Angebote / Leads, Suffixgüte 1.000 × 100 mit ZZ-TF1 final daneben, Gültigkeit), jeder Schritt
  erst bei ≥ 14 GB frei; Kurzfassungen `pilot_ed<Kürzel>/pruefung_<stand>.md`. Vergleich: ZZ-TF1 (Suffixgüte, Gültigkeit) und ZZ
  im freien Lauf (Lead-Gedächtnis, Nachfassen nach Extra-Angebot, Fernpunkte).

## 2026-11-25 12:40: olhb online (Hebel b, Durchlaufzeit) – kein Gewinn, viele Abweichungen an konzept

- Aufbau L, 12 × 200, 300 Ziehungen: +2,26 ± 0,38 d gegen die Bank. Regel 0,37 ± 0,28 schneller, olsv 0,20 ± 0,28, tlsvk 0,35 ± 0,20,
  olsvcf 0,38 ± 0,33 (alle n.s. bis knapp); olhb 0,18 ± 0,30 schneller als olsw0 (n.s.).
- Abweichungen von der Regel 35 / 25 / 7 / 2 % (konzept / nach V. / nachlegen / leads; olsv 0 / 3 / 0 / 0); Beitrag konzept +0,47 d.
  Prognose hatte 36 / 8 / 15 / 0 % vorhergesagt.
- Fazit: Hebel b macht die Durchlaufzeit-Netze fallabhängiger, ohne dass der Simulator solche Effekte hat → mehr Abweichungen, kein Gewinn.
  Für die Durchlaufzeit bleiben tlsvk (+2,61) und olsvcf (+2,64) vorn.

## 2026-11-25 12:00: PSP mit Rückwärtsinduktion gestartet (Konformität)

- Nutzer: „dann mach das hier: PSP mit Rückwärtsinduktion“. Gegenstück zum Forest cf_rueckwaerts (71,6 → 76,4 %): das PSP bewertet bisher
  kurzsichtig (Netze auf Bank-Logs → an späteren Punkten entscheidet in den gelernten Fortsetzungen die Bank).
- `scripts/results_100k/rueckwaerts_psp_20261125/rueckwaerts_psp.py` + `data/bpic17_psp_konformanz_rueckwaerts.sh` (tmux psp_rw, Log
  `rueckwaerts_psp_20261125/fortschritt.log`). Stufe 1 nachlegen = sw0-Netze (danach kein Wahlpunkt). Stufen 2 nach V., 3 konzept, 4 leads:
  Simulator v3, 16 Läufe × 600 Fenster-Fälle (700 Bank davor, 700 danach), Stufenpunkt zufällig, spätere Punkte PSP (KonformanzPolicy, Hülle
  aus sw0 + schon trainierten rw-Netzen), frühere Bank; Wahrheit je Teilgruppe mit PSP danach (gruppen.md); die zwei Netze des Punkts auf
  dem Stufen-Log nachtrainiert (Hebel b, warm vom sw0-Netz, 3 Epochen). Endhülle `option_learner_k3x4rw_schlank_crn.pkl`, Online-Arm
  konformanz_rw (12 Seeds, 300 Ziehungen; in online_konformanz.py eingetragen).
- Näherung: Log-Erzeugung mit 100 statt 300 Ziehungen an den späteren Punkten (Probelauf: ≈ 6 s je PSP-Entscheidung mit 100 Ziehungen,
  online mit 300 ≈ 13 s); Schätzung Logs ≈ 5 h, Trainings ≈ 2 h, online ≈ 2,2 h.

## 2026-11-25 11:30: olhb (Hebel b, Durchlaufzeit) – Prognose schlecht

- Alle 8 Netze 09:24–11:13, Hülle `option_learner_svhb_schlank_crn.pkl`. Fallzeit-Validierungsverlust steigt bei 6/8 Netzen (z. B. nach V.
  annehmen 1,35 → 2,18, leads Rückruf 2,27 → 3,44), Abstände ±0,1.
- Prognose (Φ-Formel, `suffix_verlust_20261119/wirkung_olhb/prognose.md`): falsch konzept 36,1 % / nach V. 7,8 % / nachlegen 14,9 % /
  leads 0,1 %, erwarteter Rückstand zur Regel 0,837 d (olsv 0,024, olsw0 0,149). Online olhb_fest300 läuft seit 11:17.

## 2026-11-25 10:50: Hebel b Stufe 1 (Konformität, konzept-Netze) – deutlich besser als sw0, Tor knapp verfehlt

- Gezogen (`diagnose/konzept_effekt_gezogen_hb.md`): W_Validate fehlt nach annehmen < 11k 0,219 / ≥ 11k 0,452 (Log 0,276 / 0,682;
  sw0 0,268 / 0,342) → Trennung 0,23 statt 0,07 (Wahrheit 0,41). A_Complete doppelt nach vervollständigen 0,247 / 0,031 (Log 0,299 / 0;
  sw0 0,230 / 0,082) → auch hier näher an der Wahrheit. Teacher Forcing (`hebel_b/uebergang.md`) gleich: annehmen 0,219 / 0,459 (wahr
  0,267 / 0,708), P(A_Complete direkt) 0,226 / 0,026 (wahr 0,275 / 0). Tor verlangte ≥ 11k ≥ 0,50 → mit 0,452 knapp nicht bestanden,
  Stufe 2 und Online-Test nicht gestartet.
- Validierung je Aufgabe (vor → Ep. 1 / 2 / 3): konzept annehmen Event 6,92 → 6,62 / 6,66 / 6,58, Fallzeit 1,72 → 1,44 / 1,51 / 1,55,
  Abstand 3,41 → 3,42 / 3,44 / 3,46; konzept bearbeiten Event 11,94 → 12,01 / 12,26 / 12,28 (Überanpassung wie bei den ol-Netzen),
  Fallzeit 1,92 → 1,56 / 1,95 / 2,10, Abstand 2,98 → 2,95 / 2,97 / 2,97. Validierungswerte streuen (MC-Dropout auch in der Validierung).
- 10:55 Nutzer: „mach trotzdem weiter“ → Stufe 2 + Online ohne bestandenes Tor (`data/bpic17_psp_konformanz_hebel_b_stufe2.sh`,
  tmux psp_hb_konf2, Log wie Stufe 1).
- Durchlaufzeit (olhb, läuft weiter): Fallzeit-Verlust steigt bei mehreren Netzen deutlich (konzept annehmen 1,22 → 2,00, nachlegen senden
  1,62 → 2,19), Abstand meist leicht schlechter (+0,02 bis +0,08), konzept bearbeiten leicht besser. Die Zeitköpfe allein (1.744 Gewichte)
  folgen dem veränderten Decoder-Zustand auf dem echten Log nicht ganz.

## 2026-11-25 09:20: Hebel b (Gradienten je Verlust getrennt) umgesetzt und gestartet

- Nutzer: „okay dann setze hebel b um“. Code (Sicherungen `statik_decoder_20261124/psp_model_vor_hebel_b.py.bak`,
  `train_psp_real_vor_hebel_b.py.bak`): psp_model `route_gradients` / `--route-gradients` (`_routed_groups`, `_routed_trainer`).
  Event-Verlust → Statik-Abbildung (LR 1e-2), Decoder-LSTM (first_layer, hidden_layers, layernorm), Event-Köpfe; Zeitverlust → Zeitköpfe
  + Event-Bedingung der Zeiten (num_condition_*); eingefroren: Encoder, Embeddings, Eingangsprojektion, Zähler-Gewichte. Feste Gewichte,
  kein GradNorm-Term in den Netzgewichten, Clipping je Gruppe. Attenuation, Dropout-Masken, Ziehen unverändert. Validierung je Aufgabe
  wird jetzt protokolliert, auch vor dem Training.
- Rauchtest (`statik_decoder_20261124/hebel_b/rauchtest.log`, 1 Epoche, 3.000 Fälle): genau die vorgesehenen Gruppen ändern sich
  (Encoder/Embeddings/Eingangsprojektion/Zähler Δ = 0), Validierung Event 7,14 → 7,09, Zeiten 3,53 → 3,48 / 4,02 → 3,99.
- Konformität (`data/bpic17_psp_konformanz_hebel_b.sh`, tmux psp_hb_konf, Log `hebel_b/konformanz.log`): warm von den k3x4sw0-Netzen,
  3 Epochen. Stufe 1 konzept-Netze → Tor (W_Validate fehlt ≥ 11k ≥ 0,50 / < 11k ≤ 0,35 und A_Complete doppelt < 11k ≥ 0,18 / ≥ 11k ≤ 0,12),
  dann übrige 6 Netze, Hülle `option_learner_k3x4hb`, Diagnose, Online-Arm konformanz_hb.
- Durchlaufzeit (`data/bpic17_psp_durchlaufzeit_hebel_b.sh`, tmux psp_hb_dlz, Log `hebel_b/durchlaufzeit.log`): warm von den olsv-Netzen
  (Abbildung neu), 3 Epochen, LR 3e-5; Hülle `option_learner_svhb`, Wirkung + Prognose, Online-Arm olhb_fest300 (Aufbau L).

## 2026-11-25 09:05: sw0 auf die Durchlaufzeit (olsw0) – schadet; konzept annehmen länger (sw0b) – Tor nicht bestanden

Nutzer 11-24 22:30: „Mach beides“. Code: psp_model init_from lädt eine vorhandene Statik-Abbildung mit (vorher strict-Fehler; Test: alle
Gewichte gleich), Arme olsw0_fest300 (f_zwoelf_seeds/-auswerten, abweichungen_regel, online_sammeln) und konformanz_sw0b registriert.

**Durchlaufzeit, olsw0** (`data/bpic17_psp_durchlaufzeit_sw0.sh`, Log `statik_decoder_20261124/dlz_sw0.log`): 8 Netze warm von ol_<kurz>_sv,
nur die Statik-Abbildung über den Event-Verlust, 2 Epochen; Hülle `option_learner_svsw0_schlank_crn.pkl`.
- Abbildung Norm 0,91–1,51, Betragsspalte 0,24–0,48 (kleiner als bei Konformität). Val-Verlust letzte Epoche gegen olsv meist höher
  (konzept annehmen +1,61, nachlegen weiteres +1,01, nachlegen senden +0,84, sonst +0,2 bis +0,4; leads Rückruf −0,32).
- Prognose (Φ-Formel, `suffix_verlust_20261119/wirkung_olsw0/prognose.md`): falsch 0,2 / 1,4 / 9,4 / 0,0 %, erwarteter Rückstand 0,149 d
  (olsv 0,024).
- Online Aufbau L (12 × 200, 300 Ziehungen): +2,08 ± 0,46 d gegen die Bank. Regel 0,55 ± 0,25 schneller (z 2,2), olsv 0,38 ± 0,26 (n.s.),
  tlsvk 0,53 ± 0,29, olsvcf 0,56 ± 0,26. Abweichungen 2 / 5 / 14 / 0 % (olsv 0 / 3 / 0 / 0), 1,45 Angebote je Fall (olsv 1,27);
  Rückstand fast ganz aus nachlegen (Beitrag 0,45 d).
- Deutung: im BPIC17-Simulator gibt es kaum fallabhängige Effekte (Regel je Fall optimal, Notiz 11-19). Was die Abbildung aus dem echten
  Log an betragsabhängigen Übergängen lernt, erzeugt dort fallweise Unterschiede ohne Gegenstück im Simulator → zusätzliche Angebote an
  nachlegen. sw0 hilft also, wo es echte statikabhängige Effekte gibt (Konformität v3), und kostet sonst. Kein Ersatz für olsv/tlsvk.

**Konformität, sw0b** (`data/bpic17_psp_konformanz_sw0b.sh`, Log `statik_decoder_20261124/sw0b.log`): konzept annehmen 4 weitere Epochen
warm vom sw0-Netz (Val 11,97 / 11,94 / 11,61 / 12,00).
- Teacher Forcing: W_Validate fehlt < 11k 0,316 / ≥ 11k 0,348 (sw0 0,280 / 0,356, Wahrheit 0,267 / 0,708). Gezogen 0,296 / 0,337
  (sw0 0,268 / 0,342, Log 0,276 / 0,682). → Tor (≥ 11k ≥ 0,50, < 11k ≤ 0,35) nicht bestanden, kein Online-Test.
- Deutung: mehr Epochen bringen nichts, die Trennung wird eher kleiner. Spricht für eine Grenze im Aufbau: mit eingefrorenem Rest kann
  eine additive Statik-Eingabe den viele Schritte später liegenden Effekt (W_Validate ausgelassen) nicht erreichen. Nächster Hebel wäre,
  zusätzlich Decoder-LSTM/Kopf nur über den Event-Verlust zu trainieren (Gradienten-Lenkung, Hebel b) – nicht freigegeben.

## 2026-11-24 21:50: Online konformanz_sw0 – bestes PSP bei der Konformität, gleichauf mit dem Rückwärts-Forest

- Aufbau F, 12 × 200, 300 Ziehungen, keyed_noise, Hülle `option_learner_k3x4sw0_schlank_crn.pkl`: konform 75,9 %, Abweichungen 0,522 je Fall
  (wenigste aller Arme), DLZ 20,64 d. Vergleich: cf_rueckwaerts 76,4 % / 0,536 / 19,61, Simulator-Basis 73,6 % / 0,610, ol300 72,8 % / 0,605,
  Orakel 73,1 % / 0,577, Regel 72,0 % / 0,586, Bank 65,4 % / 0,666. Beste Kombination (wahrheit_f_regel) ≈ 76,3 %.
- Gepaart (positiv = sw0 besser): konform gegen Regel +3,9 ± 0,8 pp, gegen Orakel +2,8 ± 0,6, gegen ol300 +3,1 ± 1,1, gegen Simulator-Basis
  +2,3 ± 0,9, gegen cf_rueckwaerts −0,5 ± 0,8 (n.s.). Abweichungen gegen Regel −0,064 ± 0,032, gegen ol300 −0,083 ± 0,036, gegen
  cf_rueckwaerts −0,014 ± 0,021 (n.s.). DLZ: cf_rueckwaerts 1,0 ± 0,4 d schneller, sonst n.s.
- Wahlen je Teilgruppe (`rollout_cf_20261123/forest_wahlen.md`, Anteil andere Option, Ziel kombi): konzept ≥ 11k 54 % (ja; ol300 34,
  cf_rueckwaerts 67), konzept < 11k 4 % (nein; ol300 25) → konzept ist der Gewinn; nachlegen ≥ 1,71 d 46 % (ja; ol300 67 – schlechter),
  nach V. 38 / 23 % (ja), leads < 11k 46 % (nein), leads sonst 18 % (nein; Simulator-Basis 58). Übereinstimmung mit kombi 73 %
  (cf_rueckwaerts 84, Regel 77, ol300 72) – trotz geringerer Gruppen-Übereinstimmung fast gleich konform, also Entscheidungen innerhalb der
  Gruppen nicht schlechter (fallbezogene Unterschiede möglich, nicht geprüft).
- Deutung: der Engpass war der Statik-Pfad, nicht Attenuation oder Architektur. Rezept generisch (statische Merkmale in jeden Decoder-Schritt,
  Abbildung nur über den abgeschwächten Event-Verlust trainiert, übriges Netz eingefroren), Invarianten unverändert. Offen: annehmen ≥ 11k
  (W_Validate ausgelassen) weiterhin kaum gelernt; nachlegen ≥ 1,71 d schwächer als ol300; Val-Verlust inkl. Zeit schlechter (+0,2 bis +1,1),
  für die Durchlaufzeit also nicht ohne Prüfung übertragbar.

## 2026-11-24 19:35: sw0-Hülle gezogen + Diagnose – konzept erstmals richtig geordnet, beste Gruppen-Vorzeichen bisher

- Gezogen (`diagnose/konzept_effekt_gezogen_sw0_alle.md`, 240 Zustände, 30 Ziehungen): vervollständigen A_Complete doppelt < 11k 0,230 /
  ≥ 11k 0,082 (Log 0,299 / 0); annehmen W_Validate fehlt 0,268 / 0,342 (Log 0,276 / 0,682) – wie unter Teacher Forcing.
- Diagnose (`diagnose/konformanz_unsicherheit_sw0.md`, 967 Zustände, 100 Ziehungen), Δ andere − Regel an konzept: ≥ 11k −0,03 / < 11k +0,23
  (Wahrheit mit Bank danach −0,18 / +0,32; k3x4ol +0,07 / +0,09; Simulator-Basis +0,18 / +0,18) → Ordnung erstmals richtig, Abstand
  0,26 statt 0,51 (fehlender annehmen-Effekt). leads sonst +0,28 (Wahrheit +0,14 / +0,15), leads < 11k −0,02 (Bank −0,25, Regel +0,15).
- Über alle 9 Gruppen, nach Zuständen gewichtet (nachgerechnet aus den md-Tabellen): Vorzeichen wie Wahrheit mit Bank danach 90 %
  (k3x4ol 80, Simulator-Basis 77), wie Wahrheit mit Regel danach 77 % (66 / 44); MAE gegen Wahrheit mit Regel danach 0,156 (0,168 / 0,217),
  mit Bank danach 0,197 (0,220 / 0,192). Nicht unterscheidbar 70 % (k3x4ol 77, Simulator-Basis 64), ρ Median 0,38.
- Online konformanz_sw0 (12 Seeds, 300 Ziehungen) läuft seit 19:34.

## 2026-11-24 19:20: sw0-Hülle unter Teacher Forcing – vervollständigen gelernt, annehmen ≥ 11k (W_Validate ausgelassen) kaum

- `statik_decoder_20261124/sw0_alle_uebergang.md` (120 Fälle je Gruppe, 10 Ziehungen): vervollständigen (konzept_bearbeiten, übernommenes
  Netz) P(A_Complete direkt danach) < 11k 0,236 / ≥ 11k 0,094 (Wahrheit 0,275 / 0; k3x4ol 0,109 / 0,107) – wie im Lernbarkeitstest.
- annehmen (neu trainiertes konzept_annehmen): W_Validate fehlt im gezogenen Rest < 11k 0,280 / ≥ 11k 0,356, Wahrheit 0,267 / 0,708,
  k3x4ol 0,369 / 0,361. Trennung 0,08 statt 0,44: die < 11k-Gruppe passt jetzt, der ≥ 11k-Effekt (40 % W_Validate ausgelassen) ist kaum gelernt.
  Vermutung: das Auslassen wirkt viele Schritte nach der Option; 2 Epochen nur über die Abbildung reichen dafür nicht oder der Event-Verlust
  an dieser Stelle ist zu klein gegenüber den übrigen Schritten. Online-Erwartung daher: konzept ≥ 11k weiterhin selten „andere Option“.

## 2026-11-24 19:15: sw0 auf allen 8 Netzen trainiert, Hülle gebaut

- 7 Trainings 15:43–19:13 (konzept_bearbeiten übernommen), keine Abbrüche. Hülle `option_learner_k3x4sw0_schlank_crn.pkl` (keyed_noise).
- Statik-Abbildung Norm / Betragsspalte: konzept annehmen 1,48 / 0,84, konzept bearbeiten 1,56 / 0,83, nach V. annehmen 1,47 / 0,59,
  nach V. weiter 1,99 / 0,91, nachlegen weiteres 1,23 / 0,41, nachlegen senden 1,96 / 0,75, leads Rückruf 1,20 / 0,55, leads zurück 1,42 / 0,80.
- Val-Verlust (Standard, Ereignis + Zeit) nach 2 Epochen über dem besten k3x4ol-Wert: +0,35 / +0,35 / +0,23 / +0,41 / +0,45 / +0,84 / +1,12 / +0,22
  (Reihenfolge wie oben). Erwartbar, weil der Zeitverlust die Abbildung nicht mehr bremst; heißt aber: die Zeitvorhersage wird schlechter
  (bei der Durchlaufzeit beachten). Ob der Ereignisteil besser wird, zeigt der Teacher-Forcing-Vergleich (`sw0_alle_uebergang.md`).

## 2026-11-24 17:00: Online konformanz_sim (Basis nur auf dem Simulator) – bestes PSP bei konform, nicht bei Abweichungen

- Aufbau F, 12 × 200, 300 Ziehungen, keyed_noise (`kuenstliche_effekte_20261120/online_konformanz.md`): konform 73,6 %, Abweichungen
  0,610 je Fall, DLZ 20,69 d. Zum Vergleich ol300 72,8 % / 0,605, Regel 72,0 % / 0,586, Orakel 73,1 % / 0,577, cf_rueckwaerts 76,4 % / 0,536.
- Gepaart (konform, positiv = konformanz_sim besser): gegen Regel +1,6 ± 0,9 pp, gegen ol300 +0,8 ± 1,0, gegen Orakel +0,5 ± 1,0,
  gegen cf_rueckwaerts −2,8 ± 1,1. Abweichungen: gegen Regel 0,024 ± 0,024 mehr, gegen ol300 0,005 ± 0,027 mehr (n.s.).
  → Basis nur auf dem Simulator bringt online nichts Gesichertes über ol300; Rückwärts-Forest bleibt klar vorn.
- Wahlen je Teilgruppe (`rollout_cf_20261123/forest_wahlen.md`, Anteil andere Option): nachlegen ≥ 1,71 d 64 % (Ziel ja), konzept ≥ 11k
  6 % (Ziel ja) – konzept bleibt flach; nach V. 4–5 % (kombi ja, Orakel nein); leads < 11k 86 % (Orakel-mit-Bank ja, kombi nein),
  leads sonst 58 % (beide Ziele nein). Übereinstimmung mit der besten Kombination nur 52 % (Regel 77, ol300 72, cf_rueckwaerts 84).
  Deutung: die Simulator-Basis lernt den leads-Effekt (Diagnose 15:05), entscheidet dort aber myopisch (Bank danach) und weicht auch in der
  Gruppe ohne Effekt oft ab; dass konform trotzdem leicht steigt, spricht für kleine Folgen der leads-Wahl.
- Arm `konformanz_sw0` und Paar cf_rueckwaerts − konformanz_sim in `online_konformanz.py` eingetragen (Sicherung
  `statik_decoder_20261124/online_konformanz_vor_sw0.py.bak`).

## 2026-11-24 15:45: sw0-Rezept auf allen 8 Konformitätsnetzen gestartet

- Nutzer: „ja“. `data/bpic17_psp_konformanz_sw0.sh` (tmux psp_sw0, Log `statik_decoder_20261124/sw0_alle.log`): je Netz warm von seinem
  k3x4ol-Netz, Statik-Abbildung (static_in_decoder, LR 1e-2) lernt allein und nur über den Event-Verlust (`--static-only --task-weights 1,0`),
  2 Epochen; k3x4sw0_konzept_bearbeiten übernommen. Stränge A/B sofort, C (leads) nach Ende von konformanz_sim (Speicher).
- Danach Hülle `option_learner_k3x4sw0_schlank_crn.pkl`, Teacher Forcing gegen k3x4ol (`sw0_alle_uebergang.md`), gezogene Raten
  (`konzept_effekt_gezogen_sw0_alle.md`), Diagnose (`konformanz_unsicherheit_sw0.md`), Online-Arm `konformanz_sw0` (12 Seeds, 300 Ziehungen;
  Arm wird nach konformanz_sim in online_konformanz.py eingetragen). Erwartet: Training bis ~19 Uhr, Online bis ~21:30.

## 2026-11-24 15:35: sdw10 (ganzes Netz, feste Gewichte 10:1) – keine Trennung, Val-Verlust schlechter

- `k3x4sdw10_konzept_bearbeiten` (Rezept k3x4sd + `--task-weights 10,1`, alle Gewichte, 5 Epochen) fertig 15:10; Abbildung Norm 0,30.
  Val-Verlust 16,78 / 17,11 / 17,00 / 17,66 / 17,48 (k3x4sd 16,57 / 16,96 / 16,67 / 16,91 / 17,00) → schlechter.
- Teacher Forcing (`statik_decoder_20261124/gewichte_voll_uebergang.md`): P(A_Complete direkt nach dem ersten) **0,085 / 0,065**
  (k3x4sd 0,102 / 0,098, k3x4ol 0,109 / 0,107, sw0 0,236 / 0,094, Wahrheit 0,275 / 0); gezogen 8,5 / 5,1 %.
  → Das ganze Netz senkt A_Complete in beiden Gruppen, statt sie zu trennen. Gewichtung allein ist der falsche Hebel; wirksam ist nur,
  dass der Statik-Pfad keine Zeitgradienten bekommt (sw0).

## 2026-11-24 15:05: Simulator-Basis – 8 Netze fertig, Diagnose; Online konformanz_sim läuft

- Teil 3: alle 8 simv3ol-Netze fertig 14:49 (Hülle `models/psp_model_durchlaufzeit_option_learner_simv3_schlank_crn.pkl`).
- Diagnose (`kuenstliche_effekte_20261120/diagnose/konformanz_unsicherheit_simbasis.md`, 100 Ziehungen): Δ (andere − Regel) gegen
  Wahrheit (Bank sonst) und k3x4ol: nachlegen ≥ 1,71 −0,14 (−0,17; k3x4ol −0,25), 0,84–1,71 +0,33 (+0,39; +0,19), < 0,84 +0,61 (+1,34; +0,48);
  konzept ≥ 11k +0,18 / < 11k +0,18 (−0,18 / +0,32; k3x4ol +0,07 / +0,09 → weiter flach im Betrag); nach V. +0,12 / +0,08 (+0,08 / +0,03);
  **leads < 11k −0,23 (−0,25; k3x4ol −0,06)**, übrige leads −0,09 (+0,14). Nicht unterscheidbar 64 % (k3x4ol mit keyed 77 %), SE 0,15, ρ 0,43.
  → Basis nur auf Simulator-Daten trifft den leads-Effekt (< 11k) und die nachlegen-Ordnung besser, konzept bleibt flach (wie Teacher Forcing).
- Online `konformanz_sim` (12 Seeds, 300 Ziehungen) läuft seit 15:02, Ende etwa 17:00.

## 2026-11-24 14:30: sw0 (Statik-Abbildung nur über den Event-Verlust) lernt den Übergang – der Zeitverlust war die Sperre

- `k3x4sw0_konzept_bearbeiten` (wie sn/sw10, aber `--task-weights 1,0`: die Abbildung bekommt nur Gradienten des abgeschwächten
  Event-Verlusts; alle übrigen Gewichte = k3x4ol, eingefroren), fertig 14:16. Abbildung Norm 1,56, Betragsspalte 0,83 (sw10 0,37, sn 0,30).
- Teacher Forcing (`statik_decoder_20261124/gewichte_uebergang.md`), P(A_Complete direkt nach dem ersten) < 11k / ≥ 11k:
  k3x4ol 0,109 / 0,107; sn 0,117 / 0,120; sw10 0,114 / 0,093; **sw0 0,236 / 0,094** (Wahrheit 0,275 / 0); gezogen sw0 24,6 / 9,6 %.
  → Gruppenunterschied 0,14 (Wahrheit 0,275); < 11k fast getroffen, ≥ 11k noch zu hoch. Selbst mit eingefrorenem LSTM lernt ein
  Statik-Pfad den betragsabhängigen Übergang, sobald der Zeitverlust nicht an ihm zieht. Bestätigt die Gradienten-Zerlegung (11:55).
- Frei gezogen (`kuenstliche_effekte_20261120/diagnose/konzept_effekt_gezogen_sw0.md`, 120 Fälle × 30 Ziehungen): doppeltes A_Complete
  **sw0 23,0 / 8,2 %** (sw10 10,8 / 7,6; k3x4ol 10,1 / 8,1; Log 29,9 / 0) → Unterschied 14,8 pp, das Tor von 01:16 (≥ 10 pp) wäre bestanden.
- Folgerung: Hebel b) – ein Statik-Pfad, den nur der Event-Verlust trainiert – ist der richtige; die Gewichtung 10:1 reicht nicht.
  sw0 verletzt keine Invariante (abgeschwächter Event-Verlust, Dropout-Masken, Ziehen im Decoder unverändert).

## 2026-11-24 13:25: Ganzes Netz mit festen Gewichten (sdw10) angesetzt

- Nutzer: „ja“ (Vorschlag nach sw10). `data/bpic17_psp_gewichte_voll.sh` (tmux psp_gewichte_voll, Log `statik_decoder_20261124/gewichte_voll.log`):
  `k3x4sdw10_konzept_bearbeiten` = Rezept von k3x4sd_konzept_bearbeiten (warm von k3x4ol, static_in_decoder, LR 1e-4, Abbildung 1e-3,
  5 Epochen, alle Gewichte lernen), einzige Änderung `--task-weights 10,1`. Startet, sobald < 3 Trainings laufen (nach sw0, ~14:15);
  danach Hülle, Teacher Forcing (k3x4ol, k3x4sd, k3x4sw10, k3x4sdw10 → `gewichte_voll_uebergang.md`) und gezogene Raten. Ende etwa 16 Uhr.

## 2026-11-24 13:20: Feste Gewichte sw10 (Event 10 : Zeit 1, nur Statik-Abbildung) – Richtung stimmt, Wirkung winzig

- `k3x4sw10_konzept_bearbeiten` fertig 13:10 (Gewichte [2,5, 0,25, 0,25], Trainingsverlust −0,015 → −0,050, Val 16,68 → 16,67);
  Abbildung Norm 0,73, Betragsspalte 0,37 (größte; sn 0,30).
- Teacher Forcing vorab (`statik_decoder_20261124/gewichte_uebergang_sw10_vorab.md`): P(A_Complete direkt nach dem ersten)
  **0,114 / 0,093** (< 11k / ≥ 11k; sn 0,117 / 0,120, k3x4ol 0,109 / 0,107, Wahrheit 0,275 / 0); gezogen 11,5 / 8,5 %.
  → Erstmals ein Unterschied in der richtigen Richtung (0,02), aber weit unter der Wahrheit (0,275). Vermutung: mit eingefrorenem LSTM
  verschiebt eine konstante Statik-Eingabe alle Schritte zugleich; einen Weg, der nur am Fokus-Schritt wirkt, gibt das eingefrorene Netz
  kaum her. sw0 (nur Event-Verlust) zeigt die obere Schranke für diesen Aufbau.

## 2026-11-24 12:05: Lernbarkeitstest mit festen Aufgabengewichten gestartet (Hebel a)

- Nutzer: „Ja mach a“. Neu: psp_model `task_weights` {"cat", "num"} (`--task-weights EVENT,ZAHLEN`): setzt die GradNorm-Gewichte des
  Trainers fest (Lernrate 0; Verhältnis bleibt nach der Normierung), Abschwächung und Dropout-Masken unverändert; ohne Schalter wie bisher.
  Sicherungen `statik_decoder_20261124/psp_model_vor_gewichte.py.bak`, `train_psp_real_vor_gewichte.py.bak`. Probelauf 2.000 Fälle:
  Gewichte [2,5, 0,25, 0,25] (Event, case_elapsed_time, event_elapsed_time), über die Schritte konstant.
- `data/bpic17_psp_lernbarkeit_gewichte.sh` (tmux psp_gewichte, Log `statik_decoder_20261124/gewichte.log`, Beginn 12:03): wie sn
  (nur Statik-Abbildung, LR 1e-2, 2 Epochen, warm von k3x4ol_konzept_bearbeiten), Varianten sw10 (10,1) und sw0 (1,0, obere Schranke);
  danach Teacher Forcing (k3x4ol, sn, sw10, sw0 → `gewichte_uebergang.md`) und gezogene Raten. Ende etwa 14:30–15:00.

## 2026-11-24 12:00: Causal Forest mit Rückwärtsinduktion – 76,4 % konform, signifikant besser als Regel, Orakel und PSP

- Nutzer: „ja mach beides“. `policies/ev_policy/rueckwaerts_forest.py` (StufenPolitik, PunktForestPolicy),
  `results_100k/rueckwaerts_cf_20261124/rueckwaerts.py`, Pipeline `data/bpic17_cf_rueckwaerts.sh` (tmux psp_cf_rw, 11:35–11:53, nur CPU).
  Stufen nachlegen → nach V. → konzept → leads, je 8 × 6.000 Fälle im Simulator v3: Stufenpunkt zufällig (nur Anfragen mit ≥ 2 zulässigen
  Optionen, nachlegen 1. Besuch), spätere Punkte ihr Forest, frühere Bank; Forest je Punkt (Outcome −Abweichungen), 20–37k Proben je Stufe.
  Forests `models/cate_model_cf_konformanz_rw_{nachlegen,nachv,konzept,leads}.pkl`.
- Wirkung je Teilgruppe im zufälligen Log (Abw. Aktion − Referenz ± SE; Forest −τ): nachlegen ≥ 1,71 d weiteres Angebot −0,30 ± 0,02 (−0,25),
  0,84–1,71 d +0,17 (+0,19), < 0,84 d +1,16 (+1,16); nach V. annehmen +0,007 / +0,015 ± 0,017 (≈ 0, mit dem nachlegen-Forest danach);
  konzept annehmen ≥ 11k +0,20 ± 0,02, < 11k −0,40 ± 0,02; leads Rückruf < 11k +0,08 ± 0,02 (mit Bank danach war Zurückziehen hier besser), sonst +0,03.
- **Online (Aufbau F, 12 Seeds): cf_rueckwaerts 0,536 Abweichungen je Fall, 76,4 % konform, DLZ 19,61 d** – Regel 0,586 / 72,0 / 20,84,
  Orakel 0,577 / 73,1, ol300 0,605 / 72,8, einfacher Forest 0,595 / 71,6. Gepaart: vs Regel +4,4 ± 0,9 pp konform, −0,050 ± 0,026 Abw.,
  −1,23 ± 0,34 d DLZ; vs Orakel +3,3 ± 1,1 pp; vs ol300 +3,6 ± 1,3 pp, −0,069 ± 0,036 Abw.; vs einfacher Forest +4,8 ± 1,1 pp.
  → erreicht die beste Kombination (≈ 76,3 %, wahrheit_f_regel) und ist dabei 1,2 Tage schneller als die Regel.
- Wahlen je Teilgruppe (`rollout_cf_20261123/forest_wahlen.md`, Anteil andere Option): leads < 11k 0,001 (einfacher Forest 1,00), konzept ≥ 11k
  0,67 (0,30), nachlegen ≥ 1,71 0,88; Anteil Entscheidungen wie die Kombination 0,84 (Regel 0,77, ol300 0,72, einfacher Forest 0,62).
  Genau die Überlappung (leads zurückziehen umgeht nur den schlechten Bank-Entscheid an konzept) ist behoben.

## 2026-11-24 11:55: Gradienten-Zerlegung – der Zeitverlust überdeckt den Effekt-Übergang; Abschwächung dämpft nicht

- `statik_decoder_20261124/gradienten.py` (Nutzer: „ja mach beides“): Datenweg von PSPModel.fit mit k3x4ol_konzept_bearbeiten + static_in_decoder
  (Abbildung 0), statt Optimierung Gradienten auf 20 Batches (5.120 Proben, Teacher Forcing 1, train-Modus, GradNorm-Gewichte 1). `gradienten.md`.
- Fokus-Schritte (Ziel direkt nach dem ersten A_Complete) = 3,0 % der Token; P(AC) im Training 0,163 / 0,128 (< 11k / ≥ 11k; wahr 0,296 / 0).
  Möglicher Gewinn mit der Gruppenrate 0,10 / 0,14 nats je Fokus-Token = 0,0037 nats je Token = **≈ 1 % des Event-Verlusts** (0,384).
- **Abschwächung ist nicht der Grund:** gelernte Logit-Varianz an den Fokus-Schritten am unteren Anschlag (logvar −6, σ 0,05), Gradient mit
  Rauschen = ohne (Verhältnis 1,00, Kosinus 1,00).
- **Gradient an der Betragsspalte der Abbildung:** gesamt |g| 1,49, davon case_elapsed_time 1,38 (Kosinus zum Gesamtgradienten 0,95),
  event_elapsed_time 0,36, übrige Event-Token 0,14, Fokus 0,19 (Kosinus zum Gesamtgradienten 0,08). Ganze Abbildung: Zeit 10,6 gegen Fokus 0,21.
  Projektion auf die Fokus-Richtung: Fokus +1,57, case_elapsed_time **−1,45** (zieht entgegen), event_elapsed_time +0,53, übrige Events +0,36.
  → Der kumulierte Zeitverlust bestimmt, wohin die Betrags-Gewichte gehen (Adam folgt ihm), und arbeitet dabei sogar gegen den Übergang.
- Hebel (erlaubt, brauchen OK): Gewichtung Event- gegen Zeitverlust (feste Aufgabengewichte statt GradNorm-Start 1), oder ein Statik-Pfad,
  den nur der Event-Verlust trainiert (Zeitverlust erreicht ihn nicht); Test wie sn (2 Epochen) und Teacher Forcing.

## 2026-11-24 11:20: Lernbarkeitstest abgeschlossen – auch mit trainierbarem Event-Kopf (sno) kein betragsabhängiger Übergang

- `k3x4sno_konzept_bearbeiten` (Statik-Abbildung LR 1e-2 + Event-Kopf des Decoders 1e-3, Rest eingefroren, 2 Epochen): Val-Verlust
  16,31 → 16,51; Abbildung Norm 0,81, Betragsspalte 0,40 (größte).
- Teacher Forcing (`statik_decoder_20261124/lernbarkeit_uebergang.md`): P(A_Complete direkt nach dem ersten) < 11k / ≥ 11k:
  k3x4ol 0,109 / 0,107, sn 0,117 / 0,120, **sno 0,118 / 0,109** (Wahrheit 0,275 / 0). W_Validate fehlt nach annehmen: unverändert
  0,369 / 0,361 (annehmen-Netz nicht neu trainiert; wahr 0,267 / 0,708).
- Gezogene Raten (`kuenstliche_effekte_20261120/diagnose/konzept_effekt_gezogen_sn/_sno.md`): doppeltes A_Complete sn 10,8 / 9,3 %,
  sno 10,9 / 8,4 % (k3x4ol 10,1 / 8,1; Log 29,9 / 0).
- Kontrolle, ob der Betrag ankommt (Hülle sno, 30 Fälle): die statischen Eingaben des Encoders tragen den richtig skalierten Betrag
  (6.000 → −0,931, 17.700 → 0,251, 50.000 → 3,514 = (b − 15.217) / 9.898), und der Hook gibt sie an die Abbildung weiter.
  (Beim Mitschneiden über encoder.forward liegt kept_static einen Aufruf zurück, weil der Hook erst nach forward läuft – kein Modellfehler.)
- → Eingaben und Weg stimmen; selbst ein direkter linearer Pfad vom Betrag in jeden Decoder-Schritt plus trainierbarer Kopf trennt die
  Gruppen nicht. Das Trainingsziel drückt diesen Übergang offenbar nicht: ein Schritt von ~20 im Suffix, ~0,1 nats Gewinn je
  betroffenem Fall, neben den Zeit- und übrigen Event-Verlusten (Abschwächung + GradNorm). Nächste Prüfung (braucht OK): Gradienten-
  Zerlegung ohne Training (Anteil dieses Schritts am Gradienten der Abbildung) bzw. Kurztraining nur mit dem Event-Verlust als Diagnose.

## 2026-11-24 10:30: Reiner Causal-Forest-Arm bei der Konformität (cf_konformanz) – Regel-Niveau, aber die Teilgruppen richtig

- Nutzer: „teste parallel mal, wie gut der Causal Forest bei der Konformitätsaufgabe performt“. Arm `cf_konformanz` in
  `kuenstliche_effekte_20261120/online_konformanz.py`: nur der Conformance-Forest (`models/cate_model_cf_konformanz_simv3.pkl`, Outcome
  −Abweichungen, trainiert auf log_effekte_v3 **1-fach**, 32k Fälle) entscheidet (CATEPolicy, Schwelle 0, first_only nachlegen); Aufbau F,
  12 Seeds, 2 Minuten.
- Ergebnis: **0,595 Abweichungen je Fall, 71,6 % konform** (Bank 0,666 / 65,4; Regel 0,586 / 72,0; Orakel 0,577 / 73,1; ol300 0,605 / 72,8).
  Gepaart: vs Regel −0,4 ± 0,6 pp konform (n.s.), vs ol300 −1,2 ± 1,0 pp (n.s.; Abweichungen 0,010 ± 0,020 weniger als ol300), vs Orakel
  −1,5 ± 1,2 pp (n.s.); Durchlaufzeit 0,33 ± 0,23 d kürzer als Regel (n.s.).
- Wahlen je Teilgruppe (`rollout_cf_20261123/forest_wahlen.md`, Anteil andere Option, Forest / Orakel / ol300): nachlegen ≥ 1,71 d
  0,78 / 0,81 / 0,67, übrige nachlegen 0,00–0,003 / 0 / 0,002–0,07; konzept < 11k 0,006 / 0 / 0,25; konzept ≥ 11k 0,30 / 0,81 / 0,34;
  leads < 11k 1,00 / 1,00 / 0,33, übrige leads 0,015 / 0 / 0,07; nach V. 0,12–0,17 / 0 / 0,38–0,40.
  → **Der Forest lernt die Heterogenität** (trennt die Teilgruppen fast wie das Orakel, Ausnahme konzept ≥ 11k mit kleinem Effekt), das PSP
  nicht (gleichmäßig 7–40 % andere Option). Online landen trotzdem beide auf Regel-Niveau: der Forest schätzt wie das Orakel die Wirkung
  **mit der Bank an den übrigen Punkten** (z. B. leads < 11k zurückziehen hilft nur, weil es den schlechten Bank-Entscheid an konzept
  umgeht), und die Punkt-Effekte überlappen (11-23, wahrheit_f / wahrheit_f_regel). Die beste Kombination mit der Regel sonst (≈ 76,3 %)
  verlangt eine Politik, die ihre eigenen späteren Entscheidungen berücksichtigt; weder Forest noch PSP tun das. Anteil Wahlen wie die
  Kombination: Regel 0,77, ol300 0,72, Orakel 0,64, Forest 0,62.
- Folgerung: Online-Konformität allein trennt die Lerner hier nicht; die Wahl je Teilgruppe zeigt, dass der Forest die fallweisen Effekte
  trifft und das PSP nicht.

## 2026-11-24 10:05: Lernbarkeitstest, Variante sn (nur Statik-Abbildung) – keine Trennung der Gruppen

- `k3x4sn_konzept_bearbeiten` (warm von k3x4ol, Statik-Abbildung mit 0 begonnen, nur sie trainiert, LR 1e-2, 2 Epochen, 39.154 Proben):
  Trainingsverlust −3,70 → −3,79, Val-Verlust 16,50 → 16,54. Abbildung wächst auf Norm 0,69 (k3x4sd nach 5 Epochen mit 1e-3: 0,23);
  Betragsspalte ist mit 0,30 die größte (übrige 0,17–0,27).
- Teacher Forcing (`statik_decoder_20261124/lernbarkeit_uebergang_sn_vorab.md`, 120 Fälle je Gruppe, 10 Ziehungen):
  P(A_Complete direkt nach dem ersten) **0,117 / 0,120** (< 11k / ≥ 11k; k3x4ol 0,109 / 0,107; Wahrheit 0,275 / 0); gezogen 12,1 / 11,6 %.
  → Beide Gruppen steigen um ~0,01, kein Unterschied. Selbst ein eigener Pfad mit dem Betrag in jedem Decoder-Schritt und hoher Lernrate
  bringt den Betrag nicht in diesen Übergang; der Gradient der Abbildung dient offenbar anderen Zielen (Zeiten / übrige Schritte).
- Variante sno (Abbildung + Event-Kopf) läuft (Beginn 09:46); danach volle Prüfung `lernbarkeit_uebergang.md` und gezogene Raten.

## 2026-11-24 08:50: Simulator-Basis lernt den betragsabhängigen Übergang auch nicht; Pipeline nach Filter-Fehler fortgesetzt; Lernbarkeitstest läuft

- Simulator-Basis `simv3_s60_zaehler_zeit_tf1` (von Grund auf, alle Prefixe, log_effekte_v3, 10 Epochen, Val-Verlust 12,27) fertig 03:50.
  Die Pipeline (teil2) brach 03:51 im Log-Filter ab: `PSPModel.view` liefert CSV-Text (StringIO), der Filter las ihn als Tabelle.
  Korrigiert in `sim_basis_20261123/log_filter.py` (read_csv; Probelauf: 13 von 128.000 Fällen entfernt – 4 mit seltenen Events wie
  W_Personal Loan collection, 9 mit unbekannten Mitarbeitern), fortgesetzt ab Schritt 2 mit `data/bpic17_psp_konformanz_sim_basis_teil3.sh`
  (tmux psp_simbasis3, 08:35; Schritte 3–4 unverändert aus teil2: 8 Netze simv3ol, Hülle, Diagnose, Online konformanz_sim).
- Teacher Forcing (`statik_decoder_20261124/uebergang_lehrer_simbasis.md`) auf der Simulator-Basis: P(A_Complete direkt nach dem ersten)
  0,113 / 0,108 (< 11k / ≥ 11k; Wahrheit 0,275 / 0), W_Validate fehlt nach annehmen 0,25 / 0,26 (wahr 0,27 / 0,71). → Auch von Grund auf
  auf Simulator-Daten mit allen Prefixen lernt das Netz den Übergang nicht betragsabhängig – **nicht der Warmstart vom echten Log**,
  sondern eine Eigenschaft von Architektur/Training. (Randrate gut getroffen; annehmen-Netz der Basis zieht 2–3 % doppelte A_Complete, wahr 0.)
- Lernbarkeitstest (Nutzer: „ja können wir machen“) läuft: `data/bpic17_psp_lernbarkeit_statik.sh` (tmux psp_lernbar, Log
  `statik_decoder_20261124/lernbarkeit.log`), psp_model `static_only` / `static_only_output` (`--static-only`, `--static-only-output`;
  ohne Schalter unverändert; Probelauf 2.000 Fälle: nur Statik-Abbildung und Event-Kopf geändert, alles andere bitgleich zu k3x4ol).
  Netz vervollständigen warm von k3x4ol, Statik-Abbildung mit 0 begonnen, Rest eingefroren: sn = nur Abbildung (LR 1e-2), sno = Abbildung
  + Event-Kopf (1e-2 / 1e-3), je 2 Epochen; danach Teacher Forcing (lernbarkeit_uebergang.md) und gezogene Raten je Hülle.

## 2026-11-24 01:40: static_in_decoder – Tor an konzept nicht bestanden; das Netz lernt den Effekt-Übergang selbst nicht (auch mit dem Betrag in jedem Decoder-Schritt)

- Pipeline psp_statik: beide konzept-Netze k3x4sd fertig (00:54 / 01:11, 5 Epochen, Verlaufskurven wie bei k3x4ol), Zwischenhülle
  gebaut. `diagnose/konzept_effekt_gezogen_sd.md`: gezogen A_Complete doppelt 10,4 / 8,4 % (< 11k / ≥ 11k; k3x4ol 10,1 / 8,1; Log 29,9 / 0),
  W_Validate fehlt 32,4 / 33,3 % (k3x4ol 33,8 / 34,5; Log 27,6 / 68,2) → **Tor nicht bestanden** (+2,0 / +0,9 Punkte statt ≥ 10),
  Pipeline wie vorgesehen beendet; keine weiteren Netze, kein Online-Lauf. Die Sonde (sonde_betrag_sd) brach ab: Hook-Nummern-Kollision –
  die gepickelte Hülle bringt den Hook `_keep_static` mit Nummer 0 mit, der neue Hook der Sonde bekommt im neuen Prozess wieder Nummer 0
  und überschreibt ihn (Fehler der Sonde, nicht des Modells; ohne fremde Hooks läuft `_keep_static` bei jedem Encoder-Aufruf, die
  Zwischenhülle hätte sonst wegen fehlender Merkmale abgebrochen).
- Gelernte Gewichte (`psp_model_durchlaufzeit_k3x4sd_konzept_*.pkl`, letzte Epoche): statische Abbildung Norm 0,23 / 0,25 gegenüber 5,6
  der Event-Eingangsprojektion, alle 11 Spalten gleich klein (0,04–0,11, die Betragsspalte 0,08) – Größe einer Zufallswanderung, kein
  gerichtetes Signal. Betrag kodiert per StandardScaler (Mittel 15.217, SD 9.898): 11.000 € → −0,43, 10.000 → −0,53, 11.500 → −0,38; die
  Betragsspalte verschiebt die Decoder-Eingabe zwischen 5.000 und 20.000 € nur um 0,12.
- **Teacher Forcing** (`statik_decoder_20261124/uebergang_lehrer.py`/.md, 5 min, keine Hooks): an 4 × 120 Bank-Zuständen die wahre
  Fortsetzung nach der Option bis einschließlich zum ersten A_Complete erzwungen. P(nächstes = A_Complete) aus den mittleren Logits:
  k3x4ol 0,109 / 0,107, k3x4sd 0,102 / 0,098 (< 11k / ≥ 11k); Wahrheit im Bank-Lauf 0,275 / 0. Gezogen genauso (0,11 / 0,10). Annehmen-Netz,
  freier Rest nach erzwungenem A_Complete: W_Validate fehlt 0,37 / 0,36 (k3x4ol), 0,34 / 0,35 (k3x4sd); wahr 0,27 / 0,71.
  → Der Betrag geht nicht erst beim Ziehen über viele Schritte verloren: **das Netz hat den Übergang nie betragsabhängig gelernt**, nur die
  Randrate. Die Sonde von 23:30 (Verblassen) war eine Folge, nicht die Ursache.
- Trainingsdaten im Netz geprüft (encoder_decoder.event_log von k3x4sd_konzept_bearbeiten, 83.201 Fälle): nach „vervollständigen“ folgt dem
  ersten A_Complete direkt ein zweiter (1 ms) bei < 11k in 29,8 %, bei ≥ 11k in 0,0 % (18.830 / 20.162 Fälle) → Daten und Eingang stimmen.
- Folgerung: ein Optimierungsproblem (warm von Netzen, die den Betrag ignorieren; LR 1e-4; ein Übergang je Probe unter ~60 Schritten und
  den Zeitverlusten, GradNorm-Gewichtung unbekannt – nicht protokolliert), keine fehlende Information. Vorschlag (braucht OK): Lernbarkeits-
  test – nur die statische Abbildung (ggf. + Ausgabeschicht) trainieren, Rest eingefroren, hohe LR, 1–2 Epochen am vervollständigen-Netz,
  dann uebergang_lehrer.py; trennt „Signal blockiert“ von „zu schwach / zu langsam“.

## 2026-11-23 23:45: static_in_decoder gebaut, geprüft, Training gestartet (Nutzer: „ja“)

- psp_model `static_in_decoder` (Schalter in params, `--static-in-decoder` in train_psp_real.py): Forward-Hook `_keep_static` am Encoder
  hält die kodierten statischen Merkmale (11 Werte: Einbettungen LoanGoal / ApplicationType + Betrag) je Batch fest, `_StaticProjection`
  addiert sie linear abgebildet (128 × 11, mit 0 begonnen) in jedem Decoder-Schritt auf die Eingangsprojektion (vor LayerNorm), wie
  decoder_context. Fehlen sie oder passt der Batch nicht → Abbruch. Eigene Lernrate `static_learning_rate` (`--static-learning-rate`).
  `_load_net` erkennt die Abbildung im Checkpoint. Sicherung der Dateien vorher: `statik_decoder_20261124/*.bak`.
- Prüfungen: test_rollout.py vergleich (Ziehungen bisheriger Modelle wie vor allen Änderungen) **bitgenau gleich**; test_statik.py: k3x4ol
  mit Null-Gewichten bitgenau gleich, mit Gewichten ≠ 0 verschieden, Speichern/Laden gleich → OK. Probelauf (2.000 Fälle, 1 Epoche,
  warm von k3x4ol_konzept_bearbeiten): Training, Checkpoint-Laden, Ziehen ok; neue Gewichte mit LR 1e-4 nur |w| ≤ 4e-4, mit 1e-3 ≤ 4e-3.
- Pipeline `data/bpic17_psp_statik_decoder.sh` (tmux psp_statik, Fortschritt `statik_decoder_20261124/fortschritt.log`): 8 Netze k3x4sd
  warm von ihren k3x4ol-Netzen, Rezept wie k3x4ol, LR 1e-4 / Statik 1e-3, 5 Epochen; zuerst die 2 konzept-Netze, dann Prüfung an konzept
  (konzept_effekt_gezogen_sd, sonde_betrag_sd) mit Tor ≥ 10 Punkte Gruppenunterschied (Wahrheit 30 / 41, k3x4ol 2 / 1); nur bei
  bestandenem Tor die übrigen 6 Netze (ein Strang, Speicher-/Trainingsgrenze), Hülle k3x4sd, Online-Arm konformanz_sd (12 Seeds, 300
  Ziehungen, gepaart mit konformanz_ol300) nach dem Ende der Simulator-Basis-Pipeline.

## 2026-11-23 23:30: Sonde – der Betrag verblasst im Decoder, bevor die Effekt-Events gezogen werden

- `diagnose/sonde_betrag.py` (Nutzer: „ja, mach die Sonde“; k3x4ol schlank, keyed_noise; 800 frische konzept-Zustände, 400 je Gruppe,
  5 Ziehungen je Fall und Netz; Zustände h + c über Forward-Hooks, logistische Regression, 5-fach GroupKFold nach Fall; 8 min;
  `sonde_betrag.md`). AUC für „Betrag < 11k“ (0,5 = nicht ablesbar):
  - Netz „vervollständigen“: Encoder nach Option **0,69**, Decoder Schritt 0 / 2 / 4 / 6 / 10 / 20: 0,65 / 0,58 / 0,54 / **0,50** / 0,51 / 0,49.
    Erster gezogener A_Complete im Median bei Schritt 8 → dort ist der Betrag nicht mehr ablesbar.
  - Netz „annehmen“: Encoder **0,93**, Decoder Schritt 0 / 4 / 8 / 10 / 12 / 15 / 20: 0,92 / 0,90 / 0,86 / 0,74 / 0,63 / **0,51** / 0,50.
    Erster A_Complete bei Schritt 6; W_Validate application kommt danach → der Betrag verblasst ungefähr dort, wo der Effekt wirken müsste.
- Deutung: Hypothese 1 gestützt. Der Decoder trägt den Betrag nur wenige Schritte (ohne Statik im Decoder muss er im Zustand überleben);
  beim Netz „vervollständigen“ ist er schon im Encoder-Zustand schwach. Lineare Sonde = untere Grenze der enthaltenen Information, aber
  der Verlauf über die Schritte ist eindeutig. Gleiches Muster wie das Lead-Gedächtnis (16.11.).
- Abhilfe (braucht OK): statische Merkmale in jeden Decoder-Schritt (Schalter in params, neue Eingänge mit Null-Gewichten → Netz anfangs
  unverändert; 8 Netze von k3x4ol aus nachtrainieren), danach konzept_effekt_gezogen.py + sonde_betrag.py erneut, erst dann online.

## 2026-11-23 23:10: Hypothese 1 bestätigt – k3x4ol zieht beide konzept-Effekte unabhängig vom Betrag (gemittelt über die Gruppen)

- `diagnose/konzept_effekt_gezogen.py` (k3x4ol schlank, keyed_noise; 240 frische konzept-Zustände aus den Bank-Läufen, 120 je Gruppe,
  30 Ziehungen je Option, 4 min; `konzept_effekt_gezogen.md`). Anteil je Fall ab dem Wahlpunkt, < 11k / ≥ 11k:
  - Netz „vervollständigen“, A_Complete doppelt: gezogen **10,1 / 8,1 %**; Trainings-Log x4 29,9 / 0,0 %; Bank-Lauf simuliert 29,7 / 0,0 %.
  - Netz „annehmen“, W_Validate application fehlt: gezogen **33,8 / 34,5 %**; Trainings-Log 27,6 / 68,2 %; Bank-Lauf 24,5 / 70,2 %.
  - Nebenbei: „vervollständigen“, W_Validate fehlt: gezogen 16,0 / 15,0 %, Log 32,8 / 16,6 % – auch dort flach.
- → Die gezogenen Suffixe hängen nicht vom Betrag ab; beide Netze ziehen ungefähr eine über die Gruppen gemittelte Rate (doppelter
  Abschluss sogar darunter: 9 % statt gepoolt ≈ 14 %). Das erklärt die flache PSP-Differenz bei konzept (+0,02 statt +0,53 / −0,06).
- Offen: ob der Betrag schon im Encoder-Zustand fehlt oder erst im Decoder verloren geht (lineare Sonde auf den Encoder-Zustand würde das
  trennen). Mögliche Abhilfe (nicht umgesetzt, braucht OK): Statik in jeden Decoder-Schritt (neue Eingänge mit Null-Gewichten
  initialisieren, 8 Netze nachtrainieren).

## 2026-11-23 23:00: Warum entscheidet das PSP bei Conformance schlecht? – Effekt steht klar im Trainings-Log, das PSP lernt ihn nicht

- Einfacher Gruppenvergleich im Trainings-Log (log_effekte_v3, 32k Fälle, Bank-Entscheidungen, Abweichungen aus
  rollout_cf_20261123/abweichungen_je_fall.csv; andere − Regel-Option) gegen Wahrheit (wahrheit_effekte_v3) und PSP online (ol300,
  Mittel der geschätzten Differenz aus entscheidungen.csv):
  konzept < 11k **+0,54** / +0,53 / **+0,02**; konzept ≥ 11k +0,01 / −0,06 / +0,02; leads < 11k **−0,35** / −0,43 / **+0,05**;
  leads ≥ 11k +0,08 / +0,08 / +0,15; nach V. −0,02 bis −0,01 / +0,05 bis +0,09 / ≈ 0; nachlegen < 0,84 d – / +1,38 / +0,49.
- Kein Confounding: die Bank wählt fast unabhängig vom Betrag (konzept vervollständigen 62,5 % bei < 11k, 70 % bei ≥ 11k; leads
  Rückruf 20 / 20 %). Der Effekt ist also ohne Adjustierung direkt aus den Daten ablesbar – das PSP bildet ihn nicht ab.
- PSP-Differenz bei konzept ist über alle Betragsklassen flach (0,01–0,03 von 0–5k bis > 20k): keine Wechselwirkung Option × Betrag
  gelernt. Bei leads steigt sie mit dem Betrag (0,02 → 0,17), aber auf falschem Niveau.
- Niveau zu hoch: geschätzte Abweichungen der gewählten Option 0,72–1,09 je Fall, tatsächlich 0,52–0,72 (passt zu ziehfehler.md vom
  21.11.: 15–30 % der gezogenen Spuren mit nie beobachtetem Übergang, ≈ +0,35 Abweichungen je Spur).
- Architektur: statische Merkmale (Betrag, Ziel, Antragsart) gehen nur in den Encoder (an jeden Encoder-Schritt angehängt,
  dropout_uncertainty_encoder.py:211–221); der Decoder bekommt sie nicht (forward: Event, hx, condition_event, counts). Der doppelte
  A_Complete (30 % bei < 11k nach „vervollständigen“) entsteht viele Decoder-Schritte später → der Betrag muss im versteckten Zustand
  überleben; dasselbe Muster wie das fehlende Lead-Gedächtnis (16.11.).
- **Nachtrag 23:05 (Modellbezug)**: Gruppenmittel auch auf dem Trainings-Log von k3x4ol (log_effekte_v3_x4, 128k Fälle,
  `rollout_cf_20261123/gruppenmittel_log_effekte_v3_x4.md`): konzept < 11k +0,515 ± 0,012, ≥ 11k +0,04; leads < 11k −0,38, ≥ 11k +0,12;
  nach V. −0,05 / 0,00; Bank-Anteile 62 / 70 % bzw. 21 / 20 % → gleich wie auf dem 1-fach-Log. Architektur an den geladenen k3x4ol-Netzen
  geprüft (Encoder static_input_size 11, Decoder ohne Statik). Alles in diesem Eintrag bezieht sich auf k3x4ol (ol300) bzw. dessen
  Trainings-Log, **außer** den 15–30 % Spuren mit nie beobachtetem Übergang (ziehfehler.md 21.11., Modell k3) und dem Lead-Gedächtnis
  (16.11., Modelle vom echten Log).
- Hypothesen (nicht geprüft): (1) Statik nur im Encoder + seltenes fernes Event → nicht gelernt; (2) Next-Event-Verlust gewichtet ein
  Event in 30 % einer Teilgruppe kaum; (3) Ziehartefakte erhöhen Niveau und Streuung → mehr „nicht unterscheidbar“; (4) Entscheidung
  nach mittleren Abweichungen, Bewertung nach Anteil konformer Fälle.

## 2026-11-23 22:40: Rollout online fertig (konformanz_ol_ro, 12 Seeds) – schlechter als die Kontrolle: −3,0 ± 1,0 pp konform

- 12 Seeds × 200 Fälle (konform / Abweichungen je Fall / DLZ): **ol_ro 69,7 % / 0,623 / 20,70**; Kontrolle ol300 72,8 / 0,605 / 20,70;
  Regel 72,0 / 0,586; Orakel 73,1 / 0,577; ol 70,9 / 0,610; Bank 65,4 / 0,666.
- Gepaart ro − ol300 **−3,0 ± 1,0 pp** (9/12 Seeds negativ, signifikant), Abweichungen +0,018 ± 0,029 (n. s.), DLZ +0,01 ± 0,48;
  − Regel −2,2 ± 1,2; − Orakel −3,3 ± 1,0; − ol −1,1 ± 1,0; − Bank +4,3 ± 1,4. Zwischenstand 22:15 (8 Seeds, −3,9) bestätigt.
- Wahlen (`diagnose/wahl_je_gruppe.md`, 12 Seeds): leads < 11k andere 33 → 1,6 % (Verlust je Entscheidung gegen „Bank sonst“
  0,29 → 0,43); konzept < 11k andere 40 → 59 % (0,21 → 0,31); konzept ≥ 11k 43 → 59 % (leicht besser); nach V. keine 40 → 57 %, Car
  38 → 29 %; nachlegen unverändert. Verlustsumme 377 → 586. Übereinstimmung mit dem Forest sinkt sogar: 74 → **65,5 %**
  (`rollout_cf_20261123/uebereinstimmung_forest_konformanz_ol_ro.md`; leads 52 %, konzept 45 %, nach V. 51 %, nachlegen 93 %).
- Fazit: Rollout mit Forest an späteren Punkten, während online das PSP selbst später entscheidet, schadet (inkonsistente Politiken,
  s. 22:15/22:30). Bei leads < 11k entfernt sich das PSP vom Forest (Forest 100 % andere, PSP 1,6 %).

## 2026-11-23 22:30: Entscheidet das PSP wie der Forest? – nur in 74 % der Online-Zustände; der Forest selbst wählt fast wie das Orakel

- `rollout_cf_20261123/uebereinstimmung_forest.py` (7 s): an jedem Online-Zustand der Kontrolle konformanz_ol300 (5.940 erste Besuche)
  die Wahl des Conformance-Forests berechnet und mit der PSP-Wahl verglichen. Ergebnis `uebereinstimmung_forest_konformanz_ol300.md`.
- Gleiche Wahl gesamt **74 %**: nachlegen 96 %, leads 65 %, nach V. 58 %, konzept 55 %. Nach Abstand der PSP-Schätzungen (|Δ erwartete
  Abweichungen|): < 0,02 → 49 %, 0,02–0,05 → 56 %, 0,05–0,1 → 61 %, 0,1–0,2 → 67 %, ≥ 0,2 → 93 %. Die Abweichungen vom Forest sind also
  überwiegend Rauschen (kleine Abstände ≈ Münzwurf), dazu eine Verzerrung bei leads < 11k (PSP andere 33 %, Forest 100 %).
- Anteil „andere Option“ Forest / PSP / Orakel (Wahrheitstabelle Bank sonst) je Teilgruppe: konzept < 11k 0 / 40 / 0 %; konzept ≥ 11k
  38 / 44 / 81 % (Wahrheit nur −0,06); nach V. keine 13 / 41 / 0, Car 18 / 39 / 0; nachlegen < 0,84 d 0 / 0 / 0, 0,84–1,71 1 / 7 / 0,
  ≥ 1,71 99 / 71 / 81; leads < 11k 100 / 33 / 100, sonst 1,5 / 7 / 0. → **Der Forest trifft die Wahrheitstabelle in fast jeder
  Teilgruppe** (Orakel-Arm 73,1 % geprüft: wählt wie die Tabelle).
- Folgerung für den Rollout: Im Rollout entscheidet später der Forest ≈ Orakel, online entscheidet das PSP und stimmt an konzept / nach V.
  nur zu 55–58 % mit ihm überein – passt zur Erklärung des schlechteren Rollout-Arms (22:15). Damit der Rollout konsistent ist, müsste das
  PSP an den späteren Punkten ≥ ~90 % wie der Forest wählen; mit dem Rauschen (≈ 75 % der Entscheidungen unter der Rauschgrenze) ist das
  auch mit der Simulator-Basis unwahrscheinlich. Prüfbar mit demselben Skript auf konformanz_sim, sobald der Lauf da ist.
- Nicht gemessen: der Forest allein als Online-Politik (wäre nach dieser Übereinstimmung ≈ Orakel zu erwarten).

## 2026-11-23 22:15: Rollout online (konformanz_ol_ro), Zwischenstand 8 von 12 Seeds – schlechter als die Kontrolle (−3,9 ± 1,5 pp)

- Seeds 0–7 (gleiche Seeds bei allen Armen), konform: **ol_ro 68,8 %**, Kontrolle ol300 72,7, Regel 72,5, Orakel 72,6, ol 70,9.
  Gepaart ro − ol300 **−3,9 ± 1,5 pp** (6 von 8 Seeds negativ), − Regel −3,7 ± 1,3, − Orakel −3,8 ± 1,0; Abweichungen je Fall ro − ol300
  +0,012 ± 0,030 (n. s.). Vorläufig (nach dem 6-Seed-Artefakt von 18:00 Vorsicht), aber 2,7 SE.
- Wahlen ro gegen ol300 (`diagnose/wahl_je_gruppe.md`, jetzt mit x4, ol, ol300, ol_ro; Wahrheit „Bank sonst“ = wahrheit_effekte_v3):
  leads < 11k andere Option 33 → **1,5 %** (fast immer zurückziehen wie die Regel; Wahrheit Bank sonst: andere besser um 0,43, Regel sonst:
  Regel besser um 0,15); konzept < 11k andere 40 → **58 %** (Wahrheit: Regel/annehmen besser um 0,53 → schlechter); konzept ≥ 11k andere
  43 → 61 % (leicht besser, Wahrheit −0,06); nach V. keine andere 40 → 56 % (Wahrheit +0,05, leicht schlechter); nachlegen kaum verändert.
  Verlust je Entscheidung gegen „Bank sonst“: ol300 0,063, ol_ro 0,095; Hauptanteile leads < 11k und konzept < 11k.
- Deutung (Indiz, nicht bewiesen): Der Rollout bewertet eine Option so, als ob später der Forest entscheidet; online entscheidet später
  aber das PSP mit Rollout selbst, und das wählt anders (z. B. konzept < 11k nur 42 % annehmen, Forest ~80 %). Bei konzept profitiert
  der Zweig „Antrag vervollständigen“ im Rollout vom Forest an nach V./nachlegen, den es online so nicht gibt. Folgerung für echte
  Backward Induction: Rollout-Politik und ausgeführte Politik an späteren Punkten müssen gleich sein (z. B. online an späteren Punkten
  ebenfalls den Forest entscheiden lassen, oder Rollout mit der Politik, die tatsächlich danach entscheidet).
- Seeds 8–11 laufen (Ende etwa 23 Uhr).

## 2026-11-23 19:05: Kontrolle konformanz_ol300 fertig (12 Seeds) – 72,8 % konform, gleichauf mit Regel und Orakel; Kopplung + 300 Ziehungen helfen

- 12 Seeds × 200 Fälle, Mittel (konform / Abweichungen je Fall / DLZ Tage): **ol300 72,8 % / 0,605 / 20,70**; Regel 72,0 / 0,586 / 20,84;
  Orakel 73,1 / 0,577 / 20,49; x4 71,0 / 0,602 / 21,21; ol (100 Ziehungen, ohne Kopplung) 70,9 / 0,610 / 21,36; Bank 65,4 / 0,666 / 20,45.
- Paarweise ol300 − …: ol **+1,9 ± 0,9 pp** (≈ 2 SE; Kopplung + 300 Ziehungen bringen etwas), x4 +1,8 ± 1,2, Regel +0,8 ± 1,1 (n. s.),
  Orakel −0,3 ± 1,3 (n. s.), Bank +7,4 ± 1,4. Abweichungen gegen Regel +0,019 ± 0,029 (n. s.; die „signifikant schlechter“-Aussage von
  18:00 war ein Artefakt der 6 Seeds).
- Wahlen (Anteil Aktion bzw. Option): nachlegen senden 93 % (ol 89, Regel 100, Orakel 97); konzept annehmen 70 % (Regel 100, Orakel 7);
  nach V. annehmen 58 % (ol 52, Regel/Orakel 100); leads zurückziehen 81 % (ol 68, Regel 100, Orakel 53).
- Abstand zur besten Kombination gegen die Regel (≈ 76,3 %, wahrheit_f_regel) bleibt ~3,5 pp. Kontrolle für den Rollout-Arm
  konformanz_ol_ro (läuft seit 18:35, 8 Prozesse, 2 Durchgänge).

## 2026-11-23 18:00: Zwischenstand Kontrolle konformanz_ol300 (6 von 12 Seeds) – konform wie Regel, aber mehr Abweichungen je Fall

- Arm konformanz_ol300 = k3x4ol, schlank, keyed_noise, 300 Ziehungen, ohne Rollout (Kontrolle für konformanz_ol_ro). Seeds 0–5 fertig
  (je ~1,8 h), Seeds 6–11 laufen bis etwa 18:50.
- Seeds 0–5, gleiche Seeds bei allen Armen: konform ol300 **72,2 %**, Regel 71,8, Orakel 72,5, x4 71,3, ol (100 Ziehungen, ohne Kopplung) 71,2,
  Bank 65,4. Paarweise ol300 − Regel +0,5 ± 1,5 pp (n. s.), − ol +1,1 ± 1,0 pp (n. s.).
- Abweichungen je Fall dagegen: ol300 0,618, Regel 0,553, ol 0,577, x4 0,608, Bank 0,646 → ol300 − Regel **+0,064 ± 0,013 (signifikant
  schlechter)** – **FALSCH, Artefakt der 6 Seeds; mit 12 Seeds +0,019 ± 0,029, n. s., s. 19:05**, − ol +0,041 ± 0,032. Mehr konforme Fälle, aber die nicht konformen haben mehr Abweichungen.
- Vorläufig; Endergebnis mit 12 Seeds und danach der Paarvergleich mit Rollout (konformanz_ol_ro, Start nach ~18:50, 8 Prozesse, 2 Durchgänge,
  Ende etwa 23–24 Uhr).

## 2026-11-23 10:45: PSP + Causal Forest bei Unsicherheit (olsvcf) – gebaut, geprüft, Online-Test gestartet

- Nutzer: bei nicht unterscheidbaren Optionen (|Δ| < 1,96 · SE, gepaart über den Ziehungsindex) entscheidet ein Causal Forest.
  `policies/ev_policy/psp_cf_policy.py` (PSPCausalForestPolicy): dieselben Ziehungen wie PSPPolicy (outcome_samples), Δ und SE beste gegen
  zweitbeste Option; unsicher → Forest `models/cate_model_cf_durchlaufzeit_real_alle.pkl` (12.11., echter Log, kennt alle 4 Punkte und Optionen).
- Prüfung `psp_cf_20261123/test_gleichheit.py` (Seed 3, 12 Fälle): z = 0 → dieselben 33 Wahlen wie olsv; z = 1,96 → 5 von 28 Entscheidungen
  unsicher (Δ 0,4–1,5 d bei SE 0,6–0,8), der Forest wählt dort jedes Mal dieselbe Option wie das PSP (die Regel-Option).
- Online-Arm olsvcf_fest300 (Aufbau F, 12 Seeds, tmux psp_cf, `data/bpic17_psp_cf_online.sh`), gepaart mit olsv: bis zur ersten abweichenden
  Wahl identische Ziehungen. Erwartung: ≈ olsv, weil der Forest auf dem echten Log fast immer die Regel-Option wählt.

## 2026-11-23 14:35: Diagnose mit Rollout – leads < 11k kehrt sich wie erwartet um; Richtung gegen „Regel sonst“ 63 → 69 %

- `diagnose/konformanz_unsicherheit_ro.md` (k3x4ol, keyed_noise, 100 Ziehungen, gleiche 967 Zustände wie _crn), Δ je Teilgruppe ohne → mit Rollout
  (Wahrheit Bank sonst / Regel sonst): **leads < 11k −0,06 → +0,17 (−0,25 / +0,15)**; leads sonst +0,11 → +0,23 (+0,14 / +0,15); konzept ≥ 11k +0,07 → 0,00
  (−0,18 / −0,17); konzept < 11k +0,09 → +0,02 (+0,32 / +0,38, schlechter); nach V. keine −0,01 → −0,03 (+0,08 / −0,17); nach V. Car +0,00 → +0,10
  (+0,03 / −0,08, falsche Richtung); nachlegen-Gruppen fast unverändert.
- Gesamt: Vorzeichen richtig gegen Wahrheit „Regel sonst“ 63 → **69 %**, gegen „Bank sonst“ 68 → 68 %; nicht unterscheidbar 77 → 73 %.
- Deutung: Der Rollout tut, wofür er gedacht ist – bei leads < 11k schätzt das PSP jetzt den Effekt, der gilt, wenn später gut entschieden wird.
  Verzerrung bei konzept < 11k und nach V. Car bleibt bzw. verschiebt sich (Forest ≠ Regel; derselbe Netz zieht nach dem eingesetzten Event weiter).
  Online-Test konformanz_ol_ro folgt nach der Kontrolle.

## 2026-11-23 14:20: Rollout mit Causal Forest an späteren Wahlpunkten – gebaut, geprüft, Diagnose und Online gestartet

- Nutzer: „Setze eine Version auf, die mittels Causal Forest die späteren Entscheidungen in den Suffixen korrigiert (Rollout-Weg)“.
- Forest für Conformance `models/cate_model_cf_konformanz_simv3.pkl` (`rollout_cf_20261123/train_cf_konformanz.py`): log_effekte_v3 (32.000 Fälle,
  0,73 Abweichungen je Fall, 60 % konform), Outcome = −Abweichungen, CausalForestDML wie am 12.11. Testfälle, τ = Aktion − Referenz (> 0: Aktion weniger
  Abweichungen): nachlegen (Aktion weiteres Angebot) −0,26, konzept (Aktion annehmen) +0,28, nach V. (Aktion annehmen) +0,03, leads (Aktion Rückruf) +0,13.
- Rollout `policies/ev_policy/rollout.py` (ForestRollout): erreicht ein gezogener Suffix den Auslöser eines Wahlpunkts, setzt draw_cases (neuer
  Parameter force, psp_model.py) im nächsten Schritt die Option des Forests (Merkmale: Prefix + Options-Event + gezogene Events); Zeit und Rest zieht
  der Decoder; nachlegen nur beim 1. Besuch. Eingeschaltet über model.rollout (Hülle und alle Netze); ohne bleibt alles gleich.
- Prüfungen (`rollout_cf_20261123/test_rollout.py`): ohne Rollout **bitgenau gleiche Ziehungen** wie vor der Änderung (Sicherung psp_model_vor_rollout.py.bak);
  mit Rollout 478 Forest-Eingriffe in 320 Suffixen, nach jedem Auslöser die Option (zusätzlich prüft draw_cases jede erzwungene Zeile).
- Läuft (tmux psp_rollout, `data/bpic17_psp_rollout_cf.sh`): Diagnose je Teilgruppe mit Rollout (`diagnose/konformanz_unsicherheit_ro.md`), danach nach der
  Kontrolle konformanz_ol300 der Online-Arm **konformanz_ol_ro** (k3x4ol, keyed_noise, 300 Ziehungen + Rollout) – gepaart mit konformanz_ol300 unterscheidet
  sich nur der Rollout.

## 2026-11-23 14:00: Wie realistisch zieht olsv online? – Abläufe gültig, Häufigkeiten stimmen, aber keine fallgenaue Vorhersage

- `suffix_realismus_20261123/olsv_realismus.py` (400 Zustände = erste Besuche in Bank-Läufen Aufbau F, Seeds 0–11, je 30 Ziehungen mit der
  Option der Bank, keyed_noise wie online; echt = was der Simulator danach tat). Erster Lauf mit falscher Token-Trennung archiviert (fehler_trennung/).
- Über alle Punkte gezogen / echt: Restzeit 22,1 / 21,7 d (SD 14,7 / 13,5; Q90 41,4 / 36,6 – Schwanz etwas zu lang), Events 34,8 / 35,4,
  Angebote 1,15 / 1,14, O_Sent 1,30 / 1,30, Anrufe nach Angeboten 1,00 / 1,00. Unbekannte Übergänge (nie im echten Log) 0,66 / 0,00 je 100 Events.
- Ausgänge gezogen / Simulator: angenommen 57 / 59 %, **abgelehnt 15 / 6,5 %, abgebrochen 27 / 34,5 %**, ohne Ende 1,4 / 0,25 %. Der echte Log hat
  ≈ 55 / 12 / 33 % – olsv liegt bei den Ablehnungen näher am echten Log als der Simulator (Simulator lehnt zu selten ab).
- Je Fall: Fehler der Restzeit olsv = naiver Mittelwert (MAE 9,8–11,5 d), Korrelation mit der echten Restzeit −0,01 / 0,04 / 0,14 / 0,23
  (nachlegen / konzept / nach V. / leads) → die Ziehungen treffen die Verteilung, nicht den einzelnen Fall (wie bei allen Modellen auf BPIC17).

## 2026-11-23 13:25: Basis nur auf dem Simulator gestartet (Nutzer: „ja“) – Pipeline bpic17_psp_konformanz_sim_basis.sh

- tmux psp_simbasis, Fortschritt `results_100k/sim_basis_20261123/fortschritt.log`. Basis ZZ-TF1 auf log_effekte_v3 (32.000 Fälle, alle Prefixe,
  10 Epochen statt 15 – auf dem echten Log Plateau ab Epoche 9–12; ≈ 9 h), dann 4-facher Log ohne die ≈ 10 Fälle mit Kategorien außerhalb des
  Basisvokabulars (sonst bricht vocab_from ab), 8 Netze warm von der Basis (≈ 6–7 h), Hülle schlank + keyed_noise, Diagnose, Online konformanz_sim
  (300 Ziehungen). Kontrolle parallel auf der CPU: konformanz_ol300 (bisherige Netze, keyed_noise + 300 Ziehungen), damit sich der Effekt der Basis
  von Kopplung und Ziehungszahl trennen lässt. Ende ≈ 23.11. nachts / 24.11. Vormittag.
- 13:31: Fehler in Schritt 2 gefunden (Filter verglich Rohnamen mit Tokens Aktivität|Lifecycle → hätte alle Fälle entfernt). Steuerskript beendet,
  Basistraining und Kontrolle laufen weiter; Fortsetzung `data/bpic17_psp_konformanz_sim_basis_teil2.sh` (tmux psp_simbasis2) mit Filter über
  PSPModel.view und Sicherung (höchstens 1 % der Fälle).
- 14:56: Epoche 1 der Basis fertig (Laden: Spitze 32 GB; ≈ 78 min je Epoche) → Basis ≈ 03:00 am 24.11., Netze bis ≈ 10:00, Online konformanz_sim ≈ mittags.

## 2026-11-23 13:20: Conformance mit eingeschalteter Kopplung (keyed_noise) – ρ 0,08 → 0,41, aber kaum mehr unterscheidbar

- Kopie `models/psp_model_durchlaufzeit_option_learner_k3x4_schlank_crn.pkl`, Diagnose `diagnose/konformanz_unsicherheit_crn.md` (gleiche 967 Zustände,
  100 Ziehungen): ρ (Median) 0,08 → **0,41** (Zeit auf dem echten Log ≈ 0,7), SE 0,20 → 0,16 Abweichungen (−19 %), nicht unterscheidbar 81 → **77 %**;
  Wahl nach dem Vorzeichen von Δ richtig (gegen Wahrheit Regel sonst) unverändert 63 %. Hochgerechnet mit 300 Ziehungen: 55 % nicht unterscheidbar,
  35 % sicher richtig, 10 % sicher falsch.
- Mittleres Δ je Teilgruppe praktisch wie ohne Kopplung (Verzerrung bleibt: konzept ≥ 11k +0,07 statt −0,17, konzept < 11k +0,09 statt +0,38, leads und nach V. ≈ 0).
- Deutung: Die Kopplung war ein Versäumnis, erklärt aber nur einen kleinen Teil. Die Event-Wahl direkt nach der Option (Schlüssel = voriges Event)
  bleibt entkoppelt, und dort entstehen die Abweichungen. Hauptproblem: Effekte von 0,2–0,4 Abweichungen gegen SE 0,16 und die Verzerrung des Modells.
  Ein neuer Online-Lauf nur mit Kopplung lohnt kaum.

## 2026-11-23 13:03: Conformance-Ansatz (k3x4ol, olsv-Rezept) – 81 % der Entscheidungen nicht unterscheidbar, dazu Verzerrung

- `kuenstliche_effekte_20261120/diagnose/konformanz_unsicherheit.py` (967 Zustände wie konformanz_signal, 100 Ziehungen je Option wie online):
  Δ = Abweichungen andere − Regel-Option, gepaart je Ziehung; **nicht unterscheidbar 81 %** (echter Log, olsv, Durchlaufzeit: 23 % bei 300).
  SE je Entscheidung (Median) 0,20 Abweichungen, **ρ der Optionen nur 0,08** [Ursache FALSCH gedeutet: keyed_noise war in den Conformance-Hüllen
  k3x4 / k3x4ol gar nicht eingeschaltet (13:05 geprüft) – ρ 0,08 entspricht der Bedingung „schritt“ (Zeit: 0,09–0,15)].
- Mittleres Δ je Teilgruppe gegen die Wahrheit (Bank sonst / Regel sonst): nachlegen ≥ 1,71 −0,25 (−0,17 / −0,24) ✓; 0,84–1,71 +0,20 (+0,39 / +0,37);
  < 0,84 +0,50 (+1,34 / +0,84); **konzept ≥ 11k +0,10 (−0,18 / −0,17) falsches Vorzeichen**; konzept < 11k +0,07 (+0,32 / +0,38) zu klein;
  nach V. −0,04 / +0,01 (Regel sonst −0,17 / −0,08); leads < 11k +0,01 (−0,25 / +0,15).
- Hochrechnung (SE ∝ 1/√n, Δ aus 100 Ziehungen): nicht unterscheidbar 100 / 300 / 1000 → 81 / 58 / 33 %; von den sicheren Entscheidungen zeigen
  87 / 76 / 70 % in die Richtung der Wahrheit (Regel sonst). Wahl nach dem Vorzeichen von Δ (wie online) richtig in 63 %.
- **Deutung: beides.** Rauschen ist hier das größere Problem als auf dem echten Log (Effekte 0,2–0,4 Abweichungen bei SE 0,2; kaum Kopplung),
  aber auch mit unendlich vielen Ziehungen bliebe die Verzerrung (konzept ≥ 11k falsch, konzept < 11k / leads / nach V. ≈ 0). Hebel: mehr
  Ziehungen (300: SE 0,12) oder Kopplung der Event-Wahl über die Netze (ρ 0,08 → 0,7 wirkte wie dreifache Ziehungen); gegen die Verzerrung
  helfen sie nicht.
- **Korrektur 13:05:** Die Conformance-Hüllen hatten keyed_noise aus (bpic17_psp_konformanz_option_learner.sh und v3x4c bauten keine _crn-Kopie
  wie olsv). Die schwache Kopplung ist also vor allem ein Versäumnis, kein Wesensmerkmal von Conformance.

## 2026-11-23 12:05: Online PSP + Causal Forest (olsvcf_fest300) +2,64 – deckungsgleich mit der Regel

- Aufbau F, 12 × 200: **olsvcf +2,64 ± 0,35 d gegen die Bank**; gegen die Regel −0,01 ± 0,13 (gleich), gegen olsv +0,18 ± 0,24 (n.s.),
  gegen tlsvk +0,03 ± 0,32. Abweichungen von der Regel 0 / 0 / 0 / 0 % (olsv 0 / 3 / 0 / 0 %). Laufzeit wie olsv (≈ 69 min je Seed).
- Unsicher (|Δ| < 1,96 · SE) waren online 10,4 % der Entscheidungen mit Ziehen (688 von 6.632): nachlegen 13 %, konzept 8 %, nach V. 36 %,
  leads 8 % – weniger als die Hochrechnung aus der Diagnose (23 %). Der Forest entschied dort und wählte in 669 Fällen dasselbe wie das PSP;
  nur 19 Entscheidungen (0,3 %) änderte er, alle zur Regel-Option (12 davon nach V., Δ dort 0,02–0,45 d bei SE 0,5–0,8).
- Deutung: Der Forest beseitigt genau die restlichen Abweichungen von olsv (nahe-0-Fälle bei nach V.); auf dem echten Log ist das Ergebnis
  damit die Regel. Mehrwert wäre nur dort möglich, wo es fallabhängige Effekte gibt (Simulator mit Effekten; dafür fehlt ein Forest auf Conformance).

## 2026-11-23 11:00: Wie oft kann das PSP die Optionen nicht unterscheiden? (echter Log, Aufbau F)

- `suffix_verlust_20261119/unterscheidbarkeit.py` auf den Ziehungen der Wirkungsdiagnosen (300 Zustände, je Option 100 Suffixe, keyed_noise):
  nicht unterscheidbar = |Δ andere − Regel| < 1,96 · SE der gepaarten Differenz; 300 Ziehungen hochgerechnet (SE / √3); gewichtet nach Wahlen je Fall.
- Anteil nicht unterscheidbar bei 300 (100) Ziehungen: **tlsvk 29 % (56 %)**, olsv 23 % (49 %), tlsv 45 % (79 %), plsv 53 % (80 %),
  T-Learner ZZ-TF1 56 % (81 %). Je Punkt tlsvk: konzept 8 %, nach V. 3 %, nachlegen 1. Besuch 43 %, leads 37 %; olsv 22 / 23 / 27 / 18 %.
- „Sicher andere Option besser“ bei tlsvk und olsv 0 %; sonst ist die Regel-Option sicher besser. Auch die nicht unterscheidbaren Fälle zeigen
  meist in Richtung Regel (Δ > 0, nur unter der Schwelle) – daher online trotzdem nur 0–6 % Abweichungen.
- SE der Differenz je Entscheidung bei 300 Ziehungen 0,6–0,9 d → Effekte unter ≈ 1,2–1,8 d je Fall löst das PSP einzeln nicht auf.
- Für einen Rückfall (z. B. Causal Forest) bei Unsicherheit: betroffen wären ≈ 23–29 % der Entscheidungen der besten PSPs; auf dem echten Log
  wählt der Forest dort die Regel-Option, das Ergebnis bliebe ≈ gleich.
- Hochrechnung mehr Ziehungen (gleiche Daten, SE ∝ 1/√n): nicht unterscheidbar tlsvk 100 / 300 / 500 / 1000 → 56 / 29 / 23 / 14 %, olsv 49 / 23 / 16 / 9 %.
  Erwarteter Rückstand zur Regel bei 300 nur ≈ 0,03 d (prognose.md) → 500 Ziehungen brächten ≈ 0,01–0,02 d, online nicht messbar (SE ≈ 0,3);
  frühere Messung tl_fest500 gegen tl_fest300: −0,13 ± 0,28 d trotz weniger Abweichungen (8/10/39/20 → 4/6/36/13 %), Laufzeit ≈ 2,75×.

## 2026-11-23 10:30: Wahrheit mit der Regel als Basis – echter Spielraum über die Regel +4,3 pp konform; leads kehrt das Vorzeichen um

- `kuenstliche_effekte_20261120/wahrheit_f_regel.py` (72 Läufe, Aufbau F, Effekte v3, 12 Seeds). basis = Regel überall, reproduziert den
  Online-Arm regel exakt (Seed 0: 0,550 = 0,550; Mittel 0,586 Abw., 72,0 % konform).
- Stufe 1, andere − Regel-Option an einem Punkt bei Regel sonst (in Klammern: bei Bank sonst, wahrheit_f): konzept ≥ 11k −0,17 (−0,18),
  < 11k +0,38 (+0,32); **nach V. keine −0,17 (+0,08), Car/Übernahme −0,08 (+0,03)**; nachlegen ≥ 1,71 −0,24 (−0,17; nur 34 Fälle, SE 0,22),
  0,84–1,71 +0,37, < 0,84 +0,84; **leads < 11k +0,15 (−0,25)**, leads sonst +0,15. → Der leads-Vorteil bestand nur gegen die Bank-Wahl bei
  konzept (bestätigt 10:05); dafür lohnt nach V. jetzt die andere Option.
- Stufe 2 (kombi: konzept ≥ 11k, nach V. beide Gruppen, nachlegen ≥ 1,71 umgeschaltet, Regel sonst), direkt gemessen gegen basis:
  **−0,059 ± 0,028 Abweichungen je Fall, +4,3 ± 0,9 pp konform (≈ 76,3 % statt 72,0 %), Durchlaufzeit −0,76 ± 0,38 d**; Summe der Einzeleffekte −0,081.
  Auswahl und Messung auf denselben Seeds (leicht optimistisch).
- **Folgen:** (1) Das Orakel aus der Bank-Wahrheit (73,1 %) war nicht optimal – es schaltete leads < 11k um (schadet bei Regel sonst) und nach V.
  nicht. (2) Der echte Spielraum über die Regel ist ≈ 4 pp konform; konformanz_ol (70,9 %) liegt 5,4 pp unter diesem Ziel.
  (3) Die optimale Wahl an einem Punkt hängt davon ab, wer die späteren Punkte entscheidet. Das PSP zieht die späteren Punkte wie im Log
  (Bank) und schätzt damit die Bank-Wahrheit – es würde wie das alte Orakel leads < 11k umschalten. Für eine Policy, die alle Punkte selbst
  entscheidet, müsste die Bewertung die eigenen späteren Entscheidungen einbeziehen (z. B. beim Ziehen an späteren Wahlpunkten die
  Policy-Option erzwingen statt das Modell ziehen zu lassen).

## 2026-11-23 10:05: Wahrheit in Aufbau F gemessen – die Tabelle stimmt, aber die Effekte der Punkte überlappen (Orakel nur +0,009)

- `kuenstliche_effekte_20261120/wahrheit_f.py` (96 Läufe, Option nur für die 200 bewerteten Fälle an einem Punkt erzwungen, Bank an den anderen):
  andere − Regel-Option in Abweichungen je Fall (F / alte Tabelle): konzept ≥ 11k −0,18 / −0,06, < 11k +0,32 / +0,53; nach V. +0,08 / +0,05 und
  +0,03 / +0,09; nachlegen 0,84–1,71 +0,39 / +0,28, ≥ 1,71 −0,17 / −0,26, < 0,84 +1,34 / +1,38; leads < 11k −0,25 / −0,43, sonst +0,14 / +0,08
  (SE 0,04–0,10). **Gleiche Vorzeichen überall** → meine Vermutung 09:20 („Tabelle gilt in F nicht“) war FALSCH. Erwarteter Vorsprung
  eines Orakels nach F-Wahrheit 0,15 Abweichungen je Fall (alte Tabelle 0,19), online 0,009.
- **Ursache: die Punkte wirken nicht unabhängig.** Jede Wahrheit gilt bei Bank an den anderen Punkten. Beispiel Application_701 (6.000 €):
  Regel → leads zurückziehen, konzept A_Accepted; Orakel → leads Rückruf, danach erreicht der Fall den Konzept-Punkt gar nicht mehr mit zwei
  Optionen (W_Complete suspend, später nach V.). Online erreichen im Orakel-Lauf nur 56 statt 685 Fälle < 11k den Konzept-Punkt, dafür
  1.537 statt 371 den Punkt nach V. Der leads-Gewinn (Rückruf) in der Einzelwahrheit besteht offenbar großenteils darin, der schlechten
  Bank-Wahl bei konzept < 11k auszuweichen – entscheidet die Regel konzept schon richtig, bleibt davon kaum etwas übrig.
- Das Orakel entscheidet je Gruppe genau wie seine Tabelle (konzept ≥ 11k und leads < 11k 100 % andere, nachlegen ≥ 1,71 81 %); die Regel wählt
  nachlegen bei jedem Besuch O_Sent, Orakel und Konformanz-Arme nur beim 1. Besuch (danach Bank).
- Folge für das PSP: KonformanzPolicy (wie die Einzelwahrheit) bewertet jede Wahl mit Suffixen, in denen die späteren Punkte wie im Log (Bank)
  entschieden werden – nicht so, wie die Policy selbst später entscheidet. Bei überlappenden Effekten ist das kurzsichtig.
- Nächster Schritt (vorgeschlagen, nicht gestartet): Wahrheit gegen die Regel als Basis (Regel an allen anderen Punkten, eine Teilgruppe
  umgeschaltet) – zeigt den echten Spielraum über die Regel hinaus.

## 2026-11-23 09:20: Online Conformance-Option-Learner (konformanz_ol) 70,9 % konform = konformanz_x4 – und das Orakel zeigt: die Wahrheitstabelle gilt in Aufbau F kaum [Deutung der Wahrheitstabelle FALSCH, s. 10:05]

- Aufbau F mit Effekten v3, 12 × 200 (`kuenstliche_effekte_20261120/online_konformanz.md`): Abweichungen je Fall / konform / Durchlaufzeit
  bank 0,666 / 65,4 % / 20,45 d; konformanz (k3) 0,642 / 69,5 % / 21,44; **konformanz_ol 0,610 / 70,9 % / 21,36**; konformanz_x4 0,602 / 71,0 % / 21,21;
  regel 0,586 / 72,0 % / 20,84; orakel 0,577 / 73,1 % / 20,49. Gepaart: ol − x4 0,008 ± 0,036 Abw., konform −0,2 ± 1,0 pp (gleich);
  Regel besser als ol um 0,025 ± 0,030 Abw. / 1,1 ± 1,3 pp (n.s.); Orakel besser als ol um 0,033 ± 0,041 / 2,2 ± 1,3 pp.
- Wahlen je Teilgruppe (`diagnose/wahl_je_gruppe.md`, erste Besuche der bewerteten Fälle; Anteil andere Option ol / x4, richtig wäre):
  nachlegen ≥ 1,71 d 64 / 34 % (andere) → ol jetzt meist richtig; leads < 11k 41 / 21 % (andere) → besser, aber halb zufällig;
  konzept < 11k 45 / 56 % (Regel), konzept ≥ 11k 45 / 66 % (andere), nach V. 44–45 / 57–67 % (Regel) → nahe Münzwurf, weil die geschätzten
  Unterschiede dort ≈ 0 sind. Erwarteter Verlust gegen das Orakel laut Wahrheitstabelle: ol 450, x4 545 Abweichungen auf 2.400 Fälle (−18 %).
- **Widerspruch:** Laut Wahrheitstabelle müsste das Orakel die Regel um ≈ 0,16 Abweichungen je Fall schlagen (vor allem leads < 11k: −0,43 je
  Entscheidung bei ≈ 680 Entscheidungen), online sind es 0,009. Die Wahrheit (`wahrheit.py`) stammt aus Läufen, in denen die Option für ALLE
  Fälle erzwungen wurde (4.000 Fälle, 3 Saaten, Bank an den anderen Punkten); in Aufbau F entscheidet die Policy nur für 200 bewertete Fälle.
  Systemeffekte und Paarungsrauschen machen die Tabelle für F offenbar ungültig – sie taugt weder als Maßstab für die Diagnose noch zeigt F
  Spielraum (Orakel − Regel ≈ 1 pp konform). Der Gewinn von ol in der Diagnose (nachlegen ≥ 1,71) lässt sich so online nicht nachweisen.
- Durchlaufzeit: die Konformanz-Arme sind 0,5–0,9 d langsamer als Regel und Bank (nicht ihre Zielgröße).
- Vorschlag (nicht gestartet): Wahrheit direkt in Aufbau F messen (Option nur für die bewerteten Fälle an einem Punkt erzwingen, je Punkt × Option
  × 12 Seeds = 96 kurze Läufe, CPU, Minuten); damit Orakel und Diagnose neu bewerten.

## 2026-11-23 08:35: Conformance-Option-Learner (k3x4ol) – Diagnose je Teilgruppe: nachlegen ≥ 1,71 jetzt gelernt, konzept < 11k und leads < 11k weiter nicht

- 8 Netze (je Wahlpunkt und Option) auf dem 4-fachen v3-Log, warm von den k3x4-Armen, nur Stufe A (kein Suffix-Verlust), keine Kalibrierung;
  Training 19:11–01:49. Diagnose `kuenstliche_effekte_20261120/diagnose/konformanz_signal_ol.md`: 967 Zustände (Bank entscheidet), je Option 50
  Ziehungen, k3x4 und k3x4ol auf denselben Zuständen. Erwartete Abweichungen je Fall, andere − Regel-Option (Wahrheit / k3x4 / k3x4ol, SE ≈ 0,03):
  - nachlegen ≥ 1,71 d: −0,26 / +0,06 / **−0,24** → jetzt richtig (k3x4 falsches Vorzeichen)
  - nachlegen 0,84–1,71 d: +0,28 / +0,40 / +0,20; nachlegen < 0,84 d: +1,38 / +0,73 / +0,45 → Richtung beide richtig, Betrag zu klein
  - konzept ≥ 11k: −0,06 / −0,03 / +0,11 (k3x4ol knapp falsch); konzept < 11k: +0,53 / +0,09 / +0,11 → Richtung richtig, Effekt kaum gelernt
  - nach V. keine: +0,05 / −0,03 / 0,00; nach V. Car/Übernahme: +0,09 / −0,11 / +0,01 (k3x4 falsch, k3x4ol ≈ 0)
  - leads < 11k: −0,43 / +0,12 / **0,00** (nicht mehr falsch, aber nicht gelernt); leads keine: +0,08 / +0,12 / +0,16
- Deutung: getrennte Netze lernen den zeitabhängigen Effekt beim Nachlegen (Prefix-Dauer) und beseitigen zwei falsche Vorzeichen; der Effekt
  „W_Complete doppelt → A_Complete doppelt“ bei kleinen Beträgen und der leads-Effekt bleiben ungelernt. Gezogene Spuren haben weiter zu viele
  Abweichungen (Regel-Option ≈ 0,9–1,25 je Fall, echt ≈ 0,6).
- Hinweis: Die Zustände weichen von der Diagnose 11-22 01:25 ab (andere Gruppengrößen trotz gleicher Saaten); gepaart ist nur innerhalb eines Laufs.
- Online: erster Versuch 02:04 vom OOM-Killer beendet (12 Prozesse × 10 GB: jedes Netz trug den kodierten 4-fach-Log mit, 0,6 GB je Netz;
  der tmux-Scope wurde mit beendet). Schlanke Hülle ohne den Log (`huelle_schlank.py`, 46 MB statt 5 GB, 95 von 95 Entscheidungen gleich);
  Online-Auswertung konformanz_ol neu ab 08:29 (12 Prozesse, tmux psp_k3ol_online).

## 2026-11-22 21:50: S-Learner je Wahlpunkt (plsv_fest300) +1,49 – Optionseffekt geschrumpft, nachlegen falsch; Diagnosefehler bei Hüllen korrigiert

- Aufbau F, 12 × 200, 300 Ziehungen, keyed_noise, first_only: **plsv +1,49 ± 0,46 gegen die Bank**; Regel schneller um 1,14 ± 0,26,
  tlsvk um 1,12 ± 0,29, olsv um 0,97 ± 0,20 (alle signifikant). Abweichungen von der Regel konzept / nach V. / nachlegen / leads
  1 / 0 / 46 / 12 % (nachlegen: 967 zusätzliche Angebote, die Angebotsschleife ist zurück).
- Diagnose (Bedingung event, korrigiert): Vorteil der Regel-Option 1,76 / 3,20 / **0,02** / 0,75 d (Wahrheit 2,79 / 2,40 / 2,11 / 1,32),
  ρ der Optionen 0,68–0,76; Prognose falsch 0,8 / 0,7 / 49 / 11,5 %, erwarteter Rückstand 0,84 d – passt zu online (46 / 12 %, 1,14 ± 0,26).
- **Deutung:** Die Kopplung ist nicht das Problem (ρ ≈ 0,7 wie tlsvk). Mit beiden Optionen in einem Netz geht die Option nur als Token ein,
  und der Optionseffekt schrumpft (klassische S-Learner-Verzerrung); der Suffix-Verlust je Wahlpunkt korrigiert das Mittel des Punkts, nicht die
  Aufteilung auf die Optionen. Getrennte Netze je Option (olsv, T-Learner-Arme) haben das nicht. **S-Learner je Wahlpunkt verworfen.**
- **Diagnosefehler (gefunden 21:40):** `modellvergleich_20261116/crn_schluessel.py` set_keyed schaltete keyed_noise nur in der Hülle und im
  Aktionsarm ein, nicht in den Netzen (`netze`) von Option-/Punkt-Learner-Hüllen → dort war Bedingung „event“ = „schritt“. Korrigiert, Diagnose
  für beide Hüllen neu (alte Ausgaben in `suffix_verlust_20261119/wirkung_*_learner_fehler_keyed_aus/`). Online war nicht betroffen (Hüllen _crn).
- **Korrektur für olsv:** mit keyed_noise ρ 0,67–0,71 (nicht 0,1), Rauschen bei 300 Ziehungen 0,6–0,7 d; Prognose falsch 0,1 / 3,5 / 0,2 / 0,0 %,
  erwarteter Rückstand 0,02 d – stimmt jetzt mit online überein (0 / 3 / 0 / 0 %). Die Aussagen „Kopplung verloren“ (16:55) und „Optionen kaum
  gekoppelt (ρ ≈ 0,1)“ (17:40) sind FALSCH; der Option-Learner hat keinen Nachteil gegenüber tlsvk außer der Netzzahl.

## 2026-11-22 17:40: Online Option-Learner (olsv_fest300) +2,46 – ohne Kalibrierung gleichauf mit tlsvk und der Regel

- Aufbau F, 12 × 200, 300 Ziehungen, keyed_noise, first_only: **olsv +2,46 ± 0,33 gegen die Bank**; Regel schneller um 0,17 ± 0,18 (n.s.),
  tlsvk um 0,15 ± 0,30 (n.s.); olsv besser als tlsv um 0,23 ± 0,34. Anteil Regel-Option 99,7 %, Angebote je Fall 1,27.
- Abweichungen von der Regel konzept / nach V. / nachlegen / leads 0 / 3 / 0 / 0 % (tlsvk 0 / 6 / 1 / 1, tlsv 9 / 20 / 10 / 1); erwarteter Rückstand
  aus den Abweichungsraten 0,02 d, beobachtet 0,17 ± 0,18, Fälle ohne Abweichung +0,12 ± 0,27 → der Rest ist Paarungsrauschen.
  (Prognose aus der Diagnose: 5,6 / 3,8 / 6,3 / 6,3 % falsch – online weicht olsv seltener ab als vorhergesagt.)
- **Ergebnis: Mit einem Netz je (Wahlpunkt, Option) ist die Kalibrierung überflüssig** – die Gruppenmittel stimmen von selbst (Diagnose 16:55),
  und es gibt keinen Schrumpfdruck gegen Unterschiede zwischen Fällen. Preis: 8 statt 2 Netze, die kleinen Netze passen sich an
  (Validierung steigt), Optionen kaum gekoppelt (ρ ≈ 0,1) [FALSCH, Diagnosefehler: mit keyed_noise ρ ≈ 0,7, s. 21:50].
- Läuft: S-Learner je Wahlpunkt (seit 17:36, tmux psp_pl).

## 2026-11-22 17:10: S-Learner je Wahlpunkt vorbereitet (startet nach dem Option-Learner-Online-Test)

Nutzer: „das wäre doch dann wieder ein S-Learner?“ – ja, je Wahlpunkt; „ja, bereite das so vor“. Gedanke: ein Netz für beide Optionen eines
Punkts → Kopplung der Optionen bleibt (Option-Learner verlor sie: ρ ≈ 0,1), eine Verschiebung durch den Suffix-Verlust trifft beide Optionen
gleich und hebt sich im Vergleich auf (keine Kalibrierung nötig), mehr Proben je Netz (≈ 13.000–25.000). Risiko: typische S-Learner-
Schwäche (Option als ein Token im langen Prefix wird unterschätzt, wie beim globalen ZZ-TF1 online −0,08).
- Code: option_learner_policy zieht gemeinsam, wenn alle Optionen eines Punkts dasselbe Netz haben; bauen lädt gleiche Pfade nur einmal.
- `data/bpic17_psp_punkt_learner.sh` (tmux psp_pl, wartet seit 17:08 auf das Ende des olsv-Online-Tests): 4 Netze `pl_<punkt>[_sv]` warm vom
  ZZ-TF1, --point ohne --option, Stufe A 20 / Stufe B 5 Epochen, LR 3e-5, keine Kalibrierung, Stufe B nacheinander (flock); Hülle
  `punkt_learner_sv(_crn).pkl`; Wirkung (`suffix_verlust_20261119/wirkung_punkt_learner/`) + Prognose; Online-Arm plsv_fest300 wird erst
  nach dem olsv-Test eingetragen (`punkt_learner_20261122/arm_eintragen.py`, laufende Skripte nicht ändern).

## 2026-11-22 16:55: Diagnose Option-Learner – Gruppenmittel ohne Kalibrierung richtig, aber Kopplung der Optionen verloren [Kopplung: FALSCH, Diagnosefehler, s. 21:50]

`suffix_verlust_20261119/wirkung_option_learner/` (300 Simulatorzustände, Bedingung event; Vergleich tlsv / tlsvk):
- Vorteil der Regel-Option konzept 2,26 (Wahrheit 2,79; tlsv 1,04, tlsvk 2,84), nach V. 3,06 (2,40; 1,79 / 3,42), nachlegen 1. Besuch 2,18 (2,11;
  0,98 / 2,11), leads 2,27 (1,32; 1,86 / 1,58) → **die Verschiebung je Arm ist weg, die Gruppenmittel stimmen ohne Kalibrierung** (an allen
  vier Punkten richtige Richtung und Größe nahe an tlsvk).
- Aber: Korrelation der Optionen ρ 0,09–0,15 (tlsv / tlsvk ≈ 0,6–0,7) → Rauschen bei 300 Ziehungen 1,09–1,17 d statt ≈ 0,6. Die acht Netze
  sind getrennt trainiert (40 / 20 Epochen auf wenigen Proben, Überanpassung) und ziehen trotz Zufallszahlen je Event kaum noch gekoppelt.
- Rauschfreie Streuung des Vorteils zwischen Zuständen 0,85–1,30 d (tlsvk 0–0,41) – mehr Unterschied zwischen Fällen, ob Signal oder
  Überanpassung, zeigt erst der Simulator mit Effekten.
- Prognose (Φ-Formel): falsch 5,6 / 3,8 / 6,3 / 6,3 %, Rückstand zur Regel 0,25 d (tlsv 0,19, tlsvk 0,03) → erwartet online ≈ +2,35–2,4.
- Hebel: mehr Ziehungen (Rauschen ∝ 1/√n, ≈ 1.000 für 0,6 d), weniger Epochen / beste Epoche (gegen Überanpassung und Auseinanderlaufen der
  Netze), oder ein Netz je Wahlpunkt für beide Optionen (gemeinsames Netz → Kopplung).

## 2026-11-22 11:55: Ein PSP je Wahlpunkt und Option (Option-Learner) ohne Kalibrierung – Lauf gestartet

Nutzer (Frage, warum nicht 4 T-Learner je Wahlpunkt; dann „Basismodell ZZ-TF1 und dann die T-Learner jeweils aufteilen pro Option?
Kalibrierung weglassen?“ – ja). Gedanke: beim T-Learner verschiebt der Suffix-Verlust jeden Arm als Ganzes (Befund 11-19 20:45), die
Kalibrierung flickt das je (Wahlpunkt, Option) und drückt dabei Unterschiede zwischen Fällen zusammen. Mit einem Netz je Gruppe trifft
die Verschiebung genau die Gruppe; die Kalibrierung kann entfallen.
- Code: `psp_model` only_point_names (Filter auf Wahlpunkte in _weight_points), `train_psp_real.py --point / --option`;
  `policies/ev_policy/option_learner_policy.py` (Hülle OptionLearnerPSP, netze {(Wahlpunkt, Token): PSPModel}, gleiche Startsaat je Option;
  Test `option_learner_20261122/tests/huelle_test.py` mit Platzhaltern: bauen / speichern / laden / Ziehen an allen 4 Punkten ok).
- Lauf `data/bpic17_psp_option_learner.sh` (tmux psp_ol, ab 11:43): 8 Netze warm vom ZZ-TF1, Stufe A wie die T-Learner-Arme (Aktions-
  Optionen 40, Referenz-Optionen 20 Epochen, LR 3e-5), Stufe B Suffix-Verlust (10 / 5), keine Kalibrierung; zwei Stränge parallel auf der
  GPU, --load-chunks 4 (Speicherspitze 19 GB); Proben z. B. konzept annehmen ≈ 6.000, konzept bearbeiten ≈ 9.800. Danach Hülle + keyed_noise,
  Wirkungsdiagnose + Prognose (`suffix_verlust_20261119/wirkung_option_learner/`), Online Aufbau F 12 Seeds (Arm olsv_fest300). Ende ≈ 17:30.
- 12:28 Abbruch in Stufe B (konzept annehmen): zwei Suffix-Verlust-Trainings gleichzeitig sprengten die 24 GB GPU (ein solches belegt
  ≈ 12 GB; die Fehlermeldung hatte der Log-Filter „CUDA“ verschluckt). Skript: Stufe B nur eine zur Zeit (flock), Fehlerzeilen bleiben im
  Log, Checkpoint-Ordner abgebrochener Läufe werden entfernt; Neustart 12:31, Stufe B läuft (konzept annehmen Ep. 1 Validierung 11,10).
  Ende jetzt eher ≈ 19 Uhr.
- Stand 15:05: 13 von 16 Trainings fertig (alle 4 Aktions-Netze mit Suffix-Verlust; offen nachlegen senden Stufe B, leads zurückziehen A + B).
  Validierungsverlust je Netz erste … letzte Epoche: konzept annehmen 11,08 … 11,23 (sv 11,10 … 11,20), konzept bearbeiten 16,81 … 17,19
  (sv 17,16 … 17,35), nach V. annehmen 11,23 … 11,33 (sv 11,29 … 11,24), nach V. weiter 16,36 … 16,46 (sv 16,68 … 16,44), nachlegen weiteres
  14,04 … 13,72 (sv 13,76 … 13,30), nachlegen senden 12,35 … 12,21, leads Rückruf 15,05 … 15,96 (sv 15,05 … 15,86) → bei den kleinen Netzen
  steigt die Validierung über die Epochen (Überanpassung bei 2.400–6.000 Proben, gespeichert wird die letzte Epoche), nur nachlegen fällt.
- Stand 16:20: alle 16 Trainings fertig (16:18), Hülle + keyed_noise-Kopie gebaut, Wirkungsdiagnose läuft, danach Online. Rest der Kurven:
  nachlegen senden sv 12,16 … 12,20 (flach), leads zurückziehen 15,32 … 15,94 (sv 16,00 … 16,21) → auch dieses Netz (10.889 Proben) passt
  sich zunehmend an.


## 2026-11-22 01:25: Diagnose k3x4 – mehr Daten verbessern nur konzept bei hohen Beträgen; die übrigen Effekte bleiben ungelernt

`diagnose/konformanz_signal.py` (8 × 45 frische Fälle, 50 Ziehungen; andere − Regel-Option, Wahrheit / k3 / k3x4 / svk):
- konzept ≥ 11.000 €: −0,06 / +0,08 / **−0,02** / −0,18; < 11.000 €: +0,53 / +0,14 / +0,02 / −0,12 → x4 trifft die Gruppe mit hohen Beträgen
  (daher öfter „vervollständigen“ online), verliert aber den kleinen Unterschied bei kleinen Beträgen; der doppelte Abschluss (A_Complete, 30 %)
  wird nicht gelernt, obwohl er im Trainings-Log steht (Vorverarbeitung entfernt keine Events: 5.115.485 vorher wie nachher).
- nachlegen 0,84–1,71 d / ≥ 1,71 d / < 0,84 d: Wahrheit +0,28 / −0,26 / +1,38; k3 +0,31 / +0,03 / +0,62; k3x4 +0,41 / +0,10 / +0,65 → Reihenfolge
  weiter richtig, Spannweite weiter etwa halb so groß, ≥ 1,71 d weiter falsches Vorzeichen; keine Verbesserung durch mehr Daten.
- nach V. ≈ −0,06 bis −0,09 (Wahrheit +0,05 / +0,09); leads +0,12 / +0,19 (Wahrheit −0,43 / +0,08, dort Nebenwirkung des Zeiteffekts).
- Deutung: der Online-Gewinn von x4 (Abstand zur Regel 0,057 → 0,016) kommt fast ganz aus konzept bei hohen Beträgen. Weit entfernte,
  seltene Folgen einer Option (doppelter Abschluss viele Schritte später, nur 30 % der Teilgruppe) lernt der PSP auch mit 4-facher Menge kaum;
  der Referenzarm mischt vier Optionen, die Bedingung „Option × Betrag“ geht darin unter.

## 2026-11-22 01:00: 4-fache Datenmenge (k3x4) – Conformance-Policy jetzt gleichauf mit der Regel, Orakel noch knapp voraus

- Training (GPU, load_chunks 8): Aktionsarm 13:00–14:46 (67.052 Proben = 4,0 × k3; Validierung 12,10 … 12,12, flach ab Epoche 1), Referenzarm
  bis 17:15 (247.935 Proben; 14,75 … 14,84, flach); Hülle `t_learner_k3x4.pkl`; Online konformanz_x4 17:15–18:05.
- **Online** (12 × 200, v3): Abweichungen je Fall / konform / Durchlaufzeit: bank 0,666 / 65,4 % / 20,45; konformanz (1-fach) 0,642 / 69,5 % /
  21,44; **konformanz_x4 0,602 / 71,0 % / 21,21**; regel 0,586 / 72,0 % / 20,84; orakel 0,577 / 73,1 % / 20,49.
- Gepaart: x4 gegen bank −0,064 ± 0,022 Abweichungen, +5,6 ± 1,2 Pp. konform (beides signifikant), +0,76 ± 0,33 d; gegen regel −0,016 ± 0,020 /
  +0,9 ± 0,9 Pp. zugunsten der Regel (n.s. → gleichauf); gegen orakel −0,025 ± 0,023 / +2,0 ± 0,8 Pp. zugunsten des Orakels; gegen 1-fach
  −0,040 ± 0,025 Abweichungen / +1,5 ± 1,1 Pp. besser (z ≈ 1,6, knapp n.s.).
- Wahlen x4 (2 Optionen) konzept vervollständigen 729 / annehmen 446 (1-fach 326 / 719 – näher am Orakel, das bei hohen Beträgen
  vervollständigt), nach V. weiter 1.362 / annehmen 727, nachlegen senden 2.122 / weiteres Angebot 165, leads zurückziehen 1.137 / Rückruf 301.
- Mehr Daten helfen also messbar (Abstand zur Regel 0,057 → 0,016), obwohl der Validierungsverlust je Schritt sich nicht ändert; der Rest bis
  zum Orakel (2 Pp.) und die längere Durchlaufzeit (die Policy beachtet die Zeit nicht) bleiben. Diagnose der gelernten Effekte (k3x4) läuft.

## 2026-11-21 13:10: Mehr Daten für die Arme – Speicherlimit, Laden in Stücken (load_chunks), Lauf mit 4-facher Menge gestartet

Nutzer: „mach das“ (4-fache Menge, 128.000 Fälle, Training auf der GPU).
- Log `log_effekte_v3_x4/` (32 × 4.000, Saaten 2000–2031, die ersten 8 Läufe = bisheriger v3-Log; 5.115.485 Events, 3 min).
- Training scheiterte beim Laden mit MemoryError, auch mit 3- und 2-facher Menge (Teil-Logs `log_effekte_v3_x3`, `_x2`): Prozess-Speicher-
  limit des Servers `ulimit -v` 56 GB (hart = weich, nur Admin), der Loader des U-ED-LSTM legt jeden Prefix als verschachtelte Python-Liste an
  und filtert erst danach auf die ≈ 2 % Wahlpunkt-Proben.
- **Lösung** `psp_model` load_chunks / `train_psp_real.py --load-chunks N` (nur mit --only-points und --only-points-validation): ein Loader
  (gleiche Encoder, Fensterbreite, Aufteilung), Kodieren in N Stücken von Fällen, je Stück sofort filtern, Stücke zusammenfügen. Test am
  1-fach-Log (4 Stücke): 16.650 / 3.813 Proben wie ohne Stücke. 4-fach mit 8 Stücken: Speicherspitze 25,5 GB, Stück 1: 10.401 Fälle →
  8.317 Proben.
- Lauf `data/bpic17_psp_konformanz_v3x4c.sh` (tmux psp_k3x4c, ab 13:00): Arme `k3x4_zaehler_zeit_tf1_t_{aktion,referenz}` warm von den Armen
  des echten Logs, LR 1e-4, Aktion 10 / Referenz 5 Epochen, GPU; Hülle `t_learner_k3x4.pkl`; danach Online-Arm konformanz_x4 (12 Seeds,
  gepaart mit bank / regel / orakel / konformanz). Erwartetes Ende ≈ 21 Uhr.

## 2026-11-21 01:10: Online Conformance (Simulator v3, Aufbau F, 12 × 200) – PSP-Policy besser als die Bank, schlechter als Regel und Orakel

`kuenstliche_effekte_20261120/online_konformanz.md` (Lauf 00:17–01:03, KonformanzPolicy korrigiert, k3, 100 Ziehungen, first_only nachlegen):
- Abweichungen je Fall / konforme Fälle / Durchlaufzeit: bank 0,666 / 65,4 % / 20,45 d; **konformanz 0,642 / 69,5 % / 21,44 d**;
  regel (Durchlaufzeit-Regel) 0,586 / 72,0 % / 20,84 d; orakel 0,577 / 73,1 % / 20,49 d.
- Gepaart: konformanz gegen bank +4,1 ± 1,3 Prozentpunkte konforme Fälle (signifikant), Abweichungen −0,024 ± 0,039 (n.s.), aber
  +0,99 ± 0,32 d Durchlaufzeit (die Policy beachtet die Zeit nicht); regel besser als konformanz um 0,057 ± 0,027 Abweichungen / 2,4 ± 0,6
  Pp.; orakel um 0,065 ± 0,039 / 3,5 ± 1,3 Pp.; orakel gegen bank −0,089 ± 0,027 / +7,7 ± 0,8 Pp.
- Die Durchlaufzeit-Regel ist für die Conformance fast so gut wie das Orakel: ihre festen Optionen (annehmen, senden, zurückziehen) sind in
  den meisten Teilgruppen auch conformance-günstig; das Orakel gewinnt nur an konzept ≥ 11.000 € und leads < 11.000 €.
- Wahlen der konformanz-Policy (2 Optionen): konzept annehmen 719 / vervollständigen 326, nach V. weiter 1.043 / annehmen 701, nachlegen
  senden 2.104 / weiteres Angebot 208, leads zurückziehen 1.001 / Rückruf 438. An den Punkten mit kleinen wahren Unterschieden (nach V.,
  leads, konzept) streuen die Wahlen stark → Rauschen der Ziehungen (Unterschiede ≈ 0,1 Abweichungen bei ≈ 1 je Spur) entscheidet oft.
  Gleichstand → Bank kam nur 80-mal vor (Toleranz 0).
- Hebel: nur bei deutlichem Unterschied abweichen (Toleranz ≈ 2 gepaarte SE, sonst Bank); Zeit mitbewerten; mehr Ziehungen; schwach gelernte
  Effekte an konzept / leads (Aktionsarm hat wenige Proben je Option).

## 2026-11-21 00:35: Korrigierte Diagnosen – gezogene Suffixe realistisch konform; k3 lernt den Conformance-Effekt an nachlegen, kaum an konzept / leads

- **Ziehqualität** (`diagnose/ziehfehler.md`, 3 × 40 Fälle, 20 Ziehungen je Option, k3): Abweichungen je Spur gezogen / tatsächlich simuliert
  nachlegen senden 1,00 / 0,80, weiteres Angebot 1,35 / 1,67 (9 echte), konzept vervollständigen 1,08 / 1,07, nach V. weiter 1,22 / 1,02,
  leads zurückziehen 1,06 / 1,07, Rückruf 1,27 / 0,88 → nahe am echten Verlauf, leicht zu hoch. Spuren mit nie beobachtetem Übergang
  gezogen 15–30 % (echt 1 %), mit 2,44 statt 0,80 Abweichungen (Anteil 22 % → ≈ +0,35 je Spur). Fast alle Suffixe enden ordentlich (1–3 %
  an der Schrittgrenze). Häufigste Züge gezogen wie echt (Nachfassen fehlt, O_Cancelled / O_Returned außer der Reihe, A_Complete doppelt).
- **Gelernte Effekte** (`diagnose/konformanz_signal.md`, 6 × 60 Fälle, 50 Ziehungen; andere − Regel-Option, Wahrheit / k3 / svk):
  nachlegen 0,84–1,71 d +0,28 / +0,35 / +2,24, ab 1,71 d −0,26 / −0,03 / +2,29, unter 0,84 d +1,38 / +0,63 / +2,29 → **k3 trifft die
  Reihenfolge der Teilgruppen**, Spannweite etwa halb so groß, Vorzeichen ab 1,71 d knapp nicht; svk (echter Log) ohne Signal.
  konzept ≥ 11.000 € −0,06 / +0,11 / −0,19, < 11.000 € +0,53 / +0,16 / −0,10 → Richtung des Unterschieds richtig, aber nur 0,06 statt 0,59.
  nach V. +0,05 / −0,08, +0,09 / −0,05 (beide ≈ 0). leads < 11.000 € −0,43 / +0,13, sonst +0,08 / +0,15 → kein Unterschied gelernt (dort
  ist der wahre Unterschied eine Nebenwirkung des Zeiteffekts).
- Erwartung online: Conformance-Policy ≈ Regel-Optionen an konzept / leads, an nachlegen teils „weiteres Angebot“ bei langer Dauer.

## 2026-11-21 00:20: Korrektur – Fehler in der Conformance-Policy (Option doppelt), Online-Auswertung neu gestartet

Nutzer: „Ich dachte, beim Ziehen macht das PSP durch TF wenige Fehler.“ Richtig für einzelne Übergänge (Register: ZZ-TF1 / svk 0,6–0,85
nie beobachtete Übergänge je 100 Events, 15–18 % der Suffixe mit mindestens einem, 1–2 % ohne Ende; (c) ohne TF1: 48 je 100).
Die Aufschlüsselung (`diagnose/ziehfehler.py`) zeigte, dass die häufigsten „Abweichungen“ der gezogenen Spuren die Aktions-Optionen selbst
waren (unerlaubt O_Create Offer / A_Accepted / W_Handle leads in 100 % der Spuren dieser Option). Ursache: **die gezogenen Suffixe beginnen
schon mit dem Options-Event** (option_as encoder), KonformanzPolicy.bewerten setzte es zusätzlich davor → Option doppelt. Bei Referenz-
Optionen fällt das im angepassten Modell nicht auf (doppelte W_Complete-Sitzung bzw. doppelter Versand sind erlaubt, withdraw wird nicht
abgebildet), bei Aktions-Optionen kostet es je Spur eine Abweichung → die scheinbare „+1 je Arm“ (Einträge 12:00 und 23:55 ungültig).
- Korrektur `policies/konformanz_policy.py` mit_option (nur voranstellen, wenn der Suffix nicht damit beginnt); ebenso in ziehfehler.py.
- Online-Auswertung (Arm konformanz damit ungültig, noch ohne Ergebnisse) gestoppt und 00:17 neu gestartet (tmux psp_k3_online); falsche
  Ausgaben als *_fehler_option_doppelt.* aufbewahrt; Diagnosen konformanz_signal.py und ziehfehler.py laufen neu.

## 2026-11-20 23:55: Diagnose – der k3-PSP lernt die eingebauten Conformance-Effekte kaum; Ziehfehler je Arm dominieren

**FALSCH (Korrektur 2026-11-21 00:20): Fehler in KonformanzPolicy – das Options-Event stand doppelt in der Spur; die „+1 je Arm“ ist dieser Fehler, kein Netzunterschied. Zahlen unten ungültig.**

`kuenstliche_effekte_20261120/diagnose/konformanz_signal.py`: 6 × 60 frische Fälle (v3, Bank), erster Besuch je Punkt, KonformanzPolicy.bewerten
mit 50 Ziehungen je Option; geschätzte Abweichungen andere − Regel-Option je Teilgruppe, k3 (v3-Log) und svk (echter Log), gegen die Wahrheit:
- konzept: Wahrheit −0,06 (≥ 11.000 €) / +0,53 (< 11.000 €); k3 −0,89 / −0,84, svk −1,19 / −1,10 → kein Unterschied zwischen den
  Teilgruppen gelernt, beide sagen für „vervollständigen“ (Referenzarm) ≈ 1 Abweichung weniger voraus.
- nachlegen: Wahrheit +0,28 (0,84–1,71 d) / −0,26 (≥ 1,71 d) / +1,38 (< 0,84 d); k3 +1,35 / +0,97 / +1,63 (Reihenfolge teils richtig,
  Spannweite 0,66 statt 1,64, Niveau ≈ +1 zu hoch), svk ≈ +3,3 überall (kein Signal).
- nach V.: Wahrheit +0,05 / +0,09; k3 −1,08 / −1,05, svk ≈ −1,1. leads: Wahrheit −0,43 / +0,08; k3 +1,13 / +1,15, svk ≈ +1,2.
- Gezogene Abweichungen für die Regel-Option 0,8–2,2 je Suffix (echte Fälle ≈ 0,5–0,7) → der PSP zieht 2–4-mal zu viele Abweichungen.
- **Deutung:** das Vorzeichen folgt dem Arm – Optionen des Aktionsarms (A_Accepted, O_Create Offer, W_Handle leads start) bekommen
  ≈ 1 Abweichung mehr als die des Referenzarms, an jedem Punkt, bei beiden Modellen. Wie die Arm-Verschiebung der Restzeit beim Suffix-
  Verlust (Befund 11-19 20:45) ist das ein Unterschied der Netze, kein Effekt der Option. Die Conformance-Policy wird damit praktisch
  „immer die Referenz-Option“ wählen. Gelernt hat k3 nur an nachlegen etwas von der Teilgruppe.
- Mögliche Hebel (nicht umgesetzt): Kalibrierung der gezogenen Abweichungen je (Punkt, Option) wie svk; ein Modell für beide Optionen
  (S-Learner: Netzfehler heben sich zwischen den Optionen auf); beschränktes Ziehen nur erlaubter Übergänge (Befund 11-17).

## 2026-11-20 23:40: Arme auf dem v3-Log trainiert; Online-Auswertung nach Server-Neustart neu gestartet

- Training (CPU): Aktionsarm 13:01–13:55 (10 Epochen, Validierung 11,89 → 11,84, bester 11,74 in Ep. 9), Referenzarm bis 15:26 (5 Epochen),
  Hülle `models/psp_model_durchlaufzeit_t_learner_k3.pkl`.
- Der Server wurde um 15:41 neu gestartet (neuer Kernel 7.3.4, GPU wieder nutzbar). Dabei endeten alle tmux-Sitzungen; die Online-Auswertung
  (Start 15:26) lief nur 15 min und hinterließ keine Ergebnisse (Log `online_konformanz_abgebrochen_1526.log`). Neu gestartet 23:35 in tmux
  psp_k3_online, dazu die Diagnose `diagnose/konformanz_signal.py` (geschätzte Abweichungen andere − Regel-Option je Teilgruppe für k3 und
  svk gegen die Wahrheit).

## 2026-11-20 13:20: Conformance-Test gestartet – Bank-Log v3, Training der T-Learner-Arme (CPU), Online-Auswertung vorbereitet

Nutzer: „okay mach das“ (Bank-Log v3 erzeugen, PSP trainieren, Online-Auswertung Conformance).
- **Log** `kuenstliche_effekte_20261120/log_effekte_v3/` (`log_erzeugen.py`): Bank, Effekte v3, 8 × 4.000 Fälle (Saaten 2000–2007,
  Fall-IDs K<r>_), 1.282.870 Events, effekte.csv je ausgeführter Option; 1 min.
- **GPU nicht nutzbar** seit Mittag: NVIDIA-Kernelmodul 580.178, Bibliotheken 580.196 („Driver/library version mismatch“, torch.cuda
  nicht verfügbar) – braucht Neustart / Neuladen des Treibers durch einen Admin. Training läuft auf der CPU (16 Threads), Aktionsarm
  ≈ 7 min je Epoche (GPU ≈ 3,3).
- **Warmstart auf anderem Vokabular:** der Simulator-Log kennt 5 Event-Typen und 41 Mitarbeiter weniger; die Netzform (auch die Breite
  der Einbettungen) hängt vom Vokabular ab. Lösung `psp_model` vocab_from / `train_psp_real.py --vocab-from`: der EventLogLoader
  übernimmt nach dem Anpassen die Kategorien des Quellmodells (OrdinalEncoder sortiert → gleiche Nummern), leere Werte (LoanGoal NaN im
  Simulator) gelten als unbekannt; danach strenger Warmstart. (Erster Versuch, Gewichte über Namen zuzuordnen, scheiterte an der
  Einbettungsbreite – verworfen.)
- **Lauf** `data/bpic17_psp_konformanz_v3.sh` (tmux psp_k3, ab 13:01): Arme warm von den T-Learner-Armen des echten Logs, nur Wahlpunkt-
  Proben, LR 1e-4, Aktion 10 / Referenz 5 Epochen, TAGs `k3_zaehler_zeit_tf1_t_{aktion,referenz}`, Hülle `t_learner_k3.pkl`; danach
  `online_konformanz.py` (Aufbau F, 12 Seeds, Arme bank / regel / orakel / konformanz, KonformanzPolicy 100 Ziehungen). Aktion Epoche 1:
  Validierung 11,89. Test der schnellen Arme (Seed 5): Abweichungen je Fall bank 0,69 / regel 0,56 / orakel 0,59, konform 65,5 / 66,5 /
  70,5 % (ein Seed).
- Nebenbei: `conformance_probe.py` und `wahrheit.py` lasen ihre Kommandozeile beim Import – conformance_probe jetzt erst in main.

## 2026-11-20 12:40: Kalibrierung mit getrennten Prefix-Hälften (svh) – online +2,15, schwächer als svk

- **Online** tlsvh_fest300 (12 × 200): +2,15 ± 0,42 gegen die Bank; Regel schneller um 0,48 ± 0,25, tlsvk um 0,45 ± 0,24 (z 1,9),
  tlsv um 0,08 ± 0,21. Abweichungen von der Regel konzept / nach V. / nachlegen / leads 1 / 6 / 21 / 2 % (svk 0 / 6 / 1 / 1).
- **Diagnose:** Vorteil der Regel-Option nachlegen 1. Besuch 0,85 (Wahrheit 2,11; svk 2,11), konzept 2,05, nach V. 2,16, leads 2,08;
  Prognose falsch 0,5 / 1,2 / 17,3 / 1,0 %, Rückstand 0,28 d. Testfälle (`je_punkt_svh_400.md`): Fehler je Gruppe −0,14 … +1,62 d (ähnlich
  svk), SD der Ziehungen 16–20 d (sv 14–16, svk 11,7–15,5) – breiter als ohne Kalibrierung; rauschfreie Streuung der Fallmittel bis 1,5 d,
  Rangkorrelation weiter ≈ 0 (−0,11 … +0,06) → die zusätzliche Streuung ist kein Fallwissen.
- **Bilanz der drei Kalibrierungen:** global (svk) am besten (+2,61 = Regel), schrumpft aber Fall- und Ziehungsstreuung; gepaart (svp)
  scheitert am Rauschen der einzelnen Ausgänge (−0,48); getrennte Hälften (svh) ohne Schrumpfdruck, aber verrauschter Gradient, breitere
  Ziehungen, zu kleiner Nachlegen-Effekt (+2,15). In BPIC17 bleibt svk die beste Wahl; ob sein Schrumpfen fallabhängige Effekte kostet,
  kann nur der Simulator mit künstlichen Effekten zeigen.

## 2026-11-20 12:00: Conformance-Abweichungen im Simulator (effekte_v3) und Conformance-Policy (policies/konformanz_policy.py)

- **Protokoll-Abweichungen** in `kuenstliche_effekte` (Regel `abweichung: {art, aktivitaet, anteil}`): auslassen (Event bzw. ganzer
  Arbeitsschritt fehlt im Protokoll), doppeln (+1 ms), vertauschen (nach dem folgenden Event); Münze beim Options-Event, eigener
  Zufallsstrom; nur engine.events / case.prefix ändern sich, der Simulator läuft intern weiter → wirkt auf Conformance, nicht auf Zeit.
- **effekte_v3.yaml** = v2 + Abweichungen: konzept Betrag ≥ 11.000 € sofort annehmen → 40 % Prüfung übersprungen; < 11.000 €
  vervollständigen → 30 % A_Complete doppelt (doppelter Versand war im angepassten Modell konform – Messung 11:40); nachlegen 1. Besuch
  ab 1,71 d senden → 50 % Nachfassen ausgelassen; unter 0,84 d weiteres Angebot → 60 % O_Created vertauscht. nach V. / leads keine.
- **Bank-Log v3** (`probe.py`, 4.000 Fälle): Durchlaufzeit +0,16 d, Conformance 79,6 → 59,9 % konform, Abweichungen 0,49 → 0,72 je Fall
  (stärker als geschätzt, vor allem das ausgelassene Nachfassen, weil die Bank zu 92 % sendet).
- **Wahrheit v3** (`wahrheit.py` mit Alignment je Fall, 3 × 4.000; Abweichungen andere − Regel-Option je Fall): konzept ≥ 11.000 €
  −0,06 / < 11.000 € +0,53; nachlegen ab 1,71 d −0,26 / 0,84–1,71 d +0,28 / unter 0,84 d +1,38; leads < 11.000 € −0,43 (Nebenwirkung des
  Zeiteffekts, keine Abweichung eingebaut) / sonst +0,08; nach V. +0,05 / +0,09. Erster Lauf mit 15 % ab 0,84 d: nachlegen kippte nicht
  (das weitere Angebot erzeugt von sich aus ≈ +0,25). Zeiteffekte unverändert wie v2.
- **KonformanzPolicy** (`prescriptive/policies/konformanz_policy.py`, Unterklasse von PSPPolicy): je Option samples PSP-Suffixe
  (option_suffixes), Spur = Prefix + Option + Suffix auf Aktivitätsebene, pm4py-Alignment (apply_trace, Zwischenspeicher je Spur) gegen
  BPIC17_ToBe_angepasst, Option mit den wenigsten erwarteten Abweichungen; Gleichstand → Bank. Test (`tests/konformanz_policy_test.py`,
  40 Fälle, v3, PSP svk vom echten Log): konforme Spur 0, Prüfung ausgelassen 1, A_Complete doppelt 1; 159 Entscheidungen in 460 s
  (≈ 2,9 s bei 50 Ziehungen, Zwischenspeicher 64 % Treffer). ~~Das PSP vom echten Log zieht selbst 0,5–1,9 Abweichungen je Suffix
  (Aktionsarm mehr)~~ – falsch, Option doppelt in der Spur (Korrektur 2026-11-21 00:20).
- Offen (braucht OK): Bank-Log v3 erzeugen, PSP darauf trainieren, Online-Auswertung mit Conformance als Zielgröße.

## 2026-11-20 11:25: Angepasstes normatives Modell BPIC17_ToBe_angepasst – 80,6 % der echten Fälle konform

Nutzer: angepasste Kopie von BPIC17_ToBe, neue Abweichungen gern auch (wie Mustroph), Zielgröße Conformance zuerst separat in eigener
Policy unter policies/. Offene Teilfrage („zwei Angebote erstellen, dann senden“) von mir entschieden: keine Abweichung (sonst wäre die
Option „weiteres Angebot“ an angebot_nachlegen immer ein Verstoß, kein fallabhängiger Effekt); umstellbar.
- `kuenstliche_effekte_20261120/modell_anpassen.py` → `process_models/BPIC17_ToBe_angepasst.bpmn` (Original unverändert, 42 neue
  Elemente ohne Layout): (1) W_Complete application vor und nach A_Concept beliebig oft; (2) mehrere Angebotsvarianten vor dem Versand,
  mehrere Versände (erste Runde und Folgeangebote); (3) Prüfung nach Nachreichung fortgesetzt statt neu gestartet (resume ist in der
  Projektion unsichtbar); (4) neues Angebot ohne vorheriges Storno; (5) Storno offener Angebote nach A_Pending; (6) erneute Prüfung
  nach Betrugsverdacht.
- `conformance_probe.py` (Standard jetzt das angepasste Modell; Konformität = keine Log- / Modellzüge, pm4py rechnet stille Übergänge mit
  Kosten 1, Abweichungen mit 10.000 – die frühere Angabe „0 % konform“ war daher auch ein Messfehler): echter Log (1.000 Fälle) Fitness
  0,981, **80,6 % konform**, 0,51 Abweichungen je Fall (Original-ToBe: 0,911 / gut 2 je Fall); simulierter RCT-Log 0,978, 72,5 %, 0,60.
- Übrige Abweichungen im echten Log (plausible echte Verstöße): O_Returned zusätzlich (0,098) bzw. fehlend (0,056), neues Angebot während
  der Prüfung (O_Create Offer / O_Created 0,061), O_Cancelled außer der Reihe (0,047; Simulator 0,133 – passt zu dessen zu vielen späten
  Angeboten), erneute Prüfung (0,025).
- `svh` (getrennte Hälften): Prognose falsch 0,5 / 1,2 / 17,3 / 1,0 %, Rückstand 0,28 d (svk 0,03); Online seit 11:13.

## 2026-11-20 10:50: Ziel Conformance – Alignments gegen BPIC17_ToBe, erste Messung

Nutzer: Sinn des Effekt-Simulators soll sein zu prüfen, ob das PSP auch Conformance-Abweichungen verhindern kann (Alignment wie
`Conformance Checking Mustroph/src/conformance_checking/conformance.py`: BPMN → Petri-Netz, pm4py-Alignments, Kosten / Fitness getrennt
für Prefix und Suffix; dort auch für die gezogenen Suffixe). Mustrophs künstlicher Repair-Simulator erzeugt Abweichungen als 4 verbotene
Ablaufvarianten (falsche Reihenfolge, doppelte Reparatur, ausgelassene Qualitätskontrolle). → Die Effektschicht muss Abweichungen
erzeugen bzw. verhindern können.
- `kuenstliche_effekte_20261120/conformance_probe.py`: Modell `process_models/BPIC17_ToBe.bpmn` (24 Aktivitäten, pm4py liest es),
  Projektion A_/O_ complete, W_ start; 400 Fälle je Log. Echter Log: Fitness 0,911, **0 % konform**; simulierter RCT-Log: 0,858, 0 %.
- Ursache überwiegend systematische Fehlpassung, keine echten Abweichungen: (1) W_Complete application beginnt im Log vor A_Concept,
  das Modell verlangt A_Concept zuerst (fast jeder Fall: „fehlt“ + „unerlaubt“); (2) das Modell verlangt O_Sent direkt nach jedem
  O_Created – zwei Angebote erstellen und dann senden (Option „weiteres Angebot“ an angebot_nachlegen) ist eine Abweichung; (3) Zahl der
  O_Cancelled. Vor einer Nutzung als Zielgröße muss Modell oder Projektion angepasst werden (offen, Entscheidung des Nutzers).

## 2026-11-20 10:35: Ablauf-Effekte im Simulator (effekte_v2) – Auftreten von Aktivitäten statt nur Zeit, gegenläufig je Teilgruppe

Nutzer: Effekte sollten eher die Durchlaufzeit oder das Auftreten anderer Aktivitäten beeinflussen (v1 wirkte nur auf Wartezeiten; der
Betrag ist nur das Merkmal der Teilgruppe). Umsetzung in `kuenstliche_effekte` (zusätzlich, v1 unverändert nutzbar):
- **ablauf** {Event: Zuschlag}: Hülle um das Next-Event-Modell addiert ab der Option bei jedem Ziehen einen Zuschlag auf die Logits
  (+1 = Chance × e), nur für Events mit ≥ 0,1 % Wahrscheinlichkeit (keine neuen Übergänge), nicht direkt nach Entscheidungs-Events.
  Die Zeit zieht das Modell passend zum Event (z. B. Frist vor A_Cancelled).
- **anteil** {Event: α}: an der ersten Stelle, an der das Event erlaubt ist, mit Wahrscheinlichkeit α erzwingen (α < 0 verbieten); eigener
  Zufallsstrom je Fall. Nötig, wo das Modell je Fall fast sicher ist.
- **Diagnose konzept** (`diagnose/`): A_Incomplete ist nur direkt nach W_Call incomplete files|start möglich (dort 99,6 %); die Verzweigung
  in die Nachfrageschleife liegt nach W_Validate application (complete / ate_abort), dort je Fall ≈ 99 % oder ≈ 0,0001 % → Logit-Zuschlag
  wirkungslos. Als Anteil erzwungen: +0,23 Schleifen je Fall, aber keine Änderung der Durchlaufzeit (Schleife kostet nur bei angenommenen
  Fällen Zeit: 21,0 statt 12,8 d; über alle +0,4 d). Abbruch kostet ≈ 12 d (30,2 statt 18,3) → konzept über Annahme / Abbruch.
- **effekte_v2.yaml**: konzept (Betrag ≥ 11.000 €) sofort annehmen → A_Cancelled +1,8 / O_Accepted −1,8, vervollständigen → −0,8 / +0,8;
  nachlegen (1. Besuch, ≥ 0,84 d) weiteres Angebot → O_Accepted +1,5 / A_Cancelled −1,5, senden → A_Cancelled +0,1; nach V. und leads
  Zeiteffekte wie v1.
- **Nähe zum Original** (Bank, 4.000 Fälle, Saaten 7 / 8 / 9): Durchlaufzeit +0,16 / −0,21 / −0,61 d; A_Cancelled je Fall +0,01–0,03,
  O_Accepted ± 0,01, A_Incomplete −0,06–0,07 (≈ −9 %, Nebenwirkung), A_Denied −0,01.
- **Wahrheit je Teilgruppe** (3 Saaten × 4.000, Vorteil der Regel-Option, Teilgruppe / Rest): konzept −1,43 / +4,35 (andere Option:
  A_Cancelled −0,54, O_Accepted +0,56 je Fall in der Teilgruppe), nach V. −3,59 / +4,69, nachlegen −1,37 / +1,40 (A_Cancelled −0,20,
  O_Accepted +0,22), leads −2,82 / +2,15. → zwei Punkte wirken über den Ablauf, zwei über die Zeit; an allen vier kippt die beste Option
  mit der Teilgruppe. Zwischenstände: konzept mit Zuschlag ±1,2 / 0,55 nur −0,10; nachlegen schwankt mit dem Zuschlag beim Senden
  (−2,29 bei +0,25, −1,37 bei +0,1).

## 2026-11-20 09:50: Simulator mit künstlichen Effekten – Effektschicht gebaut, Log bleibt nah am Original, Effekte je Teilgruppe gegenläufig

Nutzer: „originaltreu nachbauen mit allen Aktivitäten und Lifecycles, wir ändern nur Kleinigkeiten wie Effekte gewisser Punkte und
Aktionen künstlich“ (Idee aus SCOPE / SimBPIC17; SimBPIC17 selbst ist nur ein Spielzeug-BPIC17 mit 7 Aktivitätstypen).
- **Umsetzung** `process-simulation-engine/kuenstliche_effekte/` (neues Paket, keine bestehende Datei geändert): EffectEngine (Unterklasse
  der CaseEngine) – wird an einem Wahlpunkt eine Option ausgeführt (Bank oder Policy), gibt die Effektdatei Tage vor: > 0 Verzögerung des
  nächsten Wartespalts (Zeit vor dem nächsten W_* start / resume), < 0 Beschleunigung (von den folgenden Wartespalten abgezogen, je höchstens
  bis 60 s). Regeln mit Bedingungen auf Betrag, Kreditzweck, Antragsart, bisheriger Dauer, nur erster Besuch. `aktivieren()` schaltet nur im
  eigenen Prozess ein; effect_log je ausgeführter Option.
- **effekte_v1.yaml**: je Punkt eine Teilgruppe (konzept Betrag ≥ 11.000 €, nach V. Car / Existing loan takeover, nachlegen 1. Besuch ab
  0,84 d Dauer, leads Betrag < 11.000 €), dort die andere Option um D = 4,5 / 4,0 / 3,5 / 3,0 d besser gestellt, aufgeteilt in Verzögerung
  der Regel-Option und Beschleunigung der anderen Option im Verhältnis der Bank-Anteile (damit sich die Effekte im Bank-Log aufheben).
- **Nähe zum Original** (`probe.py`, 4.000 Fälle, Bank, gleiche Saat ohne / mit): eingebaute Tage je Fall netto +0,06; Durchlaufzeit
  +0,81 / +0,11 / +0,52 d (Saaten 7 / 8 / 9, Mittel ≈ +0,5 d ≈ 2 %; ohne 21,8–22,4 d), Median ähnlich, P90 +1,1–1,9 d; Events je Fall
  +0,2–0,5; keine neuen Event-Typen außer seltenen Zufallstreffern.
- **Wahre Effekte je Teilgruppe** (`wahrheit.py`, Option an einem Punkt für alle Fälle erzwungen, 3 Saaten × 4.000, Vorteil der Regel-Option
  in Tagen, ohne → mit Effekten): konzept Teilgruppe +4,78 → −0,70, Rest +4,16 → +5,20; nach V. +4,92 → −3,60, Rest +3,63 → +4,29;
  nachlegen +1,51 → −2,33, Rest +1,74 → +1,32; leads +1,81 → −3,32, Rest +1,21 → +1,69 → an allen vier Punkten kehrt sich das Vorzeichen
  in der Teilgruppe um, sonst bleibt die Regel-Option besser. Wirksame Größe teils über dem Entwurf (nach V. ≈ 8,5 statt 4,0, leads ≈ 5,1
  statt 3,0: bei erzwungener Option an jedem Besuch summieren sich die Effekte; dazu Folgewirkungen im Simulator). Abweichungen im Rest
  bis ≈ 1 d (Paarungsrauschen / Rückwirkung über Mitarbeiter). Die Wahrheit muss also weiter simuliert werden; der Entwurf gibt Richtung
  und Teilgruppe vor.
- Hinweis: die eigenen Effekte hier (konzept 4,5, nach V. 4,3) sind größer als die bisherige Wahrheit (2,79 / 2,40), weil die Option
  für alle Fälle und an jedem Besuch erzwungen wird (andere Messung als Aufbau F).
- Nächste Schritte (brauchen OK): Bank-Log mit Effekten erzeugen (≈ 32.000 Fälle, Minuten), PSP darauf trainieren (Warmstart vom ZZ-TF1,
  dann T-Learner-Arme, Suffix-Verlust, Kalibrierung), Vergleich mit Causal Forest / X-Learner / Regel / Orakel (kennt die Teilgruppen),
  Online-Auswertung im Simulator mit Effekten.

## 2026-11-20 09:20: Gepaarte Kalibrierung (svp) gescheitert – online −0,48 gegen die Bank, Regel 3,1 Tage voraus

- **Online** tlsvp_fest300 (12 × 200): −0,48 ± 0,47 gegen die Bank; Regel schneller um 3,11 ± 0,48, tlsvk um 3,08 ± 0,50, tlsv um
  2,71 ± 0,56. Abweichungen von der Regel konzept / nach V. / nachlegen / leads 0 / 4 / 84 / 83 %, Angebote je Fall 2,31 (Regel 1,26).
- **Diagnose** (`wirkung_kalibrierung_gepaart/`): Vorteil der Regel-Option nachlegen 1. Besuch −0,88 (Wahrheit 2,11), leads −0,76 (1,32),
  konzept 3,64 (2,79), nach V. 3,48 (2,40); Prognose falsch 0 / 1 / 74,5 / 80,8 %, Rückstand 1,76 d. Prüfreihe: AIPW-Vorzeichen
  97,5 / 98 / 28,5 / 24 %.
- **Testfälle** (`je_punkt_svp_400.md`): Fehler Referenz / Aktion nachlegen +1,85 / −1,26, konzept +1,19 / +0,32, nach V. +2,69 / −0,32,
  leads +1,92 / +0,03 d – der Referenzarm liegt überall 1,2–2,7 d zu hoch, obwohl das Training je Gruppe nur −0,17 … +0,35 meldete.
  SD der Ziehungen 16–19,5 d (sv 14–16, svk 11,7–15,5, vorher 12,8–13,9); Streuung der Fallmittel an nachlegen 1,4 / 1,7 d, aber
  Rangkorrelation weiter ≈ 0 (−0,10 … +0,09) → die zusätzliche Streuung ist Rauschen, kein Fallwissen. Per-Schritt-Validierung
  unauffällig (12,15 statt 12,93).
- **Deutung (teils Hypothese):** der gepaarte Term regressiert das Batch-Mittel auf die einzelnen echten Restzeiten derselben Prefixe
  (Rauschen ≈ 13 d / √8 ≈ 4,6 d je Gruppe), mit Gewicht 3 rund zehnmal stärker als der CRPS-Gradient. Folge: verrauschte Updates und
  wahrscheinlich Anpassung an die zufälligen Ausgänge der Trainingsfälle (Lücke Training ↔ Test), breitere Ziehungen, Vorzeichen an
  nachlegen / leads gekippt. Unverzerrt heißt nicht brauchbar.
- **Schrumpfen bei svk nachgemessen** (`je_punkt_sv_400.md` / `je_punkt_svk_400.md` neu mit Streuung): rauschfreie Streuung der Fallmittel
  sv → svk z. B. nach V. Referenz 1,26 → 0,75, nachlegen Aktion 0,74 → 0,46, konzept Referenz 0,42 → 0; SD der Ziehungen 14–16 → 11,7–15,5 d.
  Rangkorrelation in sv, svk, svp ≈ 0 → in BPIC17 ging dadurch kein Fallwissen verloren.
- **Besserer Schätzer (nicht umgesetzt, braucht OK):** die Prefixe einer Gruppe im Batch in zwei disjunkte Hälften teilen und
  (Mittel Hälfte 1 − globales Gruppenmittel) · (Mittel Hälfte 2 − globales Gruppenmittel) bestrafen: unverzerrt für das Quadrat der
  Abweichung des Gruppenmittels, kein Druck auf Streuung zwischen Fällen oder Ziehungen, kein Rauschen der einzelnen echten Ausgänge.
- Bestes PSP bleibt tlsvk (+2,61).

## 2026-11-20 02:15: Gepaarte Kalibrierung umgesetzt und gestartet (svp)

- Nutzer „ja“ zur Korrektur (Eintrag 01:45). `psp_model.py` SEQUENCE `calibration_mode` ("global" = Stand svk, Standard; "paired"):
  Zielwert = echtes Mittel derselben Prefixe der Gruppe im Batch, Quadrat aus zwei unabhängigen Ziehungshälften
  ((Mittel A − echt) · (Mittel B − echt)). CLI `train_psp_real.py --sequence-calibration-mode paired`.
- Simulationsprüfung (8 Prefixe × 16 Ziehungen, wahres Modell): erwartete Strafe global 1,31 / 2,44 / 5,82 bei Streuung der Fallmittel
  0 / 3 / 6 d (wächst mit der Streuung, auch mit der Streuung der Ziehungen), gepaart ≈ 21 in allen Fällen (nur Rauschen der echten Werte,
  konstant) → kein Schrumpfdruck mehr; Preis: verrauschterer Gradient der Kalibrierung.
- `je_punkt.py` misst jetzt zusätzlich die rauschfreie Streuung der Fallmittel je Zelle und die SD der Ziehungen.
- Lauf 01:59 `data/bpic17_psp_suffix_kalibrierung_gepaart.sh` (tmux psp_svp): warm von den _sv-Armen, c = 3, Aktion 10 / Referenz 5
  Epochen, TAGs `..._t_{aktion,referenz}_svp`, Hülle `t_learner_svp(_crn).pkl`; danach je_punkt svp (+ svk, sv neu mit Streuung),
  `wirkung_kalibrierung_gepaart/` + Prognose, Prüfreihe, Online `tlsvp_fest300` (Zustimmung in `online_ok_svp`). Epoche 1 Aktion:
  Fehler je Gruppe −1,27 / +1,26 / −0,70 / −0,40 d (svk Epoche 1: −1,32 / +1,36 / +0,14 / −0,03).

## 2026-11-20 01:45: Online – T-Learner mit Suffix-Verlust + Kalibrierung (tlsvk_fest300) +2,61 Tage, gleichauf mit der Regel

- Aufbau F, 12 Seeds × 200, 300 Ziehungen, nachlegen nur 1. Besuch: **tlsvk +2,61 ± 0,47 gegen die Bank, Regel +2,63; Regel minus tlsvk
  0,02 ± 0,29** (z 0,08). tlsvk minus tlsv +0,37 ± 0,25, minus tlcrn +0,32 ± 0,36. Angebote je Fall 1,30 (Regel 1,26, tlsv 1,41),
  Anteil Regel-Option 98,6 %.
- Abweichungen von der Regel konzept / nach V. / nachlegen / leads 0 / 6 / 1 / 1 % (tlsv 9 / 20 / 10 / 1, Prognose 0,0 / 0,0 / 1,5 / 0,6);
  97 % der Fälle ohne Abweichung (Nachteil −0,10 ± 0,30, Paarungsrauschen ≈ 0). Erwarteter Rückstand aus den Abweichungsraten 0,06 d
  (Prognose 0,03), beobachtet 0,02 ± 0,29. Nur nach V. weicht noch spürbar ab (6 % statt 0 % vorhergesagt).
- **Damit erreicht ein PSP mit gezogenen Suffixen (Event + Zeit je Schritt) erstmals die feste Regel** und liegt auf Höhe von Causal Forest
  (+2,62 im korrigierten Simulator, anderer Aufbau, nicht gepaart vergleichbar).
- Vorbehalt (Nachfrage des Nutzers 01:00, „lernt das PSP fallabhängige Effekte dann nicht mehr?“): die Kalibrierung vergleicht das Mittel
  von ≈ 8 Prefixen × 16 Ziehungen je Gruppe im Batch mit dem globalen Gruppenmittel; die quadrierte Abweichung bestraft dadurch im Mittel
  auch die Streuung der Fallmittel innerhalb der Gruppe und die Streuung der Ziehungen (gezogene SD 14,8 → 12,8 d, rauschfreie Streuung
  des Vorteils nach V. 1,0 → 0,4 d). In BPIC17 ohne Folgen (Rangkorrelation vorher wie nachher ≈ 0), allgemein ein Schrumpfdruck gegen
  fallabhängige Effekte. Vorgeschlagene Korrektur (nicht umgesetzt, wartet auf OK): Zielwert = echtes Mittel derselben Prefixe im Batch,
  quadrierte Abweichung als Produkt zweier unabhängiger Ziehungshälften → für das wahre Modell im Mittel null, kein Druck auf Streuung.

## 2026-11-20 00:55: Kalibrierung trainiert – Fehler je Gruppe fast null, Vorteile nahe der Wahrheit, Prognose Rückstand 0,03 d; Online läuft

- **Training** (`data/bpic17_psp_suffix_kalibrierung.sh`, c = 3, 22:42–00:04): Fehler je Gruppe (gezogen − echtes Gruppenmittel, Mittel über
  Batches, letzte Epoche) Aktion nachlegen +0,08 / konzept +0,31 / nach V. −0,47 / leads −0,20; Referenz −0,07 / −0,17 / +0,15 / +0,06 d
  (vorher bis −3,9 d). Val-Verlust 15,34 (tlsv 15,18).
- **Testfälle** (`suffix_verlust_20261119/je_punkt_svk_400.md`, 400 × 30, erster Besuch): Fehler nachher Referenz / Aktion nachlegen
  +0,17 / −0,20, konzept +0,06 / +0,75, nach V. +1,85 / −0,54, leads +0,75 / +0,96 d. Rangkorrelation je Zelle weiter ≈ 0 (−0,05 … +0,09):
  kein fallindividuelles Signal, nur die Gruppenmittel stimmen jetzt.
- **Diagnose** (`wirkung_kalibrierung/`, 300 Simulatorzustände, Bedingung event), Vorteil der Regel-Option ZZ-TF1 / tlsv / **svk** / Wahrheit:
  nachlegen 1. Besuch 0,32 / 0,98 / **2,11** / 2,11; konzept 1,57 / 1,04 / **2,84** / 2,79; nach V. 2,38 / 1,79 / **3,42** / 2,40;
  leads 1,08 / 1,86 / **1,58** / 1,32 (nachlegen ab 2. Besuch 4,15 statt 0,42, wegen first_only ohne Belang).
- **Prognose** (Φ-Formel, `wirkung_kalibrierung/prognose.md`): falsch 0,0 / 0,0 / 1,5 / 0,6 % (konzept / nach V. / nachlegen / leads),
  erwarteter Rückstand zur Regel 0,027 d (tlsv 0,19 vorhergesagt, 0,40 beobachtet; ZZ-TF1 0,54).
- **Prüfreihe** (Register-Zeile „T-Learner Suffix-Verlust + Kalibrierung (Zufallszahlen je Event)“): AIPW-Vorzeichen 97 / 98 / 88,5 / 95 %
  (tlsv 66 / 89,5 / 75 / 94), Anteil |z| > 2 0,60 / 0,79 / 0,27 / 0,28; Anteil Aktion 0,97 / 0,98 / 0,12 / 0,05 → entscheidet fast wie die
  feste Regel. Simulator-Zustände richtig (100 Ziehungen) 1,00 / 1,00 / 0,90 / 0,98.
- **Kosten:** Optionskorrelation an nachlegen 0,70 → 0,34 (Rauschen bei 300 0,62 → 0,93 d; gesamt 0,72 → 0,57) – wird vom größeren
  Vorteil überdeckt. Ungültige Übergänge je 100 Events zwischen / innerhalb 0,61 / 0,40 → 0,85 / 0,48; Suffixe mit ungültigem Übergang
  15,4 → 17,7 %. Gezogene Durchlaufzeit 23,4 (echt 22,8, SD 12,8).
- **Mechanismus an nachlegen nicht wie im Simulator:** Simulator: andere Option +6,9 Events; Modell −0,21, Angebote Regel / andere 0,27 / 0,48.
  Die Tage stimmen, der Weg dahin (Schleife mit zusätzlichen Angeboten) nicht – der Vorteil sitzt in den gezogenen Zeiten.
- **Deutung:** Die Kalibrierung zwingt das Mittel je (Punkt, Option) auf das beobachtete Mittel im echten Log. Da es kaum fallindividuelle
  Effekte gibt (Screening) und die beobachteten Gruppenunterschiede hier dieselbe Richtung wie die Simulator-Wahrheit haben, entscheidet
  das PSP jetzt praktisch wie die Regel. Vorbehalt: die Zielwerte sind beobachtete (nicht kausale) Gruppenmittel; generisch (nur
  konfigurierte Wahlpunkte und Optionen), aber bei stark verzerrter Zuweisung im Log würde die Kalibrierung die Verzerrung übernehmen.
- **Online** `tlsvk_fest300` (12 Seeds, Zustimmung des Nutzers 22:53) seit 00:30, Ende ≈ 01:50 (tlsv brauchte 77 min).

## 2026-11-19 22:45: Kalibrierung je (Punkt, Option) umgesetzt, Vorhersage günstig, Training gestartet

- **Genauere Messung** (`je_punkt_sv_400.md`, 400 Testfälle × 30 Ziehungen je Zelle; der Lauf mit 600 brach am Speicher ab, Arbeitsprozesse
  bekamen die Argumente nicht): Fehler vorher (gezogen − echt, Tage) Referenz / Aktion: nachlegen −1,85 / −3,88, konzept −2,68 / −0,81,
  nach V. −0,89 / −1,94, leads −1,96 / −2,28. Nach dem Suffix-Verlust: +0,01 / −1,54, −0,62 / +1,74, +1,36 / +0,27, +0,21 / +1,10 –
  Verschiebung je Arm fast gleich (Aktion +2,2 … +3,4, Referenz +1,9 … +2,3), bestätigt den Befund 20:45. Rangkorrelation je Zelle ≈ 0.
- **Vorhersage bei voller Kalibrierung** (Verschiebung je Gruppe = −Fehler vorher, übertragen auf die Diagnose-Zustände, Φ-Formel):
  Vorteil der Regel-Option nachlegen 0,32 → 2,34 (Wahrheit 2,11 / 1,55), konzept 1,57 → 3,44 (2,79), nach V. 2,39 → 1,33 (2,40),
  leads 1,08 → 1,40 (1,32); falsch 0,1 / 0,0 / 16 / 1,3 %; erwarteter Rückstand zur Regel ≈ 0,10 d (tlsv beobachtet 0,40). Idealisiert.
- **Umsetzung** (`psp_model.py`, opt-in): SEQUENCE `calibration` c; Gruppen = (Wahlpunkt, Option) über `PSPModel._sample_groups`
  (wie _weight_points), Gruppe als zweiter Zusatz-Tensor; die Prefixe des Suffix-Verlusts je Gruppe gleich häufig; Verlust zusätzlich
  c · Mittel über Gruppen im Batch von (Mittel gezogen − echtes Gruppenmittel über alle Trainingsproben)² / scale_days. Ausgabe je Epoche:
  Fehler je Gruppe. `train_psp_real.py --sequence-calibration c`.
- **Rauchtest** (`rauchtest_kalibrierung.log`, Aktionsarm warm vom T-Learner, c = 1, 2 Epochen): läuft, Validierung je Schritt 12,21 / 12,28
  (unverändert); echte Gruppenmittel Aktion nachlegen 22,19 / konzept 19,75 / nach V. 20,85 / leads 24,79 d; Fehler je Gruppe Ep. 1 → 2:
  −1,52 → −1,26, +1,10 → +1,27, −0,11 → +0,03, +0,13 → −0,41 → nach V. / leads kalibriert, konzept / nachlegen noch nicht getrennt.
- **Lauf** 22:42 `data/bpic17_psp_suffix_kalibrierung.sh` (tmux psp_svk): beide Arme warm von den _sv-Armen, c = 3, Aktion 10 / Referenz 5
  Epochen, TAGs `..._t_{aktion,referenz}_svk`; danach Hülle `t_learner_svk.pkl`, Kopie `..._svk_crn.pkl`, Messung je Gruppe
  (`je_punkt_svk_400.md`), Wirkung + Prognose (`wirkung_kalibrierung/`), Prüfreihe (Label „T-Learner Suffix-Verlust + Kalibrierung
  (Zufallszahlen je Event)“). Online (Arm `tlsvk_fest300`, eingetragen) läuft nur, wenn `suffix_verlust_20261119/online_ok_svk` existiert.

## 2026-11-19 20:45: Suffix-Verlust verschiebt je Arm, nicht je Punkt – Nachlegen-Gewinn ist Nebenwirkung der Arm-Verschiebung

Nutzer: „Dann mach das mal“ (Gewichtung je Wahlpunkt). Vorher gemessen: `suffix_verlust_20261119/je_punkt.py` (echte Testfälle, erster
Besuch je Punkt und Option, 100 Fälle × 100 Ziehungen, `je_punkt_sv_100.md`). Verschiebung der gezogenen Restzeit vorher → nachher:
Aktionsarm nachlegen +2,49 / konzept +2,38 / nach V. +2,34 / leads +3,27; Referenzarm +1,85 / +2,12 / +2,19 / +2,11 – fast gleich je Arm,
obwohl die Fehler vorher je Punkt verschieden waren (Aktion −4,32 / −0,99 / −1,96 / −1,99; Referenz −2,64 / −3,47 / −0,61 / −3,15 d).
Rangkorrelation gezogen ↔ echt je Zelle ≈ 0 vorher wie nachher. → Die Wirkung in der Diagnose 18:30 (nachlegen / leads +0,67 / +0,78,
konzept / nach V. −0,53 / −0,59) ist fast ganz der Unterschied der Arm-Verschiebungen (≈ 0,5 d), mit dem Vorzeichen, das sich aus der
Lage der Regel-Option (Referenz bei nachlegen / leads, Aktion bei konzept / nach V.) ergibt. Eine bloße Gewichtung je Punkt im Verlust
änderte nur die Größe der Arm-Verschiebung (ausgeglichen: beide Arme ≈ gleich → Nachlegen-Gewinn weg). Sinnvoller: Kalibrierung je
(Punkt, Option) – Mittel der gezogenen Restzeit je Gruppe gegen das echte Mittel. Vorab genauere Messung (600 Fälle × 30 Ziehungen,
`je_punkt_sv_600.md`) und Vorhersage der Wirkung, bevor trainiert wird.

## 2026-11-19 20:10: Online – T-Learner mit Suffix-Verlust (tlsv_fest300) +2,23 Tage, Fehler an nachlegen 34 → 10 %, mehr Abweichungen an konzept / nach V.

Aufbau F wie tlcrn (12 Seeds × 200, 300 Ziehungen, keyed_noise, first_only), Modell `models/psp_model_durchlaufzeit_t_learner_sv_crn.pkl`,
Lauf `data/bpic17_psp_tl_sv_online.sh` (18:48–20:05, 12 Prozesse), Bank-Prüfung reproduziert. Logs `suffix_verlust_20261119/online_tlsv.log`,
`abweichungen.log`, Auswertung `modellvergleich_20261116/f_zwoelf_auswertung.md`.
- Gewinn gegen Bank **+2,23 ± 0,50** (tlcrn +2,29, tlrct +1,98, c300 +1,97, Regel +2,63). Gepaart: Regel vor tlsv 0,40 ± 0,32 (n.s.),
  tlcrn vs tlsv 0,05 ± 0,42 (gleich), tlsv vor c300 0,26 ± 0,31.
- Abweichungen von der Regel (konzept / nach V. / nachlegen 1. / leads): **9 / 20 / 10 / 1 %** (tlcrn 1 / 3 / 34 / 8; Prognose 4,4 / 6,8 /
  5,7 / 0,2). 81 % der Fälle ganz ohne Abweichung (tlcrn 63 %). Beitrag je Fall: nachlegen 0,12 d (tlcrn 0,78), konzept 0,09, nach V. 0,02.
- Erwarteter Nachteil aus den Abweichungsraten 0,42 d (tlcrn 0,61), beobachtet 0,40; Fälle ohne Abweichung +0,11 ± 0,34 (kein
  Paarungsglück, bei tlcrn −0,77). **Bereinigt ≈ +2,2 (tlcrn ≈ +2,0)** → bestes PSP, Abstand zur Regel ≈ 0,4 d.
- Deutung: Der Suffix-Verlust löst das Nachlegen-Problem weitgehend (Prognose bestätigt: 34 → 10 %). Der neue Rest-Rückstand kommt aus
  konzept / nach V.: die Wirkung dort wurde kleiner (Diagnose 1,57 → 1,04 / 2,39 → 1,79), online mehr Abweichungen als prognostiziert
  (nach V. 20 statt 7 %). Nahe liegender nächster Hebel: Punktmischung im Suffix-Verlust (Verlust je Arm über Prefixe aller Punkte
  gemischt; konzept-Prefixe ggf. untergewichtet) – nicht untersucht.

## 2026-11-19 18:30: Suffix-Verlust, beide Arme trainiert – Nachlegen-Wirkung 0,32 → 0,98 d, erwartete Fehler an nachlegen 33 → 6 %; konzept / nach V. etwas schwächer

Lauf `data/bpic17_psp_suffix_verlust.sh` (16:10–18:17). Training: Aktion 10 Epochen (CRPS je Epoche 6,8–7,3 d ohne klaren Trend, gezogene
Restzeit im Training 20,3 → 21,3 bei echt 21,6), Referenz 5 Epochen (CRPS 7,16 → 7,13, gezogen 21,4 / echt 21,5); Validierungsverlust je
Schritt unverändert (Aktion 12,21–12,30). Modelle `models/psp_model_durchlaufzeit_t_learner_sv.pkl` (Hülle), `..._sv_crn.pkl` (keyed_noise).
- **Wirkungsdiagnose** (`suffix_verlust_20261119/wirkung/`, gleiche 300 Zustände und Saaten wie crn_schluessel, Bedingung event, gepaart je
  Zustand neu − alt): Vorteil der Regel-Option nachlegen 1. 0,32 → **0,98 d** (+0,67 ± 0,09; Simulator-Wahrheit 2,11 bzw. 1,55 mit Bank
  danach), nachlegen später 0,55 → 0,93 (+0,38 ± 0,15; Wahrheit 0,42), leads 1,08 → 1,86 (+0,78 ± 0,11; 1,32), aber konzept 1,57 → 1,04
  (−0,53 ± 0,09; 2,79) und nach V. 2,39 → 1,79 (−0,59 ± 0,14; 2,40). Mittel je Verlauf +2,2 bis +2,5 d (nachlegen 18,2 → 20,4), SD 12,4 → 14,1,
  ρ unverändert ≈ 0,7, Rauschen bei 300 Ziehungen 0,60 → 0,62.
- **Prognose online** (`prognose.py`, Φ-Formel wie 10:45, Wahlen je Fall aus tlcrn): falsch konzept / nach V. / nachlegen 1. / leads
  0,3 / 3,4 / 33,1 / 3,4 % → **4,4 / 6,8 / 5,7 / 0,2 %**; erwarteter Rückstand zur Regel 0,54 → **0,19 d** (tlcrn online: nachlegen 34 %,
  Prognose damit gut getroffen). Vorsicht: rauschfreie Streuung an nachlegen 1. auf 0 geschätzt; die Rechnung je Zustand ohne Entrauschen
  ergibt 41 → 23 %.
- **Prüfreihe** (Register „T-Learner Suffix-Verlust (Zufallszahlen je Event)“; die alte T-Learner-Zeile ist ohne keyed_noise, Unterschiede
  bei Vorzeichen-Anteilen also teils von der Kopplung): AIPW-Vorzeichen 66 / 90 / 75 / 94 % (alt 70 / 85 / 56 / 68); gegen Simulator-Wahrheit
  nachlegen1 0,28 → 0,98 (richtig 68 → 80 %), leads 0,80 → 1,86 (95 %), konzept 1,47 → 1,04, nach V. 2,47 → 1,79; **Gedächtnis: Restzeit
  nach Zusatzangebot −0,07 → 1,11 d** (Wahrheit 1,55; RCT-T-Learner 1,32), Nachfassen −0,28 → 0,41 (1,92); Lead-Gedächtnis 0,56 → 0,06
  und eingefügtes Angebot −0,07 (beide nur Referenzmodell, ohne Option gezogen); Gültigkeit der Abläufe unverändert (wie TF1);
  Durchlaufzeit gezogen 20,6 → 23,1 (echt 22,8).
- Deutung: Der Suffix-Verlust holt die späte Nachlegen-Wirkung zu einem großen Teil zurück, ohne Gültigkeit oder Schrittfehler zu
  verschlechtern, und erreicht beim Gedächtnistest fast den RCT-T-Learner – mit Daten nur aus dem echten Log. Preis: die Wirkung an konzept
  / nach V. wird kleiner (bleibt richtig gerichtet). Online-Test (`..._sv_crn.pkl`, Aufbau F, 12 Seeds, 300 Ziehungen) wartet auf Zustimmung.

## 2026-11-19 17:55: Online RCT-Lauf (Aufbau F, 12 Seeds) – T-Learner (RCT) +1,98, halbiert die Fehler an nachlegen (zirkulär)

`rct_tlearner_20261118/online_12_seeds.log`, Auswertung `modellvergleich_20261116/f_zwoelf_auswertung.md`, `rct_tlearner_20261118/abweichungen.log`.
- Gewinn gegen Bank: **tlrct_fest300 +1,98 ± 0,42**, zzrct_fest100 +0,99 ± 0,50 (zum Vergleich tlcrn +2,29, tl +1,52, c300 +1,97, Regel +2,63).
  Gepaart: tlrct vs tl (gleiche Bauart, Daten aus dem echten Log) +0,47 ± 0,21 (z 2,3); zzrct vs zztf1 +1,06 ± 0,42; Regel vor tlrct 0,65 ± 0,19.
- Abweichungen von der Regel (konzept / nach V. / nachlegen 1. / leads): tlrct 6 / 4 / **19** / 11 % (tl 8 / 10 / 39 / 20, tlcrn 1 / 3 / 34 / 8).
  Erwarteter Nachteil aus den Abweichungsraten 0,49 d (tlcrn 0,61, tl 0,93); Fälle ohne Abweichung −0,06 ± 0,34 (Paarungsrauschen klein).
- Deutung: Mit unverfälschten Daten halbiert sich der Fehleranteil an nachlegen auch ohne Zufallszahlen je Event; bereinigt liegt tlrct
  (≈ 2,63 − 0,49 = +2,14) gleichauf mit tlcrn (≈ +2,0). Zirkulär (Training im Prüf-Simulator) → nur Obergrenze dafür, was
  bessere Trainingsdaten bringen; für das echte Log nicht verfügbar. tlrct mit keyed_noise nicht getestet.

## 2026-11-19 16:15: RCT-Lauf, Prüfreihe der fertigen Modelle – mit RCT-Daten trägt das Ziehen den Nachlegen-Effekt (zirkulär); Suffix-Verlust-Training gestartet

Prüfreihe 15:11 (Register, Labels „ZZ-TF1 (RCT)“ / „T-Learner (RCT)“; Training auf 32.000 Simulator-RCT-Fällen, Prüfung an echten
Testprefixen bzw. Simulatorzuständen). Vergleich jeweils mit T-Learner (ZZ-TF1) vom echten Log:
- **Gegen die Simulator-Wahrheit** (Vorteil Regel-Option, Tage; Wahrheit konzept 2,79 / nach V. 2,40 / nachlegen1 2,11 / nachlegen2 0,42 / leads 1,32):
  ZZ-TF1 (RCT) 1,35 / 2,13 / 0,58 / 2,07 / 1,15; T-Learner (RCT) 1,64 / 1,63 / **0,94** / 1,85 / 1,23; T-Learner (ZZ-TF1) 1,47 / 2,47 / 0,28 / 0,77 / 0,80.
  Anteil richtig nachlegen1 65 / 72 % (68 %).
- **Gedächtnis:** Restzeit nach eingefügtem Zusatzangebot 1,07 / **1,32 d** (Wahrheit 1,55; T-Learner ZZ-TF1 −0,07), Nachfassen 0,49 / 0,81
  (1,92; −0,28), Lead-Gedächtnis 0,85 / 0,84 (2,83; 0,56).
- AIPW-Vorzeichen offline 82/85/66/78 bzw. 78/86/66/78 % (T-Learner ZZ-TF1 70/85/56/68). Storno-Frist weiter nicht gelernt
  (Median seit letztem O_Sent 10,7 / 11,1 d, 3,5 % in 29–32 d; echt 30,7 / 73 %).
- Deutung: Mit unverfälschten, vom Simulator erzeugten Daten tragen Architektur und freies Ziehen den späten Nachlegen-Effekt zu großen
  Teilen (1,3 von 1,55 d). Vorsicht: zirkulär (Trainingsdaten aus der Prüfumgebung, Simulator-Dynamik einfacher als der echte Log) → nur
  Obergrenze. Ob beim echten Log Confounding oder die schwerer lernbare echte Dynamik den Effekt kostet, bleibt offen. Online (zzrct_fest100,
  tlrct_fest300) läuft seit 15:13.
- 16:10 Training mit Suffix-Verlust gestartet (Nutzer: „führe das aus ja“): `data/bpic17_psp_suffix_verlust.sh`, tmux psp_sv, beide Arme
  warm vom T-Learner (ZZ-TF1), Aktion 10 / Referenz 5 Epochen, TAGs `real_alle_s60_normal_zaehler_zeit_tf1_t_{aktion,referenz}_sv`; danach
  Hülle `models/psp_model_durchlaufzeit_t_learner_sv.pkl`, Kopie mit keyed_noise `..._sv_crn.pkl`, Wirkungsdiagnose
  `suffix_verlust_20261119/wirkung.py` (gleiche 300 Zustände und Saaten wie crn_schluessel, gepaart gegen T-Learner ZZ-TF1) und Prüfreihe
  (Label „T-Learner Suffix-Verlust (Zufallszahlen je Event)“). Kein Online-Test ohne neues OK.

## 2026-11-19 15:05: Suffix-Verlust (sequence_loss) umgesetzt – Rauchtest: gezogene Restzeit nach Zusatzangebot 18,3 → 20,3 d (echt 22,7)

Nutzer: „ja“ zum Verlust auf ganzen gezogenen Suffixen. Umsetzung `prescriptive/estimators/psp_model.py` (SEQUENCE, `_sequence_draws`,
`_crps`, `_sequence_trainer`, `PSPModel._sequence_targets`; params `sequence_loss`, nur mit time_on_event; Standard aus), Optionen
`train_psp_real.py --sequence-loss --sequence-weight/-draws/-batch/-steps`. Je Batch ziehen 32 Prefixe je 16 Suffixe frei wie draw_cases
(Event aus verrauschten Logits ohne Gradient, Zeiten μ + σ·z mit Gradient, neue Dropout-Masken je Schritt, Werte ohne Gradient zurück);
CRPS der Summe der Abstände (≥ 0) gegen die echte Restzeit / 10 d, Gewicht 1 zum Verlust des Originals (Loss Attenuation, GradNorm,
Teacher Forcing 1 unverändert). Ordner `results_100k/suffix_verlust_20261119/`.
- **Gleichheit** (`gleichheit.py`, je Arm 40 echte nachlegen-Prefixe × 200 Ziehungen): Training zieht wie die Bewertung – Aktion 18,31 vs
  18,13 d (SD 12,86 / 12,86), Referenz 18,12 vs 18,17 (12,71 / 13,01). Nebenbefund: beide Arme ziehen für jeden Prefix ≈ 18 d
  (echt nach Zusatzangebot 22,5, nach Senden 20,2).
- **Rauchtest** (`rauchtest.py`, nur Aktionsarm, warm vom T-Learner-Arm, alle Fälle, 2 Epochen à ~2 min, Modell nur im Testordner):
  CRPS 7,19 → 6,84 d, gezogene Restzeit im Training 20,3 → 20,7 (echt 21,2 / 21,0); Validierungsverlust je Schritt 12,21 / 12,25 wie der
  Arm vorher (12,25) – die Schrittvorhersage leidet nicht.
- **Kurzprüfung** (`kurzpruefung.py`, 100 Testfälle mit Zusatzangebot × 100 Ziehungen): gezogene Restzeit 18,33 → **20,33 d** (echt 22,74),
  Rangkorrelation je Prefix 0,21 → 0,23, Streuung der Mittel je Prefix 1,33 → 1,55 d.
- Offen: Entscheidend ist der Unterschied zwischen den Armen am selben Prefix; dafür müssen beide Arme mit dem Verlust trainiert werden.
  Vorschlag (wartet auf Zustimmung): beide Arme warm vom T-Learner, Aktion ~10, Referenz ~5 Epochen, dann Kopplungs-/Effektdiagnose
  mit Zufallszahlen je Ereignis, dann online.

## 2026-11-19 14:10: Simulator erzeugt zu viele späte neue Angebote – nicht zu langsame Erstellung, nicht die Zuteilung

`modellvergleich_20261116/nachlegen_simulator_angebote.py` (Ausgabe `nachlegen_simulator_angebote/`: `nachlegen_simulator_angebote.md`,
`zellen.csv`, `kontraste.csv`, `uebergaenge_suspend.csv`, Rohfälle `faelle.pkl`): korrigierter Simulator, je Zuteilung (random wie Aufbau F,
learned + berechtigung erfahrung als Katalogkopie) 10 Seeds × 2.000 gewertete Fälle; erster Besuch an angebot_nachlegen 50/50 gelost,
zusätzlich die natürliche Wahl des Simulator-Modells festgehalten (EventTimeModel.draw umhüllt). Echter Log beobachtet.
- **Korrektur zu 11:15:** Das erzwungene O_Create Offer direkt nach der Entscheidung kommt im Simulator wie im Log sofort (0,002 vs 0,005 d).
  Die „0,92 vs 0,50 d je Zusatzangebot“ mischten sofortige und späte Angebote. Ursache ist die **Häufigkeit später neuer Angebote**.
- **Simulator-Fehler, für alle Fälle ohne Eingriff:** nach W_Call after offers|suspend folgt ein neues Angebot in 9,6–9,7 % (echt 5,5 %) bei
  1 Angebot, 11,8 vs 7,6 % bei 2, 12,4–13,6 vs 10,2 % bei 3; neue Angebote nach dem ersten O_Sent je Fall 0,32–0,33 vs 0,23 (+40 %);
  Wartezeit davor 6,1–6,3 vs 5,5 d. Fälle dauern 22,4–22,7 vs 21,9 d, Storno-Anteil gleich (0,33).
- **Zuteilung ist es nicht:** random und learned fast gleich (randomisierter Effekt Restzeit +1,86 ± 0,22 vs +1,74 ± 0,22 d, Übergangsanteile gleich).
  Also ein Fehler des Next-Event-Modells des Simulators (Übergang suspend → O_Create Offer zu hoch), gleichmäßig über die Angebotszahl.
- **Auswirkung auf die Wahrheit an nachlegen:** extra − senden in der Zeit vor späten Angeboten: Simulator randomisiert +0,83–0,93 d,
  Simulator beobachtet +0,96–1,18, echt beobachtet +0,51 → über diesen Kanal grob **0,3–0,5 d** zu viel. Insgesamt liegt der beobachtete
  Kontrast des Simulators (Restzeit, unerzwungen extra − senden) aber im Rauschen des echten (+2,66 ± 0,54 learned / +3,24 ± 0,59 random vs
  +2,28 ± 0,24 echt); der randomisierte Effekt (+1,7–1,9) liegt in beiden Zuteilungen deutlich unter dem beobachteten (Selektion: natürlich
  extra gewählte Fälle sind ohnehin ≈ 1,6 d langsamer).
- **Folgerung:** Die Simulator-Wahrheit an nachlegen (+1,55 d) ist eher um einige Zehntel Tage zu hoch, die Richtung (senden besser) bleibt.
  Für tlcrn würde der Rückstand zur Regel dadurch nur um grob 0,1 d kleiner. Das PSP liegt in diesem Kanal auch unter dem echten Log
  (+0,08 vs +0,51 d), der Hauptteil seines Defizits ist also PSP-seitig. Für die Arbeit als Einschränkung des Simulators festhalten;
  eine Korrektur des Simulators würde alle bisherigen Online-Ergebnisse verschieben (nur mit Zustimmung).

## 2026-11-19 12:55: Online – T-Learner mit Zufallszahlen je Ereignis (tlcrn_fest300) bestes PSP, +2,29 Tage

Aufbau F (korrigierter Simulator, 12 Seeds × 200 Fälle, gepaart, 300 Ziehungen fest, first_only angebot_nachlegen); einziger
Unterschied zu tl_fest300: params keyed_noise (Hüllen-Kopie `models/psp_model_durchlaufzeit_t_learner_zztf1_crn.pkl`).
Ergebnisse `modellvergleich_20261116/f_zwoelf_auswertung.md`, `abweichungen_regel.md`, Log `crn_schluessel/online_tlcrn.log`.

- **Gewinn gegen die Bank +2,29 ± 0,44 Tage** (T-Learner gleiche Ziehungen +1,52, (c) 300 +1,97, Regel +2,63).
- Gepaart: **gegen T-Learner +0,77 ± 0,32 (z 2,4)**, gegen (c) 300 +0,32 ± 0,30 (z 1,0), **Regel nur noch 0,35 ± 0,37 schneller (z 0,9, nicht signifikant)**.
- Abweichungen von der Regel (an echten Wahlen) konzept 8 → 1 %, nach V. 10 → 3 %, nachlegen (1.) 39 → 34 %, leads 20 → 8 %;
  vorhergesagt waren 0,3 / 0 / 30 / 3 % – an den drei klaren Punkten wirkt die Kopplung fast wie berechnet, an nachlegen bleibt der Bias.
- Vorsicht bei der Höhe: Fälle **ohne** Abweichung sind unter tlcrn 0,77 ± 0,37 Tage schneller als unter der Regel, obwohl dort
  dieselben Wahlen fallen – das ist Paarungsrauschen des Simulators (Zuteilungsstrom), etwa −2 SE. Aus den Abweichungsraten mit
  der wahren mittleren Wirkung erwartet: Nachteil 0,61 statt 0,93 Tage (tl_fest300) → **bereinigter Gewinn ≈ +2,0 Tage**, genau die
  Vorhersage aus der Kopplungsmessung (+1,9–2,0). Gegen T-Learner also sicher besser, gegen (c) 300 etwa gleich.
- Der verbleibende Rückstand liegt fast ganz an angebot_nachlegen (Beitrag +0,78 Tage je Fall, 31 % der Fälle mit Zusatzangebot);
  Ursache ist der Bias des Effekts (siehe 11:15: Angebotserstellung im Simulator langsamer als im Log, Nachfass-Wartezeiten und Storno-Anstieg zu klein).
- Folgerung: Zufallszahlen je Ereignis sind ein allgemeiner Hebel (keine datensatzspezifische Eingabe, ändert keine Invariante,
  Verteilung je Ziehung unverändert) und sollten für alle PSP-Bewertungen Standard werden; die Ziehungszahl wird dadurch weniger wichtig.

## 2026-11-19 11:15: Gezogene vs. echte Verläufe nach einem Zusatzangebot – wo die Zeit fehlt

`modellvergleich_20261116/nachlegen_verlaeufe.py` (`nachlegen_verlaeufe.md`, `_token.csv`, `_kennzahlen.csv`): ab der Entscheidung am ersten
nachlegen bis zur ersten W_Validate application|start (sonst Fallende); Simulator randomisiert mit Bank-Fortsetzung, PSP je 60 Zustände ×
100 Ziehungen, echter Log beobachtet (3.221 extra / 26.907 senden). Zeit je Token = Abstände vor dem Token.
- **extra − senden, Zeit bis Validierung/Ende:** echt +2,59, Simulator +2,28, T-Learner +0,21, Steigung −0,15, β-NLL 1 +0,40 d.
- **Events stimmen weitgehend:** O_Sent +1,06 / +1,06 / +0,90 (echt / Simulator / β-NLL), O_Created +1,27 / +1,28 / +1,18,
  Nachfass-Schleifen +0,38 / +0,18 / +0,15, O_Cancelled +0,68 / +0,65 / +0,49; Abstand der Option selbst ≈ 0 überall.
- **Zerlegung gegen den Simulator (online maßgeblich; 1,88 d fehlen bei β-NLL):** Zeit vor O_Create Offer +1,08 vs. +0,08 (≈ 1,0 d) – der
  Simulator braucht je zusätzlichem Angebot im Mittel 0,92 d, PSP 0,36–0,44, **echter Log 0,50**; Wartezeiten der Nachfass-Schritte
  (ate_abort +0,11 vs −0,23, resume +0,23 vs +0,05, withdraw −0,01 vs −0,20; ≈ 0,7 d); Storno +0,79 vs +0,63 (≈ 0,16 d).
- **Gegen den echten Log (2,19 d fehlen, beobachtet):** Storno +1,70 vs +0,63 (≈ 1,1 d; Storno-Anteil nach Zusatzangebot echt +7,8 Pp,
  Simulator +4,2 Pp, PSP +2,1–2,9 Pp), Zeit vor O_Create Offer +0,51 vs +0,08 (≈ 0,4 d), Nachfass-Wartezeiten ≈ 0,6 d.
- **Folgerung:** Kein einzelner Fehler. Ein guter Teil des Simulator-Effekts an nachlegen (≈ 0,5 d) entsteht, weil der Simulator zusätzliche
  Angebote langsamer erstellt als der echte Log (0,92 vs 0,50 d) – dort liegt das PSP näher an der Realität und wird online dafür bestraft.
  Echte Defizite des PSP: zu geringer Anstieg der Stornos nach Zusatzangebot und zu kurze Nachfass-Wartezeiten im frei gezogenen Verlauf.
- **Korrektur 14:10:** nicht langsamere Erstellung, sondern zu viele späte neue Angebote im Simulator; Anteil an der Wahrheit grob 0,3–0,5 d (Eintrag 14:10).

## 2026-11-19 11:05: Sonde „zwei Angebote“ – die Information steckt in h; der β-NLL-Kopf nutzt sie, der Fehler liegt im Ziehen

`zeitkopf_sonde_20261118/angebote_sonde.py` (Ordner `angebote_sonde/`): 3.000 Testfälle, Schnitt nach dem ersten O_Sent, echte Suffixe mit
Teacher Forcing 1, h = Eingang des Abstandskopfs; ausgewertet an 5.807 Warteschritten (W_Call after offers|ate_abort / |resume), Ridge
außerhalb der Stichprobe (5 Fallgruppen). Angebotszahlen nur in der Sonde.
- **Lesbarkeit:** Zahl erstellter / verschickter Angebote aus h R² 0,51–0,57; „≥ 2 O_Sent“ zu 93 % richtig (Grundrate 82 %). Die
  Ereigniszähler kommen in h an, abgeschwächt.
- **Wartezeit je Schritt, ≥ 2 minus 1 O_Sent (Tage):** echt ate_abort +0,76, resume −0,60 (gesamt +0,13). Ridge je Event auf h: +0,59 /
  −0,65 (gesamt +0,01–0,05); mit Angebotszahlen zusätzlich +0,15 gesamt, R² unverändert 0,284 → 0,285 → h enthält die Information.
  Trainierte Köpfe: T-Learner / Steigung ate_abort −0,36 / −0,31 (**falsches Vorzeichen**), resume −0,56 / −0,79; **β-NLL 1: +0,57 /
  −0,57 ≈ echt**.
- **Abschnitt letztes O_Sent → A_Validating** (Summe der Kopf-Mittel entlang der echten Events, 1.673 / 422 Fälle mit 1 / ≥ 2 O_Sent):
  echt 8,59 / 8,76 d; T-Learner 8,08 / 6,31, Steigung 8,75 / 7,01, ZZ-TF1 8,12 / 6,29 (je ~1,8 d zu kurz bei ≥ 2), **β-NLL 1 8,88 / 8,79**.
  Warteschritte je Fall 1,90 / 2,15.
- **Deutung:** Ergebnis A – h enthält die Information; die attenuierten Köpfe nutzen sie falsch (1/σ²: ate_abort hat 28 % Abstände < 1 h),
  der β-NLL-Kopf richtig. Trotzdem zieht die β-NLL-Variante an nachlegen keinen Effekt (Kundenantwort −0,44 statt +0,64, bis letztes O_Sent
  +0,23 statt +0,83) → der Fehler liegt nicht im Zeitkopf bei echten Events, sondern in den frei gezogenen Verläufen nach einem
  Zusatzangebot (Events, Schleifen, Zeitpunkt späterer O_Sent). Außerdem ist der Effekt populationsabhängig: über alle Fälle mit ≥ 2 O_Sent
  nur +0,17 d, bei Zusatzangebot am ersten nachlegen +0,64 / +0,83 d. Punkt 2a (nichtlinearer Kopf) und 2b (LSTM vergisst) sind damit
  nicht der nächste Schritt; nächster Prüfschritt: gezogene vs. echte Verläufe nach Zusatzangebot schrittweise vergleichen.

## 2026-11-19 10:45: Zufallszahlen je Ereignis statt je Schritt – Kopplung ρ 0,15 → 0,7, Rauschen −40 %, Verteilung unverändert

- Umsetzung (Nutzer: „teste die Zufallszahlen nach Event-Typ“): `psp_model.py` params `keyed_noise` (Standard aus, nur beim Ziehen,
  nur time_on_event-Modelle), `PSPModel._keyed_draw`, Hash `_keyed_uniform` (splitmix64). Event-Wahl: Logit-Rauschen + Gumbel-Max,
  Schlüssel (Saat, Ziehung, voriges Event, dessen Vorkommen im Suffix); Zeiten: Normal, Schlüssel (Saat, Ziehung, gezogenes Event,
  Vorkommen). Datensatzunabhängig; Dropout, Verlust, Training unverändert. Selbsttest: gleichverteilt, deterministisch, unkorreliert.
- Diagnose `modellvergleich_20261116/crn_schluessel.py` (300 Simulatorzustände × 100 Ziehungen, gleiche Saat; „schritt“ reproduziert
  punkte_alle). T-Learner schritt → event: ρ konzept 0,12 → 0,73, nach V. 0,13 → 0,69, nachlegen 1. 0,14 → 0,70, nachlegen später
  0,11 → 0,37, leads 0,17 → 0,72; Rauschen je Entscheidung bei 300 Ziehungen ≈ 1,0 → 0,57–0,60 d (später 0,82). Mittel je Verlauf
  (19,9 / 19,8 d usw.) und SD je Verlauf (12,8 / 12,8) gleich → Verteilung unverändert; Vorteil der Regel-Option im Rahmen des Rauschens
  gleich (1,47 / 1,57; 2,47 / 2,38; 0,28 / 0,32; 0,80 / 1,08). Zustände mit richtigem Vorzeichen (100 Ziehungen): konzept 75 → 95 %,
  nach V. 93 → 95 %, nachlegen 1. 68 → 67 %, leads 72 → 92 %. ZZ-TF1 (ein Netz) gleiche Kopplung (ρ 0,12–0,23 → 0,63–0,73).
- Erwartung online T-Learner, 300 Ziehungen (Φ-Formel): falsch konzept 6,9 → 0,3 %, nach V. 0,9 → 0 %, nachlegen 38,8 → 29,7 %, leads
  21,2 → 3,4 %; erwarteter Rückstand zur Regel (mit Simulator-Wahrheit bewertet) 0,88 → 0,48 d. nachlegen bleibt wegen der Verzerrung.

## 2026-11-19 10:00: MC-Dropout trägt nichts zum Entscheidungsrauschen bei (Diagnose an/aus)

`modellvergleich_20261116/dropout_anteil.py` (Ordner `dropout_anteil/`): dieselben 300 Simulatorzustände wie punkte_alle, 100 Ziehungen je
Option, gleiche Saat; „aus“ = Masken durch Einsen ersetzt (Encoder + Decoder, trainierte Rate fest 0,1 in allen 8 Zellen), Event- und
Zeitziehung unverändert. T-Learner und ZZ-TF1 (ein Netz). „an“ reproduziert punkte_alle des T-Learners exakt (1,47 / 2,47 / 0,28 / 0,77 / 0,80).
- **Dropout-Anteil an der Varianz eines Verlaufs: −10 … +2 % (≈ 0)**; SD je Verlauf an/aus 12,5–14,9 d praktisch gleich; ρ der Optionen
  an 0,11–0,17 (T-Learner) / 0,12–0,23 (ZZ-TF1), aus 0,08–0,16 / 0,12–0,23; Rauschen je Entscheidung bei 300 Ziehungen an / aus ≈ 1,0 / 1,0 d
  an allen Punkten. → Das Rauschen kommt aus der Event- und Zeitziehung je Schritt, nicht aus den Masken; ein geringerer Dropout kann es
  nicht senken. ρ ist auch mit einem Netz (ZZ-TF1) so niedrig → die zwei Netze des T-Learners sind nicht der Grund (Schritt-Ausrichtung).
- Auch die Verzerrung kommt nicht vom Dropout: Vorteil an nachlegen 1. Besuch an 0,28 / aus 0,05 d (T-Learner; ZZ-TF1 0,12 / 0,01).
- Rauschfreie Streuung der Schätzungen zwischen Zuständen (Varianz der Zustandsmittel minus SE², grob): T-Learner nachlegen 1. Besuch ≈ 0
  → das PSP schätzt dort für fast alle Fälle denselben kleinen Vorteil (0,28 d); mit unbegrenzt vielen Ziehungen wählte es meist die Regel,
  für ≤ 5 % Fehlentscheidungen bräuchte es aber rund 10.000 Ziehungen je Option (SE 0,17 d).

## 2026-11-19 09:20: Effekt je Punkt über alle Quellen (Nutzerfrage: kann AIPW sich irren?)

Vorteil der Regel-Option in Tagen, konzept / nach V. / nachlegen 1. / leads: AIPW echter Log 5,37 / 2,94 / 1,46 / 2,22 (E-Wert 2,25 / 1,75 /
1,45 / 1,60, Placebo |d| ≤ 0,07); Causal Forest (Testfälle, Mittel, SD) 4,21 (0,58) / 2,28 (0,25) / 1,18 (0,23) / 2,22 (0,63), wählt 100 %
Regel; Simulator randomisiert 2,79 / 2,40 / 2,11 (Bank-Fortsetzung 1,55) / 1,32; T-Learner (Simulatorzustände) 1,47 / 2,47 / 0,28 / 0,80;
Steigung + β-NLL 1: 2,22 / 3,09 / 0,57 / 1,07. An nachlegen zusätzlich naive Differenz im echten Log (beobachtet, unbereinigt) +2,29 d
Restzeit ab 1. O_Created. Alle Referenzen gleiches Vorzeichen; PSP an nachlegen unter jeder Referenz. AIPW und Forest teilen Daten und
Annahme (keine unbeobachteten Störgrößen), sind also keine unabhängige Bestätigung; online zählt ohnehin die randomisierte Simulator-Wahrheit.

## 2026-11-19 02:50: Zeitkopf je Event mit β-NLL 1 – Schranke verfehlt (nachlegen 0,57 d), Kundenantwort unverändert → 1/σ² ist nicht die Ursache

- Training 01:37–02:30 (Aktion 25 min, Referenz 28 min). Sonde (1.500 Fälle; Aktion / Referenz, in Klammern Steigung): Kopf an A_Cancelled
  21,2 / 20,9 d (20,6 / 21,4; echt 20,6), MAE dort 5,1 / 5,0 (6,3 / 5,8), σ 6,8 / 7,4; gezogen seit O_Sent bis Storno Median 27,8 / 27,9
  (26,7 / 27,8; echt 30,7), Anteil 29–32 d 13 %; MAE alle Schritte 0,42 / 0,43 (0,42); Antwort O_Sent → Validierung 9,4 / 8,8 bzw.
  9,8 / 9,0 d bei 1 / ≥ 2 Angeboten (Steigung 9,2 / 7,2; echt 7,0 / 6,9).
- Prüfreihe, Vorteil der Regel-Option (Simulator / Steigung / β-NLL 1): konzept 2,79 / 2,47 / 2,22; nach V. 2,40 / 2,88 / 3,09; **nachlegen
  1. Besuch 2,11 / 0,37 / 0,57**; nachlegen später 0,42 / 0,82 / 0,47; leads 1,32 / 1,27 / 1,07. MC-SE je Entscheidung 1,52 → 1,71.
- Wartezeiten nach dem Nachlegen (extra − senden): bis letztes O_Sent +0,23 (Steigung +0,24, echt +0,83), Kundenantwort **−0,44**
  (−0,43, echt +0,64), Nachfass-Start → Validierung −0,27 (−0,25, echt +1,45) – praktisch unverändert.
- **Schranke (≥ 1,0 d an nachlegen) verfehlt → kein Online-Test**; Suffixgüte läuft noch.
- **Folgerung:** Mit ungewichtetem Mittel (β = 1) lernt der Zeitkopf die längere Kundenantwort nach zwei Angeboten genauso wenig. Die
  1/σ²-Gewichtung erklärt also den Storno-Versatz (Befund 00:50), nicht den fehlenden Effekt an nachlegen. Die Vermutung von 01:35 ist
  widerlegt. Wahrscheinlicher: Der Zustand h an diesen Schritten enthält die Information „zwei Angebote offen“ nicht in einer Form, die der
  lineare Kopf je Event nutzen kann (ungeprüft).
- **Suffixgüte β-NLL 1** (1.000 Testprefixe, Aktion / Referenz, in Klammern Steigung): DLS 0,410 / 0,409 (0,407 / 0,408); Länge-MAE 10,7 /
  10,4 (10,9 / 10,5); 1. Abstand MAE 14,6 / 15,1 h (12,9 / 12,2); Restzeit MAE 8,87 / 8,94 d (8,48 / 8,45); **Bias +3,2 / +3,2 d** (+1,7 / +1,5);
  CRPS 5,54 / 5,56 (5,39 / 5,36); Abdeckung 80 % 69 / 66 % (71 / 75 %). Auf zufälligen Prefixen schlechter: die ungewichteten Mittel heben
  die kurzen Abstände an (zu lange Restzeit). Zeile in `suffix_tabelle_bild.py` ergänzt.

## 2026-11-19 01:50: Online-Ergebnis Zeitkopf je Event (Steigung), 12 Seeds – realistische Zeiten, kein Entscheidungsgewinn

- `tlks_fest300` (Aufbau F, 12 × 200 Fälle, 300 Ziehungen, first_only): Gewinn gegen Bank **+1,41 ± 0,38 d**; gepaart gegen T-Learner
  (`tl_fest300` +1,52) **−0,11 ± 0,30**, gegen (c) 300 −0,56 ± 0,42, gegen Regel −1,22 ± 0,28 (z 4,4). Regel-Option 80 % der Wahlen
  (T-Learner 76 %), 1,79 Angebote je Fall (Regel 1,26).
- Abweichungsanalyse neu mit 12 Seeds (`abweichungen_regel.py`): Abweichungen konzept / nach V. / nachlegen 1. / leads 2 / 2 / 43 / 7 %
  (T-Learner 8 / 10 / 39 / 20 %); Fälle ohne Abweichung −0,34 ± 0,40; Zusatzangebote an nachlegen kosten **3,00 d je Fall** (SE über Seeds
  0,45; Wahrheit bei Zufallsauswahl 1,55) und machen 1,19 der 1,22 d Rückstand aus. Der Zeitkopf hat drei Punkte an die Regel gebracht,
  an nachlegen bleibt der Fehler (geschätzter Effekt 0,37 statt ~1,55 d).

## 2026-11-19 01:40: Online-Test Versatz gestrichen; Zeitkopf je Event mit β-NLL β = 1 gestartet

- Auf Wunsch des Nutzers („okay dann mach das“) Online-Test `tlko_fest300` gestrichen (Pipeline psp_kopf_versatz vor dem Start beendet):
  Modell ≈ unveränderter T-Learner, Prüfreihe nachlegen 1. Besuch −0,14 d (T-Learner +0,28) → online ≈ T-Learner erwartet.
- Neu `data/bpic17_psp_zeitkopf_bnll.sh`, tmux psp_kopf_bnll, Start 01:37: wie Variante Steigung (vom T-Learner-Arm, Steigung je Event,
  nur Zeitköpfe, LR 1e-3 / 3e-2, Aktion 30 / Referenz 12 Epochen), einziger Unterschied `--beta-nll 1.0` (Mittel ohne 1/σ²-Gewicht,
  σ weiter gelernt). Hülle `t_learner_kopf_steigung_bnll1.pkl`, Label „T-Learner Kopf je Event (Steigung, β-NLL 1)“, Online-Arm
  `tlkb_fest300`. Danach Sonde, Storno, Prüfreihe, `nachlegen_wartezeiten.py` (nimmt jetzt weitere Ordner als Argument), Schranke:
  online nur bei geschätztem Vorteil an nachlegen 1. Besuch ≥ 1,0 d (Steigung 0,37); dann Suffixgüte.

## 2026-11-19 01:05: Wo die PSP-Policies von der Regel abweichen und was es kostet – der ganze Rückstand kommt aus Abweichungen ohne Signal

Skript `modellvergleich_20261116/abweichungen_regel.py` (Ausgabe `abweichungen_regel.md`, `_punkte.csv`, `_faelle.csv`), Aufbau F, 12 Seeds
(tlks bisher 6). Gepaart je Seed und Fall-ID gegen den Regel-Lauf; nachlegen nur 1. Besuch (first_only). Vergleichsmaßstab: wahrer Nachteil der
Nicht-Regel-Option im Simulator (randomisiert): konzept +2,79, nach V. +2,40, nachlegen 1. Besuch +1,55 (Bank-Fortsetzung), leads +1,32 d.
- **Abweichungsanteile** (konzept / nach V. / nachlegen 1. / leads): c_fest300 1 / 5 / 9 / 6 %; c_fest100 10 / 13 / 22 / 17 %; zztf1 24 / 12 / 52 /
  47 %; tl_fest300 8 / 10 / 39 / 20 %; tl_fest500 4 / 6 / 36 / 13 %; **tlks 2 / 1 / 45 / 7 %** (Zeitkopf: an drei Punkten näher an der Regel, an
  nachlegen häufiger Zusatzangebote als der T-Learner).
- **Fälle ohne Abweichung kosten nichts:** Differenz zur Regel −0,08 … +0,55 d (SE 0,3–0,5), d. h. die Paarung trägt, der Rückstand entsteht in
  den abweichenden Fällen.
- **Abweichende Fälle sind nicht billiger als zufällig gewählte, eher teurer:** nachlegen beobachtet 1,77 / 4,61 / 2,95 / 2,47 / 1,91 / 3,10 d
  (c100 / c300 / zztf1 / tl / tl500 / tlks; SE 0,6–1,5) gegen wahr 1,55; leads 3,32 / 6,51 / 4,57 / 0,89 / 2,30 / 4,14 gegen 1,32. Gesamt:
  beobachteter Rückstand ≥ erwarteter bei zufälliger Auswahl in jedem Arm (c300 0,66 vs 0,22; tl 1,11 vs 0,93; tl500 1,24 vs 0,73; tlks 1,45
  vs 0,76; zztf1 2,70 vs 1,54). Die PSP-Policies wählen die Fälle für Abweichungen also ohne nutzbares Signal.
- Die abweichenden Fälle sind keine besonders langen Fälle (Durchlaufzeit unter Regel 18,4–19,3 vs. 18,3–18,7 d ohne Abweichung).
- **Hauptquelle des Verlusts: Zusatzangebot an angebot_nachlegen** (tl 0,76 von 1,11 d, tlks 1,27 von 1,45 d).
- Folgerung: Im Simulator ist die Regel-Option an allen Punkten für praktisch jeden Fall besser (wahre Effekte +1,3 … +2,8 d bei
  Fall-zu-Fall-SD 0,2–0,7 d, Befund 16.11.). Eine Fall-für-Fall-Policy kann die Regel dort nicht schlagen, nur verlieren; jede Abweichung kostet
  im Mittel den vollen Effekt. Eine vorsichtige Policy (nur bei deutlichem Unterschied abweichen) kann höchstens Regel-Niveau erreichen. Deckt
  sich mit AIPW-Screening (kein Policy-Gewinn am echten Log) und den CATE-Schätzern (Causal Forest wählt 100 % Regel).
- **Warum der Causal Forest die Regel trifft und PSP nicht (01:10):** Die Abweichungsraten folgen fast genau aus mittlerer PSP-Schätzung des
  Regel-Vorteils (punkte_alle, Simulatorzustände) und Monte-Carlo-SE je Entscheidung (MC-SE bei 100 Ziehungen / √3), P(falsch) = Φ(−Schätzung/SE).
  tl_fest300 erwartet / beobachtet: konzept 6,8 / 8 %, nach V. 0,9 / 10 %, nachlegen 1. 38,8 / 39 %, leads 21,3 / 20 %; tlks: 0,3 / 2, 0,1 / 1,
  33,7 / 45, 8,3 / 7 %. Ursache an nachlegen: PSP schätzt den Vorteil auf 0,28 / 0,37 d (Wahrheit 1,55 Bank-Fortsetzung bzw. 2,11 RCT), obwohl es
  fast so viele zusätzliche Events zieht wie der Simulator (5,6 / 5,8 vs. 6,9) – die Zusatzschritte kosten in den Ziehungen kaum Zeit. Dazu
  ±0,9–1,0 d Monte-Carlo-Rauschen je Fall. Der Forest lernt die Outcome-Differenz direkt und mittelt über Tausende echte Fälle: Effekte
  1,2–4,2 d bei Rauschen 0,1–0,4 d → nie falsches Vorzeichen.
- **Wo die Zeit des Zusatzangebots fehlt (01:15, `nachlegen_wartezeiten.py`/`.md`; extra − senden, Tage):** Events stimmen inzwischen
  (O_Sent vor Validierung echt +1,06, Simulator +1,06, Steigung +0,91, T-Learner +0,92; (c) nur +0,33). Es fehlen zwei Wartezeiten:
  (1) Zeit bis zum letzten O_Sent echt +0,83, Simulator +1,46, Steigung +0,24; (2) Kundenantwort letztes O_Sent → W_Validate start echt
  +0,64, Simulator +0,50, Steigung **−0,43** (zwei Angebote → Antwort in den Ziehungen kürzer statt länger). Nachfass-Start → Validierung
  echt +1,45, Simulator +1,92, Steigung −0,25, T-Learner −0,28, (c) +0,16. Der echte Log ist beobachtet (nicht randomisiert), zeigt aber
  dasselbe Muster wie der randomisierte Simulator → das Modell könnte es aus seinen Trainingsdaten lernen, tut es aber nicht.
- **Wo die Kundenantwort im Log steckt (01:35):** Im Abschnitt letztes O_Sent → W_Validate start liegt der längste Abstand zu 53 % vor
  W_Call after offers|ate_abort und zu 39 % vor |resume (72 % der Abschnittszeit). Diese Events haben gemischte Abstände (ate_abort: 28 % < 1 h,
  67 % > 1 d; resume: 9 % / 88 %) – dasselbe Muster wie bei A_Cancelled, wo die sicheren kurzen Fälle das 1/σ²-Gewicht tragen. Vermutung
  (ungeprüft): deshalb fehlt die längere Antwort nach zwei Angeboten. Rechnung: träfe das PSP an nachlegen den Effekt (1,55 d) bei heutigem
  Rauschen (0,88 d), wäre es dort zu 4 % falsch; erwarteter Rückstand zur Regel ≈ 0,13 d (≈ Causal Forest −0,12) statt 1,45.

## 2026-11-19 00:50: Zeitkopf je Event – nur Versatz wirkt nicht (1/σ²-Gewichtung), Steigung nötig; Suffixgüte der Steigung

- **Variante nur Versatz (Sonde 1.500 Fälle, 00:25): wirkungslos.** Kopf an A_Cancelled 3,4 / 3,6 d (Aktion / Referenz; echt 20,6; vorher
  3,6), σ 23,2 / 22,3 d, gezogen seit O_Sent bis Storno Median 9,6 / 10,3 d, MAE alle Schritte 0,58 / 0,57 – praktisch der unveränderte
  T-Learner. Gelernte Versätze: A_Cancelled-Mittel −0,26 / −0,05 Einheiten (Steigungsvariante +2,1 / +2,5); große Versätze (bis 6,7) nur bei
  seltenen Events (W_Personal Loan collection), dort Adam-Rauschen.
- **Ursache (an den Sondendaten geprüft):** Loss Attenuation gewichtet den Fehler des Mittels mit 1/σ². Vor A_Cancelled sind 13 % der echten
  Abstände < 1 Tag; dort ist der Kopf sicher (Kopf 1,3 d, σ klein), und diese Schritte tragen ~100 % des 1/σ²-Gewichts. Das gewichtete Residuum
  ist 0,02 Einheiten (ungewichtet 10,3): Ein gemeinsamer Versatz je Event steht damit im Gleichgewicht bei ~0. Die Steigung auf h trennt beide
  Gruppen (kurze Stornos 11,1 d, lange 23,3 d) und kann deshalb das Mittel der langen heben. Folgerung: Ein Versatz allein reicht unter Loss
  Attenuation nicht, wenn die Abstände eines Events gemischt sind; die zustandsabhängige Steigung ist der wirksame Teil.
- **Suffixgüte Variante Steigung** (1.000 Testprefixe, 100 Ziehungen, gleiche Prefixe wie T-Learner; Aktion / Referenz, vorher T-Learner):
  DLS 0,403 → 0,407 / 0,408; Länge-MAE 11,6 / 11,1 → 10,9 / 10,5; 1. Abstand MAE 11,7 / 11,8 → 12,9 / 12,2 h; Restzeit MAE 8,32 / 8,35 →
  8,48 / 8,45 d; **Restzeit-Bias −0,3 / −0,6 → +1,7 / +1,5 d** (zufällige Prefixe, nicht nur Wahlpunkte: jetzt leicht zu lang); CRPS 5,50 / 5,56
  → 5,39 / 5,36; Abdeckung 80 % 78 / 80 → 71 / 75 % (schmaler). Ungültige Übergänge je 100 Events (Prüfreihe) 0,63 → 0,31 zwischen, 0,39 → 0,25
  innerhalb. Storno-Spalten: Median 27,6 / 26,9 d, Anteil 29–32 d 14 % (echt 30,7 d / 73 %). In `suffix_tabelle_bild.py` ergänzt.
- Online Steigung (`tlks_fest300`) läuft seit 23:38, je Seed ~63 min bei 6 Workern, 3 von 12 Seeds fertig (00:44); Ende ~02:00. Danach Online
  Versatz (`tlko_fest300`, ~2 h) – erwartbar ≈ T-Learner, da das Modell sich kaum geändert hat.
  **Zwischenstand 01:00 (Seeds 0–5, gepaart):** Gewinn gegen Bank +1,81 ± 0,43 d; gegen T-Learner (`tl_fest300`, gleiche Seeds +2,05)
  **−0,24 ± 0,41**, gegen (c) −0,62 ± 0,56, gegen Regel −1,45 ± 0,49. Realistische Zeiten bringen bisher keinen Entscheidungsgewinn.

## 2026-11-18 22:30: β-NLL nach Epoche 3 abgebrochen (6,8 d); Zeitkopf je Event auf den T-Learner-Armen gestartet

- β-NLL Epoche 3 (kleine Sonde): Kopf an A_Cancelled 6,8 d (echt 19,3), gezogen Median 12,8 d, MAE alle Schritte 0,60. Auf Wunsch des Nutzers
  („ja und abbrechen“) um 22:25 abgebrochen samt Begleiter und angehängter T-Learner-Kette. Checkpoints ep1–3 und Modelle in
  `beta_nll_20261118/checkpoints`, `modelle/`.
- **Umsetzung:** `dropout_uncertainty_decoder.add_event_time_parameters(slopes)`: je Zeitausgabe (Mittel und log-Varianz von Abstand und
  Fallzeit, getrennt) ein eigener Versatz je Event, mit `slopes` zusätzlich eine Steigung je Event auf h (Wechselwirkung); mit null begonnen.
  psp_model: TRAIN `time_event_head` ("offset"/"slope"), `head_only` (nur Zeitköpfe lernen, Rest eingefroren, `_head_only_trainer` ohne
  GradNorm, da es am eingefrorenen Zustand misst), `offset_learning_rate`; `_load_net` erkennt die neuen Gewichte; train_psp_real
  `--time-event-head`, `--head-only`, `--offset-learning-rate`. Verlust (attenuiert), Dropout-Masken und gezogene Suffixe unverändert.
- **Tests (CPU, Aktion-Arm, 120 Testfälle):** Null-Start identisch (Abweichung 0), nur 36.832 von 1,15 Mio. Gewichten lernen, NLL sinkt in
  60 Schritten, Kopf an A_Cancelled 3,5 → 4,2 d (Versatz wandert ≈ Lernrate je Schritt → Versätze mit 3e-2), Checkpoint-Rundreise exakt, Ziehen läuft.
- **Läufe** (`data/bpic17_psp_zeitkopf_je_event.sh`, Ordner `zeitkopf_je_event_20261118/`): je Arm des T-Learners (ZZ-TF1) nur die Zeitköpfe
  nachtrainiert auf den Wahlpunkt-Proben des Arms, TF 1, LR 1e-3 / Versätze 3e-2, Aktion 30 / Referenz 12 Epochen. Variante **Steigung**
  (tmux psp_kopf_steigung, Hülle `t_learner_kopf_steigung.pkl`, Online-Arm `tlks_fest300`) und Vergleich **nur Versatz** (psp_kopf_versatz,
  `t_learner_kopf_versatz.pkl`, `tlko_fest300`). Danach je Variante Sonde (1.500 Fälle), Storno-Messung, Prüfreihe, Online F 12 Seeds.
  Ausgangswerte der Arme (Sonde 16:50): Kopf an A_Cancelled 3,6 d (echt 20,6), Summe O_Sent → Storno 8,3 (echt 30,6), gezogen Median
  9,8 / 10,2 d, MAE alle Schritte 0,57 d.
- **Zwischensonde Aktion-Arm, Variante Steigung, nach 10 Epochen** (~670 Schritte, 25 s je Epoche; 300 Fälle): Kopf an A_Cancelled
  **3,6 → 9,6 d** (echt 19,3), σ dort 21,7 → 15,6 d, Summe O_Sent → Storno 8,3 → 15,5 d (echt 30,7), gezogen Median 9,8 → 14,2 d,
  MAE alle Schritte 0,57 → **0,55** (besser, β-NLL wurde schlechter). Schneller als β-NLL (6,8 d nach 3 Epochen à 1,2 h), aber noch nicht am Ziel.
- **Aktion-Arm fertig (30 Epochen, ~2.000 Schritte, 13 min):** Kopf an A_Cancelled **20,1 d** (echt 19,3), MAE dort 17,7 → 7,1 (Ridge-Sonde
  additiv 7,9 / je Event 5,4), σ 21,7 → 6,9 d; Summe O_Sent → Storno 8,3 → **27,6 d** (echt 30,7; = Ridge je Event); gezogen seit O_Sent bis
  Storno Median 9,8 → **25,7 d**, Anteil 29–32 d 4 → 13 %; MAE alle Schritte 0,57 → **0,47 d**. Offen: Antwort nach O_Sent bei ≥ 2 Angeboten
  weiter zu kurz (6,0 statt 6,8 d), bei 1 Angebot zu lang (9,2 statt 7,0). Validierungsverlust fiel bis zuletzt (12,08 → 11,24).
- **Volle Sonde beider Arme, Variante Steigung (1.500 Testfälle, 505 echte A_Cancelled-Schritte; 23:25)**, vorher → nachher:
  Kopf an A_Cancelled 3,6 → **20,6 / 21,4 d** (Aktion / Referenz; echt 20,6), MAE dort 17,7 → 6,3 / 5,8 (Ridge je Event 5,4), σ 21,7 → 6,8 / 7,3 d;
  Summe O_Sent → Storno 8,3 → 27,6 / 28,2 d (echt 30,6); Fallzeit-Kopf an A_Cancelled seit O_Sent 28,8 / 27,7 d; gezogen seit O_Sent bis
  Storno Median 9,8 / 10,2 → **26,7 / 27,8 d** (echt 30,7), Anteil 29–32 d 4 → 13 % (echt 73 %: Lage stimmt, Streuung noch zu breit);
  Antwort O_Sent → Validierung 9,2 / 7,2 d bei 1 / ≥ 2 Angeboten (echt 7,0 / 6,9; vorher 8,3 / 6,2); MAE alle Schritte 0,57 → **0,42 d**
  (Ridge je Event 0,41). Eventkopf unverändert kalibriert (P(A_Cancelled) je Uhr-Bereich = echt). Ereignisfolgen identisch zum T-Learner.
- **Storno-Messung Variante Steigung** (storno_abstand.py, 300 Prefixe × 20 Ziehungen bis EOS, Aktion / Referenz, vorher T-Learner-Arme):
  Abstand vor A_Cancelled 10,3 / 10,8 → **20,3 / 21,9 d** (echt 19,1); seit letztem O_Sent Mittel 16,0 / 16,2 → **26,5 / 26,1** (echt 25,3),
  Median 11,3 / 11,7 → 27,6 / 26,9 (echt 30,7), P10 / P90 12,4 / 38,0 (echt 5,0 / 30,9), Anteil 29–32 d 3 → 14 % (echt 73 %);
  Restzeit bis Storno 17,9 → **28,2 / 27,5** (echt 27,6); **Restzeit gesamt 17,9 / 18,1 → 20,6 / 20,7 d (echt 20,4)**. Zum Vergleich (c):
  Abstand vor Storno 3,1 d, seit O_Sent Median 8,6, Restzeit gesamt 15,4 d – (c) hat dasselbe Zeitproblem stärker.

## 2026-11-18 20:25: β-NLL Epoche 2 stockt (6,2 → 6,5 d) – Ursache: der Mittelwert des Zeitkopfs sieht das Event praktisch nicht

- Sonde ep2 (300 Fälle): Kopf-Mittel an A_Cancelled 6,5 d (ep1 6,2; echt 19,3), σ dort 18,2 d, Summe O_Sent → Storno 11,8 d, gezogen Median 12,0 d,
  Anteil 29–32 d 5 %, MAE alle Schritte 0,60 d. → β = 0,5 bringt nach der ersten Epoche kaum noch etwas.
- **Gewichte des Zeitkopfs** (Versatz je Event = Embedding(Event)·W + b, Embedding 68 × 17, geteilt von allen vier Zeitausgaben):
  ZZU-TF1 Mittel-Versatz des Abstands für A_Cancelled **+0,0 d**, für alle geprüften Events ≤ 0,4 d (‖W_mean‖ 0,11), aber log-Varianz-Versatz
  A_Cancelled +1,64, O_Sent −4,13, resume −1,84 (‖W_var‖ 1,01). β ep2: A_Cancelled Mittel-Versatz +0,7 d, log-Varianz +1,32.
  → „Zeit je Event“ wirkt im trainierten Netz fast nur auf die Varianz; der Mittelwert ist praktisch Linear(h) ohne Event. Das Event trägt
  seine lange Wartezeit über die Varianz statt über den Mittelwert. β-NLL ändert das Verhältnis von Mittelwert- zu Varianzgradient innerhalb
  derselben Probe nicht (beide mal w), daher nur kleine Bewegung.
- Das erklärt die Sonde 16:50 vollständig: die additive Ridge mit freiem Versatz je Event trifft das Mittel (20,6 d), der Kopf nicht.
- Vorschlag (braucht OK, Vorschlag 2 von 16:10 in enger Form): eigene Parameter je Event für Mittel und Varianz (freier Versatz je Event
  getrennt je Ausgabe, optional Steigung je Event = Wechselwirkung), am schnellsten als Nachtraining nur des Zeitkopfs auf den fertigen
  T-Learner-Armen (Rest eingefroren, Ereignisfolgen bleiben), dann Online-Test. β-NLL-Lauf läuft bis dahin weiter (Ende ~1–3 Uhr; Schranke
  wird voraussichtlich halten).

## 2026-11-18 19:35: β-NLL Epoche 1 – der Kopf bewegt sich in die richtige Richtung, langsam; Restzeit-Hilfsziel fertig – kleiner Gewinn, Storno unverändert

**β-NLL 0,5, Epoche 1** (kleine Sonde, 300 Fälle; Ausgangswerte ZZU-TF1 aus der vollen Sonde): Kopf-Mittel an echten A_Cancelled-Schritten
**3,6 → 6,2 d** (echt 19,3 in dieser Stichprobe), MAE 17,6 → 15,0, σ des Kopfs dort 22,7 → 18,5 d; Summe O_Sent → Storno (Kopf, echte Events)
8,4 → 11,5 d; gezogen seit O_Sent bis A_Cancelled Median 10,8 → 12,2 d, Anteil 29–32 d 3 %; MAE über alle Schritte 0,57 → 0,61 d (leicht
schlechter). → Die Varianz gibt den Fehler an den Mittelwert ab, wie von β-NLL erwartet, aber nach einer Epoche erst ~15 % des Wegs. Hält
das Tempo, liegt das Kopf-Mittel nach Epoche 5 um 15 d (Schranke für den T-Learner ≥ 10 d). Bleibt es nach Epoche 2–3 unter ~9 d: β = 1
erwägen. Epochen dauern ~2 h (drei Trainings auf der GPU).

**ZZ-TF1 + Restzeit-Hilfsziel fertig** (5 Ep., LR 3e-5, Kopf nur als Hilfsziel, Bewertung weiter aus Suffixen; Register „ZZ-TF1 + Restzeit-Hilfsziel“),
gegen ZZ-TF1 final:
- AIPW-Vorzeichen 81 / 95 / 49 / **62 %** (74 / 96 / 49 / 51); gegen Simulator Konzept +1,61 (1,36; Wahrheit 2,79), nach V. +2,83 (2,29; 2,40),
  Nachlegen 1. Besuch −0,10 (+0,12; 2,11), später +0,63 (0,54; 0,42), **Leads +0,62 (−0,03; 1,32), 70 % richtig (52 %)**.
- Lead-Gedächtnis 0,47 (0,21; echt 2,83); nach Extra-Angebot zusätzlich versendet 0,85 (0,55; Simulator 1,07), Nachfassen 0,30 (0,49; 1,92).
- Storno ab O_Sent Median 11,8 d, Anteil 29–32 d 2,8 % – unverändert. Gültig 0,46 + 0,31 je 100.
- Suffixgüte gleich bis leicht besser: DLS 0,419 (0,411), Schritt 1 / 10 87,4 / 27,7 %, Restzeit-MAE 8,32 (8,50), Bias −0,42, Abdeckung 82 %.
- → Das Hilfsziel schärft etwas das Fernsignal bei Leads und die Nahpunkte, ändert aber nichts an Nachlegen und an der Storno-Zeit (der
  Zeitkopf bleibt das Problem, siehe Sonde 16:50). Nicht online getestet. Kandidat, mit β-NLL kombiniert zu werden.

## 2026-11-18 17:10: T-Learner auf der β-NLL-Basis angehängt (Nutzer: „weiter“; `data/bpic17_psp_t_learner_bnll.sh`, tmux psp_tl_bnll)

- Wartet auf „Alles fertig“ der β-NLL-Pipeline, dann Schranke `beta_nll_20261118/schranke.py` (vorher festgelegt: Kopf-Mittel an echten
  A_Cancelled-Schritten ≥ 10 d, MAE alle Schritte ≤ 0,70 d; am Ausgangsmodell geprüft → Halt bei 3,6 d). Nur wenn erfüllt: Arme wie beim
  T-Learner (Aktion 40 / Referenz 20 Ep., LR 3e-5, nur Wahlpunkt-Proben), aber warm vom β-Modell mit Uhren und β-NLL 0,5; Hülle
  `models/psp_model_durchlaufzeit_t_learner_bnll05.pkl`; Prüfreihe „T-Learner (β-NLL)“ (t_learner_20261117/staende.json → Register), Storno und
  Sonde beider Arme, online Aufbau F 12 Seeds Arm `tlbnll_fest300` (300 Ziehungen, first_only; in f_zwoelf_seeds/-auswerten und
  online_sammeln eingetragen), Auswertung. oom_score_adj 1000. Erwartetes Ende bei „weiter“: späterer Vormittag 19.11.

## 2026-11-18 16:50: Zeitkopf-Sonde gemessen – der Kopf lernt den Mittelwert langer Wartezeiten nicht (Varianz schluckt den Fehler); β-NLL gestartet

Sonde `zeitkopf_sonde_20261118/sonde.py` (1.500 Testfälle, Schnitt nach dem ersten O_Sent, echte Events mit Teacher Forcing 1, 37.423 Schritte,
505 echte A_Cancelled-Schritte; Vorhersage außerhalb der Stichprobe über 5 Fallgruppen; `sonde.csv`, `schritte_*.csv.gz`). Alle vier Modelle
(ZZ-TF1, ZZU-TF1, T-Learner Aktion / Referenz) fast gleich; Werte für ZZ-TF1:

| A_Cancelled-Schritt (echt 20,6 d) | Mittel | MAE | Korr. | Summe O_Sent → Storno, Median (echt 30,6) |
|---|---|---|---|---|
| Zeitkopf (trainiert) | **3,6 d** | 17,7 | 0,58 | **8,3 d** |
| Ridge additiv [h, One-Hot Event] (gleiche Form wie der Kopf) | 20,6 | 7,9 | 0,64 | 25,5 |
| Ridge je Event (Wechselwirkung) | 20,7 | 5,4 | 0,67 | 27,6 |
| Regel 30,7 − Uhr | 25,1 | 5,2 | 0,43 | 30,7 |

- **Hauptursache ist das Training des Kopfs, nicht seine additive Form:** schon eine additive lineare Auslese desselben h trifft den Mittelwert
  (20,6 statt 3,6 d). Der Kopf gibt an A_Cancelled σ ≈ 22 d aus (Median aller Schritte 0,08 d) – die gelernte Varianz schluckt den Fehler, der
  Mittelwert bleibt stehen (Gauß-NLL: Gradient ∝ 1/σ²). Passt zur β-NLL-Hypothese.
- **Wechselwirkung bringt zusätzlich etwas:** A_Cancelled MAE 7,9 → 5,4 d, Storno-Median 25,5 → 27,6 d; über alle Schritte MAE Kopf 0,57 /
  additiv 0,58 / je Event **0,41 d** (−29 %). → Zeitkopf mit Wechselwirkung (Vorschlag 2) bleibt nach β-NLL sinnvoll.
- **Uhren sind überflüssig:** h kodiert „Tage seit dem letzten O_Sent“ auch ohne Uhren (Ridge R² ZZ-TF1 0,76, ZZU-TF1 0,74). Erklärt „Uhren ohne Wirkung“.
- **Eventkopf ist in Ordnung:** P(A_Cancelled) je Uhr-Klasse trifft die echte Häufigkeit (0–5 d 0,024 vs. 0,025; 29–32 d 0,002 vs. 0,002;
  > 32 d 0,023 vs. 0,027). Wann storniert wird, stimmt; nur die Zeit daran nicht.
- **Antwortzeit O_Sent → A_Validating** (gegeben die echten Events): echt 8,4 d bei 1 wie bei ≥ 2 O_Sent; Kopf 8,1 / **6,2** (verkürzt bei mehreren
  Angeboten um 1,9 d), Sonde je Event 8,6 / 8,2 → gleicher Kopffehler, passt zu „Nachfassen nach Extra-Angebot −0,28 statt +1,92“ beim T-Learner.
- Gezogen (200 Prefixe × 20): Tage vom letzten O_Sent bis A_Cancelled Median aus der Fallzeit 11,9 d, aus der Abstandssumme (so bewertet die
  Policy bei time_from gaps) 10,8 d; Anteil 29–32 d 3–4 % (echt 73 %).
- Gestartet 16:33 (Nutzer: Sonde und Vorschlag 3): **β-NLL 0,5** = fertiges ZZU-TF1 warm, `--beta-nll 0.5` (neu: `Loss(beta_nll)` in `losses.py`,
  psp_model `beta_nll`, train_psp_real `--beta-nll`; β = 0 bitgleich geprüft), LR 1e-4, 5 Epochen, TF 1, sonst wie ZZU-TF1. Skript
  `data/bpic17_psp_beta_nll.sh`, tmux psp_bnll, Begleiter psp_bnll_begleiter (je Epoche Checkpoint + kleine Sonde 300 Fälle → `beta_nll_20261118/
  fortschritt.log`), danach Prüfreihe „β-NLL 0,5“, Storno-Messung, volle Sonde, Suffixgüte; im Register angemeldet. Drei Trainings teilen die GPU.
  Erfolg: Kopf-Mittel an A_Cancelled ≈ 20 d, Storno ab O_Sent nahe 30,7 d, Antwortzeit bei ≥ 2 O_Sent nicht kürzer, Gültigkeit und Suffixgüte gehalten.

## 2026-11-18 16:10: Code-Befund – „Zeit je Event“ ist nur ein additiver Versatz je Event (Deutung, noch nicht gemessen; gemessen 16:50: nur Nebenursache)

- `dropout_uncertainty_decoder.py` `numeric_prediction` (Z. 138–147): Mittel und log-Varianz der Zeit = `Linear(h)` + `Linear(Embedding(Event))`.
  Das gezogene Event verschiebt die Zeit nur um eine Konstante; wie die Zeit vom Zustand h (Zähler, Uhren, Option) abhängt, ist für alle
  Events gleich. (Auch `conditioned_prediction` ist Linear auf [h, Embedding] → additiv.)
- Folge: Wechselwirkungen wie „Abstand vor A_Cancelled = Frist − Tage seit O_Sent“ oder „Kundenantwort nach zwei Angeboten länger“ kann der
  Kopf nicht ausdrücken. Wird A_Cancelled bei kleiner Uhr gezogen, bekommt es h-typischen Abstand + festen Storno-Versatz. Passt zu: Abstand
  vor A_Cancelled bei allen TF1-Modellen 10–14 d, Storno ab O_Sent Median ~11 d, Uhren ohne Wirkung, T-Learner mit richtigen Ereignisfolgen
  nach Extra-Angebot, aber Restzeit −0,07 statt +1,55 und Nachfassen −0,28 statt +1,92.
- Verstärkend (Hypothese): Die Gauß-NLL mit gelernter Varianz gewichtet den Mittelwert-Gradienten mit 1/σ² → lange, verrauschte Wartezeiten
  (genau die entscheidungsrelevanten) werden im Mittel schlecht gelernt; die σ-Spirale bei ZZ (8 → 45 d) ist dieses bekannte Muster
  (Seitzer et al. 2022, β-NLL).
- Vorschlag: (1) Sonde auf eingefrorenem ZZU-TF1/T-Learner mit Teacher Forcing 1 (Kopf-µ vs. eventspezifische Sonde auf h für den Abstand vor
  A_Cancelled und Antwortzeit nach O_Sent); (2) Zeitkopf mit Wechselwirkung (FiLM oder kleines MLP auf [h, Embedding]) und nur den Kopf
  nachtrainieren; (3) β-NLL nur mit OK des Nutzers (ändert die Gewichtung, nicht das Prinzip).

## 2026-11-18 15:40: ZZ-TF0,5 eingeplant – **19:45 auf Wunsch des Nutzers angehalten** (vor Ende von Epoche 1, GPU für RCT und β-NLL; Neustart: tmux + `data/bpic17_psp_tf_boden05.sh`) (Wunsch des Nutzers; `tf_boden05_20261118/`, `data/bpic17_psp_tf_boden05.sh`, tmux psp_tf05)

- Fertiges ZZ-TF1 (--init-from) 6 Epochen nachtrainiert mit Teacher-Forcing-Boden 0,5 (Quote 1,0 / 0,67 / 0,5 × 4, frei laufende Schritte
  speisen argmax ein wie bisher), LR 1e-4, sonst wie ZZ-TF1. Startet nach dem Restzeit-Hilfsziel-Training, danach Prüfreihe, Storno, Suffixgüte.
- Rauchtests: mit 300 Fällen + Warmstart Größenfehler (kleineres Vokabular, nur Testeffekt; voller Lauf hat dasselbe Vokabular wie ZZ-TF1);
  ohne Warmstart läuft der frei laufende Zweig bei 0,5 mit dem aktuellen Code (Verlust 7,61 → 6,12).
- **Vorwissen (Eintrag 11-17 11:08, bei der Planung übersehen):** ZZ-Zwischenstände TF 0,73 … 0,20 und Piloten mit fester Untergrenze
  0 / 0,5 / 0,8 / 1,0 zeigen einen monotonen Zielkonflikt ohne günstigen Zwischenwert (Pilot 0,5: Konzept-Vorzeichen 71 %, ohne Ende 40 %
  wie bei 0); das Fernsignal kam bei ZZ erst bei TF 0. Neu an diesem Lauf ist nur: volles ZZ-Modell (Zähler + Zeit je Event) und bei
  festem Boden 0,5 ausgelernt (ZZ-Zwischenstände waren Durchgangsstationen, Piloten nur 3.000 Fälle). Erwartung daher gering.

## 2026-11-18 11:55: T-Learner mit 500 Ziehungen (12 Seeds) – Wahlen regeltreuer, Ergebnis nicht besser

- Gewinn gegen Bank +1,39 ± 0,44 (300 Ziehungen: +1,52 ± 0,43); gepaart 300 − 500 = +0,13 ± 0,28 (n. s.); Regel − T-Learner 500 = 1,24 ± 0,34;
  (c) 300 − T-Learner 500 = 0,58 ± 0,29 (z 2,0). Angebote je Fall 1,72.
- Regel-Option 76 → 81 % (Konzept 92 → 96, nach V. 90 → 94, Nachlegen 61 → 64, Leads 80 → 87 %).
- → Das Ziehungsrauschen ist nicht der Engpass: an Nachlegen bleibt der T-Learner auch mit 500 Ziehungen nahe am Münzwurf (64 %), weil
  seine geschätzte Wirkung dort zu klein ist (+0,28 statt +2,11 Tage, fehlende Wartezeit nach dem Extra-Angebot). Mehr Ziehungen schätzen
  einen verzerrten Mittelwert nur genauer. Schlussprüfung meldete geänderte Quelle (f_zwoelf_seeds.py, nur RCT-Einträge ergänzt) → gültig.

## 2026-11-18 11:25: Restzeit-Kopf als Hilfsziel – Test vorbereitet; RCT-Training CPU-gebremst

- Bisherige Evidenz (a) vs. (b) (= (a) + Restzeit-Kopf; log-normale Abstände, frei trainiert): AIPW 47/58/52/44 vs. 57/54/29/60 %, Rauschen
  8,1 vs. 7,8 d, online A −0,49 vs. −0,30, Suffixgüte (200 Prefixe) gleich; Gedächtnis/Simulator nie gemessen → nicht entscheidbar.
- Neuer Test (`data/bpic17_psp_restzeit_hilfsziel.sh`, Ordner `restzeit_hilfsziel_20261118/`, tmux psp_restzeit): ZZ-TF1 fertig laden, Restzeit-
  Kopf nur als Hilfsziel (Gewicht 1,0), 5 Epochen auf allen Prefixen, LR 3e-5; Bewertung weiter nur aus Suffixen; danach Prüfreihe, Storno,
  Suffixgüte. Schnelltest (300 Fälle) ok: Kopf vorhanden, value_source = suffix, Zähler an. Start wartet auf das Ende des 500er-Laufs.
- RCT-Basistraining: GPU nur ~8 % ausgelastet, CPU-Last 23–27 (12 Simulationsprozesse) → erste Epoche nach 1,5 h noch nicht fertig;
  wird nach dem 500er-Lauf schneller.

## 2026-11-18 10:55: ZZ-TF1-WP150 Ep. 90 (≈ 6 ZZ-TF1-Epochen) – unverändert gegenüber Ep. 45

- AIPW-Vorzeichen 85 / 95 / 47 / 29 %; gegen Simulator Konzept +1,45 (82 %), nach V. +2,56 (93 %), Nachlegen 1. Besuch +0,04 (48 %),
  später −0,25 (52 %), Leads −0,82 (32 %). Extra-Angebot: versendet +0,17 (Simulator 1,07), storniert +0,02 (1,25); Lead-Gedächtnis 0,22.
- → Von Ep. 45 auf 90 keine Bewegung; die restlichen 60 Epochen lassen keinen Gewinn erwarten (Lauf teilt die GPU mit dem RCT-Training).
- Auf Wunsch des Nutzers um 11:00 bei Epoche 92 abgebrochen (GPU frei für das RCT-Training); Prüfstände Ep. 15 / 45 / 90 bleiben.

## 2026-11-18 09:25: ZZ-TF1 + T-Learner auf Simulator-RCT-Daten gestartet (Wunsch des Nutzers; `rct_tlearner_20261118/`, `data/bpic17_psp_rct_tlearner.sh`)

- RCT-Daten (`rct_erzeugen.py`): korrigierter Simulator wie Aufbau F (Katalog d_oe_zustand_20261115, zufällige Zuteilung), 8 Läufe × 4.000 Fälle
  (Saat 1000 + r, IDs R<r>_), an allen 4 Wahlpunkten Option 50/50, an Nachlegen nur beim 1. Besuch (danach Bank, sonst endlose Schleifen).
- RCT-Daten fertig (09:24, 8 × ~2–3 min): 32.000 Fälle, 1.409.262 Events (44 je Fall, echter Log 38), Durchlaufzeit im Mittel 22,05 d (echt 21,90). Wahlen: Konzept annehmen 5.478 / bearbeiten 5.500; nach V. 13.824 / 13.635; Nachlegen (1. Besuch) weiteres Angebot 15.227 / senden 15.546, spätere Besuche Bank 23.661; Leads bearbeiten 10.346 / zurückziehen 10.224 → ausgeglichene Gruppen (echter Log z. B. Nachlegen 3.887 / 35.604, Leads 3.644 / 16.802). Preprocessing wie beim echten Log ohne Verluste durchlaufen.
- Pipeline unter gleichen Umständen wie auf dem echten Log: Basis ZZ-TF1 (15 Ep., LR 1e-4, TF 1, Zähler, Zeit je Event), T-Learner-Arme warm
  von dieser Basis (40 / 20 Ep., LR 3e-5, nur Wahlpunkt-Proben), Hülle, Prüfreihe (Testprefixe aus dem echten Log), Storno-Messung, online
  12 Seeds (Basis 100, T-Learner 300 Ziehungen, first_only). Neue Trainingsoptionen `--log-pickle`, `--test-cases-from`.
- Einordnung: Training auf Daten der Bewertungsumgebung (Zirkelschluss) → nur getrennt berichten, als Obergrenze „ohne Verzerrung durch
  die Wahl im Log“. Erwartete Dauer: Basis ~12–15 h (GPU geteilt mit WP150 bis ~14:30), dann ~6 h für Arme, Prüfungen, Online.

## 2026-11-18 09:40: Suffixgüte der T-Learner-Modelle (1.000 Testprefixe, 100 Ziehungen; `t_learner_20261117/suffixguete_*`)

- Aktion: Schritt 1 85,3 %, Schritt 10 26,9 %, DLS 0,403, Länge-MAE 11,6, Restzeit-MAE 8,32 d, Bias −0,31, Abdeckung 78 %.
  Referenz: 85,3 % / 25,9 % / 0,403 / 11,1 / 8,35 d / −0,60 / 80 %. (ZZ-TF1 fertig: 87,5 % / 28,7 % / 0,411 / 11,4 / 8,50 d / +0,35 / 80 %.)
- → Das kurze Feintraining auf Wahlpunkt-Proben kostet kaum allgemeine Suffixgüte (anders als WP von Grund auf: Schritt 1 nur 40 %).
  Der T-Learner hat damit gültige Abläufe, Suffixgüte auf ZZ-TF1-Niveau und ein Entscheidungssignal.

## 2026-11-18 09:25: ZZ-TF1 hat bei Epoche 12–15 ausgelernt (`verlust_diagnose_20261117/verlust_je_ausgabe_lernkurve.csv`)

- Testverlust (Teacher Forcing 1, 300 Testprefixe, nächste 10 Events), Ep. 3 / 6 / 9 / 12 / 15: Kreuzentropie 0,397 / 0,355 / 0,344 / 0,336 / 0,341,
  Treffer 86,4 / 87,6 / 87,9 / 88,2 / 88,2 %, Abstand-MAE 0,532 / 0,527 / 0,522 / 0,522 / 0,523 d, Fallzeit attenuiert −2,312 → −2,326 (12 → 15).
- → Plateau: von Ep. 12 auf 15 keine Verbesserung der Ereignisse, Zeiten minimal. Suffixgüte ebenfalls flach (DLS 0,40 / 0,41 / 0,41),
  Fernpunkte ohne Trend, Storno-Zeitpunkt über alle Epochen gleich. Mehr Epochen mit LR 1e-4 lohnen nicht; höchstens eine kurze Phase
  mit gesenkter Lernrate (LR blieb konstant, Plateau-Scheduler griff nie) – erwarteter Gewinn klein, danach müssten die T-Learner-Arme neu.

## 2026-11-18 09:10: Ist der T-Learner austrainiert? (`t_learner_20261117/arm_verlust.py/.csv`)

- Trainingslogs nicht aussagekräftig: protokollierter Trainingsverlust steigt (GradNorm-Gewichtung, wie bei ZZ-TF1), Validierung im freien
  Lauf (für TF1 irreführend; Referenz 14,84 → 15,21), keine Zwischen-Checkpoints (kein Begleiter).
- Direkt gemessen (Teacher Forcing 1, 400 Testprefixe je Gruppe am Options-Event, nächste 10 echte Events), Basis ZZ-TF1 → Arm:
  Aktion Kreuzentropie 0,232 → 0,213, Treffer 92,7 → 93,3 %, Abstand-MAE 0,127 → 0,125 d; Referenz 0,331 → 0,313, Treffer 89,2 → 89,5 %,
  1. Schritt 81,7 → 84,0 % (Nachlegen 91 → 95 %, nach V. 69 → 72 %), Abstand-MAE 0,483 → 0,480 d.
- → Das Feintraining hat auf zurückgehaltenen Fällen leicht verbessert, kein Überanpassen sichtbar; der Spielraum in der Likelihood ist
  klein. Ob mehr Epochen die Entscheidungen verbessern, ist ohne Lernkurve offen; die Hauptschwäche (Wartezeiten/Storno-Frist) hing bei
  allen TF1-Modellen nicht an der Trainingsdauer.

## 2026-11-18 08:45: Bilanz „nur Wahlpunkte“ (WP, WP150) – allein kein Vorteil, als Feintraining im T-Learner nützlich

| | ZZ-TF1 Ep. 3 | ZZ-TF1 fertig | WP150 Ep. 15 | WP150 Ep. 45 | T-Learner |
|---|---|---|---|---|---|
| AIPW-Vorzeichen K / nV / N / L | 82/96/50/29 % | 74/96/49/50 % | 80/93/56/34 % | 86/95/46/32 % | 70/85/56/68 % |
| richtig gegen Simulator N1 / Leads | 48 / 27 % | 52 / 52 % | 53 / 40 % | 47 / 27 % | 68 / 72 % |
| Rauschen / ρ | 1,79 / 0,25 | 1,85 / 0,16 | 1,36 / 0,43 | 1,53 / 0,31 | 1,76 / 0,12 |
| Suffix Schritt 1 / DLS (zufällige Testprefixe) | 83 % / 0,36 | 88 % / 0,41 | 40 % / 0,24 | 40 % / 0,26 | – |
| ungültig je 100 (zwischen + innerhalb) | 1,2 + 0,8 | 0,7 + 0,5 | 8,3 + 5,9 | 3,1 + 2,5 | 0,6 + 0,4 |

- Vom Grund auf nur auf Wahlpunkten: Fernpunkte nicht besser (Leads weiter falsch), Nahpunkte etwa wie ZZ-TF1, etwas weniger Rauschen (höhere
  Kopplung), aber deutlich schlechtere allgemeine Suffixgüte (Schritt 1 40 % statt 88 %) und mehr ungültige Übergänge.
- Nützlich nur als Feintraining auf einem voll trainierten Modell und getrennt nach Option (T-Learner): Gültigkeit bleibt (0,6 + 0,4),
  Fernpunkte drehen sich in die richtige Richtung. Der Hebel ist die Trennung nach Option, nicht die Beschränkung auf Wahlpunkte.

## 2026-11-18 08:35: T-Learner mit 500 Ziehungen auf 12 Seeds gestartet (tmux psp_tl500, Arm tl_fest500, 12 Prozesse)

- Grund: die Optionen des T-Learners sind kaum gekoppelt (ρ 0,10–0,16 → Rauschen 1,7–1,8 d je Entscheidung bei 100 Ziehungen); mit 500
  statt 300 Ziehungen sinkt es um √(300/500) ≈ 0,77 (bei 300 ≈ 1,0 d, bei 500 ≈ 0,8 d). Vergleich gepaart mit tl_fest300, (c) 300, Regel.

## 2026-11-18 08:30: Nachtergebnisse – T-Learner löst das S-Learner-Problem der TF1-Modelle; WP150 Ep. 45 und ZZU-TF1 fertig ohne Fortschritt

**T-Learner (ZZ-TF1)** (Aktion 40 Ep. auf 17.010 Proben, Referenz 20 Ep., warm vom ZZ-TF1; Prüfreihe `t_learner_20261117/`, online `f_zwoelf_seeds/tl_fest300_*`):
- Offline: AIPW-Vorzeichen 70 / 85 / 56 / **68 %**, Diff +1,16 / +2,20 / −0,28 / **−1,02** (AIPW +5,4 / +2,9 / −1,5 / −2,2) – erstmals bei einem
  TF1-Modell richtiges Vorzeichen an Nachlegen und Leads im Mittel. Rauschen 1,7–1,8, ρ 0,10–0,16.
- Gegen Simulator: Konzept +1,47 (Wahrheit 2,79, 75 % richtig), nach V. +2,47 (2,40, 93 %), **Nachlegen 1. Besuch +0,28 (2,11, 68 %)**,
  später +0,77 (0,42, 53 %), **Leads +0,80 (1,32, 72 %)**.
- Extra-Angebot: zusätzlich versendet **+0,94 (Simulator 1,07)**, storniert **+1,07 (1,25)** – die Ereignisfolgen stimmen jetzt; die Restzeit
  aber nicht (−0,07 statt +1,55; Nachfassen bis Validierung −0,28 statt +1,92) → die fehlende Wartezeit (Storno-Frist) bleibt.
- Storno-Zeitpunkt beider Arme: Median 11,3 / 11,7 d, 3 % im Fenster 29–32 d – unverändert.
- **Online, 12 Seeds × 200, 300 Ziehungen + first_only: +1,52 ± 0,43** (Regel-Option 76 %: 92 / 90 / 61 / 80 %; 1,76 Angebote/Fall).
  Gepaart: T-Learner − ZZ-TF1 = **+1,59 ± 0,24 (z 6,7)**; Regel − T-Learner = 1,11 ± 0,25; (c) 300 − T-Learner = 0,45 ± 0,29 (n. s.);
  ≈ (c) 100 (+1,57).
- → Mit gültigen Abläufen (TF1-Basis) erreicht der T-Learner online praktisch das Niveau von (c); der S-Learner auf derselben Basis brachte nichts.

**ZZ-TF1-WP150 Ep. 45** (≈ 3 ZZ-TF1-Epochen): AIPW 85 / 95 / 47 / 32 %; gegen Simulator Konzept +1,52 (87 %), nach V. +2,63 (92 %), Nachlegen
1. Besuch +0,02 (47 %), später −0,31 (55 %), Leads −0,87 (27 %) → Fernpunkte weiter falsch; nur Wahlpunkt-Training hilft nicht (bisher).

**ZZU-TF1 Ep. 12 / fertig** (Uhren): AIPW 78 / 93 / 50 / 58 bzw. 77 / 93 / 45 / 54 %; fertig gegen Simulator Konzept +2,06 (87 %), nach V. +2,06
(83 %), Nachlegen −0,11 (43 %) / später −1,19 (32 %), Leads +0,41 (57 %); Storno Median 11,5 d, 3,2 % im Fenster → Uhren ohne Wirkung.

## 2026-11-18 01:10: ZZ-TF1-WP150 Ep. 15 (≈ 1 ZZ-TF1-Epoche an Schritten) – Nahpunkte ja, Fernpunkte weiter nein

- AIPW-Vorzeichen 81 / 93 / 56 / 34 %, Diff +1,32 / +2,32 / −0,06 / +0,31 d; Rauschen 0,9–1,6 d, ρ 0,26–0,78 (geringer als ZZ-TF1).
- Gegen Simulator: Konzept +1,12 (Wahrheit 2,79, 70 % richtig), nach V. +1,81 (2,40, 90 %), Nachlegen 1. Besuch +0,01 (2,11, 53 %),
  später −1,76 (0,42, 27 %), Leads −0,24 (1,32, 40 %).
- Extra-Angebot ändert praktisch nichts (versendet +0,01 statt 1,07, storniert +0,02 statt 1,25); Lead-Gedächtnis 0,15 (echt 2,83).
- → Bisher dasselbe Bild wie bei ZZ-TF1: das Training nur auf Wahlpunkten macht die Option an den Fernpunkten nicht wirksamer.
  Nächste Prüfung Ep. 45 (~5 Uhr).

## 2026-11-17 23:40: Ideenliste (Stand, auf Wunsch des Nutzers festgehalten)

Neu (Nutzer): **PSP als Suffix-Generator + Baum als Outcome-Modell („Variante 2“)** – an jeder historischen Entscheidung im echten Log zieht
das PSP Suffixe für beide Optionen; Kennzahlen je Option (mittlere Restzeit, Quantile, Anteil Storno/Annahme, Angebote, Zeit bis zum
nächsten Event); ein Baum (Gradient Boosting) lernt Prefix-Merkmale + Kennzahlen der gewählten Option → echte Durchlaufzeit; Entscheidung
= Vergleich der Vorhersagen mit den Kennzahlen von Option A bzw. B. Korrigiert systematische Suffix-Fehler (z. B. zu frühes Storno);
Effekt nur, wo die Ziehungen der Optionen sich unterscheiden (passt zum T-Learner); optional doppelt robuster Score statt roher
Durchlaufzeit (Policy Tree). NICHT mit Simulator-Outcomes trainieren (Zirkelschluss: Training = Bewertungsumgebung).
Entscheidung käme aus dem Baum (Abweichung von „direkt aus Suffixen“, vom Nutzer selbst vorgeschlagen). Aufwand ~½ Tag.

Neu (Nutzer, 23:45): **bestes Modell zusätzlich auf RCT-Daten des Simulators trainieren** (Optionen an den 4 Punkten zufällig 50/50 → keine Verzerrung durch die Wahl, ausgeglichene Gruppen, z. B. weiteres Angebot 50 % statt ~10 %). Vorhandene RCT-Daten (rct_bpic17_channel_delta50_*) stammen vom alten Simulator (Ende Okt.) mit anderen Punkten → neue RCT-Erzeugung mit dem korrigierten Simulator nötig. Achtung Zirkelschluss: Training auf Daten der Bewertungsumgebung → online optimistisch; nur als Obergrenze bzw. getrennt berichtet. Varianten: nur RCT oder echter Log + RCT (Vortraining echt, Feintraining RCT).

Weitere offene Ideen: X-Learner bzw. DR-Learner mit PSP als Gegenwelt-Generator (Entscheidung aus zweitem Modell → OK des Nutzers);
Decision-aware decoding (Paper, catboost-Installation → OK); Zeitregel für Storno beim Ziehen (Invariante → OK); Zufallszahlen je
Event-Vorkommen koppeln; eigener Zuteilungsstrom je Fall im Simulator; Abweichungen (c) 300 ↔ Regel analysieren; X-Learner/Causal Forest auf
12 Seeds; Arbeitskosten Seed 2; Simulator-Wahrheit mit aktuellem Stand neu messen; mehr Ziehungen (500–1000) für (c).

## 2026-11-17 23:25: T-Learner-PSP gebaut und gestartet (`policies/ev_policy/t_learner_policy.py`, `data/bpic17_psp_t_learner.sh`)

- Anlass: die PSP-Policy ist ein S-Learner (Option = letztes Prefix-Event); die TF1-Modelle ignorieren die Option an Nachlegen/Leads.
- Zwei PSPs, warm vom fertigen ZZ-TF1, nachtrainiert nur auf den Wahlpunkt-Proben ihrer Gruppe (Aktion 40 Ep., Referenz 20 Ep., LR 3e-5;
  Training und Validierung gefiltert). Gruppengrößen im echten Log (Aktion / Referenz): Konzept 9.231 / 15.065, nach V. 9.457 / 22.347,
  Nachlegen 3.887 / 35.604, Leads 3.644 / 16.802. Hülle `TLearnerPSP` mit PSPModel-Schnittstelle; Prüfreihe `t_learner_20261117/`,
  danach online Aufbau F, 12 Seeds, 300 Ziehungen + first_only (Arm tl_fest300). Neue Trainingsoptionen: only_options (--arm), init_from (--init-from).

## 2026-11-17 23:00: ZZU-TF1 Ep. 9 – die Uhren lernen die Storno-Frist nicht; ZZ-TF1-WP Ep. 10; Neustart als ZZ-TF1-WP150

**ZZU-TF1 Ep. 9** (`zaehler_uhren_tf1_20261117/pruefung_ep9.md`): AIPW-Vorzeichen 77 / 93 / 49 / 41 %. Gegen Simulator: Konzept +1,24
(75 % richtig), nach V. +2,04 (87 %), Nachlegen 1. Besuch +0,01 (48 %), später −1,64 (28 %), Leads −0,12 (50 %). Extra-Angebot: versendet
+0,32 (Simulator 1,07), storniert +0,78 (1,25). **Storno ab letztem O_Sent: Median 11,3 d (echt 30,7), Anteil 29–32 d 3,3 % (echt 73 %)** –
wie Ep. 3 / 6 und wie ohne Uhren. → Nach 9 Epochen kein Effekt der Uhren; die 30-Tage-Frist ist mit normalverteilten Abständen offenbar
nicht erreichbar. Verbleibende Option: gelernte Zeitregel beim Ziehen (berührt die Invariante → nur mit Zustimmung des Nutzers).

**ZZ-TF1-WP Ep. 10** (30-Epochen-Lauf, nur Wahlpunkt-Proben): AIPW-Vorzeichen 74 / 80 / 47 / 43 % (Ep. 5: 50 / 59 / 36 / 63) – an den Nahpunkten
kommt das Signal. Gegen Simulator: Konzept +0,98 (70 %), nach V. +1,18 (83 %), Nachlegen 1. Besuch −0,08 (47 %), später −3,95 (10 %), Leads −0,17
(45 %). Kopplung ρ 0,34–0,80, Rauschen 0,8–1,4 d (kleiner als bei allen anderen TF1-Modellen). Extra-Angebot: versendet −0,22. Storno:
Median 10,8 d, 3 % im Fenster.
- Lauf auf Wunsch des Nutzers bei Ep. 18 abgebrochen (untertrainiert: 30 WP-Epochen ≈ 2 ZZ-TF1-Epochen an Schritten) und als **ZZ-TF1-WP150**
  neu gestartet (22:55): 150 Epochen, Training und Validierung nur am Options-Event (neue Option `only_points_validation` /
  `--only-points-validation`, Schnelltest 259 von 2.544 Validierungsproben), Begleiter `nur_wahlpunkte150_20261117/` mit Prüfreihe nach
  Ep. 15 / 45 / 90 / Ende, tmux psp_wp150 / psp_wp150_begleiter / psp_wp150_sg.

## 2026-11-17 21:15: ZZ-TF1-WP Ep. 5 (nur Wahlpunkt-Proben) – noch kein Optionssignal; Epochen nicht vergleichbar

- Training: 75.381 von 782.630 Proben (nur Options-Events), ~8–10 min je Epoche (Validierung weiter auf allen ~180.000 Prefixen).
- Optionssignal Ep. 5: Diff 0,01 / 0,20 / 0,36 / −0,27 Tage, AIPW-Vorzeichen 50 / 59 / 36 / 63 %, Kopplung ρ 0,66–0,85 (Rauschen nur
  0,76–1,12 d) – die Optionen werden fast gleich gezogen, die Option ändert den Verlauf kaum („Events mehr“ ≈ 0). Gegen Simulator:
  Konzept +0,19 (2,79), nach V. +0,46 (2,40), Nachlegen −0,49 / später −3,58 (8 % richtig), Leads +0,10 (1,32).
- Wichtig für den Vergleich: eine WP-Epoche hat ~75.000 Proben, eine ZZ-TF1-Epoche ~1,08 Mio. → WP Ep. 5 ≈ 0,35 ZZ-TF1-Epochen an
  Gradientenschritten; WP Ep. 30 ≈ 2,1 ZZ-TF1-Epochen. ZZ-TF1 zeigte das Konzept-Signal ab Ep. 3 (≈ 43 WP-Epochen). Der jetzige Lauf
  ist also vermutlich zu kurz; fair wäre ein Vergleich bei gleich vielen Schritten.

## 2026-11-17 21:00: ZZ-TF1 online auf 12 Seeds – kein Gewinn gegenüber der Bank (Teil 2, `f_zwoelf_auswertung.md`)

| Arm (12 Seeds × 200, first_only) | Gewinn gegen Bank | Regel-Option (Konzept / nach V. / Nachlegen / Leads) | Angebote/Fall |
|---|---|---|---|
| Regel | +2,63 ± 0,37 | 100 % | 1,26 |
| (c) 300 fest | +1,97 ± 0,51 | 94 % (99 / 95 / 91 / 94) | 1,39 |
| (c) 100 fest | +1,57 ± 0,43 | 83 % (90 / 87 / 78 / 83) | 1,56 |
| **ZZ-TF1 100 fest** | **−0,08 ± 0,48** | **62 % (75 / 88 / 48 / 53)** | **1,92** |

- Gepaart: (c) 100 − ZZ-TF1 = **+1,65 ± 0,37 (z 4,4)**, Regel − ZZ-TF1 = 2,71 ± 0,35. ZZ-TF1 entscheidet an Nachlegen und Leads praktisch per
  Münzwurf (48 / 53 %) und legt deutlich öfter nach (1,92 Angebote/Fall) → genau wie offline vorhergesagt (Fernpunkte ≈ 50 %).
- **Kernbefund:** gültige Abläufe und beste Suffix-/Zeitgüte (ZZ-TF1: DLS 0,41, 0,6 + 0,4 ungültig je 100) bringen online nichts, wenn die
  Option die späteren Verläufe nicht beeinflusst. (c) mit vielen ungültigen Übergängen entscheidet besser, weil sein Decoder die Option
  direkt in die Verteilung je Position trägt (Kopplung ρ 0,64). Suffixgüte ist kein Maß für Entscheidungsgüte.
- Bestes PSP online bleibt (c) + first_only (+ 300 Ziehungen); Rückstand zur Regel 0,66 ± 0,32.

## 2026-11-17 20:15: ZZ-TF1 fertig (Ep. 15) – der Leads-Fortschritt von Ep. 12 hält nicht; keine Verlängerung auf 20 Epochen

- AIPW-Vorzeichen 74 / 96 / 49 / 50 % (Ep. 12: 77 / 97 / 50 / 60). Gegen Simulator: Konzept +1,36 (Wahrheit 2,79, 80 % richtig),
  nach V. +2,29 (2,40, 77 %), Nachlegen 1. Besuch +0,12 (2,11, 52 %), später +0,54 (0,42, 68 %), Leads −0,03 (1,32, 52 %).
  Ep. 12 → 15: Leads +0,32 → −0,03, Nachlegen später +1,44 → +0,54 (je SE ~0,25–0,38) → der Sprung bei Ep. 12 war wohl Messrauschen
  (200 Entscheidungen bzw. 60 Zustände), kein stetiger Trend.
- Gedächtnis: Lead 0,21 (echt 2,83), Nachfassen nach Extra-Angebot 0,49 (Simulator 1,92). Rauschen 1,8–1,9, ρ 0,14–0,21.
- Storno-Zeitpunkt: ab letztem O_Sent Median 12,3 d (echt 30,7), Anteil 29–32 d 3,4 % (echt 73 %) – unverändert.
- Entscheidung nach dem Kriterium von 17:45: Fernpunkte legen von Ep. 12 auf 15 nicht zu → ZZ-TF1 nicht auf 20 Epochen fortsetzen.
- Online-Test ZZ-TF1 auf 12 Seeds läuft (Teil 2), Prüfreihe nach Suffixgüte folgt (psp_zztf1_sg).

## 2026-11-17 19:45: Aufbau F auf 12 Seeds × 200 Fälle (Teil 1 fertig; `f_zwoelf_auswertung.md`, Aufbau „L“ in online.csv)

| Arm | Gewinn gegen Bank (± SE, 12 Seeds) | Regel-Option | Angebote/Fall |
|---|---|---|---|
| feste Regel | **+2,63 ± 0,37** | 100 % | 1,26 |
| (c) 300 fest + first_only | +1,97 ± 0,51 | 94 % | 1,39 |
| (c) 100 fest + first_only | +1,57 ± 0,43 | 83 % | 1,56 |
| Bank | 0 (21,25 d) | – | 1,37 |

- Gepaart je Seed: **Regel − (c) 100 = 1,06 ± 0,26 (z 4,1)**, **Regel − (c) 300 = 0,66 ± 0,32 (z 2,1)**, (c) 300 − (c) 100 = +0,40 ± 0,41 (z 1,0).
- → (c) erreicht die Regel nicht; mit 300 Ziehungen schrumpft der Rückstand auf ~0,7 Tage (knapp signifikant). Der Vorteil von 300 gegenüber
  100 Ziehungen zeigt in die erwartete Richtung (Wahlen 83 → 94 % regeltreu), ist aber auch mit 12 Seeds nicht gesichert (SD je Seed ~1,4 d,
  größer als aus 3 Seeds geschätzt). Restrückstand passt zu den verbleibenden 6 % Wahlen gegen die Regel (u. a. Nachlegen 91 %).
- Gewinn je Seed (Regel / c100 / c300): sehr verschieden, z. B. Seed 8 −0,25 / −0,39 / −2,04, Seed 6 2,72 / 0,91 / 4,23.
- Teil 2 (ZZ-TF1, 12 Seeds) startet nach dem fertigen ZZ-TF1.

## 2026-11-17 18:40: ZZU-TF1 Ep. 6 (Uhren) – weiterhin kein Vorteil, Storno-Frist nicht getroffen

- Optionssignal (`zaehler_uhren_tf1_20261117/pruefung_ep6.md`): AIPW-Vorzeichen 79 / 97 / 47 / 29 % (ZZ-TF1 Ep. 6 ohne Uhren 88 / 95 / 47 / 32).
- Gegen Simulator: Konzept +1,36 (Wahrheit 2,79, 82 % richtig), nach V. +2,71 (2,40, 95 %), Nachlegen 1. Besuch −0,15 (2,11, 47 %),
  später −1,66 (0,42, 27 %), Leads −0,86 (1,32, 35 %) – Fernpunkte falsche Richtung. Extra-Angebot: versendet +0,28 (Simulator 1,07),
  storniert +0,53 (1,25); Lead-Gedächtnis 0,59 (echt 2,83). Rauschen 1,6–1,8, ρ 0,14–0,30.
- Storno-Zeitpunkt (`storno_abstand.py`, gleiche 300 Prefixe, Saat 0): ab letztem O_Sent Median 11,7 d (echt 30,7), Anteil 29–32 d 3,7 %
  (echt 73 %), Abstand vor A_Cancelled 10,2 d (19,1) – praktisch wie Ep. 3 (10,9 d / 3,4 %) und wie ZZ-TF1 Ep. 12 (12,1 / 3,2 %).
  → Die Uhren lernen die Frist bis Ep. 6 nicht. Nächste Messung Ep. 9 (~22 Uhr); bleibt es so, ist die Frist mit normalverteilten
  Abständen offenbar nicht erreichbar (Zeitregel beim Ziehen nur mit Zustimmung des Nutzers).

## 2026-11-17 18:25: Aufbau F auf 12 Seeds (läuft) – `modellvergleich_20261116/f_zwoelf_seeds.py`, Auswertung `f_zwoelf_auswerten.py`

- Teil 1 (tmux psp_f12, ab 18:22, 6 Prozesse): Seeds 3–11 für Bank, Regel, (c) 100 fest + first_only, (c) 300 fest + first_only. Bankprüfung
  Seed 0 reproduziert. Seeds 0–2 werden aus den bisherigen Läufen übernommen (gleicher Aufbau).
- Teil 2 (tmux psp_f12_zz, wartet auf das fertige ZZ-TF1 und das Ende von Teil 1; 4 Prozesse): ZZ-TF1 100 fest + first_only, Seeds 0–11.
- Fragen: (1) erreicht (c) die Regel (Ziel SE ≈ 0,2)? (2) bringen 300 Ziehungen online etwas? (3) ZZ-TF1 (gültige Abläufe) gegen (c)?

## 2026-11-17 18:35: Warum gepaarte Online-Vergleiche in F um ~1 Tag je Seed schwanken (Simulator-Zufallsströme)

- Zufall im Simulator: je Fall ein eigener Strom für nächstes Event und Zeiten (`np.random.default_rng([seed, Fallnummer])`), Ankünfte aus
  einem eigenen Strom – beides von Entscheidungen unberührt. Die zufällige Mitarbeiterzuteilung (Aufbau F: `zuteilung: random`) zieht
  dagegen aus Pythons globalem `random` (`resources/selection_strategies.py`, `random.choice`) – ein Strom für alle Fälle.
- Gleiche Wahlen → identisches Ergebnis: Causal Forest vs. Regel (in jedem Fall dieselben Wahlen) in allen 600 Fällen Differenz 0,0.
- (c) 300 + first_only vs. Regel, Fall für Fall: in 365 Fällen mit genau denselben Wahlen unterscheidet sich die Durchlaufzeit trotzdem
  in 94 % der Fälle (Mittel +0,22 d, SD 10,3 d je Fall); in 235 Fällen mit abweichender Wahl Mittel +1,79 d, SD 20,4 d. Sobald ein Fall
  anders läuft, fragt er zu anderen Zeiten Mitarbeiter an, der globale Zuteilungsstrom verschiebt sich, alle folgenden Fälle bekommen
  andere Mitarbeiter/Wartezeiten → die Paarung geht verloren.
- Folge: Rückstand (c) − Regel je Seed 1,38 / 1,07 / 0,05 (SD ≈ 0,7) → mit 3 Seeds SE ≈ 0,4; für SE ≈ 0,2 (Unterschiede ≥ ~0,5 d
  trennbar) etwa 10–12 Seeds. Alternative: Zuteilung aus einem Strom je Fall (Simulator-Änderung; alle Bank-/Regel-Referenzen in F
  müssten neu gerechnet werden).

## 2026-11-17 18:20: (c) first_only mit 300 statt 100 Ziehungen in Aufbau F (`c_first_only_300_im_korrigierten_simulator.py`, Plan 1a)

- Gewinn gegen Bank +0,68 / +0,89 / +3,77 → **+1,78 ± 1,00** (100 Ziehungen: +1,32 / +0,16 / +3,71 → +1,73 ± 1,04); gepaart 300 − 100:
  −0,64 / +0,73 / +0,06 → **+0,05 ± 0,40** → kein messbarer Gewinn. Rückstand auf die Regel 0,83 ± 0,40 (100: 0,89 ± 0,49).
- Die Wahlen werden aber deutlich regeltreuer: Anteil Regel-Option 82 → 94 % (Nachlegen 76 → 91, Konzept 90 → 98, nach V. 83 → 93,
  Leads 83 → 95 %). Dass das Ergebnis trotzdem kaum steigt, passt zum Rauschen des Aufbaus: sobald eine Wahl abweicht, laufen die
  Zufallsströme des Simulators auseinander, die gepaarten Unterschiede je Seed schwanken um ~1 Tag. 3 × 200 Fälle reichen nicht, um
  Unterschiede < ~1 Tag zwischen (c) und Regel zu trennen.
- Angebote je Fall 1,40 (Bank 1,31, Regel 1,27). Auffällig erneut Seed 2: Arbeitskosten 130 € (Bank 54 €), wie „mit Rückfall“ Seed 2 (121 €) –
  nicht untersucht, betrifft nur Kosten, nicht die Durchlaufzeit.
- Schlussprüfung des Skripts meldete geänderte Quellen (psp_model.py um 17:56 um only_points erweitert); Jobs hatten den Code um 17:26
  geladen, Änderung betrifft nur das Training → Ergebnisse gültig (HINWEIS.txt im Ergebnisordner).

## 2026-11-17 18:05: Neu – Training nur auf Wahlpunkt-Proben (ZZ-TF1-WP), vorgemerkt

- Bisher: alle Modelle auf allen Prefixen, Wahlpunkt-Proben 3-fach (75.381 von 933.392 Proben ≈ 8 %, ~20 % des Gewichts). Nie nur Wahlpunkte.
- Neue Option `only_points` (psp_model) / `--only-points` (train_psp_real.py), Standard aus; Schnelltest 300 Fälle: 1.065 von 11.744 Proben.
- Lauf ZZ-TF1-WP: Einstellungen wie ZZ-TF1 + nur Wahlpunkt-Proben, 30 Epochen; startet automatisch, sobald ZZ-TF1 fertig ist (tmux psp_wp);
  Prüfreihe nach Ep. 5 / 10 / 20 / Ende (`nur_wahlpunkte_20261117/begleiter.py`), Suffixgüte je Stand. Vergleich mit ZZ-TF1 bei gleicher Epoche.
- Erwartung: Fernpunkte vielleicht besser (Option endet jedes Beispiel, Training genau auf dem Abgefragten); allgemeine Suffixgüte auf
  zufälligen Prefixen eher schlechter (weniger Startzustände); Storno-Frist und Kopplung dürften unverändert bleiben.

## 2026-11-17 17:35: Gumbel-Kopplung auf ZZ-TF1 Ep. 12 hilft nicht (`beschraenkt_20261117/rauschen_zztf1_12_gumbel`, Plan Punkt 1b)

- Kopie `modelle/zztf1_12_gumbel.pkl` (nur Gumbel-Kopplung der Eventwahl, keine Masken, gleiche Verteilung). psp_rauschen, 200 Entscheidungen
  je Punkt, 100 Ziehungen: Korrelation der Optionen 0,11 / 0,15 / 0,12 / 0,22 (ohne Gumbel 0,14 / 0,13 / 0,11 / 0,20), gepaarte SE
  1,80 / 1,86 / 1,75 / 1,81 (ohne 1,80 / 1,87 / 1,78 / 1,79), AIPW-Vorzeichen 74 / 93 / 45 / 59 % (ohne 77 / 97 / 50 / 60). → keine Wirkung.
- Wie bei (c) (Schnelltest 16.11.: ρ 0,62 → 0,52). Deutung (nicht bewiesen): die gemeinsamen Zufallszahlen (Dropout-Masken, Rauschen) sind je
  Schritt-Index gekoppelt; sobald sich die Verläufe beider Optionen um ein Event verschieben (z. B. Extra-Angebot), passt das Rauschen nicht
  mehr zusammen. Ein TF1-Netz nutzt seine Vorgeschichte und läuft deshalb schnell auseinander; (c) ignoriert sie weitgehend (ρ 0,64).
  Mögliche Alternative: Rauschen je Token-Vorkommen statt je Schritt (z. B. Abstand des k-ten O_Sent in beiden Optionen mit derselben Zahl).
- Restliche Prüfreihe (punkte_alle usw.) läuft weiter, Ergebnis erscheint im Register als „ZZ-TF1 ep12 Gumbel“.

## 2026-11-17 18:00: Aktualisierter Plan (nach first_only, Rauschformel, Storno-Messung, Paper Mustroph & Rinderle-Ma 2026)

Stand: bestes PSP online (c) fest 100 + first_only +1,73 (Regel/Forest +2,62); ZZ-TF1 gültige Abläufe + beste Suffixe, Fernpunkte wachsen
mit Epochen, aber ρ 0,15 → Rauschen 1,8; kein Modell trifft die 30-Tage-Storno-Frist; Screening: keine fallweise Heterogenität → Ziel ist,
die Regel zu erreichen (Richtung und Größe der Effekte richtig), nicht sie zu schlagen.
1. Sofort, CPU: (c) first_only 300 Ziehungen fest in F (Rauschkosten online); Gumbel-Kopplung ohne Masken auf ZZ-TF1 Ep. 12 offline
   (steigt ρ von 0,15? `psp_beschraenkt.beschraenken(..., gumbel=True, masken=False)` + psp_rauschen/punkte_alle).
2. Nach ZZ-TF1 final (~20 Uhr): Prüfreihe + Storno-Messung; online in F mit first_only (fest 100; mit Gumbel, falls 1. hilft) gepaart zu (c).
   Fortsetzen auf 20 Epochen mit LR 3e-5 nur, wenn Leads/Nachlegen von Ep. 12 auf 15 weiter zulegen.
3. Decision-aware decoding (Paper) als Prototyp für die Fernpunkte: Entscheidungspunkte per Inductive Miner, Entscheidungsmodell je Punkt
   mit Datenzustand inkl. Zähler/Uhren/Beträge, Umgewichten der Eventwahl beim Ziehen (ε 1e-3, β_max 2, α 0,1); Prüfung: DLS, ungültig,
   Wirkung eines Extra-Angebots/Leads auf die Folgeverzweigungen gegen Simulator-Wahrheit. Semantic loss im Training laut Paper wirkungslos → weglassen.
   Braucht catboost (nicht installiert) oder sklearn-Bäume.
4. Storno-Frist: erst ZZU-TF1 Ep. 6/9 messen; lernen die Uhren sie nicht, eine gelernte Zeitregel beim Ziehen (A_Cancelled ≈ letzter O_Sent
   + empirische Frist) – berührt die Invariante „Zeit je Schritt vom Decoder“ → nur mit Zustimmung des Nutzers.

## 2026-11-17 17:45: Lernkurve ZZ-TF1 auf Testfällen – lohnen mehr Epochen? (`verlust_diagnose_20261117/verlust_je_ausgabe_lernkurve.csv`)

- Roher Verlust mit Teacher Forcing 1 auf 300 Testprefixen (nächste 10 echte Events), Ep. 3 → 6 → 9 → 12:
  Aktivität Kreuzentropie 0,397 → 0,355 → 0,344 → **0,336** (Treffer 86,4 → 87,6 → 87,9 → 88,2 %); Fallzeit attenuiert −2,235 → −2,281 →
  −2,297 → −2,312; Abstand-MAE 0,532 → 0,527 → 0,522 → 0,522 Tage. Zum Vergleich (c)-TF1 nach 15 Ep.: 0,339 / 87,7 % / 0,525 d.
- Kein Überanpassen sichtbar (Testverlust fällt weiter), aber die Gewinne werden klein (Kreuzentropie −0,042 / −0,011 / −0,008 je 3 Ep.;
  Abstände schon flach). Die Entscheidungssignale an den Fernpunkten wachsen dagegen noch deutlich (Leads 29 → 32 → 41 → 60 % AIPW-Richtung,
  Nachlegen später gegen Simulator 0,35 → 1,44). → Mehr Epochen sind plausibel nützlich für die Fernpunkte, kaum für Suffix-/Zeitgüte.
- Fortsetzen ist ohne Neustart möglich, aber nicht eingebaut: last.pt enthält nur Gewichte + kwargs (kein Optimierer-/GradNorm-Zustand);
  Fortsetzen = Gewichte laden, AdamW neu. Bei TF 1 und konstanter LR 1e-4 entspricht das (bis auf die Optimierer-Momente) längerem Training.

## 2026-11-17 17:20: ZZ-TF1 Ep. 12 und ZZU-TF1 Ep. 3 (Uhren) + Stornierung in gezogenen Suffixen

**ZZ-TF1 Ep. 12** (`zaehler_zeit_tf1_20261117/pruefung_ep12.md`): AIPW-Vorzeichen 77 / 97 / 50 / 60 % (Ep. 9: 80 / 97 / 46 / 41).
Gegen Simulator: Konzept +1,61 (Wahrheit 2,79, 83 % richtig), nach V. +3,04 (2,40, 93 %), Nachlegen 1. Besuch −0,13 (2,11, 47 %),
**Nachlegen später +1,44 (0,42, 77 % richtig)**, **Leads +0,32 (1,32, 62 %)** – Leads erstmals in richtiger Richtung (Ep. 3–9 falsch).
Suffixgüte beste bisher: DLS 0,41, Schritt 10 27 %, ungültig 0,6 + 0,4 je 100, Restzeit-MAE 8,28, Bias −0,20, Abdeckung 82 %.
Rauschen 1,81, ρ 0,15. Gedächtnis weiter schwach: Lead 0,45 (echt 2,83), Nachfassen nach Extra-Angebot 0,53 (Simulator 1,92).

**ZZU-TF1 Ep. 3** (Uhren; `zaehler_uhren_tf1_20261117/pruefung_ep3.md`): AIPW-Vorzeichen 85 / 99 / 42 / 35 % ≈ ZZ-TF1 Ep. 3 (82 / 96 / 50 / 29).
Gegen Simulator: Konzept +1,53, nach V. +3,91 (überschätzt), Nachlegen −0,33 / −0,88, Leads −0,97 (alle drei Fernpunkte falsche Richtung).
Extra-Angebot ändert kaum etwas: zusätzlich versendet +0,19 (Simulator 1,07), O_Cancelled +0,05 (1,25). Suffix: DLS 0,36, ungültig 1,2 + 0,9,
Restzeit-MAE 8,54, Bias +0,03. Rauschen 1,72, ρ 0,25. → nach 3 Epochen kein Vorteil der Uhren erkennbar.

**Stornierung in gezogenen Suffixen** (`zaehler_uhren_tf1_20261117/storno_abstand.py/.csv`; 300 Testprefixe, Schnitt nach dem 1. O_Sent,
20 Ziehungen bis EOS; Tage):

| Quelle | storniert | Abstand vor A_Cancelled | ab letztem O_Sent: Median (P10–P90) | Anteil 29–32 d | Restzeit bis Storno |
|---|---|---|---|---|---|
| echter Log | 35 % | 19,1 | **30,7** (5,0–30,9) | **73 %** | 27,6 |
| (c) | 33 % | 3,1 | 8,6 (0,2–22,1) | 1 % | 13,4 |
| (c)-TF1 | 34 % | 6,4 | 15,8 (4,0–32,6) | 4 % | 19,5 |
| ZZ-TF1 Ep. 12 | 35 % | 10,8 | 12,1 (3,4–36,2) | 3 % | 17,8 |
| ZZU-TF1 Ep. 3 | 32 % | 10,4 | 10,9 (3,0–36,6) | 3 % | 17,6 |

- Der Anteil Stornierungen stimmt bei allen, der Zeitpunkt bei keinem: die 30-Tage-Frist (73 % der echten Stornos im Fenster 29–32 d)
  trifft kein Modell (1–4 %); Stornos kommen im Mittel 10–17 Tage zu früh. Die Uhren haben das nach 3 Epochen nicht behoben.
- Vermutete Grenze (nicht bewiesen): der Zeitkopf zieht normalverteilte Abstände; eine scharfe Frist braucht eine kleine Varianz
  genau dann, wenn „Tage seit O_Sent“ hoch ist – möglich mit Uhren, aber offen, ob das Netz es lernt. Nächste Prüfungen Ep. 6 / 9.

## 2026-11-17 13:30: (c) in Aufbau F mit first_only = angebot_nachlegen (`modellvergleich_20261116/c_first_only_im_korrigierten_simulator.py`, Auswertung `c_first_only_auswertung.md/.csv`)

- Gleiche Bedingungen wie 16.11. (Bankreferenz bitgleich reproduziert), einzige Änderung: an Nachlegen entscheidet (c) nur beim 1. Besuch.
  Gewinn gegen Bank (Seeds 0/1/2, gepaart) und Rückstand auf die feste Regel (+2,62):

| Arm | ohne first_only | mit first_only | Rückstand Regel (mit) | Angebote/Fall (mit; ohne) |
|---|---|---|---|---|
| fest 100 | +0,03 | **+1,73 ± 1,04** (+1,32 / +0,16 / +3,71) | 0,89 ± 0,49 | 1,53; 2,44 |
| adaptiv ohne Rückfall | +0,88 | +1,30 ± 0,72 (+0,19 / +1,06 / +2,64) | 1,32 ± 0,29 | 1,50; 2,31 |
| adaptiv mit Rückfall | −0,33 | −0,28 ± 0,76 (−0,31 / −1,58 / +1,05) | 2,90 ± 0,35 | 1,34; 1,87 |

- Gepaart mit minus ohne first_only: fest 100 +2,00 / +0,91 / +2,20 → **+1,70 d**; adaptiv ohne +0,42; mit Rückfall +0,05. Die Schleife
  kostete also bei fest 100 fast den ganzen Gewinn; Angebote je Fall jetzt 1,5 (Bank 1,31, Regel 1,27), ≥ 4 Angebote 2,7 % statt 17 %.
- Rückfall auf die Bank schadet: auch „unsichere“ Entscheidungen (|z| ≤ 2) wählen ohne Rückfall zu 78–88 % die Regel-Option (sichere 88–97 %),
  der Rückfall gibt 56–86 % der Wahlen an die Bank → Arm ≈ Bank. Die 2-SE-Schwelle je Fall verwirft ein über die Fälle konsistentes Vorzeichen.
- Bester (c)-Stand online in F: fest 100 + first_only, +1,73 d, noch 0,9 d hinter Regel/Causal Forest (+2,62). Auffällig: Arbeitskosten
  „mit Rückfall“ Seed 2 121 € (Bank 54 €) – nicht untersucht.
- Folgerung: first_only an Nachlegen bei allen PSP-Online-Läufen setzen; kein Rückfall auf die Bank; nächster Schritt 300 Ziehungen fest
  + first_only (Erwartung: weniger Rauschen → näher an der Regel).

## 2026-11-17 13:40: Trainingsproben Original vs. (c) – wie viel vom Suffix sieht das Netz?

- Proben (`new_event_log_loader_v2.py`, encode_*_column): je Fall jede Prefixlänge 1…n, Ziel = die nächsten S Events (S = min_suffix_size
  = Decoderlänge, an jeden Fall werden S EOS-Zeilen gehängt). Original-Repo (BPIC17-Notebook) und unser 10k-Original: S = 5; (c): S = 60.
- BPIC17 (31.509 Fälle, 38,2 Events/Fall, 1,20 Mio. Prefixe, Rest im Median 19 Events): ganzes Suffix inkl. Fallende im Ziel bei S = 5
  nur für 13,1 % der Prefixe, S = 40 85,0 %, S = 60 96,2 %. Beim Ziehen läuft der Decoder trotzdem bis EOS → beim Original sind alle
  Schritte ab 6 ungeübte Extrapolation; das Fallende langer Fälle lernt es nie (passt zu psp-diagnosis: kein fallspezifisches Signal).

## 2026-11-17 13:30: Woher das Entscheidungsrauschen kommt (register.csv, alle Modelle)

- Das Rauschen einer Einzelentscheidung (gepaarte SE, 100 Ziehungen) folgt für alle Modelle fast exakt
  **SE ≈ √(2·(1 − ρ)) · SD / √n** (SD = Streuung der gezogenen Durchlaufzeit, ρ = Korrelation der Optionen, n = Ziehungen):
  (c) 1,29 gemessen / 1,30 Formel, (c)-TF1 1,97 / 1,98, ZZ final 4,91 / 4,94, (a) 8,13 / 8,12, Piloten 1,05 / 1,06.
- Über die Epochen sinkt es nicht: ZZ 1,5 (Ep. 3) → 2,7 (Ep. 5) → 4,1 (Ep. 9) → 4,9 (Ep. 15), weil die SD 14 → 46 d aufbläht;
  ZZ-TF1 1,8 / 1,7 / 1,8 (Ep. 3/6/9) flach; OE-TF1 0,97 (Ep. 1) → 1,54 (Ep. 26), weil ρ 0,57 → 0,12 fällt (das Netz nutzt seine eigene
  Vorgeschichte, die Optionen laufen auseinander). Piloten (6 Ep.) rauschen wenig, weil sie beide Optionen fast gleich ziehen (kein Signal).
- Folgerung: eine kalibrierte SD von ~15 d ist echte Unsicherheit und bleibt; senkbar ist das Rauschen nur über mehr Ziehungen
  (∝ 1/√n; (c) bräuchte im Median 160–390 für |z| = 2), höhere Kopplung ρ (bei TF1 0,12–0,25 der größte Hebel: ρ 0,64 → SE × 0,65)
  und das Beheben künstlicher Streuung (ZZ-Storno-Wartezeiten), nicht über längeres Training.

## 2026-11-17 13:05: Wann fällt (c) auf die Bank zurück? (`modellvergleich_20261116/c_rueckfall_analyse.py/.md/.csv`, Aufbau F, adaptiv mit Rückfall)

- Regel der Policy (`policies/ev_policy/psp_policy.py`): je Option 30 Ziehungen (gemeinsame Zufallszahlen); ist |Mittelwertdifferenz| ≤ 2 gepaarte SE,
  100 Ziehungen; dann immer noch ≤ 2 SE → None = Bankverhalten (der Simulator zieht das nächste Event). Unsicherheit = Monte-Carlo-Rauschen
  der Suffixe, keine Modell-/Epistemik-Unsicherheit. Gepaarte SE mit 100 Ziehungen ≈ 1,8 Tage → Schwelle ≈ 3,6 Tage, die echten Effekte
  (Simulator-Wahrheit 0,4–2,8 Tage) liegen fast alle darunter.
- Rückfall bei 65 % der 2.115 Wahlen mit 2 Optionen: handle_leads 79 %, konzept 72 %, nach Vervollst. 57 %, nachlegen 62 %. Kaum abhängig
  von Antragsart/Betrag; stark vom Fallfortschritt: nachlegen 1. Besuch 82 % Rückfall (Fallalter < 1 d 82 %), 2. Besuch 46 %, 3. 34 %, ab 4. 27 %
  (Fallalter > 30 d: 7 %). Grund: späte Prefixe haben kürzere Restsuffixe → kleinere Streuung → Differenz passiert die 2-SE-Schwelle.
- Was (c) wählt, wenn es „sicher“ ist: konzept/nach V. fast immer Annehmen (83/2, 176/5), leads fast immer zurückziehen (70/7) = wie die Regel.
  Nachlegen 1. Besuch senden 98 / weiteres Angebot 9 (= Regel), **ab 2. Besuch fast nur weiteres Angebot: 66/7, 53/0, 154/1** – die Regel
  sendet immer, Simulator-Wahrheit ab 2. Besuch +0,42 d für senden. → selbstverstärkende Angebotsschleife: jedes neue Angebot führt
  wieder an den Punkt, wo (c) erneut nachlegt (bis 31 Besuche in einem Fall). Bekannt seit 10.11. (first_only in PSPPolicy), in F aber
  ohne first_only gelaufen.
- Folgen (Angebote je Fall / Anteil ≥ 4 / max): Bank 1,31 / 1,3 % / 6; Regel 1,27 / 0,2 % / 4; (c) mit Rückfall 1,86 / 11 % / 32; ohne 2,31 / 15 % / 48;
  fest 100 2,44 / 17 % / 30. Durchlaufzeit der (c)-Fälle (mit Rückfall) nach Besuchen am Punkt: 1 → 19,3 d, 2–3 → 23,9 d, ≥ 4 → 38,8 d (52 von 600 Fällen).
  Damit erklärt die Schleife einen großen Teil des Rückstands von (c) auf die Regel in F (1,7 d gepaart).
- Folgerung: (c) online in F mit first_only = angebot_nachlegen erneut prüfen (kostet nichts am Modell); allgemein: das Signal ab dem 2. Angebot
  ist ein Beobachtungszusammenhang, kein Effekt.

## 2026-11-17 12:45: Causal Forest (Ziel Durchlaufzeit), X-Learner und Regel in Aufbau F (`modellvergleich_20261116/cf_im_korrigierten_simulator.py`)

- Bankreferenz vom 15.11. exakt reproduziert. Gewinn gegen Bank (3 Seeds × 200, ± SE): **Causal Forest +2,62 ± 0,61 = feste Regel +2,62 ± 0,61**
  (fallweise identisch: der Forest wählt immer die Regel-Option; ebenso der Forest mit Kostenziel), X-Learner +2,29 ± 0,59 (bei
  niedrigeren Gesamtkosten 173 € statt 184 €), XGB +1,18, (c) adaptiv ohne Rückfall +0,88, D (zustandsbewusst) +0,82, (c) fest 100 +0,02.
- Gepaart je Seed: Regel minus (c) adaptiv ohne Rückfall +1,75 / +1,58 / +1,88 → **+1,74 ± 0,09 Tage**; Regel minus (c) fest 100
  +2,74 / +2,71 / +2,31 → +2,59 ± 0,14. Im älteren Aufbau A lag (c) nur 1,14 ± 0,11 hinter der Regel → der Rückstand von (c) ist in F
  wirklich größer (nicht nur Rauschen), Ursache offen (Angebotsschleife 2,44 Angebote/Fall, Optionsprüfung bei Konzept).

## 2026-11-17 12:30: Korrektur – Aufbau F (korrigierter Simulator) lief mit ZUFÄLLIGER Zuteilung

- `d_oe_zustand_20261115/catalog.yaml` und `c_im_korrigierten_simulator` (manifest: allocation random) nutzen die eingefrorene Katalogkopie
  mit `zuteilung: random`. F = zufällige Zuteilung + Optionsprüfung (15.11.), nicht gelernte Zuteilung. Frühere Aussagen („F mit gelernter
  Zuteilung“, „gelernte Zuteilung als mögliche Ursache für den Einbruch von (c)“) sind falsch. Der Unterschied zum älteren Aufbau A ist damit
  nur die Optionsprüfung (betrifft nur Konzept) plus Laufumfang (3 × 200 statt 10 × 1.000, andere Fälle) → Einbruch von (c) in F am ehesten
  Zufall/kleiner Lauf oder Konzept-Effekt der Optionsprüfung; offen. Passender AIPW-Vergleich: `screening_validierung_20261117_zufall`.
- Ziele in F: (c) und XGB Durchlaufzeit; Causal Forest Gesamtkosten (!) – trotzdem +2,62 Tage; D/OE je Durchlaufzeit und Gesamtkosten.

## 2026-11-17 10:08: AIPW auf simulierten Daten – liegt die Schwäche bei Nachlegen/Leads am Simulator? Nein.

`scripts/validate_screening.py`, 20.000 Fälle je Lauf (je ~5 min); Ergebnisse `screening_validierung_20261117_gelernt` (aktueller
Simulator: gelernte Zuteilung + Optionsprüfung) und `..._zufall` (zufällige Zuteilung wie die Online-Vergleiche). Effekt der Aktion in
Tagen (positiv = Aktion kürzer), Reihenfolge Konzept / nach V. / Nachlegen / Leads:
- echter Log (AIPW): +5,23 / +2,96 / −1,42 / −2,16 (SE 0,27–0,32)
- Simulator wahr (randomisiert), gelernt: +3,80 / +2,10 / **−1,32** / **−1,22** (SE 0,20–0,27); zufall: +3,56 / +1,91 / −1,64 / −1,38
- Anteil der echten Größe (gelernt): 73 / 71 / **93** / **56** %; echt gegen Simulator wahr (z): 3,9 / 2,3 / **−0,3** / −2,4
- AIPW auf beobachtet simulierten Daten trifft die Simulator-Wahrheit überall (|z| ≤ 1,8) → das Screening ist verlässlich.
Deutung: **Nachlegen bildet der Simulator in Richtung und Größe richtig ab** (93 %, z −0,3) → die schwachen Entscheidungen dort sind ein
Modellproblem. **Leads: Richtung klar richtig** (−1,22 ± 0,25), Größe nur 56 % → online kleinere Gewinne möglich, aber Modelle mit falschem
Vorzeichen (ZZ-TF1, OE, OE-TF1) liegen auch gegen den Simulator falsch → ebenfalls Modellproblem. Konzept/nach V. im Simulator ~70 %
der echten Größe. Gelernte vs. zufällige Zuteilung ändert wenig.

## 2026-11-17 09:50: ZZ final + ZZ-TF1 Ep. 3 / 6 – TF1 erreicht Gültigkeit, Suffix- und Zeitgüte, aber keine Fernwirkung

**ZZ final (freier Lauf, 15 Ep.)**: Vorzeichen 76 / 86 / 78 / 67 %, Simulator richtig 78 / 88 / 72 / 22 / 87 %, Lead-Gedächtnis 2,19,
eingefügtes Angebot +1,12, Nachfassen +2,63 – Gedächtnis da; aber Effekte 1,5–2,5-fach zu groß, Durchlaufzeit 35 Tage (SD 46), Rauschen
4,9, ungültig 47 + 26 je 100, Restzeit-MAE 10,6 / Bias +7,9. Insgesamt nicht besser als (c).

**ZZ-TF1 Ep. 3 / 6 (Teacher Forcing 1):**
- Gültig: 1,2 + 0,8 / 0,7 + 0,4 Verstöße je 100 Events; ohne Ende 2 / 1 %; Enden Ep. 6 55 / 33 / 11 % (echt 55 / 33 / 12).
- Suffixgüte bestes Niveau: DLS 0,36 / 0,40, Schritt 10 24 / 26 %, erster Abstand 12,9 / 11,7 h (bester Wert aller Modelle),
  Restzeit-MAE 8,56 / 8,25, Bias +0,56 / −0,74, CRPS 5,5. Restzeit ab erstem O_Created 19,5 (SD 13,6) – echter Log 20,3 (SD 12,7),
  Simulator 22,2 (14,8) → näher am echten Log als der Simulator.
- Entscheidungen an den Nahpunkten beste bisher: Konzept 82 / 88 % AIPW-Vorzeichen, gegen Simulator 87 % richtig; nach V. 96 / 97 %.
  Rauschen 1,67–1,79 (fast wie (c)), Korrelation der Optionen 0,25 / 0,19.
- Fernpunkte fehlen weiter: Nachlegen 50 / 46 % (Effekt ≈ 0), Leads 29 / 32 % (falsche Richtung: Start −1,0 statt +1,3 Tage gegen
  Simulator – wie bei OE: frühe Phase richtig, späte Wartezeit fehlt). Lead-Gedächtnis 0,44 / 0,65 (echt 2,83), Nachfassen nach
  Extra-Angebot 0,37 / 0,29 (Simulator 1,92) → die Zähler werden unter TF1 kaum genutzt (das befürchtete Anreizproblem).
- Stornierung zu früh: Abstand vor A_Cancelled 14,0 Tage (echt 20,7, Simulator 20,9); Restzeit storniert 23,9 statt 28,2 (echt).

**Neuer Befund zur Stornierung (echter Log):** A_Cancelled kommt **30,7 Tage nach dem (letzten) O_Sent** – IQR 30,5–30,8 Tage, 77 % im
Fenster 29–32 Tage. Eine harte Frist. Ohne „Zeit seit dem letzten O_Sent“ als Eingabe kann ein Netz unter TF1 sie nur schätzen
(normalverteilter Abstand, Mittel 14 statt 21); im freien Lauf führt dieselbe Unkenntnis zur riesigen Varianz (ZZ).
→ **Vorschlag**: Zeit seit dem letzten Auftreten je Token („Uhren“) als Eingabe in Encoder und Decoder, wie die Zähler (beim Ziehen aus
den gezogenen Abständen fortgeschrieben). Trifft die Frist direkt (Stornierungskanal) und liefert dem Netz eine bequeme Größe für
Fernwirkungen (Zeit seit Lead-Bearbeitung, seit Angebotsversand). Training ZZ-TF1 + Uhren ≈ 17 h GPU.

## 2026-11-17 03:20: Woher die Streuung von ZZ kommt (Nachlegen-Verläufe, Ep. 11 gegen Simulator)

- Fast alles aus einem einzigen Zeitkopf: dem Abstand vor A_Cancelled. Simulator: Mittel 27 Tage, P90 30 (scharfe 30-Tage-Frist);
  ZZ Ep. 3: 28 / 38; ZZ Ep. 11: **46 / 103**; größter Einzelabstand je Verlauf P99 136 Tage (Simulator 31), Maximum 491 Tage.
  Restzeit ohne die langen Abstände (≥ 10 Tage): SD 7,7 (Simulator 8,4, (c) 12,0) – der Rest stimmt also.
- Mechanismus: Abstände sind normalverteilt um den vorhergesagten Mittelwert (linearer StandardScaler, negative Werte auf 0). Im
  freien Lauf kennt der Zustand die eigene (falsche) Vorgeschichte, nicht wie lange der Kunde schon schweigt → der Fehler des
  Mittelwerts wächst, die Loss Attenuation antwortet mit größerer gelernter Varianz (σ grob 8 → 45 Tage) → gezogene Stornierungs-
  abstände von 100+ Tagen. Häufigkeit der Stornierung ist dabei normal (0,18 lange Storno-Abstände je Verlauf, Simulator 0,26).
- Folge: jede Option, die die Stornierungswahrscheinlichkeit leicht ändert, bewegt die Restzeit um ein Vielfaches → überschätzte
  Effekte (nach V. 8,7 statt 2,4) und Rauschen 4,3. Bei TF 0,73 (Ep. 3) war der Kopf scharf (28 / 38) → gutes Vorzeichen für ZZ-TF1.
  Bei ZZ-TF1 zu prüfen: Abstand vor A_Cancelled Mittel ≈ 27, P90 ≈ 30–40.

## 2026-11-17 01:10: Prüfreihe beschränktes Ziehen + Gesamtbild + Plan (Ziel des Nutzers: Outcome gut geschätzt, ungültige Sequenzen selten, Suffixe und Zeit gut)

**Ergebnis Masken beim Ziehen (volle Prüfreihe, Register „(c) Masken“, „ZZ ep9 Masken+Gumbel“): keine Lösung.**
- (c) Masken: AIPW-Vorzeichen 40 / 86 / 62 / 67 % (ohne Masken 84 / 96 / 80 / 80); Konzept kippt (offline −1,65, gegen Simulator −4,30,
  13 % richtig), Rauschen 2,78 statt 1,29. Ursache sichtbar: Angebotsschleifen – 5,8 / 4,3 Angebote je Verlauf bei Konzept (echt
  ~1,3–1,6), Stornierung 61–66 % (echt ~33 %). Die Masken erlauben O_Create Offer-Schleifen (erster Ordnung gültig), und weil 62 %
  der Netzwahrscheinlichkeit gesperrt sind, landet der Rest dort. Einzig Nachlegen wird besser: 1. Besuch 2,10 (Wahrheit 2,11),
  später −0,06 (Wahrheit +0,42; ohne Masken −1,91), zusätzlich verschickt +1,15 (Wahrheit 1,07).
- ZZ ep9 Masken+Gumbel: Vorzeichen 75 / 82 / 70 / 68 % (ohne 82 / 96 / 87 / 77), gegen Simulator 3,79 / 3,86 / 1,47 / −1,61 / 2,13,
  Rauschen 3,9; ebenfalls zu viele Angebote (3,5–4,4) und Stornierungen (~50 %).

- (c) Masken+Gumbel (01:08): wie (c) Masken – Vorzeichen 37 / 85 / 68 / 66 %, Konzept −3,93, Rauschen 2,75, Korrelation 0,36 (Gumbel
  bringt hier nichts), Lead-Gedächtnis −0,57. Bestätigt: Masken auf frei trainierten Netzen nicht weiterverfolgen.

**Gesamtbild (Deutung; passt zu allen Messungen, nicht einzeln bewiesen):**
- Freier Lauf mit Ziel an fester Position macht den Decoder faktisch zu einem Vorhersager der Randverteilung je Position
  („was steht an Position t, gegeben Prefix und Option“), kaum abhängig von der eigenen Vorgeschichte. Summen von Erwartungswerten
  stimmen auch ohne stimmige Abläufe (Restzeit-Bias (c) −0,05), die Option wirkt direkt, beide Optionen bleiben gekoppelt (ρ 0,64)
  → gutes Entscheidungssignal. Aber aus Randverteilungen gezogene Abläufe sind nicht stimmig (48 ungültige Übergänge je 100, 47 %
  ohne Ende). Bekannt aus der Literatur: Scheduled Sampling ist ein inkonsistentes Trainingsziel (Bengio et al. 2015; Kritik Huszár 2015).
- Teacher Forcing 1 ist das konsistente Ziel (Maximum Likelihood) → stimmige Abläufe (0,6 je 100, DLS 0,40, Enden 53 / 34 % ≈ echt).
  Schwächen dort: (a) Fernwirkung der Option fehlt im Mittel, nicht nur im Rauschen ((c)-TF1 Nachlegen +0,14 ± 0,14 statt −1,46);
  (b) Wartezeiten nicht am richtigen Event (Storno-Abstand 16 statt 21 Tage); (c) Ziehungen der Optionen ungekoppelt (ρ ≈ 0,1).
- ZZ zeigt, dass Zähler (a) und Zeit je Event (b) liefern – bisher nur im freien Lauf gemessen.
- Alle vier Ziele zusammen verlangen daher: konsistentes Training (TF 1) + explizite Verlaufsinformation (Zähler) + Zeit je Event,
  und das Rauschen über die Schätzung senken (Gumbel-Kopplung, mehr Ziehungen auf der GPU), nicht über Artefakte.

**Plan:**
1. Training ZZ-TF1 = (c)-Einstellungen + Zähler + Zeit je Event + Teacher Forcing 1 (**gestartet 2026-11-17 01:07 parallel zu ZZ auf
   der GPU**, tmux psp_zz_tf1 / psp_zztf1_begleiter / psp_zztf1_sg (Suffixgüte je Prüfstand); Log `data/PSP_real_alle_s60_normal_zaehler_zeit_tf1.log`; Skript: `data/bpic17_psp_real_zaehler_zeit_tf1.sh`,
   Begleiter `zaehler_zeit_tf1_20261117/begleiter.py`, Prüfreihe nach Ep. 3 / 6 / 9 / 12 / final; Register erkennt die Stände).
   Auswahl über die Prüfreihe, nicht über den Validierungsverlust (der wird im freien Lauf gemessen und ist für TF1 irreführend).
   Erfolgskriterien: ungültig < 2 je 100; Enden ≈ 55 / 33 %; Lead-Gedächtnis und Nachfassen nach Extra-Angebot > 0 in richtiger
   Größe; Storno-Abstand ~21 Tage; AIPW-Vorzeichen Nachlegen/Leads deutlich > 50 %; Effektgrößen näher an der Simulator-Wahrheit.
   Risiko: Fernwirkung bleibt trotz Zählern aus (Pilot decoder_context unter TF1 half nicht) → dann Zähler um gezielte Zustandsgrößen
   ergänzen (offene Angebote, Zeit seit letztem O_Sent) oder Option je Decoderschritt einspeisen.
2. Ziehen/Schätzen auf diesem Modell: Gumbel-Kopplung (vorhanden), Masken nur als Sicherheitsnetz (bei TF1 kaum gesperrte Masse →
   keine Verzerrung), Ziehungszahl bis |z| > 2 bzw. auf der GPU; offline Prüfreihe, dann online 10 Seeds gepaart.
   **Poolen je Punkt entfällt (Entscheidung des Nutzers 2026-11-17 01:05).**
3. Simulator: Konzept-Wahrheit und KPIs mit dem korrigierten Stand neu messen.
4. ZZ (freier Lauf) zu Ende führen (Ep. 11 / 13 / final) als Vergleich; Masken auf freilaufenden Netzen nicht weiterverfolgen.

## 2026-11-17 01:15: Beschränktes Ziehen umgesetzt (`prescriptive/estimators/psp_beschraenkt.py`), Schnelltest

- Umsetzung als eigene Klasse `BeschraenktesPSP` (PSPModel unverändert; Kopien in `beschraenkt_20261117/modelle/`): gelernte
  Übergänge zwischen Events (Fallende nur nach beobachteten Endtokens) + Lifecycle-Folgen je Aktivität + Fallende erst nach
  A_Pending/Denied/Cancelled (99,7 % der Trainingsfälle haben eines); Netzwahrscheinlichkeiten renormiert, Zeit weiter vom Decoder,
  kein Neuziehen (gleiche Zufallszahlen je Schritt). Optional Gumbel-Kopplung (argmax(Logits + Gumbel je Token) statt multinomial,
  gleiche Verteilung).
- Schnelltest (`schnelltest.py`, 40 Testfälle, Nachlegen 1. Besuch, 30 Ziehungen; `schnelltest.csv`): ungültige Schritte je 100
  Events (c) 74 → 0,3, ZZ ep9 66 → 0,2; ohne Endzustand 48 % → 0 %. Aber: das Netz legt 62 % ((c)) bzw. 54 % (ZZ) seiner
  Wahrscheinlichkeit auf gesperrte Tokens → gezogen wird aus dem Rest, die Endverteilung kippt zu Stornierungen ((c): Pending 22 %,
  Cancelled 57 %; echt ~55 / 33 %), Restzeit 26 statt ~22 Tage, SD 25 statt 15, Optionskorrelation 0,62 → 0,27 (mit Gumbel 0,34).
  Optionsunterschied extra − senden (Simulator +1,55, AIPW +1,42; SE 0,4–1,2): (c) 0,63, (c) Masken 1,35, ZZ 5,83 → Masken 3,77 →
  Masken+Gumbel 2,52. Gumbel ohne Masken: Korrelation 0,62 → 0,52 (keine Verbesserung).
- Nachtrag gleicher Schnelltest (gleiche 40 Fälle, gleicher Seed; (c) bitgleich reproduziert): OE ungültig 65 je 100, ohne Ende
  36 %, Pending/Cancelled 26 / 31 %, Restzeit 21,3 (SD 15,9), Korrelation 0,34, Effekt +1,10 ± 0,63; OE-TF1 Ep. 26 ungültig 1,2,
  ohne Ende 1,6 %, Pending/Cancelled 53 / 34 % (≈ echt!), Restzeit 19,1 (SD 11,0), Korrelation 0,09, Effekt −0,48 ± 0,46 (falsche
  Richtung). → TF1 zieht von sich aus realistische Enden, aber ohne Kopplung und ohne Fernsignal; Masken auf (c)/ZZ erzwingen Enden,
  aber mit falscher Verteilung.
- Warum OE-TF1 trotz gültiger Abläufe nicht entscheidet (Nachlegen-Verläufe aus Simulatorzuständen): Stornierungsweg zu kurz –
  Restzeit bei A_Cancelled 23,5 statt 30,4 Tage (Abstand vor A_Cancelled 16,3 statt 20,9), Pending 16,8 statt 17,9 → Abstand
  Storno − Pending nur 6,7 statt 12,5 Tage, Restzeit 18,8 (SD 11,4) statt 22,2 (14,8); Extra-Angebot: zweites Angebot verschickt
  (75 %, Simulator 89 %), aber Nachfassen danach kaum länger (+0,33 statt +1,92) → Effekt +0,5 statt +1,6; Optionskorrelation 0,09
  → Rauschen bleibt, Signal fast weg (AIPW-Vorzeichen 50 %).
- Volle Prüfreihe läuft (tmux psp_beschraenkt, `pruefreihe.py`): (c) Masken, ZZ ep9 Masken+Gumbel, (c) Masken+Gumbel → Register.
- Deutung bisher: Masken reparieren Gültigkeit und Endzustände, aber die Netze haben ihre Wahrscheinlichkeit an falscher Stelle; die
  Ursache (Versatz im freien Training) bleibt → wahrscheinlich nötig: Training so ändern, dass das Netz gültige Abläufe selbst
  bevorzugt (z. B. freier Lauf je Sequenz statt je Schritt, oder Masken schon im Training).

## 2026-11-17 00:30: Warum „Zeit je Event“ die Zeiten von ZZ aufbläht (`zeit_ungueltig.py`, `zeit_ungueltig.csv`)

- Die Zeit je Event funktioniert, wofür sie gebaut ist: Abstände hängen jetzt am richtigen Event. A_Cancelled (30-Tage-Frist):
  Simulator 20,9 Tage, (c) 3,0, ZZ Ep. 3 / 7 / 9 11,1 / 22,3 / 29,2. W_Validate application|start, A_Validating, O_Sent: Simulator
  ≈ 0, ZZ ≈ 0,01–0,05, (c) 0,5–1,2 Tage – (c) verschmiert die Wartezeit über alle Events.
- Aufgebläht wird die Zeit über die ungültigen Schritte: Anteil der gezogenen Restzeit auf ungültigen Schritten ZZ Ep. 3 / 7 / 9
  9 / 30 / 43 % (1,4 / 5,0 / 10,7 Tage), Restzeit 14,5 / 16,9 / 24,6 Tage, SD 14 / 26 / 38. Jedes falsche Event (A_Cancelled,
  Wiederholung von W_Call after offers resume/ate_abort/withdraw) bringt bei ZZ seine volle typische Wartezeit mit. (c) hat genauso
  viele ungültige Schritte (53 % der Zeit), aber dort hängt die Zeit nicht am Event, die Restzeit wird eher über die Schritte
  verteilt → falsche Events kosten wenig, dafür kann (c) „Option ändert das Ende → 30-Tage-Wartezeit“ nicht ausdrücken (Endzustand-
  Kanal ≈ 0).
- Beitrag des Trainings: Der Zeitkopf wird auf das echte Event konditioniert, die Vorgeschichte ist im freien Lauf aber die eigene
  → er lernt eher kontextfreie, eventtypische Wartezeiten und „weiß“ nicht, ob die Wartezeit im gezogenen Verlauf schon vergangen ist.
- → Nicht „Zeit je Event“ ist das Problem, sondern „Zeit je Event + ungültige Abläufe“. Revidierte Empfehlung: statt der Ablation
  „nur Zähler“ zuerst ZZ-Checkpoints mit beschränktem Ziehen (beide Übergangsmasken) offline prüfen – kein Training nötig; wenn die
  Abläufe gültig sind, könnte ZZ realistische Zeiten je Event + Gedächtnis + Endzustand-Kanal verbinden.

## 2026-11-17 00:45: Warum mehr Teacher Forcing das Entscheidungssignal schwächt (Erklärung, teils Hypothese)

Vergleich je Zwilling (normaler TF-Plan → TF immer 1): (c) → (c)-TF1, D → D-TF1, OE → OE-TF1 Ep. 26.
- **Rauschen**: Streuung je Option gleich ((c) 15,4 vs. 15,2 Tage SD), aber die Korrelation der beiden Optionen fällt von
  0,64 / 0,30 / 0,34 auf 0,15 / 0,13 / 0,12 → gepaarter SE = SD·√(2(1−ρ))/√n steigt (1,29 → 1,97 bei (c)). Der ganze
  Rauschanstieg kommt aus der verlorenen Kopplung der gemeinsamen Zufallszahlen.
- **Signal**: an den „Fernpunkten“ verschwindet der Effekt fast ganz – Nachlegen 83 / 10 / 46 % → −10 / −2 / −4 % des AIPW-Effekts,
  AIPW-Vorzeichen bei allen TF1-Modellen exakt 50 % (Münzwurf); Leads 56 / 80 / −9 % → 20 / 1 / −3 %. An den „Nahpunkten“
  Konzept und nach Vervollständigung bleibt ein Teil (Konzept 27 → 17 %, nach V. 71 → 54 % bei (c)).
- Erklärung 1 (Signal, Anreiz statt Kapazität): Mit TF 1 kennt der Decoder bei jedem Schritt das echte vorige Event und kann das
  nächste fast nur daraus vorhersagen; Information von weit vorn (die Option am Prefix-Ende) senkt den Verlust kaum → das Netz
  lernt sie zu ignorieren. Die Nachlegen- und Leads-Effekte entstehen erst 10+ Schritte später (Nachfasszeit nach zwei Angeboten,
  Wartezeit O_Sent → Validierung), Konzept/nach V. wirken sofort auf die nächsten Events. Stützend: Der Pilot mit Encoder-Zustand
  an jedem Decoderschritt (decoder_context, TF 1) half nicht – die Information war da, wurde aber nicht genutzt. Im freien Lauf
  ist die eigene Eingabe oft falsch, das Netz muss sich stärker auf seinen Zustand (inkl. Option) stützen.
- Erklärung 2 (Rauschen, Exposure Bias): Ein TF1-Netz hat nie auf eigenen Ausgaben weitergerechnet; beim Ziehen reagiert es
  empfindlich auf jede Abweichung, die Verläufe beider Optionen trennen sich trotz gleicher Zufallszahlen früh. Ein im freien Lauf
  trainiertes Netz hat stabilere Dynamik (Verläufe laufen zurück in typische Bahnen) → Kopplung bleibt.
- Kehrseite: Der freie Lauf erzeugt dabei die ungültigen Übergänge (siehe nächster Eintrag), und ein Teil des Fernsignals von (c)
  kommt über Artefakte (Leads: übertriebene Vervollständigungsschleifen).
- Gestützt durch den ZZ-Trainingsverlauf (Frage des Nutzers, ob das Signal erst spät im Training kommt): Lead-Gedächtnis Ep. 3 / 7 / 9
  (TF 0,73 / 0,20 / 0) +0,51 / +1,49 / +3,70; Nachfassen nach Extra-Angebot +0,24 / −1,18 / +2,37; AIPW-Vorzeichen Nachlegen 55 / 56 /
  87 %, Leads 40 / 77 / 77 % – das Fernsignal kommt mit dem freien Lauf, die ungültigen Übergänge (7 / 23 / 42 je 100) auch.
  Zusatzprüfung Ep. 11 und 13 (tmux psp_zz_ep11_13) zeigt, ob es bis Ep. 15 weiter wächst. Idee: längere Phase im freien Lauf für
  mehr Fernsignal, Gültigkeit getrennt sichern (Masken beim Ziehen oder Versatz im Training beheben).
- Prüfbar (offline, Minuten bis 1 h): Effekt über die Schritte verfolgen (Optionsunterschied nach k Schritten, k = 1…30) für (c)
  vs. (c)-TF1; Schritt bestimmen, ab dem sich die gekoppelten Verläufe beider Optionen trennen.

## 2026-11-17 00:10: Gültigkeit der gezogenen Abläufe (Anregung des Nutzers: Übergänge zwischen UND innerhalb von Events prüfen)

- Messung (`uebergaenge_pruefen.py`, Übergangsmodelle aus 80 % der echten Fälle, Prüfung an den gespeicherten Nachlegen-Verläufen):
  (c) verletzt in 99 % der Suffixe einen nie beobachteten Übergang zwischen Events (48 je 100 Events!) und in 94 % die Lifecycle-
  Folge innerhalb einer Aktivität (26 je 100). D und OE genauso, ZZ Ep. 9 genauso. Simulator und echte Prüffälle ≈ 0 (Fehlalarm-Rate
  0,003 je 100 Events → die gelernten Übergangsmodelle sind verlässlich). Typisch bei (c): W_Validate application start → schedule,
  schedule → schedule, W_Call after offers ate_abort → suspend (Pause nach Abbruch), A_Pending zweimal.
- Teacher Forcing 1 erzeugt gültige Abläufe (OE-TF1 Ep. 26: 0,6 je 100), der frühe ZZ-Stand mit TF 0,73 auch fast (7 je 100); ab
  freiem Lauf (Ep. 7/9) wieder ungültig. Vermutung (ungeprüft): im freien Training wird das argmax-Token zurückgefüttert, beim
  Ziehen aber gesampelt → gezogene Verläufe liegen außerhalb dessen, was das Netz im Training gesehen hat.
- **Mechanismus (im Code bestätigt, 00:30):** Im freien Teil des Trainings (Teacher Forcing je Schritt per Zufall, Anteil sinkt auf 0)
  bekommt der Decoder als Eingabe sein eigenes argmax-Token, das Ziel bleibt aber das echte Token an derselben Position
  (`dropout_uncertainty_model.py` forward, `trainer.py` Ziele = echte Suffixe). Liegt die Vorhersage einen Schritt vorn (z. B.
  „start“ statt „schedule“), lernt das Netz „nach start kommt schedule“ bzw. Wiederholungen. Die typischen Verstöße sind genau
  solche Wiederholungen und Umkehrungen (start → schedule, schedule → schedule, A_Pending/A_Complete zweimal, resume → resume), und
  ihre Zahl steigt mit sinkendem Teacher Forcing (ZZ: TF 0,73 → 7, TF 0,2 → 23, TF 0 → 42 je 100 Events; TF1-Modelle ≈ 0,6).
  → Die Ursache liegt im Trainingsziel des freien Laufs, nicht in den Daten; Masken beim Ziehen behandeln nur das Symptom.
- Ungültige Schritte nach Position bei (c) (Nachlegen-Verläufe): Schritt 2–3 12–13 %, Schritt 5 23 %, Schritt 10 56 %, ab Schritt 20
  62–67 % (Simulator überall 0). Warum (c) trotzdem oft richtig entscheidet: (1) die unmittelbaren Folgen der Option (erste Schritte)
  sind meist gültig – dort wirken Konzept und nach Vervollständigung, die Punkte mit 92–97 % Treffern; (2) gemeinsame Zufallszahlen →
  Artefakte treffen beide Optionen ähnlich und heben sich in der Differenz teilweise auf; (3) die Aufgabe ist grob: binär, große und
  fast einheitliche Effekte – die feste Regel trifft ohne Modell immer. Was die Ungültigkeit kostet: die Fernwirkungen (Nachlegen
  spätere Besuche 25 %, Leads teils über Artefakte), die Effektgrößen (Konzept 27 %) und online 1,1 Tage hinter der Regel.
- Das erklärt vermutlich auch die 47 % Ziehungen ohne Endzustand und die Zeitverzerrungen (Wartezeiten nach geschlossener Arbeit,
  doppelte Endzustände).
- Vorhandenes im Code: `transition_rules` (nur Übergänge zwischen Events + Fallenden; bisher nur bei OE online getestet, 1 Seed,
  schlechter), `work_state_constraints` (handgeschriebene start/resume-Regel; nur in den zustandsbewussten Kopien zusammen mit der
  empirischen Abstandstabelle, die das Signal zerstörte). Ein gelerntes Lifecycle-Modell innerhalb von Aktivitäten fehlt; für (c)
  wurde keine Beschränkung je geprüft.
- → Neuer Kandidat (Priorität 2, vor/mit der Endzustand-Reparatur): beschränktes Ziehen in PSP mit beiden gelernten Masken
  (zwischen Events inkl. Fallende nur nach beobachteten Endtokens; innerhalb Aktivität: letzter Lifecycle → erlaubter nächster),
  Netzwahrscheinlichkeiten auf die erlaubten Tokens renormiert, Zeit weiter vom Decoder je Schritt (Invarianten bleiben). Erst
  offline an (c) prüfen (Gültigkeit, Endzustände, Suffixgüte, Optionssignal/SE/Korrelation, Zerlegung, Simulator-Wahrheit), dann
  online gepaart.

## 2026-11-16 23:47: ZZ Prüfstand Epoche 9 (erster Stand im freien Lauf, TF 0)

- **Entscheidungsrichtung wie (c)**: AIPW-Vorzeichen 82 / 96 / 87 / 77 % ((c) 84 / 97 / 80 / 81), gegen die Simulator-Wahrheit
  richtig in 80 / 95 / 75 / 28 / 80 % ((c) 82 / 92 / 78 / 25 / 85) – Nachlegen 1. Besuch besser, Leads etwas schlechter.
- **Gedächtnis jetzt da**: Lead-Gedächtnis +3,70 Tage (echt +2,83 ± 1,11; (c) +0,15); nach Extra-Angebot zusätzlich +0,82 Angebote
  verschickt (Simulator +1,07), Nachfassen bis Validierung +2,37 (Simulator +1,92, Ep. 7 noch −1,18) → **Vorzeichen gedreht,
  die Wartezeit-Verknüpfung nach zwei Angeboten stimmt jetzt**. Eingefügtes zweites Angebot weiterhin −0,51 (Richtung falsch).
- **Aber Zeitskala aufgebläht**: gezogene Durchlaufzeit 26–34 Tage (echt 22–24; Ep. 3 noch 15–18 zu kurz), SD ~40 Tage (echt ~15)
  → Effekte 1,3–3,5-fach zu groß (Konzept 3,61 vs. 2,79; nach V. 6,71 vs. 2,40; Nachlegen 3,76 vs. 2,11; Leads 3,52 vs. 1,32) und
  gepaarter SE 3,9–4,3 Tage ((c) 1,3). Signal/Rauschen daher ähnlich wie (c) (z ≈ 1), nicht besser. 45–50 % Ziehungen ohne Endzustand.
- Verluste Ep. 9: Standard 8,99 ((c) Ep. 9: 8,85), attenuiert 277 ((c) 22). Suffixgüte Ep. 3 / 7: DLS 0,34 / 0,31 ((c) 0,25),
  Schritt 10 17 / 13 % ((c) 9 %), Restzeit-MAE 8,23 / 7,87 ((c) 8,13), aber Bias −3,7 / −2,0 und CRPS 6,1 / 6,3 ((c) 5,4).
- Deutung: Die Zähler liefern das fehlende Langzeitgedächtnis (Leads, Nachlegen); die Zeitköpfe sind instabil (Skala springt
  zwischen Epochen, zu breite Verteilungen) – wahrscheinlich durch „Zeit je Event“. → Ablation „nur Zähler“ (ohne Zeit je Event)
  ist der nächste Trainingskandidat; Endstand (Ep. 15) abwarten.

## 2026-11-16: (c) + Zähler + Zeit je Event (ZZ), Prüfstände Epoche 3 und 7

- Training `real_alle_s60_normal_zaehler_zeit` läuft (15 Epochen à ~67 min, Ende ~06:10 am 17.11.); Prüfreihe nach Ep. 3,
  Ep. 7 (von Hand), Ep. 9 und final.
- **Ep. 7: Gedächtnis besser als bei allen bisherigen Modellen**: Lead-Gedächtnis +1,49 Tage (echt +2,83 ± 1,11; (c) +0,15),
  beim Nachlegen werden zusätzlich +0,68 Angebote verschickt ((c) +0,34, Simulator +1,07). Leads gegen Simulator 1,22 (Wahrheit 1,32).
- **Aber die Wartezeit-Verknüpfung ist falsch herum**: eingefügtes zweites Angebot −0,55 Tage (Ep. 3 −1,12; (c) +0,51; OE +1,18);
  Nachfassen bis Validierung nach Extra-Angebot −1,18 (Simulator +1,92). Vermutung (ungeprüft): Zähler werden als
  „Fall weit fortgeschritten“ gelesen.
- **Rauschen verdoppelt**: SD der gezogenen Durchlaufzeit ~26 Tage (echt ~15, (c) 15,4, Ep. 3 14,1) → MC-SE je Entscheidung
  2,3–3,3 Tage ((c) 1,3); Konzept-Signal verschwunden (0,05 statt Wahrheit 2,79), AIPW-Vorzeichen 55/70/56/76 %.
- Attenuierter Validierungsverlust bleibt hoch (Ep. 7: 192, Ep. 8: 243; (c) bei Ep. 7: 27), Standardverlust wie (c) (9,3 / 9,1).
  Erste Vermutung „Varianzen zu selbstsicher“ ist durch die zu breiten Ziehungen widerlegt; Ursache offen.
- Offen: ob die Streuung im freien Lauf (ab Ep. 8) wieder sinkt; ob das Vorzeichen beim eingefügten Angebot dreht.

## 2026-11-16: OE mit Teacher Forcing 1 (OE-TF1, 100-Epochen-Lauf, bei Ep. ~27 gestoppt)

- TF1 verbessert die Abläufe (DLS 0,40 statt 0,27; zweites Angebot verschickt 69 % statt 20 %), nicht die Entscheidungen:
  Konzept 1,17 statt 1,54, Nachlegen 1. Besuch 0,19 statt 0,48, Leads −0,44 statt −0,14; eingefügtes Angebot −0,17 statt +1,18.
- Ep. 1 (bester Val-Verlust) ist überall deutlich schlechter → **Val-Verlust unter TF1 taugt nicht zur Modellauswahl**.
- Gleiches Muster wie (c)-TF1 und D-TF1: beste Suffixgüte, schwächeres Optionssignal (Korrelation der Optionen 0,12–0,15
  statt 0,6 → gemeinsame Zufallszahlen wirken kaum).

## 2026-11-16: Modellvergleich und Diagnose (`modellvergleich_20261116/`)

- Simulator-Wahrheit (RCT): Konzept annehmen +2,79, nach Vervollständigung +2,40, Nachlegen senden +2,11 (1. Besuch; mit Bank
  danach +1,55) bzw. +0,42 (später), Leads zurückziehen +1,32 Tage.
- Kein Modell erinnert sich an den Lead beim ersten O_Sent (außer ZZ teilweise, s. o.); D/(c) haben das richtige Vorzeichen bei
  Leads nur über übertriebene Vervollständigungsschleifen. OE bildet die frühe Phase realistisch ab und verpasst die späte Wartezeit.
- Nachlegen: Modelle verschicken nach einem zusätzlichen Angebot selten beide Angebote (OE 20 %, (c) 25 %, D 31 %, echt 80 %);
  OE kennt die längere Nachfasszeit bei zwei Angeboten, sie wird nur nicht ausgelöst.
- Stateful D (empirische Abstandstabelle statt Decoder-Zeiten) verliert das Leads-Signal; gemeinsame Zufallszahlen sind dort kaputt.
- 3 × 200-Online-Läufe können Modelle mit < ~1,5 Tagen Unterschied nicht ordnen.

## Ältere Erkenntnisse (vor dem 16.11.)

- Log-Abstände ((a), (b)) explodieren beim Ziehen (gezogene Durchlaufzeit ~40 Tage, SD ~72) → kein Signal.
- Kurzer Decoder (10k-Modelle, Decoder 5) → Restverläufe zu kurz, kein Signal.
- s40 hat gutes Konzept-Signal (90 %), aber Restzeit-Bias +6,4 Tage.
- Zeitklassen ((d), D, OE, (e)): bessere Suffixe ab Schritt 5, aber höheres Rauschen und schwächere Optionskorrelation als (c).
- Durchlaufzeit an den Wahlpunkten ist kaum vorhersagbar (alle Modelle ≈ naive MAE 10–11 Tage; Abbruch AUC ~0,55).

## Offene Hebel (noch nicht umgesetzt)

- ~~PSP-Optionsdifferenz je Punkt poolen~~ – vom Nutzer am 2026-11-17 gestrichen, nicht weiterverfolgen.
- `first_only` beim Nachlegen (spätere Besuche folgen der Bank).
- Online-Vergleich mit X-Learner im korrigierten Simulator ergänzen.
