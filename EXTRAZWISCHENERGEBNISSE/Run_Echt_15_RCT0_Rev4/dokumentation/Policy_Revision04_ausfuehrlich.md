# Funktionsweise der Unsicherheits-Policy – Revision 04
Erstellt: 14. Dezember 2026. Grundlage: lokale Quelltexte und gespeicherte Laufartefakte.


---

## 1. Wie die Policy entscheidet

CV4Policy · Unsicherheitsbewertung · Risikomaß · Conformance-Nebenbedingung

Die in Run_Echt_15_RCT0_Rev4 ausgewertete Policy ist die CV/ERM-Policy Revision 04. Sie vergleicht mögliche Fortsetzungen eines laufenden Falls und bevorzugt die zeitbeste Option, solange deren bewertete Conformance-Abweichungen eine historische Grenze nicht überschreiten.

| Pro Entscheidung | Entscheidungspunkte | Online-Auswertung |
| --- | --- | --- |
| 300 Suffixe je Option / 10 Maskensätze × 30 Ziehungen | 4 Punkte / 8 Optionsnetze | 12 Seeds × 200 Fälle / je ausgewertetem Arm |

### Der Ablauf in einem Absatz

Aus dem beobachteten Prefix erzeugt ein eigenes Netz je Option plausible zukünftige Ereignisse und Zeiten. Die Policy misst Restzeit und Abweichungen vom Soll-Prozess, zerlegt ihre Streuung in einen Prozess- und einen Modellanteil und prüft, welche Ziele ausreichend sicher vergleichbar sind. Für jedes Ziel bewertet sie eine Option entweder mit dem Mittelwert oder mit dem entropischen Risikomaß. Danach entscheidet die Regel aus Revision 04. Bei Enthaltung setzt die normale Bankentscheidung des Simulators den Fall fort.

### Was dieses Dokument belegt

Die Beschreibung ist auf den gespeicherten Ergebnissen, Konfigurationen und Quellcode-Snapshots aufgebaut. Sie enthält die exakten Schwellen, vollständige Entscheidungsfälle, zwei ausführliche Beispiele aus dem Audit sowie die Einordnung der P90-, P80- und P70-Ergebnisse und der beiden reinen Vergleichsvarianten.

Stand der zugrunde liegenden Ergebnisse: 9. Dezember 2026. Dokumentation: 14. Dezember 2026. Die Ergebnisse wurden nicht neu simuliert; die Zahlen und ausgewählte Rohziehungen wurden nachgerechnet. Quellen: [Q1–Q13].


---

## 2. Inhalt und Lesepfad

| Seite | Inhalt |
| --- | --- |
| 3 | Eindeutige Zuordnung zum Ergebnisordner |
| 4 | Eingaben, Entscheidungspunkte und Optionsnetze |
| 5 | Suffix-Sampling und gemeinsame Zufallszahlen |
| 6 | Restzeit und Conformance als Zielgrößen |
| 7 | Zerlegung der Unsicherheit |
| 8 | Kalibrierung der Sicherheitsschwellen |
| 9 | Mittelwert oder entropisches Risikomaß |
| 10 | Historische Schwellen und die Varianten P90/P80/P70 |
| 11 | Vollständige Entscheidungsregel und Gleichstände |
| 12 | Ablaufdiagramm und Pseudocode |
| 13–14 | Zwei echte Entscheidungen Schritt für Schritt |
| 15 | Nur ein sicheres Ziel, Enthaltung und Bankrückfall |
| 16 | Simulationsdesign und Auswertungskennzahlen |
| 17–18 | Ergebnisse und grafische Einordnung |
| 19 | Was das Entscheidungs-Audit zeigt |
| 20 | Die reinen Zeit- und Conformance-Varianten |
| 21 | Aussagekraft und Grenzen |
| 22 | Quellcode-Aufrufkette und Nachvollziehbarkeit |
| 23–24 | Quellenverzeichnis und Prüfnachweis |

Lesepfad: Für die Grundidee zuerst Seiten 3–6 und 11–14 lesen. Die mathematischen Details stehen auf Seiten 7–10, die Ergebnisinterpretation auf Seiten 16–21. Die Quellenverweise [Q…] sind am Ende aufgelöst.


---

## 3. Welche Policy ist gemeint?

Der angegebene Ergebnisordner enthält exportierte Tabellen und Bilder. Die zugrunde liegenden Online-Läufe liegen unter prescriptive/policies/uncertainty_policy/results/. Die Zuordnung ist im Exportskript bilder_rev4.py und in vergleich4.py nachvollziehbar. [Q1, Q2]

| Zeile im Export | Gespeicherter Lauf unter uncertainty_policy/results/ |
| --- | --- |
| P90 | cv4_c90_12seeds_20261208 |
| P80 | cv4_c80_12seeds_20261208 |
| P70 | cv4_c70_12seeds_20261208 |
| Nur D | cvd_12seeds_20261209 |
| Nur T | cvt_12seeds_20261209 |

### Maßgebliche Implementierung

Die Hauptregel steht in cv4_policy.py: CV4Policy.choose → decide_r4 → choose_r4. Die Kennzahlen werden aus cv2_policy.py importiert. Das erklärt den Dateinamen „cv2“ in der Aufrufkette: Revision 04 verwendet daraus die gemeinsame Statistik und den Optionssampler, aber ihre eigene Entscheidungsregel. [Q3, Q4]

Die Klasse UncertaintyPolicy in policy.py gehört zu einem älteren Verfahren im selben Paket. Für diesen Ergebnisordner beschreibt CV4Policy die tatsächlich verwendete Regel. Die späteren v5-Läufe mit elf Netzen und BPIC17_ToBe_angepasst.bpmn sind eigenständige Experimente. Hier gelten acht olsv-Netze, der Simulator-Aufbau F und BPIC17_ToBe_bank.bpmn. [Q2, Q5, Q6]

### Quellstand überprüft

Für den P90-Hauptlauf wurden alle 19 Einträge aus manifest.json per SHA-256 gegen source_snapshot/ und die aktuellen Dateien geprüft: alle stimmen überein. Das gespeicherte status.json meldet einen vollständig beendeten Lauf ohne Quelländerungen während der Ausführung. [Q2]

Die Bezeichnung „Run_Echt_15_RCT0_Rev4“ wird als Ordnername übernommen. Die technische Zuordnung erfolgt über Manifest, Checkpoint und Exportskript; aus „15“ wird keine zusätzliche Trainingskonfiguration abgeleitet.


