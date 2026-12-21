# Diagnose seed3

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 1.7586936786532985,
 "descriptive_paired_case_se_days": 1.4234096167456214,
 "mean_deviation_change": 0.315,
 "descriptive_paired_case_se_deviations": 0.1296647203309075,
 "conformance_change_percentage_points": -18.499999999999993
}
```
## Kennzahlen
```
{
 "decision_points": 447,
 "options_evaluated": 894,
 "options_excluded_epistemic": 17,
 "epistemic_exclusion_rate": 0.01901565995525727,
 "abstentions": 2,
 "abstention_rate": 0.0044742729306487695,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9752808988764045,
 "conformance_optimization_rate": 0.024719101123595506,
 "intervention_rate": 0.8478747203579419,
 "bank_best_rate": 0.1476510067114094,
 "truncated_suffix_rate": 0.006640566741237882,
 "capped_suffix_rate": 0.9779269202087995,
 "capped_over_1d_suffix_rate": 0.041905294556301265,
 "mean_capped_days_per_suffix": 0.4008038780633239
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   8              5         -0.042          0.087          0.444          0.182
               angebot_nachlegen        time 184            144          0.317         -0.122          0.448          0.223
            annehmen_bei_konzept        time 108            107          2.174         -0.017          2.198          0.083
            annehmen_bei_konzept         NaN   1              0            NaN            NaN          1.441          0.047
annehmen_nach_vervollstaendigung conformance   3              3          2.047          0.015          4.961          0.300
annehmen_nach_vervollstaendigung        time  31             30          2.284          0.098          2.853          0.129
                    handle_leads        time 111             90          0.264          0.025          1.011          0.093
                    handle_leads         NaN   1              0            NaN            NaN          1.119          0.047
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 447,
 "pred_T_mean": 17.928514549582964,
 "real_remaining_mean": 20.318484583003553,
 "T_bias_days": -2.3899700334205862,
 "T_mae_days": 10.837015090904186,
 "T_spearman": -0.0004638009536134555,
 "pred_D_mean": 0.7911334824757643,
 "real_case_D_mean": 0.7628635346756152,
 "D_bias": 0.028269947800149135,
 "D_spearman": 0.09745838365704249,
 "by_point": {
  "angebot_nachlegen": {
   "n": 192,
   "T_bias": -4.03,
   "D_bias": 0.19
  },
  "annehmen_bei_konzept": {
   "n": 109,
   "T_bias": -2.57,
   "D_bias": -0.11
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 34,
   "T_bias": 2.48,
   "D_bias": 0.03
  },
  "handle_leads": {
   "n": 112,
   "T_bias": -0.88,
   "D_bias": -0.12
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 105.0     -1.879    2.043       0.381   0.191
            annehmen_bei_konzept  45.0      8.003    3.419       0.311   0.260
annehmen_nach_vervollstaendigung  23.0      8.727    3.095      -0.130   0.418
                    handle_leads   5.0     -4.336    5.665       0.600   0.872
                   kein Eingriff  22.0      0.448    2.061       0.409   0.243
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   7.0      4.869    3.515       0.857   1.184
kein Eingriff  22.0      0.448    2.061       0.409   0.243
         time 171.0      1.800    1.639       0.281   0.141
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 22
}
```