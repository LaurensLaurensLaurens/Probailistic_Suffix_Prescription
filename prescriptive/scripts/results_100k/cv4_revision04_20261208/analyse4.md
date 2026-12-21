# Revision 04 · Fast Track am Konzept-Punkt: gezielt oder nur ausgedünnt? (12 Seeds × 200 Fälle, gepaart)

Prüfungen: Bank-Abweichungen neu gerechnet = Lauf in 100.0 % der Fälle; Regel gegen Bank hier +2.63 d, 52.6 % konform (Referenz +2.63 d, 52.6 %); Revision 04 +1.23 d, 70.2 % konform; Bank 72.2 % konform.

Gruppen nach dem, was Revision 04 am Konzept-Punkt ausgeführt hat. Δ jeweils gegen denselben Bank-Fall (Zeit + = schneller; konform in Prozentpunkten). Unter der Regel bekommt jede Gruppe den Fast Track.

| Gruppe | Fälle | Anteil | Rev 04 Δ Zeit (d) | Rev 04 Δ konform (pp) | Regel Δ Zeit (d) | Regel Δ konform (pp) | Regel − Rev 04: Zeit (d) | Regel − Rev 04: konform (pp) |
|---|---|---|---|---|---|---|---|---|
| Fast Track | 508 | 0.212 | +3.00 ± 0.91 | -29.1 ± 3.0 | +3.97 ± 0.85 | -27.2 ± 2.9 | +0.97 ± 0.69 | +2.0 ± 2.1 |
| Veto (NB verletzt) | 877 | 0.365 | +0.05 ± 0.58 | +9.6 ± 1.9 | +3.90 ± 0.66 | -33.8 ± 2.2 | +3.84 ± 0.65 | -43.3 ± 2.1 |
| W_Complete, anderer Grund | 27 | 0.011 | -0.24 ± 2.79 | +3.7 ± 10.0 | +0.25 ± 3.13 | -33.3 ± 13.1 | +0.49 ± 3.24 | -37.0 ± 10.9 |
| kein Konzept-Punkt | 988 | 0.412 | +1.42 ± 0.50 | +1.5 ± 1.7 | +0.88 ± 0.51 | -2.7 ± 1.8 | -0.53 ± 0.46 | -4.3 ± 1.6 |

± = SE über Fälle (beschreibend; Fälle eines Seeds teilen Ressourcen).

## Zielgenauigkeit

- Unter der Regel (Fast Track für alle): Δ konform in der Veto-Gruppe -33.8 pp, in der Fast-Track-Gruppe -27.2 pp → Unterschied -6.6 ± 3.7 pp (negativ = Revision 04 hat die riskanteren Fälle vetoiert).
- Nicht konform unter der Regel: Veto-Gruppe 62.5 %, Fast-Track-Gruppe 57.3 %; Bank in denselben Fällen 28.7 % bzw. 30.1 %.
- AUC von V_D(A_Accepted) für „unter der Regel nicht konform“ (Fälle mit Konzept-Punkt in Rev 04, n = 1412): 0.524; von μ_D(A_Accepted): 0.528; von V_D(A_Accepted) − V_D(W_Complete): 0.502 (0.5 = keine Rangfolge).
- AUC derselben Größen für „unter der Bank nicht konform“: 0.492 / 0.488 / 0.501.

## Kalibrierung der D-Vorhersage am Konzept-Punkt (Mittel je Gruppe)

| Gruppe | n | μ_D(A_Accepted) vorhergesagt | D unter Regel (Fast Track) | μ_D(W_Complete) vorhergesagt | D unter Rev 04 | D Bank | V_D(A_Accepted) | V_D(W_Complete) |
|---|---|---|---|---|---|---|---|---|
| Fast Track | 508 | 1.50 | 1.09 | 0.90 | 1.07 | 0.72 | 1.89 | 1.15 |
| Veto (NB verletzt) | 877 | 1.69 | 1.22 | 1.01 | 0.52 | 0.63 | 2.31 | 1.42 |
| W_Complete, anderer Grund | 27 | 1.65 | 1.33 | 0.96 | 0.22 | 0.70 | 2.27 | 1.30 |

D unter Regel/Rev 04/Bank: realisierte Abweichungen des ganzen Falls (spätere Punkte entscheiden Regel, Revision 04 bzw. Bank). Konzept-Punkt in der Regel erreicht: 100.0 % der Fälle mit Konzept-Punkt in Rev 04, 55.8 % der übrigen.
