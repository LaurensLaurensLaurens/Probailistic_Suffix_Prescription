# Vorhersagbarkeit der Länge je Fall an den Wahlpunkten (Simulator v3, 2026-12-01 18:46)

Training: 372,079 Zustände (erster Besuch je Punkt) aus dem 4-fachen v3-Log (Trainingslog von v3zsg). Test: Bank-Läufe v3, Auswahl wie suffixguete_v3 (1600 Zustände) bzw. alle 6,865.

## 1. Obergrenze aus identischen Token-Folgen (nur Zustände in Gruppen ≥ 2)
```
                           punkt            Ziel  Anteil Zustände in Gruppen ≥ 2  Gruppen  Var gesamt  Var innerhalb Option  Var gleiche Token-Folge  R² max (nur Token)  R² max innerhalb Option  r max (nur Token)
               angebot_nachlegen  Länge (Events)                           0.984     1049     423.445               422.253                  419.942               0.008                    0.005              0.091
               angebot_nachlegen Restzeit (Tage)                           0.984     1049     182.389               182.385                  179.444               0.016                    0.016              0.127
            annehmen_bei_konzept  Länge (Events)                           1.000       29     433.922               433.477                  433.203               0.002                    0.001              0.041
            annehmen_bei_konzept Restzeit (Tage)                           1.000       29     188.985               188.911                  188.683               0.002                    0.001              0.040
annehmen_nach_vervollstaendigung  Länge (Events)                           0.998      140     391.364               388.351                  383.824               0.019                    0.012              0.139
annehmen_nach_vervollstaendigung Restzeit (Tage)                           0.998      140     190.325               190.153                  188.411               0.010                    0.009              0.100
                    handle_leads  Länge (Events)                           1.000        2     401.241               391.405                  391.415               0.024                   -0.000              0.156
                    handle_leads Restzeit (Tage)                           1.000        2     194.954               194.927                  194.931               0.000                   -0.000              0.011
```

## 2./3. Länge (Events): Auswahl 1600 (PSP: Mittel von 50 Ziehungen)
```
                    Modell  Iterationen     r     R²    MAE  r innerhalb Punkt×Option  SD Vorhersage innerhalb      n  r mit GB A  r mit GB A innerhalb
    GB A (PSP-Information)        297.0 0.193  0.034 14.204                     0.117                    2.850    NaN         NaN                   NaN
 GB A+B (+ Angebot, Monat)        292.0 0.190  0.028 14.348                     0.110                    2.846    NaN         NaN                   NaN
naiv (Mittel Punkt×Option)          NaN 0.155  0.022 14.253                    -0.000                    0.000    NaN         NaN                   NaN
      simv3 (Basis ZZ-TF1)          NaN 0.121 -0.009 14.872                     0.020                    3.102 1573.0       0.605                 0.073
                    v3zdms          NaN 0.167  0.022 14.326                     0.081                    2.809 1573.0       0.733                 0.300
                    v3zsw0          NaN 0.160  0.009 14.623                     0.072                    3.253 1573.0       0.709                 0.295
                     v3zsi          NaN 0.164  0.012 14.529                     0.073                    3.184 1573.0       0.731                 0.343
                    v3zsi2          NaN 0.152 -0.000 14.692                     0.066                    3.882 1573.0       0.723                 0.405
        sw0 (Option-Netze)          NaN 0.131 -0.007 14.772                     0.025                    3.202 1573.0       0.633                 0.197
      sw0sv (Option-Netze)          NaN 0.129 -0.016 14.855                     0.020                    3.252 1573.0       0.693                 0.246
                     v3zsg          NaN 0.185  0.027 14.469                     0.111                    3.430 1573.0       0.720                 0.380
                     v3ztl          NaN 0.122 -0.013 14.820                     0.018                    3.209 1573.0       0.705                 0.320
                     v3zts          NaN 0.184  0.029 14.337                     0.111                    3.040 1573.0       0.691                 0.267
```

