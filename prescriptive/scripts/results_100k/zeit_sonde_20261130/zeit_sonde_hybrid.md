# Hybrid-Probe v3 – Event-Pfad oder Zeit-Exposure? (2026-11-30 23:14)

Gleiche Zustände wie zeit_sonde_v3.md. tf_mc = wahre Events + wahre Zeiten, hybrid = wahre Events + eigene gezogene Zeiten (4 Durchläufe, MC-Dropout), frei = gezogene Events + gezogene Zeiten (30 Ziehungen). Wirkung = andere − Regel-Option, Tage. Zerlegung des Verlusts tf_mc → frei: Zeit-Anteil = Wirkung tf_mc − hybrid (gepaart, gleiche Events), Event-Anteil = hybrid − frei; SE aus den Differenzen je Zustand. Lesart: hybrid ≈ tf_mc → Zeit-Exposure harmlos, Verlust liegt im Event-Pfad; hybrid ≈ frei → eigene Zeiten zerstören die Wirkung.

## Zusammenfassung
```
modell    art  Rest mittlere |Wirkung|  Rest Steigung auf tf_mc  Rest Korrelation mit tf_mc  Rest Steigung auf wahr  Spalt |Fehler|  Lage Regel-Option Mittel
v3zdms  tf_mc                     1.48                     1.00                        1.00                    0.54            0.27                     19.94
v3zdms hybrid                     1.35                     0.86                        0.93                    0.37            0.26                     19.92
v3zdms   frei                     0.63                     0.28                        0.57                    0.20            0.23                     20.82
 v3zts  tf_mc                     1.25                     1.00                        1.00                    0.47            0.26                     20.88
 v3zts hybrid                     1.15                     0.83                        0.94                    0.32            0.25                     20.98
 v3zts   frei                     0.47                     0.22                        0.54                    0.16            0.22                     22.19
 v3ztl  tf_mc                     1.20                     1.00                        1.00                    0.35            0.24                     19.94
 v3ztl hybrid                     1.17                     0.88                        0.92                    0.20            0.24                     19.83
 v3ztl   frei                     0.51                     0.23                        0.50                    0.05            0.21                     21.52
```

## Zerlegung des Verlusts (Mittel über Zellen)
```
modell  mittlere |Wirkung| tf_mc  mittlere |Zeit-Anteil| (tf−hyb)  mittlere SE Zeit  mittlere |Event-Anteil| (hyb−frei)  mittlere SE Event
v3zdms                      1.48                             0.49              0.24                                1.10               1.01
 v3zts                      1.25                             0.38              0.22                                1.04               1.07
 v3ztl                      1.20                             0.37              0.21                                1.00               0.97
```

## Restzeit-Wirkung je Zelle
```
                                                                 zelle  wahr  v3zdms tf_mc  v3zdms hybrid  v3zdms frei  v3zts tf_mc  v3zts hybrid  v3zts frei  v3ztl tf_mc  v3ztl hybrid  v3ztl frei
                                             konzept / betrag_ab=11000 -1.23          1.12           0.69         0.03         0.54          0.08       -0.35         0.20         -0.22       -0.20
                                          konzept / betrag_unter=11000  2.20          2.93           2.61        -0.03         2.05          1.91       -0.13         2.08          1.91        0.18
                                                         leads / keine -0.93         -0.12           0.05        -1.08         0.20          0.45       -0.83         0.92          1.19       -0.33
                                            leads / betrag_unter=11000 -5.90         -2.46          -0.83        -0.86        -2.71         -1.13       -0.78        -1.82         -0.37       -0.31
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] -0.25          1.14           2.12         0.58         0.54          1.06       -0.12         0.72          1.25       -0.27
                                                       nach V. / keine  2.35          2.43           2.34         1.46         2.20          2.32        1.46         1.70          1.68        1.28
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True  0.16         -0.69          -0.96         0.31        -1.41         -1.64        0.27        -0.96         -1.17        0.32
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau -1.52         -1.02          -0.51         0.42        -1.69         -1.49       -0.21        -1.72         -1.58       -0.50
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True  1.54          1.41           1.72         0.61         1.14          1.40        0.41         1.45          1.68        0.33
                                        nachlegen ab 2. Besuch / keine  3.03          1.47           1.64         0.89        -0.03         -0.06       -0.12        -0.38         -0.61       -1.43
```

