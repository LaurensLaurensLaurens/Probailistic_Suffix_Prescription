# Suffixgüte und Gültigkeit im Simulator v3 (2026-11-30 11:12)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 8 Zustände je Punkt (32 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 10 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
                      Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                                 
v3zdms                    0.812       0.75      0.531      0.469       0.281        0.00  0.387           14.119               32.038            32.688
sw0sv (Option-Netze)      0.812       0.75      0.562      0.594       0.375        0.13  0.415           13.169               36.212            32.688
```

## DLS je Wahlpunkt
```
punkt                 leads  nachlegen  nach V.  konzept
modell                                                  
v3zdms                0.453      0.421    0.328    0.344
sw0sv (Option-Netze)  0.467      0.409    0.400    0.384
```

## Zeiten
```
                      Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                                           
v3zdms                                     0.20                10.15                    4.34                  6.69            0.72                    22.17                 17.83
sw0sv (Option-Netze)                       0.31                10.37                    4.19                  7.16            0.84                    22.02                 17.83
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)           32.0            33.688                 0.000                  0.000                       0.000                            0.000                             0.000
v3zdms                                             320.0            33.038                 0.116                  0.038                       0.069                            0.369                             0.114
sw0sv (Option-Netze)                               320.0            37.212                 0.197                  0.050                       0.066                            0.865                             0.269
```

## Gültigkeit je Wahlpunkt
```
                                                                                  Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                          punkt                                                                                                                                                                                                  
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm) alle                              25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)       angebot_nachlegen                     8.0            20.625                 0.000                  0.000                       0.000                            0.000                             0.000
                                                annehmen_bei_konzept                  8.0            33.875                 0.000                  0.000                       0.000                            0.000                             0.000
                                                annehmen_nach_vervollstaendigung      8.0            43.875                 0.000                  0.000                       0.000                            0.000                             0.000
                                                handle_leads                          8.0            36.375                 0.000                  0.000                       0.000                            0.000                             0.000
v3zdms                                          angebot_nachlegen                    80.0            28.800                 0.150                  0.025                       0.038                            0.521                             0.087
                                                annehmen_bei_konzept                 80.0            31.725                 0.100                  0.050                       0.050                            0.394                             0.158
                                                annehmen_nach_vervollstaendigung     80.0            33.575                 0.138                  0.012                       0.125                            0.410                             0.037
                                                handle_leads                         80.0            38.050                 0.075                  0.062                       0.062                            0.197                             0.164
sw0sv (Option-Netze)                            angebot_nachlegen                    80.0            30.850                 0.150                  0.025                       0.050                            0.608                             0.081
                                                annehmen_bei_konzept                 80.0            36.262                 0.275                  0.075                       0.075                            0.931                             0.207
                                                annehmen_nach_vervollstaendigung     80.0            40.188                 0.200                  0.038                       0.038                            1.182                             0.404
                                                handle_leads                         80.0            41.550                 0.162                  0.062                       0.100                            0.692                             0.331
```

Laufzeit 20 s
