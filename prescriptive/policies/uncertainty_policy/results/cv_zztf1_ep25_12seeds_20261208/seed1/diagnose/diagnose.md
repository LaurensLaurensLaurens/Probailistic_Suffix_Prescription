# Diagnose seed1

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 0.9015503910188656,
 "descriptive_paired_case_se_days": 1.135814254535803,
 "mean_deviation_change": 0.29,
 "descriptive_paired_case_se_deviations": 0.1174669845629467,
 "conformance_change_percentage_points": -7.500000000000007
}
```
## Kennzahlen
```
{
 "decision_points": 454,
 "options_evaluated": 908,
 "options_excluded_epistemic": 29,
 "epistemic_exclusion_rate": 0.031938325991189426,
 "abstentions": 3,
 "abstention_rate": 0.006607929515418502,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 0.9988623435722411,
 "time_optimization_rate": 0.9822616407982262,
 "conformance_optimization_rate": 0.017738359201773836,
 "intervention_rate": 0.8568281938325991,
 "bank_best_rate": 0.13656387665198239,
 "truncated_suffix_rate": 0.006563876651982379,
 "capped_suffix_rate": 0.978571953010279,
 "capped_over_1d_suffix_rate": 0.04158590308370044,
 "mean_capped_days_per_suffix": 0.3951675181965096
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   4              3          0.044          0.030          0.533          0.199
               angebot_nachlegen        time 192            153          0.356         -0.143          0.449          0.219
            annehmen_bei_konzept        time 109            108          2.151         -0.015          2.177          0.083
            annehmen_bei_konzept         NaN   2              0            NaN            NaN          2.693          0.030
annehmen_nach_vervollstaendigung conformance   2              2          5.295          0.112          4.856          0.287
annehmen_nach_vervollstaendigung        time  30             30          1.779          0.040          2.264          0.056
                    handle_leads conformance   2              2         -1.454          0.320          1.637          0.082
                    handle_leads        time 112             91          0.260          0.019          1.031          0.102
                    handle_leads         NaN   1              0            NaN            NaN          0.304          0.110
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 454,
 "pred_T_mean": 17.82880938955222,
 "real_remaining_mean": 19.746172570633036,
 "T_bias_days": -1.9173631810808174,
 "T_mae_days": 10.85212811166219,
 "T_spearman": 0.044698732722772166,
 "pred_D_mean": 0.7888913362701909,
 "real_case_D_mean": 0.6607929515418502,
 "D_bias": 0.12809838472834068,
 "D_spearman": 0.0805303184344093,
 "by_point": {
  "angebot_nachlegen": {
   "n": 196,
   "T_bias": -2.78,
   "D_bias": 0.16
  },
  "annehmen_bei_konzept": {
   "n": 111,
   "T_bias": -2.04,
   "D_bias": 0.07
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 32,
   "T_bias": -1.46,
   "D_bias": 0.01
  },
  "handle_leads": {
   "n": 115,
   "T_bias": -0.46,
   "D_bias": 0.16
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 45.0     -1.409    2.341       0.689   0.271
            annehmen_bei_konzept 21.0     -1.965    2.871       0.714   0.493
annehmen_nach_vervollstaendigung 24.0     -0.195    3.653       0.417   0.306
                    handle_leads 93.0      2.176    1.790       0.086   0.150
                   kein Eingriff 17.0      5.136    2.237      -0.353   0.353
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   2.0    -20.436    0.962       0.000   0.000
kein Eingriff  17.0      5.136    2.237      -0.353   0.353
         time 181.0      0.740    1.223       0.354   0.125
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