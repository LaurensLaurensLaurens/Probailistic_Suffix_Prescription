# Zielfreier Prüfstand im Simulator v3 (2026-12-02 08:46)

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
v3zsw0      10                          1.815                                     0.569                          5 / 10                                 0.68 / 2.14                              1.694                                     1.546                               0.863
v3zsi2      10                          1.819                                     0.448                          7 / 10                                 0.61 / 2.14                              1.654                                     1.508                               0.951
 v3zsg      10                          1.789                                     0.587                          8 / 10                                 0.72 / 2.14                              1.724                                     1.442                               0.904
 sw0sv      10                          1.717                                     0.426                          7 / 10                                 0.60 / 2.14                              1.591                                     1.544                               1.052
 v3ztl      10                          1.829                                     0.680                          8 / 10                                 0.44 / 2.14                              1.922                                     1.438                               0.764
  v3zd      10                          2.055                                     0.237                          6 / 10                                 0.65 / 2.14                              1.803                                     1.609                               2.219
 v3ze0      10                          1.956                                     0.409                          5 / 10                                 0.71 / 2.14                              1.809                                     1.724                               1.767
v3ze75      10                          2.094                                     0.252                          5 / 10                                 0.76 / 2.14                              1.760                                     1.646                               1.691
v3zsgk      10                          1.729                                     0.749                          8 / 10                                 0.90 / 2.14                              1.649                                     0.646                               0.792
```

## Restzeit-Wirkung je Zelle: wahr ± SE und Modelle
```
modell                                                                                                                 wahr  v3zdms  v3zsw0  v3zsi2  v3zsg  sw0sv  v3ztl  v3zd  v3ze0  v3ze75  v3zsgk
gruppe                                                                                                                                                                                               
konzept / betrag_ab=11000                                                                                      -0.65 ± 0.31    0.24    0.20   -0.24  -2.00  -0.47  -0.13  0.21   0.17    0.68   -2.10
konzept / betrag_unter=11000                                                                                   +4.12 ± 0.31    0.63    0.80    0.28   0.48   0.21   0.83  0.63   0.87    0.81    1.11
leads / betrag_unter=11000                                                                                     -3.08 ± 0.29   -1.17   -0.82   -0.79  -0.88   0.79  -0.27 -0.03  -0.59   -0.53   -0.51
leads / keine                                                                                                  +2.16 ± 0.28   -0.41   -0.14    0.07   0.47   1.12   0.23  0.24   0.68   -0.52    0.19
nach V. / keine                                                                                                +2.75 ± 0.30    1.97    1.98    1.89   1.43   0.31   1.61  2.24   2.17    2.16    0.20
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                            -2.78 ± 0.29    0.35    0.13    0.41  -0.51  -2.72  -0.26  0.87   0.85    0.75   -2.04
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                               -1.35 ± 0.32    0.58    0.42    0.53   0.12  -0.09   0.22  0.72   0.45    0.98   -1.06
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True  -1.58 ± 0.29    0.48    0.55    0.51   0.39   0.13  -0.21  1.04   0.50    0.67   -0.75
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                            +1.81 ± 0.25    0.37    0.32    0.31   0.11  -0.00   0.23  0.50   0.12    0.34   -0.80
nachlegen ab 2. Besuch / keine                                                                                 +1.10 ± 0.33    1.27    1.46    1.05   0.80   0.21  -0.46  0.02  -0.67    0.18   -0.20
```

## Meilensteine je Zelle: Wirkung wahr / Modelle
```
modell                                                                                                                        wahr  v3zdms  v3zsw0  v3zsi2  v3zsg  sw0sv  v3ztl  v3zd  v3ze0  v3ze75  v3zsgk
gruppe                                                                                                        merkmal                                                                                       
konzept / betrag_ab=11000                                                                                     t:A_Cancelled   8.93    3.30    2.55    3.31   3.49   3.42   2.05  1.22   2.58    1.42    3.43
                                                                                                              t:A_Pending     2.12   -0.20   -0.31   -0.59  -2.81  -1.69  -0.11  0.25  -0.89    0.45   -0.95
                                                                                                              t:A_Validating  5.80    0.65    0.79    0.83   0.85   2.57   0.88  0.97   1.46    1.23    2.48
                                                                                                              t:O_Accepted    2.12   -0.21   -0.28   -0.60  -2.83  -1.80  -0.13  0.25  -0.88    0.52   -0.91
