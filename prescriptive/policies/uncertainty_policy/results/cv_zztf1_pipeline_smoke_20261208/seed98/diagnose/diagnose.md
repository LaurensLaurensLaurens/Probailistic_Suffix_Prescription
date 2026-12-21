# Diagnose seed98

## Kopfzahlen
```
{
 "cases": 3,
 "mean_gain_days": -20.02480943350309,
 "descriptive_paired_case_se_days": 17.55940217526864,
 "mean_deviation_change": -2.3333333333333335,
 "descriptive_paired_case_se_deviations": 2.4037008503093262,
 "conformance_change_percentage_points": 0.0
}
```
## Kennzahlen
```
{
 "decision_points": 8,
 "options_evaluated": 16,
 "options_excluded_epistemic": 0,
 "epistemic_exclusion_rate": 0.0,
 "abstentions": 0,
 "abstention_rate": 0.0,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 1.0,
 "conformance_optimization_rate": 0.0,
 "intervention_rate": 0.625,
 "bank_best_rate": 0.375,
 "truncated_suffix_rate": 0.008125,
 "capped_suffix_rate": 0.97375,
 "capped_over_1d_suffix_rate": 0.03666666666666667,
 "mean_capped_days_per_suffix": 0.3895580393779581
}
```
## Punkt × Modus
```
                           point mode  n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen time  3              1          0.061          0.027          0.280          0.152
            annehmen_bei_konzept time  2              2          1.582         -0.170          1.896          0.148
annehmen_nach_vervollstaendigung time  1              1          1.325          0.080          1.356          0.010
                    handle_leads time  2              1          0.303          0.055          1.017          0.077
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 8,
 "pred_T_mean": 18.22700527382184,
 "real_remaining_mean": 29.264836705159052,
 "T_bias_days": -11.037831431337208,
 "T_mae_days": 17.52361957130875,
 "T_spearman": 0.30952380952380953,
 "pred_D_mean": 0.8145833333333333,
 "real_case_D_mean": 0.625,
 "D_bias": 0.1895833333333333,
 "D_spearman": 0.2817180849095055,
 "by_point": {
  "angebot_nachlegen": {
   "n": 3,
   "T_bias": -15.49,
   "D_bias": 0.13
  },
  "annehmen_bei_konzept": {
   "n": 2,
   "T_bias": -24.36,
   "D_bias": 0.57
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 1,
   "T_bias": 9.58,
   "D_bias": -0.23
  },
  "handle_leads": {
   "n": 2,
   "T_bias": -1.35,
   "D_bias": 0.11
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point   n  gain_days  gain_se  dev_change  dev_se
            annehmen_bei_konzept 1.0    -54.732      NaN        -1.0     NaN
annehmen_nach_vervollstaendigung 1.0      1.974      NaN         1.0     NaN
                    handle_leads 1.0     -7.317      NaN        -7.0     NaN
```

```
first_mode   n  gain_days  gain_se  dev_change  dev_se
      time 3.0    -20.025   17.559      -2.333   2.404
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 0
}
```