## Zerlegung je Zelle
```
                                                                 zelle  wahr  v3zdms Zeit (tf−hyb)  v3zdms SE Zeit  v3zdms Event (hyb−frei)  v3zdms SE Event  v3zts Zeit (tf−hyb)  v3zts SE Zeit  v3zts Event (hyb−frei)  v3zts SE Event  v3ztl Zeit (tf−hyb)  v3ztl SE Zeit  v3ztl Event (hyb−frei)  v3ztl SE Event
                                             konzept / betrag_ab=11000 -1.23                  0.43            0.21                     0.66             0.84                 0.46           0.19                    0.43            0.89                 0.42           0.17                   -0.02            0.82
                                          konzept / betrag_unter=11000  2.20                  0.31            0.21                     2.65             0.88                 0.14           0.22                    2.04            0.97                 0.18           0.19                    1.72            0.90
                                                         leads / keine -0.93                 -0.17            0.29                     1.13             0.90                -0.25           0.27                    1.27            0.98                -0.27           0.25                    1.52            0.89
                                            leads / betrag_unter=11000 -5.90                 -1.63            0.29                     0.03             1.04                -1.58           0.28                   -0.35            1.10                -1.45           0.26                   -0.06            0.98
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] -0.25                 -0.98            0.29                     1.55             1.09                -0.52           0.27                    1.18            1.14                -0.53           0.30                    1.52            1.05
                                                       nach V. / keine  2.35                  0.09            0.26                     0.88             1.00                -0.12           0.22                    0.86            1.05                 0.02           0.19                    0.40            0.96
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True  0.16                  0.26            0.21                    -1.26             1.06                 0.23           0.20                   -1.91            1.10                 0.20           0.20                   -1.49            1.02
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau -1.52                 -0.51            0.24                    -0.94             1.20                -0.20           0.19                   -1.27            1.28                -0.14           0.20                   -1.08            1.10
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True  1.54                 -0.31            0.21                     1.11             1.00                -0.26           0.19                    0.99            1.04                -0.23           0.15                    1.35            0.94
                                        nachlegen ab 2. Besuch / keine  3.03                 -0.18            0.22                     0.76             1.07                 0.03           0.19                    0.07            1.10                 0.23           0.19                    0.82            1.01
```

## Effekt-Spalt-Wirkung je Zelle
```
                                                                 zelle  wahr  v3zdms tf_mc  v3zdms hybrid  v3zdms frei  v3zts tf_mc  v3zts hybrid  v3zts frei  v3ztl tf_mc  v3ztl hybrid  v3ztl frei
                                             konzept / betrag_ab=11000  0.50          0.32           0.31         0.07         0.10          0.07       -0.10         0.16          0.13        0.06
                                          konzept / betrag_unter=11000 -0.18          0.34           0.32        -0.08         0.14          0.10       -0.22         0.16          0.12       -0.10
                                                         leads / keine -0.98         -1.60          -1.60        -1.57        -1.61         -1.61       -1.57        -1.34         -1.35       -1.32
                                            leads / betrag_unter=11000 -1.87         -1.65          -1.63        -1.66        -1.63         -1.61       -1.63        -1.39         -1.37       -1.38
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] -1.75         -1.25          -1.23        -1.33        -1.34         -1.36       -1.48        -1.56         -1.56       -1.68
                                                       nach V. / keine  0.22          0.67           0.68         0.35         0.53          0.52        0.26         0.57          0.57        0.36
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True -0.23         -0.22          -0.22        -0.21        -0.24         -0.23       -0.21        -0.15         -0.15       -0.11
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau  0.41          0.36           0.35         0.04         0.34          0.34        0.00         0.44          0.44        0.23
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True  0.04          0.02           0.02         0.03         0.01          0.02        0.03         0.04          0.05        0.07
                                        nachlegen ab 2. Besuch / keine -0.08         -0.17          -0.12        -0.08        -0.23         -0.22       -0.07        -0.32         -0.32       -0.33
```

## Lage: Restzeit unter der Regel-Option je Zelle
```
                                                                 zelle  wahr  v3zdms tf_mc  v3zdms hybrid  v3zdms frei  v3zts tf_mc  v3zts hybrid  v3zts frei  v3ztl tf_mc  v3ztl hybrid  v3ztl frei
                                             konzept / betrag_ab=11000 20.49         18.85          19.24        20.75        20.09         20.56       22.30        19.33         19.57       21.52
                                          konzept / betrag_unter=11000 17.43         18.27          18.33        21.46        19.60         19.71       22.78        18.66         18.59       21.60
                                                         leads / keine 22.21         21.56          21.60        23.04        22.21         22.46       24.51        20.72         20.69       23.54
                                            leads / betrag_unter=11000 23.54         23.50          23.16        23.28        24.35         24.10       24.55        23.27         22.64       23.45
                   nach V. / ziel_in=['Car', 'Existing loan takeover'] 21.47         21.10          20.62        21.22        21.71         21.57       22.57        20.96         20.49       22.64
                                                       nach V. / keine 18.36         18.31          18.40        19.74        19.51         19.73       21.29        18.49         18.49       19.96
      nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True 18.63         19.53          19.81        19.91        20.15         20.46       20.97        19.17         19.31       20.53
nachlegen 1. Besuch / dauer_ab_tage=0.84, nur_erster_besuch=True | dau 21.54         21.10          20.46        20.25        21.96         21.65       21.69        21.15         20.71       21.37
   nachlegen 1. Besuch / dauer_unter_tage=0.84, nur_erster_besuch=True 20.22         18.94          19.20        19.56        19.66         19.89       20.67        18.78         18.90       20.02
                                        nachlegen ab 2. Besuch / keine 17.41         18.25          18.38        19.02        19.53         19.68       20.59        18.90         18.96       20.60
```

Laufzeit 1492 s
