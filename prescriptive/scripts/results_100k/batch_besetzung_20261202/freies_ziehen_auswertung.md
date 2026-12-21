# Freies Ziehen auf denselben Testprefixen (freies_ziehen, 2026-12-02)

Fälle: extra 650, senden 1300 (echte Testfälle mit Nachlegen-Entscheidung, ohne Auswahl nach der Zukunft); davon mit echter Nachfass-Phase (TF-Probe) 684. Gezogen: Mittel je Fall über die Ziehungen; Phasen-Dauer nur über Ziehungen mit Validierung.

## ZZ-TF1 ep3

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.95 | 0.98 | -0.03 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.75 | 0.78 | -0.03 ± 0.00 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 10.35 | 10.35 | -0.00 ± 0.11 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 7.91 | 7.92 | -0.00 ± 0.03 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 0.21 | 0.10 | +0.11 ± 0.01 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 1.63 | 1.37 | +0.26 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.36 | 0.30 | +1.06 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 19.36 | 19.63 | -0.27 ± 0.15 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 32.33 | 30.23 | +2.11 ± 0.19 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.53 | 0.53 | -0.00 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.34 | 0.33 | +0.00 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.02 | 0.02 | +0.00 ± 0.00 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen +0.04 ± 0.17; TF-Probe gez. +1.46 (mu +1.12; andere Senden-Auswahl); gezogen Validierung erreicht extra 0.76 / senden 0.78

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.03 ± 0.00 | -0.03 ± 0.00 | -0.03 ± 0.00 |
| validierung | -0.02 ± 0.00 | -0.02 ± 0.00 | -0.03 ± 0.00 |
| phase_tage | -0.09 ± 0.07 | -0.07 ± 0.12 | -0.09 ± 0.08 |
| phase_schritte | -0.03 ± 0.02 | +0.00 ± 0.03 | -0.04 ± 0.02 |
| bis_nachfassen | +0.12 ± 0.00 | +0.12 ± 0.01 | +0.12 ± 0.01 |
| o_sent | +0.25 ± 0.01 | +0.26 ± 0.01 | +0.25 ± 0.01 |
| o_create | +1.06 ± 0.00 | +1.07 ± 0.01 | +1.06 ± 0.01 |
| restzeit | -0.11 ± 0.09 | -0.08 ± 0.16 | -0.12 ± 0.11 |
| schritte | +2.28 ± 0.11 | +2.32 ± 0.19 | +2.26 ± 0.14 |
| pending | -0.00 ± 0.00 | -0.00 ± 0.01 | -0.00 ± 0.00 |
| cancelled | -0.00 ± 0.00 | -0.00 ± 0.01 | -0.00 ± 0.00 |
| ohne_ende | +0.00 ± 0.00 | +0.00 ± 0.00 | +0.00 ± 0.00 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.07 | +0.06 | 0.00 / 0.10 | 0.00 / 0.03 |
| 2 | -0.00 | +0.05 | +0.05 | 0.00 / 0.10 | 0.00 / 0.05 |
| 3 | +0.00 | +0.01 | +0.01 | 0.00 / 0.14 | 0.00 / 0.13 |
| 5 | +0.00 | -0.01 | -0.00 | 0.00 / 0.27 | 0.00 / 0.28 |
| 8 | -3.94 | -3.58 | -3.55 | 0.01 / 0.58 | 3.94 / 4.16 |
| 10 | -8.80 | -5.65 | -5.58 | 3.39 / 3.97 | 12.19 / 9.61 |
| 15 | -0.89 | -1.57 | -1.43 | 14.35 / 11.35 | 15.24 / 12.92 |
| 20 | +1.67 | -0.51 | -0.42 | 17.63 / 13.57 | 15.96 / 14.09 |
| 30 | +2.22 | -0.52 | -0.45 | 19.85 / 15.90 | 17.63 / 16.42 |
| 40 | +2.63 | -0.42 | -0.33 | 20.98 / 17.28 | 18.35 / 17.69 |
| 60 | +3.07 | -0.29 | -0.18 | 22.09 / 18.73 | 19.02 / 19.02 |

