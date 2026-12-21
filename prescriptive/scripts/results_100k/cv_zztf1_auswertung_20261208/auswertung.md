# CV/ERM-Policy mit ZZ-TF1 ep25 gegen Aufbau F (12 Seeds × 200 Fälle)

Bank reproduziert (max. Abweichung je Seed): 0.00e+00 Tage

| Arm | DLZ (d) | Gewinn gg. Bank | Angebote/Fall | Abweichungen | konform % |
|---|---|---|---|---|---|
| bank | 21.25 | +0.00 ± 0.00 | 1.37 | 0.50 | 78.6 |
| cv | 19.89 | +1.36 ± 0.40 | 1.93 | 0.70 | 67.8 |
| regel | 18.62 | +2.63 ± 0.37 | 1.26 | 0.62 | 71.6 |
| zztf1_fest100 | 21.33 | -0.07 ± 0.48 | 1.92 | 0.72 | 67.2 |
| tlsvk_fest300 | 18.65 | +2.61 ± 0.46 | 1.30 | 0.59 | 73.0 |
| olsvcf_fest300 | 18.61 | +2.64 ± 0.35 | 1.26 | 0.60 | 72.2 |

| CV gegen | CV schneller (d) | Abweichungen CV mehr | konform (pp) |
|---|---|---|---|
| regel | -1.27 ± 0.35 | +0.083 ± 0.036 | -3.8 |
| zztf1_fest100 | +1.43 ± 0.33 | -0.020 ± 0.035 | +0.6 |
| tlsvk_fest300 | -1.25 ± 0.29 | +0.110 ± 0.032 | -5.1 |
| olsvcf_fest300 | -1.28 ± 0.32 | +0.099 ± 0.044 | -4.4 |

## Entscheidungen je Punkt
```
                           point    n  eingriffe  bank_best  abstention  median_spread_V_T  median_gain_V_T
               angebot_nachlegen 2331       1793        534           4              0.425            0.159
            annehmen_bei_konzept 1377       1345         23           9              2.187            2.080
annehmen_nach_vervollstaendigung  534        495         37           2              2.507            1.964
                    handle_leads 1459       1144        306           9              1.016            0.207
```
## Gewählte Optionen (Eingriffe)
```
                           point                      selected    n
               angebot_nachlegen                O_Create Offer 1219
               angebot_nachlegen      O_Sent (mail and online)  574
            annehmen_bei_konzept                    A_Accepted 1335
            annehmen_bei_konzept  W_Complete application|start   10
annehmen_nach_vervollstaendigung                    A_Accepted  485
annehmen_nach_vervollstaendigung W_Complete application|resume   10
                    handle_leads          W_Handle leads|start   57
                    handle_leads       W_Handle leads|withdraw 1087
```
## Anteil Regeloption (angewandte Wahl inkl. Bank)
```
{
 "erster Besuch": {
  "angebot_nachlegen": 0.24624624624624625,
  "annehmen_bei_konzept": 0.7185145317545748,
  "annehmen_nach_vervollstaendigung": 0.9265873015873016,
  "handle_leads": 0.7450308430431802
 },
 "alle Besuche": {
  "angebot_nachlegen": 0.13702554308904272,
  "annehmen_bei_konzept": 0.7185145317545748,
  "annehmen_nach_vervollstaendigung": 0.9082397003745318,
  "handle_leads": 0.7450308430431802
 },
 "Besuche": {
  "angebot_nachlegen": 4189,
  "annehmen_bei_konzept": 1858,
  "annehmen_nach_vervollstaendigung": 534,
  "handle_leads": 1459
 }
}
```
