# Zielfreier Prüfstand im Simulator v3 (2026-11-30 18:40)

Wahrheit: 94960 geloste Zustände (eine Entscheidung je Fall, Bank sonst, Effekte v3), 80 Läufe. Wirkung = andere Option − Regel-Option; Zeiten in Tagen ab dem Entscheidungs-Event (t: = bis zum ersten Auftreten, nur Fälle mit Auftreten), rest = Restzeit. Zelle = Gruppe / Teilgruppe der Effektregeln.

## Wahre Wirkung je Zelle (andere − Regel, ± SE)
```
merkmal                                                                                                        Zustände          rest      n_events t:O_Sent (mail and online) t:W_Call after offers t:A_Validating  t:O_Accepted   t:A_Pending t:A_Cancelled ende_A_Pending ende_A_Cancelled cnt:O_Create Offer
gruppe                                                                                                                                                                                                                                                                                                          
konzept / betrag_ab=11000                                                                                          8766  -0.65 ± 0.31  +4.17 ± 0.53               +1.25 ± 0.04          +0.98 ± 0.04   +5.80 ± 0.21  +2.12 ± 0.52  +2.12 ± 0.52  +8.93 ± 0.62   +0.57 ± 0.01     -0.55 ± 0.01       +0.19 ± 0.02
konzept / betrag_unter=11000                                                                                       7954  +4.12 ± 0.31  +0.34 ± 0.45               +2.05 ± 0.04          +1.83 ± 0.05   +3.16 ± 0.20  +3.37 ± 0.34  +3.37 ± 0.34  +3.53 ± 0.57   -0.05 ± 0.01     +0.05 ± 0.01       +0.06 ± 0.02
leads / betrag_unter=11000                                                                                         9815  -3.08 ± 0.29  +7.80 ± 0.42               -1.69 ± 0.04          -1.55 ± 0.04   -2.40 ± 0.21  -1.73 ± 0.36  -1.73 ± 0.36  -6.06 ± 0.49   -0.05 ± 0.01     +0.03 ± 0.01       +0.01 ± 0.02
leads / keine                                                                                                     10673  +2.16 ± 0.28  +7.50 ± 0.41               +0.23 ± 0.05          +0.21 ± 0.05   -0.33 ± 0.20  +1.61 ± 0.33  +1.61 ± 0.33  -0.23 ± 0.55   -0.12 ± 0.01     +0.11 ± 0.01       -0.02 ± 0.02
nach V. / keine                                                                                                    8969  +2.75 ± 0.30  +2.71 ± 0.41               +1.25 ± 0.06          +0.97 ± 0.06   +1.86 ± 0.20  +2.32 ± 0.33  +2.32 ± 0.33  +2.75 ± 0.59   -0.03 ± 0.01     +0.02 ± 0.01       -0.01 ± 0.02
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                               10059  -2.78 ± 0.29  +2.75 ± 0.40               +0.73 ± 0.04          +0.51 ± 0.04   -1.82 ± 0.21  -2.41 ± 0.33  -2.41 ± 0.33  -4.90 ± 0.55   -0.02 ± 0.01     +0.02 ± 0.01       +0.00 ± 0.02
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                                   7501  -1.35 ± 0.32  +1.75 ± 0.39               +0.03 ± 0.01          +0.03 ± 0.01   +3.07 ± 0.24  +1.00 ± 0.35  +1.00 ± 0.35  +1.82 ± 0.98   +0.24 ± 0.01     -0.22 ± 0.01       +1.40 ± 0.02
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True      9841  -1.58 ± 0.29  +4.94 ± 0.35               +0.06 ± 0.01          -0.03 ± 0.03   +3.29 ± 0.21  +0.91 ± 0.32  +0.92 ± 0.32  +1.34 ± 0.76   +0.25 ± 0.01     -0.23 ± 0.01       +1.36 ± 0.02
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                               13269  +1.81 ± 0.25  +4.50 ± 0.40               +0.05 ± 0.01          +0.01 ± 0.00   +2.08 ± 0.18  +2.42 ± 0.30  +2.42 ± 0.30  -0.02 ± 0.39   -0.03 ± 0.01     +0.04 ± 0.01       +1.30 ± 0.01
nachlegen ab 2. Besuch / keine                                                                                     8113  +1.10 ± 0.33  +4.50 ± 0.46               +0.20 ± 0.03          +0.38 ± 0.24   +1.14 ± 0.25  +1.22 ± 0.38  +1.22 ± 0.38  +1.43 ± 0.62   -0.01 ± 0.01     -0.01 ± 0.01       +1.31 ± 0.02
```

