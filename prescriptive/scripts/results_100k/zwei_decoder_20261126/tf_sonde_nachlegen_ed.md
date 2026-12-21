# Teacher-Forcing-Probe nachlegen, K3 / K4 (2026-12-02 07:58)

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
v3ze0      0.933        0.769     0.587
v3zd       0.983        0.850     0.546
v3ze75     0.957        0.774     0.515
```

C: P(O_Created|complete) direkt nach der Option (Log: Anteil O_Created direkt danach)
```
        < 0,84 d  0,84–1,71 d  ≥ 1,71 d
Log        0.000        0.000     0.000
v3ze0      0.000        0.000     0.000
v3zd       0.001        0.001     0.000
v3ze75     0.001        0.001     0.001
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
v3ze0      0.988        0.975     0.906
v3zd       0.996        0.987     0.932
v3ze75     0.990        0.949     0.851
```

C: P(O_Created|complete) direkt nach der Option (Log: Anteil O_Created direkt danach)
```
        < 0,84 d  0,84–1,71 d  ≥ 1,71 d
Log        0.372        1.000     1.000
v3ze0      0.774        0.880     0.931
v3zd       0.729        0.834     0.920
v3ze75     0.779        0.863     0.939
```

Plausibilität: mittlere P(wahres nächstes Event) v3ze0 0.870, v3zd 0.875, v3ze75 0.862

Laufzeit 1151 s
