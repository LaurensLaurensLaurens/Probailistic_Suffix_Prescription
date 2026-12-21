# Diagnose cv_online_200_tf1ep15_20261208

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 0.06558525240943283,
 "descriptive_paired_case_se_days": 1.5323595800101666,
 "mean_deviation_change": 0.265,
 "descriptive_paired_case_se_deviations": 0.132709964484084,
 "conformance_change_percentage_points": -3.4999999999999973
}
```
## Kennzahlen
```
{
 "decision_points": 828,
 "options_evaluated": 1853,
 "options_excluded_epistemic": 15,
 "epistemic_exclusion_rate": 0.008094981111710739,
 "abstentions": 0,
 "abstention_rate": 0.0,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.18719806763285024,
 "conformance_optimization_rate": 0.8128019323671497,
 "intervention_rate": 0.7306763285024155,
 "bank_best_rate": 0.2693236714975845,
 "truncated_suffix_rate": 0.027272890807699228,
 "capped_suffix_rate": 0.5992372728908077,
 "capped_over_1d_suffix_rate": 0.07135276128800144,
 "mean_capped_days_per_suffix": 3.6718975430995253
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
            annehmen_bei_konzept conformance  58             38         -0.244          0.120          1.374          0.164
            annehmen_bei_konzept        time   1              1          0.079         -0.015          0.361          0.063
annehmen_nach_vervollstaendigung conformance 157            119          1.056          0.182          2.540          0.126
annehmen_nach_vervollstaendigung        time   7              6          1.102          0.173          2.000          0.187
       channel+angebot_nachlegen conformance 152            121          0.102          0.197          2.224          0.412
       channel+angebot_nachlegen        time  45             33          0.465          0.091          2.093          0.520
                    handle_leads conformance 119             90          0.072          0.235          1.057          0.219
                    handle_leads        time   1              1          0.001          0.040          0.893          0.350
   neues_angebot_beim_nachfassen conformance 187            135          0.213          0.119          2.430          0.392
   neues_angebot_beim_nachfassen        time 101             61          0.351          0.074          1.845          0.407
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 828,
 "pred_T_mean": 25.282345831405326,
 "real_remaining_mean": 21.444387994290885,
 "T_bias_days": 3.8379578371144425,
 "T_mae_days": 13.20071387370027,
 "T_spearman": 0.013080013335524212,
 "pred_D_mean": 1.8576328502415458,
 "real_case_D_mean": 1.214975845410628,
 "D_bias": 0.6426570048309179,
 "D_spearman": 0.30794192652965857,
 "by_point": {
  "annehmen_bei_konzept": {
   "n": 59,
   "T_bias": 2.75,
   "D_bias": 0.61
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 164,
   "T_bias": 2.11,
   "D_bias": 0.93
  },
  "channel+angebot_nachlegen": {
   "n": 197,
   "T_bias": 2.26,
   "D_bias": 0.61
  },
  "handle_leads": {
   "n": 120,
   "T_bias": 1.91,
   "D_bias": 0.68
  },
  "neues_angebot_beim_nachfassen": {
   "n": 288,
   "T_bias": 6.93,
   "D_bias": 0.49
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
            annehmen_bei_konzept  5.0      4.508   13.474      -0.200   0.200
annehmen_nach_vervollstaendigung 28.0     -1.204    3.468       0.214   0.269
       channel+angebot_nachlegen 74.0     -0.473    2.816       0.243   0.206
                    handle_leads 18.0      0.820    3.952       0.944   0.545
                   kein Eingriff  3.0     -3.567    7.400       1.333   1.333
   neues_angebot_beim_nachfassen 72.0      0.767    2.522       0.125   0.242
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance 152.0     -0.298    1.689       0.362   0.158
kein Eingriff   3.0     -3.567    7.400       1.333   1.333
         time  45.0      1.535    3.724      -0.133   0.228
```

## Prüfungen
```
{
 "sampling_fallbacks": 0,
 "scored_truncated_cases_bank": 0,
 "scored_truncated_cases_policy": 0,
 "paired_verified": true,
 "decisions_without_summaries": 0,
 "cases_never_intervened": 3
}
```