# Diagnose seed4

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 1.4972596911779519,
 "descriptive_paired_case_se_days": 1.427669258944007,
 "mean_deviation_change": 0.055,
 "descriptive_paired_case_se_deviations": 0.10614238564376981,
 "conformance_change_percentage_points": -5.000000000000004
}
```
## Kennzahlen
```
{
 "decision_points": 488,
 "options_evaluated": 976,
 "options_excluded_epistemic": 25,
 "epistemic_exclusion_rate": 0.025614754098360656,
 "abstentions": 2,
 "abstention_rate": 0.004098360655737705,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.98559670781893,
 "conformance_optimization_rate": 0.01440329218106996,
 "intervention_rate": 0.819672131147541,
 "bank_best_rate": 0.1762295081967213,
 "truncated_suffix_rate": 0.006181693989071038,
 "capped_suffix_rate": 0.9792520491803278,
 "capped_over_1d_suffix_rate": 0.043022540983606555,
 "mean_capped_days_per_suffix": 0.40556685511388135
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   3              2          0.023          0.012          0.383          0.267
               angebot_nachlegen        time 193            142          0.282         -0.143          0.444          0.244
            annehmen_bei_konzept        time 120            119          2.162         -0.032          2.185          0.069
annehmen_nach_vervollstaendigung conformance   4              4          7.646          0.107          7.262          0.108
annehmen_nach_vervollstaendigung        time  39             37          2.185          0.004          2.578          0.175
                    handle_leads        time 127             96          0.262          0.008          0.892          0.104
                    handle_leads         NaN   2              0            NaN            NaN          0.486          0.103
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 488,
 "pred_T_mean": 17.93750458145417,
 "real_remaining_mean": 21.075227699547092,
 "T_bias_days": -3.137723118092923,
 "T_mae_days": 11.687044610229549,
 "T_spearman": 0.050396087266205876,
 "pred_D_mean": 0.7852663934426231,
 "real_case_D_mean": 0.5348360655737705,
 "D_bias": 0.2504303278688525,
 "D_spearman": 0.11886565896237818,
 "by_point": {
  "angebot_nachlegen": {
   "n": 196,
   "T_bias": -4.22,
   "D_bias": 0.27
  },
  "annehmen_bei_konzept": {
   "n": 120,
   "T_bias": -3.08,
   "D_bias": 0.24
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 43,
   "T_bias": -3.88,
   "D_bias": 0.1
  },
  "handle_leads": {
   "n": 129,
   "T_bias": -1.29,
   "D_bias": 0.27
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 76.0      2.344    2.311      -0.224   0.192
            annehmen_bei_konzept 78.0     -0.921    2.176       0.167   0.151
annehmen_nach_vervollstaendigung 24.0      3.591    5.432       0.583   0.335
                    handle_leads  9.0     14.129    5.564       0.333   0.408
                   kein Eingriff 13.0     -1.553    3.138      -0.154   0.296
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   1.0      2.170      NaN       0.000     NaN
kein Eingriff  13.0     -1.553    3.138      -0.154   0.296
         time 186.0      1.707    1.520       0.070   0.112
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 13
}
```