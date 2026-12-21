# Laurens-1TF1 ep15 online: Entscheidungen gegen RCT-Wahrheit je Effektgruppe

```
{
 "entscheidungen": 828,
 "modell_D_reihenfolge_richtig": 0.7741545893719807,
 "modell_T_reihenfolge_richtig": 0.5942028985507246,
 "konformanzmodus_eingriffe": 503,
 "davon_wahr_beste_D_option": 0.6003976143141153,
 "zeitmodus_eingriffe": 102,
 "davon_wahr_schnellste_option": 0.43137254901960786,
 "mittlere_wahre_D_spanne": 0.39922198973258655,
 "mittlere_modell_D_spanne": 0.3109219001610306,
 "mittlere_wahre_T_spanne": 3.1546095783061365,
 "mittlere_modell_T_spanne": 2.0440719257395386
}
```

```
                           point                         group   n  konformanzmodus                 wahr_bestes_D                 wahr_bestes_T  modell_D_richtig  modell_T_richtig  eingriffe  gewaehlt_bestes_D  wahr_D_spanne  modell_D_spanne  wahr_T_spanne  modell_T_spanne
            annehmen_bei_konzept               Betrag < 11.000  16             1.00  W_Complete application|start                    A_Accepted              1.00              1.00         10               0.80           0.07             0.23           6.05             1.71
            annehmen_bei_konzept              Betrag >= 11.000  43             0.98                    A_Accepted  W_Complete application|start              0.70              0.63         29               0.66           0.36             0.14           2.11             1.23
annehmen_nach_vervollstaendigung     < 1 Tag, Auto/Umschuldung  53             0.92                    A_Accepted W_Complete application|resume              0.75              0.13         40               0.78           0.37             0.14           3.70             1.57
annehmen_nach_vervollstaendigung        < 1 Tag, anderer Zweck  40             0.97 W_Complete application|resume                    A_Accepted              0.42              0.90         32               0.28           0.43             0.11           2.99             1.78
annehmen_nach_vervollstaendigung                Dauer >= 1 Tag  71             0.97 W_Complete application|resume                    A_Accepted              0.45              1.00         53               0.23           0.27             0.13           5.82             3.64
       channel+angebot_nachlegen  < 1,71 Tage, Betrag < 11.000  56             0.86          O_Sent (online only)      O_Sent (mail and online)              0.38              0.46         45               0.53           0.33             0.31           3.62             2.06
       channel+angebot_nachlegen < 1,71 Tage, Betrag >= 11.000  88             0.67      O_Sent (mail and online)          O_Sent (online only)              0.86              0.67         63               0.51           0.47             0.38           4.09             1.97
       channel+angebot_nachlegen            Dauer >= 1,71 Tage  53             0.85      O_Sent (mail and online)          O_Sent (online only)              0.81              0.38         46               0.67           0.55             0.66           4.10             2.71
                    handle_leads               Betrag < 11.000  47             1.00          W_Handle leads|start       W_Handle leads|withdraw              0.85              0.77         38               0.82           0.26             0.34           2.96             0.93
                    handle_leads              Betrag >= 11.000  73             0.99       W_Handle leads|withdraw          W_Handle leads|start              0.68              0.79         53               0.49           0.07             0.14           2.88             1.14
   neues_angebot_beim_nachfassen         < 7 Tage, Limit raise  55             0.65    W_Call after offers|resume                O_Create Offer              0.98              0.93         37               0.89           0.69             0.61           3.78             2.55
   neues_angebot_beim_nachfassen  < 7 Tage, anderer Antragstyp 172             0.62    W_Call after offers|resume    W_Call after offers|resume              0.94              0.15        117               0.64           0.22             0.32           1.25             1.85
   neues_angebot_beim_nachfassen               Dauer >= 7 Tage  61             0.74    W_Call after offers|resume                O_Create Offer              0.98              0.98         42               0.83           1.23             0.44           2.34             3.00
```

