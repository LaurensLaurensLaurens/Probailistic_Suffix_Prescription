# Bank-Soll-Modell: Varianten im Vergleich

| Variante | Regeln | echter Log konform % | echter Log D | Bank konform % | Bank D | Regel konform % | cv2 konform % | Obergrenze feste beste Policy ΔD | ΔD se |
|---|---|---|---|---|---|---|---|---|---|
| V0 | bisher (angepasst) | 82.37 | 0.463 | 78.625 | 0.505 | 71.625 | 72.833 | -0.046 | 0.008 |
| V1 | R1 erst senden | 74.75 | 0.598 | 73.083 | 0.61 | 71.625 | 68.542 | -0.149 | 0.009 |
| V2 | C2 Fast Track nur ohne Nachforderung | 79.993 | 0.495 | 77.625 | 0.521 | 52.625 | 58.083 | -0.121 | 0.013 |
| V3 | R1 + C2 | 72.567 | 0.63 | 72.208 | 0.626 | 52.625 | 54.5 | -0.227 | 0.015 |
| V4 | R1 + R2 (Vervollständigung immer vor Annahme) | 70.224 | 0.659 | 71.292 | 0.637 | 28.333 | 35.917 | -0.354 | 0.015 |
| V5 | R1 + C2 + L (kein Lead-Anruf) | 64.274 | 0.745 | 63.583 | 0.751 | 52.625 | 46.542 | -0.254 | 0.009 |

## Arme je Variante (12 Seeds × 200, gepaart gegen Bank)