## ZZ-TF1 ep6

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.96 | 0.99 | -0.03 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.74 | 0.78 | -0.05 ± 0.00 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 9.81 | 9.76 | +0.04 ± 0.09 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 7.86 | 7.77 | +0.09 ± 0.03 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 0.13 | 0.04 | +0.09 ± 0.01 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 1.64 | 1.32 | +0.31 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.38 | 0.26 | +1.12 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 18.00 | 18.10 | -0.10 ± 0.14 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 32.20 | 29.26 | +2.93 ± 0.18 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.53 | 0.54 | -0.01 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.35 | 0.33 | +0.01 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.01 | 0.01 | -0.00 ± 0.00 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen +0.01 ± 0.15; TF-Probe gez. +1.34 (mu +1.09; andere Senden-Auswahl); gezogen Validierung erreicht extra 0.74 / senden 0.77

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.03 ± 0.00 | -0.03 ± 0.00 | -0.03 ± 0.00 |
| validierung | -0.04 ± 0.00 | -0.04 ± 0.01 | -0.04 ± 0.00 |
| phase_tage | -0.00 ± 0.06 | +0.01 ± 0.10 | -0.01 ± 0.07 |
| phase_schritte | +0.05 ± 0.02 | +0.08 ± 0.03 | +0.03 ± 0.02 |
| bis_nachfassen | +0.09 ± 0.00 | +0.08 ± 0.01 | +0.10 ± 0.00 |
| o_sent | +0.30 ± 0.01 | +0.31 ± 0.01 | +0.29 ± 0.01 |
| o_create | +1.12 ± 0.00 | +1.12 ± 0.01 | +1.12 ± 0.01 |
| restzeit | -0.11 ± 0.08 | -0.14 ± 0.14 | -0.10 ± 0.10 |
| schritte | +2.83 ± 0.11 | +2.85 ± 0.19 | +2.81 ± 0.14 |
| pending | -0.01 ± 0.00 | -0.00 ± 0.01 | -0.01 ± 0.00 |
| cancelled | +0.01 ± 0.00 | +0.00 ± 0.01 | +0.01 ± 0.00 |
| ohne_ende | -0.00 ± 0.00 | -0.00 ± 0.00 | -0.00 ± 0.00 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.05 | +0.05 | 0.00 / 0.06 | 0.00 / 0.02 |
| 2 | -0.00 | +0.04 | +0.04 | 0.00 / 0.07 | 0.00 / 0.02 |
| 3 | +0.00 | +0.03 | +0.03 | 0.00 / 0.08 | 0.00 / 0.05 |
| 5 | +0.00 | +0.09 | +0.08 | 0.00 / 0.20 | 0.00 / 0.11 |
| 8 | -3.94 | -3.66 | -3.68 | 0.01 / 0.45 | 3.94 / 4.11 |
| 10 | -8.80 | -5.78 | -5.77 | 3.39 / 3.86 | 12.19 / 9.64 |
| 15 | -0.89 | -1.58 | -1.50 | 14.35 / 10.99 | 15.24 / 12.57 |
| 20 | +1.67 | -0.43 | -0.39 | 17.63 / 13.07 | 15.96 / 13.50 |
| 30 | +2.22 | -0.48 | -0.40 | 19.85 / 15.12 | 17.63 / 15.60 |
| 40 | +2.63 | -0.37 | -0.31 | 20.98 / 16.37 | 18.35 / 16.74 |
| 60 | +3.07 | -0.17 | -0.15 | 22.09 / 17.58 | 19.02 / 17.74 |

