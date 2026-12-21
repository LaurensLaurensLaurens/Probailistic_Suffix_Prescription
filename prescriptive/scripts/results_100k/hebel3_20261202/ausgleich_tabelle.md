# Optionen je Wahlpunkt ausbalanciert: C50 × b (2026-12-02 09:39)

4-facher v3-Log, 486210 Wahlpunkt-Proben, 15144001 Decoder-Schritte. b = 0,5 / Anteil der Option:

- angebot_nachlegen: O_Create Offer|complete Anteil 0.081 → b 6.170
- angebot_nachlegen: O_Sent (mail and online)|complete Anteil 0.919 → b 0.544
- annehmen_bei_konzept: W_Complete application|start Anteil 0.659 → b 0.759
- annehmen_bei_konzept: A_Accepted|complete Anteil 0.341 → b 1.464
- annehmen_nach_vervollstaendigung: A_Accepted|complete Anteil 0.279 → b 1.794
- annehmen_nach_vervollstaendigung: W_Complete application|resume Anteil 0.721 → b 0.693
- handle_leads: W_Handle leads|start Anteil 0.204 → b 2.447
- handle_leads: W_Handle leads|withdraw Anteil 0.796 → b 0.628

Tabelle gewichte_C50_ausgeglichen.csv: 488 Zeilen (alle vorigen Token), Gewicht 0.272 … 52.608.

Faktor = mittleres Gewicht der Effekt-Schritte, Mittel 1 über alle Schritte:

```
Effekt                         K1         K2         K3        K4  alle Schritte nach Zusatzangebot
Schritte               12704.0000 28974.0000 23269.0000 3843.0000                       408938.0000
Faktor C50                10.3612     6.2094     0.7976    1.3452                            1.1031
Anteil Verlust C50         0.0087     0.0119     0.0012    0.0003                            0.0298
Faktor C50 × b            14.5731     4.5286     0.4168    7.9728                            6.5381
Anteil Verlust C50 × b     0.0122     0.0087     0.0006    0.0020                            0.1766
```

Verteilung je Schritt (1 % / Median / 99 % / max): C50 0.50 / 0.73 / 5.61 / 10.36; C50 × b 0.26 / 0.54 / 8.33 / 50.53

Laufzeit 46 s
