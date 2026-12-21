# Ziehungsrauschen und Bestandteile der Länge (ziehungen_split_psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsg_crn.pkl, 2026-12-01 18:59)

1600 Zustände (Auswahl suffixguete_v3), je Zustand zwei Sätze zu 50 Ziehungen.

Vergleich (vorhersagbarkeit.csv, Auswahl 1600): GB A+B r innerhalb Länge 0.110, GB A 0.117

## 1. Ziehungsrauschen
```
      Ziel                   Teil  Split-Half r (je 50)  Reliabilität 100 Ziehungen  SD Fallmittel (100)  SD Signal (geschätzt)  r(Mittel 100, echt)  r ohne Ziehungsrauschen  SD je Zustand (Ziehungen)  SD echt innerhalb
    laenge                 gesamt                 0.687                       0.815                4.606                  4.158                0.146                    0.162                     19.612             18.945
    laenge innerhalb Punkt×Option                 0.379                       0.550                2.951                  2.188                0.047                    0.063                     19.612             18.673
restzeit_d                 gesamt                 0.320                       0.485                2.337                  1.628                0.023                    0.033                     16.613             13.382
restzeit_d innerhalb Punkt×Option                 0.212                       0.349                2.077                  1.228               -0.014                   -0.023                     16.613             13.300
```

## 2. Bestandteile (Anzahl je Aktivität im Suffix nach der Option)
```
              Aktivität  Mittel gezogen  Mittel echt  Anteil Fälle >0 gezogen  Anteil Fälle >0 echt  r innerhalb  Reliabilität  r ohne Rauschen
 W_Validate application           9.268        8.305                    0.767                 0.706        0.067         0.641            0.083
W_Call incomplete files           5.509        5.189                    0.450                 0.423       -0.015         0.406           -0.023
           A_Incomplete           0.663        0.604                    0.446                 0.422        0.029         0.486            0.042
    W_Call after offers           5.158        5.886                    0.793                 0.901        0.145         0.753            0.168
         O_Create Offer           1.135        1.115                    0.805                 0.810        0.034         0.252            0.068
            A_Cancelled           0.315        0.321                    0.293                 0.321        0.120         0.571            0.159
              A_Pending           0.657        0.598                    0.656                 0.598        0.130         0.555            0.174
               A_Denied           0.085        0.078                    0.085                 0.078        0.002         0.036            0.010
```

## 3. Schleifen im Simulator (ganze Fälle des 4-fachen v3-Logs)
P(≥k+1 | ≥k): Wahrscheinlichkeit einer weiteren Runde nach k Runden. Gleich bleibend = gedächtnislos.
```
                                    Runde  Mittel    SD  Anteil 0  P(≥1 | ≥0)  P(≥2 | ≥1)  P(≥3 | ≥2)  P(≥4 | ≥3)  P(≥5 | ≥4)  P(≥6 | ≥5)  P(≥7 | ≥6)  Anteil an Var(Fall-Länge)
        Validate-Sitzungen (start/resume)   3.455 4.580     0.299       0.701       0.762       0.789       0.815       0.810       0.808       0.806                      0.179
                             A_Incomplete   0.644 0.970     0.579       0.421       0.341       0.337       0.371       0.395       0.453       0.472                      0.039
Incomplete-files-Sitzungen (start/resume)   2.128 3.735     0.579       0.421       0.950       0.723       0.748       0.756       0.775       0.785                      0.146
```
