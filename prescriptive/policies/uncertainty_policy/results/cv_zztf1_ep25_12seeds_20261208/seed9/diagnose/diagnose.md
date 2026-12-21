# Diagnose seed9

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": -0.7279783853046871,
 "descriptive_paired_case_se_days": 1.3090690109225096,
 "mean_deviation_change": 0.08,
 "descriptive_paired_case_se_deviations": 0.1351269643054711,
 "conformance_change_percentage_points": -7.499999999999996
}
```
## Kennzahlen
```
{
 "decision_points": 466,
 "options_evaluated": 932,
 "options_excluded_epistemic": 17,
 "epistemic_exclusion_rate": 0.018240343347639486,
 "abstentions": 1,
 "abstention_rate": 0.002145922746781116,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9849462365591398,
 "conformance_optimization_rate": 0.015053763440860216,
 "intervention_rate": 0.8583690987124464,
 "bank_best_rate": 0.13948497854077252,
 "truncated_suffix_rate": 0.006316165951359085,
 "capped_suffix_rate": 0.9764091559370529,
 "capped_over_1d_suffix_rate": 0.04162017167381974,
 "mean_capped_days_per_suffix": 0.4071412891480064
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance   2              2          0.232          0.209          0.196          0.152
               angebot_nachlegen        time 190            154          0.350         -0.130          0.476          0.236
            annehmen_bei_konzept conformance   1              1          1.268          0.530          1.531          0.547
            annehmen_bei_konzept        time 108            106          2.044         -0.001          2.147          0.084
            annehmen_bei_konzept         NaN   1              0            NaN            NaN          2.555          0.057
annehmen_nach_vervollstaendigung conformance   4              1          1.873          0.106          5.457          0.544
annehmen_nach_vervollstaendigung        time  41             40          2.230          0.037          2.601          0.103
                    handle_leads        time 119             96          0.271          0.016          0.957          0.093
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 466,
 "pred_T_mean": 17.863185985031112,
 "real_remaining_mean": 19.457121544807833,
 "T_bias_days": -1.5939355597767286,
 "T_mae_days": 10.796960805119623,
 "T_spearman": 0.010370452939856353,
 "pred_D_mean": 0.7939270386266094,
 "real_case_D_mean": 0.7725321888412017,
 "D_bias": 0.021394849785407708,
 "D_spearman": 0.101877186172249,
 "by_point": {
  "angebot_nachlegen": {
   "n": 192,
   "T_bias": -3.11,
   "D_bias": 0.06
  },
  "annehmen_bei_konzept": {
   "n": 110,
   "T_bias": -0.86,
   "D_bias": 0.03
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 45,
   "T_bias": -2.44,
   "D_bias": -0.07
  },
  "handle_leads": {
   "n": 119,
   "T_bias": 0.5,
   "D_bias": -0.02
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 43.0     -5.014    3.431       0.186   0.258
            annehmen_bei_konzept 20.0     -0.818    3.843      -0.800   0.451
annehmen_nach_vervollstaendigung 26.0      1.180    2.937       0.192   0.309
                    handle_leads 96.0      1.058    1.879       0.188   0.203
                   kein Eingriff 15.0     -3.059    3.280       0.067   0.597
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
kein Eingriff  15.0     -3.059    3.280       0.067   0.597
         time 185.0     -0.539    1.391       0.081   0.138
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 15
}
```