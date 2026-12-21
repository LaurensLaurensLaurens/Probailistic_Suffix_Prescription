#!/bin/bash
# Ein Modell, zwei Ziele (2026-11-27, Nutzer: „ja“): EIN Netz mit zwei Decodern auf dem Simulator-Log mit eingebauten Effekten (v3), ohne
# Kalibrierung und ohne Netze je Option; dieselbe Modelldatei online einmal nach Konformität und einmal nach Durchlaufzeit bewertet.
# Stufe 1 v3zd   warm aus simv3_s60_zaehler_zeit_tf1 (ZZ-TF1 nur auf log_effekte_v3), --two-decoders frozen, --input-dropout 0.5
#                (Event-Decoder), --static-in-decoder (Fallmerkmale nur im Event-Decoder, eigene Lernrate 1e-2), 4 Epochen (wie zd50)
# Stufe 2 v3zdms warm aus Stufe 1, --two-decoders time_only (nur der Zeit-Decoder lernt), Suffix- + Meilenstein-Verlust,
#                --time-input-dropout 0.5, 2 Epochen (wie zdms)
# dann Kopie mit keyed_noise und online_konformanz.py konformanz_v3zdms,dlz_v3zdms 0-11 (Aufbau F, 12 × 200, 300 Ziehungen, first_only)
# Protokoll scripts/results_100k/zwei_decoder_20261126/v3/fortschritt.log. Aufruf (tmux): bash bpic17_psp_v3_zwei_decoder.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
OUT=$P/scripts/results_100k/zwei_decoder_20261126/v3
LOG1=$K/log_effekte_v3/log_raw.pkl
BASIS=$P/models/psp_model_durchlaufzeit_simv3_s60_zaehler_zeit_tf1.pkl
T1=simv3_zaehler_zeit_tf1_v3zd
T2=simv3_zaehler_zeit_tf1_v3zdms
M1=$P/models/psp_model_durchlaufzeit_$T1.pkl
M2=$P/models/psp_model_durchlaufzeit_$T2.pkl
CRN=$P/models/psp_model_durchlaufzeit_${T2}_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
COMMON="--cases 0 --learning-rate 1e-4 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps
        --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --log-pickle $LOG1"
cd $ROOT/process-simulation-engine || exit 1
while [ "$(frei)" -lt 36 ]; do sleep 120; done
if [ ! -e $M1 ]; then
    note "Stufe 1 $T1 beginnt (4 Epochen, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T1 $COMMON --epochs 4 --init-from $BASIS --two-decoders frozen --input-dropout 0.5 \
        --static-in-decoder --static-learning-rate 1e-2 2>&1 | filtere >> $P/data/PSP_$T1.log
    [ -e $M1 ] || { note "FEHLER Stufe 1 (siehe data/PSP_$T1.log)"; exit 1; }
    note "Stufe 1 fertig: $(grep 'Validierung je Aufgabe' $P/data/PSP_$T1.log | tail -1 | cut -c1-160)"
fi
while [ "$(frei)" -lt 36 ]; do sleep 120; done
if [ ! -e $M2 ]; then
    note "Stufe 2 $T2 beginnt (2 Epochen, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T2 $COMMON --epochs 2 --init-from $M1 --two-decoders time_only --static-in-decoder \
        --sequence-loss --milestone-loss --time-input-dropout 0.5 2>&1 | filtere >> $P/data/PSP_$T2.log
    [ -e $M2 ] || { note "FEHLER Stufe 2 (siehe data/PSP_$T2.log)"; exit 1; }
    note "Stufe 2 fertig: $(grep -E 'Validierung je Aufgabe|Suffix-Verlust Zeit' $P/data/PSP_$T2.log | tail -2 | cut -c1-200 | tr '\n' ';')"
fi
CUDA_VISIBLE_DEVICES="" $PY - $M2 $CRN <<'PYEOF'
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import PSPModel, _StaticProjection
m = PSPModel.load(sys.argv[1])
assert type(m.net).__name__ == "TwoDecoderNet" and isinstance(m.net.decoder.input_proj, _StaticProjection)
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
print("Kopie mit keyed_noise:", sys.argv[2])
PYEOF
[ -e $CRN ] || { note "FEHLER keyed-Kopie"; exit 1; }
while pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null || [ "$(frei)" -lt 36 ]; do sleep 120; done
note "Online konformanz_v3zdms + dlz_v3zdms beginnt (12 Seeds je Arm, 12 Prozesse, frei $(frei) GB)"
$PY -u $K/online_konformanz.py konformanz_v3zdms,dlz_v3zdms 0-11 12 > $OUT/online.log 2>&1 || note "FEHLER Online (siehe online.log)"
note "Online beendet: $(grep -c '^COMPLETE' $OUT/online.log) Läufe"
for A in konformanz_v3zdms dlz_v3zdms regel bank orakel orakel_dlz konformanz_sw0sv dlz_sw0sv cf_rueckwaerts; do note "$(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
note "Alles fertig"