| Variante | Arm | D | konform | Δ D | Δ konform pp |
|---|---|---|---|---|---|
| V0 | Bank | 0.505 | 78.625 |  |  |
| V0 | feste Regel | 0.618 | 71.625 | +0.113 ± 0.036 | -7.0 ± 1.2 |
| V0 | olsv (einfach) | 0.623 | 72.0 | +0.119 ± 0.029 | -6.6 ± 1.2 |
| V0 | olsv + Causal Forest | 0.602 | 72.25 | +0.097 ± 0.038 | -6.4 ± 1.2 |
| V0 | tlsvk | 0.591 | 72.958 | +0.087 ± 0.030 | -5.7 ± 1.3 |
| V0 | cv_zztf1 | 0.701 | 67.833 | +0.196 ± 0.028 | -10.8 ± 1.0 |
| V0 | cv_olsv | 0.58 | 74.042 | +0.075 ± 0.032 | -4.6 ± 1.0 |
| V0 | cv2 (Revision 02) | 0.585 | 72.833 | +0.080 ± 0.024 | -5.8 ± 0.8 |
| V1 | Bank | 0.61 | 73.083 |  |  |
| V1 | feste Regel | 0.627 | 71.625 | +0.017 ± 0.040 | -1.5 ± 1.2 |
| V1 | olsv (einfach) | 0.638 | 71.833 | +0.029 ± 0.030 | -1.2 ± 1.1 |
| V1 | olsv + Causal Forest | 0.617 | 72.083 | +0.007 ± 0.042 | -1.0 ± 1.3 |
| V1 | tlsvk | 0.622 | 72.125 | +0.013 ± 0.033 | -1.0 ± 1.4 |
| V1 | cv_zztf1 | 1.289 | 32.875 | +0.679 ± 0.040 | -40.2 ± 1.4 |
| V1 | cv_olsv | 0.612 | 72.792 | +0.002 ± 0.037 | -0.3 ± 1.1 |
| V1 | cv2 (Revision 02) | 0.674 | 68.542 | +0.065 ± 0.032 | -4.5 ± 1.0 |
| V2 | Bank | 0.521 | 77.625 |  |  |
| V2 | feste Regel | 0.935 | 52.625 | +0.415 ± 0.035 | -25.0 ± 1.1 |
| V2 | olsv (einfach) | 0.938 | 52.625 | +0.417 ± 0.033 | -25.0 ± 1.3 |
| V2 | olsv + Causal Forest | 0.922 | 52.833 | +0.402 ± 0.038 | -24.8 ± 1.2 |
| V2 | tlsvk | 0.899 | 53.667 | +0.378 ± 0.030 | -24.0 ± 1.4 |
| V2 | cv_zztf1 | 0.968 | 51.792 | +0.447 ± 0.032 | -25.8 ± 1.4 |
| V2 | cv_olsv | 0.872 | 55.583 | +0.351 ± 0.031 | -22.0 ± 1.2 |
| V2 | cv2 (Revision 02) | 0.823 | 58.083 | +0.302 ± 0.019 | -19.5 ± 0.9 |
| V3 | Bank | 0.626 | 72.208 |  |  |
| V3 | feste Regel | 0.945 | 52.625 | +0.319 ± 0.039 | -19.6 ± 1.1 |
| V3 | olsv (einfach) | 0.952 | 52.458 | +0.327 ± 0.034 | -19.8 ± 1.2 |
| V3 | olsv + Causal Forest | 0.938 | 52.667 | +0.312 ± 0.041 | -19.5 ± 1.1 |
| V3 | tlsvk | 0.93 | 52.958 | +0.304 ± 0.033 | -19.2 ± 1.4 |
| V3 | cv_zztf1 | 1.556 | 25.75 | +0.930 ± 0.046 | -46.5 ± 1.4 |
| V3 | cv_olsv | 0.904 | 54.375 | +0.278 ± 0.036 | -17.8 ± 1.3 |
| V3 | cv2 (Revision 02) | 0.912 | 54.5 | +0.287 ± 0.026 | -17.7 ± 0.8 |
| V4 | Bank | 0.637 | 71.292 |  |  |
| V4 | feste Regel | 1.227 | 28.333 | +0.590 ± 0.040 | -43.0 ± 1.2 |
| V4 | olsv (einfach) | 1.235 | 28.333 | +0.598 ± 0.033 | -43.0 ± 1.2 |
| V4 | olsv + Causal Forest | 1.216 | 28.583 | +0.579 ± 0.044 | -42.7 ± 1.2 |
| V4 | tlsvk | 1.218 | 28.375 | +0.580 ± 0.033 | -42.9 ± 1.3 |
| V4 | cv_zztf1 | 1.831 | 16.292 | +1.194 ± 0.039 | -55.0 ± 1.0 |
| V4 | cv_olsv | 1.166 | 32.208 | +0.529 ± 0.036 | -39.1 ± 1.4 |
| V4 | cv2 (Revision 02) | 1.148 | 35.917 | +0.511 ± 0.028 | -35.4 ± 1.1 |
| V5 | Bank | 0.751 | 63.583 |  |  |
| V5 | feste Regel | 0.945 | 52.625 | +0.194 ± 0.037 | -11.0 ± 1.1 |
| V5 | olsv (einfach) | 0.953 | 52.417 | +0.202 ± 0.032 | -11.2 ± 1.1 |
| V5 | olsv + Causal Forest | 0.938 | 52.667 | +0.186 ± 0.039 | -10.9 ± 1.1 |
| V5 | tlsvk | 0.937 | 52.542 | +0.185 ± 0.031 | -11.0 ± 1.2 |
| V5 | cv_zztf1 | 1.603 | 24.042 | +0.851 ± 0.045 | -39.5 ± 1.3 |
| V5 | cv_olsv | 0.917 | 53.458 | +0.166 ± 0.035 | -10.1 ± 1.1 |
| V5 | cv2 (Revision 02) | 1.038 | 46.542 | +0.287 ± 0.026 | -17.0 ± 1.0 |

## Simulator-RCT je Punkt (Regeloption − andere; Zielgruppe = T-Learner gegen beste feste Option)

