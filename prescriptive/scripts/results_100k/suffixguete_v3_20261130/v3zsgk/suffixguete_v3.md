# Suffixgüte und Gültigkeit im Simulator v3 (2026-12-02 08:52)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 250 Zustände je Punkt (1000 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3zsg       0.865      0.730      0.663      0.509       0.311       0.039  0.386           14.132               33.679            32.277
v3zsgk      0.865      0.729      0.665      0.507       0.297       0.036  0.389           13.780               32.469            32.277
```

## DLS je Wahlpunkt
```
punkt   nach V.  leads  nachlegen  konzept
modell                                    
v3zsg     0.371  0.404      0.383    0.387
v3zsgk    0.376  0.406      0.385    0.388
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3zsg                        0.26                11.30                    1.03                  7.42            0.81                    21.15                 20.13
v3zsgk                       0.12                11.16                    0.60                  7.24            0.76                    20.73                 20.13
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1000.0            33.277                 0.000                  0.000                       0.041                            0.000                             0.000
v3zsg                                            50000.0            34.679                 0.122                  0.031                       0.062                            0.441                             0.103
v3zsgk                                           50000.0            33.469                 0.038                  0.017                       0.057                            0.168                             0.064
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
v3zsg                                           angebot_nachlegen                 12500.0            30.172                 0.120                  0.023                       0.042                            0.474                             0.083
                                                annehmen_bei_konzept              12500.0            34.364                 0.123                  0.033                       0.057                            0.462                             0.114
                                                annehmen_nach_vervollstaendigung  12500.0            35.011                 0.120                  0.033                       0.077                            0.408                             0.099
                                                handle_leads                      12500.0            39.169                 0.125                  0.035                       0.072                            0.426                             0.113
v3zsgk                                          angebot_nachlegen                 12500.0            28.860                 0.032                  0.011                       0.040                            0.146                             0.045
                                                annehmen_bei_konzept              12500.0            33.001                 0.036                  0.019                       0.053                            0.180                             0.071
                                                annehmen_nach_vervollstaendigung  12500.0            33.935                 0.036                  0.018                       0.069                            0.133                             0.056
                                                handle_leads                      12500.0            38.078                 0.048                  0.022                       0.068                            0.205                             0.079
```

Laufzeit 300 s