## Wahre Lage unter der Regel-Option je Zelle (Tage bzw. Anteil)
```
merkmal                                                                                                         rest  n_events  t:O_Sent (mail and online)  t:W_Call after offers  t:A_Validating  t:O_Accepted  t:A_Pending  t:A_Cancelled  ende_A_Pending  ende_A_Cancelled  cnt:O_Create Offer
gruppe                                                                                                                                                                                                                                                                                           
konzept / betrag_ab=11000                                                                                      22.95     31.95                        0.59                   0.56            8.42         17.67        17.67          24.99            0.16              0.73                1.36
konzept / betrag_unter=11000                                                                                   19.35     33.52                        0.62                   0.56           10.51         16.03        16.03          27.76            0.60              0.30                1.36
leads / betrag_unter=11000                                                                                     23.36     36.34                        2.53                   2.20           13.58         19.19        19.19          31.06            0.55              0.36                1.41
leads / keine                                                                                                  22.10     38.43                        1.71                   1.43           13.94         19.67        19.66          30.89            0.69              0.23                1.52
nach V. / keine                                                                                                19.47     32.89                        0.50                   0.43           10.88         16.32        16.32          28.68            0.66              0.26                1.42
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                            23.66     33.06                        0.62                   0.54           14.59         20.64        20.64          31.79            0.63              0.28                1.45
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                               20.45     30.23                        0.00                   0.00           11.11         16.90        16.90          28.73            0.61              0.30                0.29
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True  21.21     26.75                        0.00                   0.08           11.12         17.40        17.38          28.85            0.58              0.34                0.28
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                            20.57     30.15                        0.00                   0.00           10.16         16.09        16.09          27.81            0.53              0.38                0.29
nachlegen ab 2. Besuch / keine                                                                                 20.00     27.93                        0.00                   5.77           10.86         17.05        17.05          27.77            0.64              0.28                0.35
```

## Zusammenfassung je Modell (Zeitseite)
```
     modell  Zellen  Restzeit-Wirkung |Fehler| (d)  Restzeit-Wirkung Korrelation über Zellen Vorzeichen richtig (wahr |z|>2) Restzeit-Wirkung Modell / wahr (Mittel |·|)  Meilensteine-Wirkung |Fehler| (d)  Lage Ereigniszeiten (Regel) |Fehler| (d)  Lage Restzeit (Regel) |Fehler| (d)
     v3zdms      10                          1.836                                     0.481                          5 / 10                                 0.75 / 2.14                              1.688                                     1.372                               1.016
      v3ztl      10                          1.829                                     0.680                          8 / 10                                 0.44 / 2.14                              1.922                                     1.438                               0.764
      sw0sv      10                          1.717                                     0.426                          7 / 10                                 0.60 / 2.14                              1.591                                     1.544                               1.052
simv3_basis      10                          2.077                                     0.214                          4 / 10                                 0.67 / 2.14                              2.060                                     1.692                               1.159
      v3zts      10                          1.832                                     0.530                          7 / 10                                 0.52 / 2.14                              1.744                                     1.574                               1.280
```

## Restzeit-Wirkung je Zelle: wahr ± SE und Modelle
```
modell                                                                                                                 wahr  v3zdms  v3ztl  sw0sv  simv3_basis  v3zts
gruppe                                                                                                                                                               
konzept / betrag_ab=11000                                                                                      -0.65 ± 0.31    0.24  -0.13  -0.47         0.64  -0.06
konzept / betrag_unter=11000                                                                                   +4.12 ± 0.31    0.63   0.83   0.21         0.53   0.39
leads / betrag_unter=11000                                                                                     -3.08 ± 0.29   -1.17  -0.27   0.79        -0.39  -0.87
leads / keine                                                                                                  +2.16 ± 0.28   -0.41   0.23   1.12         0.15  -0.38
nach V. / keine                                                                                                +2.75 ± 0.30    1.97   1.61   0.31         2.56   2.00
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                            -2.78 ± 0.29    0.35  -0.26  -2.72         1.14  -0.15
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                               -1.35 ± 0.32    0.58   0.22  -0.09         0.31   0.47
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True  -1.58 ± 0.29    0.48  -0.21   0.13         0.53   0.24
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                            +1.81 ± 0.25    0.37   0.23  -0.00        -0.14   0.37
nachlegen ab 2. Besuch / keine                                                                                 +1.10 ± 0.33    1.27  -0.46   0.21        -0.26   0.29
```

