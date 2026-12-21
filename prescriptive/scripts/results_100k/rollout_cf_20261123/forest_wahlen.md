# Online-Wahlen je Teilgruppe: Anteil „andere Option“ (nicht Regel), erste Besuche, bewertete Fälle, 12 Seeds

kombi / orakel_bank = Ziel-Wahl (True = andere Option) der besten Kombination mit Regel sonst (wahrheit_f_regel) bzw. des Orakels (Wahrheit mit Bank sonst).

```
                                                                                                                          n_je_arm  kombi  orakel_bank  cf_rueckwaerts  orakel  regel  konformanz_sw0  konformanz_hb  konformanz_rw
punkt                            gruppe                                                                                                                                                                                            
angebot_nachlegen                dauer_ab_tage=0.84, nur_erster_besuch=True                                                    481  False        False           0.000   0.000    0.0           0.030          0.043          0.025
                                 dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       112   True         True           0.882   0.809    0.0           0.459          0.493          0.466
                                 dauer_unter_tage=0.84, nur_erster_besuch=True                                                1738  False        False           0.000   0.000    0.0           0.002          0.008          0.004
annehmen_bei_konzept             betrag_ab=11000                                                                               949   True         True           0.671   0.808    0.0           0.544          0.806          0.608
                                 betrag_unter=11000                                                                            748  False        False           0.008   0.000    0.0           0.038          0.188          0.008
annehmen_nach_vervollstaendigung keine                                                                                         496   True        False           0.149   0.000    0.0           0.380          0.508          0.520
                                 ziel_in=['Car', 'Existing loan takeover']                                                     518   True        False           0.161   0.000    0.0           0.233          0.285          0.207
handle_leads                     betrag_unter=11000                                                                            679  False         True           0.001   1.000    0.0           0.458          0.479          0.197
                                 keine                                                                                         780  False        False           0.024   0.000    0.0           0.183          0.001          0.074
```

Anteil Entscheidungen wie die Kombination:
```
arm
cf_rueckwaerts    0.838
konformanz_hb     0.766
konformanz_rw     0.808
konformanz_sw0    0.734
orakel            0.635
regel             0.773
```
