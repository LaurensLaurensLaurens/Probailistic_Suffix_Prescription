# Prüfung ZDSVTD final (2026-11-26 22:36)

## Optionssignal (200 Testentscheidungen je Punkt, 100 Ziehungen)
```
,annehmen_bei_konzept,annehmen_nach_vervollstaendigung,angebot_nachlegen,handle_leads
Diff Mittel (Tage),1.7802987394845855,4.011160477972787,-0.9567810977082667,-1.3506495781198717
SE gepaart Median,2.030932689936657,2.109296148537007,2.0024732335348707,2.081692524026729
Korrelation der Optionen Median,0.1303873084619572,0.10188265154383747,0.08550847223659708,0.16621141003054668
Vorzeichen wie AIPW (alle),0.78,0.97,0.665,0.745
Durchlaufzeit gezogen (Mittel),21.95804227441672,24.165758840215886,21.96765753254478,24.706975168761254
```

## Gegen die Simulator-Wahrheit (60 Zustände je Gruppe)
```
                          Gruppe       Quelle  Vorteil Regel-Option   SE  Events mehr (andere) Cancelled Regel/andere  Anteil Zustände richtig (100 Ziehungen)  MC-SE je Entscheidung Angebote Regel/andere
            annehmen_bei_konzept    Simulator                  2.79 0.32                  0.91              0.32/0.36                                      NaN                    NaN                   NaN
            annehmen_bei_konzept ZDSVTD final                  2.22 0.25                  2.06              0.34/0.37                                     0.87                   2.09             1.41/1.38
annehmen_nach_vervollstaendigung    Simulator                  2.40 0.30                  2.56              0.32/0.35                                      NaN                    NaN                   NaN
annehmen_nach_vervollstaendigung ZDSVTD final                  4.77 0.39                  2.99              0.35/0.38                                     0.95                   2.26             1.39/1.35
             nachlegen 1. Besuch    Simulator                  2.11 0.23                  6.91              0.30/0.35                                      NaN                    NaN                   NaN
             nachlegen 1. Besuch ZDSVTD final                  0.50 0.23                  4.12              0.33/0.35                                     0.65                   1.99             0.27/0.44
          nachlegen ab 2. Besuch    Simulator                  0.42 0.22                  5.84              0.34/0.36                                      NaN                    NaN                   NaN
          nachlegen ab 2. Besuch ZDSVTD final                  2.33 0.34                  4.84              0.31/0.31                                     0.83                   2.03             0.36/0.49
                    handle_leads    Simulator                  1.32 0.29                  5.10              0.35/0.35                                      NaN                    NaN                   NaN
                    handle_leads ZDSVTD final                  1.93 0.29                  3.95              0.36/0.38                                     0.77                   2.03             1.38/1.37
FERTIG
```

## Nachlegen, 1. Besuch: zusätzliches Angebot minus senden (Simulator mit Bank danach)
```
Zusätzliches Angebot minus senden:
quelle                      Simulator (Bank danach)  ZDSVTD final
Restzeit                                       1.55          0.98
Events                                         3.84          4.74
Angebote                                       1.29          1.16
versendet                                      1.07          0.85
O_Cancelled                                    1.25          1.06
Nachfass-Schleifen                             0.18          0.13
bis Nachfassen                                 0.02          0.17
Nachfassen bis Validierung                     1.92          0.09
Validierung bis Ende                          -0.53          0.32
erreicht Validierung                          -0.05         -0.02
A_Pending                                     -0.03         -0.01
A_Cancelled                                    0.04          0.04
A_Denied                                      -0.01         -0.01
ohne                                           0.00         -0.01
```

## Gedächtnis für Angebote / Leads
```
Mit eingefügtem zweitem Angebot minus ohne (Mittel über Prefixe):
              angebote  events  pending  rest  storniert  SE rest  Prefixe
modell                                                                    
ZDSVTD final     0.009   0.992    0.001  0.53      0.914    0.075      241
Restzeit ab erstem O_Sent (Tage):
gruppe        Lead bearbeitet  Lead zurückgezogen  Lead minus ohne
echter Log              22.88               20.05             2.83
ZDSVTD final            20.84               20.25             0.59
SE der echten Differenz: 1.11
FERTIG
```