---

## 4. Eingaben und Entscheidungspunkte

Die Engine ruft choose(point, case, options, time, engine) auf. Der Prefix enthält die bisher beobachteten Events bis einschließlich des Entscheidungsereignisses. Die Policy erhält die aktuell zulässigen Optionen, den Zeitpunkt und den Fallkontext. Sie wählt eine angebotene Option oder gibt None zurück. [Q3, Q5]

| Punkt / Auslöser | Optionen des ausgewerteten Laufs |
| --- | --- |
| angebot_nachlegen / O_Created|complete | O_Sent (mail and online) / O_Create Offer |
| annehmen_bei_konzept / A_Concept|complete | W_Complete application|start / A_Accepted |
| annehmen_nach_vervollstaendigung / W_Complete application|suspend | W_Complete application|resume / A_Accepted |
| handle_leads / W_Handle leads|schedule | W_Handle leads|withdraw / W_Handle leads|start |

### Vier Punkte, acht getrennte Netze

Die olsv-Hülle enthält für jedes Paar aus Wahlpunkt und Option ein eigenes probabilistisches Suffixnetz. Bei zwei Optionen je Punkt ergeben sich acht Netze. Es handelt sich um einen T-Learner-Aufbau: Die Prognose für „annehmen“ stammt aus einem anderen Netz als die Prognose für „weiter bearbeiten“. Die Netze wurden auf dem echten BPIC17-Log aufgebaut, warm vom ZZ-TF1-Modell gestartet und mit Suffix-Verlust trainiert. Die Policy aktualisiert ihre Gewichte im Online-Lauf nicht. [Q5, Q6]

Der Katalog enthält weitere mögliche Interventionen; für diesen Lauf sind die oben genannten vier Kontrollflusspunkte aktiv. Mitarbeiter werden im Aufbau F zufällig zugeteilt. Am Punkt angebot_nachlegen greift die Policy nur beim ersten Besuch eines Falls ein. An den anderen drei Punkten sind wiederholte Entscheidungen möglich. [Q2, Q5, Q10]

Die sichtbaren Optionsnamen im Audit können den Lifecycle „complete“ weglassen; intern verwendet die Netzzuordnung normalisierte Tokens mit Aktivität und Lifecycle.


---

## 5. Wie die Suffixe entstehen

### 300 Fortsetzungen pro Option

Der Optionssampler zieht K = 10 Gruppen mit je J = 30 Prozessfortsetzungen. Das ergibt je Option eine 10×30-Matrix für Restzeiten T und für Abweichungen D. Bei den zwei zulässigen Optionen eines Punkts werden insgesamt 600 Netzsuffixe ausgewertet. K bezeichnet Maskensätze und nicht die Zahl der acht trainierten Optionsnetze. [Q4–Q6]

Die Option wird als zusätzliches letztes Encoder-Event behandelt. Zuerst wird ihr Zeitabstand gezogen, danach wird der Prefix einschließlich Optionsereignis kodiert und der restliche Suffix erzeugt. Das erste Event des Suffixes muss der betrachteten Option entsprechen; dies prüft der Sampler ausdrücklich. [Q6]

### Feste Masken und keyed noise

Innerhalb einer Gruppe bleibt die Encoder-Dropout-Maske für ihre 30 Ziehungen gleich. Zwischen den zehn Gruppen variiert diese Maske. Zusätzlich gibt es je Entscheidung genau eine gemeinsame Decoder-Maske, die über alle Gruppen, Positionen, Ziehungen und Optionen festgehalten wird. Die über Gruppen gemessene epistemische Streuung entsteht damit aus dem Encoder, bedingt auf diese Decoder-Maske. [Q6, Q7]

Alle Optionen einer Entscheidung erhalten dieselbe Saat und korrespondierende Zufallszahlen für die Prozessziehung („keyed noise“). Das koppelt ihre Prognosen und erleichtert den Vergleich. Es macht die Optionsnetze weder identisch noch zu unabhängigen Wiederholungen eines vollständigen Bayes-Modells.

### Horizont und Zukunftsverhalten

Eine Fortsetzung ist auf höchstens 100 Events einschließlich der Option begrenzt. Wird bis dahin kein EOS erreicht, wird der gezogene Suffix trotzdem bewertet und als gekürzt markiert. Die Zukunft hinter der aktuellen Option folgt der gelernten Fortsetzung des echten Logs. Die aktuelle Online-Policy wird innerhalb dieser Suffixe nicht an jedem späteren Wahlpunkt erneut ausgeführt. [Q5, Q6]

Der verwendete Sampler kommt aus option_sampler_class() in cv2_policy.py. Er übernimmt die olsv-Ziehung, erzeugt hier aber keine zusätzliche Bankmischung.


---

## 6. Was T und D genau messen

### T: vorhergesagte Restzeit ab der Entscheidung

Formel: T_kj(a) = Summe der auf [0, c_e] begrenzten Zeitabstände des Suffixes, in Tagen.

Gezählt werden die Suffix-Abstände einschließlich des Abstands bis zum Optionsereignis. Jeder Abstand wird in Tage umgerechnet und beim größten im echten Trainingslog beobachteten Abstand für diesen Eventtyp gedeckelt. Unbekannte Typen verwenden den globalen Deckel von etwa 136,126 Tagen. Die Deckel betreffen die Bewertung; sie werden nicht in die weitere Netzgenerierung zurückgespeist. T_raw hält zusätzlich die Summe ohne obere Deckel fest. [Q6, Q9]

### D: Alignment-Abweichungen des gesamten Falls

Für jeden gezogenen Suffix wird der beobachtete Prefix vorangestellt. Der vollständige Verlauf wird auf die Aktivitätsebene projiziert: A_* und O_* werden mit Lifecycle complete, W_* mit Lifecycle start übernommen. Andere Lifecycle-Ereignisse und Sondertokens fallen heraus. Der Verlauf wird gegen BPIC17_ToBe_bank.bpmn optimal ausgerichtet. [Q6, Q8]

Formel: D_kj(a) = Alignmentkosten(Prefix + Suffix_kj(a)) // 10000.

Ein sichtbarer Log- oder Modellzug kostet standardmäßig 10.000, ein stiller Modellübergang 1. Die Ganzzahldivision liefert die verwendete Abweichungszahl. Verwendet wird der exakte Dijkstra-Algorithmus ohne Heuristik. Für eine Spur gilt ein Zeitlimit von 120 Sekunden; ein Überschreiten wird zum Ziehfehler. [Q8]

