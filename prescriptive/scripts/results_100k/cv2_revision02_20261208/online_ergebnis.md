# Revision 02 · Online-Lauf cv2_olsv_12seeds_20261208 (12 Seeds × 200 Fälle, Aufbau F)

Zeitvorteil gegen Bank +2.11 ± 0.48 d (SE zwischen Seeds); Abweichungen +0.080 ± 0.024 je Fall; konform 78.6 → 72.8 %.

Schwellen: τ_T 0.140547298528601, τ_D 0.42548847545097174; q_T/q_D aus referenz.json.

## Kennzahlen je Arm (alle 2.400 bewerteten Fälle)

| | mittel | p90 | p95 | abweichungen | konform |
|---|---|---|---|---|---|
| bank | 21.251 | 37.477 | 45.177 | 0.505 | 0.786 |
| online | 19.137 | 33.851 | 43.068 | 0.585 | 0.728 |

## Gepaart auf denselben Seeds (Revision 02 minus Vergleich; positiv = Revision 02 schneller bzw. mehr Abweichungen)

| Vergleich | Zeit (d) | Abweichungen |
|---|---|---|
| cv_olsv (Altpolicy, 8 Netze) | -0.27 ± 0.21 | +0.005 ± 0.027 |
| cv_zztf1 (Altpolicy, 1 Netz) | +0.76 ± 0.31 | -0.116 ± 0.021 |
| feste Regel | -0.52 ± 0.28 |  |
| olsv, einfache PSP-Policy | -0.34 ± 0.31 |  |
| olsv + Causal Forest | -0.52 ± 0.34 |  |
| tlsvk | -0.49 ± 0.31 |  |

## Entscheidungen je Punkt (Anteile)

| | n | Eingriff | wie_Bankprognose | Enthaltung | Gleichstand | Ziehfehler | Modus_D | PSP_will_Regel | Prognose_Regel | gezogen_Regel | ausgefuehrt_Regel | Prognosefehler | Simulatorwahl_geaendert | verpasst_Regel | unsicher_T_je_Option | unsicher_D_je_Option | ERM_T_je_Option | ERM_D_je_Option |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| angebot_nachlegen | 2335.0 | 0.004 | 0.964 | 0.032 | 0.0 | 0.0 | 0.05 | 0.965 | 0.999 | 0.933 | 0.93 | 0.067 | 0.004 | 0.064 | 0.012 | 0.004 | 0.997 | 0.748 |
| annehmen_bei_konzept | 1198.0 | 0.978 | 0.005 | 0.017 | 0.0 | 0.0 | 0.002 | 0.978 | 0.0 | 0.054 | 0.981 | 0.054 | 0.927 | 0.0 | 0.008 | 0.002 | 0.874 | 0.753 |
| annehmen_nach_vervollstaendigung | 738.0 | 0.889 | 0.084 | 0.027 | 0.0 | 0.0 | 0.05 | 0.927 | 0.045 | 0.1 | 0.908 | 0.11 | 0.81 | 0.026 | 0.01 | 0.004 | 0.724 | 0.683 |
| handle_leads | 1459.0 | 0.001 | 0.986 | 0.014 | 0.0 | 0.0 | 0.0 | 0.986 | 1.0 | 0.794 | 0.794 | 0.206 | 0.0 | 0.202 | 0.005 | 0.002 | 0.951 | 0.747 |

verpasst_Regel: Bankprognose = Regeloption = PSP-Präferenz, der Simulator zog aber die andere Option (kein Eingriff, gewollt).