konzept / betrag_unter=11000                                                                                  t:A_Cancelled   3.53    3.06    3.40    3.14   3.08   3.41   2.78  1.30   1.08    1.20    1.83
                                                                                                              t:A_Pending     3.37    0.06    0.13   -0.19  -0.07  -0.85   0.72  0.57   0.56    0.65    1.47
                                                                                                              t:A_Validating  3.16    0.63    0.80    0.78   0.65   1.81   0.85  1.04   1.39    1.22    1.89
                                                                                                              t:O_Accepted    3.37    0.07    0.10   -0.21  -0.05  -0.90   0.73  0.59   0.58    0.66    1.46
leads / betrag_unter=11000                                                                                    t:A_Cancelled  -6.06   -3.38   -2.63   -2.69  -3.17  -1.45  -0.46 -0.25  -1.18   -0.67   -1.69
                                                                                                              t:A_Pending    -1.73   -0.45   -0.25   -0.39  -0.21   1.01  -0.36 -0.01  -0.33   -0.49   -0.14
                                                                                                              t:A_Validating -2.40   -1.05   -0.88   -1.31  -1.04  -0.88  -0.41 -0.58  -1.19   -0.92   -0.95
                                                                                                              t:O_Accepted   -1.73   -0.44   -0.25   -0.39  -0.22   1.04  -0.34 -0.01  -0.29   -0.49   -0.08
leads / keine                                                                                                 t:A_Cancelled  -0.23   -2.04   -1.52   -1.50  -1.50  -0.53  -1.15 -0.04   0.10   -0.59   -1.95
                                                                                                              t:A_Pending     1.61    0.10    0.19    0.44   0.80   1.07   0.12  0.23   0.86   -0.64    0.25
                                                                                                              t:A_Validating -0.33   -0.64   -0.48   -0.57  -0.72  -0.63  -0.11 -0.41  -0.74   -0.70   -0.93
                                                                                                              t:O_Accepted    1.61    0.08    0.19    0.46   0.79   0.99   0.10  0.24   0.85   -0.67    0.24
nach V. / keine                                                                                               t:A_Cancelled   2.75    2.22    2.28    2.30   3.11  -0.19   1.69  2.45   2.35    2.40    0.57
                                                                                                              t:A_Pending     2.32    1.96    1.96    1.90   1.31   0.06   1.77  2.12   2.03    1.94    0.88
                                                                                                              t:A_Validating  1.86    1.86    1.67    1.97   1.85   0.46   1.08  2.03   1.98    1.86    1.14
                                                                                                              t:O_Accepted    2.32    2.00    1.96    1.86   1.33   0.05   1.76  2.10   1.98    1.88    0.89
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                           t:A_Cancelled  -4.90    1.20    0.64    1.38   1.56  -3.86  -0.42  1.11   0.70    0.96   -1.19
                                                                                                              t:A_Pending    -2.41    0.03   -0.16    0.25  -0.80  -2.34   0.06  0.76   0.76    0.57   -1.36
                                                                                                              t:A_Validating -1.82    0.12    0.02    0.55   0.12  -2.05  -0.62  0.69   0.73    0.60   -0.88
                                                                                                              t:O_Accepted   -2.41    0.05   -0.17    0.25  -0.79  -2.30   0.06  0.74   0.74    0.60   -1.39
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                              t:A_Cancelled   1.82   -0.11   -0.11    0.55   0.03   1.53   0.73  0.83   1.23    1.34    0.58
                                                                                                              t:A_Pending     1.00    0.99    0.79    1.08   0.82   0.14  -0.16  0.74   0.56    0.95    0.06
                                                                                                              t:A_Validating  3.07    1.02    0.87    2.15   1.79   2.66   1.09  0.78   1.17    1.17    0.90
                                                                                                              t:O_Accepted    1.00    0.98    0.80    1.10   0.84   0.14  -0.17  0.75   0.56    1.02    0.04
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True t:A_Cancelled   1.34   -1.37   -1.08   -0.22  -0.06   1.11  -1.88  1.11   1.62    0.69    1.26
                                                                                                              t:A_Pending     0.92    1.22    1.25    1.44   1.26   0.56   0.04  0.92   0.53    0.80    0.14
                                                                                                              t:A_Validating  3.29    1.47    1.50    2.55   2.34   3.26   1.78  1.18   1.10    0.99    0.85
                                                                                                              t:O_Accepted    0.91    1.20    1.25    1.44   1.24   0.51   0.05  0.89   0.53    0.76    0.12
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                           t:A_Cancelled  -0.02    0.01    0.10    0.77   0.68   1.20   0.52  0.19   0.31    0.12    0.62
                                                                                                              t:A_Pending     2.42    0.49    0.41    0.55   0.42   0.15  -0.07  0.54   0.07    0.47    0.02
                                                                                                              t:A_Validating  2.08    0.55    0.52    1.34   1.17   2.36   0.96  0.61   0.75    0.60    0.73
                                                                                                              t:O_Accepted    2.42    0.52    0.42    0.53   0.43   0.15  -0.05  0.55   0.07    0.48    0.04
