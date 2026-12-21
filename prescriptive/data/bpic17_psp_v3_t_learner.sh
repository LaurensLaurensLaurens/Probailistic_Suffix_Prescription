#!/bin/bash
# T-Learner aus v3zdms (2026-11-30, Nutzer: „Mach mal aus v3zdms einen T-Learner. Aber nicht pro Option“): zwei Netze wie der T-Learner
# vom 17.11. (policies/ev_policy/t_learner_policy.py, ARME): Aktion = A_Accepted (konzept, nach V.), O_Create Offer, W_Handle leads|start;
# Referenz = W_Complete application start/resume, O_Sent (mail and online), W_Handle leads|withdraw – über alle Wahlpunkte, nicht 8 Netze.
# Je Arm warm aus v3zdms (zwei Decoder, Fallmerkmale im Event-Decoder), nur Proben am Options-Event des Arms (--arm), 4-facher v3-Log;
# --two-decoders frozen: Encoder fest, Event-Decoder lernt über den Event-Verlust (Eingabe-Dropout 0,5 wie v3zd), Zeit-Decoder über
# Zeit-, Suffix- und Meilenstein-Verlust (Zeit-Eingabe-Dropout 0,5 wie v3zdms) – beide Stufen von v3zdms in einem Lauf, ohne Kalibrierung.
# LR 1e-4 wie v3zdms; Epochen Aktion 3 / Referenz 2 (Aktion ≈ 21 % der Proben, wie sw0sv 3 / 2). Rauchtest t_learner_v3_20261130/rauchtest_aktion.log.
# Danach: Hülle schlank + keyed_noise (huelle_bauen.py, prüft Encoder unverändert), Prüfstand v3 (ohne Tor), Suffixgüte v3, online dlz_v3ztl
# und konformanz_v3ztl (12 Seeds, 300 Ziehungen), Wahlen je Teilgruppe. Protokoll scripts/results_100k/t_learner_v3_20261130/fortschritt.log,
# Merker fortschritt.fertig (ok | abbruch). Aufruf (tmux): bash bpic17_psp_v3_t_learner.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
R=$P/scripts/results_100k
K=$R/kuenstliche_effekte_20261120
OUT=$R/t_learner_v3_20261130
L4=$R/sim_basis_20261123/log_x4_basisvokabular.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms.pkl
QUELLE_CRN=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms_crn.pkl
MA=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3ztl_aktion.pkl
MR=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3ztl_referenz.pkl
H=$P/models/psp_model_durchlaufzeit_t_learner_v3ztl_schlank_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
COMMON="--cases 0 --learning-rate 1e-4 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps --counters
 --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --only-points --only-points-validation --load-chunks 16 --log-pickle $L4
 --vocab-from $QUELLE --init-from $QUELLE --two-decoders frozen --static-in-decoder --input-dropout 0.5 --time-input-dropout 0.5 --sequence-loss
 --milestone-loss"
mkdir -p $OUT
rm -f $OUT/fortschritt.fertig
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
ende() { note "$1"; echo "$2" > $OUT/fortschritt.fertig; exit 0; }
cd $ROOT/process-simulation-engine || exit 1

arm() {  # $1 aktion|referenz, $2 Epochen
    local T=simv3_zaehler_zeit_tf1_v3ztl_$1
    local M=$P/models/psp_model_durchlaufzeit_$T.pkl
    [ -e $M ] && return 0
    while [ "$(frei)" -lt 30 ]; do sleep 120; done
    rm -rf $P/models/psp_training_$T
    note "Training Arm $1 beginnt ($2 Epochen, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T --epochs $2 $COMMON --arm $1 2>&1 | filtere >> $P/data/PSP_$T.log
    [ -e $M ] || ende "FEHLER Training Arm $1 (siehe data/PSP_$T.log)" abbruch
    note "Arm $1 fertig: $(grep -oE "'Proben': [0-9]+" $P/data/PSP_$T.log | tail -1); vorher $(grep 'Validierung je Aufgabe' $P/data/PSP_$T.log | head -1 | sed 's/.*Aufgabe: //'); nachher $(grep 'Validierung je Aufgabe' $P/data/PSP_$T.log | tail -1 | sed 's/.*Aufgabe: //'); $(grep 'Suffix-Verlust Zeit-Decoder' $P/data/PSP_$T.log | tail -1 | cut -c1-200)"
}

