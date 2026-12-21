# Revision 04 · Vergleich (Bank-Soll-Modell, 12 Seeds × 200 Fälle, gepaart gegen Bank)

Hauptkennzahl: mittlere Zahl der Abweichungen je Fall (Alignment gegen BPIC17_ToBe_bank.bpmn; Δ − = weniger als die Bank), passend zum Ziel der Policies (V_D). Anteil konformer Fälle (D = 0) als Nebenkennzahl.

| Arm | Seeds | Abweichungen je Fall | Δ Abweichungen je Fall | relativ | Zeitvorteil (d) | konform | Δ konform (pp) |
|---|---|---|---|---|---|---|---|
| Bank | 12 | 0.626 | +0.000 ± 0.000 | +0 % | +0.00 ± 0.00 | 72.2 % | +0.0 ± 0.0 |
| feste Regel | 12 | 0.945 | +0.319 ± 0.039 | +51 % | +2.63 ± 0.37 | 52.6 % | -19.6 ± 1.1 |
| Revision 02 | 12 | 0.912 | +0.287 ± 0.026 | +46 % | +2.11 ± 0.48 | 54.5 % | -17.7 ± 0.8 |
| Regel ohne Fast Track | 12 | 0.542 | -0.084 ± 0.028 | -13 % | +0.26 ± 0.47 | 76.8 % | +4.6 ± 0.9 |
| senden + kein Fast Track, sonst Bank | 12 | 0.515 | -0.111 ± 0.040 | -18 % | -0.59 ± 0.46 | 79.4 % | +7.2 ± 0.9 |
| Regel ohne Fast Track, Leads bearbeiten | 12 | 0.582 | -0.044 ± 0.034 | -7 % | +0.90 ± 0.48 | 73.3 % | +1.1 ± 1.0 |
| feste Regel, mit Sperre | 12 | 0.919 | +0.293 ± 0.040 | +47 % | +2.48 ± 0.47 | 55.4 % | -16.8 ± 1.4 |
| Regel ohne Fast Track, mit Sperre | 12 | 0.569 | -0.057 ± 0.027 | -9 % | +0.76 ± 0.51 | 77.8 % | +5.6 ± 1.0 |
| Regel ohne Fast Track, Leads bearbeiten, mit Sperre | 12 | 0.550 | -0.076 ± 0.043 | -12 % | +0.93 ± 0.30 | 77.5 % | +5.3 ± 1.3 |
| Revision 03 · P50 | 8 | 0.669 | +0.085 ± 0.026 | +15 % | +1.77 ± 0.49 | 68.6 % | -3.8 ± 1.0 |
| Revision 03 · P90 | 12 | 0.878 | +0.253 ± 0.046 | +40 % | +2.11 ± 0.49 | 56.5 % | -15.7 ± 1.4 |
| Revision 04 · NB P70 | 12 | 0.591 | -0.035 ± 0.029 | -6 % | +0.08 ± 0.43 | 76.7 % | +4.5 ± 1.2 |
| Revision 04 · NB P80 | 12 | 0.530 | -0.095 ± 0.025 | -15 % | +0.46 ± 0.39 | 78.2 % | +6.0 ± 1.0 |
| Revision 04 · NB P90 | 12 | 0.655 | +0.029 ± 0.044 | +5 % | +1.23 ± 0.49 | 70.2 % | -2.0 ± 1.2 |
| reine Conformance-Policy | 12 | 0.523 | -0.103 ± 0.034 | -16 % | +0.48 ± 0.47 | 77.2 % | +5.0 ± 1.2 |
| reine Zeit-Policy | 12 | 0.961 | +0.335 ± 0.024 | +54 % | +2.74 ± 0.47 | 52.5 % | -19.7 ± 0.8 |

## PSP-Läufe · Entscheidungen (Anteile an den bewerteten Entscheidungen)

