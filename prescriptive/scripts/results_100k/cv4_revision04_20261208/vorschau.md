# Revision 04 · Vorschau auf historischen Entscheidungen (offline, keine Ausführung)

1200 Entscheidungen (echte Prefixe, je Option 10 × 30 produktive Ziehungen, Bank-Soll-Modell); τ_T 0.1405, τ_D 0.4322; q_constraint = historisches P90 der Abweichungen = angebot_nachlegen 2, annehmen_bei_konzept 2, annehmen_nach_vervollstaendigung 2, handle_leads 2.

## Modi und Gründe je Punkt (Nebenbedingung P90, Spezifikation)

| Punkt | n | T darf | D darf | Zeit + NB | nur T | nur D | Enthaltung | NB verletzt (von geprüft) | Gleichstand |
|---|---|---|---|---|---|---|---|---|---|
| angebot_nachlegen | 300 | 99.7 % | 99.0 % | 98.7 % | 1.0 % | 0.3 % | 0.0 % | 4.7 % (296) | 0.0 % |
| annehmen_bei_konzept | 300 | 99.0 % | 98.7 % | 97.7 % | 1.3 % | 1.0 % | 0.0 % | 66.6 % (293) | 0.0 % |
| annehmen_nach_vervollstaendigung | 300 | 99.7 % | 99.7 % | 99.3 % | 0.3 % | 0.3 % | 0.0 % | 7.0 % (298) | 0.0 % |
| handle_leads | 300 | 99.0 % | 99.0 % | 98.0 % | 1.0 % | 1.0 % | 0.0 % | 5.4 % (294) | 0.0 % |

## Gewählte Option je Punkt (P90) · in Klammern: historische Wahl derselben Entscheidungen

| Punkt | Option | gewählt | zeitbeste | conformance-beste | mittl. μ_D | Anteil ERM bei D | mittl. V_D | historisch |
|---|---|---|---|---|---|---|---|---|
| angebot_nachlegen | O_Sent (mail and online) | 100.0 % | 98.0 % | 99.0 % | 0.81 | 49.7 % | 1.00 | 90.0 % |
| angebot_nachlegen | O_Create Offer | 0.0 % | 1.7 % | 0.0 % | 2.29 | 100.0 % | 2.85 | 10.0 % |
| angebot_nachlegen | keine (Bank) | 0.0 % | | | | | | |
| annehmen_bei_konzept | W_Complete application|start | 66.7 % | 1.3 % | 97.7 % | 0.97 | 89.0 % | 1.33 | 88.3 % |
| annehmen_bei_konzept | A_Accepted | 33.3 % | 97.7 % | 1.0 % | 1.63 | 100.0 % | 2.19 | 11.7 % |
| annehmen_bei_konzept | keine (Bank) | 0.0 % | | | | | | |
| annehmen_nach_vervollstaendigung | A_Accepted | 93.3 % | 98.7 % | 69.0 % | 0.98 | 79.3 % | 1.30 | 41.0 % |
| annehmen_nach_vervollstaendigung | W_Complete application|resume | 6.7 % | 1.0 % | 30.7 % | 1.04 | 89.3 % | 1.42 | 59.0 % |
| annehmen_nach_vervollstaendigung | keine (Bank) | 0.0 % | | | | | | |
| handle_leads | W_Handle leads|withdraw | 93.7 % | 98.7 % | 55.0 % | 1.04 | 94.3 % | 1.45 | 82.7 % |
| handle_leads | W_Handle leads|start | 6.3 % | 0.3 % | 44.0 % | 1.07 | 96.0 % | 1.48 | 17.3 % |
| handle_leads | keine (Bank) | 0.0 % | | | | | | |

## Offline-Sensitivität der Nebenbedingung (Perzentil der historischen Abweichungen)

| Punkt | P70: q · NB verletzt · Conformance aktiv | P80: q · NB verletzt · Conformance aktiv | P90: q · NB verletzt · Conformance aktiv | P95: q · NB verletzt · Conformance aktiv |
|---|---|---|---|---|
| angebot_nachlegen | 0 · 100.0 % · 99.0 % | 1 · 43.9 % · 43.7 % | 2 · 4.7 % · 5.0 % | 4 · 0.3 % · 0.7 % |
| annehmen_bei_konzept | 0 · 100.0 % · 98.7 % | 1 · 100.0 % · 98.7 % | 2 · 66.6 % · 66.0 % | 4 · 0.3 % · 1.3 % |
| annehmen_nach_vervollstaendigung | 0 · 100.0 % · 99.0 % | 1 · 77.9 % · 77.7 % | 2 · 7.0 % · 7.3 % | 4 · 0.7 % · 1.0 % |
| handle_leads | 0 · 100.0 % · 98.7 % | 1 · 94.2 % · 93.3 % | 2 · 5.4 % · 6.3 % | 4 · 0.0 % · 1.0 % |

Lesart: „Conformance aktiv“ = Anteil aller Entscheidungen, deren Wahl das Conformance-Ziel bestimmt (nur D, verletzte Nebenbedingung oder Zeit-Gleichstand). Historische Prefixe, nicht die simulierten des Online-Laufs.
