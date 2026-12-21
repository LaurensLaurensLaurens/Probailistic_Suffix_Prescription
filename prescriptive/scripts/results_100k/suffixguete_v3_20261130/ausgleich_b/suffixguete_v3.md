# Suffixgüte und Gültigkeit im Simulator v3 (2026-12-02 17:28)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 250 Zustände je Punkt (1000 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3zsgk      0.865      0.729      0.665      0.507       0.297       0.036  0.389           13.780               32.469            32.277
v3zsgb      0.864      0.728      0.657      0.513       0.318       0.034  0.401           13.607               31.566            32.277
```

## DLS je Wahlpunkt
```
punkt   nach V.  leads  nachlegen  konzept
modell                                    
v3zsgk    0.376  0.406      0.385    0.388
v3zsgb    0.386  0.417      0.401    0.400
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3zsgk                       0.12                11.16                    0.60                  7.24            0.76                    20.73                 20.13
v3zsgb                       0.13                11.08                    0.54                  7.22            0.74                    20.67                 20.13
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1000.0            33.277                 0.000                  0.000                       0.041                            0.000                             0.000
v3zsgk                                           50000.0            33.469                 0.038                  0.017                       0.057                            0.168                             0.064
v3zsgb                                           50000.0            32.566                 0.025                  0.008                       0.048                            0.115                             0.031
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
v3zsgk                                          angebot_nachlegen                 12500.0            28.860                 0.032                  0.011                       0.040                            0.146                             0.045
                                                annehmen_bei_konzept              12500.0            33.001                 0.036                  0.019                       0.053                            0.180                             0.071
                                                annehmen_nach_vervollstaendigung  12500.0            33.935                 0.036                  0.018                       0.069                            0.133                             0.056
                                                handle_leads                      12500.0            38.078                 0.048                  0.022                       0.068                            0.205                             0.079
v3zsgb                                          angebot_nachlegen                 12500.0            27.774                 0.020                  0.006                       0.038                            0.106                             0.027
                                                annehmen_bei_konzept              12500.0            31.970                 0.024                  0.008                       0.041                            0.106                             0.029
                                                annehmen_nach_vervollstaendigung  12500.0            33.600                 0.022                  0.007                       0.060                            0.080                             0.023
                                                handle_leads                      12500.0            36.922                 0.036                  0.012                       0.054                            0.163                             0.044
```

Laufzeit 309 s
