# Teacher Forcing bis zum ersten A_Complete an konzept – k3x4sw0, k3x4sw0b (2026-11-24 23:51)

Bank-Läufe (Simulator v3), erste Besuche, Bank-Option; wahre Fortsetzung nach der Option bis einschließlich zum ersten A_Complete erzwungen, 10 Ziehungen je Fall. P_AC_naechstes: Softmax der mittleren Logits für A_Complete als nächstes Event (ohne Logit-Rauschen, Mittel über Dropout-Masken); gezogen: mit Rauschen und Übergangsregeln; wahr: Bank-Lauf. validate_fehlt: kein W_Validate application im freien Rest. Effekt v3: vervollständigen & < 11k → 30 % A_Complete doppelt (+1 ms, also direkt danach); annehmen & ≥ 11k → 40 % W_Validate ausgelassen.

```
                      option gruppe   huelle  Faelle  P_AC_naechstes  gezogen_AC_naechstes  wahr_AC_naechstes  validate_fehlt_gezogen  validate_fehlt_wahr
         A_Accepted|complete  < 11k  k3x4sw0     120           0.002                 0.001              0.000                   0.280                0.267
         A_Accepted|complete  < 11k k3x4sw0b     120           0.003                 0.001              0.000                   0.316                0.267
         A_Accepted|complete  ≥ 11k  k3x4sw0     120           0.002                 0.001              0.000                   0.356                0.708
         A_Accepted|complete  ≥ 11k k3x4sw0b     120           0.003                 0.001              0.000                   0.348                0.708
W_Complete application|start  < 11k  k3x4sw0     120           0.236                 0.246              0.275                   0.163                0.333
W_Complete application|start  < 11k k3x4sw0b     120           0.236                 0.246              0.275                   0.163                0.333
W_Complete application|start  ≥ 11k  k3x4sw0     120           0.094                 0.096              0.000                   0.160                0.167
W_Complete application|start  ≥ 11k k3x4sw0b     120           0.094                 0.096              0.000                   0.160                0.167
```

Laufzeit 324 s
