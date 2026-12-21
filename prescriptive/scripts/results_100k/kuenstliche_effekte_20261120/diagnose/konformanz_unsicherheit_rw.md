# Unsicherheit beim Conformance-Ansatz, psp_model_durchlaufzeit_option_learner_k3x4rw_schlank_crn.pkl, 100 Ziehungen je Option (2026-11-23)

Δ = erwartete Abweichungen andere − Regel-Option je Fall; nicht unterscheidbar: |Δ| < 1,96 · SE.

```
                           Punkt                                                                                  Gruppe  Zustände  Δ Mittel  SE Median  ρ Median  nicht unterscheidbar  sicher andere besser  sicher Regel besser  Wahrheit Bank sonst  Wahrheit Regel sonst
               angebot_nachlegen                                              dauer_ab_tage=0.84, nur_erster_besuch=True        90     0.258      0.162     0.363                 0.678                 0.000                0.322                0.392                 0.373
               angebot_nachlegen dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       133    -0.135      0.166     0.338                 0.782                 0.211                0.008               -0.170                -0.235
               angebot_nachlegen                                           dauer_unter_tage=0.84, nur_erster_besuch=True       125     0.524      0.158     0.383                 0.248                 0.000                0.752                1.336                 0.835
            annehmen_bei_konzept                                                                         betrag_ab=11000       101    -0.207      0.202     0.252                 0.693                 0.257                0.050               -0.182                -0.173
            annehmen_bei_konzept                                                                      betrag_unter=11000        80     0.363      0.180     0.332                 0.400                 0.025                0.575                0.324                 0.381
annehmen_nach_vervollstaendigung                                                                                   keine        93    -0.054      0.157     0.442                 0.839                 0.108                0.054                0.078                -0.172
annehmen_nach_vervollstaendigung                                               ziel_in=['Car', 'Existing loan takeover']       127     0.103      0.172     0.406                 0.787                 0.039                0.173                0.033                -0.083
                    handle_leads                                                                      betrag_unter=11000       100     0.097      0.164     0.452                 0.850                 0.000                0.150               -0.246                 0.152
                    handle_leads                                                                                   keine       118     0.216      0.172     0.430                 0.686                 0.008                0.305                0.136                 0.151
```

Gesamt: {'Zustände': 967, 'nicht unterscheidbar': 0.6639089968976215, 'sicher andere besser': 0.07445708376421924, 'sicher Regel besser': 0.26163391933815927, 'SE Median': 0.1695478240687997, 'ρ Median': 0.3814634752188919}
