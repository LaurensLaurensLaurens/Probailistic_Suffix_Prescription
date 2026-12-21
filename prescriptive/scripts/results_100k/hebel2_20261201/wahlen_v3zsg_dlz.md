# Online-Wahlen je Teilgruppe: ein Modell für beide Ziele (Simulator v3, Aufbau F, erste Besuche, bewertete Fälle)

Anteil „andere Option“ (nicht Regel). dlz / konf = Ziel-Wahl (True = andere Option) nach der Durchlaufzeit-Wahrheit (dlz_wahrheit.md) bzw. der besten Konformitäts-Kombination (wahrheit_f_regel).

```
                                                                                                                          n_je_arm    dlz   konf  dlz_v3zsg  dlz_v3zsi  dlz_v3zdms  dlz_v3ztl  dlz_sw0sv  orakel_dlz  regel
punkt                            gruppe                                                                                                                                                                                    
angebot_nachlegen                dauer_ab_tage=0.84, nur_erster_besuch=True                                                    461   True  False      0.377      0.533       0.253      0.357      0.535       0.987    0.0
                                 dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       146   True   True      0.230      0.226       0.094      0.307      0.386       0.948    0.0
                                 dauer_unter_tage=0.84, nur_erster_besuch=True                                                1724  False  False      0.450      0.617       0.328      0.386      0.549       0.000    0.0
annehmen_bei_konzept             betrag_ab=11000                                                                               855   True   True      0.713      0.471       0.209      0.312      0.514       0.810    0.0
                                 betrag_unter=11000                                                                            739  False  False      0.088      0.171       0.063      0.111      0.270       0.000    0.0
annehmen_nach_vervollstaendigung keine                                                                                         496  False   True      0.158      0.012       0.012      0.049      0.510       0.000    0.0
                                 ziel_in=['Car', 'Existing loan takeover']                                                     535   True   True      0.753      0.519       0.526      0.680      0.991       1.000    0.0
handle_leads                     betrag_unter=11000                                                                            679  False  False      0.685      0.389       0.761      0.495      0.270       0.000    0.0
                                 keine                                                                                         780  False  False      0.226      0.113       0.497      0.259      0.153       0.000    0.0
```

Anteil Entscheidungen wie das jeweilige Ziel:
```
            wie_dlz  wie_konf
arm                          
dlz_v3zsg     0.631     0.587
dlz_v3zsi     0.594     0.516
dlz_v3zdms    0.555     0.494
dlz_v3ztl     0.617     0.567
dlz_sw0sv     0.615     0.611
orakel_dlz    0.970     0.827
regel         0.763     0.773
```
