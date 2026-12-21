#!/bin/bash
# ZZ-TF1 länger trainieren (2026-12-02, Plan des Nutzers):
#   Ep. 15 → 18       drei Epochen mit 1e-4, warm vom fertigen ZZ-TF1 (Optimierer- und GradNorm-Zustand starten neu: last.pt hat nur Gewichte)
#   ab Ep. 18, Lauf A drei weitere Epochen mit 1e-4 (Kontrolle, insgesamt sechs zusätzliche Epochen)
#   ab Ep. 18, Lauf B dieselben drei Epochen mit 1e-5 (Lernratenvergleich bei gleicher Dauer)
# Einstellungen sonst wie data/bpic17_psp_real_zaehler_zeit_tf1.sh (TF 1, Zähler, Zeit je Event, alle Trainingsfälle). Der Plateau-Scheduler
# (patience 15) greift in drei Epochen nicht, die Lernrate bleibt also fest. Begleiter results_100k/zztf1_weiter_20261202/begleiter_weiter.py:
# je Epoche Checkpoint + Event-TF-Probe, am Ende freies Ziehen. Start eines Trainings erst bei ≥ 24 GB freiem RAM; A und B nacheinander laden.
# Aufruf (tmux psp_weiter): bash bpic17_psp_zztf1_weiter.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
OUT=$P/scripts/results_100k/zztf1_weiter_20261202
FINAL=$P/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl
T1=real_alle_s60_normal_zaehler_zeit_tf1_weiter18
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $OUT/fortschritt.log; }
free_gb() { awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo; }
train() {  # $1 Tag, $2 Basis, $3 Lernrate
  local LOG=$P/data/PSP_$1.log
  while [ "$(free_gb)" -lt 24 ]; do sleep 60; done
  note "Training $1 beginnt (LR $3, frei $(free_gb) GB)"
  echo "######## Training $1 ($(date +%H:%M:%S))" >> "$LOG"
  .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $1 --cases 0 --epochs 3 --learning-rate $3 \
      --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
      --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --init-from "$2" 2>&1 \
      | grep --line-buffered -v -E "$FILTER" >> "$LOG"
  [ -e $P/models/psp_model_durchlaufzeit_$1.pkl ] && note "Training $1 fertig" || note "Training $1 ABBRUCH"
}
loaded() { until grep -q -E "Mini baches|Traceback|Error" "$P/data/PSP_$1.log" 2>/dev/null; do sleep 30; done; note "$1: Laden fertig (frei $(free_gb) GB)"; }
.venv/bin/python -u $OUT/begleiter_weiter.py > $OUT/begleiter.log 2>&1 &
PW=$!  # 2026-12-03: auf den Begleiter warten, sonst endet tmux mit den Trainings und reißt ihn mit (am 03.12. 00:23 passiert)
train $T1 "$FINAL" 1e-4
[ -e $P/models/psp_model_durchlaufzeit_$T1.pkl ] || { note "Abbruch nach Abschnitt 1"; exit 1; }
train ${T1%18}21_lr1e4 $P/models/psp_model_durchlaufzeit_$T1.pkl 1e-4 &
PA=$!
loaded ${T1%18}21_lr1e4
train ${T1%18}21_lr1e5 $P/models/psp_model_durchlaufzeit_$T1.pkl 1e-5 &
PB=$!
wait $PA $PB
note "Trainings fertig; der Begleiter prüft weiter und zieht am Ende frei"
wait $PW
