# Zielfreier Prüfstand (2026-11-26 13:48)

Wahrheit: 1234 geloste Zustände ({'konzept': 224, 'leads': 271, 'nach V.': 245, 'nachlegen 1. Besuch': 389, 'nachlegen ab 2. Besuch': 105}), Ordner 5. Wirkung = andere Option − Regel-Option. z = (Modell − Wahrheit) / SE der Wahrheit.

## Optionswirkung je Gruppe und Merkmalsart
```
modell                 gruppe      art  merkmale  davon Wirkung wahr ≠ 0 (|z|>3)  Korrelation Wirkung Modell/Wahrheit  Vorzeichen richtig (wahr ≠ 0)  median |z| Wirkung  Anteil |z| > 3 Wirkung
  ZD50                konzept n_events         1                               0                                  NaN                            NaN               0.261                   0.000
  ZD50                konzept     rest         1                               0                                  NaN                            NaN               1.262                   0.000
  ZD50                konzept     ende         4                               0                                0.444                            NaN               0.512                   0.000
  ZD50                konzept        t        15                              11                                0.537                          0.909               1.426                   0.333
  ZD50                konzept      pos        15                               9                                0.744                          1.000               0.909                   0.000
  ZD50                konzept      occ        12                               0                                0.326                            NaN               0.714                   0.000
  ZD50                konzept      cnt        17                               1                                0.944                          1.000               0.563                   0.000
  ZD50                  leads n_events         1                               1                                  NaN                          1.000               2.388                   0.000
  ZD50                  leads     rest         1                               0                                  NaN                            NaN               1.005                   0.000
  ZD50                  leads     ende         3                               0                                0.955                            NaN               0.729                   0.000
  ZD50                  leads        t        17                               3                                0.678                          1.000               1.384                   0.000
  ZD50                  leads      pos        16                              13                                0.540                          1.000               0.540                   0.000
  ZD50                  leads      occ        12                               0                               -0.097                            NaN               1.127                   0.000
  ZD50                  leads      cnt        18                               2                                0.469                          1.000               0.993                   0.000
  ZD50                nach V. n_events         1                               0                                  NaN                            NaN               1.195                   0.000
  ZD50                nach V.     rest         1                               0                                  NaN                            NaN               0.971                   0.000
  ZD50                nach V.     ende         3                               0                                0.947                            NaN               0.085                   0.000
  ZD50                nach V.      cnt        19                               1                                0.857                          1.000               0.920                   0.053
  ZD50                nach V.        t        15                               3                                0.437                          1.000               1.507                   0.400
  ZD50                nach V.      pos        15                               9                                0.614                          1.000               1.077                   0.067
  ZD50                nach V.      occ        12                               0                                0.733                            NaN               0.197                   0.000
  ZD50    nachlegen 1. Besuch n_events         1                               0                                  NaN                            NaN               0.077                   0.000
  ZD50    nachlegen 1. Besuch     rest         1                               0                                  NaN                            NaN               1.795                   0.000
  ZD50    nachlegen 1. Besuch     ende         4                               0                               -0.181                            NaN               2.631                   0.500
  ZD50    nachlegen 1. Besuch      occ        14                               3                                0.972                          1.000               1.197                   0.071
  ZD50    nachlegen 1. Besuch      cnt        18                               4                                0.970                          1.000               1.065                   0.167
  ZD50    nachlegen 1. Besuch        t        13                               1                                0.947                          1.000               0.875                   0.077
  ZD50    nachlegen 1. Besuch      pos        13                               7                               -0.083                          1.000               1.166                   0.000
  ZD50 nachlegen ab 2. Besuch n_events         1                               0                                  NaN                            NaN               0.424                   0.000
  ZD50 nachlegen ab 2. Besuch     rest         1                               0                                  NaN                            NaN               0.195                   0.000
  ZD50 nachlegen ab 2. Besuch     ende         4                               0                               -0.566                            NaN               0.377                   0.000
```

