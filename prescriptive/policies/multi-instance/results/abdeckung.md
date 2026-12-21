# Abdeckung der Ressourcenpläne (nur Karte und BILP, keine Ausführung)

60 Pläne aus 2 Lauf/Läufen: abdeckung_seed0, abdeckung_seed1. BPIC17-Simulator unverändert, Control Flow und Zuteilung wie die Bank.

## Pläne

|  | median | min | max |
| --- | --- | --- | --- |
| aktive_faelle | 1603 | 1439 | 1678 |
| sessions | 1142 | 1009 | 1242 |
| faelle_mit_prognose | 840.5 | 717 | 887 |
| laufend | 8 | 2 | 18 |
| gleichzeitig_max | 656.5 | 596 | 708 |
| im_dienst_jetzt | 24 | 17 | 27 |
| huelle_h_median | 140.4 | 77.94 | 168.3 |
| dauer_min_median | 16.53 | 16.11 | 16.96 |
| abdeckung | 0.08956 | 0.06365 | 0.1096 |
| ohne_kandidat | 384 | 239 | 662 |
| nicht_planbar | 0 | 0 | 0 |
| warteschlange | 0 | 0 | 36 |
| degradierte_faelle | 92.5 | 39 | 154 |
| geplant_1h | 0.4775 | 0.2143 | 0.5852 |
| geplant_24h | 0.3047 | 0.2111 | 0.4042 |
| besetzt_1h | 0.09955 | 0.02273 | 0.1538 |
| besetzt_24h | 0.03614 | 0.01467 | 0.05802 |
| plan_haelt_anfragen | 1 | 0 | 3 |
| plan_haelt_h | 0.009359 | 2.238e-05 | 0.07784 |
| s_suffixe | 3.445 | 0.9819 | 30.66 |
| s_karte | 0.4583 | 0.2486 | 0.6446 |
| s_bilp | 1.768 | 0.5921 | 5.152 |

Hartes BILP bewiesen unlösbar: 60 von 60; lexikografische Lösung bewiesen optimal: 60.

Grund, warum der Plan endet:

|  | count |
| --- | --- |
| nicht vorhergesagt | 36 |
| ohne Zuordnung | 24 |

## Warum bleiben Sessions ohne Mitarbeiter?

|  | Anteil | Anzahl |
| --- | --- | --- |
| besetzt | 9.0% | 6141 |
| niemand im Dienst am P10-Start | 36.9% | 25233 |
| alle Geeigneten laufend gebunden | 0.2% | 121 |
| Hülle anderer Fälle | 53.9% | 36801 |

## Anfragen der nächsten 1 h

|  | Anteil | Anzahl |
| --- | --- | --- |
| in der Karte | 46.7% | 2673 |
| Fall ohne frühere Session | 8.7% | 498 |
| Fall bekannt, Session unter 70 % | 44.6% | 2548 |

## Anfragen der nächsten 24 h

|  | Anteil | Anzahl |
| --- | --- | --- |
| in der Karte | 30.4% | 16896 |
| Fall ohne frühere Session | 14.5% | 8069 |
| Fall bekannt, Session unter 70 % | 55.0% | 30531 |

## Arbeitsmenge in der Karte (Median je Plan)

|  | h |
| --- | --- |
| Arbeit laut Karte, Start (P10) in 24 h [h] | 210.8 |
| Arbeit laut Karte gesamt [h] | 376.2 |
| Hüllen gesamt [h] | 1.908e+05 |

## Trifft die Prognose zu?

- Vorhergesagte Häufigkeit 78.4%, eingetreten 78.1% (68239 Prognosen)
- Start vor P10: 16.0% (Soll 10 %), Start nach P90: 11.4% (Soll 10 %)
- Ende nach P90: 11.3% (Soll 10 %)
- Mittlere Dauer vorhergesagt 19.8 min, tatsächlich 4.1 min; Median tatsächlich 1.5 min

|  | Prognosen | p | eingetreten | Dauer Prognose [min] | Dauer tatsächlich [min] |
| --- | --- | --- | --- | --- | --- |
| W_Assess potential fraud | 102 | 0.8748 | 0.8235 | 82.1 | 0.3574 |
| W_Call after offers | 21597 | 0.8052 | 0.8859 | 14.62 | 1.878 |
| W_Call incomplete files | 4758 | 0.7956 | 0.7354 | 13.96 | 2.358 |
| W_Complete application | 7293 | 0.8242 | 0.8612 | 31.57 | 6.587 |
| W_Handle leads | 70 | 0.9311 | 1 | 83.98 | 2.304 |
| W_Validate application | 34419 | 0.7597 | 0.703 | 21.37 | 5.45 |
