# Zeiten je Event unter Teacher Forcing (Simulator v3, Bank-Fälle)

Echte Vorgeschichte und echtes Event je Schritt; nur der Abstand davor wird vorhergesagt. „gezogen“ = Mittel von max(0, μ + σz),
so wie draw_cases ihn ausgibt. Σ = Summe über den echten Pfad (Restzeitfehler ohne Pfadfehler). Werte in Tagen.

|  | simv3 | v3zd | v3zdb1 | v3zdms | v3zk |
|---|---|---|---|---|---|
| Abdeckung 80 % | 0.975 | 0.975 | 0.895 | 0.977 | 0.833 |
| CRPS | 0.378 | 0.377 | 0.372 | 0.370 | 0.242 |
| Fälle Summe | 1460.000 | 1460.000 | 1460.000 | 1460.000 | 1460.000 |
| Klasse richtig (argmax) | nan | nan | nan | nan | 0.771 |
| Korrelation Event-Mittel | 0.758 | 0.763 | 0.999 | 0.776 | 1.000 |
| P(echte Klasse) Mittel | nan | nan | nan | nan | 0.703 |
| Schritte | 30559.000 | 30559.000 | 30559.000 | 30559.000 | 30559.000 |
| Streuung Event-Mittel echt | 2.439 | 2.439 | 2.439 | 2.439 | 2.439 |
| Streuung Event-Mittel μ | 0.822 | 0.827 | 2.379 | 0.870 | 2.495 |
| gezogen Fehler | -0.024 | -0.036 | 0.184 | -0.010 | 0.034 |
| Σ echt Mittel | 13.922 | 13.922 | 13.922 | 13.922 | 13.922 |
| Σ gezogen Fehler | -0.793 | -1.056 | 3.442 | -0.468 | 0.621 |
| Σ gezogen MAE | 7.063 | 7.013 | 6.826 | 6.644 | 4.596 |
| Σ μ Fehler | -5.564 | -5.636 | 0.372 | -5.886 | 0.621 |
| μ Fehler | -0.264 | -0.268 | 0.022 | -0.284 | 0.034 |
| μ MAE | 0.571 | 0.569 | 0.581 | 0.557 | 0.393 |
| σ Median | 0.082 | 0.082 | 0.226 | 0.082 | 0.002 |

## simv3: Events mit dem längsten echten Abstand

| event | n | echt | echt_median | mu | mae | sigma | gezogen | abdeckung | crps |
|---|---|---|---|---|---|---|---|---|---|
| A_Cancelled|complete | 463.000 | 19.230 | 26.540 | 3.480 | 16.390 | 21.490 | 10.440 | 0.980 | 8.970 |
| W_Call after offers|resume | 1000.000 | 3.010 | 3.810 | 3.400 | 1.200 | 1.810 | 3.570 | 0.890 | 0.840 |
| W_Call after offers|ate_abort | 914.000 | 2.810 | 1.890 | 2.240 | 1.690 | 3.300 | 2.780 | 0.950 | 1.280 |
| O_Create Offer|complete | 744.000 | 1.740 | 0.000 | 0.940 | 1.320 | 1.830 | 1.320 | 0.940 | 0.970 |
| W_Call incomplete files|resume | 1489.000 | 1.090 | 0.070 | 1.010 | 1.370 | 2.280 | 1.510 | 0.930 | 1.010 |
| W_Call incomplete files|ate_abort | 569.000 | 0.910 | 0.180 | 0.930 | 0.820 | 1.710 | 1.250 | 0.950 | 0.610 |
| O_Accepted|complete | 835.000 | 0.790 | 0.040 | 0.470 | 0.890 | 1.420 | 0.850 | 0.950 | 0.620 |
| W_Complete application|start | 257.000 | 0.770 | 0.800 | 0.960 | 0.330 | 0.620 | 0.980 | 0.980 | 0.240 |
| W_Call after offers|start | 660.000 | 0.560 | 0.000 | 0.620 | 0.350 | 0.510 | 0.670 | 0.930 | 0.240 |
| W_Validate application|resume | 1967.000 | 0.540 | 0.070 | 0.570 | 0.620 | 1.040 | 0.760 | 0.920 | 0.430 |
| W_Complete application|resume | 391.000 | 0.470 | 0.000 | 0.500 | 0.700 | 2.830 | 1.410 | 0.960 | 0.690 |
| A_Denied|complete | 113.000 | 0.280 | 0.010 | 0.360 | 0.360 | 1.610 | 0.850 | 0.960 | 0.340 |

## v3zd: Events mit dem längsten echten Abstand