| Variante | Punkt | Effekt D | ATE_konform_pp | konformer | Zielgruppe | Bank_waehlt_Regel | Bank_Wahlen_je_Fall | Gewinn_feste_beste_D_je_Fall |
|---|---|---|---|---|---|---|---|---|
| V0 | angebot_nachlegen | -0.302 ± 0.016 | 15.574 | Regeloption | -0.036 ± 0.007 | 0.925 | 1.25 | 0.028 |
| V0 | annehmen_bei_konzept | +0.056 ± 0.028 | -2.235 | andere | -0.004 ± 0.019 | 0.055 | 0.5 | 0.002 |
| V0 | annehmen_nach_vervollstaendigung | +0.020 ± 0.022 | -1.479 | andere | -0.003 ± 0.017 | 0.286 | 1.135 | 0.007 |
| V0 | handle_leads | -0.081 ± 0.021 | 3.26 | Regeloption | -0.039 ± 0.015 | 0.794 | 0.608 | 0.01 |
| V1 | angebot_nachlegen | -1.418 ± 0.017 | 78.271 | Regeloption | -0.000 ± 0.000 | 0.925 | 1.25 | 0.132 |
| V1 | annehmen_bei_konzept | +0.031 ± 0.033 | -1.498 | andere | +0.003 ± 0.028 | 0.055 | 0.5 | 0.001 |
| V1 | annehmen_nach_vervollstaendigung | +0.021 ± 0.026 | -1.488 | andere | +0.018 ± 0.023 | 0.286 | 1.135 | 0.007 |
| V1 | handle_leads | -0.076 ± 0.024 | 1.121 | Regeloption | -0.067 ± 0.020 | 0.794 | 0.608 | 0.009 |
| V2 | angebot_nachlegen | -0.298 ± 0.017 | 14.147 | Regeloption | -0.053 ± 0.008 | 0.925 | 1.25 | 0.028 |
| V2 | annehmen_bei_konzept | +0.540 ± 0.030 | -32.32 | andere | -0.040 ± 0.010 | 0.055 | 0.5 | 0.015 |
| V2 | annehmen_nach_vervollstaendigung | +0.019 ± 0.022 | -1.465 | andere | +0.001 ± 0.017 | 0.286 | 1.135 | 0.006 |
| V2 | handle_leads | +0.149 ± 0.022 | -11.474 | andere | -0.079 ± 0.015 | 0.794 | 0.608 | 0.072 |
| V3 | angebot_nachlegen | -1.413 ± 0.018 | 72.441 | Regeloption | -0.000 ± 0.000 | 0.925 | 1.25 | 0.132 |
| V3 | annehmen_bei_konzept | +0.515 ± 0.034 | -18.561 | andere | -0.091 ± 0.018 | 0.055 | 0.5 | 0.014 |
| V3 | annehmen_nach_vervollstaendigung | +0.020 ± 0.026 | -1.475 | andere | -0.010 ± 0.022 | 0.286 | 1.135 | 0.006 |
| V3 | handle_leads | +0.154 ± 0.025 | -7.186 | andere | -0.049 ± 0.020 | 0.794 | 0.608 | 0.074 |
| V4 | angebot_nachlegen | -1.416 ± 0.018 | 64.956 | Regeloption | -0.000 ± 0.000 | 0.925 | 1.25 | 0.132 |
| V4 | annehmen_bei_konzept | +1.011 ± 0.032 | -40.25 | andere | -0.018 ± 0.006 | 0.055 | 0.5 | 0.028 |
| V4 | annehmen_nach_vervollstaendigung | +0.017 ± 0.026 | -1.461 | andere | -0.004 ± 0.023 | 0.286 | 1.135 | 0.005 |
| V4 | handle_leads | +0.391 ± 0.025 | -17.778 | andere | -0.093 ± 0.015 | 0.794 | 0.608 | 0.188 |
| V5 | angebot_nachlegen | -1.408 ± 0.019 | 47.535 | Regeloption | -0.000 ± 0.000 | 0.925 | 1.25 | 0.131 |
| V5 | annehmen_bei_konzept | +0.513 ± 0.035 | -17.682 | andere | -0.066 ± 0.018 | 0.055 | 0.5 | 0.014 |
| V5 | annehmen_nach_vervollstaendigung | +0.008 ± 0.027 | -1.06 | andere | -0.023 ± 0.028 | 0.286 | 1.135 | 0.003 |
| V5 | handle_leads | -0.846 ± 0.025 | 31.62 | Regeloption | -0.015 ± 0.007 | 0.794 | 0.608 | 0.106 |
