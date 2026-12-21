# Unsicherheit beim Conformance-Ansatz, psp_model_durchlaufzeit_option_learner_k3x4hb_schlank_crn.pkl, 100 Ziehungen je Option (2026-11-23)

Δ = erwartete Abweichungen andere − Regel-Option je Fall; nicht unterscheidbar: |Δ| < 1,96 · SE.

```
                           Punkt                                                                                  Gruppe  Zustände  Δ Mittel  SE Median  ρ Median  nicht unterscheidbar  sicher andere besser  sicher Regel besser  Wahrheit Bank sonst  Wahrheit Regel sonst
               angebot_nachlegen                                              dauer_ab_tage=0.84, nur_erster_besuch=True        90     0.484      0.179     0.346                 0.344                 0.000                0.656                0.392                 0.373
               angebot_nachlegen dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       133    -0.102      0.161     0.358                 0.639                 0.263                0.098               -0.170                -0.235
               angebot_nachlegen                                           dauer_unter_tage=0.84, nur_erster_besuch=True       125     0.749      0.175     0.362                 0.088                 0.000                0.912                1.336                 0.835
            annehmen_bei_konzept                                                                         betrag_ab=11000       101    -0.709      0.236     0.257                 0.218                 0.782                0.000               -0.182                -0.173
            annehmen_bei_konzept                                                                      betrag_unter=11000        80     0.137      0.180     0.313                 0.600                 0.075                0.325                0.324                 0.381
annehmen_nach_vervollstaendigung                                                                                   keine        93    -0.006      0.150     0.462                 0.785                 0.097                0.118                0.078                -0.172
annehmen_nach_vervollstaendigung                                               ziel_in=['Car', 'Existing loan takeover']       127     0.045      0.147     0.485                 0.795                 0.079                0.126                0.033                -0.083
                    handle_leads                                                                      betrag_unter=11000       100     0.015      0.167     0.447                 0.870                 0.050                0.080               -0.246                 0.152
                    handle_leads                                                                                   keine       118     0.468      0.169     0.434                 0.263                 0.000                0.737                0.136                 0.151
```

Gesamt: {'Zustände': 967, 'nicht unterscheidbar': 0.5056876938986556, 'sicher andere besser': 0.14891416752843847, 'sicher Regel besser': 0.3453981385729059, 'SE Median': 0.16796764960292598, 'ρ Median': 0.38568217038291075}
