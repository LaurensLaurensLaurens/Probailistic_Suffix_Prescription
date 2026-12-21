# Diagnose seed7

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 1.6192247845285306,
 "descriptive_paired_case_se_days": 1.232729322432519,
 "mean_deviation_change": 0.15,
 "descriptive_paired_case_se_deviations": 0.1055614327318553,
 "conformance_change_percentage_points": -5.500000000000005
}
```
## Kennzahlen
```
{
 "decision_points": 495,
 "options_evaluated": 990,
 "options_excluded_epistemic": 34,
 "epistemic_exclusion_rate": 0.03434343434343434,
 "abstentions": 2,
 "abstention_rate": 0.00404040404040404,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9776876267748479,
 "conformance_optimization_rate": 0.02231237322515213,
 "intervention_rate": 0.8464646464646465,
 "bank_best_rate": 0.1494949494949495,
 "truncated_suffix_rate": 0.007771043771043771,
 "capped_suffix_rate": 0.9734646464646465,
 "capped_over_1d_suffix_rate": 0.05535016835016835,
 "mean_capped_days_per_suffix": 0.689994309346315
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   6              5          0.057          0.023          2.208          0.337
               angebot_nachlegen        time 190            146          0.173          0.031          1.943          0.346
            annehmen_bei_konzept        time 122            117          1.976         -0.116          2.057          0.090
            annehmen_bei_konzept         NaN   2              0            NaN            NaN          1.642          0.203
annehmen_nach_vervollstaendigung conformance   5              2          1.357          0.036          3.704          0.552
annehmen_nach_vervollstaendigung        time  47             40          1.174         -0.005          2.085          0.153
                    handle_leads        time 123            109          0.541          0.034          2.251          0.129
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 495,
 "pred_T_mean": 20.391722571731666,
 "real_remaining_mean": 19.377423315152033,
 "T_bias_days": 1.0142992565796332,
 "T_mae_days": 11.475015745333334,
 "T_spearman": 0.05792501216949434,
 "pred_D_mean": 0.8332390572390573,
 "real_case_D_mean": 0.5676767676767677,
 "D_bias": 0.26556228956228956,
 "D_spearman": 0.06272721373006185,
 "by_point": {
  "angebot_nachlegen": {
   "n": 196,
   "T_bias": 1.22,
   "D_bias": 0.23
  },
  "annehmen_bei_konzept": {
   "n": 124,
   "T_bias": 0.72,
   "D_bias": 0.23
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 52,
   "T_bias": -0.94,
   "D_bias": 0.68
  },
  "handle_leads": {
   "n": 123,
   "T_bias": 1.8,
   "D_bias": 0.18
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 101.0      2.293    1.669       0.129   0.158
            annehmen_bei_konzept  55.0      1.396    2.385       0.418   0.205
annehmen_nach_vervollstaendigung  17.0     -3.123    3.732      -0.294   0.391
                    handle_leads  15.0      4.981    6.531      -0.067   0.118
                   kein Eingriff  12.0     -0.511    3.951       0.000   0.326
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   5.0     -8.150    5.960       0.600   0.245
kein Eingriff  12.0     -0.511    3.951       0.000   0.326
         time 183.0      2.026    1.310       0.148   0.113
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 12
}
```