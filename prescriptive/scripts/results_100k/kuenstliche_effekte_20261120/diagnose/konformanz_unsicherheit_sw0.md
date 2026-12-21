# Unsicherheit beim Conformance-Ansatz, psp_model_durchlaufzeit_option_learner_k3x4sw0_schlank_crn.pkl, 100 Ziehungen je Option (2026-11-23)

Δ = erwartete Abweichungen andere − Regel-Option je Fall; nicht unterscheidbar: |Δ| < 1,96 · SE.

```
                           Punkt                                                                                  Gruppe  Zustände  Δ Mittel  SE Median  ρ Median  nicht unterscheidbar  sicher andere besser  sicher Regel besser  Wahrheit Bank sonst  Wahrheit Regel sonst
               angebot_nachlegen                                              dauer_ab_tage=0.84, nur_erster_besuch=True        90     0.258      0.162     0.363                 0.678                 0.000                0.322                0.392                 0.373
               angebot_nachlegen dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       133    -0.135      0.166     0.338                 0.782                 0.211                0.008               -0.170                -0.235
               angebot_nachlegen                                           dauer_unter_tage=0.84, nur_erster_besuch=True       125     0.524      0.158     0.383                 0.248                 0.000                0.752                1.336                 0.835
            annehmen_bei_konzept                                                                         betrag_ab=11000       101    -0.030      0.190     0.271                 0.871                 0.059                0.069               -0.182                -0.173
            annehmen_bei_konzept                                                                      betrag_unter=11000        80     0.233      0.192     0.299                 0.775                 0.000                0.225                0.324                 0.381
annehmen_nach_vervollstaendigung                                                                                   keine        93    -0.024      0.150     0.484                 0.817                 0.097                0.086                0.078                -0.172
annehmen_nach_vervollstaendigung                                               ziel_in=['Car', 'Existing loan takeover']       127     0.037      0.156     0.452                 0.850                 0.063                0.087                0.033                -0.083
                    handle_leads                                                                      betrag_unter=11000       100    -0.024      0.188     0.362                 0.770                 0.170                0.060               -0.246                 0.152
                    handle_leads                                                                                   keine       118     0.283      0.184     0.380                 0.568                 0.008                0.424                0.136                 0.151
```

Gesamt: {'Zustände': 967, 'nicht unterscheidbar': 0.6970010341261634, 'sicher andere besser': 0.07135470527404343, 'sicher Regel besser': 0.23164426059979318, 'SE Median': 0.17104550756031467, 'ρ Median': 0.37608353957309903}
