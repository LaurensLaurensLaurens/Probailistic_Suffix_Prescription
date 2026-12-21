# Unsicherheit beim Conformance-Ansatz, psp_model_durchlaufzeit_option_learner_simv3_schlank_crn.pkl, 100 Ziehungen je Option (2026-11-23)

Δ = erwartete Abweichungen andere − Regel-Option je Fall; nicht unterscheidbar: |Δ| < 1,96 · SE.

```
                           Punkt                                                                                  Gruppe  Zustände  Δ Mittel  SE Median  ρ Median  nicht unterscheidbar  sicher andere besser  sicher Regel besser  Wahrheit Bank sonst  Wahrheit Regel sonst
               angebot_nachlegen                                              dauer_ab_tage=0.84, nur_erster_besuch=True        90     0.325      0.148     0.407                 0.400                 0.000                0.600                0.392                 0.373
               angebot_nachlegen dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       133    -0.143      0.154     0.400                 0.744                 0.248                0.008               -0.170                -0.235
               angebot_nachlegen                                           dauer_unter_tage=0.84, nur_erster_besuch=True       125     0.608      0.141     0.421                 0.040                 0.000                0.960                1.336                 0.835
            annehmen_bei_konzept                                                                         betrag_ab=11000       101     0.178      0.158     0.355                 0.762                 0.000                0.238               -0.182                -0.173
            annehmen_bei_konzept                                                                      betrag_unter=11000        80     0.178      0.159     0.356                 0.712                 0.012                0.275                0.324                 0.381
annehmen_nach_vervollstaendigung                                                                                   keine        93     0.117      0.128     0.525                 0.763                 0.032                0.204                0.078                -0.172
annehmen_nach_vervollstaendigung                                               ziel_in=['Car', 'Existing loan takeover']       127     0.076      0.131     0.537                 0.843                 0.016                0.142                0.033                -0.083
                    handle_leads                                                                      betrag_unter=11000       100    -0.231      0.161     0.388                 0.600                 0.400                0.000               -0.246                 0.152
                    handle_leads                                                                                   keine       118    -0.086      0.156     0.432                 0.890                 0.110                0.000                0.136                 0.151
```

Gesamt: {'Zustände': 967, 'nicht unterscheidbar': 0.6380558428128231, 'sicher andere besser': 0.09513960703205791, 'sicher Regel besser': 0.26680455015511895, 'SE Median': 0.14749079752152455, 'ρ Median': 0.4282283471193563}