## ZZ-TF1 ep12

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.98 | 1.00 | -0.02 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.73 | 0.77 | -0.04 ± 0.00 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 10.27 | 9.93 | +0.34 ± 0.11 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 7.97 | 7.72 | +0.25 ± 0.03 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 0.10 | 0.02 | +0.08 ± 0.01 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 2.01 | 1.29 | +0.72 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.39 | 0.26 | +1.13 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 18.45 | 18.60 | -0.15 ± 0.14 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 32.24 | 28.48 | +3.76 ± 0.18 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.50 | 0.52 | -0.03 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.38 | 0.34 | +0.03 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.01 | 0.01 | -0.01 ± 0.00 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen +0.22 ± 0.17; TF-Probe gez. +1.18 (mu +0.85; andere Senden-Auswahl); gezogen Validierung erreicht extra 0.73 / senden 0.77

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.01 ± 0.00 | -0.02 ± 0.00 | -0.01 ± 0.00 |
| validierung | -0.04 ± 0.00 | -0.03 ± 0.00 | -0.04 ± 0.00 |
| phase_tage | +0.19 ± 0.06 | +0.28 ± 0.11 | +0.15 ± 0.08 |
| phase_schritte | +0.20 ± 0.02 | +0.23 ± 0.03 | +0.19 ± 0.02 |
| bis_nachfassen | +0.09 ± 0.00 | +0.07 ± 0.01 | +0.10 ± 0.01 |
| o_sent | +0.72 ± 0.01 | +0.73 ± 0.01 | +0.71 ± 0.01 |
| o_create | +1.14 ± 0.00 | +1.14 ± 0.01 | +1.14 ± 0.01 |
| restzeit | -0.03 ± 0.09 | -0.04 ± 0.15 | -0.02 ± 0.11 |
| schritte | +3.81 ± 0.11 | +3.72 ± 0.19 | +3.85 ± 0.13 |
| pending | -0.02 ± 0.00 | -0.02 ± 0.01 | -0.02 ± 0.00 |
| cancelled | +0.02 ± 0.00 | +0.02 ± 0.01 | +0.02 ± 0.00 |
| ohne_ende | -0.00 ± 0.00 | -0.00 ± 0.00 | -0.00 ± 0.00 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.04 | +0.04 | 0.00 / 0.05 | 0.00 / 0.01 |
| 2 | -0.00 | +0.04 | +0.04 | 0.00 / 0.05 | 0.00 / 0.01 |
| 3 | +0.00 | +0.04 | +0.04 | 0.00 / 0.06 | 0.00 / 0.02 |
| 5 | +0.00 | +0.05 | +0.05 | 0.00 / 0.10 | 0.00 / 0.05 |
| 8 | -3.94 | -3.87 | -3.88 | 0.01 / 0.23 | 3.94 / 4.10 |
| 10 | -8.80 | -6.26 | -6.27 | 3.39 / 3.67 | 12.19 / 9.93 |
| 15 | -0.89 | -1.76 | -1.68 | 14.35 / 11.13 | 15.24 / 12.89 |
| 20 | +1.67 | -0.48 | -0.41 | 17.63 / 13.34 | 15.96 / 13.82 |
| 30 | +2.22 | -0.55 | -0.41 | 19.85 / 15.50 | 17.63 / 16.05 |
| 40 | +2.63 | -0.44 | -0.29 | 20.98 / 16.82 | 18.35 / 17.26 |
| 60 | +3.07 | -0.22 | -0.10 | 22.09 / 18.05 | 19.02 / 18.27 |

