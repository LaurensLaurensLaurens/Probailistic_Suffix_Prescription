# Spielraum der Zuteilung (abdeckung_seed1)

Künstliche Stundensätze. 0 Anfragen mit einem Mitarbeiter außerhalb des Dienstplans ausgelassen. Wenige extrem lange Sessions bestimmen sonst die Kosten, deshalb mehrere Höchstdauern.

**alle Sessions:** 10029 Anfragen, 839 h Arbeit, 0 weggelassen

| Zuteilung | Kosten € | über Untergrenze | ohne Freien |
| --- | --- | --- | --- |
| Bank (tatsächliche Zuteilung) | 46,757 | +37.70% | 0 |
| zufälliger Freier | 45,841 | +35.00% | 112 |
| billigster Freier | 38,002 | +11.92% | 118 |
| Untergrenze (Belegung ignoriert) | 33,956 | +0.00% | 0 |

**Sessions bis 12 h:** 10029 Anfragen, 839 h Arbeit, 0 weggelassen

| Zuteilung | Kosten € | über Untergrenze | ohne Freien |
| --- | --- | --- | --- |
| Bank (tatsächliche Zuteilung) | 46,757 | +37.70% | 0 |
| zufälliger Freier | 45,841 | +35.00% | 112 |
| billigster Freier | 38,002 | +11.92% | 118 |
| Optimum bei bekannter Zukunft | 36,598 | +7.78% | 0 |
| Untergrenze (Belegung ignoriert) | 33,956 | +0.00% | 0 |

**Sessions bis 4 h:** 10010 Anfragen, 693 h Arbeit, 19 weggelassen

| Zuteilung | Kosten € | über Untergrenze | ohne Freien |
| --- | --- | --- | --- |
| Bank (tatsächliche Zuteilung) | 38,022 | +35.08% | 0 |
| zufälliger Freier | 37,725 | +34.03% | 115 |
| billigster Freier | 30,904 | +9.79% | 111 |
| Optimum bei bekannter Zukunft | 30,245 | +7.45% | 0 |
| Untergrenze (Belegung ignoriert) | 28,147 | +0.00% | 0 |

**Sessions bis 1 h:** 9987 Anfragen, 658 h Arbeit, 42 weggelassen

| Zuteilung | Kosten € | über Untergrenze | ohne Freien |
| --- | --- | --- | --- |
| Bank (tatsächliche Zuteilung) | 36,074 | +34.89% | 0 |
| zufälliger Freier | 36,077 | +34.90% | 62 |
| billigster Freier | 29,236 | +9.32% | 57 |
| Optimum bei bekannter Zukunft | 28,527 | +6.67% | 0 |
| Untergrenze (Belegung ignoriert) | 26,743 | +0.00% | 0 |


# Arbeitszeitgrenze statt Hüllen-Regel

Verhältnis tatsächliche zu vorhergesagter Dauer: 0.23

| | Median | Min | Max |
| --- | --- | --- | --- |
| am P10-Start jemand im Dienst | 0.67 | 0.416 | 0.769 |
| im Startfenster P10–P90 jemand im Dienst | 1 | 1 | 1 |
| besetzbar mit Arbeitszeitgrenze | 1 | 1 | 1 |
| besetzbar, Dauern auf tatsächliches Mittel verkleinert | 1 | 1 | 1 |
| Anfragen bis zur ersten, die nicht in der Karte steht | 1 | 0 | 9 |

Mittelwert Anfragen bis zur ersten unbekannten: 2.00
