# Probe v3: gezogene Effekte je Betragsklasse (2026-11-30 01:50)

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
v3zsi2 annehmen_bei_konzept   < 5k         37      0.618       1.000                   0.382                 0.027                 0.256                      0.127
v3zsi2 annehmen_bei_konzept   5–8k         40      0.797       1.222                   0.426                 0.025                 0.307                      0.278
v3zsi2 annehmen_bei_konzept  8–11k         36      0.845       1.179                   0.334                 0.083                 0.299                      0.188
v3zsi2 annehmen_bei_konzept 11–15k         36      0.849       1.141                   0.292                 0.167                 0.286                      0.129
v3zsi2 annehmen_bei_konzept 15–25k         40      0.832       0.968                   0.136                 0.275                 0.285                      0.046
v3zsi2 annehmen_bei_konzept  ≥ 25k         39      1.125       1.222                   0.097                 0.359                 0.274                      0.015
 v3zsi         handle_leads   < 5k         10      1.368       1.198                  -0.170                 0.600                 0.230                      0.067
 v3zsi         handle_leads   5–8k         40      1.208       0.959                  -0.248                 0.825                 0.228                      0.036
 v3zsi         handle_leads  8–11k         38      1.175       1.005                  -0.170                 0.658                 0.219                      0.035
 v3zsi         handle_leads 11–15k         39      1.072       0.943                  -0.129                 0.667                 0.215                      0.023
 v3zsi         handle_leads 15–25k         39      0.961       0.943                  -0.018                 0.513                 0.185                      0.012
 v3zsi         handle_leads  ≥ 25k         39      0.955       1.029                   0.074                 0.333                 0.202                      0.012
v3zsi2         handle_leads   < 5k         10      1.465       1.262                  -0.203                 0.900                 0.270                      0.155
v3zsi2         handle_leads   5–8k         40      1.315       1.135                  -0.180                 0.725                 0.253                      0.125
v3zsi2         handle_leads  8–11k         38      1.354       1.108                  -0.246                 0.816                 0.233                      0.090
v3zsi2         handle_leads 11–15k         39      1.217       1.003                  -0.214                 0.692                 0.229                      0.041
v3zsi2         handle_leads 15–25k         39      1.101       1.029                  -0.072                 0.641                 0.193                      0.024
v3zsi2         handle_leads  ≥ 25k         39      1.060       1.077                   0.017                 0.385                 0.192                      0.015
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

Laufzeit 298 s