## ZZ-TF1 final

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.94 | 1.00 | -0.05 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.70 | 0.78 | -0.08 ± 0.01 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 9.50 | 9.47 | +0.03 ± 0.10 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 7.79 | 7.63 | +0.16 ± 0.03 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 0.13 | 0.03 | +0.09 ± 0.01 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 1.83 | 1.29 | +0.54 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.37 | 0.27 | +1.10 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 18.87 | 19.19 | -0.32 ± 0.15 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 33.06 | 29.98 | +3.08 ± 0.19 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.50 | 0.54 | -0.03 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.37 | 0.32 | +0.04 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.01 | 0.02 | -0.00 ± 0.00 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen +0.04 ± 0.16; TF-Probe gez. +0.97 (mu +0.62; andere Senden-Auswahl); gezogen Validierung erreicht extra 0.70 / senden 0.78

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.05 ± 0.00 | -0.05 ± 0.00 | -0.05 ± 0.00 |
| validierung | -0.07 ± 0.00 | -0.07 ± 0.01 | -0.07 ± 0.00 |
| phase_tage | -0.02 ± 0.06 | -0.02 ± 0.10 | -0.01 ± 0.07 |
| phase_schritte | +0.15 ± 0.02 | +0.15 ± 0.03 | +0.15 ± 0.02 |
| bis_nachfassen | +0.09 ± 0.00 | +0.09 ± 0.01 | +0.09 ± 0.00 |
| o_sent | +0.53 ± 0.01 | +0.54 ± 0.01 | +0.53 ± 0.01 |
| o_create | +1.10 ± 0.00 | +1.10 ± 0.01 | +1.10 ± 0.01 |
| restzeit | -0.26 ± 0.09 | -0.25 ± 0.16 | -0.27 ± 0.11 |
| schritte | +3.11 ± 0.12 | +2.92 ± 0.20 | +3.21 ± 0.15 |
| pending | -0.02 ± 0.00 | -0.03 ± 0.01 | -0.02 ± 0.00 |
| cancelled | +0.03 ± 0.00 | +0.03 ± 0.01 | +0.03 ± 0.00 |
| ohne_ende | -0.00 ± 0.00 | -0.00 ± 0.00 | -0.00 ± 0.00 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.05 | +0.05 | 0.00 / 0.06 | 0.00 / 0.01 |
| 2 | -0.00 | +0.05 | +0.05 | 0.00 / 0.07 | 0.00 / 0.02 |
| 3 | +0.00 | +0.04 | +0.05 | 0.00 / 0.08 | 0.00 / 0.04 |
| 5 | +0.00 | +0.14 | +0.14 | 0.00 / 0.21 | 0.00 / 0.07 |
| 8 | -3.94 | -3.51 | -3.53 | 0.01 / 0.53 | 3.94 / 4.05 |
| 10 | -8.80 | -5.62 | -5.63 | 3.39 / 3.96 | 12.19 / 9.57 |
| 15 | -0.89 | -1.58 | -1.49 | 14.35 / 10.94 | 15.24 / 12.52 |
| 20 | +1.67 | -0.43 | -0.37 | 17.63 / 13.07 | 15.96 / 13.50 |
| 30 | +2.22 | -0.57 | -0.46 | 19.85 / 15.37 | 17.63 / 15.94 |
| 40 | +2.63 | -0.54 | -0.42 | 20.98 / 16.85 | 18.35 / 17.39 |
| 60 | +3.07 | -0.42 | -0.31 | 22.09 / 18.31 | 19.02 / 18.74 |

