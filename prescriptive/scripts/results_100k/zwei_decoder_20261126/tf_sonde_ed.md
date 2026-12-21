# Teacher-Forcing-Probe konzept (2026-12-02 07:38)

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
                                     v3ze0_mc  v3zd_mc  v3ze75_mc
option                       klasse                              
A_Accepted|complete          < 5k       0.987    0.974      0.966
                             5–8k       0.988    0.965      0.972
                             8–11k      0.966    0.955      0.965
                             11–15k     0.932    0.967      0.975
                             15–25k     0.852    0.936      0.947
                             ≥ 25k      0.759    0.930      0.959
W_Complete application|start < 5k       0.995    0.992      0.988
                             5–8k       0.887    0.897      0.887
                             8–11k      0.890    0.894      0.882
                             11–15k     0.966    0.960      0.957
                             15–25k     0.975    0.967      0.962
                             ≥ 25k      0.958    0.955      0.953
```

## A: P(zweites A_Complete|complete) direkt nach dem ersten A_Complete
Gelernter Effekt: ≈ log_rate (vervollständigen < 11k ≈ 0,3, sonst ≈ 0).
```
                                     log_rate  v3ze0_mc  v3zd_mc  v3ze75_mc
option                       klasse                                        
A_Accepted|complete          < 5k       0.000     0.027    0.023      0.039
                             5–8k       0.000     0.038    0.022      0.053
                             8–11k      0.000     0.011    0.008      0.026
                             11–15k     0.000     0.003    0.004      0.013
                             15–25k     0.000     0.002    0.005      0.011
                             ≥ 25k      0.000     0.001    0.001      0.003
W_Complete application|start < 5k       0.250     0.287    0.249      0.210
                             5–8k       0.276     0.384    0.292      0.240
                             8–11k      0.337     0.294    0.232      0.193
                             11–15k     0.000     0.170    0.110      0.125
                             15–25k     0.000     0.047    0.048      0.071
                             ≥ 25k      0.000     0.003    0.009      0.018
```

Plausibilität (Schritte richtig zugeordnet): mittlere P(wahres nächstes Event) je Schritt bis zum Fallende
```
v3ze0_mc    0.817
v3zd_mc     0.817
v3ze75_mc   0.811
```

Laufzeit 908 s
