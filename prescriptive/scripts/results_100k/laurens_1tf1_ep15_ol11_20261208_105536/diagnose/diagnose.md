# Diagnose policy

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 2.3789730044762725,
 "descriptive_paired_case_se_days": 1.422701927944252,
 "mean_deviation_change": 0.16,
 "descriptive_paired_case_se_deviations": 0.11807501235533946,
 "conformance_change_percentage_points": -4.499999999999998
}
```
## Kennzahlen
```
{
 "decision_points": 816,
 "options_evaluated": 1830,
 "options_excluded_epistemic": 15,
 "epistemic_exclusion_rate": 0.00819672131147541,
 "abstentions": 0,
 "abstention_rate": 0.0,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.36887254901960786,
 "conformance_optimization_rate": 0.6311274509803921,
 "intervention_rate": 0.7659313725490197,
 "bank_best_rate": 0.2340686274509804,
 "truncated_suffix_rate": 0.024171220400728596,
 "capped_suffix_rate": 0.6948360655737705,
 "capped_over_1d_suffix_rate": 0.04517850637522769,
 "mean_capped_days_per_suffix": 1.4860444022946646
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
            annehmen_bei_konzept conformance  41             31         -0.120          0.198          1.776          0.142
            annehmen_bei_konzept        time   4              3         -0.277          0.153          1.659          0.245
annehmen_nach_vervollstaendigung conformance 144            114          0.924          0.196          2.478          0.149
annehmen_nach_vervollstaendigung        time  25             20          1.051          0.271          1.811          0.200
       channel+angebot_nachlegen conformance 102             84          0.488          0.160          3.490          0.464
       channel+angebot_nachlegen        time  96             61          1.052         -0.003          3.445          0.529
                    handle_leads conformance 107             92          0.169          0.290          1.378          0.216
                    handle_leads        time  13             13          0.837          0.297          1.792          0.203
   neues_angebot_beim_nachfassen conformance 121             91          0.110          0.125          1.370          0.296
   neues_angebot_beim_nachfassen        time 163            116          0.606         -0.046          1.293          0.329
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 816,
 "pred_T_mean": 23.76783571653386,
 "real_remaining_mean": 19.646932426587778,
 "T_bias_days": 4.120903289946082,
 "T_mae_days": 11.521497106113326,
 "T_spearman": 0.21651613780954784,
 "pred_D_mean": 1.628794934640523,
 "real_case_D_mean": 1.0894607843137254,
 "D_bias": 0.5393341503267974,
 "D_spearman": 0.2813423361746195,
 "by_point": {
  "annehmen_bei_konzept": {
   "n": 45,
   "T_bias": 3.74,
   "D_bias": 0.51
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 169,
   "T_bias": 4.85,
   "D_bias": 0.73
  },
  "channel+angebot_nachlegen": {
   "n": 198,
   "T_bias": 3.31,
   "D_bias": 0.49
  },
  "handle_leads": {
   "n": 120,
   "T_bias": 3.36,
   "D_bias": 0.66
  },
  "neues_angebot_beim_nachfassen": {
   "n": 284,
   "T_bias": 4.63,
   "D_bias": 0.41
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
            annehmen_bei_konzept  6.0     11.173   11.207       2.000   0.730
annehmen_nach_vervollstaendigung 28.0      1.687    4.549       0.429   0.238
       channel+angebot_nachlegen 57.0      4.437    2.631       0.070   0.266
                    handle_leads 24.0      1.692    4.152       0.375   0.442
                   kein Eingriff  5.0     -0.046    6.032       0.200   0.490
   neues_angebot_beim_nachfassen 80.0      0.853    2.099      -0.075   0.143
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance 119.0      2.158    1.848       0.319   0.155
kein Eingriff   5.0     -0.046    6.032       0.200   0.490
         time  76.0      2.884    2.363      -0.092   0.190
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