nachlegen ab 2. Besuch / keine                                                                                t:A_Cancelled   1.43    0.98    1.73    2.07   1.93   0.76  -0.71  0.05  -0.09   -0.21    0.88
                                                                                                              t:A_Pending     1.22    1.71    1.74    1.61   1.50   0.43  -0.35  0.14  -0.54    0.33    0.79
                                                                                                              t:A_Validating  1.14    1.71    1.83    2.56   2.32   2.86   0.74  0.25   0.14    0.50    1.19
                                                                                                              t:O_Accepted    1.22    1.69    1.70    1.58   1.51   0.42  -0.30  0.12  -0.52    0.36    0.78
```

## Lage unter der Regel-Option: Restzeit und Meilensteine, wahr / Modelle
```
modell                                                                                                                         wahr  v3zdms  v3zsw0  v3zsi2  v3zsg  sw0sv  v3ztl   v3zd  v3ze0  v3ze75  v3zsgk
gruppe                                                                                                        merkmal                                                                                         
konzept / betrag_ab=11000                                                                                     rest            22.95   22.58   23.00   23.48  23.76  22.67  22.77  20.79  21.31   21.15   23.63
                                                                                                              t:A_Cancelled   24.99   23.21   22.68   23.09  21.94  20.36  22.38  20.45  19.49   21.33   27.28
                                                                                                              t:A_Pending     17.67   21.16   22.00   22.24  23.21  22.82  21.43  20.06  21.70   20.47   19.78
                                                                                                              t:A_Validating   8.42   13.78   13.78   13.79  13.14  11.02  12.98  12.73  12.75   12.75   11.16
                                                                                                              t:O_Accepted    17.67   21.14   21.98   22.24  23.21  22.97  21.43  20.01  21.64   20.47   19.78
konzept / betrag_unter=11000                                                                                  rest            19.35   22.39   23.05   23.17  22.60  21.69  22.64  20.56  21.44   20.85   21.13
                                                                                                              t:A_Cancelled   27.76   23.84   23.16   23.72  23.39  19.73  23.77  20.59  21.17   21.49   28.85
                                                                                                              t:A_Pending     16.03   20.91   21.77   21.68  21.18  21.60  20.89  19.84  20.78   20.01   17.34
                                                                                                              t:A_Validating  10.51   14.04   14.16   14.01  14.10  11.42  13.37  12.90  13.07   12.90   11.89
                                                                                                              t:O_Accepted    16.03   20.88   21.75   21.68  21.14  21.64  20.87  19.80  20.72   19.98   17.32
leads / betrag_unter=11000                                                                                    rest            23.36   23.49   24.16   24.08  23.78  22.81  23.65  21.15  22.43   21.90   22.36
                                                                                                              t:A_Cancelled   31.06   28.46   27.33   28.04  27.85  24.35  26.03  22.19  22.76   23.00   30.37
                                                                                                              t:A_Pending     19.19   21.09   21.85   21.67  21.35  21.67  21.90  20.17  21.27   20.76   19.08
                                                                                                              t:A_Validating  13.58   14.81   14.91   15.02  15.00  14.19  14.54  13.81  14.39   14.18   13.89
                                                                                                              t:O_Accepted    19.19   21.07   21.84   21.66  21.33  21.65  21.86  20.14  21.24   20.78   19.07
leads / keine                                                                                                 rest            22.10   23.10   23.74   24.06  22.68  22.78  23.25  21.15  21.80   22.32   22.33
                                                                                                              t:A_Cancelled   30.89   26.63   26.17   27.05  26.32  23.59  26.19  21.67  21.70   23.17   30.48
                                                                                                              t:A_Pending     19.66   21.30   22.10   22.33  21.13  21.80  21.66  20.48  21.32   21.56   19.70
                                                                                                              t:A_Validating  13.94   14.60   14.66   14.79  14.17  13.96  13.83  13.70  14.40   14.26   13.81
                                                                                                              t:O_Accepted    19.67   21.31   22.09   22.32  21.12  21.83  21.64  20.45  21.26   21.60   19.71
