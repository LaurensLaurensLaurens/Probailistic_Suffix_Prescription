#!/bin/bash
# Hebel 2 auswerten (2026-12-01, Nutzer: „Ja aber was ist mit der durchlaufzeit, wie gut ist es da?“): v3zsg (Schrittgewichte C50) gegen
# v3zsi2 (gleiches Rezept ohne Gewichte). Erst offline die Zeitseite: Prüfstand v3 (wahre Restzeit-Wirkung je Option × Teilgruppe) für
# v3zsi2 und v3zsg, Suffixgüte v3 (DLS, Gültigkeit, Verzerrung der gezogenen Restzeit); dann online dlz_v3zsg und konformanz_v3zsg
# (12 Seeds, 300 Ziehungen, nacheinander), Wahlen je Teilgruppe. Protokoll scripts/results_100k/hebel2_20261201/fortschritt_online.log,
# Merker fortschritt_online.fertig (ok | abbruch). Aufruf (tmux): bash bpic17_psp_v3_hebel2_online.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
R=$P/scripts/results_100k
K=$R/kuenstliche_effekte_20261120
OUT=$R/hebel2_20261201
SG=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsg_crn.pkl
SI2=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsi2_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
rm -f $OUT/fortschritt_online.fertig
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt_online.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
ende() { note "$1"; echo "$2" > $OUT/fortschritt_online.fertig; exit 0; }
cd $ROOT/process-simulation-engine || exit 1
[ -e $SG ] && [ -e $SI2 ] || ende "FEHLER Modell fehlt" abbruch

S=$R/pruefstand_v3_20261130/pruefstand_v3.py
for M in v3zsi2 v3zsg; do
    F=$SG; [ $M = v3zsi2 ] && F=$SI2
    note "Prüfstand v3: Modell $M"
    $PY -u $S modell --name $M --model $F --states 300 --draws 50 --workers 14 2>&1 | grep -E "MODELL|Traceback|Error" >> $OUT/fortschritt_online.log \
        || note "FEHLER Prüfstand Modell $M (weiter)"
done
$PY -u $S auswerten --names v3zdms,v3zsw0,v3zsi2,v3zsg,sw0sv,v3ztl > $OUT/pruefstand_auswerten.log 2>&1 \
    && cp $R/pruefstand_v3_20261130/pruefstand_v3.md $OUT/pruefstand_v3_mit_v3zsg.md \
    && cp $R/pruefstand_v3_20261130/pruefstand_v3_merkmale.csv $OUT/pruefstand_v3_merkmale_mit_v3zsg.csv || note "FEHLER Prüfstand Auswertung (weiter)"
$PY - $OUT/pruefstand_v3_merkmale_mit_v3zsg.csv <<'PYEOF' >> $OUT/fortschritt_online.log 2>&1
import sys
import pandas as pd
d = pd.read_csv(sys.argv[1])
r = d[d.merkmal == "rest"].assign(fehler=lambda x: (x.modell_wirkung - x.wahr_wirkung).abs())
ziel = r[r.gruppe.str.startswith(("nach V. / ziel_in", "leads / betrag_unter=11000"))]
for m in ("v3zdms", "v3zsw0", "v3zsi2", "v3zsg", "sw0sv", "v3ztl"):
    a = r[r.modell == m]
    if len(a):
        print(f"Prüfstand {m}: Restzeit-Wirkung |Fehler| alle Zellen {a.fehler.mean():.2f} d, Ziel-Zellen {ziel[ziel.modell == m].fehler.mean():.2f} d, "
              f"Korrelation {a.modell_wirkung.corr(a.wahr_wirkung):.2f}, Vorzeichen {int(((a.modell_wirkung > 0) == (a.wahr_wirkung > 0)).sum())}/{len(a)}, "
              f"mittlere |Wirkung| {a.modell_wirkung.abs().mean():.2f} (wahr {a.wahr_wirkung.abs().mean():.2f})")
PYEOF

note "Suffixgüte v3: v3zsi2, v3zsg"
SUFFIX_V3_MODELLE="v3zsi2=$SI2,v3zsg=$SG" SUFFIX_V3_OUT=v3zsg $PY -u $R/suffixguete_v3_20261130/suffixguete_v3.py 400 50 14 \
    > $OUT/suffixguete_v3zsg.log 2>&1 || note "FEHLER Suffixgüte (weiter)"
note "Prüfstand + Suffixgüte fertig"

for ARM in dlz_v3zsg konformanz_v3zsg; do
    while pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null || [ "$(frei)" -lt 36 ]; do sleep 120; done
    note "Online $ARM beginnt (12 Seeds, 12 Prozesse, frei $(frei) GB)"
    $PY -u $K/online_konformanz.py $ARM 0-11 12 > $OUT/online_$ARM.log 2>&1 || note "FEHLER Online $ARM (siehe online_$ARM.log)"
    note "Online $ARM beendet: $(grep -c '^COMPLETE' $OUT/online_$ARM.log) Läufe"
    for A in $ARM dlz_v3zsi konformanz_v3zsi dlz_v3zdms konformanz_v3zdms dlz_v3ztl konformanz_v3ztl regel bank orakel orakel_dlz konformanz_sw0sv \
             dlz_sw0sv cf_rueckwaerts; do
        note "$(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
    grep -E "v3zsg" $K/online_konformanz.md | grep "−" >> $OUT/fortschritt_online.log
done
$PY -u $R/zwei_decoder_20261126/wahlen_v3.py konformanz_v3zsg,dlz_v3zsg,konformanz_v3zsi,dlz_v3zsi,konformanz_v3zdms,dlz_v3zdms,orakel,orakel_dlz,konformanz_sw0sv,dlz_sw0sv,cf_rueckwaerts,regel \
    > $OUT/wahlen.log 2>&1 && cp $R/zwei_decoder_20261126/wahlen_v3.md $OUT/wahlen_v3zsg.md || note "FEHLER Wahlen"
ende "Alles fertig" ok
