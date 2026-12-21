# Durchlaufzeit-Wahrheit im Simulator v3 je Teilgruppe (Regel an den anderen Punkten, 12 Seeds)

Quelle: kuenstliche_effekte_20261120/wahrheit_f_regel/ (gepaart je Fall gegen basis = Regel überall; SE über die Seeds).
andere = die Option, die die Regel nicht wählt. orakel_dlz schaltet dort um, wo DLZ andere−Regel < 0.

```
                           Punkt                                                                                  Gruppe  Fälle  DLZ andere−Regel (d)  SE DLZ  Abw. andere−Regel  SE Abw. DLZ-Wahl Konformitäts-Wahl  Ziele einig
            annehmen_bei_konzept                                                                         betrag_ab=11000    793                -1.089   0.444             -0.173    0.069   andere            andere         True
            annehmen_bei_konzept                                                                      betrag_unter=11000    685                 4.081   0.772              0.381    0.070    Regel             Regel         True
annehmen_nach_vervollstaendigung                                                                                   keine    215                 3.912   1.332             -0.172    0.126    Regel            andere        False
annehmen_nach_vervollstaendigung                                               ziel_in=['Car', 'Existing loan takeover']    156                -5.483   0.988             -0.083    0.069   andere            andere         True
               angebot_nachlegen                                              dauer_ab_tage=0.84, nur_erster_besuch=True    276                -1.114   1.052              0.373    0.076   andere             Regel        False
               angebot_nachlegen dauer_ab_tage=0.84, nur_erster_besuch=True | dauer_ab_tage=1.71, nur_erster_besuch=True     34                -8.585   2.536             -0.235    0.224   andere            andere         True
               angebot_nachlegen                                           dauer_unter_tage=0.84, nur_erster_besuch=True   2027                 1.194   0.501              0.835    0.040    Regel             Regel         True
                    handle_leads                                                                      betrag_unter=11000    679                 2.030   1.432              0.152    0.077    Regel             Regel         True
                    handle_leads                                                                                   keine    780                 0.100   0.675              0.151    0.072    Regel             Regel         True
```
