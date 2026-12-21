# Hybrid-Probe v3 – Event-Pfad oder Zeit-Exposure? (2026-11-30 22:49)

Gleiche Zustände wie zeit_sonde_v3.md. tf_mc = wahre Events + wahre Zeiten, hybrid = wahre Events + eigene gezogene Zeiten (1 Durchläufe, MC-Dropout), frei = gezogene Events + gezogene Zeiten (30 Ziehungen). Wirkung = andere − Regel-Option, Tage. Zerlegung des Verlusts tf_mc → frei: Zeit-Anteil = Wirkung tf_mc − hybrid (gepaart, gleiche Events), Event-Anteil = hybrid − frei; SE aus den Differenzen je Zustand. Lesart: hybrid ≈ tf_mc → Zeit-Exposure harmlos, Verlust liegt im Event-Pfad; hybrid ≈ frei → eigene Zeiten zerstören die Wirkung.

## Zusammenfassung
```
modell    art  Rest mittlere |Wirkung|  Rest Steigung auf tf_mc  Rest Korrelation mit tf_mc  Rest Steigung auf wahr  Spalt |Fehler|  Lage Regel-Option Mittel
v3zdms  tf_mc                     3.79                     1.00                        1.00                    0.11            0.50                     20.10
v3zdms hybrid                     4.42                     1.02                        0.89                    0.10            0.49                     20.32
v3zdms   frei                     6.44                     0.22                        0.26                    0.29            0.89                     22.31
 v3zts  tf_mc                     3.37                     1.00                        1.00                    0.00            0.52                     20.95
 v3zts hybrid                     4.58                     1.05                        0.93                    0.01            0.52                     21.25
 v3zts   frei                     6.95                    -0.18                        0.01                    0.41            0.84                     24.65
 v3ztl  tf_mc                     3.22                     1.00                        1.00                   -0.01            0.41                     19.96
 v3ztl hybrid                     4.40                     1.08                        0.91                    0.01            0.40                     20.05
 v3ztl   frei                     8.68                     0.70                        0.20                   -0.25            0.68                     21.04
```

## Zerlegung des Verlusts (Mittel über Zellen)
```
modell  mittlere |Wirkung| tf_mc  mittlere |Zeit-Anteil| (tf−hyb)  mittlere SE Zeit  mittlere |Event-Anteil| (hyb−frei)  mittlere SE Event
v3zdms                      3.79                             1.77              2.16                                8.01               8.68
 v3zts                      3.37                             1.64              1.87                                9.31               8.94
 v3ztl                      3.22                             1.64              1.75                                7.72              12.14
```

## Restzeit-Wirkung je Zelle
```
                                                                 zelle   wahr  v3zdms tf_mc  v3zdms hybrid  v3zdms frei  v3zts tf_mc  v3zts hybrid  v3zts frei  v3ztl tf_mc  v3ztl hybrid  v3ztl frei
                                             konzept / betrag_ab=11000   0.36          4.44           4.23        -0.22         1.88          1.97        0.09         2.16          2.24       -1.07
                                          konzept / betrag_unter=11000  -4.41         11.43          10.15        10.66        14.76         13.14        6.02        12.80         11.84       16.98
                                                         leads / keine  -0.31         -1.28           0.97        -6.89         1.53          3.09       -5.54         1.95          3.69      -15.92
                                            leads / betrag_unter=11000 -14.37          4.09           6.26       -21.85         4.02          5.87      -30.89         4.82          6.16       -7.23
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] -16.98         -2.00           0.83        -9.07        -0.49          2.45       -7.71        -0.97          1.76       28.42
                                                       nach V. / keine  19.86          6.69           9.49        -0.67         5.73          8.59        2.16         3.83          7.33        4.82
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True  -7.17         -1.39          -5.12         9.18        -3.24         -6.96        8.43        -2.39         -6.09       -4.21
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True  -6.54          0.76           2.27         3.50         0.18          1.82        5.93         0.91          2.51        3.47
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau  -4.50          0.46           0.45        -0.51        -0.55         -0.46       -2.19        -2.10         -2.00       -1.32
                                        nachlegen ab 2. Besuch / keine  13.26          5.32           4.46         1.87        -1.38         -1.43       -0.54        -0.25          0.37        3.38
```

