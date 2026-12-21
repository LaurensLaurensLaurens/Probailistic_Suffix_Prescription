# Diagnose seed1

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 1.7867559884175928,
 "descriptive_paired_case_se_days": 1.2568639700198985,
 "mean_deviation_change": 0.08,
 "descriptive_paired_case_se_deviations": 0.09170632612451705,
 "conformance_change_percentage_points": -2.0000000000000018
}
```
## Kennzahlen
```
{
 "decision_points": 462,
 "options_evaluated": 924,
 "options_excluded_epistemic": 23,
 "epistemic_exclusion_rate": 0.024891774891774892,
 "abstentions": 2,
 "abstention_rate": 0.004329004329004329,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9739130434782609,
 "conformance_optimization_rate": 0.02608695652173913,
 "intervention_rate": 0.8766233766233766,
 "bank_best_rate": 0.11904761904761904,
 "truncated_suffix_rate": 0.008073593073593073,
 "capped_suffix_rate": 0.9730844155844156,
 "capped_over_1d_suffix_rate": 0.056374458874458876,
 "mean_capped_days_per_suffix": 0.7024738155885193
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   7              7         -0.014          0.111          2.082          0.294
               angebot_nachlegen        time 188            149          0.177          0.048          1.953          0.349
               angebot_nachlegen         NaN   1              0            NaN            NaN          1.925          0.117
            annehmen_bei_konzept conformance   2              1         -0.028          0.025          2.053          0.165
            annehmen_bei_konzept        time 112            108          1.999         -0.130          2.115          0.103
annehmen_nach_vervollstaendigung conformance   3              2          2.005          0.061          4.739          0.377
annehmen_nach_vervollstaendigung        time  33             29          1.491          0.063          1.795          0.132
annehmen_nach_vervollstaendigung         NaN   1              0            NaN            NaN          1.122          0.003
                    handle_leads        time 115            109          0.511          0.049          2.219          0.117
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 462,
 "pred_T_mean": 20.40938028867668,
 "real_remaining_mean": 18.855529645058127,
 "T_bias_days": 1.5538506436185462,
 "T_mae_days": 11.362029427899708,
 "T_spearman": 0.04376039808918845,
 "pred_D_mean": 0.8331168831168831,
 "real_case_D_mean": 0.5173160173160173,
 "D_bias": 0.3158008658008658,
 "D_spearman": 0.11735669112570463,
 "by_point": {
  "angebot_nachlegen": {
   "n": 196,
   "T_bias": 1.19,
   "D_bias": 0.36
  },
  "annehmen_bei_konzept": {
   "n": 114,
   "T_bias": 1.38,
   "D_bias": 0.32
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 37,
   "T_bias": 2.08,
   "D_bias": 0.34
  },
  "handle_leads": {
   "n": 115,
   "T_bias": 2.18,
   "D_bias": 0.24
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 99.0      0.341    1.952       0.040   0.128
            annehmen_bei_konzept 58.0      4.489    2.079       0.259   0.168
annehmen_nach_vervollstaendigung 15.0     -0.985    5.349      -0.133   0.256
                    handle_leads 12.0      6.149    5.225      -0.167   0.534
                   kein Eingriff 16.0      0.266    2.045       0.062   0.347
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   5.0      5.229    6.791       0.200   0.374
kein Eingriff  16.0      0.266    2.045       0.062   0.347
         time 179.0      1.827    1.382       0.078   0.098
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