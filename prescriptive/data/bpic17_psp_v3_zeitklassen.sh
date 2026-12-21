#!/bin/bash
# Zeitklassen im Zeit-Decoder (2026-12-01, Nutzer: „ja, bau die Zeitklassen so um und starte“).
# v3zk = v3zdb1-Rezept (warm aus simv3, --two-decoders frozen, Eingabe-Dropout 0,5 und Statik im Event-Decoder, 4 Epochen, LR 1e-4, TF 1,
# β-NLL 1) plus --gap-class-head: der Abstand kommt als Klasse (0 | 1 min | 1 h | 1 d, darüber gleiche Zeitmasse, oben beim 99,9-%-Quantil
# geschlossen) + beschnittene Normalverteilung je Klasse aus dem Zeit-Decoder, Verlust = Likelihood der Mischung (zwei_decoder.py).
# Einziger Unterschied zu v3zdb1 = die Zeitklassen. Danach: keyed-Kopie, TF-Sonde (1.500 Bank-Fälle, Vergleich simv3 / v3zd / v3zdb1 /
# v3zdms in bnll_v3_20261201/zeit_je_event.md) und Suffixgüte v3 (frei gezogen ab den Wahlpunkten) für v3zd, v3zdb1, v3zk.
# Protokoll scripts/results_100k/zeitklassen_20261201/fortschritt.log, Merker fortschritt.fertig (ok | abbruch). Aufruf (tmux): bash <dieses Skript>
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
OUT=$P/scripts/results_100k/zeitklassen_20261201
SONDE=$P/scripts/results_100k/bnll_v3_20261201
LOG1=$K/log_effekte_v3/log_raw.pkl
BASIS=$P/models/psp_model_durchlaufzeit_simv3_s60_zaehler_zeit_tf1.pkl
T=simv3_zaehler_zeit_tf1_v3zk
M=$P/models/psp_model_durchlaufzeit_$T.pkl
CRN=$P/models/psp_model_durchlaufzeit_${T}_crn.pkl
ZD_CRN=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zd_crn.pkl
ZDB1_CRN=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdb1_crn.pkl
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
    note "Training $T beginnt (wie v3zdb1 + --gap-class-head, 4 Epochen, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T $COMMON --epochs 4 --init-from $BASIS --two-decoders frozen --input-dropout 0.5 \
        --static-in-decoder --static-learning-rate 1e-2 --beta-nll 1.0 --gap-class-head 2>&1 | filtere >> $P/data/PSP_$T.log
    [ -e $M ] || { note "FEHLER Training (siehe data/PSP_$T.log)"; ende abbruch; }
    note "Training fertig: $(grep 'Zeitklassen (Training' $P/data/PSP_$T.log | tail -1 | cut -c1-160)"
fi

if [ ! -e $CRN ]; then  # Kopie mit keyed_noise für die Suffixgüte (wie die übrigen v3-Netze dort)
    CUDA_VISIBLE_DEVICES="" $PY - $M $CRN <<'PYEOF'
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import PSPModel
m = PSPModel.load(sys.argv[1])
assert m.net.time_decoder.gap_class_head is not None
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
print("Kopie mit keyed_noise:", sys.argv[2])
PYEOF
    [ -e $CRN ] || { note "FEHLER keyed-Kopie $CRN"; ende abbruch; }
fi

note "Zeiten je Event unter TF (1.500 Bank-Fälle) für v3zk"
ZEIT_THREADS=16 $PY -u $SONDE/zeit_je_event_v3.py 1500 v3zk=$M > $OUT/zeit_je_event_v3zk.log 2>&1 || note "FEHLER zeit_je_event (siehe Log)"
note "$(grep -A30 'Schritte ' $OUT/zeit_je_event_v3zk.log | head -20 | tr -s ' ' | tr '\n' ';')"

note "Suffixgüte v3 (frei gezogen ab den Wahlpunkten) für v3zd, v3zdb1, v3zk, frei $(frei) GB"
while [ "$(frei)" -lt 30 ]; do sleep 120; done
SUFFIX_V3_MODELLE="v3zd=$ZD_CRN,v3zdb1=$ZDB1_CRN,v3zk=$CRN" SUFFIX_V3_OUT=zeitklassen \
    $PY -u $P/scripts/results_100k/suffixguete_v3_20261130/suffixguete_v3.py 250 50 8 > $OUT/suffixguete.log 2>&1 \
    || note "FEHLER Suffixgüte (siehe suffixguete.log)"
note "Suffixgüte fertig: Ergebnisse in suffixguete_v3_20261130/zeitklassen/"
ende ok