D ist weder ausschließlich die Zahl neuer Fehler ab jetzt noch eine Konformitätswahrscheinlichkeit. Bereits beobachtete Abweichungen wirken über den Prefix mit. In der Online-Auswertung bedeutet „konform“: D = 0.


---

## 7. Wie Unsicherheit zerlegt wird

Für eine Option und ein Ziel Y ∈ {T, D} liegen Werte Y_kj vor. k indiziert die zehn Encoder-Maskensätze, j die 30 Prozessziehungen darunter. components() berechnet folgende Stichprobenkennzahlen mit ddof = 1. [Q4]

Formel: m_k = Mittel der J Ziehungen unter Maske k; μ = Gesamtmittel.

Formel: U_alea = mittlere Varianz innerhalb der Gruppen; U_epi,obs = Varianz der Gruppenmittel.

Formel: U_epi,corr = max(0, U_epi,obs − U_alea/J).

Die Gruppenmittel streuen auch wegen der endlichen 30 Prozessziehungen. Der Abzug U_alea/J korrigiert diesen Monte-Carlo-Anteil. Ein negativer Schätzwert wird auf null gesetzt. Null bedeutet deshalb, dass nach dieser Korrektur kein positiver Modellanteil übrig bleibt; es belegt keine fehlerfreie Prognose.

Formel: S_T = korrigierte epistemische Standardabweichung / |mittlere Restzeit|; S_D = korrigierte epistemische Standardabweichung von D.

Zeit wird relativ zur mittleren Restzeit beurteilt, Conformance in absoluten Abweichungseinheiten. Im Code ist S_T = 0 gesetzt, falls μ_T = 0. Die Option gilt für ein Ziel als sicher, wenn S_T ≤ τ_T bzw. S_D ≤ τ_D ist.

Die Bezeichnung „sicher“ ist hier ein technisches Filterprädikat. Bewertet wird die Stabilität des verwendeten Prognoseverfahrens, einschließlich seiner festgelegten Maskenarchitektur.


---

## 8. Woher die Sicherheitsschwellen kommen

Revision 04 übernimmt die Kalibrierung aus der Vorbereitung von Revision 03, mit demselben Bank-Soll-Modell wie im Online-Lauf. Die Werte werden vor dem Lauf eingefroren. [Q2, Q9]

| Parameter | Gespeicherter Wert | Bedeutung |
| --- | --- | --- |
| τ_T | 0,140547299 | Grenze für relative epistemische Zeitstreuung |
| τ_D | 0,432161693 | Grenze für absolute epistemische D-Streuung |
| Referenzziehungen | 50 × 100 je Option | Zusätzliche Maskengruppen; gekoppelte Prozesszufallszahlen |
| Toleranz / Ziel | T: ±10 %; D: ±0,25 / Zielabdeckung 75 % | Streuung der Referenz-Gruppenmittel um ihr Gesamtmittel |

### Verfahren

Es gibt 200 historische Entscheidungen mit Referenzziehungen, je 50 an einem Punkt. Die Rollen trennen 120 Kalibrier- und 80 Validierungsentscheidungen; mit zwei Optionen entstehen 240 bzw. 160 Optionsbewertungen. Die produktive Schätzung verwendet 10×30 Ziehungen. Die größere Referenz verwendet weitere 50 Maskengruppen mit je 100 inneren Ziehungen.

Für jede Option wird die Abdeckung C als Anteil der 50 Referenz-Gruppenmittel im Toleranzband um das Referenz-Gesamtmittel gemessen. choose_tau() nimmt die größte beobachtete S-Schwelle, für die die mittlere Abdeckung der akzeptierten Kalibrieroptionen mindestens 0,75 beträgt. Die Validierung prüft diese festgehaltene Schwelle. Split-Half-Kennzahlen dienen der Rauschdiagnose. [Q9]

| Ziel | Validierung: akzeptiert | Mittlere Abdeckung akzeptierter Optionen |
| --- | --- | --- |
| T | 99,375 % | 99,912 % |
| D | 100,000 % | 99,600 % |

Diese Abdeckung vergleicht Modellziehungen mit einer größeren Modellreferenz. Sie ist keine Validierung gegen die tatsächlich eingetretenen Outcomes und keine Garantie, dass jede einzelne Entscheidung eine 75-%-Sicherheitswahrscheinlichkeit besitzt. Die zusätzlichen 1.000 „kritisch“-Entscheidungen in kalibrierung.json gehören zur früheren Revision-03-Analyse; deren q_crit wird von Revision 04 nicht benutzt.


---

## 9. Mittelwert oder entropisches Risikomaß

Für jede Option und jedes Ziel berechnet summarize_option() ein historisch ausgelöstes Risikomaß. Die 300 Werte werden hierfür gemeinsam betrachtet. P90 ist das empirische Invers-CDF-Quantil mit Rang ceil(0,9×300) = 270, also der 270. sortierte Wert. [Q4]

Formel: ERM_(γ,s)(Y) = (s/γ) · log(Mittel(exp(γ·Y/s))); N = KJ = 300.

γ = 0,2 ist positiv. Hohe Verluste erhalten dadurch mehr Gewicht als im einfachen Mittelwert. Die Implementierung nutzt logsumexp zur numerisch stabilen Berechnung. Für T gilt s_T = 21,916021790 Tage, die mittlere historische Restzeit beim ersten Besuch je Fall und Kontrollflusspunkt. Für D gilt s_D = 1. Der resultierende Wert hat wieder die Einheit des Ziels. [Q4, Q6, Q9]

Formel: Wenn P90(Y_a) > q_Y,hist(p): V_Y(a) = ERM(Y_a); andernfalls V_Y(a) = μ_Y(a).

### Auslösen und Entscheiden sind verschiedene Schritte

Die historische P90-Schwelle entscheidet nur darüber, ob für diese Option und dieses Ziel der Mittelwert oder ERM verwendet wird. Sie vergleicht nicht unmittelbar die Optionen. Ein Gleichstand mit der historischen Schwelle aktiviert ERM nicht: Der Code verlangt strikt „>“. Zwei Optionen derselben Entscheidung können deshalb unterschiedliche Bewertungsmethoden verwenden.

