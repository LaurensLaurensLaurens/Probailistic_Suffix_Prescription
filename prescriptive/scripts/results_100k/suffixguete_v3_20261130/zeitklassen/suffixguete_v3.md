# Suffixgüte und Gültigkeit im Simulator v3 (2026-12-02 01:54)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 250 Zustände je Punkt (1000 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3zd        0.867      0.741      0.665      0.502       0.311       0.049  0.389           13.820               32.730            32.277
v3zdb1      0.867      0.737      0.660      0.501       0.311       0.026  0.389           13.660               31.902            32.277
v3zk        0.866      0.739      0.657      0.512       0.296       0.024  0.381           14.186               34.255            32.277
```

## DLS je Wahlpunkt
```
punkt   nach V.  konzept  nachlegen  leads
modell                                    
v3zd      0.373    0.381      0.389  0.411
v3zdb1    0.373    0.380      0.386  0.414
v3zk      0.373    0.370      0.383  0.400
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3zd                         0.28                11.05                   -0.73                  7.46            0.78                    19.40                 20.13
v3zdb1                       2.27                12.53                    5.18                  8.01            0.62                    25.30                 20.13
v3zk                         0.14                11.39                    1.32                  7.40            0.76                    21.44                 20.13
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1000.0            33.277                 0.000                  0.000                       0.041                            0.000                             0.000
v3zd                                             50000.0            33.730                 0.100                  0.027                       0.060                            0.368                             0.093
v3zdb1                                           50000.0            32.902                 0.046                  0.019                       0.057                            0.192                             0.069
v3zk                                             50000.0            35.255                 0.036                  0.017                       0.062                            0.128                             0.052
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
v3zd                                            angebot_nachlegen                 12500.0            29.049                 0.092                  0.018                       0.036                            0.375                             0.068
                                                annehmen_bei_konzept              12500.0            33.837                 0.097                  0.029                       0.057                            0.379                             0.104
                                                annehmen_nach_vervollstaendigung  12500.0            33.959                 0.097                  0.029                       0.078                            0.337                             0.089
                                                handle_leads                      12500.0            38.074                 0.114                  0.033                       0.070                            0.382                             0.104
v3zdb1                                          angebot_nachlegen                 12500.0            28.006                 0.040                  0.013                       0.034                            0.180                             0.057
                                                annehmen_bei_konzept              12500.0            32.823                 0.045                  0.020                       0.053                            0.202                             0.077
                                                annehmen_nach_vervollstaendigung  12500.0            33.288                 0.043                  0.019                       0.072                            0.159                             0.062
                                                handle_leads                      12500.0            37.491                 0.058                  0.023                       0.069                            0.223                             0.078
v3zk                                            angebot_nachlegen                 12500.0            29.996                 0.027                  0.008                       0.042                            0.107                             0.030
                                                annehmen_bei_konzept              12500.0            35.115                 0.035                  0.019                       0.058                            0.135                             0.061
                                                annehmen_nach_vervollstaendigung  12500.0            36.001                 0.034                  0.019                       0.076                            0.115                             0.057
                                                handle_leads                      12500.0            39.908                 0.047                  0.020                       0.072                            0.149                             0.055
```

Laufzeit 466 s
