# Durchlaufzeit: zu wenig Eingriff oder falsche Entscheidungen? (Maßstab feste Regel, 12 Seeds × 200 Fälle)

Besuche je 100 Fälle; „langsam“ = ausgeführte Option ist nicht die Regeloption. Beiträge: Δ Durchlaufzeit gegen denselben Fall im Regel-Lauf, summiert über die Gruppe und geteilt durch alle 2.400 Fälle (Tage je Fall; + = langsamer als die Regel).

## cv_olsv (nur Zeit)

Zeitvorteil gegen Bank +2.39 d, Regel +2.63 d → Lücke zur Regel +0.24 d je Fall.

| Punkt | Entscheider | Besuche | langsame Option ausgeführt |
|---|---|---|---|
| nachlegen | Policy | 73.9 | 1 % |
| nachlegen | Policy verzichtet (bank_best 560, abstention 9) | 23.7 | 4 % |
| nachlegen | nicht abgedeckt | 23.2 | 3 % |
| Konzept | Policy | 57.2 | 1 % |
| Konzept | Policy verzichtet (bank_best 69, abstention 8) | 3.2 | 95 % |
| nach Vervollst. | Policy | 19.3 | 5 % |
| nach Vervollst. | Policy verzichtet (bank_best 67, abstention 4) | 3.0 | 86 % |
| Leads | Policy | 55.7 | 1 % |
| Leads | Policy verzichtet (bank_best 119, abstention 4) | 5.1 | 20 % |

| Fälle | Anteil | Δ je Fall in der Gruppe (d) | Beitrag zur Lücke (d je Fall) |
|---|---|---|---|
| nur Bank (kein Eingriff) | 7.2 % | +4.16 | +0.301 |
| Policy: nach Vervollst. | 1.0 % | +4.74 | +0.045 |
| Policy: Konzept | 0.8 % | +5.54 | +0.042 |
| Policy: Leads | 0.3 % | +13.42 | +0.039 |
| Policy: nachlegen | 0.6 % | +2.41 | +0.015 |
| keine Abweichung | 90.1 % | -0.22 | -0.199 |

## Revision 02

Zeitvorteil gegen Bank +2.11 d, Regel +2.63 d → Lücke zur Regel +0.52 d je Fall.

| Punkt | Entscheider | Besuche | langsame Option ausgeführt |
|---|---|---|---|
| nachlegen | Policy | 0.4 | 80 % |
| nachlegen | Policy verzichtet (no_change 2251, epistemic_abstention 74) | 96.9 | 7 % |
| nachlegen | nicht abgedeckt | 27.3 | 4 % |
| Konzept | Policy | 48.8 | 0 % |
| Konzept | Policy verzichtet (epistemic_abstention 20, no_change 6) | 1.1 | 88 % |
| nach Vervollst. | Policy | 27.3 | 0 % |
| nach Vervollst. | Policy verzichtet (no_change 62, epistemic_abstention 20) | 3.4 | 80 % |
| Leads | Policy | 0.0 | 100 % |
| Leads | Policy verzichtet (no_change 1438, epistemic_abstention 20) | 60.8 | 21 % |

| Fälle | Anteil | Δ je Fall in der Gruppe (d) | Beitrag zur Lücke (d je Fall) |
|---|---|---|---|
| nur Bank (kein Eingriff) | 20.5 % | +4.11 | +0.840 |
| Policy: nachlegen | 0.3 % | +10.39 | +0.035 |
| Policy: nach Vervollst. | 0.1 % | +14.91 | +0.012 |
| Policy: Leads | 0.0 % | -16.87 | -0.007 |
| keine Abweichung | 79.1 % | -0.46 | -0.364 |

## Revision 03 P90

Zeitvorteil gegen Bank +2.11 d, Regel +2.63 d → Lücke zur Regel +0.52 d je Fall.

| Punkt | Entscheider | Besuche | langsame Option ausgeführt |
|---|---|---|---|
| nachlegen | Policy | 93.2 | 0 % |
| nachlegen | Policy verzichtet (epistemic_abstention 93) | 3.9 | 4 % |
| nachlegen | nicht abgedeckt | 20.2 | 2 % |
| Konzept | Policy | 58.5 | 9 % |
| Konzept | Policy verzichtet (epistemic_abstention 39) | 1.6 | 97 % |
| nach Vervollst. | Policy | 24.5 | 20 % |
| nach Vervollst. | Policy verzichtet (epistemic_abstention 12) | 0.5 | 83 % |
| Leads | Policy | 59.8 | 3 % |
| Leads | Policy verzichtet (epistemic_abstention 25) | 1.0 | 8 % |

| Fälle | Anteil | Δ je Fall in der Gruppe (d) | Beitrag zur Lücke (d je Fall) |
|---|---|---|---|
| keine Abweichung | 87.5 % | +0.31 | +0.270 |
| Policy: nach Vervollst. | 2.8 % | +3.60 | +0.101 |
| Policy: Konzept | 5.2 % | +1.74 | +0.090 |
| Policy: Leads | 1.6 % | +1.67 | +0.026 |
| nur Bank (kein Eingriff) | 2.5 % | +0.68 | +0.017 |
| Policy: nachlegen | 0.2 % | +6.14 | +0.013 |
| Policy: Konzept + nachlegen | 0.0 % | +22.05 | +0.009 |
| Policy: Leads + nach Vervollst. | 0.0 % | -3.14 | -0.001 |
| Policy: nach Vervollst. + nachlegen | 0.0 % | -4.23 | -0.002 |
| Policy: Konzept + nach Vervollst. | 0.1 % | -4.03 | -0.003 |

## Revision 04 NB P90

Zeitvorteil gegen Bank +1.23 d, Regel +2.63 d → Lücke zur Regel +1.40 d je Fall.

| Punkt | Entscheider | Besuche | langsame Option ausgeführt |
|---|---|---|---|
| nachlegen | Policy | 97.0 | 0 % |
| nachlegen | Policy verzichtet (epistemic_abstention 2) | 0.1 | 0 % |
| nachlegen | nicht abgedeckt | 21.4 | 2 % |
| Konzept | Policy | 58.8 | 64 % |
| nach Vervollst. | Policy | 47.1 | 12 % |
| Leads | Policy | 60.8 | 5 % |

| Fälle | Anteil | Δ je Fall in der Gruppe (d) | Beitrag zur Lücke (d je Fall) |
|---|---|---|---|
| Policy: Konzept | 36.5 % | +4.01 | +1.463 |
| Policy: Leads | 2.6 % | +0.68 | +0.018 |
| Policy: nach Vervollst. | 2.9 % | +0.51 | +0.015 |
| Policy: Leads + nach Vervollst. | 0.2 % | +1.92 | +0.005 |
| nur Bank (kein Eingriff) | 0.2 % | -5.79 | -0.012 |
| Policy: Konzept + Leads | 0.1 % | -12.52 | -0.016 |
| Policy: Konzept + nach Vervollst. | 1.0 % | -3.59 | -0.037 |
| keine Abweichung | 56.4 % | -0.07 | -0.039 |

