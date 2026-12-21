# Zielfreier Prüfstand im Simulator v3 (2026-11-30 11:43)

Wahrheit: 2373 geloste Zustände (eine Entscheidung je Fall, Bank sonst, Effekte v3), 10 Läufe. Wirkung = andere Option − Regel-Option; Zeiten in Tagen ab dem Entscheidungs-Event (t: = bis zum ersten Auftreten, nur Fälle mit Auftreten), rest = Restzeit. Zelle = Gruppe / Teilgruppe der Effektregeln.

## Wahre Wirkung je Zelle (andere − Regel, ± SE)
```
merkmal                                                                                                        Zustände          rest       n_events t:O_Sent (mail and online) t:W_Call after offers t:A_Validating  t:O_Accepted   t:A_Pending ende_A_Pending ende_A_Cancelled cnt:O_Create Offer
gruppe                                                                                                                                                                                                                                                                                             
konzept / betrag_ab=11000                                                                                           208  +0.75 ± 2.33   +2.75 ± 3.69               +1.64 ± 0.43          +1.45 ± 0.52   +4.37 ± 1.05           NaN           NaN   +0.50 ± 0.06     -0.51 ± 0.06       +0.34 ± 0.12
konzept / betrag_unter=11000                                                                                        206  +5.18 ± 2.16   -0.37 ± 2.72               +1.67 ± 0.19          +1.78 ± 0.23   +3.98 ± 1.02  +3.04 ± 1.83  +3.04 ± 1.83   -0.17 ± 0.07     +0.07 ± 0.06       +0.11 ± 0.10
leads / betrag_unter=11000                                                                                          251  -5.78 ± 1.68   +6.99 ± 2.63               -1.59 ± 0.29          -2.03 ± 0.23   -3.07 ± 1.29  -2.81 ± 2.00  -2.81 ± 2.00   +0.01 ± 0.06     -0.02 ± 0.06       +0.05 ± 0.11
leads / keine                                                                                                       274  +5.46 ± 1.70  +11.81 ± 2.39               +0.27 ± 0.27          +0.39 ± 0.28   +2.23 ± 1.26  +6.39 ± 1.94  +6.39 ± 1.94   -0.08 ± 0.06     +0.05 ± 0.05       +0.07 ± 0.11
nach V. / keine                                                                                                     257  -0.64 ± 2.35   -0.85 ± 2.82               +0.90 ± 0.28          +0.52 ± 0.18   +1.06 ± 1.17  -3.64 ± 2.73  -3.64 ± 2.73   -0.09 ± 0.06     +0.07 ± 0.06       +0.02 ± 0.11
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                                 245  -3.41 ± 1.75   +0.42 ± 2.30               +0.42 ± 0.19          +0.25 ± 0.18   -1.64 ± 1.31  -1.57 ± 2.09  -1.57 ± 2.09   +0.06 ± 0.06     +0.01 ± 0.06       +0.01 ± 0.10
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                                    252  -2.58 ± 1.58   -0.58 ± 2.17               +0.00 ± 0.00          +0.00 ± 0.00   +3.38 ± 1.19  +0.09 ± 1.60  +0.09 ± 1.60   +0.23 ± 0.05     -0.19 ± 0.05       +1.49 ± 0.10
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       257  +2.24 ± 1.84   +6.28 ± 2.00               +0.03 ± 0.03          +0.03 ± 0.03   +5.08 ± 1.36  +3.40 ± 1.93  +3.40 ± 1.93   +0.17 ± 0.05     -0.14 ± 0.05       +1.46 ± 0.11
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                                 246  -0.05 ± 1.78   +4.62 ± 2.74               +0.09 ± 0.07          +0.01 ± 0.01   +1.59 ± 1.39  +1.23 ± 2.06  +1.23 ± 2.06   +0.03 ± 0.06     -0.03 ± 0.06       +1.66 ± 0.12
nachlegen ab 2. Besuch / keine                                                                                      177  +1.03 ± 2.12   +3.07 ± 2.98               +0.29 ± 0.20          -0.76 ± 1.65   -0.25 ± 1.78  +1.61 ± 2.54  +1.61 ± 2.54   -0.00 ± 0.07     -0.01 ± 0.07       +1.01 ± 0.17
```