| event | n | echt | echt_median | mu | mae | sigma | gezogen | abdeckung | crps |
|---|---|---|---|---|---|---|---|---|---|
| A_Cancelled|complete | 463.000 | 19.230 | 26.540 | 3.530 | 16.360 | 20.770 | 10.190 | 0.970 | 9.050 |
| W_Call after offers|resume | 1000.000 | 3.010 | 3.810 | 3.370 | 1.210 | 1.730 | 3.530 | 0.870 | 0.840 |
| W_Call after offers|ate_abort | 914.000 | 2.810 | 1.890 | 2.280 | 1.690 | 3.210 | 2.770 | 0.940 | 1.270 |
| O_Create Offer|complete | 744.000 | 1.740 | 0.000 | 0.940 | 1.310 | 1.790 | 1.300 | 0.940 | 0.970 |
| W_Call incomplete files|resume | 1489.000 | 1.090 | 0.070 | 1.080 | 1.410 | 2.280 | 1.560 | 0.930 | 1.020 |
| W_Call incomplete files|ate_abort | 569.000 | 0.910 | 0.180 | 0.950 | 0.820 | 1.690 | 1.260 | 0.940 | 0.610 |
| O_Accepted|complete | 835.000 | 0.790 | 0.040 | 0.470 | 0.890 | 1.420 | 0.850 | 0.950 | 0.620 |
| W_Complete application|start | 257.000 | 0.770 | 0.800 | 0.970 | 0.340 | 0.610 | 1.000 | 0.970 | 0.250 |
| W_Call after offers|start | 660.000 | 0.560 | 0.000 | 0.560 | 0.340 | 0.460 | 0.600 | 0.930 | 0.230 |
| W_Validate application|resume | 1967.000 | 0.540 | 0.070 | 0.530 | 0.600 | 1.010 | 0.720 | 0.920 | 0.420 |
| W_Complete application|resume | 391.000 | 0.470 | 0.000 | 0.460 | 0.680 | 2.300 | 1.180 | 0.960 | 0.630 |
| A_Denied|complete | 113.000 | 0.280 | 0.010 | 0.350 | 0.350 | 1.650 | 0.860 | 0.970 | 0.340 |

## v3zdb1: Events mit dem längsten echten Abstand

| event | n | echt | echt_median | mu | mae | sigma | gezogen | abdeckung | crps |
|---|---|---|---|---|---|---|---|---|---|
| A_Cancelled|complete | 463.000 | 19.230 | 26.540 | 18.650 | 9.180 | 9.680 | 18.800 | 0.790 | 6.050 |
| W_Call after offers|resume | 1000.000 | 3.010 | 3.810 | 2.960 | 1.470 | 2.390 | 3.160 | 0.920 | 1.040 |
| W_Call after offers|ate_abort | 914.000 | 2.810 | 1.890 | 3.140 | 2.020 | 2.940 | 3.450 | 0.950 | 1.350 |
| O_Create Offer|complete | 744.000 | 1.740 | 0.000 | 1.650 | 1.560 | 2.020 | 2.040 | 0.880 | 1.030 |
| W_Call incomplete files|resume | 1489.000 | 1.090 | 0.070 | 1.090 | 1.430 | 2.360 | 1.600 | 0.930 | 1.040 |
| W_Call incomplete files|ate_abort | 569.000 | 0.910 | 0.180 | 0.980 | 0.940 | 1.520 | 1.260 | 0.900 | 0.620 |
| O_Accepted|complete | 835.000 | 0.790 | 0.040 | 1.040 | 1.090 | 1.500 | 1.270 | 0.860 | 0.740 |
| W_Complete application|start | 257.000 | 0.770 | 0.800 | 1.060 | 0.410 | 0.630 | 1.090 | 0.920 | 0.290 |
| W_Call after offers|start | 660.000 | 0.560 | 0.000 | 0.660 | 0.470 | 0.570 | 0.720 | 0.860 | 0.310 |
| W_Validate application|resume | 1967.000 | 0.540 | 0.070 | 0.660 | 0.660 | 1.000 | 0.810 | 0.920 | 0.450 |
| W_Complete application|resume | 391.000 | 0.470 | 0.000 | 0.560 | 0.740 | 1.300 | 0.850 | 0.960 | 0.540 |
| A_Denied|complete | 113.000 | 0.280 | 0.010 | 0.450 | 0.760 | 0.960 | 0.740 | 0.880 | 0.420 |

## v3zdms: Events mit dem längsten echten Abstand

