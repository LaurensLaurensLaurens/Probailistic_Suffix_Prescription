# Diagnose seed8

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": -0.5214623032590272,
 "descriptive_paired_case_se_days": 1.2386446489750538,
 "mean_deviation_change": 0.03,
 "descriptive_paired_case_se_deviations": 0.12738380260389914,
 "conformance_change_percentage_points": -1.5000000000000013
}
```
## Kennzahlen
```
{
 "decision_points": 486,
 "options_evaluated": 972,
 "options_excluded_epistemic": 24,
 "epistemic_exclusion_rate": 0.024691358024691357,
 "abstentions": 2,
 "abstention_rate": 0.00411522633744856,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 0.9978902953586498,
 "time_optimization_rate": 0.9752066115702479,
 "conformance_optimization_rate": 0.024793388429752067,
 "intervention_rate": 0.8683127572016461,
 "bank_best_rate": 0.12757201646090535,
 "truncated_suffix_rate": 0.008065843621399177,
 "capped_suffix_rate": 0.9744513031550068,
 "capped_over_1d_suffix_rate": 0.05643689986282579,
 "mean_capped_days_per_suffix": 0.7124461305194593
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   6              4         -0.514          0.129          2.300          0.289
               angebot_nachlegen        time 184            146          0.157          0.025          2.015          0.319
               angebot_nachlegen         NaN   2              0            NaN            NaN          1.308          0.317
            annehmen_bei_konzept        time 115            109          2.009         -0.123          2.122          0.099
annehmen_nach_vervollstaendigung conformance   5              4          1.622          0.069          3.299          0.244
annehmen_nach_vervollstaendigung        time  54             50          1.563          0.086          2.085          0.147
                    handle_leads conformance   1              1         -3.175          0.646          3.350          0.107
                    handle_leads        time 119            108          0.456          0.065          2.142          0.113
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 486,
 "pred_T_mean": 20.479330813688968,
 "real_remaining_mean": 18.97427492316369,
 "T_bias_days": 1.50505589052528,
 "T_mae_days": 11.454743459967132,
 "T_spearman": -0.002412580732754036,
 "pred_D_mean": 0.8429629629629629,
 "real_case_D_mean": 0.5802469135802469,
 "D_bias": 0.26271604938271603,
 "D_spearman": 0.11355970350892654,
 "by_point": {
  "angebot_nachlegen": {
   "n": 192,
   "T_bias": 1.18,
   "D_bias": 0.24
  },
  "annehmen_bei_konzept": {
   "n": 115,
   "T_bias": 1.86,
   "D_bias": 0.3
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 59,
   "T_bias": -0.18,
   "D_bias": 0.16
  },
  "handle_leads": {
   "n": 120,
   "T_bias": 2.52,
   "D_bias": 0.3
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 98.0     -1.327    1.667      -0.112   0.185
            annehmen_bei_konzept 56.0      0.948    2.533       0.000   0.289
annehmen_nach_vervollstaendigung 23.0     -4.376    3.114       0.435   0.225
                    handle_leads 12.0     10.744    6.845       0.417   0.417
                   kein Eingriff 11.0     -5.057    3.723       0.182   0.226
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   4.0     -3.892    5.135       2.250   0.750
kein Eingriff  11.0     -5.057    3.723       0.182   0.226
         time 185.0     -0.179    1.316      -0.027   0.134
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