# Diagnose seed2

## Kopfzahlen
```
{
 "cases": 200,
 "mean_gain_days": 3.5166576265736693,
 "descriptive_paired_case_se_days": 1.2632158458650231,
 "mean_deviation_change": 0.065,
 "descriptive_paired_case_se_deviations": 0.1289847289469088,
 "conformance_change_percentage_points": -2.0000000000000018
}
```
## Kennzahlen
```
{
 "decision_points": 495,
 "options_evaluated": 990,
 "options_excluded_epistemic": 27,
 "epistemic_exclusion_rate": 0.02727272727272727,
 "abstentions": 2,
 "abstention_rate": 0.00404040404040404,
 "erm_activation_rate_time": 1.0,
 "erm_activation_rate_conformance": 1.0,
 "time_optimization_rate": 0.9594320486815415,
 "conformance_optimization_rate": 0.04056795131845842,
 "intervention_rate": 0.806060606060606,
 "bank_best_rate": 0.1898989898989899,
 "truncated_suffix_rate": 0.007663299663299664,
 "capped_suffix_rate": 0.9741515151515151,
 "capped_over_1d_suffix_rate": 0.05644781144781145,
 "mean_capped_days_per_suffix": 0.6938413322209395
}
```
## Punkt × Modus
```
                           point        mode   n  interventions  mean_gain_V_T  mean_gain_V_D  pred_T_spread  pred_D_spread
               angebot_nachlegen conformance  11              6          0.042          0.017          2.051          0.411
               angebot_nachlegen        time 180            120          0.122          0.030          1.855          0.345
            annehmen_bei_konzept conformance   2              1          0.049          0.029          1.493          0.092
            annehmen_bei_konzept        time 125            116          1.983         -0.136          2.110          0.108
            annehmen_bei_konzept         NaN   2              0            NaN            NaN          1.888          0.127
annehmen_nach_vervollstaendigung conformance   7              3          1.881          0.034          3.717          0.273
annehmen_nach_vervollstaendigung        time  42             39          1.550          0.007          2.071          0.163
                    handle_leads        time 126            114          0.504          0.048          2.115          0.111
```

## Kalibrierung (angewandte Option/Bank, Policy-Arm)
```
{
 "decisions": 495,
 "pred_T_mean": 20.419231098452457,
 "real_remaining_mean": 19.26427164307403,
 "T_bias_days": 1.1549594553784293,
 "T_mae_days": 11.870588973959826,
 "T_spearman": 0.05256024394394513,
 "pred_D_mean": 0.8698787878787878,
 "real_case_D_mean": 0.6161616161616161,
 "D_bias": 0.2537171717171717,
 "D_spearman": 0.17368159829288837,
 "by_point": {
  "angebot_nachlegen": {
   "n": 191,
   "T_bias": 0.59,
   "D_bias": 0.31
  },
  "annehmen_bei_konzept": {
   "n": 129,
   "T_bias": 0.75,
   "D_bias": 0.26
  },
  "annehmen_nach_vervollstaendigung": {
   "n": 49,
   "T_bias": 3.6,
   "D_bias": 0.13
  },
  "handle_leads": {
   "n": 126,
   "T_bias": 1.48,
   "D_bias": 0.21
  }
 }
}
```
## Gewinn je Fall nach erstem Eingriff
```
                     first_point    n  gain_days  gain_se  dev_change  dev_se
               angebot_nachlegen 87.0      6.998    1.822      -0.023   0.202
            annehmen_bei_konzept 62.0     -1.528    2.264       0.226   0.254
annehmen_nach_vervollstaendigung 14.0      2.565    4.457       0.000   0.182
                    handle_leads 17.0      4.919    5.030       0.294   0.586
                   kein Eingriff 20.0      3.486    4.009      -0.200   0.156
```

```
   first_mode     n  gain_days  gain_se  dev_change  dev_se
  conformance   5.0     10.913    7.393       1.600   0.245
kein Eingriff  20.0      3.486    4.009      -0.200   0.156
         time 175.0      3.309    1.356       0.051   0.145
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