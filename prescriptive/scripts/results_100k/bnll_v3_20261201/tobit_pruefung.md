# Tobit-Prüfung an den echten Abständen (TF-Sonde, 1.500 Bank-Fälle v3)

Schritte 30559, Anteil Abstand ≤ 1 min 0.579, ≤ 1 h 0.811.

## Je Event (Tage)

```
                         event    n   echt  Median    q75    q90  ≤1min  Normal gez.  Tobit μ  Tobit σ  Tobit gez.  LogN Mittel
          A_Cancelled|complete  463 19.234  26.539 27.502 30.172  0.039       19.509   19.025   12.391      19.360      803.368
       O_Create Offer|complete  744  1.738   0.003  0.064  5.953  0.110        2.862    1.345    5.034       2.752        4.019
W_Call incomplete files|resume 1489  1.086   0.069  0.282  3.452  0.054        1.859    0.964    3.220       1.824        2.427
           O_Accepted|complete  835  0.793   0.038  0.161  1.089  0.093        1.539    0.595    2.918       1.486        1.267
             A_Denied|complete  113  0.278   0.015  0.058  0.757  0.018        0.474    0.269    0.800       0.471        0.206
           A_Accepted|complete  411  0.249   0.007  0.069  0.365  0.012        0.675    0.236    1.366       0.671        0.127
W_Validate application|schedul 1095  0.244   0.000  0.000  0.000  0.968        0.754  -33.954   18.373       0.232        0.000
```

## Verzerrung gezogen − echt je Schritt (gewichtet)

```
event          Gruppen  40, Schritte 30324: Normal +0.193, Tobit +0.118
vorher+event   Gruppen  78, Schritte 28138: Normal +0.083, Tobit +0.065
```

Zum Vergleich v3zdb1 (Netz, TF): gezogen − echt je Schritt +0.184
