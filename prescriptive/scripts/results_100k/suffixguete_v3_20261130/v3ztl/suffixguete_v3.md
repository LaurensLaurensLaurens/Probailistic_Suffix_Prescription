# Suffixgüte und Gültigkeit im Simulator v3 (2026-11-30 18:45)

Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis 400 Zustände je Punkt (1600 insgesamt; verfügbar {'angebot_nachlegen': 2330, 'annehmen_bei_konzept': 1681, 'annehmen_nach_vervollstaendigung': 1395, 'handle_leads': 1459}), 50 Ziehungen je Zustand (option_suffixes wie online). Suffix = Events nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des 4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.

## Events (Mittel über alle Zustände)
```
        Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Suffixlänge gezogen  Suffixlänge echt
modell                                                                                                                                   
v3zdms      0.852      0.731      0.668      0.513       0.332       0.030  0.383           14.203               33.093            32.721
v3ztl       0.858      0.736      0.670      0.532       0.322       0.055  0.387           14.812               34.804            32.721
```

## DLS je Wahlpunkt
```
punkt   konzept  nachlegen  leads  nach V.
modell                                    
v3zdms    0.379      0.375  0.405    0.373
v3ztl     0.385      0.380  0.405    0.376
```

## Zeiten
```
        Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
modell                                                                                                                                                             
v3zdms                       0.43                11.20                    0.63                  7.45            0.82                    21.11                 20.48
v3ztl                        0.43                11.27                    1.12                  7.43            0.84                    21.61                 20.48
```

## Gültigkeit (alle Punkte)
```
                                                 Suffixe  Events je Suffix  mit Verstoß zwischen  mit Verstoß innerhalb  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
Quelle                                                                                                                                                                                                                
v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)  25600.0            39.981                 0.000                  0.000                       0.047                            0.000                             0.000
Simulator, echte Fortsetzung (Bank-Läufe)         1600.0            33.721                 0.000                  0.000                       0.052                            0.000                             0.000
v3zdms                                           80000.0            34.093                 0.117                  0.027                       0.059                            0.408                             0.086
v3ztl                                            80000.0            35.804                 0.108                  0.021                       0.067                            0.356                             0.064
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
v3zdms                                          angebot_nachlegen                 20000.0            29.650                 0.108                  0.020                       0.036                            0.419                             0.071
                                                annehmen_bei_konzept              20000.0            34.259                 0.118                  0.028                       0.058                            0.408                             0.089
                                                annehmen_nach_vervollstaendigung  20000.0            34.240                 0.114                  0.028                       0.074                            0.385                             0.088
                                                handle_leads                      20000.0            38.222                 0.130                  0.031                       0.068                            0.420                             0.094
v3ztl                                           angebot_nachlegen                 20000.0            31.167                 0.101                  0.015                       0.051                            0.374                             0.055
                                                annehmen_bei_konzept              20000.0            35.753                 0.109                  0.021                       0.061                            0.364                             0.065
                                                annehmen_nach_vervollstaendigung  20000.0            36.106                 0.105                  0.022                       0.083                            0.344                             0.066
                                                handle_leads                      20000.0            40.189                 0.116                  0.024                       0.072                            0.346                             0.069
```

Laufzeit 273 s