## Meilensteine je Zelle: Wirkung wahr / Modelle
```
modell                                                                                                                        wahr  v3zdms  v3ztl  sw0sv  simv3_basis  v3zts
gruppe                                                                                                        merkmal                                                       
konzept / betrag_ab=11000                                                                                     t:A_Cancelled   8.93    3.30   2.05   3.42         0.66   2.98
                                                                                                              t:A_Pending     2.12   -0.20  -0.11  -1.69         0.55  -0.52
                                                                                                              t:A_Validating  5.80    0.65   0.88   2.57         0.32   0.74
                                                                                                              t:O_Accepted    2.12   -0.21  -0.13  -1.80         0.61  -0.52
konzept / betrag_unter=11000                                                                                  t:A_Cancelled   3.53    3.06   2.78   3.41         0.94   2.99
                                                                                                              t:A_Pending     3.37    0.06   0.72  -0.85         0.25  -0.17
                                                                                                              t:A_Validating  3.16    0.63   0.85   1.81         0.16   0.51
                                                                                                              t:O_Accepted    3.37    0.07   0.73  -0.90         0.22  -0.17
leads / betrag_unter=11000                                                                                    t:A_Cancelled  -6.06   -3.38  -0.46  -1.45        -0.74  -2.16
                                                                                                              t:A_Pending    -1.73   -0.45  -0.36   1.01        -0.39  -0.39
                                                                                                              t:A_Validating -2.40   -1.05  -0.41  -0.88        -0.48  -0.97
                                                                                                              t:O_Accepted   -1.73   -0.44  -0.34   1.04        -0.35  -0.41
leads / keine                                                                                                 t:A_Cancelled  -0.23   -2.04  -1.15  -0.53         0.66  -1.74
                                                                                                              t:A_Pending     1.61    0.10   0.12   1.07        -0.04   0.04
                                                                                                              t:A_Validating -0.33   -0.64  -0.11  -0.63        -0.41  -0.78
                                                                                                              t:O_Accepted    1.61    0.08   0.10   0.99        -0.06   0.01
nach V. / keine                                                                                               t:A_Cancelled   2.75    2.22   1.69  -0.19         2.98   2.46
                                                                                                              t:A_Pending     2.32    1.96   1.77   0.06         2.43   1.95
                                                                                                              t:A_Validating  1.86    1.86   1.08   0.46         1.97   1.97
                                                                                                              t:O_Accepted    2.32    2.00   1.76   0.05         2.44   1.95
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                           t:A_Cancelled  -4.90    1.20  -0.42  -3.86         1.35   0.65
                                                                                                              t:A_Pending    -2.41    0.03   0.06  -2.34         1.09  -0.44
                                                                                                              t:A_Validating -1.82    0.12  -0.62  -2.05         0.76  -0.20
                                                                                                              t:O_Accepted   -2.41    0.05   0.06  -2.30         1.08  -0.44
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                              t:A_Cancelled   1.82   -0.11   0.73   1.53         0.26  -0.06
                                                                                                              t:A_Pending     1.00    0.99  -0.16   0.14         0.27   0.78
                                                                                                              t:A_Validating  3.07    1.02   1.09   2.66         0.33   0.99
                                                                                                              t:O_Accepted    1.00    0.98  -0.17   0.14         0.23   0.80
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True t:A_Cancelled   1.34   -1.37  -1.88   1.11        -0.10  -1.64
                                                                                                              t:A_Pending     0.92    1.22   0.04   0.56         0.73   0.88
                                                                                                              t:A_Validating  3.29    1.47   1.78   3.26         0.72   1.29
                                                                                                              t:O_Accepted    0.91    1.20   0.05   0.51         0.75   0.86
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                           t:A_Cancelled  -0.02    0.01   0.52   1.20        -0.40   0.23
                                                                                                              t:A_Pending     2.42    0.49  -0.07   0.15         0.06   0.38
                                                                                                              t:A_Validating  2.08    0.55   0.96   2.36         0.10   0.56
                                                                                                              t:O_Accepted    2.42    0.52  -0.05   0.15         0.04   0.38
nachlegen ab 2. Besuch / keine                                                                                t:A_Cancelled   1.43    0.98  -0.71   0.76        -0.94   0.02
                                                                                                              t:A_Pending     1.22    1.71  -0.35   0.43        -0.06   0.78
                                                                                                              t:A_Validating  1.14    1.71   0.74   2.86         0.18   0.94
                                                                                                              t:O_Accepted    1.22    1.69  -0.30   0.42        -0.01   0.75
```

