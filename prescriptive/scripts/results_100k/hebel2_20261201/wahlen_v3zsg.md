# Online-Wahlen je Teilgruppe: ein Modell für beide Ziele (Simulator v3, Aufbau F, erste Besuche, bewertete Fälle)

Anteil „andere Option“ (nicht Regel). dlz / konf = Ziel-Wahl (True = andere Option) nach der Durchlaufzeit-Wahrheit (dlz_wahrheit.md) bzw. der besten Konformitäts-Kombination (wahrheit_f_regel).

```
                                                                                                                          n_je_arm    dlz   konf  konformanz_v3zsg  dlz_v3zsg  konformanz_v3zsi  dlz_v3zsi  konformanz_v3zdms  dlz_v3zdms  orakel  orakel_dlz  konformanz_sw0sv  dlz_sw0sv  cf_rueckwaerts  regel
punkt                            gruppe                                                                                                                                                                                                                                                                          
angebot_nachlegen                dauer_ab_tage=0.84, nur_erster_besuch=True                                                    461   True  False             0.364      0.377             0.101      0.533              0.084       0.253   0.000       0.987             0.025      0.535           0.000    0.0
                                 dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True       123   True   True             0.795      0.230             0.744      0.226              0.662       0.094   0.809       0.948             0.552      0.386           0.882    0.0
                                 dauer_unter_tage=0.84, nur_erster_besuch=True                                                1742  False  False             0.031      0.450             0.012      0.617              0.007       0.328   0.000       0.000             0.000      0.549           0.000    0.0
annehmen_bei_konzept             betrag_ab=11000                                                                               843   True   True             0.693      0.713             0.159      0.471              0.080       0.209   0.808       0.810             0.649      0.514           0.671    0.0
                                 betrag_unter=11000                                                                            630  False  False             0.000      0.088             0.000      0.171              0.000       0.063   0.000       0.000             0.104      0.270           0.008    0.0
annehmen_nach_vervollstaendigung keine                                                                                         554  False   True             0.237      0.158             0.056      0.012              0.042       0.012   0.000       0.000             0.203      0.510           0.149    0.0
                                 ziel_in=['Car', 'Existing loan takeover']                                                     618   True   True             0.159      0.753             0.045      0.519              0.029       0.526   0.000       1.000             0.349      0.991           0.161    0.0
handle_leads                     betrag_unter=11000                                                                            679  False  False             0.994      0.685             0.962      0.389              0.993       0.761   1.000       0.000             0.458      0.270           0.001    0.0
                                 keine                                                                                         780  False  False             0.096      0.226             0.428      0.113              0.754       0.497   0.000       0.000             0.033      0.153           0.024    0.0
```

Anteil Entscheidungen wie das jeweilige Ziel:
```
                   wie_dlz  wie_konf
arm                                 
konformanz_v3zsg     0.652     0.619
dlz_v3zsg            0.631     0.587
konformanz_v3zsi     0.567     0.528
dlz_v3zsi            0.594     0.516
konformanz_v3zdms    0.534     0.470
dlz_v3zdms           0.555     0.494
orakel               0.658     0.635
orakel_dlz           0.970     0.827
konformanz_sw0sv     0.727     0.746
dlz_sw0sv            0.615     0.611
cf_rueckwaerts       0.801     0.838
regel                0.763     0.773
```
