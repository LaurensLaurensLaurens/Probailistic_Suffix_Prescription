# Revision 03 · Kalibrierung (Bank-Soll-Modell)

1200 Entscheidungen, davon 200 mit Referenzziehungen (τ). T gleich Revision 02: 400 Optionen verglichen, größte Abweichung 0.0 d.

## τ_T (±10 % von μ_T)

τ_T = 0.140547298528601; Kalibrierung akzeptiert 100.0%, mittlere Abdeckung 0.9989166666666667; Validierung akzeptiert 99.4%, mittlere Abdeckung 0.999119496855346

## τ_D (±0,25)

τ_D = 0.4321616934047808; Kalibrierung akzeptiert 100.0%, mittlere Abdeckung 0.9965833333333334; Validierung akzeptiert 100.0%, mittlere Abdeckung 0.9960000000000001

## Schwelle der kritischen Entscheidungen q_crit (Perzentil von R = max sicher μ_D)

| Punkt | n (≥ 2 sicher) | q P50 (Anteil > q) | q P70 (Anteil > q) | q P80 (Anteil > q) | q P90 (Anteil > q) | q P95 (Anteil > q) |
|---|---|---|---|---|---|---|
| angebot_nachlegen | 296 | 2.223 (49.3%) | 2.310 (29.7%) | 2.370 (19.3%) | 2.493 (9.8%) | 2.663 (4.7%) |
| annehmen_bei_konzept | 293 | 1.623 (49.8%) | 1.707 (29.4%) | 1.750 (19.1%) | 1.823 (9.9%) | 1.870 (4.8%) |
| annehmen_nach_vervollstaendigung | 298 | 0.980 (49.7%) | 1.077 (29.9%) | 1.160 (19.5%) | 1.320 (9.7%) | 1.883 (4.7%) |
| handle_leads | 294 | 1.077 (50.0%) | 1.147 (29.9%) | 1.197 (19.4%) | 1.270 (9.9%) | 1.300 (4.1%) |

## Optionen je Punkt (Mittel über die Entscheidungen, produktive Ziehungen)

| Punkt | μ_D je Option | μ_T je Option (d) | Wahl D ≠ Wahl T | davon unter den kritischen (P90) | mittl. D_hist |
|---|---|---|---|---|---|
| angebot_nachlegen | O_Sent (mail and online): 0.81, O_Create Offer: 2.29 | O_Sent (mail and online): 19.7, O_Create Offer: 21.5 | 0.016891891891891893 | 0.0 | 0.54 |
| annehmen_bei_konzept | W_Complete application|start: 0.97, A_Accepted: 1.63 | W_Complete application|start: 22.7, A_Accepted: 20.7 | 0.9761092150170648 | 0.8275862068965517 | 0.63 |
| annehmen_nach_vervollstaendigung | A_Accepted: 0.98, W_Complete application|resume: 1.04 | A_Accepted: 20.4, W_Complete application|resume: 23.4 | 0.3053691275167785 | 0.6896551724137931 | 0.58 |
| handle_leads | W_Handle leads|withdraw: 1.04, W_Handle leads|start: 1.07 | W_Handle leads|withdraw: 21.8, W_Handle leads|start: 23.8 | 0.4387755102040816 | 0.41379310344827586 | 0.73 |

## PSP gegen Historie (gewählte Option, Referenzziehungen, neues Modell)

| Punkt | n | μ_D − D_hist | mittl. D_hist | μ_T − T_hist (d) |
|---|---|---|---|---|
| angebot_nachlegen | 50 | +0.73 ± 0.11 | 0.42 | -2.27 |
| annehmen_bei_konzept | 50 | +0.42 ± 0.20 | 0.70 | -1.53 |
| annehmen_nach_vervollstaendigung | 50 | +0.51 ± 0.22 | 0.56 | +2.13 |
| handle_leads | 50 | +0.39 ± 0.16 | 0.62 | -0.09 |