## Wahre Lage unter der Regel-Option je Zelle (Tage bzw. Anteil)
```
merkmal                                                                                                         rest  n_events  t:O_Sent (mail and online)  t:W_Call after offers  t:A_Validating  t:O_Accepted  t:A_Pending  ende_A_Pending  ende_A_Cancelled  cnt:O_Create Offer
gruppe                                                                                                                                                                                                                                                                            
konzept / betrag_ab=11000                                                                                      21.52     33.85                        0.68                   0.62            8.55           NaN          NaN            0.23              0.65                1.29
konzept / betrag_unter=11000                                                                                   20.42     33.48                        0.85                   0.74            9.86         15.87        15.87            0.67              0.27                1.34
leads / betrag_unter=11000                                                                                     24.57     38.21                        2.57                   2.63           14.43         20.35        20.35            0.54              0.36                1.44
leads / keine                                                                                                  20.54     36.43                        1.76                   1.47           13.27         17.75        17.75            0.68              0.24                1.48
nach V. / keine                                                                                                23.07     34.32                        0.56                   0.53           11.11         20.33        20.33            0.67              0.27                1.44
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                            23.16     32.98                        0.66                   0.58           14.21         20.30        20.30            0.58              0.30                1.43
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                               20.20     31.03                        0.00                   0.00           10.98         16.97        16.97            0.65              0.27                0.22
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True  19.50     26.91                        0.00                   0.00           11.18         16.96        16.96            0.65              0.26                0.32
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                            22.07     29.46                        0.00                   0.00           10.91         16.23        16.23            0.47              0.42                0.21
nachlegen ab 2. Besuch / keine                                                                                 19.68     26.74                        0.00                   6.22           11.06         16.93        16.93            0.62              0.29                0.53
```

## Zusammenfassung je Modell (Zeitseite)
```
modell  Zellen  Restzeit-Wirkung |Fehler| (d)  Restzeit-Wirkung Korrelation über Zellen Vorzeichen richtig (wahr |z|>2) Restzeit-Wirkung Modell / wahr (Mittel |·|)  Meilensteine-Wirkung |Fehler| (d)  Lage Ereigniszeiten (Regel) |Fehler| (d)  Lage Restzeit (Regel) |Fehler| (d)
v3zdms      10                          3.320                                     0.002                           2 / 3                                 1.28 / 2.71                              3.042                                     1.250                               1.835
 sw0sv      10                          3.169                                    -0.080                           2 / 3                                 0.89 / 2.71                              2.538                                     1.325                               1.476
```

## Restzeit-Wirkung je Zelle: wahr ± SE und Modelle
```
modell                                                                                                                 wahr  v3zdms  sw0sv
gruppe                                                                                                                                    
konzept / betrag_ab=11000                                                                                      +0.75 ± 2.33   -0.99  -0.55
konzept / betrag_unter=11000                                                                                   +5.18 ± 2.16    0.11  -0.69
leads / betrag_unter=11000                                                                                     -5.78 ± 1.68   -2.18  -0.11
leads / keine                                                                                                  +5.46 ± 1.70   -0.59   0.06
nach V. / keine                                                                                                -0.64 ± 2.35    3.92   1.95
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                            -3.41 ± 1.75    1.64  -1.96
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                               -2.58 ± 1.58    0.41   1.63
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True  +2.24 ± 1.84   -0.59  -0.46
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                            -0.05 ± 1.78   -0.35  -0.99
nachlegen ab 2. Besuch / keine                                                                                 +1.03 ± 2.12    2.05  -0.52
```

