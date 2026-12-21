# Teacher-Forcing-Probe nachlegen, K3 / K4 (2026-11-30 10:53)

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
v3zdms     0.983        0.850     0.546
v3zsw0     0.989        0.908     0.643
v3zsi      0.981        0.860     0.605
sw0sv      0.970        0.877     0.655
```

C: P(O_Created|complete) direkt nach der Option (Log: Anteil O_Created direkt danach)
```
        < 0,84 d  0,84–1,71 d  ≥ 1,71 d
Log        0.000        0.000     0.000
v3zdms     0.001        0.001     0.000
v3zsw0     0.001        0.001     0.000
v3zsi      0.001        0.001     0.000
sw0sv      0.000        0.000     0.000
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
v3zdms     0.996        0.987     0.932
v3zsw0     0.994        0.993     0.941
v3zsi      0.990        0.992     0.954
sw0sv      0.991        0.996     0.994
```

C: P(O_Created|complete) direkt nach der Option (Log: Anteil O_Created direkt danach)
```
        < 0,84 d  0,84–1,71 d  ≥ 1,71 d
Log        0.372        1.000     1.000
v3zdms     0.729        0.834     0.920
v3zsw0     0.737        0.842     0.922
v3zsi      0.764        0.869     0.930
sw0sv      0.658        0.858     0.917
```

Plausibilität: mittlere P(wahres nächstes Event) v3zdms 0.875, v3zsw0 0.881, v3zsi 0.878, sw0sv 0.906

Laufzeit 1538 s