## 2. Länge (Events): alle 6,865 Test-Zustände
```
                    Modell  Iterationen     r    R²    MAE  r innerhalb Punkt×Option  SD Vorhersage innerhalb   n  r mit GB A  r mit GB A innerhalb
    GB A (PSP-Information)        297.0 0.233 0.053 14.314                     0.119                    2.980 NaN         NaN                   NaN
 GB A+B (+ Angebot, Monat)        292.0 0.236 0.052 14.443                     0.122                    2.991 NaN         NaN                   NaN
naiv (Mittel Punkt×Option)          NaN 0.204 0.042 14.336                     0.000                    0.000 NaN         NaN                   NaN
```

## 2./3. Restzeit (Tage): Auswahl 1600 (PSP: Mittel von 50 Ziehungen)
```
                    Modell  Iterationen     r     R²    MAE  r innerhalb Punkt×Option  SD Vorhersage innerhalb      n  r mit GB A  r mit GB A innerhalb
    GB A (PSP-Information)        300.0 0.135  0.015 11.029                     0.110                    1.970    NaN         NaN                   NaN
 GB A+B (+ Angebot, Monat)        333.0 0.120  0.008 11.095                     0.096                    2.011    NaN         NaN                   NaN
naiv (Mittel Punkt×Option)          NaN 0.095  0.005 11.162                    -0.000                    0.000    NaN         NaN                   NaN
      simv3 (Basis ZZ-TF1)          NaN 0.072 -0.018 11.181                     0.060                    2.488 1573.0       0.114                 0.005
                    v3zdms          NaN 0.051 -0.026 11.206                     0.030                    2.647 1573.0       0.244                 0.152
                    v3zsw0          NaN 0.045 -0.036 11.398                     0.023                    2.654 1573.0       0.249                 0.158
                     v3zsi          NaN 0.071 -0.027 11.317                     0.051                    2.749 1573.0       0.271                 0.197
                    v3zsi2          NaN 0.052 -0.037 11.373                     0.029                    2.811 1573.0       0.325                 0.243
        sw0 (Option-Netze)          NaN 0.070 -0.019 11.154                     0.039                    2.651 1573.0       0.229                 0.104
      sw0sv (Option-Netze)          NaN 0.038 -0.029 11.207                    -0.003                    2.455 1573.0       0.281                 0.135
                     v3zsg          NaN 0.038 -0.032 11.244                     0.011                    2.646 1573.0       0.317                 0.233
                     v3ztl          NaN 0.070 -0.020 11.258                     0.044                    2.468 1573.0       0.301                 0.201
                     v3zts          NaN 0.059 -0.041 11.444                     0.030                    2.657 1573.0       0.315                 0.213
```

## 2. Restzeit (Tage): alle 6,865 Test-Zustände
```
                    Modell  Iterationen     r     R²    MAE  r innerhalb Punkt×Option  SD Vorhersage innerhalb   n  r mit GB A  r mit GB A innerhalb
    GB A (PSP-Information)        300.0 0.132  0.013 11.229                     0.120                    2.033 NaN         NaN                   NaN
 GB A+B (+ Angebot, Monat)        333.0 0.129  0.010 11.277                     0.117                    2.116 NaN         NaN                   NaN
naiv (Mittel Punkt×Option)          NaN 0.055 -0.001 11.397                       NaN                    0.000 NaN         NaN                   NaN
```

## 4. Anteil je Aktivität an Var(Länge) innerhalb Punkt × Option (Cov(Anzahl, Länge)/Var(Länge), Training)
```
                          angebot_nachlegen  annehmen_bei_konzept  annehmen_nach_vervollstaendigung  handle_leads
W_Validate application                0.436                 0.425                             0.405         0.401
W_Call incomplete files               0.381                 0.376                             0.367         0.371
A_Validating                          0.048                 0.048                             0.046         0.047
A_Incomplete                          0.041                 0.041                             0.038         0.039
W_Call after offers                   0.026                 0.024                             0.038         0.034
W_Assess potential fraud              0.019                 0.017                             0.021         0.022
O_Returned                            0.014                 0.014                             0.014         0.014
O_Accepted                            0.009                 0.009                             0.010         0.010
A_Pending                             0.009                 0.009                             0.010         0.010
O_Create Offer                        0.009                 0.010                             0.011         0.011
O_Created                             0.009                 0.010                             0.011         0.011
W_Complete application                0.000                 0.014                             0.029         0.025
A_Cancelled                          -0.010                -0.010                            -0.010        -0.011
```

Laufzeit 63 s