Die epistemische Prüfung und der ERM-Schalter haben verschiedene Aufgaben: Die erste fragt, ob ein Ziel ausreichend stabil beurteilt werden kann. Der zweite bewertet die verlustreiche Seite der prognostizierten Verteilung stärker. ERM wird über alle gezogenen Werte berechnet; seine Bezeichnung als aleatorische Bewertung bedeutet keine zusätzliche rechnerische Isolation eines rein aleatorischen Arrays.

ERM bezeichnet hier das entropische Risikomaß, nicht „Empirical Risk Minimization“. Die Policy minimiert V_T bzw. V_D. Sie minimiert in diesem Lauf kein gewichtetes T-plus-D-Gesamtziel.


---

## 10. Drei verschiedene Arten von Schwellen

| Schwelle | Wofür sie verwendet wird | Verhalten über P90/P80/P70 |
| --- | --- | --- |
| τ_T und τ_D | Epistemische Entscheidungsberechtigung | Unverändert |
| q_T,hist und q_D,hist | ERM-Schalter je Option und Ziel | Unverändert; immer historisches P90 |
| q_constraint | Nebenbedingung der zeitbesten Option | P90 → 2; P80 → 1; P70 → 0 |

### Eingefrorene historische Referenzwerte

| Punkt | Trainingsbesuche | q_T,hist (Tage) | q_D,hist |
| --- | --- | --- | --- |
| Nachlegen | 24464 | 30,954770 | 2 |
| Konzept | 13566 | 35,805855 | 2 |
| Nach Vervollständigung | 25648 | 36,527284 | 2 |
| Leads | 16357 | 36,298824 | 2 |

Die Historie stammt aus den Trainingsbesuchen des echten Logs; die 6.301 zurückgehaltenen Testfälle sind ausgeschlossen. T_hist ist die beobachtete Restzeit nach dem Entscheidungsereignis. D_hist ist die Abweichungszahl des vollständigen historischen Falls gegen das Bank-Soll-Modell. Die D-Verteilungen werden je Punkt über Trainingsbesuche gebildet. Bei Punkten mit Wiederholungen kann ein Fall dadurch mehrfach eingehen. [Q9]

Formel: q_constraint(p) = historische D-Abweichungszahl am Rang ceil(r · n_p / 100).

nearest_rank_from_distribution() bestimmt dieses Quantil aus den gespeicherten D-Häufigkeiten. Bei r = 90, 80 und 70 ergeben sich an allen vier Punkten die Werte 2, 1 und 0. Bei P80 und P70 bleibt q_D,hist für den ERM-Schalter weiterhin 2. Eine niedrigere Nebenbedingung ändert also weder die Modelle noch die ERM-Aktivierung. [Q2–Q4]

„Dynamische Nebenbedingung“ bedeutet hier: Die Vorhersage wird bei jedem neuen Prefix geprüft. Die historische Grenze selbst wird während eines Laufs nicht nachgelernt.


---

## 11. Die vollständige Entscheidungsregel

Für ein Ziel müssen alle aktuell zulässigen Optionen sicher sein. Eine unsichere Option entzieht der Policy das Recht, dieses Ziel für die Wahl zu verwenden. Es werden nicht bloß unsichere Optionen aus der Kandidatenliste entfernt. [Q3]

Formel: can_T = alle Optionen sicher bei T; can_D = alle Optionen sicher bei D.

| can_T | can_D | Modus | Wahl |
| --- | --- | --- | --- |
| ja | ja | T_with_D_constraint | Zeitbeste Option, falls V_D(a_T) ≤ q; sonst D-beste Option |
| ja | nein | T_only | Kleinstes V_T; keine D-Nebenbedingung |
| nein | ja | D_only | Kleinstes V_D |
| nein | nein | abstain | None; Bankentscheidung bleibt bestehen |

### Beide Ziele beurteilbar

Zuerst wird a_T mit dem kleinsten V_T ermittelt. Bei einem exakten Gleichstand entscheidet das kleinere V_D. Parallel wird a_D mit dem kleinsten V_D ermittelt; hier löst das kleinere V_T einen Gleichstand. Ist V_D(a_T) ≤ q_constraint, wird a_T gewählt. Andernfalls wird a_D gewählt. Ein verbleibender Gleichstand führt zur Bank. [Q3]

### Die Nebenbedingung ist keine harte Machbarkeitsgarantie

Nach einem Verstoß wird die D-beste Option gewählt, auch wenn deren V_D ebenfalls über q liegt. Es folgt kein zweiter Grenztest und kein zwingender Rückfall zur Bank. In den Modi T_only und D_only ist jeweils nur das eine Ziel entscheidungsberechtigt; ein Gleichstand darin wird nicht mit dem unsicheren anderen Ziel aufgelöst.

Gleichstände werden mit exakter numerischer Gleichheit geprüft; eine Epsilon-Toleranz ist in choose_r4 nicht vorgesehen. „Zeitbeste“ und „D-beste“ beziehen sich stets auf V, also auf Mittelwert oder ERM je nach Schalter.


---

## 12. Vom Prefix zur ausgeführten Option

Ablaufdiagramm: Prefix → Optionssuffixe → Kennzahlen und V → can_T/can_D → einer der vier Modi.

```text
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
```

Vereinfachter Pseudocode; die Behandlung unaufgelöster Gleichstände, Ziehfehler und Besuchsregeln steht auf Seiten 11 und 15. Die Bankwahl wird erst nach der internen Entscheidung fürs Audit gelesen. [Q3, Q4]


---

## 13. Audit-Beispiel 1: Die Zeitoption bleibt

Originalentscheidung: Seed 0, Application_703, Punkt annehmen_bei_konzept, erster Besuch, raw_index = 2. Zwei Optionen: regulär weiterbearbeiten oder direkt A_Accepted. Alle folgenden Zahlen stammen aus dem gespeicherten Audit; die Rohmatrizen wurden nachgerechnet. [Q11]

| Option | μ_T (d) | V_T (d) | μ_D | V_D | S_D |
| --- | --- | --- | --- | --- | --- |
| Weiterbearbeiten | 21,129 | 21,836 | 0,833 | 1,130 | 0,120 |
| Direkt annehmen | 19,473 | 20,126 | 1,483 | 1,882 | 0,151 |

### 1. Beide Ziele dürfen entscheiden

