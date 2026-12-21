# Obergrenze der fallgenauen Länge am echten BPIC17-Log (2026-12-01 19:07)

31,509 Fälle, erster Besuch je Wahlpunkt: 91,734 Zustände; Training 73,376 Zustände (25,161 Fälle), Test 18,358 (6,289 Testfälle der PSP-Trainings). Vergleich Simulator v3: vorhersagbarkeit.md (Training 372k Zustände).

## Zustände und Länge je Punkt × Option
```
                                                                   laenge             restzeit_d            
                                                                    count  mean   std      count  mean   std
punkt                            option                                                                     
angebot_nachlegen                O_Create Offer|complete             3245  30.2  17.4       3245  22.5  12.9
                                 O_Sent (mail and online)|complete  27347  25.9  16.3      27347  20.2  12.6
annehmen_bei_konzept             A_Accepted|complete                 9231  31.4  17.3       9231  19.8  13.3
                                 W_Complete application|start       15065  31.5  16.4      15065  22.1  12.9
annehmen_nach_vervollstaendigung A_Accepted|complete                 4718  29.6  16.2       4718  20.4  12.2
                                 W_Complete application|resume      11705  31.4  16.5      11705  22.3  13.1
handle_leads                     W_Handle leads|start                3621  38.4  17.6       3621  24.9  13.2
                                 W_Handle leads|withdraw            16802  34.3  16.4      16802  22.9  13.1
```

## 1. Obergrenze aus identischen Token-Folgen (alle Fälle, nur Zustände in Gruppen ≥ 2)
```
                           punkt            Ziel  Zustände  Anteil in Gruppen ≥ 2  Gruppen  R² max (nur Token)  R² max innerhalb Option  r max (nur Token)
               angebot_nachlegen  Länge (Events)     30592                  0.981      425               0.019                    0.012              0.138
               angebot_nachlegen Restzeit (Tage)     30592                  0.981      425               0.024                    0.021              0.154
            annehmen_bei_konzept  Länge (Events)     24296                  0.999       18               0.002                    0.002              0.041
            annehmen_bei_konzept Restzeit (Tage)     24296                  0.999       18               0.009                    0.001              0.093
annehmen_nach_vervollstaendigung  Länge (Events)     16423                  0.996       58               0.009                    0.007              0.094
annehmen_nach_vervollstaendigung Restzeit (Tage)     16423                  0.996       58               0.044                    0.039              0.209
                    handle_leads  Länge (Events)     20423                  1.000        2               0.009                   -0.000              0.094
                    handle_leads Restzeit (Tage)     20423                  1.000        2               0.003                   -0.000              0.057
```

## 2. Gradient Boosting auf den Testfällen (BPIC17) gegen Simulator v3 (alle 6.865 Bank-Zustände)
```
      Quelle                     Modell                                                                    Ziel     r     R²    MAE  r innerhalb Punkt×Option  SD Vorhersage innerhalb
 BPIC17 echt  GB A+B (+ Angebot, Monat)                                          Anzahl W_Call incomplete files 0.191  0.033  5.461                     0.186                    1.833
 BPIC17 echt  GB A+B (+ Angebot, Monat)                                           Anzahl W_Validate application 0.230  0.050  4.977                     0.223                    1.850
 BPIC17 echt  GB A+B (+ Angebot, Monat) Incomplete Files kommt vor: AUC (r) / AUC je Punkt×Option (r innerhalb) 0.576    NaN    NaN                     0.565                      NaN
 BPIC17 echt     GB A (PSP-Information)                                                          Länge (Events) 0.253  0.061 12.594                     0.158                    3.786
Simulator v3     GB A (PSP-Information)                                                          Länge (Events) 0.233  0.053 14.314                     0.119                    2.980
 BPIC17 echt  GB A+B (+ Angebot, Monat)                                                          Länge (Events) 0.269  0.069 12.545                     0.183                    4.297
Simulator v3  GB A+B (+ Angebot, Monat)                                                          Länge (Events) 0.236  0.052 14.443                     0.122                    2.991
 BPIC17 echt naiv (Mittel Punkt×Option)                                                          Länge (Events) 0.207  0.043 12.734                    -0.000                    0.000
Simulator v3 naiv (Mittel Punkt×Option)                                                          Länge (Events) 0.204  0.042 14.336                     0.000                    0.000
 BPIC17 echt     GB A (PSP-Information)                                                         Restzeit (Tage) 0.198  0.037 10.374                     0.173                    2.939
Simulator v3     GB A (PSP-Information)                                                         Restzeit (Tage) 0.132  0.013 11.229                     0.120                    2.033
 BPIC17 echt  GB A+B (+ Angebot, Monat)                                                         Restzeit (Tage) 0.218  0.045 10.301                     0.195                    3.270
Simulator v3  GB A+B (+ Angebot, Monat)                                                         Restzeit (Tage) 0.129  0.010 11.277                     0.117                    2.116
 BPIC17 echt naiv (Mittel Punkt×Option)                                                         Restzeit (Tage) 0.100  0.010 10.639                    -0.000                    0.000
Simulator v3 naiv (Mittel Punkt×Option)                                                         Restzeit (Tage) 0.055 -0.001 11.397                       NaN                    0.000
```

