# Freies Ziehen auf denselben Testprefixen (freies_ziehen_weiter, 2026-12-02)

Fälle: extra 650, senden 1300 (echte Testfälle mit Nachlegen-Entscheidung, ohne Auswahl nach der Zukunft); davon mit echter Nachfass-Phase (TF-Probe) 684. Gezogen: Mittel je Fall über die Ziehungen; Phasen-Dauer nur über Ziehungen mit Validierung.

## ZZ-TF1 ep18

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.99 | 1.00 | -0.01 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.72 | 0.76 | -0.04 ± 0.00 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 9.78 | 9.51 | +0.27 ± 0.10 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 7.97 | 7.64 | +0.33 ± 0.03 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 0.10 | 0.01 | +0.09 ± 0.01 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 2.05 | 1.25 | +0.80 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.39 | 0.26 | +1.13 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 17.88 | 18.11 | -0.23 ± 0.13 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 32.61 | 28.73 | +3.87 ± 0.18 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.52 | 0.54 | -0.02 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.36 | 0.33 | +0.04 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.01 | 0.01 | -0.00 ± 0.00 |
| ungueltig_zwischen_je100 | 0.00 | 0.00 | +0.00 ± 0.00 | 0.51 | 0.52 | -0.01 ± 0.02 |
| ungueltig_innerhalb_je100 | 0.00 | 0.00 | +0.00 ± 0.00 | 0.37 | 0.36 | +0.00 ± 0.02 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen +0.30 ± 0.15; TF-Probe: –; gezogen Validierung erreicht extra 0.72 / senden 0.76

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.01 ± 0.00 | -0.01 ± 0.00 | -0.01 ± 0.00 |
| validierung | -0.03 ± 0.00 | -0.03 ± 0.01 | -0.04 ± 0.00 |
| phase_tage | +0.15 ± 0.06 | +0.12 ± 0.10 | +0.17 ± 0.08 |
| phase_schritte | +0.31 ± 0.02 | +0.30 ± 0.04 | +0.31 ± 0.02 |
| bis_nachfassen | +0.10 ± 0.01 | +0.09 ± 0.01 | +0.10 ± 0.01 |
| o_sent | +0.79 ± 0.01 | +0.80 ± 0.01 | +0.79 ± 0.01 |
| o_create | +1.13 ± 0.00 | +1.13 ± 0.01 | +1.13 ± 0.01 |
| restzeit | -0.16 ± 0.08 | -0.20 ± 0.14 | -0.14 ± 0.11 |
| schritte | +3.79 ± 0.11 | +3.65 ± 0.20 | +3.86 ± 0.14 |
| pending | -0.01 ± 0.00 | -0.01 ± 0.01 | -0.01 ± 0.00 |
| cancelled | +0.03 ± 0.00 | +0.03 ± 0.01 | +0.03 ± 0.00 |
| ohne_ende | -0.00 ± 0.00 | -0.00 ± 0.00 | -0.00 ± 0.00 |
| ungueltig_zwischen_je100 | -0.02 ± 0.01 | -0.01 ± 0.02 | -0.03 ± 0.01 |
| ungueltig_innerhalb_je100 | -0.00 ± 0.01 | -0.01 ± 0.02 | -0.00 ± 0.01 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.04 | +0.04 | 0.00 / 0.04 | 0.00 / 0.01 |
| 2 | -0.00 | +0.04 | +0.04 | 0.00 / 0.04 | 0.00 / 0.01 |
| 3 | +0.00 | +0.05 | +0.05 | 0.00 / 0.06 | 0.00 / 0.01 |
| 5 | +0.00 | +0.07 | +0.07 | 0.00 / 0.08 | 0.00 / 0.01 |
| 8 | -3.94 | -3.85 | -3.86 | 0.01 / 0.14 | 3.94 / 3.99 |
| 10 | -8.80 | -5.99 | -6.02 | 3.39 / 3.56 | 12.19 / 9.55 |
| 15 | -0.89 | -1.68 | -1.65 | 14.35 / 10.75 | 15.24 / 12.43 |
| 20 | +1.67 | -0.42 | -0.38 | 17.63 / 12.89 | 15.96 / 13.31 |
| 30 | +2.22 | -0.44 | -0.37 | 19.85 / 15.07 | 17.63 / 15.51 |
| 40 | +2.63 | -0.38 | -0.30 | 20.98 / 16.36 | 18.35 / 16.74 |
| 60 | +3.07 | -0.28 | -0.20 | 22.09 / 17.50 | 19.02 / 17.78 |