## Suffixgüte (1.000 Testprefixe, 100 Ziehungen)
```
                   Schritt 1  Schritt 2  Schritt 3  Schritt 5  Schritt 10  Schritt 20    DLS  Suffixlänge-MAE  Abstand Schritt 1 MAE (h)  Restzeit MAE (Tage)  Restzeit Fehler (Tage)  Restzeit CRPS (Tage)  Abdeckung 80 %  Restzeit gezogen (Tage)  Restzeit echt (Tage)
Modell                                                                                                                                                                                                                                                                    
Semi-Markov-Kette      0.764      0.631      0.489      0.304       0.094       0.000  0.264           13.277                     15.378                9.508                   2.358                 5.812           0.883                   16.693                14.335
ZDSVTD final           0.880      0.780      0.667      0.515       0.269       0.034  0.425           10.700                     11.826                8.187                   0.758                 5.359           0.852                   15.093                14.335
ZZ-TF1 final           0.875      0.767      0.649      0.512       0.287       0.021  0.411           11.391                     11.971                8.502                   0.353                 5.532           0.800                   14.688                14.335
gespeichert: /home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription/prescriptive/scripts/results_100k/zwei_decoder_20261126/pilot_zdsvtd/suffixguete_final/suffixguete_events.png
```

## Gültigkeit der Ziehungen (alle gespeicherten Nachlegen-Verläufe)
```
                                                                   Quelle  Suffixe  Events je Suffix  mit Verstoß zwischen Events  mit Verstoß innerhalb Aktivität  mit Verstoß Optionsprüfung  Verstöße zwischen je 100 Events  Verstöße innerhalb je 100 Events
                              echter Log (20 % Prüffälle, Fehlalarm-Rate)     6302            27.061                        0.001                            0.000                       0.019                            0.003                             0.001
                                                                      (c)    12000            29.520                        0.986                            0.945                       0.790                           47.683                            26.152
                                                                   D-Netz    12000            33.353                        0.980                            0.943                       0.767                           45.801                            24.361
                                                                       OE    12000            32.613                        0.981                            0.936                       0.736                           39.882                            22.983
                                                  Simulator (Bank danach)     7647            33.459                        0.001                            0.005                       0.041                            0.002                             0.015
                                                               (c) Masken    12000            33.018                        0.062                            0.027                       0.337                            0.196                             0.089
                                                        (c) Masken+Gumbel    12000            32.822                        0.065                            0.026                       0.335                            0.207                             0.087
                                                                  ED0 ep1    12000            31.160                        0.130                            0.082                       0.039                            0.519                             0.362
                                                                 ED25 ep1    12000            28.734                        0.158                            0.121                       0.035                            0.708                             0.538
                                                                 ED25 ep2    12000            29.265                        0.124                            0.083                       0.029                            0.513                             0.358
                                                                 ED25 ep3    12000            29.708                        0.107                            0.084                       0.028                            0.438                             0.361
                                                               ED25 final    12000            29.461                        0.092                            0.078                       0.028                            0.383                             0.342
                                                                 ED50 ep1    12000            27.943                        0.158                            0.143                       0.033                            0.742                             0.660
                                                                 ED50 ep2    12000            27.502                        0.123                            0.108                       0.027                            0.566                             0.492
                                                                 ED50 ep3    12000            27.951                        0.120                            0.105                       0.029                            0.547                             0.482
                                                               ED50 final    12000            27.593                        0.107                            0.103                       0.029                            0.497                             0.467
                                                                 ZD50 ep1    12000            28.232                        0.085                            0.066                       0.025                            0.349                             0.271
                                                                 ZD50 ep2    12000            28.901                        0.085                            0.070                       0.027                            0.336                             0.275
                                                                 ZD50 ep3    12000            30.309                        0.083                            0.075                       0.025                            0.315                             0.286
                                                               ZD50 final    12000            30.581                        0.088                            0.074                       0.032                            0.335                             0.298
                                                                 ZDSV ep1    12000            30.502                        0.090                            0.072                       0.030                            0.340                             0.287
                                                               ZDSV final    12000            30.365                        0.095                            0.072                       0.031                            0.363                             0.292
                                                               ZDSVTD ep1    12000            30.757                        0.108                            0.077                       0.031                            0.406                             0.306
                                                             ZDSVTD final    12000            30.596                        0.109                            0.078                       0.032                            0.412                             0.315
                                                             OE-TF1 Ep. 1    12000            29.096                        0.974                            0.892                       0.506                           24.973                            13.935
                                                            OE-TF1 Ep. 26    12000            28.753                        0.115                            0.119                       0.052                            0.616                             0.587
                                       T-Learner Kopf je Event (Steigung)    12000            29.784                        0.065                            0.055                       0.029                            0.306                             0.255
                              T-Learner Kopf je Event (Steigung, β-NLL 1)    12000            29.736                        0.056                            0.052                       0.029                            0.285                             0.245
                                        T-Learner Kopf je Event (Versatz)    12000            31.799                        0.156                            0.094                       0.037                            0.633                             0.410
                        T-Learner Suffix-Verlust (Zufallszahlen je Event)    12000            32.150                        0.154                            0.092                       0.035                            0.615                             0.398
 T-Learner Suffix-Verlust + Kalibrierung Hälften (Zufallszahlen je Event)    12000            31.737                        0.178                            0.114                       0.040                            0.730                             0.491
         T-Learner Suffix-Verlust + Kalibrierung (Zufallszahlen je Event)    12000            28.460                        0.177                            0.105                       0.050                            0.845                             0.485
T-Learner Suffix-Verlust + gepaarte Kalibrierung (Zufallszahlen je Event)    12000            32.415                        0.193                            0.122                       0.048                            0.812                             0.616
                                                       T-Learner (ZZ-TF1)    12000            31.580                        0.154                            0.091                       0.036                            0.632                             0.393
                                                          T-Learner (RCT)    12000            34.557                        0.079                            0.061                       0.052                            0.271                             0.213
                                                        ZZ-TF1-WP150 ep15    12000            33.502                        0.818                            0.738                       0.298                            8.337                             5.933
                                                        ZZ-TF1-WP150 ep45    12000            31.200                        0.463                            0.453                       0.112                            3.086                             2.505
                                                        ZZ-TF1-WP150 ep90    12000            31.159                        0.459                            0.448                       0.111                            3.054                             2.474
                                                           ZZ-TF1-WP ep10    12000            34.034                        0.966                            0.910                       0.551                           19.785                            12.936
                                                            ZZ-TF1-WP ep5    12000            41.304                        0.993                            0.955                       0.824                           49.239                            24.960
                                                     ZZ ep9 Masken+Gumbel    12000            36.704                        0.067                            0.005                       0.420                            0.188                             0.013
                                                                  ZZ ep11    12000            31.816                        0.988                            0.955                       0.834                           44.463                            24.631
                                                                  ZZ ep13    12000            32.782                        0.987                            0.953                       0.831                           45.031                            24.702
                                                                   ZZ ep3    12000            28.037                        0.740                            0.666                       0.275                            7.009                             5.312
                                                                   ZZ ep4    12000            26.334                        0.848                            0.788                       0.388                           10.472                             7.866
                                                                   ZZ ep5    12000            27.718                        0.900                            0.839                       0.482                           12.556                             9.426
                                                                   ZZ ep6    12000            30.164                        0.942                            0.878                       0.584                           16.945                            11.779
                                                                   ZZ ep7    12000            28.311                        0.963                            0.911                       0.671                           23.111                            15.040
                                                                   ZZ ep9    12000            32.493                        0.985                            0.954                       0.829                           41.816                            24.093
                                                                 ZZ final    12000            36.025                        0.988                            0.957                       0.856                           46.893                            26.090
                                              ZZ-TF1 + Restzeit-Hilfsziel    12000            30.199                        0.114                            0.069                       0.035                            0.459                             0.307
                                                             ZZ-TF1 (RCT)    12000            33.328                        0.097                            0.069                       0.045                            0.360                             0.247
                                                       ZZ-TF1 (RCT) Ep. 5    12000            34.061                        0.097                            0.079                       0.052                            0.383                             0.305
                                                       ZZ-TF1 ep12 Gumbel    12000            30.809                        0.164                            0.092                       0.042                            0.663                             0.402
                                                              ZZ-TF1 ep12    12000            30.336                        0.156                            0.092                       0.045                            0.640                             0.422
                                                               ZZ-TF1 ep3    12000            31.158                        0.254                            0.177                       0.058                            1.182                             0.831
                                                               ZZ-TF1 ep6    12000            30.606                        0.169                            0.098                       0.041                            0.704                             0.438
                                                               ZZ-TF1 ep9    12000            30.949                        0.155                            0.093                       0.041                            0.630                             0.408
                                                             ZZ-TF1 final    12000            31.537                        0.165                            0.107                       0.050                            0.677                             0.468
```
