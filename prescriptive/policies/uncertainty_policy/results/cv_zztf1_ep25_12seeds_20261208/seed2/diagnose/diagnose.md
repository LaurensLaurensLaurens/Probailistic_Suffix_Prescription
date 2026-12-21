# Diagnose seed2

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 2.6098886127381364,
 "descriptive_paired_case_se_days": 1.4886148677284774,
 "mean_deviation_change": 0.18,
 "descriptive_paired_case_se_deviations": 0.1350153536774363,
 "conformance_change_percentage_points": -9.499999999999996
}
```
## Kennzahlen
```
{
 "decision_points": 489,
 "options_evaluated": 978,
 "options_excluded_epistemic": 18,
 "epistemic_exclusion_rate": 0.018404907975460124,
 "abstentions": 1,
 "abstention_rate": 0.002044989775051125,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9836065573770492,
 "conformance_optimization_rate": 0.01639344262295082,
 "intervention_rate": 0.8425357873210634,
 "bank_best_rate": 0.1554192229038855,
 "truncated_suffix_rate": 0.00629175187457396,
 "capped_suffix_rate": 0.9779822767552829,
 "capped_over_1d_suffix_rate": 0.0417280163599182,
 "mean_capped_days_per_suffix": 0.39333007898816713
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   4              3          0.054          0.057          0.647          0.292
               angebot_nachlegen        time 188            153          0.376         -0.166          0.451          0.238
               angebot_nachlegen         NaN   1              0            NaN            NaN          0.191          0.280
            annehmen_bei_konzept        time 116            114          1.984         -0.008          2.059          0.077
annehmen_nach_vervollstaendigung conformance   4              2          3.161          0.103          4.771          0.299
annehmen_nach_vervollstaendigung        time  50             50          2.421          0.035          2.593          0.120
                    handle_leads        time 126             90          0.206          0.017          0.971          0.089
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 489,
 "pred_T_mean": 17.90936263560498,
 "real_remaining_mean": 19.504577855443124,
 "T_bias_days": -1.5952152198381435,
 "T_mae_days": 10.57816605273074,
 "T_spearman": 0.07536098619272712,
 "pred_D_mean": 0.8057532379004771,
 "real_case_D_mean": 0.7505112474437627,
 "D_bias": 0.055241990456714365,
 "D_spearman": 0.0862181563440723,
 "by_point": {
  "angebot_nachlegen": {
   "n": 193,
   "T_bias": -3.21,
   "D_bias": 0.18
  },
  "annehmen_bei_konzept": {
   "n": 116,
   "T_bias": -0.5,
   "D_bias": -0.07
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 54,
   "T_bias": -3.71,
   "D_bias": 0.11
  },
  "handle_leads": {
   "n": 126,
   "T_bias": 0.78,
   "D_bias": -0.05
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 110.0      2.000    2.004       0.118   0.168
            annehmen_bei_konzept  60.0      2.193    2.806       0.217   0.310
annehmen_nach_vervollstaendigung  19.0      7.528    4.317       0.632   0.308
                    handle_leads   6.0     10.752    5.171       0.000   0.258
                   kein Eingriff   5.0     -7.417   13.358      -0.400   0.510
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   2.0     35.364   34.314       1.500   0.500
kein Eingriff   5.0     -7.417   13.358      -0.400   0.510
         time 193.0      2.530    1.466       0.181   0.139
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 5
}
```