# Diagnose seed5

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 3.3234207504794564,
 "descriptive_paired_case_se_days": 1.2882983488943922,
 "mean_deviation_change": 0.03,
 "descriptive_paired_case_se_deviations": 0.10911015134087268,
 "conformance_change_percentage_points": -9.499999999999996
}
```
## Kennzahlen
```
{
 "decision_points": 467,
 "options_evaluated": 934,
 "options_excluded_epistemic": 21,
 "epistemic_exclusion_rate": 0.022483940042826552,
 "abstentions": 3,
 "abstention_rate": 0.006423982869379015,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9849137931034483,
 "conformance_optimization_rate": 0.015086206896551725,
 "intervention_rate": 0.8115631691648822,
 "bank_best_rate": 0.18201284796573874,
 "truncated_suffix_rate": 0.007016416845110635,
 "capped_suffix_rate": 0.9768772305496074,
 "capped_over_1d_suffix_rate": 0.0408779443254818,
 "mean_capped_days_per_suffix": 0.3966535354122076
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   1              0          0.000          0.000          0.323          0.183
               angebot_nachlegen        time 191            135          0.270         -0.114          0.411          0.230
               angebot_nachlegen         NaN   1              0            NaN            NaN          0.345          0.080
            annehmen_bei_konzept        time 109            108          2.009         -0.029          2.098          0.084
annehmen_nach_vervollstaendigung conformance   6              5          4.740          0.132          6.262          0.313
annehmen_nach_vervollstaendigung        time  45             44          2.531         -0.023          2.871          0.144
annehmen_nach_vervollstaendigung         NaN   2              0            NaN            NaN          1.899          0.033
                    handle_leads        time 112             87          0.233          0.024          0.955          0.092
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 467,
 "pred_T_mean": 17.954376217679485,
 "real_remaining_mean": 18.13564888496246,
 "T_bias_days": -0.18127266728297417,
 "T_mae_days": 10.93375309246946,
 "T_spearman": 0.037305923774203636,
 "pred_D_mean": 0.8171948608137045,
 "real_case_D_mean": 0.563169164882227,
 "D_bias": 0.25402569593147756,
 "D_spearman": 0.17900194525149296,
 "by_point": {
  "angebot_nachlegen": {
   "n": 193,
   "T_bias": -1.05,
   "D_bias": 0.29
  },
  "annehmen_bei_konzept": {
   "n": 109,
   "T_bias": -0.14,
   "D_bias": 0.19
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 53,
   "T_bias": -0.07,
   "D_bias": 0.42
  },
  "handle_leads": {
   "n": 112,
   "T_bias": 1.23,
   "D_bias": 0.17
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 88.0      5.200    1.736      -0.102   0.174
            annehmen_bei_konzept 55.0      2.415    3.127       0.145   0.173
annehmen_nach_vervollstaendigung 26.0      2.616    3.592      -0.192   0.319
                    handle_leads 11.0      5.550    4.158       1.091   0.694
                   kein Eingriff 20.0     -2.740    2.562       0.000   0.218
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   2.0      4.113    6.218       0.500   0.500
kein Eingriff  20.0     -2.740    2.562       0.000   0.218
         time 178.0      3.996    1.410       0.028   0.120
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 20
}
```