#!/bin/bash
# ZZ-TF1 auf dem echten BPIC17-Log 30 Epochen weiter (2026-12-07, Nutzer: „stoppe den Prozess und starte den ZZ-TF1 auf dem
# Originaldatensatz“, vorher „der ZZ-TF1 auf dem Original-Log weiterführt, also weitere 30 Epochen oder so“).
#   warm von A ep21 (…_tf1_weiter21_lr1e4: ZZ-TF1 ep15 → 18 → 21, je 1e-4), 30 Epochen → ZZ-TF1 ep22 … ep51
#   LR 1e-4 fest (--constant-lr), TF 1, sonst wie ZZ-TF1 (alle Trainingsfälle, Decoder 60, Zähler, Zeit je Event, Wahlpunkte dreifach)
# AdamW und GradNorm starten neu (ep21 hat nur Gewichte, kein resume.pt) – wie beim Weitertrainieren am 02.12. Ab jetzt schreibt der
# Trainer je Epoche resume.pt; der Archivierer sichert jede Epoche (checkpoints/ep001 … ep030 = ZZ-TF1 ep22 … ep51), Verlängern
# geht danach mit --resume-from ohne erneuten Neustart. Der Begleiter prüft jede dritte Epoche mit der Event-TF-Probe (CPU).
# Aufruf (tmux psp_zztf1_weiter51): bash bpic17_psp_zztf1_weiter51.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
OUT=$P/scripts/results_100k/zztf1_weiter51_20261207
TAG=real_alle_s60_normal_zaehler_zeit_tf1_weiter51
BASE=$P/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1_weiter21_lr1e4.pkl
EPOCHEN=30
LOG=$P/data/PSP_$TAG.log
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $OUT/fortschritt.log; }
free_gb() { awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo; }
[ -e "$BASE" ] || { note "Abbruch: $BASE fehlt"; exit 1; }
[ -e "$P/models/psp_training_$TAG" ] && { note "Abbruch: models/psp_training_$TAG existiert schon"; exit 1; }
.venv/bin/python -u $OUT/begleiter_weiter51.py > $OUT/begleiter.log 2>&1 &
PW=$!
while [ "$(free_gb)" -lt 24 ]; do sleep 60; done
note "Training beginnt ($EPOCHEN Epochen warm von A ep21, LR 1e-4 fest, TF 1, frei $(free_gb) GB)"
echo "######## Training $TAG ($(date +%H:%M:%S))" >> "$LOG"
.venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs $EPOCHEN --learning-rate 1e-4 \
    --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
    --counters --time-on-event --teacher-forcing 1.0 --constant-lr --option-in-encoder-after-training --init-from "$BASE" 2>&1 \
    | grep --line-buffered -v -E "$FILTER" >> "$LOG" &
PT=$!
# Archivierer erst nach Epoche 1 starten: er liest beim Start resume.pt und last.pt (5-s-Takt, Epoche 1 wird beim ersten Blick gesichert)
D=$P/models/psp_training_$TAG
until { [ -e "$D/resume.pt" ] && [ -e "$D/last.pt" ] && [ -e "$D/model.pkl" ]; } || ! kill -0 $PT 2>/dev/null; do sleep 30; done
note "Epoche 1 fertig (resume.pt da), Archivierer startet"
.venv/bin/python -u $P/scripts/archive_training_checkpoints.py --source $P/models/psp_training_$TAG --archive $OUT/checkpoints \
    --first-epoch 1 --last-epoch $EPOCHEN > $OUT/archiv.log 2>&1 &
PA=$!
wait $PT
[ -e $P/models/psp_model_durchlaufzeit_$TAG.pkl ] && note "Training fertig" || note "Training ABBRUCH (Log $LOG)"
sleep 60; kill $PA 2>/dev/null
.venv/bin/python -u $P/scripts/archive_training_checkpoints.py --source $P/models/psp_training_$TAG --archive $OUT/checkpoints \
    --first-epoch 1 --last-epoch $EPOCHEN --once >> $OUT/archiv.log 2>&1
note "Archiv abgeschlossen; Begleiter prüft die restlichen Stände"
wait $PW
