# Revision 03 · Vorbereitung (Bank-Soll-Modell BPIC17_ToBe_bank.bpmn)

99825 Besuche, 3988 Spuren neu ausgerichtet, 72 s

## Historische Referenz (Trainingsbesuche; q_D nur für den ERM-Schalter)

| Punkt | n | q_T (d) | q_D alt | q_D neu | mittl. D alt | mittl. D neu | Anteil D = q_D neu |
|---|---|---|---|---|---|---|---|
| angebot_nachlegen | 24464 | 30.95 | 2 | 2 | 0.45 | 0.62 | 0.064 |
| annehmen_bei_konzept | 13566 | 35.81 | 2 | 2 | 0.43 | 0.65 | 0.059 |
| annehmen_nach_vervollstaendigung | 25648 | 36.53 | 2 | 2 | 0.48 | 0.61 | 0.065 |
| handle_leads | 16357 | 36.30 | 2 | 2 | 0.45 | 0.65 | 0.061 |

## Entscheidungen für Kalibrierung und Verteilung von R

| Punkt | Kalibrierung | Validierung | weitere (kritisch_faelle) | mittl. D_hist neu (alle) |
|---|---|---|---|---|
| angebot_nachlegen | 30 | 20 | 250 | 0.54 |
| annehmen_bei_konzept | 30 | 20 | 250 | 0.63 |
| annehmen_nach_vervollstaendigung | 30 | 20 | 250 | 0.58 |
| handle_leads | 30 | 20 | 250 | 0.73 |

## Bank-Arm (cv_olsv_12seeds_20261208, 12 Seeds × 200) mit beiden Modellen

konform alt 78.6 %, neu 72.2 %; Abweichungen je Fall alt 0.505, neu 0.626; Durchlaufzeit 21.25 d
