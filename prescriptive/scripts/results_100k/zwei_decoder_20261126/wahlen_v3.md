# Online-Wahlen je Teilgruppe: ein Modell für beide Ziele (Simulator v3, Aufbau F, erste Besuche, bewertete Fälle)

Anteil „andere Option“ (nicht Regel). dlz / konf = Ziel-Wahl (True = andere Option) nach der Durchlaufzeit-Wahrheit (dlz_wahrheit.md) bzw. der besten Konformitäts-Kombination (wahrheit_f_regel).

```
                                                                                                                          n_je_arm    dlz   konf  konformanz_v3zsgk  dlz_v3zsgk  konformanz_v3zsg  dlz_v3zsg  orakel  orakel_dlz  konformanz_sw0sv  dlz_sw0sv  cf_rueckwaerts  regel
punkt                            gruppe                                                                                                                                                                                                                                             
angebot_nachlegen                dauer_ab_tage=0.84, nur_erster_besuch=True                                                    501   True  False              0.247       0.848             0.364      0.377   0.000       0.987             0.025      0.535           0.000    0.0
                                 dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       135   True   True              0.853       0.759             0.795      0.230   0.809       0.948             0.552      0.386           0.882    0.0
                                 dauer_unter_tage=0.84, nur_erster_besuch=True                                                1690  False  False              0.014       0.826             0.031      0.450   0.000       0.000             0.000      0.549           0.000    0.0
annehmen_bei_konzept             betrag_ab=11000                                                                               902   True   True              0.514       0.688             0.693      0.713   0.808       0.810             0.649      0.514           0.671    0.0
                                 betrag_unter=11000                                                                            645  False  False              0.000       0.017             0.000      0.088   0.000       0.000             0.104      0.270           0.008    0.0
annehmen_nach_vervollstaendigung keine                                                                                         567  False   True              0.198       0.415             0.237      0.158   0.000       0.000             0.203      0.510           0.149    0.0
                                 ziel_in=['Car', 'Existing loan takeover']                                                     600   True   True              0.106       0.988             0.159      0.753   0.000       1.000             0.349      0.991           0.161    0.0
handle_leads                     betrag_unter=11000                                                                            679  False  False              0.997       0.794             0.994      0.685   1.000       0.000             0.458      0.270           0.001    0.0
                                 keine                                                                                         780  False  False              0.159       0.447             0.096      0.226   0.000       0.000             0.033      0.153           0.024    0.0
```

Anteil Entscheidungen wie das jeweilige Ziel:
```
                   wie_dlz  wie_konf
arm                                 
konformanz_v3zsgk    0.623     0.598
dlz_v3zsgk           0.557     0.482
konformanz_v3zsg     0.652     0.619
dlz_v3zsg            0.631     0.587
orakel               0.658     0.635
orakel_dlz           0.970     0.827
konformanz_sw0sv     0.727     0.746
dlz_sw0sv            0.615     0.611
cf_rueckwaerts       0.801     0.838
regel                0.763     0.773
```
