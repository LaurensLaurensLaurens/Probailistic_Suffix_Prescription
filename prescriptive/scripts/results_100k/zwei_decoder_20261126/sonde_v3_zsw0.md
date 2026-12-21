# Probe v3: gezogene Effekte je Betragsklasse (2026-11-29 12:22)

Erste Besuche konzept / leads aus den Bank-Läufen v3, bis 40 Zustände je Klasse, 30 Ziehungen je Option. Wahrheit v3: konzept annehmen & ≥ 11k → 40 % W_Validate fehlt (Konformität: andere Option besser); vervollständigen & < 11k → 30 % A_Complete doppelt (Regel besser); leads: keine Conformance-Effekte.

## Gezogen (je Zustand gemittelt; abw = Abweichungen je Fall)
```
modell                punkt klasse  zustaende  abw_regel  abw_andere  abw_andere_minus_regel  anteil_andere_besser  validate_fehlt_regel  a_complete_doppelt_andere
v3zsw0 annehmen_bei_konzept   < 5k         37      0.717       1.150                   0.433                 0.000                 0.233                      0.076
v3zsw0 annehmen_bei_konzept   5–8k         40      0.786       1.082                   0.296                 0.125                 0.295                      0.151
v3zsw0 annehmen_bei_konzept  8–11k         36      0.755       1.015                   0.260                 0.111                 0.282                      0.095
v3zsw0 annehmen_bei_konzept 11–15k         36      0.778       1.012                   0.234                 0.167                 0.304                      0.058
v3zsw0 annehmen_bei_konzept 15–25k         40      0.795       0.992                   0.198                 0.250                 0.298                      0.021
v3zsw0 annehmen_bei_konzept  ≥ 25k         39      0.850       0.980                   0.131                 0.282                 0.283                      0.009
v3zsw0         handle_leads   < 5k         10      1.328       1.057                  -0.272                 0.900                 0.255                      0.128
v3zsw0         handle_leads   5–8k         40      1.207       0.976                  -0.231                 0.750                 0.220                      0.075
v3zsw0         handle_leads  8–11k         38      1.090       0.879                  -0.211                 0.763                 0.250                      0.043
v3zsw0         handle_leads 11–15k         39      1.001       1.010                   0.009                 0.410                 0.232                      0.024
v3zsw0         handle_leads 15–25k         39      0.880       0.865                  -0.015                 0.487                 0.236                      0.014
v3zsw0         handle_leads  ≥ 25k         39      0.906       0.957                   0.052                 0.410                 0.233                      0.005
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

Laufzeit 397 s
