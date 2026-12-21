# Greift die Conformance-Policy zu wenig ein oder entscheidet sie falsch?

12 Seeds × 200 bewertete Fälle; Angaben je 100 Fälle. „schädlich“ = Ausführung mit bekanntem Abweichungsmechanismus (siehe Kopf von diagnose_eingriffe.py).

## reine Conformance

| Punkt | Entscheider | Besuche | ausgeführt (Anteil) | schädlich |
|---|---|---|---|---|
| nachlegen | Policy | 95.5 | O_Sent (mail and online): 100 % | 0.00 |
| nachlegen | Policy verzichtet (epistemic_abstention: 26) | 1.1 | O_Sent (mail and online): 77 %, O_Create Offer: 23 % | 0.25 |
| nachlegen | nicht abgedeckt | 21.0 | O_Sent (mail and online): 97 %, O_Create Offer: 3 % | 0.54 |
| Konzept | Policy | 35.6 | W_Complete application|start: 99 %, A_Accepted: 1 % | 0.08 |
| Konzept | Policy verzichtet (epistemic_abstention: 11) | 0.5 | W_Complete application|start: 82 %, A_Accepted: 18 % | 0.08 |
| nach Vervollst. | Policy | 87.0 | A_Accepted: 63 %, W_Complete application|resume: 37 % | 0.67 |
| nach Vervollst. | Policy verzichtet (epistemic_abstention: 15, tie: 1) | 0.7 | W_Complete application|resume: 88 %, A_Accepted: 12 % | 0.00 |
| Leads | Policy | 60.3 | W_Handle leads|withdraw: 55 %, W_Handle leads|start: 45 % | 0.58 |
| Leads | Policy verzichtet (epistemic_abstention: 11) | 0.5 | W_Handle leads|withdraw: 82 %, W_Handle leads|start: 18 % | 0.00 |

R1-Züge „−O_Sent …“: 3.0 je 100 Fälle; davon in Fällen mit O_Create Offer an nachlegen durch Policy verzichtet: 0.2, nicht abgedeckt: 0.5; in Fällen ohne solches O_Create Offer: 2.2

## Rev 04 P80

| Punkt | Entscheider | Besuche | ausgeführt (Anteil) | schädlich |
|---|---|---|---|---|
| nachlegen | Policy | 96.4 | O_Sent (mail and online): 100 % | 0.00 |
| nachlegen | Policy verzichtet (epistemic_abstention: 5) | 0.2 | O_Sent (mail and online): 100 % | 0.00 |
| nachlegen | nicht abgedeckt | 21.3 | O_Sent (mail and online): 97 %, O_Create Offer: 3 % | 0.54 |
| Konzept | Policy | 36.6 | W_Complete application|start: 99 %, A_Accepted: 1 % | 0.29 |
| nach Vervollst. | Policy | 82.8 | A_Accepted: 66 %, W_Complete application|resume: 34 % | 0.50 |
| nach Vervollst. | Policy verzichtet (epistemic_abstention: 1) | 0.0 | W_Complete application|resume: 100 % | 0.00 |
| Leads | Policy | 60.8 | W_Handle leads|withdraw: 56 %, W_Handle leads|start: 44 % | 0.50 |

R1-Züge „−O_Sent …“: 2.4 je 100 Fälle; davon in Fällen mit O_Create Offer an nachlegen durch nicht abgedeckt: 0.6; in Fällen ohne solches O_Create Offer: 1.8

## senden + ohne FT

| Punkt | Entscheider | Besuche | ausgeführt (Anteil) | schädlich |
|---|---|---|---|---|
| nachlegen | Regel | 119.1 | O_Sent (mail and online): 100 % | 0.00 |
| Konzept | Regel | 50.0 | W_Complete application|start: 100 % | 0.00 |
| nach Vervollst. | Bank | 117.8 | W_Complete application|resume: 71 %, A_Accepted: 29 % | 0.00 |
| Leads | Bank | 60.8 | W_Handle leads|withdraw: 79 %, W_Handle leads|start: 21 % | 0.29 |

R1-Züge „−O_Sent …“: 1.8 je 100 Fälle; davon in Fällen mit O_Create Offer an nachlegen durch ; in Fällen ohne solches O_Create Offer: 1.8