## Wichtige Merkmale: Wirkung und Lage (Regel-Option)
```
modell                 gruppe                     merkmal  wahr_wirkung  wahr_se  modell_wirkung  z_wirkung  wahr_regel  modell_regel
  ZD50                konzept                    n_events         1.607    2.926           2.370      0.261      36.777        32.780
  ZD50                konzept                        rest         3.982    1.809           1.699     -1.262      19.067        19.727
  ZD50                konzept              ende_A_Pending        -0.018    0.066          -0.055     -0.563       0.598         0.580
  ZD50                konzept            ende_A_Cancelled         0.062    0.060           0.035     -0.461       0.241         0.305
  ZD50                konzept              t:A_Validating         4.453    1.070           1.077     -3.154       8.935        10.601
  ZD50                konzept                t:O_Accepted         2.941    2.263           0.628     -1.022      17.002        21.691
  ZD50                konzept          cnt:O_Create Offer         0.134    0.109           0.025     -1.000       1.348         1.325
  ZD50                konzept occ:W_Call incomplete files        -0.036    0.067          -0.010      0.383       0.527         0.560
  ZD50                konzept  cnt:W_Validate application        -0.688    1.508          -0.435      0.167      10.982         7.250
  ZD50                  leads                    n_events        10.802    2.901           3.875     -2.388      39.316        35.345
  ZD50                  leads                        rest         3.347    1.864           1.474     -1.005      24.748        19.794
  ZD50                  leads              ende_A_Pending         0.070    0.061           0.015     -0.911       0.493         0.455
  ZD50                  leads            ende_A_Cancelled        -0.042    0.058          -0.010      0.544       0.375         0.385
  ZD50                  leads              t:A_Validating         1.198    0.976           1.071     -0.130      12.638        13.229
  ZD50                  leads                t:O_Accepted         2.880    2.178           1.163     -0.788      20.614        19.749
  ZD50                  leads          cnt:O_Create Offer         0.040    0.099           0.010     -0.308       1.449         1.340
  ZD50                  leads occ:W_Call incomplete files         0.159    0.060          -0.005     -2.718       0.404         0.495
  ZD50                  leads  cnt:W_Validate application         3.187    1.284           0.060     -2.435       8.243         6.280
  ZD50                nach V.                    n_events        -1.003    2.872           2.430      1.195      38.593        32.000
  ZD50                nach V.                        rest        -0.052    1.954           1.845      0.971      22.271        19.735
  ZD50                nach V.              ende_A_Pending        -0.028    0.062          -0.010      0.283       0.634         0.500
  ZD50                nach V.            ende_A_Cancelled         0.035    0.056           0.030     -0.085       0.244         0.340
  ZD50                nach V.              t:A_Validating         0.361    1.370           1.556      0.872      12.014        11.672
  ZD50                nach V.                t:O_Accepted        -2.043    2.275           1.393      1.511      19.281        20.683
  ZD50                nach V.          cnt:O_Create Offer        -0.128    0.088           0.015      1.626       1.439         1.425
  ZD50                nach V. occ:W_Call incomplete files        -0.069    0.064          -0.030      0.614       0.545         0.540
  ZD50                nach V.  cnt:W_Validate application        -2.009    1.442          -0.095      1.327      11.854         6.595
  ZD50    nachlegen 1. Besuch                    n_events         4.936    1.997           5.090      0.077      29.801        26.875
  ZD50    nachlegen 1. Besuch                        rest         3.527    1.418           0.981     -1.795      21.066        17.338
  ZD50    nachlegen 1. Besuch              ende_A_Pending        -0.128    0.050           0.030      3.167       0.628         0.485
  ZD50    nachlegen 1. Besuch            ende_A_Cancelled         0.121    0.048           0.020     -2.095       0.293         0.350
  ZD50    nachlegen 1. Besuch               t:A_Cancelled        -0.309    2.157           0.272      0.269      31.803        17.892
  ZD50    nachlegen 1. Besuch              t:A_Validating         2.376    1.143           0.950     -1.247      11.398         8.328
  ZD50    nachlegen 1. Besuch                t:O_Accepted         2.904    1.635           1.236     -1.020      16.809        17.326
  ZD50    nachlegen 1. Besuch          cnt:O_Create Offer         1.388    0.085           1.205     -2.155       0.304         0.230
  ZD50    nachlegen 1. Besuch occ:W_Call incomplete files        -0.062    0.050          -0.010      1.030       0.461         0.535
  ZD50    nachlegen 1. Besuch  cnt:W_Validate application         0.036    0.997           0.200      0.165       8.560         6.210
  ZD50 nachlegen ab 2. Besuch                    n_events         6.196    4.955           4.095     -0.424      28.714        26.560
  ZD50 nachlegen ab 2. Besuch                        rest         1.486    3.129           2.096      0.195      21.700        17.821
  ZD50 nachlegen ab 2. Besuch              ende_A_Pending         0.028    0.099          -0.015     -0.436       0.490         0.525
  ZD50 nachlegen ab 2. Besuch            ende_A_Cancelled        -0.010    0.095           0.020      0.318       0.367         0.375
```

## Fallgenaue Güte der gewählten Option gegen die echte Fortsetzung (Skill > 0: besser als das Gruppenmittel ohne Prefix)
```
modell                 gruppe                art  Merkmale  Modell  Gruppenmittel  Skill
  ZD50                konzept  Auftreten (Brier)        12   0.199          0.194 -0.022
  ZD50                konzept Endzustand (Brier)         3   0.203          0.194 -0.044
  ZD50                  leads  Auftreten (Brier)        12   0.177          0.190  0.066
  ZD50                  leads Endzustand (Brier)         3   0.185          0.170 -0.088
  ZD50                nach V.  Auftreten (Brier)        12   0.196          0.163 -0.203
  ZD50                nach V. Endzustand (Brier)         3   0.188          0.146 -0.284
  ZD50    nachlegen 1. Besuch  Auftreten (Brier)        14   0.219          0.209 -0.050
  ZD50    nachlegen 1. Besuch Endzustand (Brier)         3   0.223          0.219 -0.015
  ZD50 nachlegen ab 2. Besuch  Auftreten (Brier)        18   0.163          0.166  0.017
  ZD50 nachlegen ab 2. Besuch Endzustand (Brier)         3   0.234          0.191 -0.224
```

## Optionswirkung in Teilgruppen des Prefix
```
modell  gruppe              teilung       wert          merkmal   wahr    se  modell_wirkung  zustaende_modell      z
  ZD50 konzept case:ApplicationType New credit             rest  4.304 1.822           1.699                20 -1.429
  ZD50 konzept case:ApplicationType New credit ende_A_Cancelled  0.069 0.061           0.035                20 -0.557
  ZD50   leads case:ApplicationType New credit             rest  3.347 1.864           1.474                20 -1.005
  ZD50   leads case:ApplicationType New credit ende_A_Cancelled -0.042 0.058          -0.010                20  0.544
```

