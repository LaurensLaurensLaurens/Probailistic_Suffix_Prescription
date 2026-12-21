# Diagnose seed7

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": -0.1585447803838542,
 "descriptive_paired_case_se_days": 1.3016701549075966,
 "mean_deviation_change": 0.245,
 "descriptive_paired_case_se_deviations": 0.10012492197250392,
 "conformance_change_percentage_points": -13.5
}
```
## Kennzahlen
```
{
 "decision_points": 481,
 "options_evaluated": 962,
 "options_excluded_epistemic": 25,
 "epistemic_exclusion_rate": 0.02598752598752599,
 "abstentions": 3,
 "abstention_rate": 0.006237006237006237,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9832635983263598,
 "conformance_optimization_rate": 0.016736401673640166,
 "intervention_rate": 0.8503118503118503,
 "bank_best_rate": 0.14345114345114346,
 "truncated_suffix_rate": 0.006552321552321552,
 "capped_suffix_rate": 0.9757241857241857,
 "capped_over_1d_suffix_rate": 0.04115384615384615,
 "mean_capped_days_per_suffix": 0.39531403847400054
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   5              3          0.023          0.041          0.246          0.343
               angebot_nachlegen        time 189            154          0.357         -0.158          0.468          0.229
               angebot_nachlegen         NaN   1              0            NaN            NaN          2.128          0.287
            annehmen_bei_konzept        time 118            115          1.953         -0.046          2.028          0.073
annehmen_nach_vervollstaendigung conformance   3              2          2.846          0.019          4.705          0.509
annehmen_nach_vervollstaendigung        time  42             40          2.123         -0.032          2.631          0.143
                    handle_leads        time 121             95          0.278          0.017          1.045          0.089
                    handle_leads         NaN   2              0            NaN            NaN          0.722          0.098
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 481,
 "pred_T_mean": 17.8564859584679,
 "real_remaining_mean": 20.388467038595294,
 "T_bias_days": -2.53198108012739,
 "T_mae_days": 11.372205885182039,
 "T_spearman": 0.035141820722733585,
 "pred_D_mean": 0.8035481635481635,
 "real_case_D_mean": 0.6756756756756757,
 "D_bias": 0.1278724878724879,
 "D_spearman": 0.11512994391996872,
 "by_point": {
  "angebot_nachlegen": {
   "n": 195,
   "T_bias": -4.01,
   "D_bias": 0.22
  },
  "annehmen_bei_konzept": {
   "n": 118,
   "T_bias": -1.74,
   "D_bias": 0.04
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 45,
   "T_bias": -3.54,
   "D_bias": 0.14
  },
  "handle_leads": {
   "n": 123,
   "T_bias": -0.58,
   "D_bias": 0.06
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 107.0      0.544    1.900       0.280   0.144
            annehmen_bei_konzept  52.0      2.039    1.947       0.154   0.206
annehmen_nach_vervollstaendigung  23.0     -1.865    3.771       0.261   0.229
                    handle_leads   9.0     -7.796    7.060       0.556   0.556
                   kein Eingriff   9.0     -9.218    7.472       0.000   0.167
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   2.0     13.371    2.042       2.500   1.500
kein Eingriff   9.0     -9.218    7.472       0.000   0.167
         time 189.0      0.130    1.324       0.233   0.104
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 9
}
```