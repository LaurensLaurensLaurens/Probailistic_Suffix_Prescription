# Globale Ressourcenoptimierung mit probabilistischen Suffixen

Umsetzung der Spezifikation v2.2 (12.12.2026) für den BPIC17-Simulator. Der Simulator und der Katalog bleiben unverändert.

**Stand: nur Stufe 1.** Gebaut sind Karte, BILP und die Messung der Abdeckung. Ein Plan wird berechnet und mit dem weiteren Verlauf
verglichen, aber nicht ausgeführt. Es fehlen: die Ausführung im laufenden Simulator (Plan behalten, nachschlagen, neu planen),
die Protokolle je Entscheidung, die Tests T10 bis T12 und der Vergleich mit anderen Policies.

**Ergebnis der Messung** (`results/bericht.md`): Mit der Hüllen-Regel sind nur rund 9 % der Sessions besetzbar, und ein Plan hält 1 bis 2
Anfragen. Auch perfekte Voraussicht spart gegenüber „billigster Freier“ nur 2 bis 4 % der Kosten. Mit weniger Mitarbeitern
wird dieser Spielraum nicht größer (40 % Personal: 2,9 %). Mitarbeiter sind
aber verschieden schnell: Eine Sofortregel „Stundensatz x Tempo“ spart 4 bis 20 %, Vorausplanung bringt darüber hinaus nichts, solange die
exakte Dauer jeder Aufgabe unbekannt ist. Ob Stufe 2 gebaut wird, ist offen.

## Ablauf eines Plans

1. `adapter.snapshot` liest den beobachtbaren Zustand aller aktiven Fälle. Nicht gelesen werden das schon gezogene nächste Event,
   die Ereignis-Warteschlange, der Modellzustand und die Zufallszahlen.
2. `sampler.SuffixSampler` zieht je Fall 100 Suffixe (ZZ-TF1, Epoche 25) mit 10 Events. Sessions, die danach noch offen sind,
   laufen auf demselben Pfad bis zu 40 Events weiter. Suffixe, denen die Uhr schon widerspricht, werden ersetzt. Bis zum nächsten
   Event eines Falls werden seine Suffixe wiederverwendet.
3. `demand.aggregate` fasst je Vorkommen (Fall, Arbeitsschritt, Nummer) zusammen: mindestens 70 von 100 Suffixen, Hülle vom P10 des
   Starts bis zum P90 des Endes, mittlere Dauer.
4. `planner.build_map` ergänzt die zulässigen Mitarbeiter (OrdinoR, mindestens 30 Ausführungen, am P10-Start im Dienst).
5. `bilp.solve` ordnet jeder Session einen Mitarbeiter zu (HiGHS). Überlappende Hüllen verschiedener Fälle schließen sich je
   Mitarbeiter aus. Ist das unlösbar, gilt: erst möglichst viele Sessions besetzen, dann die Kosten minimieren.

## Festlegungen über die Spezifikation hinaus

- **Die Stundensätze sind künstlich** (`rates_bpic17.yaml`: 40, 55 oder 70 € je Stunde). BPIC17 enthält keine Löhne.
  Kosten in Euro sind deshalb keine Aussage über die echte Bank.
- Das BILP formuliert die paarweise Konfliktregel je Zeitpunkt statt je Paar. Das ist gleichwertig und hat weniger Zeilen.
- Ein Fall mit weniger als 100 gültigen Suffixen gilt als degradiert; der Nenner bleibt 100.

## Dateien

