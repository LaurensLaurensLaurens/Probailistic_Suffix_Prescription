# Revision 03 · Vergleich der Perzentile (Bank-Soll-Modell, 12 Seeds × 200 Fälle, gepaart gegen Bank)

| Arm | Seeds | Zeitvorteil (d) | konform | Δ konform (pp) | Δ Abweichungen je Fall |
|---|---|---|---|---|---|
| Bank | 12 | +0.00 ± 0.00 | 72.2 % | +0.0 ± 0.0 | +0.000 ± 0.000 |
| feste Regel | 12 | +2.63 ± 0.37 | 52.6 % | -19.6 ± 1.1 | +0.319 ± 0.039 |
| Revision 02 | 12 | +2.11 ± 0.48 | 54.5 % | -17.7 ± 0.8 | +0.287 ± 0.026 |
| Revision 03 · P90 | 12 | +2.11 ± 0.49 | 56.5 % | -15.7 ± 1.4 | +0.253 ± 0.046 |

## Entscheidungen (Anteile an den bewerteten Entscheidungen)

| Lauf | Entsch. | D-Modus | Policy setzt durch | davon gegen Prognose | gleich Prognose | Enthaltung | Gleichstand | Simulatorwahl geändert | Bankprognose falsch |
|---|---|---|---|---|---|---|---|---|---|
| P90.0 | 5831 | 28.1 % | 97.1 % | 29.7 % | 67.4 % | 2.9 % | 0.0 % | 35.1 % | 10.8 % |

## Je Punkt: ausgeführte Option (in Klammern: gezogene Bankwahl an derselben Entscheidung)

### P90

| Punkt | Entsch. | D-Modus | Policy setzt durch | mittl. R | Optionen ausgeführt (Bank) |
|---|---|---|---|---|---|
| angebot_nachlegen | 2329 | 53.4 % | 96.0 % | 2.58 | O_Create Offer: 0.5 % (6.3 %), O_Sent (mail and online): 99.5 % (93.7 %) |
| annehmen_bei_konzept | 1443 | 8.7 % | 97.3 % | 1.62 | A_Accepted: 88.6 % (5.2 %), W_Complete application|start: 11.4 % (94.8 %) |
| annehmen_nach_vervollstaendigung | 600 | 22.3 % | 98.0 % | 1.25 | A_Accepted: 79.0 % (20.0 %), W_Complete application|resume: 21.0 % (80.0 %) |
| handle_leads | 1459 | 6.0 % | 98.3 % | 1.08 | W_Handle leads|start: 2.8 % (20.6 %), W_Handle leads|withdraw: 97.2 % (79.4 %) |

Referenzen: Bank/feste Regel/Revision 02 je Seed gepaart gegen dieselbe Bank (bewertung_arme.csv); Zeitvorteil der Regel aus f_zwoelf_auswertung.md. Bank in den Revision-03-Läufen: dieselben 12 Seeds (cv_olsv), mit dem neuen Modell bewertet.