## Meilensteine je Zelle: Wirkung wahr / Modelle
```
modell                                                                                                                        wahr  v3zdms  sw0sv
gruppe                                                                                                        merkmal                            
konzept / betrag_ab=11000                                                                                     t:A_Validating  4.37   -0.39   2.90
konzept / betrag_unter=11000                                                                                  t:A_Pending     3.04   -0.60   0.85
                                                                                                              t:A_Validating  3.98    0.05   1.53
                                                                                                              t:O_Accepted    3.04   -0.60  -0.08
leads / betrag_unter=11000                                                                                    t:A_Pending    -2.81   -0.10   1.68
                                                                                                              t:A_Validating -3.07   -1.49   0.53
                                                                                                              t:O_Accepted   -2.81   -0.10   1.27
leads / keine                                                                                                 t:A_Pending     6.39   -1.17   1.13
                                                                                                              t:A_Validating  2.23   -1.10  -1.06
                                                                                                              t:O_Accepted    6.39   -1.27   0.94
nach V. / keine                                                                                               t:A_Pending    -3.64    3.63   1.72
                                                                                                              t:A_Validating  1.06    2.20   0.61
                                                                                                              t:O_Accepted   -3.64    3.63   1.55
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                           t:A_Pending    -1.57   -0.13  -2.04
                                                                                                              t:A_Validating -1.64    0.22  -1.08
                                                                                                              t:O_Accepted   -1.57   -0.28  -1.27
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                              t:A_Pending     0.09   -1.15   1.14
                                                                                                              t:A_Validating  3.38    0.03   2.92
                                                                                                              t:O_Accepted    0.09   -1.28   0.86
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True t:A_Pending     3.40    0.39   0.62
                                                                                                              t:A_Validating  5.08    1.64   3.50
                                                                                                              t:O_Accepted    3.40    0.40   0.61
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                           t:A_Pending     1.23   -1.12  -0.67
                                                                                                              t:A_Validating  1.59   -0.19   1.50
                                                                                                              t:O_Accepted    1.23   -1.05  -1.12
nachlegen ab 2. Besuch / keine                                                                                t:A_Pending     1.61    1.60  -1.77
                                                                                                              t:A_Validating -0.25    1.20   2.95
                                                                                                              t:O_Accepted    1.61    1.51  -1.37
```

## Lage unter der Regel-Option: Restzeit und Meilensteine, wahr / Modelle
```
modell                                                                                                                         wahr  v3zdms  sw0sv
gruppe                                                                                                        merkmal                             
konzept / betrag_ab=11000                                                                                     rest            21.52   21.56  21.68
                                                                                                              t:A_Validating   8.55   12.83  10.25
konzept / betrag_unter=11000                                                                                  rest            20.42   23.24  21.58
                                                                                                              t:A_Pending     15.87   20.98  19.52
                                                                                                              t:A_Validating   9.86   14.12  10.85
                                                                                                              t:O_Accepted    15.87   20.97  20.44
leads / betrag_unter=11000                                                                                    rest            24.57   25.94  22.42
                                                                                                              t:A_Pending     20.35   21.17  20.42
                                                                                                              t:A_Validating  14.43   15.68  12.45
                                                                                                              t:O_Accepted    20.35   21.17  20.63
leads / keine                                                                                                 rest            20.54   22.70  23.99
                                                                                                              t:A_Pending     17.75   21.02  23.06
                                                                                                              t:A_Validating  13.27   13.58  14.59
                                                                                                              t:O_Accepted    17.75   21.12  23.05
nach V. / keine                                                                                               rest            23.07   18.04  21.96
                                                                                                              t:A_Pending     20.33   16.59  20.25
                                                                                                              t:A_Validating  11.11   10.95  11.92
                                                                                                              t:O_Accepted    20.33   16.59  20.24
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                           rest            23.16   22.10  25.35
                                                                                                              t:A_Pending     20.30   20.75  22.01
                                                                                                              t:A_Validating  14.21   12.70  13.41
                                                                                                              t:O_Accepted    20.30   20.63  21.20
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                              rest            20.20   20.57  19.18
                                                                                                              t:A_Pending     16.97   18.15  20.20
                                                                                                              t:A_Validating  10.98   11.07  12.50
                                                                                                              t:O_Accepted    16.97   18.28  20.19
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True rest            19.50   21.42  20.50
                                                                                                              t:A_Pending     16.96   19.88  20.05
                                                                                                              t:A_Validating  11.18   12.33  11.26
                                                                                                              t:O_Accepted    16.96   19.80  20.04
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                           rest            22.07   20.23  20.15
                                                                                                              t:A_Pending     16.23   20.41  18.86
                                                                                                              t:A_Validating  10.91   12.64  11.73
                                                                                                              t:O_Accepted    16.23   20.33  19.30
nachlegen ab 2. Besuch / keine                                                                                rest            19.68   17.93  20.29
                                                                                                              t:A_Pending     16.93   16.05  20.36
                                                                                                              t:A_Validating  11.06   10.31   9.29
                                                                                                              t:O_Accepted    16.93   16.14  19.97
```