## Zerlegung je Zelle
```
                                                                 zelle   wahr  v3zdms Zeit (tf−hyb)  v3zdms SE Zeit  v3zdms Event (hyb−frei)  v3zdms SE Event  v3zts Zeit (tf−hyb)  v3zts SE Zeit  v3zts Event (hyb−frei)  v3zts SE Event  v3ztl Zeit (tf−hyb)  v3ztl SE Zeit  v3ztl Event (hyb−frei)  v3ztl SE Event
                                             konzept / betrag_ab=11000   0.36                  0.21            1.04                     4.45             5.86                -0.10           0.40                    1.89            6.51                -0.08           0.62                    3.31            6.21
                                          konzept / betrag_unter=11000  -4.41                  1.28            1.40                    -0.51             5.20                 1.62           0.72                    7.11            6.94                 0.96           1.05                   -5.14            5.07
                                                         leads / keine  -0.31                 -2.25            1.30                     7.87             5.65                -1.57           1.84                    8.64            4.74                -1.74           1.24                   19.60           12.08
                                            leads / betrag_unter=11000 -14.37                 -2.16             NaN                    28.11              NaN                -1.84            NaN                   36.76             NaN                -1.35            NaN                   13.39             NaN
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] -16.98                 -2.83            3.70                     9.91            11.33                -2.95           2.29                   10.16           10.59                -2.73           1.60                  -26.66           29.13
                                                       nach V. / keine  19.86                 -2.81            3.64                    10.16            13.95                -2.86           4.22                    6.44           15.66                -3.50           4.88                    2.51           15.90
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True  -7.17                  3.73            4.14                   -14.29             9.05                 3.72           4.11                  -15.39            9.19                 3.71           4.32                   -1.88           16.47
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True  -6.54                 -1.51            0.75                    -1.23             6.82                -1.64           0.26                   -4.11            7.41                -1.61           0.36                   -0.96            8.53
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau  -4.50                  0.01            1.13                     0.96            10.94                -0.09           1.08                    1.73           10.66                -0.10           1.02                   -0.68            4.15
                                        nachlegen ab 2. Besuch / keine  13.26                  0.86            2.32                     2.59             9.34                 0.05           1.91                   -0.89            8.78                -0.61           0.69                   -3.02           11.72
```

## Effekt-Spalt-Wirkung je Zelle
```
                                                                 zelle  wahr  v3zdms tf_mc  v3zdms hybrid  v3zdms frei  v3zts tf_mc  v3zts hybrid  v3zts frei  v3ztl tf_mc  v3ztl hybrid  v3ztl frei
                                             konzept / betrag_ab=11000  0.00         -0.23          -0.28        -0.18        -0.40         -0.42       -0.35        -0.42         -0.43        0.22
                                          konzept / betrag_unter=11000 -0.77         -0.36          -0.31         1.19        -0.47         -0.38        0.91        -0.43         -0.35        0.67
                                                         leads / keine -0.74         -1.56          -1.68        -1.48        -1.56         -1.69       -1.47        -1.31         -1.35       -1.39
                                            leads / betrag_unter=11000 -0.93         -0.66          -0.54        -1.97        -0.41         -0.36       -1.94        -0.75         -0.47       -1.71
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] -1.76         -0.39          -0.30        -2.31        -0.57         -0.48       -2.44        -0.81         -0.71       -1.69
                                                       nach V. / keine  1.48          1.33           1.45         0.05         1.07          0.98        0.21         1.23          1.29        0.42
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True -0.00          0.01          -0.01        -0.01         0.01         -0.01       -0.01         0.01         -0.01       -0.01
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True  0.68          0.43           0.67         1.15         0.40          0.64        1.08         0.48          0.79        1.44
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau -0.01         -0.03          -0.17         1.65        -0.13         -0.27        1.74         0.07         -0.15       -0.39
                                        nachlegen ab 2. Besuch / keine -1.82         -0.32          -0.67        -2.73        -0.63         -0.99       -2.38        -0.70         -1.27       -0.39
```

## Lage: Restzeit unter der Regel-Option je Zelle
```
                                                                 zelle  wahr  v3zdms tf_mc  v3zdms hybrid  v3zdms frei  v3zts tf_mc  v3zts hybrid  v3zts frei  v3ztl tf_mc  v3ztl hybrid  v3ztl frei
                                             konzept / betrag_ab=11000 21.12         16.85          17.39        13.53        18.10         18.83       15.63        17.47         17.85       17.24
                                          konzept / betrag_unter=11000 27.66         16.84          17.05        20.13        16.56         16.95       23.72        16.60         16.89       15.90
                                                         leads / keine 18.68         20.01          18.76        24.25        19.19         18.56       24.72        17.63         16.75       35.74
                                            leads / betrag_unter=11000 32.20         21.79          20.87        43.14        21.52         21.27       54.17        20.66         19.74       24.14
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] 30.43         25.00          24.53        21.90        26.07         24.59       23.51        24.51         23.09       18.04
                                                       nach V. / keine 22.45         20.72          21.42        14.74        21.84         22.71       13.24        21.17         21.60       14.61
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True 24.20         19.75          23.42        17.11        22.01         25.91       18.12        19.87         23.75       28.98
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True 18.91         19.06          19.30        16.55        20.75         20.90       18.09        19.11         19.18       20.54
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau 15.70         20.10          19.79        28.35        19.54         19.38       29.35        20.07         19.78       18.27
                                        nachlegen ab 2. Besuch / keine 18.74         20.88          20.69        23.43        23.90         23.41       25.97        22.52         21.87       16.99
```

Laufzeit 32 s
