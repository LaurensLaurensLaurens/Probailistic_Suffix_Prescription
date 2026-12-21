#!/bin/bash
# ZZ mit TF-Stufen (2026-12-02, Nutzer: „ZZ, TF und 1e-4, jede Epoche mit 0,02 TF weniger, Rest auf 0; wenn es anhält, kann ich
# nachtrainieren, also weitere Epochen dranhängen“). Einstellungen wie ZZ / ZZ-TF1 (alle Trainingsfälle, Decoder 60, Zähler, Zeit je
# Event, Wahlpunkte dreifach, statische Merkmale ohne Zukunft), dazu:
#   --tf-step 0.02   TF = max(0, 1 − 0,02 · (Gesamtepoche − 1)): 1,00 / 0,98 / … / 0,02 (Ep. 50) / 0 ab Ep. 51
#   --constant-lr    Lernrate fest 1e-4 (der Plateau-Scheduler sähe den im freien Lauf gemessenen Validierungsverlust)
# Teil 1 trainiert von Grund auf. Teil k > 1 macht mit --resume-from am vollen Stand (resume.pt) von Teil k−1 weiter: Gewichte,
# AdamW, Scheduler, GradNorm samt Anfangsverlusten, Zufallszustände, Gesamtepoche – der TF-Plan läuft nahtlos weiter, nichts startet neu.
# Der Begleiter (results_100k/zz_tfstufen_20261202/begleiter_tfstufen.py) prüft jede Epoche (Event-Probe, freies Ziehen mit Gültigkeit)
# und schreibt verlauf.md.
# Aufruf (tmux): bash bpic17_psp_zz_tfstufen.sh <teil> <epochen>    z. B. Teil 1 mit 51 Epochen, später Teil 2 mit 10 weiteren
#   optional drittes Argument: resume_ep<N>.pt aus results_100k/zz_tfstufen_20261202/checkpoints/ (Weitermachen ab einer früheren Epoche)
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
OUT=$P/scripts/results_100k/zz_tfstufen_20261202
TEIL=${1:?Teil fehlt (1 = von Grund auf)}; EPOCHEN=${2:?Zahl der Epochen dieses Teils fehlt}
TAG=real_alle_s60_normal_zaehler_zeit_tfstufen_teil$TEIL
LOG=$P/data/PSP_$TAG.log
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') teil$TEIL: $1" >> $OUT/fortschritt.log; }
free_gb() { awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo; }
RESUME=""
if [ -n "$3" ]; then  # optional: Weitermachen von einem bestimmten Stand, z. B. results_100k/zz_tfstufen_20261202/checkpoints/resume_ep30.pt
  [ -e "$3" ] || { note "Abbruch: $3 fehlt"; exit 1; }
  RESUME="--resume-from $3"
elif [ "$TEIL" -gt 1 ]; then
  PREV=$P/models/psp_training_real_alle_s60_normal_zaehler_zeit_tfstufen_teil$((TEIL-1))/resume.pt
  [ -e "$PREV" ] || { note "Abbruch: $PREV fehlt"; exit 1; }
  RESUME="--resume-from $PREV"
fi
.venv/bin/python -u $OUT/begleiter_tfstufen.py $TEIL $EPOCHEN > $OUT/begleiter_teil$TEIL.log 2>&1 &
while [ "$(free_gb)" -lt 24 ]; do sleep 60; done
note "Training beginnt ($EPOCHEN Epochen, frei $(free_gb) GB${RESUME:+, weiter aus Teil $((TEIL-1))})"
echo "######## Training Teil $TEIL ($(date +%H:%M:%S))" >> "$LOG"
.venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs $EPOCHEN --learning-rate 1e-4 \
    --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
    --counters --time-on-event --option-in-encoder-after-training --tf-step 0.02 --constant-lr $RESUME 2>&1 \
    | grep --line-buffered -v -E "$FILTER" >> "$LOG"
[ -e $P/models/psp_model_durchlaufzeit_$TAG.pkl ] && note "Training fertig" || note "Training ABBRUCH (Log $LOG)"
wait
