#!/bin/bash
# β-NLL in v3 (2026-12-01, Nutzer: „trenne simv3 auf zwei Decoder, einen für den Event-Verlust und einen für den Zeitverlust, dann mach
# β-NLL und sieh nach, wie gut die Zeiten vorhergesagt werden“).
# v3zdb1 = genau Stufe 1 von bpic17_psp_v3_zwei_decoder.sh (v3zd: warm aus simv3, --two-decoders frozen, Eingabe-Dropout 0,5 und Statik
# nur im Event-Decoder, 4 Epochen, LR 1e-4, TF 1) plus --beta-nll 1.0. v3zd ist damit die Kontrolle ohne β: der Zeit-Decoder lernt unter
# TF nur aus echten Events und dem Zeitverlust, Eingabe-Dropout und Statik wirken nur im Event-Decoder.
# Danach für v3zdb1 (Vergleich simv3 / v3zd / v3zdms): eventzeit.py (Versatz von μ je Event aus den Gewichten), zeit_je_event_v3.py
# (Teacher Forcing auf 1.500 Bank-Fällen: μ, gezogenes Mittel, Abdeckung, CRPS je Event, Summe über den echten Pfad) und Suffixgüte v3
# (frei gezogen ab den Wahlpunkten: DLS, Länge, Abstand Schritt 1, Restzeit-Fehler, CRPS, Abdeckung) für v3zd und v3zdb1.
# Protokoll scripts/results_100k/bnll_v3_20261201/fortschritt.log, Merker fortschritt.fertig (ok | abbruch). Aufruf (tmux): bash <dieses Skript>
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
OUT=$P/scripts/results_100k/bnll_v3_20261201
LOG1=$K/log_effekte_v3/log_raw.pkl
BASIS=$P/models/psp_model_durchlaufzeit_simv3_s60_zaehler_zeit_tf1.pkl
T=simv3_zaehler_zeit_tf1_v3zdb1
M=$P/models/psp_model_durchlaufzeit_$T.pkl
CRN=$P/models/psp_model_durchlaufzeit_${T}_crn.pkl
KONTROLLE=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zd.pkl
KONTROLLE_CRN=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zd_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
mkdir -p $OUT
rm -f $OUT/fortschritt.fertig
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
ende() { echo "$1" > $OUT/fortschritt.fertig; note "Ende: $1"; exit 0; }
COMMON="--cases 0 --learning-rate 1e-4 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps
        --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --log-pickle $LOG1"
cd $ROOT/process-simulation-engine || exit 1

note "Warte auf 36 GB freien Speicher (jetzt $(frei) GB)"
while [ "$(frei)" -lt 36 ]; do sleep 120; done
if [ ! -e $M ]; then
    note "Training $T beginnt (wie v3zd + --beta-nll 1.0, 4 Epochen, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T $COMMON --epochs 4 --init-from $BASIS --two-decoders frozen --input-dropout 0.5 \
        --static-in-decoder --static-learning-rate 1e-2 --beta-nll 1.0 2>&1 | filtere >> $P/data/PSP_$T.log
    [ -e $M ] || { note "FEHLER Training (siehe data/PSP_$T.log)"; ende abbruch; }
    note "Training fertig: $(grep 'Validierung je Aufgabe' $P/data/PSP_$T.log | tail -1 | cut -c1-160)"
fi

# Kopien mit keyed_noise für die Suffixgüte (wie die übrigen v3-Netze dort)
for PAAR in "$M:$CRN" "$KONTROLLE:$KONTROLLE_CRN"; do
    QUELLE=${PAAR%%:*}; ZIEL=${PAAR##*:}
    [ -e $ZIEL ] && continue
    CUDA_VISIBLE_DEVICES="" $PY - $QUELLE $ZIEL <<'PYEOF'
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import PSPModel
m = PSPModel.load(sys.argv[1])
assert type(m.net).__name__ == "TwoDecoderNet"
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
print("Kopie mit keyed_noise:", sys.argv[2])
PYEOF
    [ -e $ZIEL ] || { note "FEHLER keyed-Kopie $ZIEL"; ende abbruch; }
done

note "eventzeit.py (Gewichte) für v3zd und v3zdb1"
CUDA_VISIBLE_DEVICES="" $PY -u $P/scripts/results_100k/eventzeit_20261201/eventzeit.py $KONTROLLE $M > $OUT/eventzeit.log 2>&1 \
    || note "FEHLER eventzeit (siehe eventzeit.log)"
note "$(grep -h 'SD der wahren\|^A_Cancelled' $P/scripts/results_100k/eventzeit_20261201/eventzeit_${T}.md 2>/dev/null | head -3 | tr '\n' ';')"

note "Zeiten je Event unter TF (1.500 Bank-Fälle) für v3zdb1"
ZEIT_THREADS=16 $PY -u $OUT/zeit_je_event_v3.py 1500 v3zdb1=$M > $OUT/zeit_je_event_v3zdb1.log 2>&1 || note "FEHLER zeit_je_event (siehe Log)"
note "$(tail -16 $OUT/zeit_je_event_v3zdb1.log | tr -s ' ' | tr '\n' ';')"

note "Suffixgüte v3 (frei gezogen ab den Wahlpunkten) für v3zd und v3zdb1, frei $(frei) GB"
while [ "$(frei)" -lt 30 ]; do sleep 120; done
SUFFIX_V3_MODELLE="v3zd=$KONTROLLE_CRN,v3zdb1=$CRN" SUFFIX_V3_OUT=bnll_v3 \
    $PY -u $P/scripts/results_100k/suffixguete_v3_20261130/suffixguete_v3.py 250 50 8 > $OUT/suffixguete.log 2>&1 \
    || note "FEHLER Suffixgüte (siehe suffixguete.log)"
note "Suffixgüte fertig: Ergebnisse in suffixguete_v3_20261130/bnll_v3/"
ende ok
