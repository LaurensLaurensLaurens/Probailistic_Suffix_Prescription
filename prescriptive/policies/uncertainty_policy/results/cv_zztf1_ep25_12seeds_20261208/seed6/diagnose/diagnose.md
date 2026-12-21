# Diagnose seed6

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 2.064532626515162,
 "descriptive_paired_case_se_days": 1.3521409626266967,
 "mean_deviation_change": 0.215,
 "descriptive_paired_case_se_deviations": 0.11272715759878586,
 "conformance_change_percentage_points": -10.999999999999998
}
```
## Kennzahlen
```
{
 "decision_points": 476,
 "options_evaluated": 952,
 "options_excluded_epistemic": 18,
 "epistemic_exclusion_rate": 0.018907563025210083,
 "abstentions": 1,
 "abstention_rate": 0.0021008403361344537,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9789473684210527,
 "conformance_optimization_rate": 0.021052631578947368,
 "intervention_rate": 0.8340336134453782,
 "bank_best_rate": 0.1638655462184874,
 "truncated_suffix_rate": 0.006320028011204482,
 "capped_suffix_rate": 0.9773949579831933,
 "capped_over_1d_suffix_rate": 0.04266456582633053,
 "mean_capped_days_per_suffix": 0.4028235621775219
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   6              5         -0.000          0.018          0.396          0.237
               angebot_nachlegen        time 191            146          0.271         -0.137          0.426          0.225
            annehmen_bei_konzept conformance   1              1          0.496          0.115          0.675          0.193
            annehmen_bei_konzept        time 107            107          2.208         -0.053          2.237          0.071
annehmen_nach_vervollstaendigung conformance   3              2          0.705          0.067          3.894          0.424
annehmen_nach_vervollstaendigung        time  50             44          2.166          0.042          2.771          0.189
                    handle_leads        time 117             92          0.278          0.007          0.973          0.084
                    handle_leads         NaN   1              0            NaN            NaN          0.965          0.130
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 476,
 "pred_T_mean": 17.957329724640523,
 "real_remaining_mean": 20.80894287143292,
 "T_bias_days": -2.8516131467923955,
 "T_mae_days": 11.987366436824178,
 "T_spearman": 0.07397439214017285,
 "pred_D_mean": 0.8080392156862745,
 "real_case_D_mean": 0.6302521008403361,
 "D_bias": 0.1777871148459384,
 "D_spearman": 0.10735330142179035,
 "by_point": {
  "angebot_nachlegen": {
   "n": 197,
   "T_bias": -3.72,
   "D_bias": 0.18
  },
  "annehmen_bei_konzept": {
   "n": 108,
   "T_bias": -3.05,
   "D_bias": 0.17
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 53,
   "T_bias": -1.01,
   "D_bias": 0.21
  },
  "handle_leads": {
   "n": 118,
   "T_bias": -2.04,
   "D_bias": 0.17
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 105.0      2.787    1.910       0.333   0.175
            annehmen_bei_konzept  53.0      0.683    2.802       0.019   0.202
annehmen_nach_vervollstaendigung  25.0     -1.187    3.220       0.200   0.231
                    handle_leads   6.0      6.254    9.327       0.000   0.000
                   kein Eingriff  11.0      6.923    3.904       0.182   0.464
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   4.0     -2.521    3.740       0.750   0.250
kein Eingriff  11.0      6.923    3.904       0.182   0.464
         time 185.0      1.875    1.440       0.205   0.119
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 11
}
```