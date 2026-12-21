# Suffixgüte und Gültigkeit im Simulator v3 (2026-11-30 11:27)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 400 Zustände je Punkt (1600 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
                      Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                                 
simv3 (Basis ZZ-TF1)      0.852      0.740      0.681      0.528       0.324       0.032  0.373           14.871               34.724            32.721
v3zdms                    0.856      0.741      0.674      0.517       0.324       0.034  0.384           14.335               33.152            32.721
v3zsw0                    0.855      0.744      0.669      0.512       0.329       0.043  0.385           14.632               34.431            32.721
v3zsi                     0.856      0.742      0.676      0.511       0.331       0.041  0.382           14.535               34.360            32.721
v3zsi2                    0.854      0.729      0.669      0.505       0.322       0.037  0.376           14.712               34.349            32.721
sw0 (Option-Netze)        0.856      0.742      0.671      0.513       0.310       0.046  0.373           14.770               34.806            32.721
sw0sv (Option-Netze)      0.858      0.740      0.677      0.519       0.319       0.062  0.384           14.857               35.093            32.721
```

## DLS je Wahlpunkt
```
punkt                 konzept  nachlegen  leads  nach V.
modell                                                  
simv3 (Basis ZZ-TF1)    0.368      0.368  0.395    0.359
v3zdms                  0.378      0.380  0.405    0.374
v3zsw0                  0.377      0.380  0.405    0.376
v3zsi                   0.377      0.377  0.403    0.370
v3zsi2                  0.374      0.367  0.396    0.366
sw0 (Option-Netze)      0.374      0.375  0.386    0.359
sw0sv (Option-Netze)    0.381      0.377  0.405    0.371
```

## Zeiten
```
                      Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                                           
simv3 (Basis ZZ-TF1)                       0.49                11.21                    0.77                  7.42            0.83                    21.26                 20.48
v3zdms                                     0.43                11.21                    0.55                  7.42            0.82                    21.04                 20.48
v3zsw0                                     0.44                11.40                    1.27                  7.45            0.81                    21.75                 20.48
v3zsi                                      0.45                11.32                    1.28                  7.41            0.82                    21.77                 20.48
v3zsi2                                     0.44                11.37                    1.27                  7.43            0.82                    21.76                 20.48
sw0 (Option-Netze)                         0.45                11.18                    0.44                  7.44            0.84                    20.92                 20.48
sw0sv (Option-Netze)                       0.45                11.23                    0.45                  7.46            0.81                    20.93                 20.48
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1600.0            33.721                 0.000                  0.000                       0.052                            0.000                             0.000
simv3 (Basis ZZ-TF1)                             80000.0            35.724                 0.166                  0.048                       0.074                            0.606                             0.156
v3zdms                                           80000.0            34.152                 0.119                  0.027                       0.058                            0.418                             0.086
v3zsw0                                           80000.0            35.431                 0.124                  0.029                       0.062                            0.418                             0.089
v3zsi                                            80000.0            35.360                 0.124                  0.029                       0.061                            0.423                             0.092
v3zsi2                                           80000.0            35.349                 0.127                  0.031                       0.062                            0.495                             0.124
sw0 (Option-Netze)                               80000.0            35.806                 0.174                  0.040                       0.070                            0.666                             0.166
sw0sv (Option-Netze)                             80000.0            36.093                 0.159                  0.038                       0.066                            0.618                             0.164
```

## Gültigkeit je Wahlpunkt
```
                                                                                  Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                          punkt                                                                                                                                                                                                  
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm) alle                              25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)       angebot_nachlegen                   400.0            30.770                 0.000                  0.000                       0.035                            0.000                             0.000
                                                annehmen_bei_konzept                400.0            33.532                 0.000                  0.000                       0.060                            0.000                             0.000
                                                annehmen_nach_vervollstaendigung    400.0            32.702                 0.000                  0.000                       0.052                            0.000                             0.000
                                                handle_leads                        400.0            37.878                 0.000                  0.000                       0.060                            0.000                             0.000
simv3 (Basis ZZ-TF1)                            angebot_nachlegen                 20000.0            31.175                 0.152                  0.032                       0.052                            0.623                             0.124
                                                annehmen_bei_konzept              20000.0            35.647                 0.165                  0.055                       0.072                            0.604                             0.178
                                                annehmen_nach_vervollstaendigung  20000.0            36.296                 0.167                  0.051                       0.096                            0.604                             0.163
                                                handle_leads                      20000.0            39.778                 0.180                  0.053                       0.078                            0.597                             0.154
v3zdms                                          angebot_nachlegen                 20000.0            29.360                 0.110                  0.018                       0.038                            0.434                             0.067
                                                annehmen_bei_konzept              20000.0            34.244                 0.120                  0.026                       0.056                            0.427                             0.085
                                                annehmen_nach_vervollstaendigung  20000.0            34.516                 0.117                  0.029                       0.071                            0.397                             0.090
                                                handle_leads                      20000.0            38.490                 0.129                  0.034                       0.067                            0.415                             0.099
v3zsw0                                          angebot_nachlegen                 20000.0            30.605                 0.117                  0.021                       0.041                            0.446                             0.076
                                                annehmen_bei_konzept              20000.0            35.517                 0.125                  0.030                       0.060                            0.430                             0.092
                                                annehmen_nach_vervollstaendigung  20000.0            35.670                 0.120                  0.030                       0.074                            0.399                             0.091
                                                handle_leads                      20000.0            39.935                 0.133                  0.034                       0.071                            0.403                             0.093
v3zsi                                           angebot_nachlegen                 20000.0            30.789                 0.117                  0.022                       0.039                            0.445                             0.079
                                                annehmen_bei_konzept              20000.0            35.104                 0.123                  0.028                       0.057                            0.421                             0.086
                                                annehmen_nach_vervollstaendigung  20000.0            35.846                 0.126                  0.031                       0.076                            0.415                             0.092
                                                handle_leads                      20000.0            39.702                 0.129                  0.036                       0.072                            0.412                             0.106
v3zsi2                                          angebot_nachlegen                 20000.0            30.602                 0.121                  0.023                       0.040                            0.472                             0.085
                                                annehmen_bei_konzept              20000.0            35.311                 0.126                  0.031                       0.059                            0.531                             0.139
                                                annehmen_nach_vervollstaendigung  20000.0            35.543                 0.125                  0.031                       0.075                            0.417                             0.095
                                                handle_leads                      20000.0            39.940                 0.136                  0.037                       0.074                            0.550                             0.167
sw0 (Option-Netze)                              angebot_nachlegen                 20000.0            31.758                 0.153                  0.028                       0.052                            0.611                             0.135
                                                annehmen_bei_konzept              20000.0            35.843                 0.179                  0.048                       0.068                            0.695                             0.192
                                                annehmen_nach_vervollstaendigung  20000.0            35.510                 0.173                  0.036                       0.079                            0.635                             0.144
                                                handle_leads                      20000.0            40.114                 0.189                  0.049                       0.080                            0.710                             0.186
sw0sv (Option-Netze)                            angebot_nachlegen                 20000.0            31.208                 0.139                  0.025                       0.048                            0.582                             0.135
                                                annehmen_bei_konzept              20000.0            36.046                 0.170                  0.043                       0.061                            0.669                             0.174
                                                annehmen_nach_vervollstaendigung  20000.0            37.010                 0.157                  0.037                       0.080                            0.591                             0.160
                                                handle_leads                      20000.0            40.106                 0.172                  0.045                       0.076                            0.626                             0.183
```

Laufzeit 869 s
