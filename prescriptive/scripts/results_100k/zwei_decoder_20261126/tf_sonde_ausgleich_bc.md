# Teacher-Forcing-Probe konzept (2026-12-02 19:43)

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
                                     v3zsgk_mc  v3zsgc_mc  v3zsgb_mc
option                       klasse                                 
A_Accepted|complete          < 5k        0.976      0.994      0.994
                             5–8k        0.976      0.995      0.995
                             8–11k       0.961      0.993      0.993
                             11–15k      0.818      0.819      0.802
                             15–25k      0.766      0.804      0.795
                             ≥ 25k       0.729      0.786      0.795
W_Complete application|start < 5k        0.993      0.997      0.997
                             5–8k        0.893      0.888      0.890
                             8–11k       0.889      0.883      0.885
                             11–15k      0.969      0.976      0.976
                             15–25k      0.968      0.978      0.978
                             ≥ 25k       0.962      0.975      0.969
```

## A: P(zweites A_Complete|complete) direkt nach dem ersten A_Complete
Gelernter Effekt: ≈ log_rate (vervollständigen < 11k ≈ 0,3, sonst ≈ 0).
```
                                     log_rate  v3zsgk_mc  v3zsgc_mc  v3zsgb_mc
option                       klasse                                           
A_Accepted|complete          < 5k       0.000      0.008      0.005      0.003
                             5–8k       0.000      0.030      0.009      0.004
                             8–11k      0.000      0.018      0.006      0.003
                             11–15k     0.000      0.001      0.000      0.000
                             15–25k     0.000      0.001      0.000      0.000
                             ≥ 25k      0.000      0.001      0.000      0.001
W_Complete application|start < 5k       0.250      0.218      0.220      0.182
                             5–8k       0.276      0.328      0.273      0.278
                             8–11k      0.337      0.312      0.269      0.269
                             11–15k     0.000      0.021      0.012      0.007
                             15–25k     0.000      0.007      0.001      0.002
                             ≥ 25k      0.000      0.006      0.001      0.002
```

Plausibilität (Schritte richtig zugeordnet): mittlere P(wahres nächstes Event) je Schritt bis zum Fallende
```
v3zsgk_mc   0.818
v3zsgc_mc   0.825
v3zsgb_mc   0.823
```

Laufzeit 923 s