| Lauf | Entsch. | Zeit + NB | nur T | nur D | Enthaltung | NB verletzt (von geprüft) | Conformance aktiv | Zeit aktiv | Gleichstand | Simulatorwahl geändert |
|---|---|---|---|---|---|---|---|---|---|---|
| NB P70 | 6703 | 97.3 % | 1.1 % | 1.5 % | 0.1 % | 100.0 % | 98.8 % | 1.1 % | 0.0 % | 31.4 % |
| NB P80 | 6644 | 97.6 % | 0.9 % | 1.4 % | 0.1 % | 71.2 % | 70.9 % | 29.0 % | 0.0 % | 31.1 % |
| NB P90 | 6331 | 97.3 % | 1.0 % | 1.7 % | 0.0 % | 19.7 % | 20.8 % | 79.1 % | 0.0 % | 27.6 % |
| reine Conformance | 6746 | 0.0 % | 0.0 % | 99.1 % | 0.9 % | – | 99.1 % | 0.0 % | 0.0 % | 31.3 % |
| reine Zeit | 5698 | 0.0 % | 98.4 % | 0.0 % | 1.6 % | – | 0.0 % | 98.4 % | 0.0 % | 38.0 % |

## Je Punkt: ausgeführte Option (in Klammern: gezogene Bankwahl an derselben Entscheidung)

### NB P70

| Punkt | Entsch. | Zeit + NB / nur T / nur D / Enth. | NB verletzt | Conformance aktiv | Optionen ausgeführt (Bank) |
|---|---|---|---|---|---|
| angebot_nachlegen | 2328 | 96.5 % / 1.3 % / 2.1 % / 0.1 % | 100.0 % (2247) | 98.6 % | O_Create Offer: 0.0 % (8.2 %), O_Sent (mail and online): 100.0 % (91.8 %) |
| annehmen_bei_konzept | 878 | 97.4 % / 1.1 % / 1.5 % / 0.0 % | 100.0 % (855) | 98.9 % | A_Accepted: 2.1 % (5.2 %), W_Complete application|start: 97.9 % (94.8 %) |
| annehmen_nach_vervollstaendigung | 2038 | 97.6 % / 1.1 % / 1.2 % / 0.1 % | 100.0 % (1989) | 98.7 % | A_Accepted: 64.3 % (21.7 %), W_Complete application|resume: 35.7 % (78.3 %) |
| handle_leads | 1459 | 98.3 % / 0.8 % / 1.0 % / 0.0 % | 100.0 % (1434) | 99.2 % | W_Handle leads|start: 44.1 % (20.6 %), W_Handle leads|withdraw: 55.9 % (79.4 %) |

### NB P80

| Punkt | Entsch. | Zeit + NB / nur T / nur D / Enth. | NB verletzt | Conformance aktiv | Optionen ausgeführt (Bank) |
|---|---|---|---|---|---|
| angebot_nachlegen | 2318 | 96.6 % / 1.2 % / 2.0 % / 0.2 % | 39.6 % (2240) | 40.3 % | O_Create Offer: 0.0 % (8.6 %), O_Sent (mail and online): 100.0 % (91.4 %) |
| annehmen_bei_konzept | 878 | 98.2 % / 0.8 % / 1.0 % / 0.0 % | 99.9 % (862) | 99.1 % | A_Accepted: 1.5 % (4.7 %), W_Complete application|start: 98.5 % (95.3 %) |
| annehmen_nach_vervollstaendigung | 1989 | 98.1 % / 0.6 % / 1.3 % / 0.1 % | 78.3 % (1951) | 78.1 % | A_Accepted: 66.4 % (22.8 %), W_Complete application|resume: 33.6 % (77.2 %) |
| handle_leads | 1459 | 98.2 % / 0.8 % / 1.0 % / 0.0 % | 93.6 % (1433) | 92.9 % | W_Handle leads|start: 44.1 % (20.6 %), W_Handle leads|withdraw: 55.9 % (79.4 %) |

### NB P90

