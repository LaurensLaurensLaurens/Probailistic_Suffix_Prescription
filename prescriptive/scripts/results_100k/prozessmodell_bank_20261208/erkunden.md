# Erkundung für ein Bank-Soll-Modell

## angebot_nachlegen

Bank: 3001 echte Wahlen (2323 erste Besuche), Regeloption 0.925; RCT erste Besuche 25803

Kontext (letzte 4 Events vor dem Entscheidungs-Event), Bank, häufigste:

- W_Complete app|sus W_Complete app|res A_Accepted|com O_Create Offer|com: n 523.0, Regeloption 0.91
- W_Complete app|sta A_Concept|com A_Accepted|com O_Create Offer|com: n 420.0, Regeloption 0.93
- W_Complete app|res W_Complete app|sus A_Accepted|com O_Create Offer|com: n 394.0, Regeloption 0.92
- A_Concept|com W_Complete app|sta A_Accepted|com O_Create Offer|com: n 348.0, Regeloption 0.89
- W_Complete app|sta W_Complete app|sus A_Accepted|com O_Create Offer|com: n 298.0, Regeloption 0.91
- W_Call after o|sus W_Call after o|res W_Call after o|sus O_Create Offer|com: n 257.0, Regeloption 0.98

Vorgeschichte (Bank, Mittel je Option: Regeloption / andere):

- pre_vervollst_start: 0.98 / 0.98
- pre_angebote: 1.32 / 1.21
- pre_unvollst: 0.03 / 0.01
- pre_leads_start: 0.13 / 0.13
- pre_submitted: 0.63 / 0.74
- pre_nachfassen: 0.18 / 0.05
- pre_len: 12.82 / 11.48

RCT-Wirkung der Option auf Folgemerkmale (Regeloption − andere, ± SE; Mittel Bank-Arm):

- angebote: Regel 0.286, andere 0.543, Δ -0.256 ± 0.010; Bank 0.286
- varianten_vor_versand: Regel 0.007, andere 0.139, Δ -0.132 ± 0.004; Bank 0.016
- unvollst: Regel 0.750, andere 0.719, Δ +0.031 ± 0.013; Bank 0.721
- pruefungen: Regel 1.403, andere 1.323, Δ +0.080 ± 0.016; Bank 1.362
- o_storno: Regel 0.579, andere 1.787, Δ -1.208 ± 0.012; Bank 0.931
- o_returned: Regel 0.753, andere 0.701, Δ +0.052 ± 0.007; Bank 0.715
- nachfassen: Regel 0.993, andere 1.002, Δ -0.008 ± 0.001; Bank 0.837
- a_cancelled: Regel 0.297, andere 0.342, Δ -0.046 ± 0.006; Bank 0.322
- a_denied: Regel 0.099, andere 0.087, Δ +0.012 ± 0.004; Bank 0.081
- o_accepted: Regel 0.601, andere 0.566, Δ +0.036 ± 0.006; Bank 0.594
- betrug: Regel 0.005, andere 0.006, Δ -0.000 ± 0.001; Bank 0.005
- vervollst_start: Regel 0.000, andere 0.002, Δ -0.002 ± 0.000; Bank 0.000
- vervollst_resume: Regel 0.000, andere 0.010, Δ -0.010 ± 0.001; Bank 0.000
- akzeptiert_spaeter: Regel 0.000, andere 0.004, Δ -0.004 ± 0.001; Bank 0.000

## annehmen_bei_konzept

Bank: 1200 echte Wahlen (1200 erste Besuche), Regeloption 0.055; RCT erste Besuche 9018

Kontext (letzte 4 Events vor dem Entscheidungs-Event), Bank, häufigste:

- A_Submitted|com W_Handle leads|sch W_Handle leads|wit W_Complete app|sch: n 1158.0, Regeloption 0.05
- A_Create Appli|com: n 16.0, Regeloption 0.06
- W_Handle leads|sch W_Handle leads|sta W_Handle leads|com W_Complete app|sch: n 14.0, Regeloption 0.14
- W_Handle leads|sta W_Handle leads|sus W_Handle leads|ate W_Complete app|sch: n 5.0, Regeloption 0.20
- A_Create Appli|com W_Complete app|sch: n 4.0, Regeloption 0.50
- W_Handle leads|sta W_Handle leads|sta W_Handle leads|com W_Complete app|sch: n 2.0, Regeloption 0.00

