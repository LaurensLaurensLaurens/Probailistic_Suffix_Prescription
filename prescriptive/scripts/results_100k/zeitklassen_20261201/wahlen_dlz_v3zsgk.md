# Online-Wahlen je Teilgruppe: ein Modell für beide Ziele (Simulator v3, Aufbau F, erste Besuche, bewertete Fälle)

Anteil „andere Option“ (nicht Regel). dlz / konf = Ziel-Wahl (True = andere Option) nach der Durchlaufzeit-Wahrheit (dlz_wahrheit.md) bzw. der besten Konformitäts-Kombination (wahrheit_f_regel).

```
                                                                                                                          n_je_arm    dlz   konf  dlz_v3zsgk  dlz_v3zsg  orakel_dlz  dlz_sw0sv  regel
punkt                            gruppe                                                                                                                                                              
angebot_nachlegen                dauer_ab_tage=0.84, nur_erster_besuch=True                                                    487   True  False       0.848      0.377       0.987      0.535    0.0
                                 dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       162   True   True       0.759      0.230       0.948      0.386    0.0
                                 dauer_unter_tage=0.84, nur_erster_besuch=True                                                1679  False  False       0.826      0.450       0.000      0.549    0.0
annehmen_bei_konzept             betrag_ab=11000                                                                               865   True   True       0.688      0.713       0.810      0.514    0.0
                                 betrag_unter=11000                                                                            754  False  False       0.017      0.088       0.000      0.270    0.0
annehmen_nach_vervollstaendigung keine                                                                                         522  False   True       0.415      0.158       0.000      0.510    0.0
                                 ziel_in=['Car', 'Existing loan takeover']                                                     528   True   True       0.988      0.753       1.000      0.991    0.0
handle_leads                     betrag_unter=11000                                                                            679  False  False       0.794      0.685       0.000      0.270    0.0
                                 keine                                                                                         780  False  False       0.447      0.226       0.000      0.153    0.0
```

Anteil Entscheidungen wie das jeweilige Ziel:
```
            wie_dlz  wie_konf
arm                          
dlz_v3zsgk    0.557     0.482
dlz_v3zsg     0.631     0.587
orakel_dlz    0.970     0.827
dlz_sw0sv     0.615     0.611
regel         0.763     0.773
```
