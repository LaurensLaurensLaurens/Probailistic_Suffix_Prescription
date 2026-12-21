# Hebel 3, Schritt 1: Schrittgewichte mit Zeitbedingung (2026-12-02 09:29)

Trainings-Log 4-fach v3 (127987 Fälle), 486210 Wahlpunkt-Proben, 15144001 Decoder-Schritte. Zeitklasse = Zeit seit Fallbeginn am Eingabe-Event, 8 Quantilklassen je Kontext. C50 = Hebel 2 (Gegenprobe gegen gewichte_C50.csv: max |Δ| 1.8e-15), C50T = mit Zeitklasse. Faktor = mittleres Gewicht der Effekt-Schritte (wie viel stärker sie zählen als ungewichtet).

```
Effekt                            K1         K2         K3        K4  K4 Gegenstück (≥ 0,84 d)
Schritte                  12704.0000 28974.0000 23269.0000 3843.0000                 7369.0000
MI Fallmerkmale (Kontext)     0.1781     0.1031     0.0054    0.0153                    0.0153
MI Zeitklasse (Kontext)       0.3628     0.0977     0.1566    0.1725                    0.1725
Faktor C50                   10.3612     6.2094     0.7976    1.3452                    1.3452
Anteil Verlust C50            0.0087     0.0119     0.0012    0.0003                    0.0007
Faktor C50T                   5.1876     2.2409     1.9038    2.1275                    2.1275
Anteil Verlust C50T           0.0044     0.0043     0.0029    0.0005                    0.0010
```

Verteilung der Gewichte je Schritt (1 % / Median / 99 % / max): C50 0.50 / 0.73 / 5.61 / 10.36; C50T 0.50 / 0.61 / 4.44 / 7.15

## Kontexte mit dem größten Anteil der Zeit-Information
```
                                                                                                  Kontext  Schritte  MI Zeit  MI Fallmerkmale  Gewicht C50  Gewicht C50T
           angebot_nachlegen | O_Sent (mail and online)|complete | nach O_Sent (mail and online)|complete    190479   0.4279           0.0269       1.9915        4.4424
                 angebot_nachlegen | O_Sent (mail and online)|complete | nach W_Call after offers|suspend    239337   0.1539           0.0056       0.8100        1.8823
               angebot_nachlegen | O_Sent (mail and online)|complete | nach W_Call after offers|ate_abort    120646   0.2457           0.0181       1.5027        2.7863
annehmen_nach_vervollstaendigung | W_Complete application|resume | nach O_Sent (mail and online)|complete    138958   0.2090           0.0177       1.4775        2.4648
                          handle_leads | W_Handle leads|withdraw | nach O_Sent (mail and online)|complete     85914   0.3222           0.0070       0.8896        3.3535
             annehmen_bei_konzept | W_Complete application|start | nach O_Sent (mail and online)|complete     80615   0.2722           0.0093       1.0137        2.9392
                         angebot_nachlegen | O_Sent (mail and online)|complete | nach A_Complete|complete    130937   0.1593           0.0735       4.5708        2.5174
                      annehmen_bei_konzept | A_Accepted|complete | nach O_Sent (mail and online)|complete     38523   0.4977           0.0670       4.2071        5.3935
                        angebot_nachlegen | O_Sent (mail and online)|complete | nach O_Cancelled|complete    120213   0.1539           0.0061       0.8350        1.8865
                            annehmen_bei_konzept | A_Accepted|complete | nach W_Call after offers|suspend     62713   0.2815           0.0376       2.5790        3.2650
      annehmen_nach_vervollstaendigung | W_Complete application|resume | nach W_Call after offers|suspend    198186   0.0858           0.0122       1.1763        1.3498
                                handle_leads | W_Handle leads|withdraw | nach W_Call after offers|suspend    107215   0.1551           0.0053       0.7943        1.8900
    annehmen_nach_vervollstaendigung | W_Complete application|resume | nach W_Call after offers|ate_abort     79530   0.2021           0.0107       1.0944        2.3442
                   annehmen_bei_konzept | W_Complete application|start | nach W_Call after offers|suspend     98813   0.1505           0.0102       1.0625        1.8921
          annehmen_nach_vervollstaendigung | A_Accepted|complete | nach O_Sent (mail and online)|complete     54620   0.2618           0.0114       1.1305        2.8676
```

Laufzeit 44 s