S_T ist für beide Optionen nach der Varianzkorrektur 0. S_D beträgt 0,120 bzw. 0,151. Damit liegen alle vier Sicherheitswerte unter τ_T = 0,140547 und τ_D = 0,432162. Es gilt can_T = can_D = wahr; der Modus ist T_with_D_constraint.

### 2. ERM wird für beide Ziele und beide Optionen aktiv

Die P90-Restzeiten betragen 38,156 bzw. 35,935 Tage und überschreiten q_T,hist = 35,805855. Die P90-Abweichungen betragen 3 bzw. 4 und überschreiten q_D,hist = 2. Deshalb vergleicht die Policy hier durchgängig ERM-Werte, nicht die reinen Mittelwerte.

### 3. Die schnellere Option erfüllt die Nebenbedingung

A_Accepted hat mit V_T = 20,126 Tagen den kleineren Zeitwert. Ihr D-Wert beträgt V_D = 1,882 ≤ 2. Die Policy wählt A_Accepted, obwohl Weiterbearbeiten den kleineren D-Wert von 1,130 besitzt. Der Grund im Audit lautet time_constraint_ok.

Die Bank hatte für dieselbe Entscheidung Weiterbearbeiten gezogen. Hier gilt somit OVERRIDE und changed_simulator_choice = wahr. Der prognostizierte Zeitunterschied der V-Werte beträgt rund 1,710 Tage; er ist eine Modellbewertung, kein bereits gemessener Vorteil dieses Einzelfalls.

Gleiche gespeicherte Ziehungen, hypothetisch q = 1: Die Policy würde Weiterbearbeiten wählen, obwohl dessen V_D = 1,130 ebenfalls über 1 liegt. Das illustriert den fehlenden zweiten Grenztest. Dies ist eine Rechnung mit denselben Ziehungen und kein nachträglicher P80-Online-Lauf.


---

## 14. Audit-Beispiel 2: Conformance entscheidet

Originalentscheidung: Seed 0, Application_709, Punkt annehmen_bei_konzept, erster Besuch, raw_index = 11. Auch hier sind beide Ziele für alle Optionen epistemisch sicher. [Q11]

| Option | μ_T (d) | V_T (d) | μ_D | V_D |
| --- | --- | --- | --- | --- |
| Weiterbearbeiten | 24,859 | 25,789 | 1,160 | 1,555 |
| Direkt annehmen | 22,842 | 23,805 | 1,850 | 2,297 |

### Die Rechnung der Unsicherheit für T bei A_Accepted

Formel: U_epi,corr,T = 8,796277 − 198,185208/30 = 2,190103.

Formel: S_T = sqrt(2,190103) / 22,842497 = 0,064787 < τ_T.

Für D derselben Option ergibt sich U_epi,corr,D = 0,133395 − 3,669770/30 = 0,011069; S_D = 0,105211 < τ_D. Die Option ist damit in beiden Zielen „sicher“ im Sinn des Filters.

### Warum trotz kleinerem D-Mittelwert als 2 nicht angenommen wird

A_Accepted ist zeitbest: V_T = 23,805 < 25,789 Tage. Die P90-Abweichung ist aber 5 > q_D,hist = 2, sodass ERM aktiv ist. Obwohl μ_D = 1,850 < 2 gilt, liegt der maßgebliche Wert V_D = 2,297 über der Nebenbedingung. Die Policy wählt deshalb Weiterbearbeiten mit V_D = 1,555. Der Grund lautet constraint_violated, das aktive Ziel D.

Die Bank hatte ebenfalls Weiterbearbeiten gezogen. Das Audit kennzeichnet die Auswahl als OVERRIDE, weil die Policy eine explizite Option zurückgibt. changed_simulator_choice ist trotzdem falsch: Die tatsächlich ausgeführte Option ändert sich hier nicht.


---

## 15. Ein sicheres Ziel und der Bankrückfall

### Echtes Beispiel: Nur D ist sicher

Application_806, Seed 0, raw_index = 197: Bei Weiterbearbeiten beträgt S_T = 0,151495 und liegt über τ_T = 0,140547. Damit ist can_T falsch, obwohl die andere Option bei T sicher ist. Beide Optionen sind bei D sicher. Der Modus D_only wählt Weiterbearbeiten mit V_D = 1,173 gegenüber 2,410 für A_Accepted. Das Zeitkriterium ist nicht entscheidungsberechtigt. [Q11]

### Echtes Beispiel: Nur T ist sicher

Application_741, Seed 0, raw_index = 68: S_D von A_Accepted beträgt 0,475670 und überschreitet τ_D = 0,432162. Bei T sind beide Optionen sicher. Der Modus T_only wählt A_Accepted mit V_T = 20,201 gegenüber 22,427 Tagen. Die D-Nebenbedingung wird nicht geprüft, obwohl der auditierte V_D-Wert von A_Accepted mit 2,175 über q = 2 liegt. [Q11]

### Wann None zurückgegeben wird

| Situation | Verhalten |
| --- | --- |
| Kein Ziel für alle Optionen sicher | epistemic_abstention; die gezogene Bankwahl bleibt |
| Gleichstand nach erlaubtem Sekundärkriterium | tie; die gezogene Bankwahl bleibt |
| Zieh- oder Alignmentfehler | sampling_failed; Bankrückfall; fünf Ziehfehler in Folge brechen den Lauf ab |
| Wiederbesuch bei angebot_nachlegen | Kein erneutes Eingreifen; repeated_point_fallback |
| Unbekannter Punkt / kein Kontrollfluss / weniger als 2 Optionen | Kein Policy-Vergleich; normale Engine-Entscheidung |

Im P90-Hauptlauf gab es 6.331 bewertete Entscheidungen, davon 2 epistemische Enthaltungen, keinen Gleichstand und keinen Ziehfehler. Besuchs- und Einzeloptionsrückfälle werden vor dem Zähler evaluated_decisions behandelt und sind daher nicht in dessen Nenner enthalten. [Q2, Q3, Q10]


---

## 16. Wie die Ergebnisse gemessen wurden

### Online-Simulator mit Ressourcenwechselwirkungen

Die acht auf dem echten Log aufgebauten Netze werden online im BPIC17-Simulator ohne künstliche Optionseffekte bewertet. Verwendet wird Aufbau F mit zufälliger Mitarbeiterzuteilung und dem eingefrorenen Katalog aus d_oe_zustand_20261115. Die Prognosen stammen also aus dem echten Log; die Endergebnisse dieser Tabelle stammen aus Simulationen. [Q2, Q5]