## Wahrheit (RCT-Testfälle, erste Entscheidung)
```
                           point                         group                      observed    n    D     T  D_sd  T_sd
            annehmen_bei_konzept               Betrag < 11.000                    A_Accepted  935 1.58 18.64  1.81 13.75
            annehmen_bei_konzept               Betrag < 11.000  W_Complete application|start  871 1.51 24.69  1.79 15.20
            annehmen_bei_konzept              Betrag >= 11.000                    A_Accepted 1177 1.46 26.91  2.27 13.94
            annehmen_bei_konzept              Betrag >= 11.000  W_Complete application|start 1184 1.82 24.80  2.09 15.17
annehmen_nach_vervollstaendigung     < 1 Tag, Auto/Umschuldung                    A_Accepted  849 1.46 24.75  2.08 13.59
annehmen_nach_vervollstaendigung     < 1 Tag, Auto/Umschuldung W_Complete application|resume  871 1.84 21.05  2.11 14.74
annehmen_nach_vervollstaendigung        < 1 Tag, anderer Zweck                    A_Accepted  958 1.81 20.55  1.97 15.36
annehmen_nach_vervollstaendigung        < 1 Tag, anderer Zweck W_Complete application|resume 1035 1.37 23.54  1.82 14.08
annehmen_nach_vervollstaendigung                Dauer >= 1 Tag                    A_Accepted 1289 1.66 19.97  1.98 14.44
annehmen_nach_vervollstaendigung                Dauer >= 1 Tag W_Complete application|resume 1273 1.38 25.79  1.93 14.89
       channel+angebot_nachlegen  < 1,71 Tage, Betrag < 11.000                O_Create Offer 1181 1.65 22.82  2.04 15.06
       channel+angebot_nachlegen  < 1,71 Tage, Betrag < 11.000      O_Sent (mail and online) 1224 1.43 19.20  1.73 14.33
       channel+angebot_nachlegen  < 1,71 Tage, Betrag < 11.000          O_Sent (online only) 1266 1.32 19.28  1.79 14.34
       channel+angebot_nachlegen < 1,71 Tage, Betrag >= 11.000                O_Create Offer 1445 1.66 24.76  2.24 14.54
       channel+angebot_nachlegen < 1,71 Tage, Betrag >= 11.000      O_Sent (mail and online) 1429 1.19 24.97  2.01 13.66
       channel+angebot_nachlegen < 1,71 Tage, Betrag >= 11.000          O_Sent (online only) 1428 1.64 20.88  2.08 15.11
       channel+angebot_nachlegen            Dauer >= 1,71 Tage                O_Create Offer 1297 1.83 19.99  2.02 14.18
       channel+angebot_nachlegen            Dauer >= 1,71 Tage      O_Sent (mail and online) 1304 1.27 22.32  1.92 13.39
       channel+angebot_nachlegen            Dauer >= 1,71 Tage          O_Sent (online only) 1319 1.63 18.22  2.01 14.72
                    handle_leads               Betrag < 11.000          W_Handle leads|start 1646 1.32 24.54  1.84 14.59
                    handle_leads               Betrag < 11.000       W_Handle leads|withdraw 1694 1.57 21.58  1.81 14.79
                    handle_leads              Betrag >= 11.000          W_Handle leads|start 2247 1.70 23.32  2.13 14.71
                    handle_leads              Betrag >= 11.000       W_Handle leads|withdraw 2179 1.63 26.21  2.19 14.66
   neues_angebot_beim_nachfassen         < 7 Tage, Limit raise                O_Create Offer  501 1.67 16.52  1.83 13.07
   neues_angebot_beim_nachfassen         < 7 Tage, Limit raise    W_Call after offers|resume  465 0.98 20.30  1.70 12.53
   neues_angebot_beim_nachfassen  < 7 Tage, anderer Antragstyp                O_Create Offer 3644 1.59 22.60  2.11 14.47
   neues_angebot_beim_nachfassen  < 7 Tage, anderer Antragstyp    W_Call after offers|resume 3669 1.38 21.35  1.84 14.18
   neues_angebot_beim_nachfassen               Dauer >= 7 Tage                O_Create Offer  539 2.22 21.34  2.42 14.93
   neues_angebot_beim_nachfassen               Dauer >= 7 Tage    W_Call after offers|resume  539 0.99 23.69  1.94 11.24
```
