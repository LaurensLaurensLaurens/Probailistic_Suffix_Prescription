# Diagnose seed8

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": -0.6703055290707173,
 "descriptive_paired_case_se_days": 1.2236850191051485,
 "mean_deviation_change": 0.28,
 "descriptive_paired_case_se_deviations": 0.1405588272560567,
 "conformance_change_percentage_points": -10.499999999999998
}
```
## Kennzahlen
```
{
 "decision_points": 479,
 "options_evaluated": 958,
 "options_excluded_epistemic": 13,
 "epistemic_exclusion_rate": 0.013569937369519834,
 "abstentions": 1,
 "abstention_rate": 0.0020876826722338203,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 0.9989417989417989,
 "time_optimization_rate": 0.9811715481171548,
 "conformance_optimization_rate": 0.01882845188284519,
 "intervention_rate": 0.8580375782881002,
 "bank_best_rate": 0.13987473903966596,
 "truncated_suffix_rate": 0.006854558107167711,
 "capped_suffix_rate": 0.9774565066109951,
 "capped_over_1d_suffix_rate": 0.04161099512874043,
 "mean_capped_days_per_suffix": 0.397424563256665
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   6              2          0.050          0.007          1.183          0.276
               angebot_nachlegen        time 186            148          0.362         -0.164          0.467          0.227
            annehmen_bei_konzept        time 116            115          2.165         -0.035          2.184          0.085
            annehmen_bei_konzept         NaN   1              0            NaN            NaN          1.550          0.087
annehmen_nach_vervollstaendigung conformance   3              2          2.296          0.037          4.806          0.158
annehmen_nach_vervollstaendigung        time  47             42          2.311         -0.005          2.976          0.183
                    handle_leads        time 120            102          0.274          0.017          1.028          0.100
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 479,
 "pred_T_mean": 17.973448912905642,
 "real_remaining_mean": 18.995233115181318,
 "T_bias_days": -1.0217842022756745,
 "T_mae_days": 10.293148690366605,
 "T_spearman": 0.0768583869812458,
 "pred_D_mean": 0.8218162839248434,
 "real_case_D_mean": 0.8496868475991649,
 "D_bias": -0.027870563674321485,
 "D_spearman": 0.07952988245278908,
 "by_point": {
  "angebot_nachlegen": {
   "n": 192,
   "T_bias": -2.42,
   "D_bias": 0.03
  },
  "annehmen_bei_konzept": {
   "n": 117,
   "T_bias": -0.28,
   "D_bias": 0.03
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 50,
   "T_bias": -2.46,
   "D_bias": -0.39
  },
  "handle_leads": {
   "n": 120,
   "T_bias": 1.1,
   "D_bias": -0.04
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 108.0     -2.935    1.752       0.037   0.189
            annehmen_bei_konzept  43.0      4.178    2.723       0.349   0.272
annehmen_nach_vervollstaendigung  24.0     -3.312    3.009       1.125   0.486
                    handle_leads   7.0     10.646    5.944      -0.429   0.429
                   kein Eingriff  18.0      0.460    2.283       0.722   0.484
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   2.0    -26.650    6.206       1.500   0.500
kein Eingriff  18.0      0.460    2.283       0.722   0.484
         time 180.0     -0.495    1.325       0.222   0.148
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 18
}
```