Jeder Arm umfasst Seeds 0 bis 11. Pro Seed werden 700 Einlauf-, 200 bewertete und 1.300 Auslauffälle simuliert, insgesamt 2.200. Die Policy greift nur für die 200 bewerteten Fälle ein. Damit hat jeder ausgewertete Arm 2.400 bewertete Fälle. Die Bankereignisse stammen aus dem vorhandenen Referenzlauf mit gleichem Seed und werden gegen dasselbe Bank-Soll-Modell neu bewertet. [Q2, Q5, Q9]

### Drei getrennte Ergebnisgrößen

| Kennzahl | Definition und Vorzeichen |
| --- | --- |
| Zeitvorteil in Tagen | Durchlaufzeit Bank − Durchlaufzeit Policy; positiv bedeutet schneller |
| Δ Abweichungen je Fall | D Policy − D Bank; negativ bedeutet weniger Alignment-Abweichungen |
| Δ Anteil konform in Prozentpunkten | 100 × (Anteil D=0 bei Policy − Anteil D=0 bei Bank) |

Die beobachtete Durchlaufzeit reicht vom ersten bis zum letzten tatsächlichen Event des Falls. Sie wird nicht wie die prognostizierte Restzeit auf historische Eventabstände gedeckelt. Die Fallpaarung prüft Fallnummern, Ankünfte und exogene Fallattribute. [Q12]

Formel: Mittel = Mittel der 12 Seed-Differenzen; SE = Stichproben-SD dieser Differenzen / sqrt(12).

Die ausgewiesenen ±-Werte sind Standardfehler über Seeds, keine 95-%-Konfidenzintervalle. Fälle eines Seeds teilen Ressourcen; sie sind keine 200 unabhängigen Versuchsreplikate. Die folgenden Zahlen wurden mit den gespeicherten summaries und Seed-Ergebnissen abgeglichen.


---

## 17. Ergebnisse des angegebenen Ordners

Die folgende Tabelle übernimmt die Werte aus auswertung_rev4.csv. Alle Arme nutzen dieselbe Bankreferenz mit durchschnittlich 21,251 Tagen, 0,626 Abweichungen je Fall und 72,208 % konformen Fällen. [Q1, Q2]

| Arm | D je Fall | Δ D / ± SE | Zeitvorteil d / ± SE | Konform | Δ konform / pp |
| --- | --- | --- | --- | --- | --- |
| Bank | 0,626 | +0,000 / ± 0,000 | +0,000 / ± 0,000 | 72,21 % | +0,00 |
| Rev. 04 P90 | 0,655 | +0,029 / ± 0,044 | +1,234 / ± 0,487 | 70,21 % | -2,00 |
| Rev. 04 P80 | 0,530 | -0,095 / ± 0,025 | +0,459 / ± 0,391 | 78,25 % | +6,04 |
| Rev. 04 P70 | 0,591 | -0,035 / ± 0,029 | +0,075 / ± 0,427 | 76,71 % | +4,50 |
| Nur D | 0,523 | -0,103 / ± 0,034 | +0,480 / ± 0,466 | 77,17 % | +4,96 |
| Nur T | 0,961 | +0,335 / ± 0,024 | +2,742 / ± 0,473 | 52,46 % | -19,75 |

### Was die drei Revision-04-Varianten zeigen

P90 lässt den schnellsten der drei mittleren Revision-04-Verläufe zu: +1,234 Tage Zeitvorteil, bei +0,029 Abweichungen je Fall und −2,00 Prozentpunkten Konformität. P80 erreicht im beobachteten Mittel +0,459 Tage Zeitvorteil, −0,095 Abweichungen und +6,04 Prozentpunkte. P70 liegt bei +0,075 Tagen, −0,035 Abweichungen und +4,50 Prozentpunkten.

Der Export hebt P80 als bestes Revision-04-Ergebnis hervor. Das bezieht sich auf den beobachteten Kompromiss dieser ausgewerteten Varianten. Die Resultate belegen keine allgemeine Optimalität von P80 und keine gesicherte Zeitverbesserung allein aus dem positiven Mittelwert. Für P80 ist der Zeit-Standardfehler mit 0,391 Tagen groß gegenüber dem mittleren Vorteil.

Die Bankzeile hat null Differenz und null Differenz-SE, weil sie gegen sich selbst verglichen wird. Das bedeutet nicht, dass die Bankdurchlaufzeiten oder die Konformität keine Streuung hätten.


---

## 18. Die beobachtete Abwägung

Weniger Abweichungen liegt weiter links; ein größerer Zeitvorteil liegt weiter oben.

Die Fehlerbalken zeigen ±1 Standardfehler über zwölf Seeds, für beide Differenzgrößen getrennt. Ihre gemeinsame Darstellung bildet kein simultanes Konfidenzgebiet. Die Grafik wurde direkt aus dem angegebenen Ergebnis-CSV neu erstellt. [Q1]

Ein kleineres q_constraint bewirkt nicht automatisch monoton bessere Endergebnisse. P70 ist strenger als P80, erreicht hier aber einen höheren mittleren D-Wert. Die Wahl verändert den späteren Fallpfad, erneute Entscheidungssituationen und die gemeinsame Ressourcennutzung. Zudem beruhen spätere Prognosen auf anderen Prefixen und neuen Ziehungen.

Grafik: Scatterplot von ΔD und Zeitvorteil, mit marginalen ±1-SE-Balken für alle sechs Arme.


---

## 19. Was das Audit über die Entscheidungen zeigt

Die Modusanteile beziehen sich auf alle bewerteten Entscheidungen. Ein großer Anteil T_with_D_constraint bedeutet, dass beide Ziele beurteilbar sind. Er bedeutet nicht, dass am Ende stets die Zeitoption gewählt wurde. [Q2, Q3]

| Arm | Entschei- / dungen | Beide Ziele / beurteilbar | NB verletzt / von geprüft | D aktiv | Bankwahl / geändert |
| --- | --- | --- | --- | --- | --- |
| P90 | 6331 | 97,3 % | 19,7 % | 20,8 % | 27,6 % |
| P80 | 6644 | 97,6 % | 71,2 % | 70,9 % | 31,1 % |
| P70 | 6703 | 97,3 % | 100,0 % | 98,8 % | 31,4 % |

### P90: Welche Punkte bremsen die Zeitoption?

