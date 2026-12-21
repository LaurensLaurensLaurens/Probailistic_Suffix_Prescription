# Suffixgüte und Gültigkeit im Simulator v3 (2026-12-01 13:49)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 400 Zustände je Punkt (1600 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3zsi2      0.854      0.720      0.671      0.510       0.320       0.033  0.374           14.653               34.314            32.721
v3zsg       0.856      0.734      0.667      0.508       0.332       0.042  0.381           14.488               33.743            32.721
```

## DLS je Wahlpunkt
```
punkt   konzept  nachlegen  leads  nach V.
modell                                    
v3zsi2    0.373      0.362  0.395    0.366
v3zsg     0.383      0.368  0.401    0.370
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3zsi2                       0.45                11.33                    1.37                  7.44            0.83                    21.86                 20.48
v3zsg                        0.45                11.26                    0.71                  7.46            0.83                    21.20                 20.48
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1600.0            33.721                 0.000                  0.000                       0.052                            0.000                             0.000
v3zsi2                                           80000.0            35.314                 0.128                  0.032                       0.064                            0.494                             0.125
v3zsg                                            80000.0            34.743                 0.122                  0.030                       0.061                            0.420                             0.094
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
v3zsi2                                          angebot_nachlegen                 20000.0            30.836                 0.126                  0.026                       0.041                            0.476                             0.089
                                                annehmen_bei_konzept              20000.0            35.248                 0.127                  0.033                       0.061                            0.522                             0.139
                                                annehmen_nach_vervollstaendigung  20000.0            35.307                 0.120                  0.033                       0.081                            0.401                             0.100
                                                handle_leads                      20000.0            39.863                 0.138                  0.037                       0.074                            0.564                             0.162
v3zsg                                           angebot_nachlegen                 20000.0            30.490                 0.116                  0.022                       0.038                            0.438                             0.078
                                                annehmen_bei_konzept              20000.0            34.412                 0.127                  0.032                       0.058                            0.441                             0.099
                                                annehmen_nach_vervollstaendigung  20000.0            34.972                 0.117                  0.032                       0.077                            0.394                             0.096
                                                handle_leads                      20000.0            39.098                 0.129                  0.034                       0.071                            0.413                             0.101
```

Laufzeit 280 s