| Datei | Inhalt |
|---|---|
| `config.yaml` | Einstellungen; 100 Suffixe, 10 Events, 70 % und P10/P90 gibt die Spezifikation vor, der Rest sind Standardwerte |
| `rates_bpic17.yaml` | künstliche Stundensätze je Mitarbeiter |
| `batch_allocation/` | das Paket (Module siehe oben, Datentypen in `contracts.py`) |
| `measure_coverage.py` | Simulation mit Beobachter, der Pläne baut und wieder verwirft |
| `evaluate_coverage.py` | Auswertung eines oder mehrerer Läufe |
| `check_potential.py` | größtmögliche Ersparnis und Alternative mit Arbeitszeitgrenze, ohne neue Simulation |
| `check_scarcity.py`, `staffing.py` | dieselbe Frage mit weniger Mitarbeitern, in echten Simulationen |
| `check_employee_speed.py` | Tempounterschiede der Mitarbeiter im echten Log und im Simulator |
| `check_speed_planning.py` | Sofortregeln mit Tempo gegen Planung und Optimum, im Nachspiel |
| `check_interval.py` | nötige Breite des Startfensters für 90 % Trefferquote |
| `check_week_forecast.py` | sagt das PSP am Sonntag die W_-Schritte der nächsten Woche voraus, je Fall und 4-Stunden-Schicht (echtes Log) |
| `check_shift_move.py` | dieselbe Vorhersage, Starts außerhalb der Arbeitszeit in die nächste Schicht verschoben |
| `check_window_width.py` | nötige Fensterbreite, damit 90 % der für die Woche vorausgesagten Schritte darin beginnen |
| `check_month_forecast.py` | dieselbe Voraussage für 7, 14, 21 und 30 Tage |
| `check_other_steps.py` | wer A_- und O_-Schritte ausführt und welche davon außerhalb eines W_-Schritts passieren |
| `check_week_bindings.py` | 7-Tage-Voraussage je einzelner Belegung (start/resume), je Schritt und zusammen |
| `check_slot_totals.py` | alle Suffixe aller Fälle in 2-Stunden-Slots gezählt, gegen die wirklichen Starts |
| `check_shift_totals.py` | dasselbe je 4-Stunden-Schicht, aus den 2-Stunden-Slots zusammengefasst |
| `check_clock_input.py` | Was brächten Uhrzeit und Wochentag beim Ziehen? Einfaches Ziehmodell aus dem Log, mit und ohne Uhrzeit |
| `calendar_sampler.py` | Ziehen mit dem PSP mit Kalender-Zeit (Uhrzeit und Wochentag im Zeit-Decoder, `estimators/kalender_zeit.py`) |
| `check_calendar_psp.py` | Auswertung dieses PSP gegen das bisherige: Tag, Schicht, Menge, Restzeit |
| `check_calendar_remaining.py` | Nachprüfung der Restzeit auf anderen Fallwochen, mit Tabelle und Boosting |
| `check_schedule_stability.py` | Ändern sich die Arbeitszeiten der Mitarbeiter im Jahr? Wie verschieden sind sie untereinander? |
| `check_real_shifts.py` | Treffen die Vorhersagen die echten Schichten (Vormittag 7–13, Nachmittag 13–17, Abend 17–21:30, Nacht)? |
| `plan_staff_week.py` | Personaleinsatz der nächsten Woche aus der PSP-Vorhersage: eigene Schichten des Monats, Berechtigungen, wenigste Stunden, Berechtigte anwesend für A_/O_-Aktionen außerhalb der W_-Sessions; gegen perfekte Voraussicht, üblich und Ist |
| `describe_staff_planning.py` | PDF zur Vorgehensweise und zu den Ergebnissen von `plan_staff_week.py` (`results/einsatzplan_aktionen/vorgehen_einsatzplan.pdf`) |
| `simulate_staff_week.py`, `run_staff_sim.py` | dieselben Einsatzpläne im unveränderten Simulator (geschlossene Schleife): Durchlaufzeit, Warten, Stunden; Kontrollen `alle` und `stoerung` |
| `evaluate_staff_sim.py` | Auswertung dieser Läufe (`results/einsatz_sim/auswertung*.csv`) |
| `decompose_staff_sim.py` | zerlegt die Durchlaufzeit dieser Läufe in Warten, Pause, Arbeit und Liegen (braucht `--events`; Läufe: `results/einsatz_sim/abspielen.sh`, Versuch `ersatzperson.sh`) |
| `check_psp_value.py` | PSP gegen Verfahren ohne PSP über alle Zeitraster (1 Stunde bis 4 Wochen) |
| `check_start_error.py` | um wie viele Tage der vorausgesagte nächste Beginn danebenliegt, mit und ohne PSP |
| `check_retrained_nets.py` | sagen die 8 nachtrainierten Optionsnetze (Run_Echt_15_RCT0_Rev4) die Zeiten besser voraus als ihr Ausgangsnetz? |
| `check_shared_budget.py` | gemeinsames Budget an Abweichungen über alle Fälle gegen eine Grenze je Entscheidung, auf gespeicherten Entscheidungen (v5) |
| `check_coupling.py` | Entscheidungen je Tag und gleichzeitig anstehende Fälle, Arbeitsstunden je Option |
| `check_certainty.py` | wo sich das PSP sicher ist (Anteil der Suffixe, Spanne) und ob es dort stimmt, mit Tabelle und Boosting |
| `check_month_week.py` | am Monatsanfang: in welcher der nächsten vier Wochen beginnt der Schritt, PSP gegen Tabelle und Boosting |
| `show_one_week.py` | eine Woche im Detail: Starts je Schritt und 4-Stunden-Schicht, tatsächlich und PSP, alle offenen Fälle |
| `check_time_models.py`, `time_class_sampler.py` | treffen die älteren PSP-Varianten mit Zeitklassen die Starts besser als das jetzige PSP? |
| `check_shift_length.py` | Länge der Schichten, aus den Zeitstempeln der Mitarbeiter abgeleitet |
| `plot_week_days.py` | Diagramm: Starts eines Schritts je Tag in dieser Woche, tatsächlich und PSP |
| `check_size.py` | bis zu wie vielen Fällen die Hüllen-Regel lösbar ist |
| `tests/test_allocation.py` | Tests T02 bis T07, T09, T13, T14 und Vergleich des BILP mit vollständiger Suche |
| `tests/check_sampler.py` | Vergleich des schnellen Samplers mit der ursprünglichen Ziehung |
| `tests/check_calendar_sampler.py` | dasselbe für den Kalender-Sampler |