## T-Learner (ZZ-TF1)

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.99 | 1.00 | -0.01 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.75 | 0.77 | -0.02 ± 0.00 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 9.73 | 9.71 | +0.02 ± 0.09 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 8.04 | 7.69 | +0.35 ± 0.03 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 0.13 | 0.02 | +0.11 ± 0.01 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 2.25 | 1.26 | +0.99 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.45 | 0.26 | +1.20 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 18.33 | 18.31 | +0.02 ± 0.14 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 34.04 | 28.95 | +5.08 ± 0.19 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.51 | 0.53 | -0.02 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.35 | 0.33 | +0.03 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.01 | 0.01 | -0.00 ± 0.00 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen +0.14 ± 0.14; TF-Probe gez. +0.89 (mu +0.59; andere Senden-Auswahl); gezogen Validierung erreicht extra 0.75 / senden 0.77

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.01 ± 0.00 | -0.01 ± 0.00 | -0.01 ± 0.00 |
| validierung | -0.02 ± 0.00 | -0.01 ± 0.01 | -0.03 ± 0.00 |
| phase_tage | +0.11 ± 0.06 | -0.04 ± 0.11 | +0.19 ± 0.08 |
| phase_schritte | +0.39 ± 0.02 | +0.35 ± 0.04 | +0.42 ± 0.03 |
| bis_nachfassen | +0.11 ± 0.01 | +0.11 ± 0.01 | +0.11 ± 0.01 |
| o_sent | +1.00 ± 0.01 | +1.00 ± 0.01 | +1.00 ± 0.01 |
| o_create | +1.21 ± 0.00 | +1.21 ± 0.01 | +1.22 ± 0.01 |
| restzeit | +0.03 ± 0.09 | +0.25 ± 0.15 | -0.09 ± 0.11 |
| schritte | +5.30 ± 0.12 | +5.35 ± 0.21 | +5.28 ± 0.15 |
| pending | -0.02 ± 0.00 | -0.01 ± 0.01 | -0.02 ± 0.00 |
| cancelled | +0.02 ± 0.00 | +0.01 ± 0.01 | +0.02 ± 0.00 |
| ohne_ende | -0.00 ± 0.00 | -0.00 ± 0.00 | -0.00 ± 0.00 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.04 | +0.04 | 0.00 / 0.04 | 0.00 / 0.01 |
| 2 | -0.00 | +0.04 | +0.04 | 0.00 / 0.05 | 0.00 / 0.01 |
| 3 | +0.00 | +0.05 | +0.05 | 0.00 / 0.06 | 0.00 / 0.01 |
| 5 | +0.00 | +0.06 | +0.07 | 0.00 / 0.09 | 0.00 / 0.02 |
| 8 | -3.94 | -3.91 | -3.90 | 0.01 / 0.12 | 3.94 / 4.04 |
| 10 | -8.80 | -6.38 | -6.38 | 3.39 / 3.43 | 12.19 / 9.81 |
| 15 | -0.89 | -1.97 | -2.06 | 14.35 / 10.63 | 15.24 / 12.60 |
| 20 | +1.67 | -0.56 | -0.64 | 17.63 / 12.91 | 15.96 / 13.46 |
| 30 | +2.22 | -0.45 | -0.49 | 19.85 / 15.19 | 17.63 / 15.64 |
| 40 | +2.63 | -0.27 | -0.31 | 20.98 / 16.57 | 18.35 / 16.84 |
| 60 | +3.07 | -0.04 | -0.06 | 22.09 / 17.91 | 19.02 / 17.95 |

## T-Learner Suffix-Verlust + Kalibrierung (tlsvk)

**A. beobachtete Option** (Mittel extra / senden, Differenz extra − senden)

| Größe | echt extra | echt senden | echt Diff | gezogen extra | gezogen senden | gezogen Diff |
|---|---|---|---|---|---|---|
| nachfassen | 1.00 | 1.00 | -0.00 ± 0.00 | 0.10 | 1.00 | -0.90 ± 0.00 |
| validierung | 0.64 | 0.73 | -0.09 ± 0.02 | 0.07 | 0.73 | -0.66 ± 0.00 |
| phase_tage | 11.25 | 9.43 | +1.82 ± 0.47 | 8.43 | 10.40 | -1.97 ± 0.30 |
| phase_schritte | 8.57 | 7.46 | +1.11 ± 0.17 | 7.36 | 7.78 | -0.42 ± 0.14 |
| bis_nachfassen | 0.00 | 0.00 | +0.00 ± 0.00 | 12.27 | 0.04 | +12.24 ± 0.48 |
| o_sent | 2.28 | 1.21 | +1.06 ± 0.04 | 1.79 | 1.26 | +0.53 ± 0.01 |
| o_create | 1.50 | 0.22 | +1.28 ± 0.04 | 1.46 | 0.26 | +1.20 ± 0.01 |
| restzeit | 22.47 | 19.17 | +3.30 ± 0.64 | 22.11 | 20.28 | +1.83 ± 0.15 |
| schritte | 31.70 | 26.77 | +4.92 ± 0.84 | 27.86 | 28.19 | -0.33 ± 0.19 |
| pending | 0.50 | 0.58 | -0.08 ± 0.02 | 0.51 | 0.50 | +0.01 ± 0.01 |
| cancelled | 0.39 | 0.30 | +0.09 ± 0.02 | 0.32 | 0.36 | -0.03 ± 0.01 |
| ohne_ende | 0.00 | 0.01 | -0.01 ± 0.00 | 0.03 | 0.01 | +0.02 ± 0.00 |

