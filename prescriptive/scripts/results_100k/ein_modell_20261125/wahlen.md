# Online-Wahlen je Teilgruppe: ein Modell für beide Ziele (Simulator v3, Aufbau F, erste Besuche, bewertete Fälle)

Anteil „andere Option“ (nicht Regel). dlz / konf = Ziel-Wahl (True = andere Option) nach der Durchlaufzeit-Wahrheit (dlz_wahrheit.md) bzw. der besten Konformitäts-Kombination (wahrheit_f_regel).

```
                                                                                                                          n_je_arm    dlz   konf  dlz_sw0sv  konformanz_sw0sv  dlz_sw0  konformanz_sw0  orakel_dlz  regel
punkt                            gruppe                                                                                                                                                                                  
angebot_nachlegen                dauer_ab_tage=0.84, nur_erster_besuch=True                                                    486   True  False      0.535             0.025    0.814           0.030       0.987    0.0
                                 dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       152   True   True      0.386             0.552    0.582           0.459       0.948    0.0
                                 dauer_unter_tage=0.84, nur_erster_besuch=True                                                1692  False  False      0.549             0.000    0.877           0.002       0.000    0.0
annehmen_bei_konzept             betrag_ab=11000                                                                               908   True   True      0.514             0.649    0.541           0.544       0.810    0.0
                                 betrag_unter=11000                                                                            804  False  False      0.270             0.104    0.337           0.038       0.000    0.0
annehmen_nach_vervollstaendigung keine                                                                                         534  False   True      0.510             0.203    0.198           0.380       0.000    0.0
                                 ziel_in=['Car', 'Existing loan takeover']                                                     454   True   True      0.991             0.349    0.674           0.233       1.000    0.0
handle_leads                     betrag_unter=11000                                                                            679  False  False      0.270             0.458    0.404           0.458       0.000    0.0
                                 keine                                                                                         780  False  False      0.153             0.033    0.235           0.183       0.000    0.0
```

Anteil Entscheidungen wie das jeweilige Ziel:
```
                  wie_dlz  wie_konf
arm                                
dlz_sw0sv           0.615     0.611
konformanz_sw0sv    0.727     0.746
dlz_sw0             0.552     0.438
konformanz_sw0      0.688     0.734
orakel_dlz          0.970     0.827
regel               0.763     0.773
```
