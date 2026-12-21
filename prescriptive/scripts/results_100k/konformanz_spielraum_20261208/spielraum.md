# Spielraum für Conformance im BPIC17-Simulator (Aufbau F)

Modell BPIC17_ToBe_angepasst.bpmn; 8642 verschiedene Spuren ausgerichtet; Bank-Abweichungen gegen cases.csv geprüft.

## A. Arme auf denselben 12 Seeds × 200 Fällen

| Arm | Abweichungen je Fall | konform % | Δ Abw. gegen Bank | Δ konform pp |
|---|---|---|---|---|
| Bank | 0.505 | 78.6 |  |  |
| feste Regel | 0.618 | 71.6 | +0.113 ± 0.036 | -7.0 ± 1.2 |
| olsv (einfach) | 0.623 | 72.0 | +0.119 ± 0.029 | -6.6 ± 1.2 |
| olsv + Causal Forest | 0.602 | 72.2 | +0.097 ± 0.038 | -6.4 ± 1.2 |
| tlsvk | 0.591 | 73.0 | +0.087 ± 0.030 | -5.7 ± 1.3 |
| cv_zztf1 | 0.701 | 67.8 | +0.196 ± 0.028 | -10.8 ± 1.0 |
| cv_olsv | 0.58 | 74.0 | +0.075 ± 0.032 | -4.6 ± 1.0 |
| cv2 (Revision 02) | 0.585 | 72.8 | +0.080 ± 0.024 | -5.8 ± 0.8 |

## B. Alignment-Züge je Fall (2400 Bank-Fälle; + = Logzug mit vorheriger Aktivität, − = fehlende Modellaktivität; ≥ 0,005 je Fall)

| index | Bank | Regel | cv2 |
|---|---|---|---|
| −O_Returned | 0.084 | 0.102 | 0.097 |
| +O_Created (nach O_Create Offer) | 0.055 | 0.059 | 0.052 |
| +O_Returned (nach A_Validating) | 0.051 | 0.053 | 0.052 |
| +O_Create Offer (nach A_Incomplete) | 0.046 | 0.056 | 0.045 |
| +O_Returned (nach A_Incomplete) | 0.031 | 0.044 | 0.042 |
| +O_Sent (online only) (nach O_Created) | 0.03 | 0.032 | 0.025 |
| +O_Cancelled (nach O_Created) | 0.03 | 0.012 | 0.022 |
| +O_Sent (mail and online) (nach O_Created) | 0.022 | 0.023 | 0.025 |
| +W_Validate application (nach O_Returned) | 0.021 | 0.027 | 0.019 |
| +O_Cancelled (nach O_Cancelled) | 0.013 | 0.003 | 0.009 |
| +W_Validate application (nach A_Validating) | 0.012 | 0.019 | 0.012 |
| −A_Cancelled | 0.007 | 0.005 | 0.004 |
| +O_Cancelled (nach O_Sent (mail and online)) | 0.006 | 0.01 | 0.008 |
| +W_Call incomplete files (nach A_Incomplete) | 0.006 | 0.012 | 0.008 |
| +O_Returned (nach O_Sent (mail and online)) | 0.006 | 0.004 | 0.005 |
| +A_Incomplete (nach W_Call incomplete files) | 0.005 | 0.005 | 0.008 |
| +W_Call incomplete files (nach A_Validating) | 0.004 | 0.005 | 0.007 |
| −O_Sent (online only) | 0.004 | 0.006 | 0.008 |
| +O_Returned (nach O_Sent (online only)) | 0.004 | 0.005 | 0.003 |
| +W_Complete application (nach A_Accepted) | 0.002 | 0.029 | 0.022 |
| +A_Accepted (nach A_Concept) | 0.001 | 0.022 | 0.024 |
| +A_Accepted (nach A_Accepted) | 0.0 | 0.008 | 0.011 |

## C. Simulator-RCT: Effekt der Option auf die Abweichungen des ganzen Falls (andere Punkte zufällig)

| Punkt | n | D Regeloption | D andere | Effekt Regel − andere (D) | Effekt konform pp | Effekt Zeit (d) | Zielgruppe gegen beste feste (D) | T-Learner weicht von bester fester Option ab |
|---|---|---|---|---|---|---|---|---|
| angebot_nachlegen | 25803 | 0.476 | 0.778 | -0.302 ± 0.016 | +15.6 | -1.75 | -0.036 ± 0.007 | 0.16 |
| annehmen_bei_konzept | 9018 | 0.643 | 0.587 | +0.056 ± 0.028 | -2.2 | -4.22 | -0.004 ± 0.019 | 0.44 |
| annehmen_nach_vervollstaendigung | 14694 | 0.67 | 0.65 | +0.020 ± 0.022 | -1.5 | -2.56 | -0.003 ± 0.017 | 0.49 |
| handle_leads | 16902 | 0.596 | 0.677 | -0.081 ± 0.021 | +3.3 | -1.70 | -0.039 ± 0.015 | 0.42 |

Zielgruppe: T-Learner (LightGBM, Merkmale des Bankmodells, 2-fach Cross-Fitting nach Fall) wählt je Fall die Option mit weniger vorhergesagten Abweichungen; Wert per IPW auf zurückgehaltenen Fällen; positiv = weniger Abweichungen als die beste feste Option.

## D. Grobe Obergrenze gegen die Bank (je bewertetem Fall)

| Punkt | echte Bank-Wahlen je Fall (1. Besuch) | Bank wählt Regeloption | konformere Option (RCT) | Bank wählt die schlechtere | Gewinn feste beste Option (D je Fall) | SE | + Zielgruppe (D je Fall) |
|---|---|---|---|---|---|---|---|
| angebot_nachlegen | 0.968 | 0.915 | Regeloption | 0.085 | 0.025 | 0.001 | 0.0 |
| annehmen_bei_konzept | 0.5 | 0.055 | andere | 0.055 | 0.002 | 0.001 | 0.0 |
| annehmen_nach_vervollstaendigung | 0.582 | 0.261 | andere | 0.261 | 0.003 | 0.003 | 0.0 |
| handle_leads | 0.608 | 0.794 | Regeloption | 0.206 | 0.01 | 0.003 | 0.0 |

Bank 0.505 Abweichungen je Fall. Feste beste Option an allen Punkten: −0.040; mit Zielgruppenwahl zusätzlich −0.000 → ≈ 0.465. Effekte stammen aus dem RCT (andere Punkte zufällig, nicht Bank); überlappende Punkteffekte sind nicht additiv (siehe kuenstliche_effekte, 11-23).
