# Suffixgüte und Gültigkeit im Simulator v3 (2026-12-02 20:20)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 250 Zustände je Punkt (1000 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3zsgk      0.867      0.736      0.652      0.504       0.307       0.034  0.388           13.843               32.467            32.277
v3zsgc      0.869      0.738      0.658      0.502       0.321       0.027  0.405           13.392               30.740            32.277
v3zsgb      0.864      0.738      0.654      0.506       0.323       0.040  0.401           13.584               31.524            32.277
```

## DLS je Wahlpunkt
```
punkt   nach V.  konzept  nachlegen  leads
modell                                    
v3zsgk    0.375    0.388      0.382  0.409
v3zsgc    0.387    0.406      0.407  0.421
v3zsgb    0.385    0.402      0.400  0.418
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3zsgk                       0.14                11.19                    0.59                  7.32            0.76                    20.72                 20.13
v3zsgc                       0.14                11.18                    0.81                  7.29            0.76                    20.94                 20.13
v3zsgb                       0.15                11.18                    0.55                  7.32            0.75                    20.68                 20.13
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1000.0            33.277                 0.000                  0.000                       0.041                            0.000                             0.000
v3zsgk                                           50000.0            33.467                 0.039                  0.018                       0.057                            0.166                             0.065
v3zsgc                                           50000.0            31.740                 0.022                  0.008                       0.048                            0.095                             0.033
v3zsgb                                           50000.0            32.524                 0.026                  0.009                       0.048                            0.117                             0.030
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
v3zsgk                                          angebot_nachlegen                 12500.0            28.847                 0.033                  0.011                       0.037                            0.148                             0.045
                                                annehmen_bei_konzept              12500.0            33.072                 0.038                  0.019                       0.053                            0.187                             0.077
                                                annehmen_nach_vervollstaendigung  12500.0            34.039                 0.037                  0.020                       0.070                            0.138                             0.062
                                                handle_leads                      12500.0            37.911                 0.046                  0.022                       0.069                            0.185                             0.074
v3zsgc                                          angebot_nachlegen                 12500.0            27.151                 0.014                  0.004                       0.036                            0.066                             0.018
                                                annehmen_bei_konzept              12500.0            31.219                 0.020                  0.009                       0.041                            0.091                             0.034
                                                annehmen_nach_vervollstaendigung  12500.0            32.542                 0.020                  0.006                       0.058                            0.073                             0.022
                                                handle_leads                      12500.0            36.049                 0.033                  0.013                       0.055                            0.142                             0.052
v3zsgb                                          angebot_nachlegen                 12500.0            27.751                 0.019                  0.005                       0.036                            0.095                             0.019
                                                annehmen_bei_konzept              12500.0            31.951                 0.024                  0.009                       0.041                            0.115                             0.032
                                                annehmen_nach_vervollstaendigung  12500.0            33.624                 0.023                  0.008                       0.061                            0.082                             0.025
                                                handle_leads                      12500.0            36.771                 0.037                  0.013                       0.056                            0.168                             0.042
```

Laufzeit 476 s