| Punkt | Entsch. | Zeit + NB / nur T / nur D / Enth. | NB verletzt | Conformance aktiv | Optionen ausgeführt (Bank) |
|---|---|---|---|---|---|
| angebot_nachlegen | 2329 | 96.7 % / 1.4 % / 1.9 % / 0.1 % | 5.7 % (2251) | 7.4 % | O_Create Offer: 0.0 % (7.6 %), O_Sent (mail and online): 100.0 % (92.4 %) |
| annehmen_bei_konzept | 1412 | 97.4 % / 0.9 % / 1.7 % / 0.0 % | 64.0 % (1375) | 64.0 % | A_Accepted: 36.0 % (5.2 %), W_Complete application|start: 64.0 % (94.8 %) |
| annehmen_nach_vervollstaendigung | 1131 | 97.4 % / 0.5 % / 2.0 % / 0.0 % | 11.8 % (1102) | 13.5 % | A_Accepted: 87.6 % (26.7 %), W_Complete application|resume: 12.4 % (73.3 %) |
| handle_leads | 1459 | 98.3 % / 0.7 % / 1.0 % / 0.0 % | 5.3 % (1434) | 6.2 % | W_Handle leads|start: 4.9 % (20.6 %), W_Handle leads|withdraw: 95.1 % (79.4 %) |

### reine Conformance

| Punkt | Entsch. | Zeit + NB / nur T / nur D / Enth. | NB verletzt | Conformance aktiv | Optionen ausgeführt (Bank) |
|---|---|---|---|---|---|
| angebot_nachlegen | 2317 | 0.0 % / 0.0 % / 98.9 % / 1.1 % | – (0) | 98.9 % | O_Create Offer: 0.3 % (8.7 %), O_Sent (mail and online): 99.7 % (91.3 %) |
| annehmen_bei_konzept | 865 | 0.0 % / 0.0 % / 98.7 % / 1.3 % | – (0) | 98.7 % | A_Accepted: 0.9 % (4.9 %), W_Complete application|start: 99.1 % (95.1 %) |
| annehmen_nach_vervollstaendigung | 2105 | 0.0 % / 0.0 % / 99.3 % / 0.7 % | – (0) | 99.2 % | A_Accepted: 62.5 % (21.0 %), W_Complete application|resume: 37.5 % (79.0 %) |
| handle_leads | 1459 | 0.0 % / 0.0 % / 99.2 % / 0.8 % | – (0) | 99.2 % | W_Handle leads|start: 45.0 % (20.6 %), W_Handle leads|withdraw: 55.0 % (79.4 %) |

### reine Zeit

| Punkt | Entsch. | Zeit + NB / nur T / nur D / Enth. | NB verletzt | Conformance aktiv | Optionen ausgeführt (Bank) |
|---|---|---|---|---|---|
| angebot_nachlegen | 2337 | 0.0 % / 97.7 % / 0.0 % / 2.3 % | – (0) | 0.0 % | O_Create Offer: 0.6 % (5.8 %), O_Sent (mail and online): 99.4 % (94.2 %) |
| annehmen_bei_konzept | 1478 | 0.0 % / 98.5 % / 0.0 % / 1.5 % | – (0) | 0.0 % | A_Accepted: 98.1 % (4.9 %), W_Complete application|start: 1.9 % (95.1 %) |
| annehmen_nach_vervollstaendigung | 424 | 0.0 % / 98.6 % / 0.0 % / 1.4 % | – (0) | 0.0 % | A_Accepted: 97.4 % (15.6 %), W_Complete application|resume: 2.6 % (84.4 %) |
| handle_leads | 1459 | 0.0 % / 99.3 % / 0.0 % / 0.7 % | – (0) | 0.0 % | W_Handle leads|start: 0.0 % (20.6 %), W_Handle leads|withdraw: 100.0 % (79.4 %) |

Referenzen: Bank/feste Regel/Revision 02 je Seed gepaart gegen dieselbe Bank (bewertung_arme.csv); Zeitvorteil der Regel aus f_zwoelf_auswertung.md. Bank in den Läufen von Revision 03/04: dieselben 12 Seeds (cv_olsv), mit dem neuen Modell bewertet. Feste Regeln ohne Fast Track: potenzial_20261209/regeln.md (Aufbau F, Regel an jedem Besuch, gleiche Bank). „mit Sperre“: an annehmen_nach_vervollstaendigung nie ein zweites A_Accepted (der Simulator bietet A_Accepted dort auch nach einer Annahme an). relativ = Δ Abweichungen / Abweichungen der Bank (bei Teilläufen: Bank über dieselben Seeds). Abbildungen: abwaegung4_abweichungen.png (Hauptkennzahl), abwaegung4.png (Anteil konformer Fälle).
