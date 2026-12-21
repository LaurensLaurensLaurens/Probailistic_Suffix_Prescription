# Verbesserungspotenzial der Conformance mit festen Regeln (Aufbau F, 12 Seeds × 200 Fälle, gepaart gegen die Bank)

Bank: 21.25 d, 72.2 % konform (Bank-Soll-Modell).

| Arm | Regeln | Zeitvorteil (d) | konform | Δ konform (pp) | Δ Abweichungen je Fall |
|---|---|---|---|---|---|
| feste Regel (Aufbau F, Probe) | Regel | +2.63 ± 0.37 | 52.6 % | -19.6 ± 1.1 | +0.319 ± 0.039 |
| Regel ohne Fast Track | annehmen_bei_konzept: W_Complete application|start, annehmen_nach_vervollstaendigung: A_Accepted, angebot_nachlegen: O_Sent (mail and online), handle_leads: W_Handle leads|withdraw | +0.26 ± 0.47 | 76.8 % | +4.6 ± 0.9 | -0.084 ± 0.028 |
| immer senden + nie Fast Track, sonst Bank | annehmen_bei_konzept: W_Complete application|start, angebot_nachlegen: O_Sent (mail and online) | -0.59 ± 0.46 | 79.4 % | +7.2 ± 0.9 | -0.111 ± 0.040 |
| Regel ohne Fast Track, Leads bearbeiten | annehmen_bei_konzept: W_Complete application|start, annehmen_nach_vervollstaendigung: A_Accepted, angebot_nachlegen: O_Sent (mail and online), handle_leads: W_Handle leads|start | +0.90 ± 0.48 | 73.3 % | +1.1 ± 1.0 | -0.044 ± 0.034 |
| feste Regel, mit Sperre | annehmen_bei_konzept: A_Accepted, annehmen_nach_vervollstaendigung: A_Accepted, angebot_nachlegen: O_Sent (mail and online), handle_leads: W_Handle leads|withdraw | +2.48 ± 0.47 | 55.4 % | -16.8 ± 1.4 | +0.293 ± 0.040 |
| Regel ohne Fast Track, mit Sperre | annehmen_bei_konzept: W_Complete application|start, annehmen_nach_vervollstaendigung: A_Accepted, angebot_nachlegen: O_Sent (mail and online), handle_leads: W_Handle leads|withdraw | +0.76 ± 0.51 | 77.8 % | +5.6 ± 1.0 | -0.057 ± 0.027 |
| Regel ohne Fast Track, Leads bearbeiten, mit Sperre | annehmen_bei_konzept: W_Complete application|start, annehmen_nach_vervollstaendigung: A_Accepted, angebot_nachlegen: O_Sent (mail and online), handle_leads: W_Handle leads|start | +0.93 ± 0.30 | 77.5 % | +5.3 ± 1.3 | -0.076 ± 0.043 |

± = SE zwischen Seeds. Zeitvorteil + = schneller als die Bank. Die feste Regel ist die Probe (Referenz +2,63 d, 52,6 %).
