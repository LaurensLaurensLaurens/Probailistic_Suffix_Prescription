# Diagnose seed9

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 1.7458079832064812,
 "descriptive_paired_case_se_days": 1.132286749705878,
 "mean_deviation_change": -0.02,
 "descriptive_paired_case_se_deviations": 0.12719628324900775,
 "conformance_change_percentage_points": -5.999999999999995
}
```
## Kennzahlen
```
{
 "decision_points": 472,
 "options_evaluated": 944,
 "options_excluded_epistemic": 25,
 "epistemic_exclusion_rate": 0.026483050847457626,
 "abstentions": 1,
 "abstention_rate": 0.00211864406779661,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.970276008492569,
 "conformance_optimization_rate": 0.029723991507430998,
 "intervention_rate": 0.8241525423728814,
 "bank_best_rate": 0.17372881355932204,
 "truncated_suffix_rate": 0.007528248587570622,
 "capped_suffix_rate": 0.9731885593220339,
 "capped_over_1d_suffix_rate": 0.05634887005649718,
 "mean_capped_days_per_suffix": 0.7120686670775876
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   9              3          0.040          0.027          1.761          0.322
               angebot_nachlegen        time 186            127          0.156          0.039          1.934          0.351
            annehmen_bei_konzept        time 117            113          2.057         -0.117          2.110          0.094
annehmen_nach_vervollstaendigung conformance   5              2          2.059          0.112          4.093          0.303
annehmen_nach_vervollstaendigung        time  35             34          1.276          0.055          1.548          0.081
annehmen_nach_vervollstaendigung         NaN   1              0            NaN            NaN          0.223          0.077
                    handle_leads        time 119            110          0.525          0.031          2.131          0.094
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 472,
 "pred_T_mean": 20.304455440440723,
 "real_remaining_mean": 17.431002749207753,
 "T_bias_days": 2.873452691232971,
 "T_mae_days": 11.255920456207692,
 "T_spearman": 0.0030234635101710665,
 "pred_D_mean": 0.8359251412429378,
 "real_case_D_mean": 0.652542372881356,
 "D_bias": 0.1833827683615819,
 "D_spearman": 0.18170418255124682,
 "by_point": {
  "angebot_nachlegen": {
   "n": 195,
   "T_bias": 2.36,
   "D_bias": 0.15
  },
  "annehmen_bei_konzept": {
   "n": 117,
   "T_bias": 3.18,
   "D_bias": 0.22
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 41,
   "T_bias": 1.24,
   "D_bias": 0.3
  },
  "handle_leads": {
   "n": 119,
   "T_bias": 3.98,
   "D_bias": 0.17
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 83.0      0.053    1.861      -0.084   0.205
            annehmen_bei_konzept 64.0      2.132    1.833       0.156   0.260
annehmen_nach_vervollstaendigung 23.0      2.557    3.532       0.217   0.125
                    handle_leads 13.0     11.727    4.249      -0.692   0.472
                   kein Eingriff 17.0     -0.173    3.403      -0.176   0.346
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   2.0    -11.729    2.867       0.500   0.500
kein Eingriff  17.0     -0.173    3.403      -0.176   0.346
         time 181.0      2.075    1.206      -0.011   0.137
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 17
}
```