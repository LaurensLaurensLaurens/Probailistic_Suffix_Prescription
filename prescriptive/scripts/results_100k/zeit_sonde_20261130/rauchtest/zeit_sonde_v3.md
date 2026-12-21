# Zeit-Sonde v3 – wo geht die Zeitwirkung verloren? (2026-11-30 19:56)

Zustände des Prüfstands v3 (6 je Zelle, wahre gelöste Option mit wahrer Fortsetzung), Zeiten ab dem Options-Event in Tagen. tf_mc = Teacher Forcing mit MC-Dropout (1 Durchläufe), tf_ohne = Teacher Forcing ohne Dropout, frei = gezogen wie online (3 Ziehungen). Wirkung = andere − Regel-Option. Spalt = Abstand vor dem ersten W_* start/resume nach der Option (Ort der eingebauten Verzögerung).

## Zusammenfassung Restzeit-Wirkung über die Zellen
```
modell     art  |Fehler| (d)  Korrelation  Vorzeichen richtig  Steigung (Modell auf wahr, durch 0)  mittlere |Wirkung|  wahr mittlere |Wirkung|
v3zdms   tf_mc          9.35         0.44                   6                                 0.11                3.79                     8.78
v3zdms tf_ohne          9.56         0.36                   7                                 0.07                3.80                     8.78
v3zdms    frei          9.99         0.33                   5                                 0.29                6.44                     8.78
 v3zts   tf_mc         10.08         0.10                   5                                 0.00                3.37                     8.78
 v3zts tf_ohne         10.44         0.06                   4                                -0.02                3.50                     8.78
 v3zts    frei         10.36         0.39                   6                                 0.41                6.95                     8.78
 v3ztl   tf_mc         10.06         0.06                   5                                -0.01                3.22                     8.78
 v3ztl tf_ohne         10.51        -0.02                   5                                -0.05                3.39                     8.78
 v3ztl    frei         13.20        -0.19                   6                                -0.25                8.68                     8.78
```

## Restzeit-Wirkung je Zelle
```
                                                                 zelle n Regel/andere   wahr    SE  v3zdms tf_mc  v3zdms tf_ohne  v3zdms frei  v3zts tf_mc  v3zts tf_ohne  v3zts frei  v3ztl tf_mc  v3ztl tf_ohne  v3ztl frei
                                             konzept / betrag_ab=11000            4/2   0.36 18.51          4.44            5.20        -0.22         1.88           2.99        0.09         2.16           3.47       -1.07
                                          konzept / betrag_unter=11000            4/2  -4.41  4.57         11.43           11.25        10.66        14.76          15.01        6.02        12.80          12.79       16.98
                                                         leads / keine            3/3  -0.31 11.04         -1.28           -0.73        -6.89         1.53           1.70       -5.54         1.95           2.19      -15.92
                                            leads / betrag_unter=11000            1/5 -14.37   NaN          4.09            5.41       -21.85         4.02           5.02      -30.89         4.82           6.04       -7.23
                   nach V. / ziel_in=['Car', 'Existing loan takeover']            4/2 -16.98  6.45         -2.00           -0.76        -9.07        -0.49           0.61       -7.71        -0.97           0.35       28.42
                                                       nach V. / keine            4/2  19.86 14.00          6.69            5.94        -0.67         5.73           5.28        2.16         3.83           3.30        4.82
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True            3/3  -7.17 13.13         -1.39           -1.13         9.18        -3.24          -2.71        8.43        -2.39          -2.06       -4.21
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True            4/2  -6.54  8.83          0.76            0.99         3.50         0.18           0.44        5.93         0.91           1.13        3.47
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau            3/3  -4.50  4.51          0.46           -0.62        -0.51        -0.55          -0.85       -2.19        -2.10          -2.19       -1.32
                                        nachlegen ab 2. Besuch / keine            4/2  13.26  5.25          5.32            5.97         1.87        -1.38          -0.39       -0.54        -0.25           0.40        3.38
```

## Wirkung auf den Effekt-Spalt je Zelle
```
                                                                 zelle n Regel/andere  wahr   SE  v3zdms tf_mc  v3zdms tf_ohne  v3zdms frei  v3zts tf_mc  v3zts tf_ohne  v3zts frei  v3ztl tf_mc  v3ztl tf_ohne  v3ztl frei
                                             konzept / betrag_ab=11000            4/2  0.00 0.00         -0.23           -0.11        -0.18        -0.40          -0.23       -0.35        -0.42          -0.20        0.22
                                          konzept / betrag_unter=11000            4/2 -0.77 0.06         -0.36           -0.36         1.19        -0.47          -0.46        0.91        -0.43          -0.42        0.67
                                                         leads / keine            3/3 -0.74 0.33         -1.56           -1.87        -1.48        -1.56          -1.86       -1.47        -1.31          -1.52       -1.39
                                            leads / betrag_unter=11000            1/5 -0.93  NaN         -0.66           -0.38        -1.97        -0.41          -0.28       -1.94        -0.75          -0.46       -1.71
                   nach V. / ziel_in=['Car', 'Existing loan takeover']            4/2 -1.76 1.50         -0.39           -0.48        -2.31        -0.57          -0.67       -2.44        -0.81          -0.83       -1.69
                                                       nach V. / keine            4/2  1.48 1.47          1.33            1.50         0.05         1.07           1.13        0.21         1.23           1.34        0.42
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True            3/3 -0.00 0.00          0.01           -0.00        -0.01         0.01          -0.00       -0.01         0.01          -0.00       -0.01
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True            4/2  0.68 1.64          0.43            0.80         1.15         0.40           0.73        1.08         0.48           0.89        1.44
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau            3/3 -0.01 1.38         -0.03           -0.09         1.65        -0.13          -0.18        1.74         0.07          -0.04       -0.39
                                        nachlegen ab 2. Besuch / keine            4/2 -1.82 1.12         -0.32            0.06        -2.73        -0.63          -0.22       -2.38        -0.70          -0.52       -0.39
```

## Lage: Restzeit unter der Regel-Option je Zelle
```
                                                                 zelle  wahr  v3zdms tf_mc  v3zdms tf_ohne  v3zdms frei  v3zts tf_mc  v3zts tf_ohne  v3zts frei  v3ztl tf_mc  v3ztl tf_ohne  v3ztl frei
                                             konzept / betrag_ab=11000 21.12         16.85           16.92        13.53        18.10          18.02       15.63        17.47          17.44       17.24
                                          konzept / betrag_unter=11000 27.66         16.84           17.10        20.13        16.56          16.96       23.72        16.60          16.95       15.90
                                                         leads / keine 18.68         20.01           19.80        24.25        19.19          19.23       24.72        17.63          17.58       35.74
                                            leads / betrag_unter=11000 32.20         21.79           20.84        43.14        21.52          21.00       54.17        20.66          19.81       24.14
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] 30.43         25.00           24.52        21.90        26.07          25.67       23.51        24.51          23.92       18.04
                                                       nach V. / keine 22.45         20.72           21.20        14.74        21.84          22.26       13.24        21.17          21.66       14.61
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True 24.20         19.75           19.63        17.11        22.01          21.63       18.12        19.87          19.73       28.98
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True 18.91         19.06           19.25        16.55        20.75          21.11       18.09        19.11          19.43       20.54
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau 15.70         20.10           20.21        28.35        19.54          19.92       29.35        20.07          20.23       18.27
                                        nachlegen ab 2. Besuch / keine 18.74         20.88           20.65        23.43        23.90          23.65       25.97        22.52          22.35       16.99
```

Laufzeit 115 s
