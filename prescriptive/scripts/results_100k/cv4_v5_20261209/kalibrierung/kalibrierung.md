# Revision 04 in v5 · Kalibrierung τ (11 Optionsnetze, BPIC17_ToBe_angepasst)

250 Entscheidungen, 550 Optionen

## τ_T (±10 % von μ_T)

τ_T = 0.22108470190012744; Kalibrierung akzeptiert 100.0%, mittlere Abdeckung 0.9972727272727273; Validierung akzeptiert 99.5%, mittlere Abdeckung 0.9976255707762558

| Punkt | mittl. C | min C | Anteil C < 0,75 | mittl. S |
|---|---|---|---|---|
| annehmen_bei_konzept | 0.999 | 0.960 | 0.00 | 0.031 |
| annehmen_nach_vervollstaendigung | 0.997 | 0.880 | 0.00 | 0.033 |
| channel+angebot_nachlegen | 0.994 | 0.700 | 0.01 | 0.042 |
| handle_leads | 1.000 | 0.980 | 0.00 | 0.023 |
| neues_angebot_beim_nachfassen | 0.999 | 0.960 | 0.00 | 0.046 |

## τ_D (±0,25)

τ_D = 0.6101441322089115; Kalibrierung akzeptiert 100.0%, mittlere Abdeckung 0.9963030303030304; Validierung akzeptiert 100.0%, mittlere Abdeckung 0.9975454545454546

| Punkt | mittl. C | min C | Anteil C < 0,75 | mittl. S |
|---|---|---|---|---|
| annehmen_bei_konzept | 0.999 | 0.980 | 0.00 | 0.096 |
| annehmen_nach_vervollstaendigung | 0.991 | 0.700 | 0.01 | 0.104 |
| channel+angebot_nachlegen | 0.996 | 0.900 | 0.00 | 0.112 |
| handle_leads | 1.000 | 0.980 | 0.00 | 0.139 |
| neues_angebot_beim_nachfassen | 0.999 | 0.960 | 0.00 | 0.118 |

## PSP gegen Historie (gewählte Option, Referenzziehungen)

| Punkt | n | μ_D − D_hist | mittl. D_hist | μ_T − T_hist (d) |
|---|---|---|---|---|
| annehmen_bei_konzept | 50 | +0.51 ± 0.23 | 1.44 | +0.24 |
| annehmen_nach_vervollstaendigung | 50 | +0.45 ± 0.32 | 1.42 | +1.66 |
| channel+angebot_nachlegen | 50 | -0.40 ± 0.30 | 2.22 | +3.66 |
| handle_leads | 50 | +0.01 ± 0.29 | 1.86 | +1.23 |
| neues_angebot_beim_nachfassen | 50 | +0.63 ± 0.13 | 1.10 | +2.52 |

## Mittel je Punkt und Option (produktive Ziehungen)

| Punkt | Option | μ_T (d) | μ_D |
|---|---|---|---|
| annehmen_bei_konzept | A_Accepted | 25.90 | 1.91 |
| annehmen_bei_konzept | W_Complete application|start | 25.27 | 1.98 |
| annehmen_nach_vervollstaendigung | A_Accepted | 22.77 | 1.85 |
| annehmen_nach_vervollstaendigung | W_Complete application|resume | 25.33 | 1.87 |
| channel+angebot_nachlegen | O_Create Offer | 22.84 | 2.07 |
| channel+angebot_nachlegen | O_Sent (mail and online) | 22.68 | 1.62 |
| channel+angebot_nachlegen | O_Sent (online only) | 20.35 | 1.82 |
| handle_leads | W_Handle leads|start | 25.39 | 1.83 |
| handle_leads | W_Handle leads|withdraw | 25.48 | 1.99 |
| neues_angebot_beim_nachfassen | O_Create Offer | 22.92 | 1.99 |
| neues_angebot_beim_nachfassen | W_Call after offers|resume | 23.37 | 1.66 |
