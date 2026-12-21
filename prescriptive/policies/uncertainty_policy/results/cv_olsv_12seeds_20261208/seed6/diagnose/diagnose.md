# Diagnose seed6

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 2.0372916890983213,
 "descriptive_paired_case_se_days": 1.2770818871528824,
 "mean_deviation_change": 0.16,
 "descriptive_paired_case_se_deviations": 0.11549326156679741,
 "conformance_change_percentage_points": -2.500000000000002
}
```
## Kennzahlen
```
{
 "decision_points": 484,
 "options_evaluated": 968,
 "options_excluded_epistemic": 34,
 "epistemic_exclusion_rate": 0.03512396694214876,
 "abstentions": 4,
 "abstention_rate": 0.008264462809917356,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9604166666666667,
 "conformance_optimization_rate": 0.03958333333333333,
 "intervention_rate": 0.8553719008264463,
 "bank_best_rate": 0.13636363636363635,
 "truncated_suffix_rate": 0.007737603305785124,
 "capped_suffix_rate": 0.9729166666666667,
 "capped_over_1d_suffix_rate": 0.05673553719008265,
 "mean_capped_days_per_suffix": 0.7068687213398536
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance  10              5         -0.180          0.045          1.594          0.301
               angebot_nachlegen        time 187            146          0.185          0.032          1.975          0.344
               angebot_nachlegen         NaN   1              0            NaN            NaN          2.157          0.370
            annehmen_bei_konzept conformance   1              0          0.000          0.000          1.993          0.057
            annehmen_bei_konzept        time 112            105          2.074         -0.131          2.217          0.100
            annehmen_bei_konzept         NaN   1              0            NaN            NaN          3.418          0.123
annehmen_nach_vervollstaendigung conformance   6              5          2.221          0.059          3.780          0.193
annehmen_nach_vervollstaendigung        time  47             44          1.433          0.079          2.003          0.125
annehmen_nach_vervollstaendigung         NaN   1              0            NaN            NaN          1.481          0.080
                    handle_leads conformance   2              2         -2.117          0.152          2.323          0.275
                    handle_leads        time 115            107          0.542          0.034          2.294          0.123
                    handle_leads         NaN   1              0            NaN            NaN          2.120          0.173
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 484,
 "pred_T_mean": 20.361811404872082,
 "real_remaining_mean": 20.587423140073057,
 "T_bias_days": -0.22561173520098063,
 "T_mae_days": 11.541227902748448,
 "T_spearman": 0.014999018340365473,
 "pred_D_mean": 0.8450482093663911,
 "real_case_D_mean": 0.6363636363636364,
 "D_bias": 0.2086845730027548,
 "D_spearman": 0.15729200544306723,
 "by_point": {
  "angebot_nachlegen": {
   "n": 198,
   "T_bias": -0.54,
   "D_bias": 0.2
  },
  "annehmen_bei_konzept": {
   "n": 114,
   "T_bias": 0.18,
   "D_bias": 0.24
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 54,
   "T_bias": -1.54,
   "D_bias": 0.23
  },
  "handle_leads": {
   "n": 118,
   "T_bias": 0.51,
   "D_bias": 0.18
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 108.0      2.032    1.811       0.222   0.162
            annehmen_bei_konzept  39.0      5.105    3.261      -0.154   0.313
annehmen_nach_vervollstaendigung  27.0     -1.373    3.306       0.444   0.252
                    handle_leads  12.0      4.785    3.851       0.000   0.000
                   kein Eingriff  14.0     -2.246    1.771       0.143   0.404
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   9.0     -4.302    3.628       1.111   0.564
kein Eingriff  14.0     -2.246    1.771       0.143   0.404
         time 177.0      2.698    1.419       0.113   0.123
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 14
}
```