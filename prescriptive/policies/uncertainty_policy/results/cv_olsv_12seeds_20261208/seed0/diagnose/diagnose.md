# Diagnose seed0

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 1.1478773221248846,
 "descriptive_paired_case_se_days": 1.2429247801233898,
 "mean_deviation_change": 0.23,
 "descriptive_paired_case_se_deviations": 0.14225569730975776,
 "conformance_change_percentage_points": -9.000000000000007
}
```
## Kennzahlen
```
{
 "decision_points": 496,
 "options_evaluated": 992,
 "options_excluded_epistemic": 34,
 "epistemic_exclusion_rate": 0.034274193548387094,
 "abstentions": 1,
 "abstention_rate": 0.0020161290322580645,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9858585858585859,
 "conformance_optimization_rate": 0.014141414141414142,
 "intervention_rate": 0.8528225806451613,
 "bank_best_rate": 0.14516129032258066,
 "truncated_suffix_rate": 0.007893145161290322,
 "capped_suffix_rate": 0.9743212365591398,
 "capped_over_1d_suffix_rate": 0.05684475806451613,
 "mean_capped_days_per_suffix": 0.7073436264530196
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   4              4          0.294          2.360          3.381          0.998
               angebot_nachlegen        time 194            145          0.140          0.034          1.961          0.357
               angebot_nachlegen         NaN   1              0            NaN            NaN          2.037          0.277
            annehmen_bei_konzept        time 127            121          1.929         -0.108          2.097          0.105
annehmen_nach_vervollstaendigung conformance   3              2          1.268          0.212          3.579          0.220
annehmen_nach_vervollstaendigung        time  39             36          1.587          0.071          1.979          0.105
                    handle_leads        time 128            115          0.454          0.013          2.063          0.108
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 496,
 "pred_T_mean": 20.40893505737481,
 "real_remaining_mean": 19.215657733699036,
 "T_bias_days": 1.1932773236757674,
 "T_mae_days": 11.81153699586884,
 "T_spearman": -0.019686545470280137,
 "pred_D_mean": 0.8306317204301076,
 "real_case_D_mean": 0.6975806451612904,
 "D_bias": 0.1330510752688172,
 "D_spearman": 0.10899087203783693,
 "by_point": {
  "angebot_nachlegen": {
   "n": 199,
   "T_bias": 0.7,
   "D_bias": 0.1
  },
  "annehmen_bei_konzept": {
   "n": 127,
   "T_bias": 0.81,
   "D_bias": 0.19
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 42,
   "T_bias": 1.47,
   "D_bias": 0.16
  },
  "handle_leads": {
   "n": 128,
   "T_bias": 2.25,
   "D_bias": 0.12
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 77.0      1.892    1.903       0.260   0.218
            annehmen_bei_konzept 75.0      1.697    2.319       0.187   0.262
annehmen_nach_vervollstaendigung 19.0     -2.790    2.929       0.579   0.414
                    handle_leads 15.0      0.718    4.502      -0.467   0.424
                   kein Eingriff 14.0     -0.084    3.976       0.571   0.453
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   3.0     -4.435   14.538       3.667   1.856
kein Eingriff  14.0     -0.084    3.976       0.571   0.453
         time 183.0      1.334    1.311       0.148   0.146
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