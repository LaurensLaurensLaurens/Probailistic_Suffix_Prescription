# Alignment-Varianten gegen das Bank-Soll-Modell: state-equation A* (GLPK) gegen Dijkstra ohne Heuristik (no_heuristics)

Zeitlimit je Spur 60 s (None = überschritten). Simulierte Spuren: 1132 verschiedene aus cv_olsv (12 Seeds, Bank und Policy). Stressspuren: 600 (verdoppelt, vertauscht, eingefügt, Schleifen wiederholt).

| Satz | Variante | Spuren | Länge max | Zeit Median (s) | P99 (s) | max (s) | Summe (s) | Zeitlimit überschritten |
|---|---|---|---|---|---|---|---|---|
| simuliert | astar | 1132 | 56 | 0.0314 | 0.408 | 1.22 | 71 | 0 |
| simuliert | dijkstra | 1132 | 56 | 0.0044 | 0.073 | 0.09 | 10 | 0 |
| Stress | astar | 600 | 108 | 0.1281 | 2.725 | 5.31 | 198 | 0 |
| Stress | dijkstra | 600 | 108 | 0.0262 | 0.125 | 0.16 | 20 | 0 |

- simuliert: gleiche Abweichungen in 100.00% der 1132 beidseitig gelösten Spuren; größte Differenz 0; mittleres D 2.18.
- Stress: gleiche Abweichungen in 100.00% der 600 beidseitig gelösten Spuren; größte Differenz 0; mittleres D 15.22.