nach V. / keine                                                                                               rest            19.47   20.03   20.31   20.44  20.67  20.58  20.44  18.68  19.25   19.38   20.31
                                                                                                              t:A_Cancelled   28.68   23.35   22.80   23.16  22.08  22.26  22.43  19.45  19.64   20.49   27.94
                                                                                                              t:A_Pending     16.32   18.28   18.62   18.54  19.06  19.47  18.79  17.96  18.50   18.50   16.68
                                                                                                              t:A_Validating  10.88   11.94   11.95   11.83  11.90  11.62  11.96  11.44  11.60   11.70   11.14
                                                                                                              t:O_Accepted    16.32   18.25   18.61   18.54  19.03  19.48  18.78  17.94  18.46   18.55   16.69
nach V. / ziel_in=['Car', 'Existing loan takeover']                                                           rest            23.66   21.95   23.03   22.81  22.86  23.45  22.82  20.23  21.09   21.11   23.32
                                                                                                              t:A_Cancelled   31.79   24.41   24.30   24.41  23.72  25.38  25.01  20.55  21.08   21.87   30.19
                                                                                                              t:A_Pending     20.64   20.41   21.58   21.18  21.33  22.00  21.14  19.51  20.38   20.19   19.75
                                                                                                              t:A_Validating  14.59   13.79   14.22   13.55  13.68  14.27  14.16  12.84  13.14   13.02   13.58
                                                                                                              t:O_Accepted    20.64   20.38   21.57   21.15  21.29  21.91  21.13  19.48  20.35   20.20   19.77
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True                                              rest            20.45   19.68   20.31   20.45  19.97  19.56  20.59  17.81  17.91   18.40   19.94
                                                                                                              t:A_Cancelled   28.73   22.23   21.88   22.49  22.12  19.55  21.59  18.62  18.28   19.46   28.07
                                                                                                              t:A_Pending     16.90   18.00   18.73   18.72  18.29  18.67  19.37  16.91  17.07   17.41   16.54
                                                                                                              t:A_Validating  11.11   11.70   11.81   11.50  11.28  10.54  11.69  10.54  10.34   10.58   10.81
                                                                                                              t:O_Accepted    16.90   17.98   18.71   18.69  18.27  18.64  19.38  16.87  17.01   17.36   16.57
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True rest            21.21   20.32   20.85   21.26  20.55  19.39  21.41  17.61  18.41   18.60   20.59
                                                                                                              t:A_Cancelled   28.85   25.02   24.30   25.20  24.38  19.99  25.40  18.51  19.09   19.91   28.78
                                                                                                              t:A_Pending     17.38   18.09   18.66   18.80  18.38  18.28  19.52  16.80  17.28   17.46   17.23
                                                                                                              t:A_Validating  11.12   11.65   11.68   11.60  11.40  10.01  11.61  10.26  10.43   10.61   11.53
                                                                                                              t:O_Accepted    17.40   18.10   18.67   18.79  18.39  18.33  19.52  16.80  17.27   17.50   17.25
nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True                                           rest            20.57   19.48   20.10   20.35  19.86  19.58  20.28  18.09  18.37   18.63   19.79
                                                                                                              t:A_Cancelled   27.81   21.02   20.71   21.34  20.86  19.01  20.67  18.83  18.12   19.73   26.80
                                                                                                              t:A_Pending     16.09   18.00   18.61   18.71  18.31  18.96  19.12  17.07  17.65   17.65   16.38
                                                                                                              t:A_Validating  10.16   11.36   11.34   11.41  11.17  10.72  10.99  10.35   9.96   10.50   10.44
                                                                                                              t:O_Accepted    16.09   17.97   18.59   18.68  18.28  18.97  19.10  17.04  17.61   17.64   16.36
nachlegen ab 2. Besuch / keine                                                                                rest            20.00   19.38   20.01   20.39  19.85  18.33  20.31  17.27  17.62   17.32   18.84
                                                                                                              t:A_Cancelled   27.77   23.17   22.68   23.20  23.02  19.40  23.70  18.64  18.41   19.82   26.99
                                                                                                              t:A_Pending     17.05   17.38   18.07   18.29  17.82  17.33  18.46  15.99  16.33   15.89   15.57
                                                                                                              t:A_Validating  10.86   10.67   10.70   10.77  10.57   9.11  10.76   9.10   8.97    8.85    9.67
                                                                                                              t:O_Accepted    17.05   17.37   18.08   18.28  17.80  17.32  18.45  16.00  16.29   15.88   15.58
```