## 3a. Anteil je Aktivität an Var(Länge) innerhalb Punkt × Option (BPIC17, alle Fälle)
```
                          angebot_nachlegen  annehmen_bei_konzept  annehmen_nach_vervollstaendigung  handle_leads
W_Call incomplete files               0.425                 0.414                             0.402         0.403
W_Validate application                0.367                 0.353                             0.352         0.350
A_Validating                          0.062                 0.061                             0.060         0.060
A_Incomplete                          0.053                 0.051                             0.050         0.050
O_Returned                            0.023                 0.022                             0.023         0.023
A_Pending                             0.015                 0.015                             0.015         0.016
O_Accepted                            0.015                 0.015                             0.015         0.016
O_Created                             0.014                 0.016                             0.015         0.015
O_Create Offer                        0.014                 0.016                             0.015         0.015
W_Assess potential fraud              0.009                 0.010                             0.011         0.011
O_Sent (mail and online)              0.009                 0.011                             0.010         0.010
W_Complete application                0.000                 0.017                             0.033         0.028
A_Cancelled                          -0.015                -0.015                            -0.015        -0.016
```

## 3b. Schleifen je ganzer Fall: P(≥k+1|≥k) = Wahrscheinlichkeit einer weiteren Runde nach k Runden
```
               Quelle                                     Runde  Mittel    SD  Anteil 0  P(≥1|≥0)  P(≥2|≥1)  P(≥3|≥2)  P(≥4|≥3)  P(≥5|≥4)  P(≥6|≥5)  P(≥7|≥6)  P(≥8|≥7)  Anteil Var(Fall-Länge)
          BPIC17 echt                              A_Incomplete   0.732 0.955     0.524     0.476     0.379     0.302     0.281     0.270     0.223     0.310     0.000                   0.050
Simulator v3 (4-fach)                              A_Incomplete   0.644 0.970     0.579     0.421     0.341     0.337     0.371     0.395     0.453     0.472     0.438                   0.039
          BPIC17 echt Incomplete-files-Sitzungen (start/resume)   1.981 2.986     0.524     0.476     0.971     0.616     0.753     0.696     0.709     0.711     0.730                   0.154
Simulator v3 (4-fach) Incomplete-files-Sitzungen (start/resume)   2.128 3.735     0.579     0.421     0.950     0.723     0.748     0.756     0.775     0.785     0.791                   0.146
          BPIC17 echt         Validate-Sitzungen (start/resume)   2.328 2.712     0.306     0.694     0.737     0.690     0.670     0.700     0.697     0.686     0.689                   0.129
Simulator v3 (4-fach)         Validate-Sitzungen (start/resume)   3.455 4.580     0.299     0.701     0.762     0.789     0.815     0.810     0.808     0.806     0.809                   0.179
```

Laufzeit 22 s