| Punkt | Entschei- / dungen | NB verletzt | Regeloption / ausgeführt | Bank hätte / sie gezogen |
| --- | --- | --- | --- | --- |
| Nachlegen | 2329 | 5,7 % | 100,0 % | 92,4 % |
| Konzept | 1412 | 64,0 % | 36,0 % | 5,2 % |
| Nach Vervollständigung | 1131 | 11,8 % | 87,6 % | 26,7 % |
| Leads | 1459 | 5,3 % | 95,1 % | 79,4 % |

„Regeloption“ bezeichnet senden beim Nachlegen, A_Accepted am Konzept und nach Vervollständigung sowie withdraw bei Leads. Vor allem am Konzept bremst P90: Bei 64 % der dort geprüften Entscheidungen verletzt die zeitbeste Option die Grenze. A_Accepted wird deshalb nur in rund 36 % ausgeführt. [Q1]

Für P90 lautet die gesamte Override-Rate 99,97 %, die tatsächlich geänderte Bankwahl aber 27,61 %. Explizit eine Option auszuwählen zählt als Override, auch wenn die Bank dieselbe Option gezogen hat. Der ERM-Schalter ist bei 90,82 % der Optionsbewertungen für T und bei 87,02 % für D aktiv. Das sind Optionsanteile, keine Fallanteile. [Q2]

„NB verletzt“ hat als Nenner nur Entscheidungen mit geprüftem constraint_ok. Die Bankoption im Audit ist die gezogene Option am aktuellen Policy-Prefix. Diese bedingte Vergleichsziehung ist von der vollständigen separaten Banklauf-Trajektorie zu unterscheiden.


---

## 20. Die beiden reinen Vergleichsvarianten

### CVDPolicy: ausschließlich Conformance

CVDPolicy übernimmt Suffixe, Kennzahlen, ERM-Schalter und Besuchsregel. Sind alle Optionen bei D sicher, wählt sie das eindeutige Minimum von V_D. Andernfalls entscheidet die Bank. Ein exakter Gleichstand in V_D führt ebenfalls zur Bank; T wird nur protokolliert und dient nicht als Sekundärkriterium. [Q13]

Der reine D-Arm erreicht im Mittel 0,523 Abweichungen je Fall, 77,17 % konforme Fälle und +0,480 Tage Zeitvorteil gegenüber der Bank. Dass dieser Arm auch etwas schneller ist, liegt am beobachteten Ergebnis seiner Optionsauswahl; Zeit wird in der Regel nicht optimiert.

### CVTPolicy: ausschließlich Zeit

CVTPolicy wählt bei can_T das eindeutige Minimum von V_T. Ist T nicht für alle Optionen sicher oder besteht ein exakter Gleichstand, entscheidet die Bank. D wird nur protokolliert. Der Arm erreicht +2,742 Tage Zeitvorteil, aber 0,961 Abweichungen je Fall und 52,46 % konforme Fälle. [Q1, Q13]

### Warum die Ränder keine exakt identischen Grenzfälle sind

Revision 04 mit q = 0 wählt bei einem positiven V_D der Zeitoption in den beidseitig sicheren Entscheidungen die D-beste Option. Trotzdem ist sie nicht identisch mit CVDPolicy: Revision 04 kann bei nur sicherem T nach Zeit entscheiden und bei D-Gleichstand T als Sekundärkriterium einsetzen. CVDPolicy darf beides nicht. Auch P70 und Nur D haben in den gespeicherten Läufen verschiedene spätere Zustände und Endergebnisse.

Ebenso wäre eine sehr große q-Grenze in Revision 04 kein vollständiger Ersatz für CVTPolicy: Revision 04 entscheidet bei nur sicherem D weiter nach D und verwendet im gemeinsamen Modus D als Zeit-Gleichstandsregel. CVTPolicy verwendet D überhaupt nicht zur Auswahl. Die beiden reinen Arme sind gezielt definierte Vergleichsregeln mit gemeinsamer Prognosemechanik.

In den reinen Armen ist q_constraint zwar in der wiederverwendeten Konfiguration enthalten, wird von choose_d bzw. choose_t jedoch nicht als Nebenbedingung verwendet. [Q13]


---

## 21. Was die Policy leistet – und ihre Grenzen

### Die Regel priorisiert Zeit unter einer prognostischen D-Bremse

Im beidseitig sicheren Modus ist das Standardziel Zeit. Conformance darf die Zeitwahl verwerfen, wenn deren V_D zu hoch liegt. Die Regel verlangt weder einen positiven Modellvorteil gegenüber der Bank noch gleichzeitige Verbesserungen in beiden Zielen. Sie benötigt kein gelerntes Bankmodell und verwendet die Bankziehung nicht zur internen Rangfolge. [Q3]

### Die Nebenbedingung vergleicht absolute Fallniveaus

Geprüft wird V_D(a_T) ≤ q, nicht der Unterschied V_D(a_T) − V_D(a_D) und auch nicht die Differenz gegen die Bank. Bereits angefallene Abweichungen, unterschiedliche Prefixe und verbleibende natürliche Prozessstreuung können deshalb die Prüfung beeinflussen. Die Grenze ist keine Aussage darüber, wie viel zusätzliches Fehlerrisiko genau diese Entscheidung verursacht.

### Modellsicherheit ist keine Prognoserichtigkeit

Der korrigierte Dropout-Wert kann klein sein, obwohl alle Maskensätze einen systematischen Fehler teilen. Die Decoder-Maske bleibt bei der Unsicherheitszerlegung fest. Auch die Kalibrierung gegen größere Modellziehungen prüft Stabilität innerhalb des Modells. Die auf Beobachtungsdaten aufgebauten getrennten Optionsnetze liefern ohne weitere Annahmen keinen Nachweis identifizierter kausaler Optionseffekte. [Q4, Q6, Q7, Q9]

### Ein-Schritt-Bewertung trifft auf pfadabhängige Online-Ausführung

Suffixe nehmen die gelernte Fortsetzung des Logs an. Im echten Online-Lauf trifft die Policy später jedoch erneut Entscheidungen. Horizontbegrenzung und Deckel verändern außerdem die bewerteten Prognosewerte. Die endgültige Durchlaufzeit und das Alignment des tatsächlichen Falls müssen daher separat gemessen werden. Das geschieht in den Ergebnisläufen. [Q5, Q6, Q12]

### Was sich aus den vorliegenden Zahlen ableiten lässt

