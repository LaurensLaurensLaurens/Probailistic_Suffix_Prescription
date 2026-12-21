# Event-TF-Probe Nachfassen (2026-12-02)

Unter TF 1 an jeder Entscheidungs-Stelle der Nachfass-Phase: mittlere vorhergesagte Wahrscheinlichkeit des nächsten Events (mit Logit-Rauschen wie beim Ziehen, 8 MC-Durchläufe) vs. echte Häufigkeit an denselben Stellen. Zellen: extra / senden / Differenz.

## training (Fälle extra 1500, senden 1500)

### nach W_Call after offers|suspend (Stellen extra 3050, senden 2853)

| nächstes Event | echt | ZZ-TF1 ep24 |
|---|---|---|
| W_Call after offers|resume | 0.440 / 0.441 / -0.001 | 0.467 / 0.433 / +0.034 |
| W_Call after offers|ate_abort | 0.430 / 0.480 / -0.050 | 0.314 / 0.365 / -0.052 |
| O_Create Offer|complete | 0.103 / 0.064 / +0.038 | 0.066 / 0.060 / +0.006 |
| W_Call after offers|suspend | 0.019 / 0.014 / +0.005 | 0.021 / 0.018 / +0.003 |

### nach W_Call after offers|resume (Stellen extra 1488, senden 1327)

| nächstes Event | echt | ZZ-TF1 ep24 |
|---|---|---|
| W_Call after offers|suspend | 0.995 / 0.996 / -0.002 | 0.993 / 0.995 / -0.002 |

### nach A_Complete|complete (Stellen extra 1500, senden 1500)

| nächstes Event | echt | ZZ-TF1 ep24 |
|---|---|---|
| O_Create Offer|complete | 0.011 / 0.018 / -0.007 | 0.013 / 0.015 / -0.002 |
| O_Cancelled|complete | 0.054 / 0.005 / +0.049 | 0.031 / 0.005 / +0.025 |
| W_Call after offers|suspend | 0.917 / 0.966 / -0.049 | 0.944 / 0.963 / -0.020 |
| O_Sent (mail and online)|complete | 0.016 / 0.000 / +0.016 | 0.006 / 0.001 / +0.005 |

### nach O_Sent (mail and online)|complete (Stellen extra 485, senden 251)

| nächstes Event | echt | ZZ-TF1 ep24 |
|---|---|---|
| W_Call after offers|resume | 0.264 / 0.231 / +0.033 | 0.250 / 0.257 / -0.007 |
| W_Call after offers|ate_abort | 0.328 / 0.398 / -0.071 | 0.257 / 0.311 / -0.054 |
| O_Create Offer|complete | 0.076 / 0.088 / -0.011 | 0.072 / 0.077 / -0.005 |
| O_Cancelled|complete | 0.054 / 0.092 / -0.038 | 0.068 / 0.063 / +0.005 |
| W_Call after offers|suspend | 0.113 / 0.127 / -0.014 | 0.122 / 0.133 / -0.011 |
| O_Sent (mail and online)|complete | 0.138 / 0.020 / +0.118 | 0.116 / 0.019 / +0.097 |

## test (Fälle extra 413, senden 1200)

### nach W_Call after offers|suspend (Stellen extra 866, senden 2289)

| nächstes Event | echt | ZZ-TF1 ep24 |
|---|---|---|
| W_Call after offers|resume | 0.463 / 0.443 / +0.020 | 0.467 / 0.435 / +0.032 |
| W_Call after offers|ate_abort | 0.409 / 0.484 / -0.075 | 0.309 / 0.364 / -0.055 |
| O_Create Offer|complete | 0.092 / 0.058 / +0.034 | 0.065 / 0.059 / +0.006 |
| W_Call after offers|suspend | 0.027 / 0.012 / +0.015 | 0.026 / 0.016 / +0.010 |

### nach W_Call after offers|resume (Stellen extra 430, senden 1070)

| nächstes Event | echt | ZZ-TF1 ep24 |
|---|---|---|
| W_Call after offers|suspend | 0.984 / 0.998 / -0.014 | 0.992 / 0.994 / -0.002 |

### nach A_Complete|complete (Stellen extra 413, senden 1200)

| nächstes Event | echt | ZZ-TF1 ep24 |
|---|---|---|
| O_Create Offer|complete | 0.027 / 0.016 / +0.011 | 0.013 / 0.015 / -0.002 |
| O_Cancelled|complete | 0.039 / 0.004 / +0.035 | 0.032 / 0.005 / +0.027 |
| W_Call after offers|suspend | 0.915 / 0.972 / -0.056 | 0.942 / 0.966 / -0.025 |
| O_Sent (mail and online)|complete | 0.019 / 0.000 / +0.019 | 0.006 / 0.001 / +0.005 |

### nach O_Sent (mail and online)|complete (Stellen extra 132, senden 183)

| nächstes Event | echt | ZZ-TF1 ep24 |
|---|---|---|
| W_Call after offers|resume | 0.167 / 0.257 / -0.090 | 0.215 / 0.263 / -0.047 |
| W_Call after offers|ate_abort | 0.356 / 0.404 / -0.048 | 0.236 / 0.286 / -0.050 |
| O_Create Offer|complete | 0.083 / 0.077 / +0.007 | 0.070 / 0.075 / -0.005 |
| O_Cancelled|complete | 0.068 / 0.071 / -0.003 | 0.064 / 0.065 / -0.001 |
| W_Call after offers|suspend | 0.159 / 0.098 / +0.061 | 0.176 / 0.126 / +0.050 |
| O_Sent (mail and online)|complete | 0.144 / 0.022 / +0.122 | 0.115 / 0.020 / +0.095 |