Vorgeschichte (Bank, Mittel je Option: Regeloption / andere):

- pre_vervollst_start: 0.00 / 0.00
- pre_angebote: 0.00 / 0.00
- pre_unvollst: 0.00 / 0.00
- pre_leads_start: 0.06 / 0.02
- pre_submitted: 0.95 / 0.99
- pre_nachfassen: 0.00 / 0.00
- pre_len: 4.97 / 4.97

RCT-Wirkung der Option auf Folgemerkmale (Regeloption − andere, ± SE; Mittel Bank-Arm):

- angebote: Regel 1.875, andere 1.924, Δ -0.049 ± 0.021; Bank 1.403
- varianten_vor_versand: Regel 0.550, andere 0.574, Δ -0.024 ± 0.013; Bank 0.127
- unvollst: Regel 0.785, andere 0.713, Δ +0.072 ± 0.022; Bank 0.698
- pruefungen: Regel 1.441, andere 1.287, Δ +0.154 ± 0.027; Bank 1.309
- o_storno: Regel 1.106, andere 1.237, Δ -0.131 ± 0.023; Bank 0.722
- o_returned: Regel 0.757, andere 0.686, Δ +0.070 ± 0.011; Bank 0.712
- nachfassen: Regel 1.001, andere 0.998, Δ +0.003 ± 0.002; Bank 0.997
- a_cancelled: Regel 0.287, andere 0.366, Δ -0.079 ± 0.010; Bank 0.343
- a_denied: Regel 0.103, andere 0.086, Δ +0.017 ± 0.006; Bank 0.091
- o_accepted: Regel 0.606, andere 0.543, Δ +0.062 ± 0.010; Bank 0.563
- betrug: Regel 0.006, andere 0.005, Δ +0.001 ± 0.002; Bank 0.004
- vervollst_start: Regel 0.057, andere 0.008, Δ +0.049 ± 0.004; Bank 0.018
- vervollst_resume: Regel 0.021, andere 0.534, Δ -0.513 ± 0.014; Bank 0.736
- akzeptiert_spaeter: Regel 0.022, andere 1.015, Δ -0.994 ± 0.003; Bank 0.943

## annehmen_nach_vervollstaendigung

Bank: 2723 echte Wahlen (1396 erste Besuche), Regeloption 0.286; RCT erste Besuche 14694

Kontext (letzte 4 Events vor dem Entscheidungs-Event), Bank, häufigste:

- W_Handle leads|wit W_Complete app|sch A_Concept|com W_Complete app|sta: n 736.0, Regeloption 0.39
- W_Complete app|sus W_Complete app|res W_Complete app|sus W_Complete app|res: n 587.0, Regeloption 0.29
- A_Concept|com W_Complete app|sta W_Complete app|sus W_Complete app|res: n 312.0, Regeloption 0.36
- W_Handle leads|com W_Complete app|sch W_Complete app|sta A_Concept|com: n 276.0, Regeloption 0.02
- W_Complete app|sta A_Concept|com W_Complete app|sus W_Complete app|res: n 226.0, Regeloption 0.34
- A_Create Appli|com A_Concept|com W_Complete app|sch W_Complete app|sta: n 222.0, Regeloption 0.07

Vorgeschichte (Bank, Mittel je Option: Regeloption / andere):

- pre_vervollst_start: 1.01 / 1.00
- pre_angebote: 0.00 / 0.01
- pre_unvollst: 0.00 / 0.00
- pre_leads_start: 0.19 / 0.30
- pre_submitted: 0.79 / 0.72
- pre_nachfassen: 0.00 / 0.00
- pre_len: 8.58 / 8.72

RCT-Wirkung der Option auf Folgemerkmale (Regeloption − andere, ± SE; Mittel Bank-Arm):

