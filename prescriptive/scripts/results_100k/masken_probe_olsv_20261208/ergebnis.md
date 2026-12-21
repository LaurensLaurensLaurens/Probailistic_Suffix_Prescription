# Probe: Maske je k (ganzes Teilnetz) gegen gemeinsame Decoder-Maske, olsv-Netze (2026-12-08)

48 Entscheidungen aus cv_olsv_12seeds_20261208 (Seeds 0/1, je Wahlpunkt 12), K 10 × J 30, gleiche Saat wie im Lauf. Laufzeit: shared 56 s, per_suffix 56 s, per_position 58 s.

**Reproduktion (shared = Lauf):** T exakt gleich 96/96, D 96/96, T_roh 96/96; größte Abweichung T 0 d.

## Je Modus über alle Optionen

| Modus | U_epi,T Median (d²) | U_epi,T Mittel | Anteil U_epi,T = 0 | Rauschboden U_alea/J Median | roh Var_k Median | CV_epi,T Median | CV_epi,T > 0,3 | CV_epi,D > 0,3 | ausgeschlossen | Mittel T |
|---|---|---|---|---|---|---|---|---|---|---|
| shared | 0.00 | 1.21 | 53 % | 5.89 | 5.23 | 0.000 | 0.0 % | 2.1 % | 2.1 % | 21.65 |
| per_suffix | 0.00 | 1.45 | 53 % | 5.74 | 5.24 | 0.000 | 0.0 % | 2.1 % | 2.1 % | 21.50 |
| per_position | 0.00 | 1.25 | 56 % | 5.72 | 5.22 | 0.000 | 0.0 % | 3.1 % | 3.1 % | 21.47 |

## U_epi,T (korrigiert, d²) je Wahlpunkt: Median / Mittel

| Punkt | shared | per_suffix | per_position |
|---|---|---|---|
| handle_leads | 0.00 / 0.67 | 0.00 / 0.97 | 0.00 / 0.70 |
| annehmen_bei_konzept | 0.00 / 0.79 | 0.00 / 0.55 | 0.00 / 1.29 |
| annehmen_nach_vervollstaendigung | 0.07 / 1.83 | 0.23 / 2.33 | 0.00 / 1.47 |
| angebot_nachlegen | 0.27 / 1.56 | 0.77 / 1.96 | 1.04 / 1.55 |

## CV/ERM-Entscheidung je Modus (Anzahl Entscheidungen)

| Modus | bank_best | intervene |
|---|---|---|
| shared | 5 | 43 |
| per_suffix | 9 | 39 |
| per_position | 5 | 43 |

Gleiche Wahl wie shared: shared 48/48, per_suffix 40/48, per_position 44/48

