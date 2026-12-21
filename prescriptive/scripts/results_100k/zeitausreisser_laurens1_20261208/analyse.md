# Zeitausreißer Laurens-1 ep20 – Herkunft (2026-12-08 01:23)

Messung: messung.py (ep20, Checkpoint/Katalog/Masken per_suffix des Laufs online_200_ep20_q80_20261206_1228, Horizont 512),
10 Entscheidungen der Kalibrierung (2 je Punkt), 22 Optionen × 300 Suffixe = 6 600. Zahlen: analyse.json, Vergleich: referenz.json
(v5-RCT-Log 60k, erster Besuch je Entscheidungspunkt).

- Kontrolle: Median T je Option neu vs. gespeichert passt (z. B. 15,0/15,7, 18,6/18,0; Unterschiede im Rahmen des Ziehungsrauschens).
- Ereignispfad realistisch: Suffixlänge Median 32 (echt 34), Q99 99 (echt 112), > 100 Events 0,9 % (echt 1,7 %); alle Suffixe enden.
  → Keine Schleifen; Horizont 100 ändert an den Ausreißern nichts (99,7 % der T > 100 d bleiben darüber).
- Ausreißer kommen aus einzelnen Zeitabständen: bei T > 100 d trägt in 93 % ein einziger Abstand mehr als die Hälfte; ohne ihn liegen
  97 % unter 100 d. Größter Abstand Median 122 d, Max 943 d (echt: größter Abstand überhaupt 119 d).
- Fast immer vor A_Cancelled (228 von 303 Suffixen mit T > 100 d): gezogen 28,7 % der Abstände vor A_Cancelled > 30 d bis 943 d,
  echt 11,3 % > 30 d, Max 58 d (30-Tage-Frist, Abstand zweigipflig: kurz oder ~30 d). Bekanntes Muster der normalverteilten Zeit:
  σ deckt beide Gipfel ab und zieht weit darüber hinaus.
- Deckel je Event-Typ beim größten Abstand im Training (A_Cancelled 58 d): T Q99 91 / Q99,9 137 / Max 273 d (echt 71 / 109 / 188),
  Mittel 24,0 d (echt 22,6; ungedeckelt 29,4); ERM-Aufschlag (γ 0,2, s 22,6) Median 2,2 d, Q90 2,5 d statt 23,1 / 119,6 d.
