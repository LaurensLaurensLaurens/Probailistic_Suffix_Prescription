# Batch-Besetzung „Nachfassen nach Extra-Angebot“ (ZZ-TF1-Proben nachgebaut, 2026-12-02)

- Trainingsfälle 20,482, Grundproben 783,882 (Training: 782,630), mit Wahlpunkt-Kopien 934,885 (davon nachlegen-Kopien 39,706, sonstige aufgefüllt 111,297).
- senden: 12,525 Fälle mit Phase (Nachfassen → Validierung), Phase im Mittel 7.6 Schritte; 290,103 Proben je Epoche mit Phase im Fenster = 23.2 Proben je Fall (Median 22), 1,915,112 Phasen-Schritte je Epoche = 153 je Fall.
- extra: 1,306 Fälle mit Phase (Nachfassen → Validierung), Phase im Mittel 8.5 Schritte; 36,070 Proben je Epoche mit Phase im Fenster = 27.6 Proben je Fall (Median 27), 270,990 Phasen-Schritte je Epoche = 207 je Fall.
- Echter Log (Trainingsfälle, nicht randomisiert): Nachfassen bis Validierung extra 11.32 d (SD 7.61, Median 8.92), senden 9.69 d (SD 6.75, Median 7.70); Differenz +1.63 ± 0.22 d (Simulator-Wahrheit RCT +1,92).
- Nachlegen-Fälle ohne Phase (keine Validierung nach dem Nachfassen o. Ä.): senden 5,199, extra 823.

## Batchgröße 256 (10,956 Batches über 3 Epochen)

| Größe je Batch | Mittel | 5 % | Median | 95 % | Anteil Batches mit 0 | Anteil ≤ 2 |
|---|---|---|---|---|---|---|
| proben_senden | 79.4 | 67 | 79 | 92 | 0.0% | 0.0% |
| faelle_senden | 79.2 | 67 | 79 | 91 | 0.0% | 0.0% |
| proben_extra | 9.9 | 5 | 10 | 15 | 0.0% | 0.3% |
| faelle_extra | 9.8 | 5 | 10 | 15 | 0.0% | 0.3% |
| schritte_senden | 524.4 | 435 | 523 | 617 | 0.0% | 0.0% |
| schritte_extra | 74.2 | 35 | 72 | 121 | 0.0% | 0.0% |

Extra-Proben im selben Batch aus einem schon vertretenen Fall: 0.4%; senden: 0.3%.

## Batchgröße 512 (5,478 Batches über 3 Epochen)

| Größe je Batch | Mittel | 5 % | Median | 95 % | Anteil Batches mit 0 | Anteil ≤ 2 |
|---|---|---|---|---|---|---|
| proben_senden | 158.9 | 142 | 159 | 176 | 0.0% | 0.0% |
| faelle_senden | 157.9 | 141 | 158 | 175 | 0.0% | 0.0% |
| proben_extra | 19.8 | 13 | 20 | 27 | 0.0% | 0.0% |
| faelle_extra | 19.6 | 13 | 19 | 27 | 0.0% | 0.0% |
| schritte_senden | 1048.8 | 925 | 1049 | 1177 | 0.0% | 0.0% |
| schritte_extra | 148.4 | 92 | 146 | 213 | 0.0% | 0.0% |

Extra-Proben im selben Batch aus einem schon vertretenen Fall: 0.7%; senden: 0.6%.
