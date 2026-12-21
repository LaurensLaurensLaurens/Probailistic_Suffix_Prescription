# Diagnose seed11

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 3.136854405871644,
 "descriptive_paired_case_se_days": 1.4570072737743704,
 "mean_deviation_change": 0.165,
 "descriptive_paired_case_se_deviations": 0.1275547965803453,
 "conformance_change_percentage_points": -12.5
}
```
## Kennzahlen
```
{
 "decision_points": 480,
 "options_evaluated": 960,
 "options_excluded_epistemic": 15,
 "epistemic_exclusion_rate": 0.015625,
 "abstentions": 0,
 "abstention_rate": 0.0,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9854166666666667,
 "conformance_optimization_rate": 0.014583333333333334,
 "intervention_rate": 0.8270833333333333,
 "bank_best_rate": 0.17291666666666666,
 "truncated_suffix_rate": 0.006305555555555556,
 "capped_suffix_rate": 0.9770520833333334,
 "capped_over_1d_suffix_rate": 0.04178125,
 "mean_capped_days_per_suffix": 0.3968945458424731
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   4              4          0.434          0.040          0.787          0.205
               angebot_nachlegen        time 188            136          0.255         -0.097          0.434          0.236
            annehmen_bei_konzept        time 122            120          1.997         -0.030          2.079          0.065
annehmen_nach_vervollstaendigung conformance   3              3          5.669          0.186          5.256          0.124
annehmen_nach_vervollstaendigung        time  31             29          1.856          0.065          2.245          0.068
                    handle_leads        time 132            105          0.225          0.023          0.914          0.097
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 480,
 "pred_T_mean": 17.965604663943207,
 "real_remaining_mean": 19.517935625591782,
 "T_bias_days": -1.5523309616485779,
 "T_mae_days": 10.822848249971928,
 "T_spearman": -0.004936761878306764,
 "pred_D_mean": 0.7703333333333333,
 "real_case_D_mean": 0.6020833333333333,
 "D_bias": 0.16825,
 "D_spearman": 0.13204972305019205,
 "by_point": {
  "angebot_nachlegen": {
   "n": 192,
   "T_bias": -3.52,
   "D_bias": 0.22
  },
  "annehmen_bei_konzept": {
   "n": 122,
   "T_bias": -0.74,
   "D_bias": 0.16
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 34,
   "T_bias": -2.11,
   "D_bias": 0.06
  },
  "handle_leads": {
   "n": 132,
   "T_bias": 0.71,
   "D_bias": 0.13
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen  33.0      1.637    3.544       0.485   0.247
            annehmen_bei_konzept  24.0      4.029    3.364       0.542   0.438
annehmen_nach_vervollstaendigung  21.0     -1.947    5.745      -0.095   0.292
                    handle_leads 105.0      5.626    1.952       0.029   0.186
                   kein Eingriff  17.0     -4.307    5.167       0.176   0.448
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
kein Eingriff  17.0     -4.307    5.167       0.176   0.448
         time 183.0      3.828    1.513       0.164   0.133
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