note "Pipeline T-Learner v3ztl beginnt"
arm aktion 3
arm referenz 2
CUDA_VISIBLE_DEVICES="" $PY $OUT/huelle_bauen.py $MA $MR $QUELLE $H 2>&1 | grep -v Warn >> $OUT/fortschritt.log
[ -e $H ] || ende "FEHLER Hülle (siehe fortschritt.log)" abbruch

note "Prüfstand v3: Modell v3ztl"
S=$R/pruefstand_v3_20261130/pruefstand_v3.py
$PY -u $S modell --name v3ztl --model $H --states 300 --draws 50 --workers 14 2>&1 | grep -E "MODELL|Traceback|Error" >> $OUT/fortschritt.log \
    || note "FEHLER Prüfstand Modell (weiter)"
$PY -u $S auswerten --names v3zdms,v3ztl,sw0sv,simv3_basis,v3zts > $R/pruefstand_v3_20261130/auswerten_v3ztl.log 2>&1 \
    && cp $R/pruefstand_v3_20261130/pruefstand_v3.md $OUT/pruefstand_v3_mit_v3ztl.md || note "FEHLER Prüfstand Auswertung (weiter)"
$PY - $R/pruefstand_v3_20261130/pruefstand_v3_merkmale.csv <<'PYEOF' >> $OUT/fortschritt.log 2>&1
import sys
import pandas as pd
d = pd.read_csv(sys.argv[1])
r = d[d.merkmal == "rest"].assign(fehler=lambda x: (x.modell_wirkung - x.wahr_wirkung).abs())
ziel = r[r.gruppe.str.startswith(("nach V. / ziel_in", "leads / betrag_unter=11000"))]
for m in ("v3zdms", "v3ztl", "sw0sv"):
    a = r[r.modell == m]
    print(f"Prüfstand {m}: Restzeit-Wirkung |Fehler| alle Zellen {a.fehler.mean():.2f} d, Ziel-Zellen {ziel[ziel.modell == m].fehler.mean():.2f} d, "
          f"Korrelation {a.modell_wirkung.corr(a.wahr_wirkung):.2f}, mittlere |Wirkung| {a.modell_wirkung.abs().mean():.2f} (wahr {a.wahr_wirkung.abs().mean():.2f})")
PYEOF

note "Suffixgüte v3: v3zdms, v3ztl"
SUFFIX_V3_MODELLE="v3zdms=$QUELLE_CRN,v3ztl=$H" SUFFIX_V3_OUT=v3ztl $PY -u $R/suffixguete_v3_20261130/suffixguete_v3.py 400 50 14 \
    > $OUT/suffixguete_v3ztl.log 2>&1 || note "FEHLER Suffixgüte (weiter)"

for ARM in dlz_v3ztl konformanz_v3ztl; do
    while pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null || [ "$(frei)" -lt 36 ]; do sleep 120; done
    note "Online $ARM beginnt (12 Seeds, 12 Prozesse, frei $(frei) GB)"
    $PY -u $K/online_konformanz.py $ARM 0-11 12 > $OUT/online_$ARM.log 2>&1 || note "FEHLER Online $ARM (siehe online_$ARM.log)"
    note "Online $ARM beendet: $(grep -c '^COMPLETE' $OUT/online_$ARM.log) Läufe"
    for A in $ARM dlz_v3zdms konformanz_v3zdms regel bank orakel orakel_dlz konformanz_sw0sv dlz_sw0sv cf_rueckwaerts; do
        note "$(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
done
$PY -u $R/zwei_decoder_20261126/wahlen_v3.py konformanz_v3ztl,dlz_v3ztl,konformanz_v3zdms,dlz_v3zdms,orakel,orakel_dlz,konformanz_sw0sv,dlz_sw0sv,cf_rueckwaerts,regel \
    > $OUT/wahlen.log 2>&1 && cp $R/zwei_decoder_20261126/wahlen_v3.md $OUT/wahlen_v3ztl.md || note "FEHLER Wahlen"
ende "Alles fertig" ok
