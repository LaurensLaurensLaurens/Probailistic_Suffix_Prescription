# Teacher-Forcing-Probe konzept (2026-11-29 19:17)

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
                                     v3zsi_mc  v3zsw0_mc  v3zdms_mc
option                       klasse                                
A_Accepted|complete          < 5k       0.979      0.956      0.974
                             5–8k       0.962      0.948      0.965
                             8–11k      0.942      0.929      0.955
                             11–15k     0.961      0.957      0.967
                             15–25k     0.925      0.909      0.936
                             ≥ 25k      0.911      0.885      0.930
W_Complete application|start < 5k       0.994      0.987      0.992
                             5–8k       0.896      0.890      0.897
                             8–11k      0.894      0.886      0.894
                             11–15k     0.967      0.958      0.960
                             15–25k     0.973      0.959      0.967
                             ≥ 25k      0.968      0.945      0.955
```

## A: P(zweites A_Complete|complete) direkt nach dem ersten A_Complete
Gelernter Effekt: ≈ log_rate (vervollständigen < 11k ≈ 0,3, sonst ≈ 0).
```
                                     log_rate  v3zsi_mc  v3zsw0_mc  v3zdms_mc
option                       klasse                                          
A_Accepted|complete          < 5k       0.000     0.010      0.009      0.023
                             5–8k       0.000     0.011      0.008      0.022
                             8–11k      0.000     0.004      0.003      0.008
                             11–15k     0.000     0.002      0.002      0.004
                             15–25k     0.000     0.003      0.003      0.005
                             ≥ 25k      0.000     0.001      0.001      0.001
W_Complete application|start < 5k       0.250     0.236      0.196      0.249
                             5–8k       0.276     0.268      0.202      0.292
                             8–11k      0.337     0.193      0.133      0.232
                             11–15k     0.000     0.095      0.035      0.110
                             15–25k     0.000     0.038      0.014      0.048
                             ≥ 25k      0.000     0.010      0.004      0.009
```

Plausibilität (Schritte richtig zugeordnet): mittlere P(wahres nächstes Event) je Schritt bis zum Fallende
```
v3zsi_mc    0.818
v3zsw0_mc   0.820
v3zdms_mc   0.817
```

Laufzeit 1472 s
