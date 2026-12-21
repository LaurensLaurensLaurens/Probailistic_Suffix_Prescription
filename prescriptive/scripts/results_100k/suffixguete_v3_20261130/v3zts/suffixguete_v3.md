# Suffixgüte und Gültigkeit im Simulator v3 (2026-11-30 14:44)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 400 Zustände je Punkt (1600 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3zdms      0.854      0.740      0.674      0.510       0.323       0.039  0.382           14.438               33.209            32.721
v3zts       0.852      0.735      0.671      0.516       0.332       0.037  0.383           14.361               33.495            32.721
```

## DLS je Wahlpunkt
```
punkt   konzept  nachlegen  leads  nach V.
modell                                    
v3zdms    0.377      0.376  0.404    0.373
v3zts     0.380      0.376  0.403    0.374
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3zdms                       0.42                11.25                    0.61                  7.47            0.81                    21.09                 20.48
v3zts                        0.47                11.45                    1.81                  7.46            0.84                    22.29                 20.48
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1600.0            33.721                 0.000                  0.000                       0.052                            0.000                             0.000
v3zdms                                           80000.0            34.209                 0.118                  0.026                       0.059                            0.409                             0.084
v3zts                                            80000.0            34.495                 0.120                  0.028                       0.061                            0.416                             0.089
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
v3zdms                                          angebot_nachlegen                 20000.0            29.496                 0.109                  0.018                       0.038                            0.421                             0.065
                                                annehmen_bei_konzept              20000.0            34.317                 0.119                  0.028                       0.058                            0.411                             0.091
                                                annehmen_nach_vervollstaendigung  20000.0            34.515                 0.114                  0.027                       0.072                            0.385                             0.083
                                                handle_leads                      20000.0            38.508                 0.130                  0.031                       0.067                            0.421                             0.093
v3zts                                           angebot_nachlegen                 20000.0            30.046                 0.111                  0.021                       0.038                            0.426                             0.075
                                                annehmen_bei_konzept              20000.0            34.802                 0.121                  0.028                       0.060                            0.417                             0.089
                                                annehmen_nach_vervollstaendigung  20000.0            34.601                 0.116                  0.029                       0.076                            0.390                             0.091
                                                handle_leads                      20000.0            38.531                 0.134                  0.033                       0.069                            0.431                             0.098
```

Laufzeit 273 s
