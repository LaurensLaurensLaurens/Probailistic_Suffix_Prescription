# Rev 04 v5: Niveau-NB q 3 gegen Kontrast-NB δ 0,1 / 0,2 (12 Seeds × 200, gleiche Bank)

| Arm | Zeit gegen Bank (d) | Abw. je Fall | konform (pp) | Policy d / % / D |
|---|---|---|---|---|
| q3 | +2.12 ± 0.39 | +0.375 ± 0.045 | -16.2 ± 0.9 | 20.18 / 29.8 / 1.377 |
| δ0,1 | +1.85 ± 0.64 | +0.008 ± 0.048 | +0.3 ± 1.5 | 20.45 / 46.3 / 1.010 |
| δ0,2 | +0.92 ± 0.55 | +0.158 ± 0.031 | -3.5 ± 0.9 | 21.37 / 42.5 / 1.160 |

Bank je Arm identisch: True {'q3': (22.297944, 1.002083), 'δ0,1': (22.297944, 1.002083), 'δ0,2': (22.297944, 1.002083)}

Gepaart je Seed (Arm A − Arm B, positiv = A schneller bzw. mehr Abweichungen):
- δ0,1 − q3: Zeit -0.27 ± 0.45 d, Abw. -0.366 ± 0.045, konform +16.5 ± 1.5 pp
- δ0,1 − δ0,2: Zeit +0.92 ± 0.47 d, Abw. -0.149 ± 0.040, konform +3.8 ± 1.0 pp
- δ0,2 − q3: Zeit -1.19 ± 0.44 d, Abw. -0.217 ± 0.054, konform +12.7 ± 1.2 pp

Ausgeführte Wahl je Entscheidung (1. Besuch) gegen RCT-Gruppenwahrheit, Mittel gegen Bankziehung:

| Arm | n | ΔT d | ΔD | wahr konformste Option |
|---|---|---|---|---|
| Bank | 7844 | +0.00 | +0.000 | 65% |
| q3 | 7844 | -1.06 | +0.098 | 38% |
| δ0,1 | 7961 | -0.31 | -0.007 | 67% |
| δ0,2 | 7960 | -0.45 | +0.013 | 60% |

Anteil wahr konformste Option je Gruppe (Bank aus q3-Lauf | q3 | δ0,1 | δ0,2), wahre ΔD zwischen Optionen:

- annehmen_bei_konzept       Betrag < 11.000                 94% |  42% |  62% |  43%   (wahre D-Spanne 0.07)
- annehmen_bei_konzept       Betrag >= 11.000                 6% |  17% |  52% |  39%   (wahre D-Spanne 0.36)
- annehmen_nach_vervollstaen < 1 Tag, Auto/Umschuldung       10% |  79% |  87% |  84%   (wahre D-Spanne 0.37)
- annehmen_nach_vervollstaen < 1 Tag, anderer Zweck          91% |  10% |  32% |  22%   (wahre D-Spanne 0.43)
- annehmen_nach_vervollstaen Dauer >= 1 Tag                  89% |   7% |  19% |  12%   (wahre D-Spanne 0.27)
- channel+angebot_nachlegen  < 1,71 Tage, Betrag < 11.000     2% |  59% |  42% |  49%   (wahre D-Spanne 0.33)
- channel+angebot_nachlegen  < 1,71 Tage, Betrag >= 11.000   90% |   9% |  92% |  84%   (wahre D-Spanne 0.47)
- channel+angebot_nachlegen  Dauer >= 1,71 Tage              91% |  26% |  75% |  60%   (wahre D-Spanne 0.55)
- handle_leads               Betrag < 11.000                 21% |  56% |  85% |  76%   (wahre D-Spanne 0.26)
- handle_leads               Betrag >= 11.000                80% |  13% |  30% |  22%   (wahre D-Spanne 0.07)
- neues_angebot_beim_nachfas < 7 Tage, Limit raise           92% |  37% |  99% |  98%   (wahre D-Spanne 0.69)
- neues_angebot_beim_nachfas < 7 Tage, anderer Antragstyp    90% |  53% |  89% |  75%   (wahre D-Spanne 0.22)
- neues_angebot_beim_nachfas Dauer >= 7 Tage                 95% |  48% |  98% |  94%   (wahre D-Spanne 1.23)
