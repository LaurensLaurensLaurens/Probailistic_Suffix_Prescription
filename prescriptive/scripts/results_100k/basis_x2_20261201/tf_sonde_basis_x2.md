# Teacher-Forcing-Probe konzept (2026-12-01 08:13)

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
                                     simv3_basis_mc  simv3x2_basis_mc
option                       klasse                                  
A_Accepted|complete          < 5k             0.955             0.944
                             5–8k             0.965             0.951
                             8–11k            0.957             0.940
                             11–15k           0.979             0.969
                             15–25k           0.958             0.950
                             ≥ 25k            0.973             0.959
W_Complete application|start < 5k             0.975             0.974
                             5–8k             0.891             0.897
                             8–11k            0.891             0.889
                             11–15k           0.949             0.956
                             15–25k           0.957             0.959
                             ≥ 25k            0.956             0.959
```

## A: P(zweites A_Complete|complete) direkt nach dem ersten A_Complete
Gelernter Effekt: ≈ log_rate (vervollständigen < 11k ≈ 0,3, sonst ≈ 0).
```
                                     log_rate  simv3_basis_mc  simv3x2_basis_mc
option                       klasse                                            
A_Accepted|complete          < 5k       0.000           0.011             0.008
                             5–8k       0.000           0.018             0.010
                             8–11k      0.000           0.014             0.008
                             11–15k     0.000           0.013             0.008
                             15–25k     0.000           0.016             0.009
                             ≥ 25k      0.000           0.014             0.010
W_Complete application|start < 5k       0.250           0.088             0.097
                             5–8k       0.276           0.103             0.126
                             8–11k      0.337           0.111             0.136
                             11–15k     0.000           0.068             0.071
                             15–25k     0.000           0.059             0.061
                             ≥ 25k      0.000           0.059             0.056
```

Plausibilität (Schritte richtig zugeordnet): mittlere P(wahres nächstes Event) je Schritt bis zum Fallende
```
simv3_basis_mc     0.814
simv3x2_basis_mc   0.821
```

Laufzeit 576 s
