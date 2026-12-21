# Suffixgüte und Gültigkeit im Simulator v3 (2026-12-02 08:30)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 250 Zustände je Punkt (1000 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3ze0       0.865      0.729      0.658      0.497       0.315       0.050  0.392           13.850               32.540            32.277
v3zd        0.867      0.741      0.665      0.502       0.311       0.049  0.389           13.820               32.730            32.277
v3ze75      0.868      0.732      0.668      0.502       0.300       0.036  0.378           13.969               33.226            32.277
```

## DLS je Wahlpunkt
```
punkt   nach V.  konzept  nachlegen  leads
modell                                    
v3ze0     0.379    0.391      0.389  0.410
v3zd      0.373    0.381      0.389  0.411
v3ze75    0.364    0.372      0.374  0.400
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3ze0                        0.32                11.20                   -0.15                  7.49            0.80                    19.97                 20.13
v3zd                         0.28                11.05                   -0.73                  7.46            0.78                    19.40                 20.13
v3ze75                       0.28                11.12                   -0.12                  7.43            0.82                    20.01                 20.13
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1000.0            33.277                 0.000                  0.000                       0.041                            0.000                             0.000
v3ze0                                            50000.0            33.540                 0.095                  0.021                       0.059                            0.475                             0.109
v3zd                                             50000.0            33.730                 0.100                  0.027                       0.060                            0.368                             0.093
v3ze75                                           50000.0            34.226                 0.114                  0.050                       0.070                            0.423                             0.166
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
v3ze0                                           angebot_nachlegen                 12500.0            28.422                 0.086                  0.015                       0.038                            0.555                             0.133
                                                annehmen_bei_konzept              12500.0            33.616                 0.094                  0.024                       0.057                            0.518                             0.125
                                                annehmen_nach_vervollstaendigung  12500.0            34.070                 0.091                  0.018                       0.073                            0.309                             0.058
                                                handle_leads                      12500.0            38.052                 0.107                  0.026                       0.070                            0.527                             0.125
v3zd                                            angebot_nachlegen                 12500.0            29.049                 0.092                  0.018                       0.036                            0.375                             0.068
                                                annehmen_bei_konzept              12500.0            33.837                 0.097                  0.029                       0.057                            0.379                             0.104
                                                annehmen_nach_vervollstaendigung  12500.0            33.959                 0.097                  0.029                       0.078                            0.337                             0.089
                                                handle_leads                      12500.0            38.074                 0.114                  0.033                       0.070                            0.382                             0.104
v3ze75                                          angebot_nachlegen                 12500.0            29.527                 0.102                  0.026                       0.044                            0.431                             0.108
                                                annehmen_bei_konzept              12500.0            34.193                 0.104                  0.059                       0.070                            0.398                             0.193
                                                annehmen_nach_vervollstaendigung  12500.0            34.560                 0.117                  0.054                       0.083                            0.398                             0.167
                                                handle_leads                      12500.0            38.625                 0.133                  0.061                       0.084                            0.461                             0.186
```

Laufzeit 444 s
