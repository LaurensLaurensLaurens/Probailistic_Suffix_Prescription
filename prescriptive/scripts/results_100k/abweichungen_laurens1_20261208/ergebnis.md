# Abweichungszahl der Laurens-1-Suffixe (2026-12-08)

Messung messung.py (ep20, dieselben 10 Entscheidungen wie zeitausreisser_laurens1_20261208, eine Decoder-Maske je
Entscheidung, Horizont 100, D = Abweichungen von Präfix + Suffix gegen BPIC17_ToBe_angepasst). Zahlen: ergebnis.json.

| beobachtete Option | ohne Regeln | mit Übergangsregeln | echte Fälle |
|---|---|---|---|
| Abweichungen je Fall (Mittel) | 5,08 | 3,79 | 1,20 |
| Anteil konform | 3,1 % | 5,7 % | 40 % |
| Median Restzeit | 17,6 d | 17,3 d | – |

- Das Modell zieht Angebotsereignisse oft in falscher Reihenfolge oder Anzahl (O_Created nach O_Sent, A_Complete doppelt,
  O_Create Offer ohne passenden Ablauf, O_Cancelled zu viel / A_Cancelled fehlt). Häufigste Alignment-Züge je Suffix
  ohne Regeln: Log-Zug O_Create Offer 0,91, O_Created 0,45, O_Cancelled 0,38; Modell-Zug O_Sent (online only) 0,28,
  A_Cancelled 0,26.
- Übergangsregeln (nur im v5-RCT-Log beobachtete Paare Aktivität|Lifecycle und Fallenden, uebergangsregeln.json) senken D nur
  um 1,3; der Rest sind Fehler über mehrere Schritte (Zählen, Zusammenhang Angebot ↔ Abbruch), die Paarregeln nicht sehen.
- Validierung ep20 (online_200_ep20_q80_20261206_1228/validation_metrics.json): vorhergesagte Konform-Wahrscheinlichkeit
  1,8 % bei beobachteten 30 % (Klasse 0–0,1), 15 % bei 60 % (0,1–0,2).
- Folge für die CV/ERM-Policy: V_D liegt bei 3–9, die Grenze V_D ≤ 2 wird praktisch nie erreicht → immer „Abweichungen
  minimieren“, die Restzeit zählt nicht (Probelauf cv_smoke_20261208: 10 von 10 Entscheidungen).