## Aufrufe

Aus `multi-instance/` (der Ordnername enthält einen Bindestrich, deshalb ist er selbst kein Python-Paket):

```bash
PY=../../../process-simulation-engine/.venv/bin/python
$PY -m unittest discover -s tests
$PY tests/check_sampler.py
$PY -u measure_coverage.py --seed 0 --pair --out results/abdeckung_seed0
$PY evaluate_coverage.py results/abdeckung_seed0 results/abdeckung_seed1 --out results/abdeckung.md
$PY check_potential.py results/abdeckung_seed0
$PY -u check_scarcity.py --seed 0 --out results/knappheit
$PY check_scarcity.py --report --out results/knappheit
$PY check_size.py --out results/groesse.csv
$PY check_employee_speed.py --out results/tempo
$PY -u check_week_forecast.py --out results/woche
$PY check_shift_move.py --out results/woche
$PY check_window_width.py --out results/woche
$PY -u check_month_forecast.py --out results/monat
$PY check_other_steps.py --out results/andere_schritte.csv
$PY check_week_bindings.py --out results/woche/belegungen.csv
$PY check_slot_totals.py --out results/woche
$PY check_shift_totals.py --out results/woche
CUDA_VISIBLE_DEVICES="" $PY -u check_clock_input.py --out results/uhrzeit   # 5 Minuten
bash ../../data/bpic17_psp_kalender_zeit.sh         # Training Kalender-Zeit, 3 Epochen, 75 Minuten, in tmux
bash ../../data/bpic17_psp_kalender_auswertung.sh   # Auswertung, in tmux
$PY -u check_calendar_remaining.py --out results/kalender   # 6 Minuten
CUDA_VISIBLE_DEVICES="" $PY -u check_real_shifts.py --out results/echte_schichten   # 15 Minuten
$PY check_schedule_stability.py --out results/schichten   # Sekunden
$PY -u -W ignore plan_staff_week.py --out results/einsatzplan_aktionen   # 2 h 15 min, in tmux (Ziehen von 300 Suffixen mit GPU einmalig 45 Minuten, danach CPU)
$PY describe_staff_planning.py   # PDF, Sekunden
$PY -u run_staff_sim.py --out results/einsatz_sim --seeds 0 1 --rhos 0.75 1.0 --methods ist ueblich perfekt --parallel 6   # rund 1 h, CPU
$PY -u run_staff_sim.py --out results/einsatz_sim --seeds 0 1 --rhos 0.75 1.0 --methods psp --parallel 1   # 2 h 15 min je Lauf, bis 23 GB GPU-Speicher
$PY -u -W ignore simulate_staff_week.py --method alle --seed 0 --out results/einsatz_sim/s0_alle   # Kontrolle (auch stoerung), 5 min
$PY evaluate_staff_sim.py --runs results/einsatz_sim   # Sekunden
$PY check_psp_value.py --out results/nutzen
$PY check_start_error.py --out results/nutzen/startfehler.csv
$PY check_retrained_nets.py --out results/nachtrainiert   # GPU, 3 Minuten
$PY check_shared_budget.py --truth ../../scripts/results_100k/laurens_1tf1_ep15_20261208/online_gegen_wahrheit.json --out results/budget
$PY check_coupling.py --out results/kopplung
$PY check_certainty.py --out results/sicherheit
$PY check_month_week.py --out results/monat
$PY show_one_week.py --sunday 2016-09-11 --out results/woche_2016-09-11
$PY tests/check_time_class_sampler.py
$PY check_time_models.py --out results/zeitmodelle   # GPU, 20 Minuten
$PY check_shift_length.py --out results/schichten
$PY plot_week_days.py --sunday 2016-09-11 --step "W_Call after offers" --out results/woche_2016-09-11
for seed in 0 1; do for share in 1.0 0.75 0.5 0.4; do   # je Lauf rund 2 GB Speicher
  $PY check_speed_planning.py --seed $seed --share $share --split --rolling median --out results/tempo
done; done
$PY check_speed_planning.py --report --out results/tempo
```

`measure_coverage.py --check-unchanged` simuliert zusätzlich ohne Beobachter und bricht ab, wenn sich die Logs unterscheiden.
