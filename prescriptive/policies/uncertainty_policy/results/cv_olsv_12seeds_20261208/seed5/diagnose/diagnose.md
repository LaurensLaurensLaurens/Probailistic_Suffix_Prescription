# Diagnose seed5

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 3.5765565287016203,
 "descriptive_paired_case_se_days": 1.1778860844997743,
 "mean_deviation_change": -0.04,
 "descriptive_paired_case_se_deviations": 0.10955368569907294,
 "conformance_change_percentage_points": -2.0000000000000018
}
```
## Kennzahlen
```
{
 "decision_points": 476,
 "options_evaluated": 952,
 "options_excluded_epistemic": 27,
 "epistemic_exclusion_rate": 0.028361344537815126,
 "abstentions": 4,
 "abstention_rate": 0.008403361344537815,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 0.9989189189189189,
 "time_optimization_rate": 0.9809322033898306,
 "conformance_optimization_rate": 0.019067796610169493,
 "intervention_rate": 0.8634453781512605,
 "bank_best_rate": 0.12815126050420167,
 "truncated_suffix_rate": 0.008112745098039215,
 "capped_suffix_rate": 0.9739915966386554,
 "capped_over_1d_suffix_rate": 0.055353641456582635,
 "mean_capped_days_per_suffix": 0.694666505529821
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   7              4          0.185          0.107          1.441          0.368
               angebot_nachlegen        time 188            153          0.152          0.021          1.897          0.341
            annehmen_bei_konzept        time 113            105          2.020         -0.152          2.178          0.098
            annehmen_bei_konzept         NaN   3              0            NaN            NaN          1.994          0.054
annehmen_nach_vervollstaendigung conformance   2              1          2.064          0.170          4.172          0.215
annehmen_nach_vervollstaendigung        time  51             46          1.632          0.070          2.085          0.116
                    handle_leads        time 111            102          0.490          0.013          1.982          0.114
                    handle_leads         NaN   1              0            NaN            NaN          1.698          0.007
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 476,
 "pred_T_mean": 20.42140242257833,
 "real_remaining_mean": 18.407038506639008,
 "T_bias_days": 2.0143639159393203,
 "T_mae_days": 10.885265102726043,
 "T_spearman": 0.044523294918761946,
 "pred_D_mean": 0.8507983193277311,
 "real_case_D_mean": 0.5189075630252101,
 "D_bias": 0.33189075630252096,
 "D_spearman": 0.1133730452909725,
 "by_point": {
  "angebot_nachlegen": {
   "n": 195,
   "T_bias": 1.95,
   "D_bias": 0.32
  },
  "annehmen_bei_konzept": {
   "n": 116,
   "T_bias": 1.6,
   "D_bias": 0.34
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 53,
   "T_bias": 2.14,
   "D_bias": 0.34
  },
  "handle_leads": {
   "n": 112,
   "T_bias": 2.49,
   "D_bias": 0.34
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 108.0      0.967    1.655       0.028   0.143
            annehmen_bei_konzept  49.0      8.774    2.376      -0.041   0.270
annehmen_nach_vervollstaendigung  19.0      5.105    3.738      -0.105   0.285
                    handle_leads  12.0      5.313    4.534      -0.417   0.529
                   kein Eingriff  12.0      1.684    2.180      -0.167   0.167
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   3.0    -11.174    3.544       2.333   1.333
kein Eingriff  12.0      1.684    2.180      -0.167   0.167
         time 185.0      3.938    1.257      -0.070   0.114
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