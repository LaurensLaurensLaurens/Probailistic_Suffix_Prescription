#!/bin/bash
# Kalender-Zeit im PSP, Probelauf mit 3 Epochen (2026-12-14, Nutzer: „ja, bau das um und trainiere 3 epochen zur probe“).
#   warm von ZZ-TF1 ep25 (echtes BPIC17-Log), --two-decoders time_only --calendar-time: der Zeit-Decoder sieht Uhrzeit und Wochentag und zieht Tag und Stunde;
#   Encoder und Event-Decoder bleiben eingefroren. LR 1e-4 (kopierter Decoder) und 1e-3 (neue Teile), sonst wie ZZ-TF1 (alle Trainingsfälle, Decoder 60, TF 1).
# Protokoll scripts/results_100k/kalender_zeit_20261214/fortschritt.log, je Epoche ein Stand in checkpoints/.
# Aufruf (tmux psp_kalender): bash bpic17_psp_kalender_zeit.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
OUT=$P/scripts/results_100k/kalender_zeit_20261214
TAG=real_alle_s60_normal_zaehler_zeit_tf1_kalender
EPOCHEN=3
LOG=$P/data/PSP_$TAG.log
D=$P/models/psp_training_$TAG
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine || exit 1
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $OUT/fortschritt.log; }
[ -e "$D" ] && { note "Abbruch: $D existiert schon"; exit 1; }
note "Training beginnt ($EPOCHEN Epochen warm von ZZ-TF1 ep25)"
.venv/bin/python -u $P/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs $EPOCHEN --learning-rate 1e-4 \
    --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
    --counters --time-on-event --teacher-forcing 1.0 --constant-lr --option-in-encoder-after-training --init-from $OUT/basis_zztf1_ep25.pkl \
    --two-decoders time_only --calendar-time 2>&1 | grep --line-buffered -v -E "$FILTER" >> "$LOG" &
PT=$!
until { [ -e "$D/resume.pt" ] && [ -e "$D/last.pt" ] && [ -e "$D/model.pkl" ]; } || ! kill -0 $PT 2>/dev/null; do sleep 20; done
note "Epoche 1 fertig, Archivierer startet"
.venv/bin/python -u $P/scripts/archive_training_checkpoints.py --source $D --archive $OUT/checkpoints --first-epoch 1 --last-epoch $EPOCHEN > $OUT/archiv.log 2>&1 &
PA=$!
wait $PT
[ -e $P/models/psp_model_durchlaufzeit_$TAG.pkl ] && note "Training fertig" || note "Training ABBRUCH (Log $LOG)"
sleep 60; kill $PA 2>/dev/null
.venv/bin/python -u $P/scripts/archive_training_checkpoints.py --source $D --archive $OUT/checkpoints --first-epoch 1 --last-epoch $EPOCHEN --once >> $OUT/archiv.log 2>&1
note "Archiv abgeschlossen"
