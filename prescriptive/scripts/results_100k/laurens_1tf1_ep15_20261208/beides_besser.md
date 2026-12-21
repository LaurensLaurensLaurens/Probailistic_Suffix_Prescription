# Zeit und Conformance gleichzeitig? (v5, 828 Entscheidungen, RCT-Gruppenwahrheit, je Entscheidung gegen Bank)

```
{
 "entscheidungen": 828,
 "wahrheit_dominanz_anteil": 0.27294685990338163,
 "wahrheit_dominanz_je_punkt": {
  "neues_angebot_beim_nachfassen": 172,
  "channel+angebot_nachlegen": 54
 },
 "orakel_nur_dominanz": {
  "dT": -0.047095014076193355,
  "dD": -0.006161581499460462,
  "eingriffe": 0.27294685990338163
 },
 "modell_dominanz_ohne_rauschtest": {
  "dT": -0.26295056759627494,
  "dD": 0.012416816665011647,
  "eingriffe": 0.34903381642512077
 },
 "modell_dominanz_2se": {
  "dT": -0.010345333489894788,
  "dD": 0.0005705479625714121,
  "eingriffe": 0.01570048309178744
 },
 "modell_dominanz_1se": {
  "dT": -0.1088345617578257,
  "dD": 0.00465443692848863,
  "eingriffe": 0.10990338164251208
 }
}
```

## Wechselkurs λ: minimiere T + λ·D
```
 lambda_tage_je_abw  orakel_dT  orakel_dD  modell_dT  modell_dD  modell_eingriffe
                0.0     -1.971      0.212     -1.137      0.208               1.0
                1.0     -1.966      0.204     -1.110      0.196               1.0
                2.0     -1.793      0.113     -1.075      0.173               1.0
                3.0     -1.793      0.113     -0.976      0.143               1.0
                5.0     -1.793      0.113     -0.807      0.100               1.0
                8.0     -1.288      0.028     -0.606      0.055               1.0
               12.0     -0.186     -0.081     -0.451      0.019               1.0
               20.0     -0.186     -0.081     -0.299     -0.011               1.0
               50.0      0.568     -0.111     -0.104     -0.036               1.0
          1000000.0      0.685     -0.112      0.061     -0.048               1.0
```
