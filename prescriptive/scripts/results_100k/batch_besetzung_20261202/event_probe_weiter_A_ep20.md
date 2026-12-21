# Event-TF-Probe Nachfassen (2026-12-02)

Unter TF 1 an jeder Entscheidungs-Stelle der Nachfass-Phase: mittlere vorhergesagte Wahrscheinlichkeit des nächsten Events (mit Logit-Rauschen wie beim Ziehen, 8 MC-Durchläufe) vs. echte Häufigkeit an denselben Stellen. Zellen: extra / senden / Differenz.

## training (Fälle extra 1500, senden 1500)

### nach W_Call after offers|suspend (Stellen extra 3050, senden 2853)

| nächstes Event | echt | A (1e-4) ep20 |
|---|---|---|
| W_Call after offers|resume | 0.440 / 0.441 / -0.001 | 0.479 / 0.442 / +0.037 |
| W_Call after offers|ate_abort | 0.430 / 0.480 / -0.050 | 0.311 / 0.360 / -0.049 |
| O_Create Offer|complete | 0.103 / 0.064 / +0.038 | 0.066 / 0.062 / +0.003 |
| W_Call after offers|suspend | 0.019 / 0.014 / +0.005 | 0.019 / 0.016 / +0.003 |

### nach W_Call after offers|resume (Stellen extra 1488, senden 1327)

| nächstes Event | echt | A (1e-4) ep20 |
|---|---|---|
| W_Call after offers|suspend | 0.995 / 0.996 / -0.002 | 0.994 / 0.995 / -0.001 |

### nach A_Complete|complete (Stellen extra 1500, senden 1500)

| nächstes Event | echt | A (1e-4) ep20 |
|---|---|---|
| O_Create Offer|complete | 0.011 / 0.018 / -0.007 | 0.013 / 0.015 / -0.002 |
| O_Cancelled|complete | 0.054 / 0.005 / +0.049 | 0.027 / 0.006 / +0.022 |
| W_Call after offers|suspend | 0.917 / 0.966 / -0.049 | 0.949 / 0.969 / -0.021 |
| O_Sent (mail and online)|complete | 0.016 / 0.000 / +0.016 | 0.005 / 0.001 / +0.004 |

### nach O_Sent (mail and online)|complete (Stellen extra 485, senden 251)

| nächstes Event | echt | A (1e-4) ep20 |
|---|---|---|
| W_Call after offers|resume | 0.264 / 0.231 / +0.033 | 0.252 / 0.265 / -0.013 |
| W_Call after offers|ate_abort | 0.328 / 0.398 / -0.071 | 0.262 / 0.322 / -0.060 |
| O_Create Offer|complete | 0.076 / 0.088 / -0.011 | 0.068 / 0.075 / -0.007 |
| O_Cancelled|complete | 0.054 / 0.092 / -0.038 | 0.062 / 0.053 / +0.009 |
| W_Call after offers|suspend | 0.113 / 0.127 / -0.014 | 0.114 / 0.133 / -0.019 |
| O_Sent (mail and online)|complete | 0.138 / 0.020 / +0.118 | 0.136 / 0.024 / +0.113 |

## test (Fälle extra 413, senden 1200)

### nach W_Call after offers|suspend (Stellen extra 866, senden 2289)

| nächstes Event | echt | A (1e-4) ep20 |
|---|---|---|
| W_Call after offers|resume | 0.463 / 0.443 / +0.020 | 0.479 / 0.443 / +0.036 |
| W_Call after offers|ate_abort | 0.409 / 0.484 / -0.075 | 0.307 / 0.360 / -0.053 |
| O_Create Offer|complete | 0.092 / 0.058 / +0.034 | 0.065 / 0.062 / +0.002 |
| W_Call after offers|suspend | 0.027 / 0.012 / +0.015 | 0.024 / 0.015 / +0.009 |

### nach W_Call after offers|resume (Stellen extra 430, senden 1070)

| nächstes Event | echt | A (1e-4) ep20 |
|---|---|---|
| W_Call after offers|suspend | 0.984 / 0.998 / -0.014 | 0.992 / 0.994 / -0.001 |

### nach A_Complete|complete (Stellen extra 413, senden 1200)

| nächstes Event | echt | A (1e-4) ep20 |
|---|---|---|
| O_Create Offer|complete | 0.027 / 0.016 / +0.011 | 0.013 / 0.015 / -0.002 |
| O_Cancelled|complete | 0.039 / 0.004 / +0.035 | 0.029 / 0.005 / +0.024 |
| W_Call after offers|suspend | 0.915 / 0.972 / -0.056 | 0.947 / 0.971 / -0.024 |
| O_Sent (mail and online)|complete | 0.019 / 0.000 / +0.019 | 0.005 / 0.001 / +0.005 |

### nach O_Sent (mail and online)|complete (Stellen extra 132, senden 183)

| nächstes Event | echt | A (1e-4) ep20 |
|---|---|---|
| W_Call after offers|resume | 0.167 / 0.257 / -0.090 | 0.218 / 0.269 / -0.052 |
| W_Call after offers|ate_abort | 0.356 / 0.404 / -0.048 | 0.241 / 0.300 / -0.059 |
| O_Create Offer|complete | 0.083 / 0.077 / +0.007 | 0.066 / 0.074 / -0.008 |
| O_Cancelled|complete | 0.068 / 0.071 / -0.003 | 0.060 / 0.055 / +0.005 |
| W_Call after offers|suspend | 0.159 / 0.098 / +0.061 | 0.163 / 0.123 / +0.040 |
| O_Sent (mail and online)|complete | 0.144 / 0.022 / +0.122 | 0.143 / 0.025 / +0.117 |

