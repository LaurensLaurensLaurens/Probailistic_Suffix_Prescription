# Probe v3: gezogene Effekte je Betragsklasse (2026-12-01 12:45)

Erste Besuche konzept / leads aus den Bank-Läufen v3, bis 40 Zustände je Klasse, 30 Ziehungen je Option. Wahrheit v3: konzept annehmen & ≥ 11k → 40 % W_Validate fehlt (Konformität: andere Option besser); vervollständigen & < 11k → 30 % A_Complete doppelt (Regel besser); leads: keine Conformance-Effekte.

## Gezogen (je Zustand gemittelt; abw = Abweichungen je Fall)
```
modell                punkt klasse  zustaende  abw_regel  abw_andere  abw_andere_minus_regel  anteil_andere_besser  validate_fehlt_regel  a_complete_doppelt_andere
 v3zsg annehmen_bei_konzept   < 5k         37      0.593       0.852                   0.259                 0.162                 0.223                      0.112
 v3zsg annehmen_bei_konzept   5–8k         40      0.774       1.147                   0.373                 0.075                 0.262                      0.301
 v3zsg annehmen_bei_konzept  8–11k         36      0.801       1.225                   0.424                 0.111                 0.252                      0.268
 v3zsg annehmen_bei_konzept 11–15k         36      0.950       0.894                  -0.057                 0.528                 0.389                      0.025
 v3zsg annehmen_bei_konzept 15–25k         40      1.016       0.816                  -0.200                 0.800                 0.408                      0.012
 v3zsg annehmen_bei_konzept  ≥ 25k         39      0.992       0.969                  -0.024                 0.564                 0.376                      0.015
v3zsi2 annehmen_bei_konzept   < 5k         37      0.618       1.000                   0.382                 0.027                 0.256                      0.127
v3zsi2 annehmen_bei_konzept   5–8k         40      0.797       1.222                   0.426                 0.025                 0.307                      0.278
v3zsi2 annehmen_bei_konzept  8–11k         36      0.845       1.179                   0.334                 0.083                 0.299                      0.188
v3zsi2 annehmen_bei_konzept 11–15k         36      0.849       1.141                   0.292                 0.167                 0.286                      0.129
v3zsi2 annehmen_bei_konzept 15–25k         40      0.832       0.968                   0.136                 0.275                 0.285                      0.046
v3zsi2 annehmen_bei_konzept  ≥ 25k         39      1.125       1.222                   0.097                 0.359                 0.274                      0.015
 v3zsg         handle_leads   < 5k         10      1.168       0.910                  -0.258                 1.000                 0.217                      0.092
 v3zsg         handle_leads   5–8k         40      1.275       1.026                  -0.249                 0.825                 0.233                      0.129
 v3zsg         handle_leads  8–11k         38      1.336       1.102                  -0.235                 0.842                 0.233                      0.136
 v3zsg         handle_leads 11–15k         39      0.920       0.989                   0.070                 0.410                 0.203                      0.007
 v3zsg         handle_leads 15–25k         39      0.885       1.022                   0.138                 0.385                 0.181                      0.004
 v3zsg         handle_leads  ≥ 25k         39      0.942       1.078                   0.136                 0.231                 0.200                      0.010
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

Laufzeit 296 s
