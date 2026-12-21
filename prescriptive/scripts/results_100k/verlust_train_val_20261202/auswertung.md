# ZZ-TF1: Trainings- vs. Validierungsverlust je Epoche, getrennt nach Event und Zeit (2026-12-02)

Frage des Nutzers: Trifft das LSTM die Zeiten der Trainingsfälle immer genauer, während seine Zeitprognosen auf neuen Fällen schlechter
werden? (Erster Prüfpunkt vor Änderungen an Batchgröße oder Lernrate.)

Skript `verlust_train_val.py`, Zahlen `verlust_je_fall_{tf,frei}.csv`, `verlust_train_val_{tf,frei}.csv`, Tabellen `tabellen.md`.

## Aufbau

- Checkpoints ZZ-TF1 Ep. 3 / 6 / 9 / 12 / 15 (Ep. 1 ist nicht gespeichert).
- Drei Fallmengen je 1.500 Fälle: **Training** (trainiert), **Validierung** (die Validierungsfälle des Trainers) und **Test** (test_cases).
  Den Split Training/Validierung (20.482 / 4.726 Fälle) habe ich wie in PSPModel.fit nachgebaut. Er ist exakt: Mittel und Zeilenzahl
  (2.011.550) aller Skalierer stimmen mit dem gespeicherten Modell überein.
- Je Fall ein zufälliger Schnitt, Ziel = die nächsten 10 echten Events. Für alle Checkpoints dieselben Fälle, also gepaart.
- Zwei Modi:
  - **tf**: net.train() + Teacher Forcing 1, so wie der Trainingsverlust gerechnet wird. Mittel über 3 Dropout-Durchgänge.
  - **frei**: net.eval(). Das Modell nimmt dann immer den Validierungszweig (`dropout_uncertainty_model.py`, forward,
    `if validation:`), läuft also frei mit argmax-Rückkopplung und ignoriert die TF-Quote. Genau das ist der
    Validierungsverlust des Trainers, auch in TF1-Läufen.

## Ergebnis

**Unter Teacher Forcing 1 werden alle drei Mengen von Ep. 3 bis 15 gleich viel besser, es gibt keine Überanpassung.**

| Ep. 3 → 15, gepaart | Training | Validierung | Test |
|---|---|---|---|
| Event-CE | −0,064 ± 0,003 | −0,065 ± 0,003 | −0,062 ± 0,003 |
| Event-Treffer | +0,017 | +0,018 | +0,018 |
| Fallzeit-MAE (Tage) | −0,092 ± 0,013 | −0,076 ± 0,009 | −0,078 ± 0,010 |
| Abstand-MAE (Tage) | −0,010 ± 0,002 | −0,011 ± 0,002 | −0,012 ± 0,002 |
| Abstand-MSE | −0,067 ± 0,009 | −0,070 ± 0,009 | −0,062 ± 0,008 |

Stand Ep. 15, Training gegen Test: Event-CE 0,331 / 0,328, Fallzeit-MAE 0,72 / 0,71 d, Abstand-MAE 0,523 / 0,513 d. Die Lücke ist
also ≈ 0, Test ist sogar minimal besser. Die Validierungsfälle haben beim Abstand schon ab Ep. 3 einen höheren MAE (0,59 gegen 0,53).
Das liegt an der Zusammensetzung der Stichprobe und ist kein Epochen-Effekt. Ab Ep. 9 flacht der Gewinn ab.

Randnotiz: Die Log-Varianz der Abstände sinkt um 1,4 (σ etwa halbiert), der MAE nur um 2 %. Das Netz wird bei den Abständen also
deutlich sicherer, ohne viel genauer zu werden. Der attenuierte Abstandsverlust auf den Validierungsfällen bleibt flach
(−0,009 ± 0,047), auf Training und Test sinkt er (−0,072 / −0,047). Das ist ein möglicher Hinweis auf zu kleine σ bei Ausreißern,
aber nicht signifikant.

**Frei laufend (= Validierungsverlust des Trainers) steigt die Event-CE auf allen drei Mengen gleich: +0,84 ± 0,05.** Die
Treffer steigen dabei leicht (+0,026): Die Logits werden schärfer, deshalb kosten falsche Positionen mehr. Die Zeit ändert sich kaum:
Fallzeit-MAE +0,04 / +0,035 / +0,09 d (± 0,03), Abstand-MAE unverändert.

## Folgerung

- Der steigende Validierungsverlust in den TF1-Läufen ist **keine Überanpassung**. Er misst greedy frei laufende Vorhersagen, die
  gegen die echte Folge Position für Position verglichen werden, und steigt auf Trainingsfällen genauso.
- Die Deutung vom 12-02 15:30 („gleiche TF-Quote“, „fertige Modelle = schlechteste Val-Epoche“ als Problem) ist damit korrigiert.
- Batchgröße und Lernrate lassen sich von dieser Seite nicht begründen: Training und neue Fälle laufen parallel. Der Trainer-
  Validierungsverlust taugt nicht zur Wahl von Checkpoints für TF1-Modelle.
