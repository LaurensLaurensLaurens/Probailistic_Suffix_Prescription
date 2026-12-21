# Spielraum der Zuteilung (abdeckung_seed0)

Künstliche Stundensätze. 0 Anfragen mit einem Mitarbeiter außerhalb des Dienstplans ausgelassen. Wenige extrem lange Sessions bestimmen sonst die Kosten, deshalb mehrere Höchstdauern.

**alle Sessions:** 10212 Anfragen, 1418 h Arbeit, 0 weggelassen

| Zuteilung | Kosten € | über Untergrenze | ohne Freien |
| --- | --- | --- | --- |
| Bank (tatsächliche Zuteilung) | 77,316 | +33.01% | 0 |
| zufälliger Freier | 79,391 | +36.58% | 88 |
| billigster Freier | 70,788 | +21.78% | 84 |
| Untergrenze (Belegung ignoriert) | 58,129 | +0.00% | 0 |

**Sessions bis 12 h:** 10209 Anfragen, 846 h Arbeit, 3 weggelassen

| Zuteilung | Kosten € | über Untergrenze | ohne Freien |
| --- | --- | --- | --- |
| Bank (tatsächliche Zuteilung) | 46,423 | +34.91% | 0 |
| zufälliger Freier | 46,514 | +35.17% | 68 |
| billigster Freier | 37,925 | +10.21% | 81 |
| Optimum bei bekannter Zukunft | 36,700 | +6.65% | 0 |
| Untergrenze (Belegung ignoriert) | 34,411 | +0.00% | 0 |

**Sessions bis 4 h:** 10195 Anfragen, 741 h Arbeit, 17 weggelassen

| Zuteilung | Kosten € | über Untergrenze | ohne Freien |
| --- | --- | --- | --- |
| Bank (tatsächliche Zuteilung) | 40,320 | +33.39% | 0 |
| zufälliger Freier | 40,401 | +33.66% | 38 |
| billigster Freier | 33,178 | +9.76% | 69 |
| Optimum bei bekannter Zukunft | 32,352 | +7.03% | 0 |
| Untergrenze (Belegung ignoriert) | 30,227 | +0.00% | 0 |

**Sessions bis 1 h:** 10156 Anfragen, 675 h Arbeit, 56 weggelassen

| Zuteilung | Kosten € | über Untergrenze | ohne Freien |
| --- | --- | --- | --- |
| Bank (tatsächliche Zuteilung) | 36,712 | +33.78% | 0 |
| zufälliger Freier | 36,785 | +34.04% | 49 |
| billigster Freier | 29,937 | +9.09% | 69 |
| Optimum bei bekannter Zukunft | 29,251 | +6.59% | 0 |
| Untergrenze (Belegung ignoriert) | 27,443 | +0.00% | 0 |


# Arbeitszeitgrenze statt Hüllen-Regel

Verhältnis tatsächliche zu vorhergesagter Dauer: 0.19

| | Median | Min | Max |
| --- | --- | --- | --- |
| am P10-Start jemand im Dienst | 0.658 | 0.473 | 0.777 |
| im Startfenster P10–P90 jemand im Dienst | 1 | 0.999 | 1 |
| besetzbar mit Arbeitszeitgrenze | 1 | 0.999 | 1 |
| besetzbar, Dauern auf tatsächliches Mittel verkleinert | 1 | 0.999 | 1 |
| Anfragen bis zur ersten, die nicht in der Karte steht | 2 | 0 | 6 |

Mittelwert Anfragen bis zur ersten unbekannten: 2.00