- angebote: Regel 1.880, andere 1.881, Δ -0.001 ± 0.016; Bank 1.353
- varianten_vor_versand: Regel 0.553, andere 0.556, Δ -0.002 ± 0.011; Bank 0.101
- unvollst: Regel 0.729, andere 0.705, Δ +0.024 ± 0.017; Bank 0.704
- pruefungen: Regel 1.366, andere 1.313, Δ +0.053 ± 0.021; Bank 1.364
- o_storno: Regel 1.155, andere 1.181, Δ -0.026 ± 0.018; Bank 0.666
- o_returned: Regel 0.730, andere 0.701, Δ +0.029 ± 0.009; Bank 0.737
- nachfassen: Regel 1.000, andere 0.999, Δ +0.001 ± 0.002; Bank 0.999
- a_cancelled: Regel 0.319, andere 0.350, Δ -0.031 ± 0.008; Bank 0.317
- a_denied: Regel 0.090, andere 0.096, Δ -0.006 ± 0.005; Bank 0.083
- o_accepted: Regel 0.587, andere 0.550, Δ +0.037 ± 0.008; Bank 0.599
- betrug: Regel 0.005, andere 0.006, Δ -0.001 ± 0.001; Bank 0.004
- vervollst_start: Regel 0.003, andere 0.010, Δ -0.007 ± 0.001; Bank 0.018
- vervollst_resume: Regel 0.053, andere 0.551, Δ -0.498 ± 0.011; Bank 0.703
- akzeptiert_spaeter: Regel 0.013, andere 0.991, Δ -0.978 ± 0.003; Bank 0.660

## handle_leads

Bank: 1459 echte Wahlen (1459 erste Besuche), Regeloption 0.794; RCT erste Besuche 16902

Kontext (letzte 4 Events vor dem Entscheidungs-Event), Bank, häufigste:

- A_Create Appli|com A_Submitted|com: n 1459.0, Regeloption 0.79

Vorgeschichte (Bank, Mittel je Option: Regeloption / andere):

- pre_vervollst_start: 0.00 / 0.00
- pre_angebote: 0.00 / 0.00
- pre_unvollst: 0.00 / 0.00
- pre_leads_start: 0.00 / 0.00
- pre_submitted: 1.00 / 1.00
- pre_nachfassen: 0.00 / 0.00
- pre_len: 2.00 / 2.00

RCT-Wirkung der Option auf Folgemerkmale (Regeloption − andere, ± SE; Mittel Bank-Arm):

- angebote: Regel 1.903, andere 1.915, Δ -0.012 ± 0.015; Bank 1.413
- varianten_vor_versand: Regel 0.562, andere 0.558, Δ +0.004 ± 0.010; Bank 0.126
- unvollst: Regel 0.754, andere 0.750, Δ +0.004 ± 0.016; Bank 0.697
- pruefungen: Regel 1.365, andere 1.346, Δ +0.018 ± 0.020; Bank 1.307
- o_storno: Regel 1.176, andere 1.199, Δ -0.023 ± 0.017; Bank 0.741
- o_returned: Regel 0.719, andere 0.698, Δ +0.022 ± 0.008; Bank 0.702
- nachfassen: Regel 1.000, andere 1.000, Δ -0.000 ± 0.001; Bank 0.998
- a_cancelled: Regel 0.329, andere 0.356, Δ -0.026 ± 0.007; Bank 0.350
- a_denied: Regel 0.094, andere 0.107, Δ -0.013 ± 0.005; Bank 0.094
- o_accepted: Regel 0.572, andere 0.533, Δ +0.039 ± 0.008; Bank 0.554
- betrug: Regel 0.005, andere 0.006, Δ -0.001 ± 0.001; Bank 0.005
- vervollst_start: Regel 0.528, andere 0.984, Δ -0.456 ± 0.006; Bank 0.972
- vervollst_resume: Regel 0.276, andere 0.798, Δ -0.522 ± 0.014; Bank 0.968
- akzeptiert_spaeter: Regel 1.014, andere 1.019, Δ -0.005 ± 0.002; Bank 0.999