## A (1e-4) ep21

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.99 | 1.00 | -0.01 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.73 | 0.77 | -0.04 ± 0.00 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 9.64 | 9.41 | +0.22 ± 0.10 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 7.94 | 7.57 | +0.37 ± 0.03 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 0.11 | 0.02 | +0.09 ± 0.01 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 2.07 | 1.24 | +0.83 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.37 | 0.25 | +1.13 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 17.64 | 17.83 | -0.20 ± 0.13 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 32.65 | 28.65 | +4.00 ± 0.18 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.53 | 0.55 | -0.02 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.36 | 0.32 | +0.04 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.01 | 0.01 | -0.00 ± 0.00 |
| ungueltig_zwischen_je100 | 0.00 | 0.00 | +0.00 ± 0.00 | 0.49 | 0.51 | -0.02 ± 0.02 |
| ungueltig_innerhalb_je100 | 0.00 | 0.00 | +0.00 ± 0.00 | 0.37 | 0.35 | +0.02 ± 0.02 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen +0.19 ± 0.16; TF-Probe: –; gezogen Validierung erreicht extra 0.73 / senden 0.77

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.01 ± 0.00 | -0.01 ± 0.00 | -0.00 ± 0.00 |
| validierung | -0.03 ± 0.00 | -0.03 ± 0.01 | -0.04 ± 0.00 |
| phase_tage | +0.12 ± 0.06 | +0.15 ± 0.11 | +0.10 ± 0.08 |
| phase_schritte | +0.34 ± 0.02 | +0.35 ± 0.04 | +0.33 ± 0.02 |
| bis_nachfassen | +0.09 ± 0.01 | +0.09 ± 0.01 | +0.09 ± 0.01 |
| o_sent | +0.83 ± 0.01 | +0.83 ± 0.01 | +0.82 ± 0.01 |
| o_create | +1.13 ± 0.00 | +1.12 ± 0.01 | +1.13 ± 0.01 |
| restzeit | -0.12 ± 0.09 | -0.16 ± 0.14 | -0.10 ± 0.11 |
| schritte | +3.91 ± 0.11 | +3.73 ± 0.20 | +4.00 ± 0.14 |
| pending | -0.01 ± 0.00 | -0.01 ± 0.01 | -0.01 ± 0.00 |
| cancelled | +0.03 ± 0.00 | +0.03 ± 0.01 | +0.03 ± 0.00 |
| ohne_ende | -0.00 ± 0.00 | -0.00 ± 0.00 | -0.00 ± 0.00 |
| ungueltig_zwischen_je100 | -0.03 ± 0.01 | -0.02 ± 0.02 | -0.03 ± 0.01 |
| ungueltig_innerhalb_je100 | +0.01 ± 0.01 | +0.00 ± 0.02 | +0.01 ± 0.01 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.03 | +0.04 | 0.00 / 0.04 | 0.00 / 0.01 |
| 2 | -0.00 | +0.03 | +0.03 | 0.00 / 0.04 | 0.00 / 0.01 |
| 3 | +0.00 | +0.04 | +0.04 | 0.00 / 0.05 | 0.00 / 0.02 |
| 5 | +0.00 | +0.05 | +0.06 | 0.00 / 0.08 | 0.00 / 0.03 |
| 8 | -3.94 | -3.86 | -3.87 | 0.01 / 0.13 | 3.94 / 3.99 |
| 10 | -8.80 | -5.95 | -5.98 | 3.39 / 3.52 | 12.19 / 9.47 |
| 15 | -0.89 | -1.64 | -1.61 | 14.35 / 10.65 | 15.24 / 12.29 |
| 20 | +1.67 | -0.44 | -0.41 | 17.63 / 12.75 | 15.96 / 13.19 |
| 30 | +2.22 | -0.46 | -0.38 | 19.85 / 14.92 | 17.63 / 15.38 |
| 40 | +2.63 | -0.41 | -0.29 | 20.98 / 16.14 | 18.35 / 16.55 |
| 60 | +3.07 | -0.27 | -0.16 | 22.09 / 17.26 | 19.02 / 17.53 |

