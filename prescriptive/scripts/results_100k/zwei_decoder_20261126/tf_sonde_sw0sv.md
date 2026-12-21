# Teacher-Forcing-Probe konzept (2026-11-30 10:19)

Erste Besuche von annehmen_bei_konzept in den Bank-Läufen v3 (nicht im Training), Option der Bank, wahrer Rest des Falls Schritt für Schritt zurück ins Netz. Wahrheit v3: annehmen & ≥ 11k → Prüfung in 40 % ausgelassen; vervollständigen & < 11k → A_Complete in 30 % doppelt. mc = Mittel der Softmax über 8 Durchläufe mit Dropout-Masken wie beim Ziehen (ohne Logit-Rauschen).

## Log (Bank-Läufe)
```
                                     faelle  validate_fehlt  ausgelassen  mit_pruefung  a_doppelt  mit_a_stelle
option                       klasse                                                                            
A_Accepted|complete          < 5k       130           0.238        0.000            99      0.000           129
                             5–8k       127           0.213        0.000           100      0.000           127
                             8–11k       65           0.323        0.000            44      0.000            65
                             11–15k      21           0.762        1.286             5      0.000            21
                             15–25k     109           0.670        2.073            36      0.000           109
                             ≥ 25k       95           0.726        1.284            26      0.000            95
W_Complete application|start < 5k        12           0.333        0.250             8      0.250            12
                             5–8k       317           0.334        0.274           211      0.274           315
                             8–11k      190           0.321        0.337           129      0.337           190
                             11–15k      65           0.154        0.000            55      0.000            65
                             15–25k     315           0.178        0.000           259      0.000           315
                             ≥ 25k      235           0.153        0.000           199      0.000           231
```

## V: P(W_Validate application) an der Stelle der ersten Prüfung im Log (nur Fälle mit Prüfung)
Gelernter Effekt: bei annehmen ≥ 11k ≈ 0,6 × dem Wert bei < 11k bzw. bei vervollständigen.
```
                                     sw0sv_annehmen_mc  sw0sv_bearbeiten_mc
option                       klasse                                        
A_Accepted|complete          < 5k                0.949                0.989
                             5–8k                0.923                0.994
                             8–11k               0.896                0.993
                             11–15k              0.926                0.995
                             15–25k              0.894                0.974
                             ≥ 25k               0.833                0.994
W_Complete application|start < 5k                0.973                0.985
                             5–8k                0.827                0.893
                             8–11k               0.809                0.892
                             11–15k              0.869                0.962
                             15–25k              0.849                0.967
                             ≥ 25k               0.769                0.966
```

## A: P(zweites A_Complete|complete) direkt nach dem ersten A_Complete
Gelernter Effekt: ≈ log_rate (vervollständigen < 11k ≈ 0,3, sonst ≈ 0).
```
                                     log_rate  sw0sv_annehmen_mc  sw0sv_bearbeiten_mc
option                       klasse                                                  
A_Accepted|complete          < 5k       0.000              0.001                0.111
                             5–8k       0.000              0.001                0.055
                             8–11k      0.000              0.001                0.033
                             11–15k     0.000              0.001                0.020
                             15–25k     0.000              0.002                0.018
                             ≥ 25k      0.000              0.001                0.008
W_Complete application|start < 5k       0.250              0.027                0.232
                             5–8k       0.276              0.028                0.190
                             8–11k      0.337              0.026                0.155
                             11–15k     0.000              0.007                0.093
                             15–25k     0.000              0.005                0.066
                             ≥ 25k      0.000              0.006                0.035
```

Plausibilität (Schritte richtig zugeordnet): mittlere P(wahres nächstes Event) je Schritt bis zum Fallende
```
sw0sv_annehmen_mc     0.820
sw0sv_bearbeiten_mc   0.812
```

Laufzeit 576 s
