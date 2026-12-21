# Diagnose seed99

## Kopfzahlen
```
{
 "cases": 3,
 "mean_gain_days": -5.260654312345678,
 "descriptive_paired_case_se_days": 7.250455083797325,
 "mean_deviation_change": -0.6666666666666666,
 "descriptive_paired_case_se_deviations": 1.2018504251546633,
 "conformance_change_percentage_points": 0.0
}
```
## Kennzahlen
```
{
 "decision_points": 9,
 "options_evaluated": 18,
 "options_excluded_epistemic": 1,
 "epistemic_exclusion_rate": 0.05555555555555555,
 "abstentions": 0,
 "abstention_rate": 0.0,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 1.0,
 "conformance_optimization_rate": 0.0,
 "intervention_rate": 0.8888888888888888,
 "bank_best_rate": 0.1111111111111111,
 "truncated_suffix_rate": 0.007592592592592593,
 "capped_suffix_rate": 0.9683333333333334,
 "capped_over_1d_suffix_rate": 0.03611111111111111,
 "mean_capped_days_per_suffix": 0.29227552153712116
}
```
## Punkt × Modus
```
               point mode  n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
   angebot_nachlegen time  3              2          0.046         -0.290          0.330          0.391
annehmen_bei_konzept time  3              3          1.736         -0.021          1.770          0.059
        handle_leads time  3              3          0.310          0.065          1.068          0.134
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 9,
 "pred_T_mean": 18.482925368383338,
 "real_remaining_mean": 23.250758437869663,
 "T_bias_days": -4.767833069486325,
 "T_mae_days": 12.687656315703293,
 "T_spearman": 0.2833333333333333,
 "pred_D_mean": 0.9248148148148149,
 "real_case_D_mean": 0.3333333333333333,
 "D_bias": 0.5914814814814816,
 "D_spearman": -0.27500954910846337,
 "by_point": {
  "angebot_nachlegen": {
   "n": 3,
   "T_bias": -5.53,
   "D_bias": 0.81
  },
  "annehmen_bei_konzept": {
   "n": 3,
   "T_bias": -4.67,
   "D_bias": 0.52
  },
  "handle_leads": {
   "n": 3,
   "T_bias": -4.1,
   "D_bias": 0.44
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
 first_point   n  gain_days  gain_se  dev_change  dev_se
handle_leads 3.0     -5.261     7.25      -0.667   1.202
```

```
first_mode   n  gain_days  gain_se  dev_change  dev_se
      time 3.0     -5.261     7.25      -0.667   1.202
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