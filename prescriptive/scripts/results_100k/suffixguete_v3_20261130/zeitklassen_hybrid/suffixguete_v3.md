# Suffixgüte und Gültigkeit im Simulator v3 (2026-12-02 08:34)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 250 Zustände je Punkt (1000 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
           Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                      
hyb_zd_zk      0.865      0.734      0.666      0.506       0.321       0.023  0.391           13.608               31.815            32.277
```

## DLS je Wahlpunkt
```
punkt      nach V.  nachlegen  leads  konzept
modell                                       
hyb_zd_zk    0.384      0.389  0.408    0.384
```

## Zeiten
```
           Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                                
hyb_zd_zk                       0.14                11.16                    0.29                  7.28            0.76                    20.42                 20.13
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1000.0            33.277                 0.000                  0.000                       0.041                            0.000                             0.000
hyb_zd_zk                                        50000.0            32.815                 0.038                  0.017                       0.055                            0.164                             0.064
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
hyb_zd_zk                                       angebot_nachlegen                 12500.0            27.907                 0.032                  0.011                       0.036                            0.149                             0.047
                                                annehmen_bei_konzept              12500.0            32.581                 0.037                  0.019                       0.054                            0.189                             0.084
                                                annehmen_nach_vervollstaendigung  12500.0            33.588                 0.034                  0.016                       0.065                            0.124                             0.052
                                                handle_leads                      12500.0            37.185                 0.050                  0.021                       0.066                            0.191                             0.071
```

Laufzeit 155 s
