# Teacher-Forcing-Probe nachlegen, K3 / K4 (2026-12-02 20:02)

Erste Besuche von angebot_nachlegen in den Bank-Läufen v3 (nicht im Training), Option der Bank, wahrer Rest Schritt für Schritt zurück ins Netz. Wahrheit v3: K3 senden & ≥ 1,71 d → W_Call after offers in 50 % ausgelassen (W dort ≈ halb so groß); K4 weiteres Angebot & < 0,84 d → O_Created in 60 % vertauscht (C dort ≈ 0,4). Mittel über 8 Dropout-Durchläufe. sw0sv: Netz je Option.

## nach senden

Fälle je Gruppe
```
                                                      < 0,84 d                      0,84–1,71 d                          ≥ 1,71 d
Fälle                                                     1075                              637                               417
mit W_Call                                                1074                              637                               222
W_Call fehlt (Log)                                       0.001                            0.000                             0.468
Abweichung angewandt (Anteil)                            0.000                            0.000                             0.465
Vorgänger                      W_Complete application|complete  W_Complete application|complete  W_Complete application|ate_abort
```

W: P(W_Call after offers) an der Stelle des ersten W_Call (Log: Übergang vom häufigsten Vorgänger)
```
        < 0,84 d  0,84–1,71 d  ≥ 1,71 d
Log        1.000        1.000     0.541
v3zsgk     0.962        0.794     0.565
v3zsgc     0.980        0.879     0.681
v3zsgb     0.966        0.848     0.677
```

C: P(O_Created|complete) direkt nach der Option (Log: Anteil O_Created direkt danach)
```
        < 0,84 d  0,84–1,71 d  ≥ 1,71 d
Log        0.000        0.000     0.000
v3zsgk     0.001        0.001     0.000
v3zsgc     0.000        0.000     0.000
v3zsgb     0.000        0.000     0.000
```

## nach weiteres Angebot

Fälle je Gruppe
```
                                                      < 0,84 d                      0,84–1,71 d                          ≥ 1,71 d
Fälle                                                       86                               70                                45
mit W_Call                                                  86                               70                                45
W_Call fehlt (Log)                                       0.000                            0.000                             0.000
Abweichung angewandt (Anteil)                            0.628                            0.000                             0.000
Vorgänger                      W_Complete application|complete  W_Complete application|complete  W_Complete application|ate_abort
```

W: P(W_Call after offers) an der Stelle des ersten W_Call (Log: Übergang vom häufigsten Vorgänger)
```
        < 0,84 d  0,84–1,71 d  ≥ 1,71 d
Log        1.000        1.000     1.000
v3zsgk     0.970        0.981     0.947
v3zsgc     0.997        0.997     0.982
v3zsgb     0.995        0.994     0.977
```

C: P(O_Created|complete) direkt nach der Option (Log: Anteil O_Created direkt danach)
```
        < 0,84 d  0,84–1,71 d  ≥ 1,71 d
Log        0.372        1.000     1.000
v3zsgk     0.782        0.889     0.923
v3zsgc     0.629        0.846     0.911
v3zsgb     0.511        0.802     0.897
```

Plausibilität: mittlere P(wahres nächstes Event) v3zsgk 0.873, v3zsgc 0.888, v3zsgb 0.884

Laufzeit 1175 s
