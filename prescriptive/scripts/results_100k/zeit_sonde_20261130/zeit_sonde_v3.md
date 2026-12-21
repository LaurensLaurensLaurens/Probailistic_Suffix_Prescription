# Zeit-Sonde v3 – wo geht die Zeitwirkung verloren? (2026-11-30 21:12)

Zustände des Prüfstands v3 (300 je Zelle, wahre gelöste Option mit wahrer Fortsetzung), Zeiten ab dem Options-Event in Tagen. tf_mc = Teacher Forcing mit MC-Dropout (4 Durchläufe), tf_ohne = Teacher Forcing ohne Dropout, frei = gezogen wie online (30 Ziehungen). Wirkung = andere − Regel-Option. Spalt = Abstand vor dem ersten W_* start/resume nach der Option (Ort der eingebauten Verzögerung).

## Zusammenfassung Restzeit-Wirkung über die Zellen
```
modell     art  |Fehler| (d)  Korrelation  Vorzeichen richtig  Steigung (Modell auf wahr, durch 0)  mittlere |Wirkung|  wahr mittlere |Wirkung|
v3zdms   tf_mc          1.18         0.86                   7                                 0.54                1.48                     1.91
v3zdms tf_ohne          1.18         0.85                   7                                 0.55                1.51                     1.91
v3zdms    frei          1.56         0.69                   6                                 0.20                0.63                     1.91
 v3zts   tf_mc          1.24         0.76                   5                                 0.47                1.25                     1.91
 v3zts tf_ohne          1.22         0.76                   5                                 0.48                1.29                     1.91
 v3zts    frei          1.52         0.62                   8                                 0.16                0.47                     1.91
 v3ztl   tf_mc          1.39         0.66                   5                                 0.35                1.20                     1.91
 v3ztl tf_ohne          1.37         0.66                   5                                 0.37                1.24                     1.91
 v3ztl    frei          1.72         0.17                   9                                 0.05                0.51                     1.91
```

## Restzeit-Wirkung je Zelle
```
                                                                 zelle n Regel/andere  wahr   SE  v3zdms tf_mc  v3zdms tf_ohne  v3zdms frei  v3zts tf_mc  v3zts tf_ohne  v3zts frei  v3ztl tf_mc  v3ztl tf_ohne  v3ztl frei
                                             konzept / betrag_ab=11000        137/163 -1.23 1.41          1.12            1.16         0.03         0.54           0.63       -0.35         0.20           0.24       -0.20
                                          konzept / betrag_unter=11000        150/150  2.20 1.42          2.93            2.98        -0.03         2.05           2.13       -0.13         2.08           2.19        0.18
                                                         leads / keine        182/118 -0.93 1.61         -0.12           -0.24        -1.08         0.20           0.03       -0.83         0.92           0.78       -0.33
                                            leads / betrag_unter=11000        162/138 -5.90 1.42         -2.46           -2.52        -0.86        -2.71          -2.80       -0.78        -1.82          -1.93       -0.31
                   nach V. / ziel_in=['Car', 'Existing loan takeover']        140/160 -0.25 1.63          1.14            1.09         0.58         0.54           0.54       -0.12         0.72           0.72       -0.27
                                                       nach V. / keine        152/148  2.35 1.49          2.43            2.50         1.46         2.20           2.30        1.46         1.70           1.77        1.28
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True        140/160  0.16 1.59         -0.69           -0.71         0.31        -1.41          -1.46        0.27        -0.96          -1.02        0.32
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau        150/150 -1.52 1.54         -1.02           -1.03         0.42        -1.69          -1.72       -0.21        -1.72          -1.78       -0.50
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True        139/161  1.54 1.49          1.41            1.46         0.61         1.14           1.16        0.41         1.45           1.47        0.33
                                        nachlegen ab 2. Besuch / keine        142/158  3.03 1.40          1.47            1.41         0.89        -0.03          -0.12       -0.12        -0.38          -0.47       -1.43
```

## Wirkung auf den Effekt-Spalt je Zelle
```
                                                                 zelle n Regel/andere  wahr   SE  v3zdms tf_mc  v3zdms tf_ohne  v3zdms frei  v3zts tf_mc  v3zts tf_ohne  v3zts frei  v3ztl tf_mc  v3ztl tf_ohne  v3ztl frei
                                             konzept / betrag_ab=11000        137/163  0.50 0.10          0.32            0.36         0.07         0.10           0.15       -0.10         0.16           0.19        0.06
                                          konzept / betrag_unter=11000        150/150 -0.18 0.10          0.34            0.34        -0.08         0.14           0.16       -0.22         0.16           0.16       -0.10
                                                         leads / keine        182/118 -0.98 0.05         -1.60           -1.69        -1.57        -1.61          -1.70       -1.57        -1.34          -1.40       -1.32
                                            leads / betrag_unter=11000        162/138 -1.87 0.06         -1.65           -1.72        -1.66        -1.63          -1.70       -1.63        -1.39          -1.43       -1.38
                   nach V. / ziel_in=['Car', 'Existing loan takeover']        140/160 -1.75 0.16         -1.25           -1.30        -1.33        -1.34          -1.39       -1.48        -1.56          -1.62       -1.68
                                                       nach V. / keine        152/148  0.22 0.10          0.67            0.71         0.35         0.53           0.59        0.26         0.57           0.60        0.36
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True        140/160 -0.23 0.14         -0.22           -0.25        -0.21        -0.24          -0.27       -0.21        -0.15          -0.18       -0.11
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau        150/150  0.41 0.15          0.36            0.37         0.04         0.34           0.35        0.00         0.44           0.45        0.23
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True        139/161  0.04 0.10          0.02            0.01         0.03         0.01           0.01        0.03         0.04           0.04        0.07
                                        nachlegen ab 2. Besuch / keine        142/158 -0.08 0.22         -0.17           -0.23        -0.08        -0.23          -0.27       -0.07        -0.32          -0.37       -0.33
```

## Lage: Restzeit unter der Regel-Option je Zelle
```
                                                                 zelle  wahr  v3zdms tf_mc  v3zdms tf_ohne  v3zdms frei  v3zts tf_mc  v3zts tf_ohne  v3zts frei  v3ztl tf_mc  v3ztl tf_ohne  v3ztl frei
                                             konzept / betrag_ab=11000 20.49         18.85           18.99        20.75        20.09          20.26       22.30        19.33          19.50       21.52
                                          konzept / betrag_unter=11000 17.43         18.27           18.33        21.46        19.60          19.75       22.78        18.66          18.73       21.60
                                                         leads / keine 22.21         21.56           21.79        23.04        22.21          22.55       24.51        20.72          20.98       23.54
                                            leads / betrag_unter=11000 23.54         23.50           23.69        23.28        24.35          24.64       24.55        23.27          23.51       23.45
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] 21.47         21.10           21.23        21.22        21.71          21.90       22.57        20.96          21.09       22.64
                                                       nach V. / keine 18.36         18.31           18.41        19.74        19.51          19.64       21.29        18.49          18.61       19.96
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True 18.63         19.53           19.66        19.91        20.15          20.35       20.97        19.17          19.35       20.53
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau 21.54         21.10           21.24        20.25        21.96          22.18       21.69        21.15          21.33       21.37
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True 20.22         18.94           19.10        19.56        19.66          19.87       20.67        18.78          18.96       20.02
                                        nachlegen ab 2. Besuch / keine 17.41         18.25           18.44        19.02        19.53          19.75       20.59        18.90          19.10       20.60
```

Laufzeit 4555 s
