# Diagnose seed3

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 3.5145448307017353,
 "descriptive_paired_case_se_days": 1.4054381119656798,
 "mean_deviation_change": 0.24,
 "descriptive_paired_case_se_deviations": 0.12803893880084383,
 "conformance_change_percentage_points": -9.999999999999998
}
```
## Kennzahlen
```
{
 "decision_points": 455,
 "options_evaluated": 910,
 "options_excluded_epistemic": 22,
 "epistemic_exclusion_rate": 0.024175824175824177,
 "abstentions": 1,
 "abstention_rate": 0.002197802197802198,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9801762114537445,
 "conformance_optimization_rate": 0.019823788546255508,
 "intervention_rate": 0.8901098901098901,
 "bank_best_rate": 0.1076923076923077,
 "truncated_suffix_rate": 0.007575091575091575,
 "capped_suffix_rate": 0.9734871794871794,
 "capped_over_1d_suffix_rate": 0.05619047619047619,
 "mean_capped_days_per_suffix": 0.7064498982250447
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   6              3          0.099          0.034          1.428          0.406
               angebot_nachlegen        time 189            156          0.172          0.037          1.999          0.336
            annehmen_bei_konzept        time 114            113          2.069         -0.129          2.171          0.096
annehmen_nach_vervollstaendigung conformance   3              3          0.805          0.069          2.951          0.244
annehmen_nach_vervollstaendigung        time  30             25          1.630          0.035          2.267          0.162
annehmen_nach_vervollstaendigung         NaN   1              0            NaN            NaN          0.489          0.150
                    handle_leads        time 112            105          0.495          0.033          2.113          0.114
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 455,
 "pred_T_mean": 20.369650703639106,
 "real_remaining_mean": 18.869227161361742,
 "T_bias_days": 1.500423542277363,
 "T_mae_days": 11.839765186744042,
 "T_spearman": 0.015082309297472757,
 "pred_D_mean": 0.8396776556776556,
 "real_case_D_mean": 0.6175824175824176,
 "D_bias": 0.22209523809523812,
 "D_spearman": 0.20527270441942363,
 "by_point": {
  "angebot_nachlegen": {
   "n": 195,
   "T_bias": 0.64,
   "D_bias": 0.2
  },
  "annehmen_bei_konzept": {
   "n": 114,
   "T_bias": 1.58,
   "D_bias": 0.3
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 34,
   "T_bias": 1.52,
   "D_bias": 0.01
  },
  "handle_leads": {
   "n": 112,
   "T_bias": 2.91,
   "D_bias": 0.24
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point     n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 121.0      3.476    1.966       0.190   0.167
            annehmen_bei_konzept  39.0      2.498    3.162       0.333   0.276
annehmen_nach_vervollstaendigung  18.0      9.009    3.695       0.333   0.572
                    handle_leads   8.0      7.151    5.650       0.250   0.164
                   kein Eingriff  14.0     -2.463    1.655       0.286   0.425
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   5.0      5.846    3.440       0.000   1.265
kein Eingriff  14.0     -2.463    1.655       0.286   0.425
         time 181.0      3.913    1.541       0.243   0.134
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 14
}
```