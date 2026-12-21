# Diagnose seed4

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 4.42392707219647,
 "descriptive_paired_case_se_days": 1.347597125939756,
 "mean_deviation_change": -0.125,
 "descriptive_paired_case_se_deviations": 0.09871982078121584,
 "conformance_change_percentage_points": 0.0
}
```
## Kennzahlen
```
{
 "decision_points": 487,
 "options_evaluated": 974,
 "options_excluded_epistemic": 29,
 "epistemic_exclusion_rate": 0.029774127310061602,
 "abstentions": 2,
 "abstention_rate": 0.004106776180698152,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.979381443298969,
 "conformance_optimization_rate": 0.020618556701030927,
 "intervention_rate": 0.8501026694045175,
 "bank_best_rate": 0.1457905544147844,
 "truncated_suffix_rate": 0.007422997946611909,
 "capped_suffix_rate": 0.9748494182067078,
 "capped_over_1d_suffix_rate": 0.05729637234770705,
 "mean_capped_days_per_suffix": 0.7149380937406026
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   6              5          0.106          0.027          1.867          0.326
               angebot_nachlegen        time 187            138          0.128          0.028          2.051          0.344
               angebot_nachlegen         NaN   1              0            NaN            NaN          0.807          0.233
            annehmen_bei_konzept        time 128            123          2.168         -0.140          2.234          0.096
annehmen_nach_vervollstaendigung conformance   3              2          2.459          0.082          4.010          0.198
annehmen_nach_vervollstaendigung        time  33             29          1.339          0.030          1.762          0.138
                    handle_leads conformance   1              1          0.544          0.005          2.091          0.103
                    handle_leads        time 127            116          0.425          0.018          1.980          0.121
                    handle_leads         NaN   1              0            NaN            NaN          2.181          0.113
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 487,
 "pred_T_mean": 20.377948561746212,
 "real_remaining_mean": 18.097935061051384,
 "T_bias_days": 2.280013500694823,
 "T_mae_days": 11.13247270280387,
 "T_spearman": 0.01750834383715523,
 "pred_D_mean": 0.8095550992470911,
 "real_case_D_mean": 0.4106776180698152,
 "D_bias": 0.39887748117727584,
 "D_spearman": 0.12848730986989562,
 "by_point": {
  "angebot_nachlegen": {
   "n": 194,
   "T_bias": 1.95,
   "D_bias": 0.36
  },
  "annehmen_bei_konzept": {
   "n": 128,
   "T_bias": 2.42,
   "D_bias": 0.43
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 36,
   "T_bias": -1.15,
   "D_bias": 0.61
  },
  "handle_leads": {
   "n": 129,
   "T_bias": 3.59,
   "D_bias": 0.37
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 75.0      5.008    1.892      -0.240   0.177
            annehmen_bei_konzept 77.0      5.445    2.307      -0.065   0.172
annehmen_nach_vervollstaendigung 19.0      6.823    5.840      -0.053   0.162
                    handle_leads 13.0     -2.835    6.293       0.308   0.237
                   kein Eingriff 16.0     -0.178    3.019      -0.312   0.285
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   1.0      0.988      NaN       2.000     NaN
kein Eingriff  16.0     -0.178    3.019      -0.312   0.285
         time 183.0      4.845    1.447      -0.120   0.104
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 16
}
```