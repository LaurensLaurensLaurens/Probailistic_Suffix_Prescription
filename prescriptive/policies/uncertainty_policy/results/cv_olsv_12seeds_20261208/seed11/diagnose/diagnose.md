# Diagnose seed11

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 3.9709210957714127,
 "descriptive_paired_case_se_days": 1.4657058820032027,
 "mean_deviation_change": 0.125,
 "descriptive_paired_case_se_deviations": 0.12580145080691887,
 "conformance_change_percentage_points": -9.499999999999996
}
```
## Kennzahlen
```
{
 "decision_points": 492,
 "options_evaluated": 984,
 "options_excluded_epistemic": 26,
 "epistemic_exclusion_rate": 0.026422764227642278,
 "abstentions": 0,
 "abstention_rate": 0.0,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.983739837398374,
 "conformance_optimization_rate": 0.016260162601626018,
 "intervention_rate": 0.8556910569105691,
 "bank_best_rate": 0.1443089430894309,
 "truncated_suffix_rate": 0.007591463414634146,
 "capped_suffix_rate": 0.9742547425474255,
 "capped_over_1d_suffix_rate": 0.057018970189701895,
 "mean_capped_days_per_suffix": 0.6991869924656475
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   7              7          0.056          0.065          1.775          0.339
               angebot_nachlegen        time 187            139          0.162          0.041          2.078          0.353
            annehmen_bei_konzept        time 130            125          2.145         -0.155          2.216          0.116
annehmen_nach_vervollstaendigung conformance   1              1          6.840          0.159          6.426          0.100
annehmen_nach_vervollstaendigung        time  35             30          1.934          0.046          2.349          0.129
                    handle_leads        time 132            119          0.510          0.032          2.104          0.126
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 492,
 "pred_T_mean": 20.400134842483315,
 "real_remaining_mean": 18.762660969308836,
 "T_bias_days": 1.6374738731744791,
 "T_mae_days": 12.235571416484362,
 "T_spearman": 0.022869676237278685,
 "pred_D_mean": 0.8298915989159892,
 "real_case_D_mean": 0.540650406504065,
 "D_bias": 0.28924119241192414,
 "D_spearman": 0.15625385354185573,
 "by_point": {
  "angebot_nachlegen": {
   "n": 194,
   "T_bias": 0.45,
   "D_bias": 0.25
  },
  "annehmen_bei_konzept": {
   "n": 130,
   "T_bias": 2.8,
   "D_bias": 0.42
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 36,
   "T_bias": -2.9,
   "D_bias": -0.03
  },
  "handle_leads": {
   "n": 132,
   "T_bias": 3.47,
   "D_bias": 0.31
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 99.0      3.427    1.776       0.323   0.135
            annehmen_bei_konzept 56.0      7.055    2.926      -0.286   0.217
annehmen_nach_vervollstaendigung 19.0     -0.217    6.832       0.211   0.469
                    handle_leads 14.0      4.842    7.390      -0.500   0.627
                   kein Eingriff 12.0     -0.320    3.364       1.000   1.008
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   4.0      5.183    2.412       1.000   0.000
kein Eingriff  12.0     -0.320    3.364       1.000   1.008
         time 184.0      4.224    1.577       0.049   0.120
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