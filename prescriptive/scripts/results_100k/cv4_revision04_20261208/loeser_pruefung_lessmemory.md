# Alignment-Varianten gegen das Bank-Soll-Modell: state-equation A* (GLPK) gegen Dijkstra ohne LP

Zeitlimit je Spur 60 s (None = überschritten). Simulierte Spuren: 1132 verschiedene aus cv_olsv (12 Seeds, Bank und Policy). Stressspuren: 600 (verdoppelt, vertauscht, eingefügt, Schleifen wiederholt).

| Satz | Variante | Spuren | Länge max | Zeit Median (s) | P99 (s) | max (s) | Summe (s) | Zeitlimit überschritten |
|---|---|---|---|---|---|---|---|---|
| simuliert | astar | 1132 | 56 | 0.4273 | 5.809 | 16.86 | 981 | 0 |
| simuliert | dijkstra | 1132 | 56 | 0.0901 | 0.210 | 0.39 | 104 | 0 |
| Stress | astar | 600 | 108 | 1.4881 | 15.656 | 38.61 | 1747 | 0 |
| Stress | dijkstra | 600 | 108 | 0.0133 | 0.049 | 0.07 | 10 | 0 |

- simuliert: gleiche Abweichungen in 99.82% der 1132 beidseitig gelösten Spuren; größte Differenz 2; mittleres D 2.18.
- Stress: gleiche Abweichungen in 100.00% der 600 beidseitig gelösten Spuren; größte Differenz 0; mittleres D 15.22.
