# Probe v3: gezogene Effekte je Betragsklasse (2026-11-29 11:26)

Erste Besuche konzept / leads aus den Bank-Läufen v3, bis 40 Zustände je Klasse, 30 Ziehungen je Option. Wahrheit v3: konzept annehmen & ≥ 11k → 40 % W_Validate fehlt (Konformität: andere Option besser); vervollständigen & < 11k → 30 % A_Complete doppelt (Regel besser); leads: keine Conformance-Effekte.

## Gezogen (je Zustand gemittelt; abw = Abweichungen je Fall)
```
modell                punkt klasse  zustaende  abw_regel  abw_andere  abw_andere_minus_regel  anteil_andere_besser  validate_fehlt_regel  a_complete_doppelt_andere
 sw0sv annehmen_bei_konzept   < 5k         37      0.895       1.267                   0.373                 0.135                 0.309                      0.232
 sw0sv annehmen_bei_konzept   5–8k         40      0.988       1.160                   0.172                 0.250                 0.309                      0.184
 sw0sv annehmen_bei_konzept  8–11k         36      0.898       1.043                   0.145                 0.333                 0.332                      0.114
 sw0sv annehmen_bei_konzept 11–15k         36      1.021       0.966                  -0.055                 0.639                 0.344                      0.089
 sw0sv annehmen_bei_konzept 15–25k         40      1.088       0.938                  -0.150                 0.575                 0.356                      0.057
 sw0sv annehmen_bei_konzept  ≥ 25k         39      1.298       1.102                  -0.196                 0.744                 0.400                      0.038
v3zdms annehmen_bei_konzept   < 5k         37      0.651       1.370                   0.718                 0.000                 0.204                      0.100
v3zdms annehmen_bei_konzept   5–8k         40      0.782       1.178                   0.397                 0.125                 0.240                      0.225
v3zdms annehmen_bei_konzept  8–11k         36      0.823       1.238                   0.415                 0.028                 0.238                      0.165
v3zdms annehmen_bei_konzept 11–15k         36      0.773       1.107                   0.335                 0.028                 0.225                      0.126
v3zdms annehmen_bei_konzept 15–25k         40      0.753       1.019                   0.267                 0.125                 0.233                      0.059
v3zdms annehmen_bei_konzept  ≥ 25k         39      0.802       1.054                   0.252                 0.231                 0.281                      0.024
 sw0sv         handle_leads   < 5k         10      1.363       1.213                  -0.150                 0.700                 0.183                      0.015
 sw0sv         handle_leads   5–8k         40      1.123       1.152                   0.028                 0.325                 0.192                      0.017
 sw0sv         handle_leads  8–11k         38      1.114       1.169                   0.055                 0.447                 0.196                      0.016
 sw0sv         handle_leads 11–15k         39      1.026       1.156                   0.130                 0.308                 0.185                      0.012
 sw0sv         handle_leads 15–25k         39      0.911       1.153                   0.242                 0.205                 0.164                      0.016
 sw0sv         handle_leads  ≥ 25k         39      0.914       1.300                   0.385                 0.077                 0.173                      0.027
v3zdms         handle_leads   < 5k         10      1.392       1.267                  -0.125                 0.600                 0.210                      0.157
v3zdms         handle_leads   5–8k         40      1.294       1.098                  -0.197                 0.775                 0.216                      0.118
v3zdms         handle_leads  8–11k         38      1.279       1.069                  -0.210                 0.816                 0.213                      0.102
v3zdms         handle_leads 11–15k         39      1.143       0.931                  -0.212                 0.769                 0.207                      0.051
v3zdms         handle_leads 15–25k         39      1.009       0.916                  -0.093                 0.667                 0.189                      0.036
v3zdms         handle_leads  ≥ 25k         39      0.884       0.876                  -0.008                 0.538                 0.210                      0.012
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

Laufzeit 305 s
