#!/bin/bash
# v3zsgk auswerten (2026-12-02, Nutzer: „ja, starte das“): Encoder + Event-Decoder von v3zsg (Schrittgewichte, beste Event-Seite für Wahlen),
# Zeit-Decoder von v3zk (Zeitklassen; frei gezogen mit v3zd-Events Restzeit +0,29 d). Kein Training, Modell
# models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsgk_crn.pkl (keyed_noise). Einziger Unterschied zu v3zsg = der Zeit-Decoder.
# 1 Prüfstand v3 (Restzeit-Wirkung je Option × Teilgruppe) für v3zsgk, Auswertung mit allen bisherigen Modellen; 2 Suffixgüte v3zsg gegen
# v3zsgk; 3 online dlz_v3zsgk, dann konformanz_v3zsgk (12 Seeds, 300 Ziehungen, Aufbau F); 4 Wahlen je Teilgruppe.
# Protokoll scripts/results_100k/zeitklassen_20261201/fortschritt_zsgk.log, Merker fortschritt_zsgk.fertig (ok | abbruch).
# Aufruf (tmux): bash <dieses Skript>
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
R=$P/scripts/results_100k
K=$R/kuenstliche_effekte_20261120
OUT=$R/zeitklassen_20261201
SGK=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsgk_crn.pkl
SG=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsg_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
rm -f $OUT/fortschritt_zsgk.fertig
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt_zsgk.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
ende() { note "$1"; echo "$2" > $OUT/fortschritt_zsgk.fertig; exit 0; }
cd $ROOT/process-simulation-engine || exit 1
[ -e $SGK ] && [ -e $SG ] || ende "FEHLER Modell fehlt" abbruch

S=$R/pruefstand_v3_20261130/pruefstand_v3.py
note "Prüfstand v3: Modell v3zsgk"
$PY -u $S modell --name v3zsgk --model $SGK --states 300 --draws 50 --workers 14 2>&1 | grep -E "MODELL|Traceback|Error" >> $OUT/fortschritt_zsgk.log \
    || note "FEHLER Prüfstand Modell v3zsgk (weiter)"
$PY -u $S auswerten --names v3zdms,v3zsw0,v3zsi2,v3zsg,sw0sv,v3ztl,v3zd,v3ze0,v3ze75,v3zsgk > $OUT/pruefstand_auswerten_zsgk.log 2>&1 \
    && cp $R/pruefstand_v3_20261130/pruefstand_v3.md $OUT/pruefstand_v3_mit_v3zsgk.md \
    && cp $R/pruefstand_v3_20261130/pruefstand_v3_merkmale.csv $OUT/pruefstand_v3_merkmale_mit_v3zsgk.csv || note "FEHLER Prüfstand Auswertung (weiter)"
$PY - $OUT/pruefstand_v3_merkmale_mit_v3zsgk.csv <<'PYEOF' >> $OUT/fortschritt_zsgk.log 2>&1
import sys
import pandas as pd
d = pd.read_csv(sys.argv[1])
r = d[d.merkmal == "rest"].assign(fehler=lambda x: (x.modell_wirkung - x.wahr_wirkung).abs())
ziel = r[r.gruppe.str.startswith(("nach V. / ziel_in", "leads / betrag_unter=11000"))]
for m in ("v3zsg", "v3zsgk", "sw0sv", "v3zdms"):
    a = r[r.modell == m]
    if len(a):
        print(f"Prüfstand {m}: Restzeit-Wirkung |Fehler| alle Zellen {a.fehler.mean():.2f} d, Ziel-Zellen {ziel[ziel.modell == m].fehler.mean():.2f} d, "
              f"Korrelation {a.modell_wirkung.corr(a.wahr_wirkung):.2f}, Vorzeichen {int(((a.modell_wirkung > 0) == (a.wahr_wirkung > 0)).sum())}/{len(a)}, "
              f"mittlere |Wirkung| {a.modell_wirkung.abs().mean():.2f} (wahr {a.wahr_wirkung.abs().mean():.2f})")
PYEOF

note "Suffixgüte v3: v3zsg, v3zsgk"
while [ "$(frei)" -lt 30 ]; do sleep 120; done
SUFFIX_V3_MODELLE="v3zsg=$SG,v3zsgk=$SGK" SUFFIX_V3_OUT=v3zsgk $PY -u $R/suffixguete_v3_20261130/suffixguete_v3.py 250 50 8 \
    > $OUT/suffixguete_v3zsgk.log 2>&1 || note "FEHLER Suffixgüte (weiter)"
note "Suffixgüte fertig: suffixguete_v3_20261130/v3zsgk/"

for ARM in dlz_v3zsgk konformanz_v3zsgk; do
    while pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null || [ "$(frei)" -lt 36 ]; do sleep 120; done
    note "Online $ARM beginnt (12 Seeds, 12 Prozesse, frei $(frei) GB)"
    $PY -u $K/online_konformanz.py $ARM 0-11 12 > $OUT/online_$ARM.log 2>&1 || note "FEHLER Online $ARM (siehe online_$ARM.log)"
    note "Online $ARM beendet: $(grep -c '^COMPLETE' $OUT/online_$ARM.log) Läufe"
    for A in $ARM dlz_v3zsg konformanz_v3zsg regel bank orakel orakel_dlz konformanz_sw0sv dlz_sw0sv cf_rueckwaerts; do
        note "$(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
    grep -E "v3zsgk" $K/online_konformanz.md | grep "−" >> $OUT/fortschritt_zsgk.log
done
$PY -u $R/zwei_decoder_20261126/wahlen_v3.py konformanz_v3zsgk,dlz_v3zsgk,konformanz_v3zsg,dlz_v3zsg,orakel,orakel_dlz,konformanz_sw0sv,dlz_sw0sv,cf_rueckwaerts,regel \
    > $OUT/wahlen_zsgk.log 2>&1 && cp $R/zwei_decoder_20261126/wahlen_v3.md $OUT/wahlen_v3zsgk.md || note "FEHLER Wahlen"
ende "Alles fertig" ok
