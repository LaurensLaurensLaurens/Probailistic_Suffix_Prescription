# Diagnose seed10

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 0.8599216478028933,
 "descriptive_paired_case_se_days": 1.3443651511897,
 "mean_deviation_change": 0.24,
 "descriptive_paired_case_se_deviations": 0.1324754646857998,
 "conformance_change_percentage_points": -12.5
}
```
## Kennzahlen
```
{
 "decision_points": 487,
 "options_evaluated": 974,
 "options_excluded_epistemic": 36,
 "epistemic_exclusion_rate": 0.03696098562628337,
 "abstentions": 5,
 "abstention_rate": 0.01026694045174538,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 0.997867803837953,
 "time_optimization_rate": 0.9854771784232366,
 "conformance_optimization_rate": 0.014522821576763486,
 "intervention_rate": 0.8049281314168378,
 "bank_best_rate": 0.18480492813141683,
 "truncated_suffix_rate": 0.006430527036276523,
 "capped_suffix_rate": 0.9769986310746064,
 "capped_over_1d_suffix_rate": 0.04246406570841889,
 "mean_capped_days_per_suffix": 0.4081256431268748
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   5              2         -0.095          0.196          0.970          0.527
               angebot_nachlegen        time 190            142          0.322         -0.153          0.412          0.228
               angebot_nachlegen         NaN   1              0            NaN            NaN          0.238          0.280
            annehmen_bei_konzept        time 114            108          1.957         -0.011          2.064          0.079
            annehmen_bei_konzept         NaN   3              0            NaN            NaN          1.828          0.077
annehmen_nach_vervollstaendigung conformance   2              2          7.029          0.503          6.118          0.333
annehmen_nach_vervollstaendigung        time  47             40          1.738          0.003          2.478          0.190
                    handle_leads        time 124             98          0.226          0.015          0.951          0.085
                    handle_leads         NaN   1              0            NaN            NaN          1.023          0.093
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 487,
 "pred_T_mean": 17.99198009377485,
 "real_remaining_mean": 21.01088082943789,
 "T_bias_days": -3.0189007356630415,
 "T_mae_days": 11.361520563769595,
 "T_spearman": 0.10055077013481879,
 "pred_D_mean": 0.8054346338124574,
 "real_case_D_mean": 0.8583162217659137,
 "D_bias": -0.05288158795345653,
 "D_spearman": 0.1524837644639106,
 "by_point": {
  "angebot_nachlegen": {
   "n": 196,
   "T_bias": -3.93,
   "D_bias": 0.02
  },
  "annehmen_bei_konzept": {
   "n": 117,
   "T_bias": -3.62,
   "D_bias": -0.15
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 49,
   "T_bias": -0.26,
   "D_bias": 0.11
  },
  "handle_leads": {
   "n": 125,
   "T_bias": -2.11,
   "D_bias": -0.13
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 93.0     -2.272    1.937       0.419   0.231
            annehmen_bei_konzept 50.0      2.446    3.156       0.060   0.250
annehmen_nach_vervollstaendigung 23.0      3.816    3.002      -0.217   0.350
                    handle_leads 16.0     -0.714    4.191       0.375   0.221
                   kein Eingriff 18.0     10.256    3.511       0.278   0.158
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   4.0     20.240    7.166      -0.500   1.555
kein Eingriff  18.0     10.256    3.511       0.278   0.158
         time 178.0     -0.526    1.426       0.253   0.145
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 18
}
```