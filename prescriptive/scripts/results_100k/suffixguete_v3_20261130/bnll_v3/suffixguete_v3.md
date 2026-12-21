# Suffixgüte und Gültigkeit im Simulator v3 (2026-12-01 21:58)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 250 Zustände je Punkt (1000 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3zd        0.865      0.729      0.661      0.501       0.307       0.046  0.389           13.764               32.665            32.277
v3zdb1      0.865      0.732      0.656      0.498       0.305       0.038  0.389           13.673               31.882            32.277
```

## DLS je Wahlpunkt
```
punkt   nach V.  leads  nachlegen  konzept
modell                                    
v3zd      0.373  0.410      0.393    0.381
v3zdb1    0.374  0.415      0.388    0.381
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3zd                         0.28                11.09                   -0.70                  7.50            0.78                    19.43                 20.13
v3zdb1                       2.20                12.57                    5.19                  8.07            0.62                    25.31                 20.13
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1000.0            33.277                 0.000                  0.000                       0.041                            0.000                             0.000
v3zd                                             50000.0            33.665                 0.102                  0.027                       0.060                            0.375                             0.091
v3zdb1                                           50000.0            32.882                 0.044                  0.018                       0.057                            0.182                             0.063
```

## Gültigkeit je Wahlpunkt
```
                                                                                  Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                          punkt                                                                                                                                                                                                  
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm) alle                              25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)       angebot_nachlegen                   250.0            29.496                 0.000                  0.000                       0.040                            0.000                             0.000
                                                annehmen_bei_konzept                250.0            34.564                 0.000                  0.000                       0.048                            0.000                             0.000
                                                annehmen_nach_vervollstaendigung    250.0            32.856                 0.000                  0.000                       0.032                            0.000                             0.000
                                                handle_leads                        250.0            36.192                 0.000                  0.000                       0.044                            0.000                             0.000
v3zd                                            angebot_nachlegen                 12500.0            28.952                 0.097                  0.018                       0.037                            0.390                             0.069
                                                annehmen_bei_konzept              12500.0            33.807                 0.102                  0.030                       0.058                            0.389                             0.097
                                                annehmen_nach_vervollstaendigung  12500.0            33.804                 0.098                  0.030                       0.075                            0.342                             0.094
                                                handle_leads                      12500.0            38.099                 0.109                  0.032                       0.072                            0.379                             0.101
v3zdb1                                          angebot_nachlegen                 12500.0            28.051                 0.036                  0.011                       0.038                            0.169                             0.045
                                                annehmen_bei_konzept              12500.0            32.792                 0.043                  0.020                       0.053                            0.192                             0.071
                                                annehmen_nach_vervollstaendigung  12500.0            33.239                 0.040                  0.018                       0.071                            0.151                             0.062
                                                handle_leads                      12500.0            37.446                 0.058                  0.022                       0.067                            0.210                             0.069
```

Laufzeit 280 s
