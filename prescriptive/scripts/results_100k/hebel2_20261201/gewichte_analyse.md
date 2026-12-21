# Hebel 2, Schritt 1: Gewichte der Decoder-Schritte (2026-12-01 06:19)

Trainings-Log 4-fach v3 (127987 Fälle), 486210 Wahlpunkt-Proben, 15144001 Decoder-Schritte. Schemata: U gleich, A H(nächstes | voriges), B H(nächstes | Punkt, Option, voriges), C Σ I(nächstes; Fallmerkmal | Punkt, Option, voriges). Gewichte auf Mittel 1 normiert. Faktor = mittleres Gewicht der Effekt-Schritte (wie viel stärker sie zählen als heute).

K3-Kontext: erster Schritt nach W_Complete application|ate_abort.

```
Effekt                     K1  K1 Gegenstück (< 11k)        K2        K3       K4
Schritte            12704.000              17572.000 28974.000 23269.000 3843.000
Anteil Schritte (U)     0.001                  0.001     0.002     0.002    0.000
Rate A_Validating       0.143                  0.000       NaN       NaN      NaN
Faktor U                1.000                  1.000     1.000     1.000    1.000
Anteil Verlust U        0.001                  0.001     0.002     0.002    0.000
Faktor A                1.037                  1.037     1.552     0.949    0.116
Anteil Verlust A        0.001                  0.001     0.003     0.001    0.000
Faktor B                1.419                  1.419     1.880     0.919    0.678
Anteil Verlust B        0.001                  0.002     0.004     0.001    0.000
Faktor C               19.722                 19.722    11.419     0.595    1.690
Anteil Verlust C        0.017                  0.023     0.022     0.001    0.000
Faktor C50             10.361                 10.361     6.209     0.798    1.345
Anteil Verlust C50      0.009                  0.012     0.012     0.001    0.000
Rate A_Complete           NaN                    NaN     0.301       NaN      NaN
Rate W_Call               NaN                    NaN       NaN     0.498      NaN
Rate O_Created            NaN                    NaN       NaN       NaN    0.399
```

Anteil Schritte mit Gewicht < 0,05: U 0.000, A 0.103, B 0.121, C 0.096, C50 0.000

## Größte Kontexte nach Gewichtsanteil, Schema B
```
                                                                                                  Kontext  Anteil Gewicht  Schritte  Wert
           angebot_nachlegen | O_Sent (mail and online)|complete | nach O_Sent (mail and online)|complete           0.040    190479 1.974
              angebot_nachlegen | O_Sent (mail and online)|complete | nach W_Validate application|suspend           0.034    401583 0.800
                 angebot_nachlegen | O_Sent (mail and online)|complete | nach W_Call after offers|suspend           0.031    239337 1.222
             angebot_nachlegen | O_Sent (mail and online)|complete | nach W_Call incomplete files|suspend           0.026    284533 0.870
               angebot_nachlegen | O_Sent (mail and online)|complete | nach W_Validate application|resume           0.024    308375 0.754
      annehmen_nach_vervollstaendigung | W_Complete application|resume | nach W_Call after offers|suspend           0.024    198186 1.151
   annehmen_nach_vervollstaendigung | W_Complete application|resume | nach W_Validate application|suspend           0.023    290159 0.759
annehmen_nach_vervollstaendigung | W_Complete application|resume | nach O_Sent (mail and online)|complete           0.023    138958 1.580
    annehmen_nach_vervollstaendigung | W_Complete application|resume | nach W_Complete application|resume           0.021    258210 0.768
                        angebot_nachlegen | O_Sent (mail and online)|complete | nach O_Cancelled|complete           0.019    120213 1.478
                       angebot_nachlegen | O_Sent (mail and online)|complete | nach A_Validating|complete           0.018    177081 0.984
    annehmen_nach_vervollstaendigung | W_Complete application|resume | nach W_Validate application|resume           0.018    226566 0.749
```

## Größte Kontexte nach Gewichtsanteil, Schema C
```
                                                                                                  Kontext  Anteil Gewicht  Schritte  Wert
                         angebot_nachlegen | O_Sent (mail and online)|complete | nach A_Complete|complete           0.070    130937 0.074
              annehmen_nach_vervollstaendigung | W_Complete application|resume | nach A_Complete|complete           0.057    114975 0.068
                           annehmen_bei_konzept | W_Complete application|start | nach A_Complete|complete           0.052     68901 0.103
                                        handle_leads | W_Handle leads|withdraw | nach A_Complete|complete           0.049     73140 0.092
                          annehmen_bei_konzept | A_Accepted|complete | nach W_Call after offers|ate_abort           0.039     30318 0.178
           angebot_nachlegen | O_Sent (mail and online)|complete | nach O_Sent (mail and online)|complete           0.038    190479 0.027
                        annehmen_nach_vervollstaendigung | A_Accepted|complete | nach A_Complete|complete           0.027     45787 0.081
              angebot_nachlegen | O_Sent (mail and online)|complete | nach W_Validate application|suspend           0.025    401583 0.009
   annehmen_nach_vervollstaendigung | W_Complete application|resume | nach W_Validate application|suspend           0.022    290159 0.010
                                    annehmen_bei_konzept | A_Accepted|complete | nach O_Returned|complete           0.019     17917 0.144
                      annehmen_bei_konzept | A_Accepted|complete | nach O_Sent (mail and online)|complete           0.019     38523 0.067
annehmen_nach_vervollstaendigung | W_Complete application|resume | nach O_Sent (mail and online)|complete           0.018    138958 0.018
```

Laufzeit 11 s