| event | n | echt | echt_median | mu | mae | sigma | gezogen | abdeckung | crps |
|---|---|---|---|---|---|---|---|---|---|
| A_Cancelled|complete | 463.000 | 19.230 | 26.540 | 3.790 | 16.150 | 25.090 | 12.030 | 0.990 | 8.580 |
| W_Call after offers|resume | 1000.000 | 3.010 | 3.810 | 3.580 | 1.340 | 2.230 | 3.800 | 0.950 | 0.940 |
| W_Call after offers|ate_abort | 914.000 | 2.810 | 1.890 | 2.460 | 1.750 | 3.940 | 3.140 | 0.970 | 1.330 |
| O_Create Offer|complete | 744.000 | 1.740 | 0.000 | 0.990 | 1.280 | 1.970 | 1.400 | 0.950 | 0.950 |
| W_Call incomplete files|resume | 1489.000 | 1.090 | 0.070 | 0.700 | 1.230 | 2.610 | 1.430 | 0.930 | 0.980 |
| W_Call incomplete files|ate_abort | 569.000 | 0.910 | 0.180 | 0.580 | 0.730 | 1.860 | 1.070 | 0.930 | 0.580 |
| O_Accepted|complete | 835.000 | 0.790 | 0.040 | 0.360 | 0.880 | 1.270 | 0.720 | 0.940 | 0.630 |
| W_Complete application|start | 257.000 | 0.770 | 0.800 | 0.900 | 0.380 | 0.750 | 0.950 | 0.960 | 0.280 |
| W_Call after offers|start | 660.000 | 0.560 | 0.000 | 0.650 | 0.330 | 0.460 | 0.690 | 0.910 | 0.240 |
| W_Validate application|resume | 1967.000 | 0.540 | 0.070 | 0.540 | 0.610 | 1.130 | 0.780 | 0.930 | 0.430 |
| W_Complete application|resume | 391.000 | 0.470 | 0.000 | 0.190 | 0.540 | 1.670 | 0.770 | 0.950 | 0.510 |
| A_Denied|complete | 113.000 | 0.280 | 0.010 | 0.300 | 0.330 | 1.440 | 0.750 | 0.980 | 0.320 |

## v3zk: Events mit dem längsten echten Abstand

| event | n | echt | echt_median | mu | mae | sigma | gezogen | abdeckung | crps |
|---|---|---|---|---|---|---|---|---|---|
| A_Cancelled|complete | 463.000 | 19.230 | 26.540 | 19.610 | 5.780 | 7.520 | 19.610 | 0.720 | 3.430 |
| W_Call after offers|resume | 1000.000 | 3.010 | 3.810 | 3.050 | 0.870 | 1.600 | 3.050 | 0.810 | 0.540 |
| W_Call after offers|ate_abort | 914.000 | 2.810 | 1.890 | 3.240 | 1.920 | 2.680 | 3.240 | 0.830 | 1.200 |
| O_Create Offer|complete | 744.000 | 1.740 | 0.000 | 1.710 | 1.220 | 1.620 | 1.710 | 0.830 | 0.840 |
| W_Call incomplete files|resume | 1489.000 | 1.090 | 0.070 | 1.040 | 1.350 | 2.120 | 1.040 | 0.790 | 0.840 |
| W_Call incomplete files|ate_abort | 569.000 | 0.910 | 0.180 | 0.980 | 0.840 | 1.370 | 0.980 | 0.810 | 0.550 |
| O_Accepted|complete | 835.000 | 0.790 | 0.040 | 0.950 | 0.840 | 1.250 | 0.950 | 0.770 | 0.490 |
| W_Complete application|start | 257.000 | 0.770 | 0.800 | 1.020 | 0.360 | 0.580 | 1.020 | 0.870 | 0.230 |
| W_Call after offers|start | 660.000 | 0.560 | 0.000 | 0.530 | 0.350 | 0.400 | 0.530 | 0.820 | 0.210 |
| W_Validate application|resume | 1967.000 | 0.540 | 0.070 | 0.640 | 0.630 | 0.910 | 0.640 | 0.770 | 0.380 |
| W_Complete application|resume | 391.000 | 0.470 | 0.000 | 0.500 | 0.670 | 1.150 | 0.500 | 0.860 | 0.400 |
| A_Denied|complete | 113.000 | 0.280 | 0.010 | 0.490 | 0.430 | 0.660 | 0.490 | 0.810 | 0.240 |

## v3zk: je Zeitklasse

| klasse | Anteil echt | P vorhergesagt | echt Mittel in Klasse | n |
|---|---|---|---|---|
| 0–0.0006944 d | 0.579 | 0.584 | 0.000 | 17685.000 |
| 0.0006944–0.04167 d | 0.232 | 0.227 | 0.007 | 7096.000 |
| 0.04167–1 d | 0.093 | 0.090 | 0.324 | 2847.000 |
| 1–2.176 d | 0.021 | 0.023 | 1.596 | 649.000 |
| 2.176–3.786 d | 0.024 | 0.022 | 3.024 | 717.000 |
| 3.786–4.87 d | 0.019 | 0.020 | 4.131 | 581.000 |
| 4.87–7.753 d | 0.013 | 0.013 | 5.894 | 388.000 |
| 7.753–14.57 d | 0.007 | 0.008 | 10.938 | 215.000 |
| 14.57–26.13 d | 0.004 | 0.005 | 21.896 | 130.000 |
| 26.13–27.66 d | 0.005 | 0.005 | 26.991 | 149.000 |
| 27.66–30.37 d | 0.003 | 0.004 | 30.144 | 102.000 |