## Lage unter der Regel-Option: Restzeit und Meilensteine, wahr / Modelle
```
modell                                                                                                                         wahr  v3zdms  v3ztl  sw0sv  simv3_basis  v3zts
gruppe                                                                                                        merkmal                                                        
konzept / betrag_ab=11000                                                                                     rest            22.95   22.58  22.77  22.67        22.03  23.88
                                                                                                              t:A_Cancelled   24.99   23.21  22.38  20.36        21.86  23.47
                                                                                                              t:A_Pending     17.67   21.16  21.43  22.82        20.93  22.68
                                                                                                              t:A_Validating   8.42   13.78  12.98  11.02        13.07  13.21
                                                                                                              t:O_Accepted    17.67   21.14  21.43  22.97        20.86  22.65
konzept / betrag_unter=11000                                                                                  rest            19.35   22.39  22.64  21.69        22.23  23.20
                                                                                                              t:A_Cancelled   27.76   23.84  23.77  19.73        21.53  23.71
                                                                                                              t:A_Pending     16.03   20.91  20.89  21.60        21.40  21.94
                                                                                                              t:A_Validating  10.51   14.04  13.37  11.42        13.32  13.41
                                                                                                              t:O_Accepted    16.03   20.88  20.87  21.64        21.34  21.91
leads / betrag_unter=11000                                                                                    rest            23.36   23.49  23.65  22.81        23.01  24.68
                                                                                                              t:A_Cancelled   31.06   28.46  26.03  24.35        22.96  28.57
                                                                                                              t:A_Pending     19.19   21.09  21.90  21.67        21.83  22.52
                                                                                                              t:A_Validating  13.58   14.81  14.54  14.19        13.68  14.53
                                                                                                              t:O_Accepted    19.19   21.07  21.86  21.65        21.72  22.50
leads / keine                                                                                                 rest            22.10   23.10  23.25  22.78        22.80  24.59
                                                                                                              t:A_Cancelled   30.89   26.63  26.19  23.59        22.00  27.20
                                                                                                              t:A_Pending     19.66   21.30  21.66  21.80        21.74  22.97
                                                                                                              t:A_Validating  13.94   14.60  13.83  13.96        13.65  14.49
                                                                                                              t:O_Accepted    19.67   21.31  21.64  21.83        21.66  22.97
nach V. / keine                                                                                               rest            19.47   20.03  20.44  20.58        20.48  21.52
                                                                                                              t:A_Cancelled   28.68   23.35  22.43  22.26        19.63  23.82
                                                                                                              t:A_Pending     16.32   18.28  18.79  19.47        19.41  20.02
                                                                                                              t:A_Validating  10.88   11.94  11.96  11.62        11.50  11.78
                                                                                                              t:O_Accepted    16.32   18.25  18.78  19.48        19.34  20.01
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                           rest            23.66   21.95  22.82  23.45        22.01  23.07
                                                                                                              t:A_Cancelled   31.79   24.41  25.01  25.38        21.86  24.59
                                                                                                              t:A_Pending     20.64   20.41  21.14  22.00        20.85  21.71
                                                                                                              t:A_Validating  14.59   13.79  14.16  14.27        12.88  13.54
                                                                                                              t:O_Accepted    20.64   20.38  21.13  21.91        20.78  21.68
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                              rest            20.45   19.68  20.59  19.56        19.64  20.79
                                                                                                              t:A_Cancelled   28.73   22.23  21.59  19.55        18.92  22.40
                                                                                                              t:A_Pending     16.90   18.00  19.37  18.67        18.69  19.29
                                                                                                              t:A_Validating  11.11   11.70  11.69  10.54        10.61  11.32
                                                                                                              t:O_Accepted    16.90   17.98  19.38  18.64        18.64  19.27
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True rest            21.21   20.32  21.41  19.39        19.80  21.54
                                                                                                              t:A_Cancelled   28.85   25.02  25.40  19.99        20.06  25.33
                                                                                                              t:A_Pending     17.38   18.09  19.52  18.28        18.43  19.53
                                                                                                              t:A_Validating  11.12   11.65  11.61  10.01        10.16  11.44
                                                                                                              t:O_Accepted    17.40   18.10  19.52  18.33        18.36  19.53
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                           rest            20.57   19.48  20.28  19.58        19.97  20.52
                                                                                                              t:A_Cancelled   27.81   21.02  20.67  19.01        19.10  21.08
                                                                                                              t:A_Pending     16.09   18.00  19.12  18.96        18.89  19.25
                                                                                                              t:A_Validating  10.16   11.36  10.99  10.72        10.58  10.96
                                                                                                              t:O_Accepted    16.09   17.97  19.10  18.97        18.84  19.24
nachlegen ab 2. Besuch / keine                                                                                rest            20.00   19.38  20.31  18.33        18.74  20.85
                                                                                                              t:A_Cancelled   27.77   23.17  23.70  19.40        19.43  23.94
                                                                                                              t:A_Pending     17.05   17.38  18.46  17.33        17.15  18.95
                                                                                                              t:A_Validating  10.86   10.67  10.76   9.11         8.80  10.72
                                                                                                              t:O_Accepted    17.05   17.37  18.45  17.32        17.04  18.94
```