**B. Fälle mit echter Nachfass-Phase** (413 extra / 271 senden): Phasen-Dauer echt +2.32 ± 0.54, gezogen -1.95 ± 0.38; TF-Probe gez. +1.35 (mu +0.91; andere Senden-Auswahl); gezogen Validierung erreicht extra 0.07 / senden 0.73

**C. gegenfaktisch je Fall** (beide Optionen gezogen, extra − senden, gepaart; alle Fälle)

| Größe | Effekt | nur beobachtet extra | nur beobachtet senden |
|---|---|---|---|
| nachfassen | -0.89 ± 0.00 | -0.90 ± 0.00 | -0.89 ± 0.00 |
| validierung | -0.66 ± 0.00 | -0.66 ± 0.00 | -0.66 ± 0.00 |
| phase_tage | -1.63 ± 0.19 | -1.88 ± 0.30 | -1.51 ± 0.24 |
| phase_schritte | -0.54 ± 0.08 | -0.37 ± 0.14 | -0.62 ± 0.10 |
| bis_nachfassen | +12.16 ± 0.27 | +12.24 ± 0.48 | +12.12 ± 0.32 |
| o_sent | +0.53 ± 0.01 | +0.54 ± 0.01 | +0.52 ± 0.01 |
| o_create | +1.20 ± 0.00 | +1.21 ± 0.01 | +1.20 ± 0.01 |
| restzeit | +1.94 ± 0.08 | +1.75 ± 0.14 | +2.04 ± 0.10 |
| schritte | -0.34 ± 0.10 | -0.35 ± 0.18 | -0.34 ± 0.12 |
| pending | +0.01 ± 0.00 | +0.01 ± 0.01 | +0.01 ± 0.00 |
| cancelled | -0.03 ± 0.00 | -0.03 ± 0.01 | -0.03 ± 0.00 |
| ohne_ende | +0.01 ± 0.00 | +0.01 ± 0.00 | +0.01 ± 0.00 |

**D. kumulierte Zeit (Tage) nach k Schritten ab dem Options-Event, extra − senden**

| k | echt (beob.) | gezogen (beob.) | gegenfaktisch | echt extra / gezogen extra | echt senden / gezogen senden |
|---|---|---|---|---|---|
| 1 | -0.00 | +0.21 | +0.21 | 0.00 / 0.22 | 0.00 / 0.01 |
| 2 | -0.00 | +0.26 | +0.26 | 0.00 / 0.28 | 0.00 / 0.02 |
| 3 | +0.00 | +0.35 | +0.35 | 0.00 / 0.38 | 0.00 / 0.03 |
| 5 | +0.00 | +7.79 | +7.83 | 0.00 / 7.83 | 0.00 / 0.04 |
| 8 | -3.94 | +6.42 | +6.57 | 0.01 / 11.02 | 3.94 / 4.60 |
| 10 | -8.80 | +2.76 | +2.86 | 3.39 / 12.81 | 12.19 / 10.05 |
| 15 | -0.89 | +1.91 | +1.99 | 14.35 / 15.30 | 15.24 / 13.39 |
| 20 | +1.67 | +2.44 | +2.54 | 17.63 / 17.08 | 15.96 / 14.63 |
| 30 | +2.22 | +2.09 | +2.16 | 19.85 / 19.64 | 17.63 / 17.55 |
| 40 | +2.63 | +2.04 | +2.10 | 20.98 / 21.02 | 18.35 / 18.98 |
| 60 | +3.07 | +1.90 | +1.99 | 22.09 / 21.93 | 19.02 / 20.03 |