## B (1e-5) ep21

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.99 | 1.00 | -0.01 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.72 | 0.76 | -0.04 ± 0.00 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 9.72 | 9.51 | +0.21 ± 0.09 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 7.96 | 7.63 | +0.33 ± 0.03 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 0.09 | 0.01 | +0.08 ± 0.01 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 2.14 | 1.25 | +0.89 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.38 | 0.25 | +1.13 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 17.74 | 17.90 | -0.16 ± 0.13 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 32.47 | 28.59 | +3.88 ± 0.18 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.52 | 0.54 | -0.02 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.36 | 0.32 | +0.04 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.01 | 0.01 | -0.01 ± 0.00 |
| ungueltig_zwischen_je100 | 0.00 | 0.00 | +0.00 ± 0.00 | 0.50 | 0.49 | +0.00 ± 0.02 |
| ungueltig_innerhalb_je100 | 0.00 | 0.00 | +0.00 ± 0.00 | 0.32 | 0.32 | -0.00 ± 0.02 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen +0.29 ± 0.15; TF-Probe: –; gezogen Validierung erreicht extra 0.72 / senden 0.76

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.01 ± 0.00 | -0.01 ± 0.00 | -0.01 ± 0.00 |
| validierung | -0.04 ± 0.00 | -0.03 ± 0.01 | -0.04 ± 0.00 |
| phase_tage | +0.12 ± 0.06 | +0.05 ± 0.11 | +0.15 ± 0.07 |
| phase_schritte | +0.31 ± 0.02 | +0.30 ± 0.04 | +0.32 ± 0.02 |
| bis_nachfassen | +0.08 ± 0.00 | +0.08 ± 0.01 | +0.08 ± 0.01 |
| o_sent | +0.88 ± 0.00 | +0.89 ± 0.01 | +0.87 ± 0.01 |
| o_create | +1.13 ± 0.00 | +1.13 ± 0.01 | +1.14 ± 0.01 |
| restzeit | -0.09 ± 0.08 | -0.15 ± 0.14 | -0.05 ± 0.10 |
| schritte | +3.93 ± 0.11 | +3.65 ± 0.20 | +4.07 ± 0.14 |
| pending | -0.01 ± 0.00 | -0.01 ± 0.01 | -0.01 ± 0.00 |
| cancelled | +0.03 ± 0.00 | +0.03 ± 0.01 | +0.03 ± 0.00 |
| ohne_ende | -0.00 ± 0.00 | -0.01 ± 0.00 | -0.00 ± 0.00 |
| ungueltig_zwischen_je100 | -0.01 ± 0.01 | -0.00 ± 0.02 | -0.01 ± 0.01 |
| ungueltig_innerhalb_je100 | -0.00 ± 0.01 | -0.01 ± 0.02 | +0.01 ± 0.01 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.03 | +0.03 | 0.00 / 0.04 | 0.00 / 0.01 |
| 2 | -0.00 | +0.03 | +0.03 | 0.00 / 0.04 | 0.00 / 0.01 |
| 3 | +0.00 | +0.04 | +0.04 | 0.00 / 0.05 | 0.00 / 0.01 |
| 5 | +0.00 | +0.05 | +0.05 | 0.00 / 0.07 | 0.00 / 0.02 |
| 8 | -3.94 | -3.87 | -3.89 | 0.01 / 0.12 | 3.94 / 3.99 |
| 10 | -8.80 | -6.07 | -6.11 | 3.39 / 3.52 | 12.19 / 9.59 |
| 15 | -0.89 | -1.70 | -1.69 | 14.35 / 10.75 | 15.24 / 12.45 |
| 20 | +1.67 | -0.44 | -0.39 | 17.63 / 12.87 | 15.96 / 13.31 |
| 30 | +2.22 | -0.45 | -0.36 | 19.85 / 15.02 | 17.63 / 15.46 |
| 40 | +2.63 | -0.36 | -0.27 | 20.98 / 16.27 | 18.35 / 16.63 |
| 60 | +3.07 | -0.22 | -0.14 | 22.09 / 17.39 | 19.02 / 17.61 |

