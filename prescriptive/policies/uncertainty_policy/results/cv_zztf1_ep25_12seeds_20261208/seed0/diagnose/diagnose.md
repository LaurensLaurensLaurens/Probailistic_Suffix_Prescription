# Diagnose seed0

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 1.7049608378402779,
 "descriptive_paired_case_se_days": 1.2834187900399685,
 "mean_deviation_change": 0.26,
 "descriptive_paired_case_se_deviations": 0.13640023873009952,
 "conformance_change_percentage_points": -12.0
}
```
## Kennzahlen
```
{
 "decision_points": 487,
 "options_evaluated": 974,
 "options_excluded_epistemic": 19,
 "epistemic_exclusion_rate": 0.019507186858316223,
 "abstentions": 2,
 "abstention_rate": 0.004106776180698152,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 0.9989528795811519,
 "time_optimization_rate": 0.9896907216494846,
 "conformance_optimization_rate": 0.010309278350515464,
 "intervention_rate": 0.8459958932238193,
 "bank_best_rate": 0.14989733059548255,
 "truncated_suffix_rate": 0.006533196440793977,
 "capped_suffix_rate": 0.9758590006844627,
 "capped_over_1d_suffix_rate": 0.042067077344284734,
 "mean_capped_days_per_suffix": 0.39930168509149183
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   1              0          0.000          0.000          0.049          0.113
               angebot_nachlegen        time 196            155          0.303         -0.127          0.444          0.237
            annehmen_bei_konzept        time 119            116          2.071         -0.026          2.118          0.062
            annehmen_bei_konzept         NaN   1              0            NaN            NaN          2.196          0.073
annehmen_nach_vervollstaendigung conformance   4              3          1.783          0.160          6.232          0.403
annehmen_nach_vervollstaendigung        time  38             38          2.544          0.003          2.702          0.090
                    handle_leads        time 127            100          0.254          0.020          0.930          0.104
                    handle_leads         NaN   1              0            NaN            NaN          0.665          0.167
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 487,
 "pred_T_mean": 17.98534342530142,
 "real_remaining_mean": 18.66441412803751,
 "T_bias_days": -0.6790707027360843,
 "T_mae_days": 11.203179601980002,
 "T_spearman": 0.02007539063620122,
 "pred_D_mean": 0.7936276522929501,
 "real_case_D_mean": 0.7494866529774127,
 "D_bias": 0.04414099931553732,
 "D_spearman": 0.11722872162932482,
 "by_point": {
  "angebot_nachlegen": {
   "n": 197,
   "T_bias": -1.84,
   "D_bias": 0.08
  },
  "annehmen_bei_konzept": {
   "n": 120,
   "T_bias": -0.33,
   "D_bias": 0.06
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 42,
   "T_bias": -1.66,
   "D_bias": -0.17
  },
  "handle_leads": {
   "n": 128,
   "T_bias": 1.11,
   "D_bias": 0.04
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 96.0      0.198    1.931       0.417   0.171
            annehmen_bei_konzept 63.0      4.609    2.086       0.143   0.280
annehmen_nach_vervollstaendigung 18.0     -5.240    4.951       0.611   0.578
                    handle_leads 15.0      7.060    4.651      -0.200   0.439
                   kein Eingriff  8.0      2.505    2.911      -0.625   0.420
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   1.0    -30.378      NaN       1.000     NaN
kein Eingriff   8.0      2.505    2.911      -0.625   0.420
         time 191.0      1.839    1.328       0.293   0.141
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 8
}
```