P80 zeigt in dieser Versuchsserie den günstigsten beobachteten Revision-04-Kompromiss zwischen mittleren Abweichungen und Zeit. Die strengere P70-Grenze verbessert das Gesamtergebnis nicht weiter. Zwölf gepaarte Simulatorseeds quantifizieren die Streuung dieses Experiments; sie ersetzen keine Überprüfung der Policy in einem anderen Prozess oder an realen Eingriffen.


---

## 22. Aufrufkette und gespeicherter Nachweis

```text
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
```

### Welche Dateien welchen Teil belegen

| Artefakt im Laufordner | Praktischer Inhalt |
| --- | --- |
| manifest.json / config.json | Laufparameter, exakte Schwellen, Quellprüfsummen |
| referenz.json / kalibrierung.json | Historische Verteilungen, Deckel, Skala und Sicherheitskalibrierung |
| seedN/online/audit/decisions.json | Optionen, Kennzahlen, Modus, Nebenbedingung und Bankvergleich je Entscheidung |
| audit/draws.npz + draw_index.json | K×J-Rohmatrizen und Zuordnung über raw_index und variant |
| seedN/paired_cases.csv; summary_all.json | Gepaarte Fallwerte; Mittel und SE über die zwölf Seeds |

Die PDF-Erstellung prüft die Original-CSV-Werte gegen die fünf Laufzusammenfassungen und deren zwölf Seed-Ergebnisse. Für die vier verwendeten Audit-Entscheidungen werden Mittelwerte, Varianzanteile, P90 und ERM aus draws.npz neu berechnet. Die fünf ursprünglichen Exportdateien bleiben unverändert.

Dieses Dokument wurde ohne erneutes Modelltraining, ohne Suffix-Neuziehung und ohne neue Online-Simulation erstellt. Die Dokumentation und ihr Erzeugungsskript liegen im Unterordner dokumentation/.


---

## 23. Quellenverzeichnis: Ergebnisse und Regel

Alle Pfade sind relativ zum Repository-Root:

/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription

### [Q1] Exportierte Ergebnisse und ihre Erstellung

EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/auswertung_rev4.csv
EXTRAZWISCHENERGEBNISSE/Run_Echt_15_RCT0_Rev4/entscheidungen_rev4.csv
prescriptive/scripts/results_100k/cv4_revision04_20261208/bilder_rev4.py
prescriptive/scripts/results_100k/cv4_revision04_20261208/vergleich4.py

### [Q2] Exakte Laufkonfiguration und vollständige Zusammenfassungen

prescriptive/policies/uncertainty_policy/results/
Laufunterordner gemäß Seite 3; jeweils manifest.json, config.json, status.json, summary_all.json und seedN/summary.json.

### [Q3] Entscheidungsregel von Revision 04

prescriptive/policies/uncertainty_policy/cv4_policy.py
Zeile 36: CV4Config; 49: nearest_rank_from_distribution; 61: _lexicographic; 71: choose_r4; 108: decide_r4; 125: CV4Policy.

### [Q4] Gemeinsame Statistik und Sampler ohne Bankmischung

prescriptive/policies/uncertainty_policy/cv2_policy.py
Zeile 138: p90; 144: entropic_risk; 149: components; 162: summarize_option; 217: option_sampler_class.

### [Q5] Pipeline und Online-Ausführung

prescriptive/policies/uncertainty_policy/cv4_ol_pipeline.py
Zeile 38: prepare; 105: aggregate.
prescriptive/policies/uncertainty_policy/cv4_ol_run.py
CV4Policy-Aufbau, Simulationsfenster, Score und Audit. Im Hauptlauf: seed0/online/run.json (design).

### [Q6] Optionsnetze, Prognoseaufbau und Zielwertberechnung

prescriptive/policies/uncertainty_policy/cv_option_learner.py
Zeile 116: _prepare_net; OptionLearnerCVSampler, net_for.
prescriptive/policies/uncertainty_policy/cv_encoder.py
Zeile 57: _sample; außerdem real_training_reference für s_T und Eventdeckel.


---

## 24. Quellenverzeichnis: Bewertung und Prüfung

### [Q7] Feste Dropout-Masken

prescriptive/estimators/grouped_dropout.py
Moduldokumentation und Zeile 61: FixedMaskSession; Modus decoder_masks = shared.

### [Q8] Conformance-Projektion und exakte Alignments

prescriptive/policies/konformanz_policy.py
Zeile 42: projektion_events; 47: projektion_tokens; 76: abweichungen. Das verwendete Soll-Modell wird vom Lauf explizit übergeben: process_models/BPIC17_ToBe_bank.bpmn.

### [Q9] Historische Referenz und Kalibrierung

prescriptive/scripts/results_100k/cv3_revision03_20261208/vorbereitung.py
prescriptive/scripts/results_100k/cv3_revision03_20261208/kalibrierung.py
Dort Zeile 186: coverage; 198: choose_tau. Eingefrorene Kopien: referenz.json und kalibrierung.json im Hauptlauf.

### [Q10] Besuchsregel und aktiver Interventionskatalog

prescriptive/policies/uncertainty_policy/policy.py, Zeile 14: _VisitGuard.
Im Hauptlauf: catalog.yaml, Abschnitt bpic17.lauf und die aktivierten Wahlpunkte.

### [Q11] Echte Beispiele und Rohziehungen

Im P90-Hauptlauf: seed0/online/audit/decisions.json, draw_index.json und draws.npz. raw_index: 2 (Application_703), 11 (Application_709), 68 (Application_741), 197 (Application_806).

### [Q12] Messung und gepaarter Vergleich

prescriptive/policies/uncertainty_policy/evaluation.py
Zeile 6: case_metrics; 32: compare. Seed-Aggregation: cv4_ol_pipeline.py, Zeile 105.

### [Q13] Reine Vergleichsvarianten

prescriptive/policies/uncertainty_policy/cvd_policy.py, choose_d / decide_d / CVDPolicy.
prescriptive/policies/uncertainty_policy/cvt_policy.py, choose_t / decide_t / CVTPolicy.

Prüfnachweis: dokumentation/quellen_und_pruefung.json enthält die 19 vollständigen Quellprüfsummen, die Hashes der unveränderten Ergebnisexporte und die vier Original-Auditbeispiele. Der Hauptlauf-Snapshot ist über sein manifest.json an genau diese Quellen gebunden.
