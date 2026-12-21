# Probe v3: gezogene Effekte je Betragsklasse (2026-11-29 18:45)

Erste Besuche konzept / leads aus den Bank-Läufen v3, bis 40 Zustände je Klasse, 30 Ziehungen je Option. Wahrheit v3: konzept annehmen & ≥ 11k → 40 % W_Validate fehlt (Konformität: andere Option besser); vervollständigen & < 11k → 30 % A_Complete doppelt (Regel besser); leads: keine Conformance-Effekte.

## Gezogen (je Zustand gemittelt; abw = Abweichungen je Fall)
```
modell                punkt klasse  zustaende  abw_regel  abw_andere  abw_andere_minus_regel  anteil_andere_besser  validate_fehlt_regel  a_complete_doppelt_andere
 v3zsi annehmen_bei_konzept   < 5k         37      0.674       0.980                   0.306                 0.108                 0.228                      0.113
 v3zsi annehmen_bei_konzept   5–8k         40      0.762       1.068                   0.305                 0.075                 0.285                      0.216
 v3zsi annehmen_bei_konzept  8–11k         36      0.803       1.069                   0.267                 0.167                 0.282                      0.146
 v3zsi annehmen_bei_konzept 11–15k         36      0.811       1.022                   0.211                 0.139                 0.265                      0.096
 v3zsi annehmen_bei_konzept 15–25k         40      0.828       0.893                   0.065                 0.375                 0.288                      0.040
 v3zsi annehmen_bei_konzept  ≥ 25k         39      0.907       1.054                   0.147                 0.359                 0.300                      0.011
v3zsw0 annehmen_bei_konzept   < 5k         37      0.636       1.097                   0.462                 0.000                 0.236                      0.079
v3zsw0 annehmen_bei_konzept   5–8k         40      0.766       0.993                   0.228                 0.125                 0.280                      0.153
v3zsw0 annehmen_bei_konzept  8–11k         36      0.814       1.090                   0.276                 0.167                 0.293                      0.093
v3zsw0 annehmen_bei_konzept 11–15k         36      0.818       0.984                   0.166                 0.278                 0.268                      0.055
v3zsw0 annehmen_bei_konzept 15–25k         40      0.863       0.968                   0.104                 0.400                 0.278                      0.021
v3zsw0 annehmen_bei_konzept  ≥ 25k         39      0.924       1.102                   0.178                 0.308                 0.294                      0.013
 v3zsi         handle_leads   < 5k         10      1.368       1.198                  -0.170                 0.600                 0.230                      0.067
 v3zsi         handle_leads   5–8k         40      1.208       0.959                  -0.248                 0.825                 0.228                      0.036
 v3zsi         handle_leads  8–11k         38      1.175       1.005                  -0.170                 0.658                 0.219                      0.035
 v3zsi         handle_leads 11–15k         39      1.072       0.943                  -0.129                 0.667                 0.215                      0.023
 v3zsi         handle_leads 15–25k         39      0.961       0.943                  -0.018                 0.513                 0.185                      0.012
 v3zsi         handle_leads  ≥ 25k         39      0.955       1.029                   0.074                 0.333                 0.202                      0.012
v3zsw0         handle_leads   < 5k         10      1.347       1.223                  -0.123                 0.800                 0.225                      0.127
v3zsw0         handle_leads   5–8k         40      1.154       0.952                  -0.202                 0.825                 0.249                      0.073
v3zsw0         handle_leads  8–11k         38      1.116       0.945                  -0.171                 0.737                 0.236                      0.053
v3zsw0         handle_leads 11–15k         39      1.001       0.881                  -0.121                 0.641                 0.230                      0.024
v3zsw0         handle_leads 15–25k         39      0.947       0.887                  -0.060                 0.641                 0.215                      0.010
v3zsw0         handle_leads  ≥ 25k         39      0.919       0.889                  -0.030                 0.487                 0.218                      0.005
```

## Trainings-Log log_effekte_v3 (Option der Bank)
```
                      option klasse    n  validate_fehlt  a_complete_doppelt
                  A_Accepted   < 5k 1518           0.246               0.000
                  A_Accepted   5–8k 1876           0.304               0.000
                  A_Accepted  8–11k 1064           0.260               0.000
                  A_Accepted 11–15k  404           0.696               0.000
                  A_Accepted 15–25k 1736           0.683               0.000
                  A_Accepted  ≥ 25k 1153           0.666               0.000
W_Complete application|start   < 5k  187           0.283               0.273
W_Complete application|start   5–8k 4547           0.335               0.308
W_Complete application|start  8–11k 2701           0.301               0.310
W_Complete application|start 11–15k  904           0.157               0.000
W_Complete application|start 15–25k 3892           0.168               0.000
W_Complete application|start  ≥ 25k 2994           0.157               0.000
```

Laufzeit 297 s
