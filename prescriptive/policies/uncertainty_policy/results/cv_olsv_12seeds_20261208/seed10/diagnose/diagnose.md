# Diagnose seed10

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 1.8106657934654515,
 "descriptive_paired_case_se_days": 1.457465731432306,
 "mean_deviation_change": 0.005,
 "descriptive_paired_case_se_deviations": 0.12471021686676187,
 "conformance_change_percentage_points": -5.000000000000004
}
```
## Kennzahlen
```
{
 "decision_points": 486,
 "options_evaluated": 972,
 "options_excluded_epistemic": 27,
 "epistemic_exclusion_rate": 0.027777777777777776,
 "abstentions": 4,
 "abstention_rate": 0.00823045267489712,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 0.9978835978835979,
 "time_optimization_rate": 0.9813278008298755,
 "conformance_optimization_rate": 0.01867219917012448,
 "intervention_rate": 0.8724279835390947,
 "bank_best_rate": 0.11934156378600823,
 "truncated_suffix_rate": 0.008093278463648833,
 "capped_suffix_rate": 0.9740089163237311,
 "capped_over_1d_suffix_rate": 0.05746570644718793,
 "mean_capped_days_per_suffix": 0.7181312826493864
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   8              6          0.441          0.072          2.476          0.678
               angebot_nachlegen        time 186            149          0.103          0.043          1.951          0.350
               angebot_nachlegen         NaN   3              0            NaN            NaN          1.572          0.316
            annehmen_bei_konzept        time 123            117          2.211         -0.151          2.306          0.097
annehmen_nach_vervollstaendigung        time  41             34          1.355          0.064          1.814          0.159
                    handle_leads conformance   1              1         -1.425          0.343          1.650          0.057
                    handle_leads        time 123            117          0.459          0.038          1.982          0.114
                    handle_leads         NaN   1              0            NaN            NaN          2.038          0.063
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 486,
 "pred_T_mean": 20.4182915210305,
 "real_remaining_mean": 19.70913817704477,
 "T_bias_days": 0.7091533439857326,
 "T_mae_days": 12.129525743354044,
 "T_spearman": 0.045945349090349336,
 "pred_D_mean": 0.8435322359396433,
 "real_case_D_mean": 0.6213991769547325,
 "D_bias": 0.22213305898491084,
 "D_spearman": 0.12870495172648777,
 "by_point": {
  "angebot_nachlegen": {
   "n": 197,
   "T_bias": 0.1,
   "D_bias": 0.22
  },
  "annehmen_bei_konzept": {
   "n": 123,
   "T_bias": 0.89,
   "D_bias": 0.2
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 41,
   "T_bias": -0.02,
   "D_bias": 0.59
  },
  "handle_leads": {
   "n": 125,
   "T_bias": 1.72,
   "D_bias": 0.12
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 102.0      2.181    1.962      -0.098   0.172
            annehmen_bei_konzept  54.0      1.305    3.404       0.204   0.215
annehmen_nach_vervollstaendigung  18.0     -0.225    3.983      -0.444   0.271
                    handle_leads  16.0      0.358    3.351       0.500   0.736
                   kein Eingriff  10.0      6.757    6.513       0.000   0.471
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   5.0     13.726    4.610       0.800   0.860
kein Eingriff  10.0      6.757    6.513       0.000   0.471
         time 185.0      1.221    1.526      -0.016   0.131
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 10
}
```