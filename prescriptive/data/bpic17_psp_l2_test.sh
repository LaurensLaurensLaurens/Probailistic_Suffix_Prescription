#!/bin/bash
# L2-Test (2026-12-02, Nutzer: „Den L2-Term testen, z. B. ZZ-TF1 ab Ep. 3 einige Epochen ohne L2 weitertrainieren und die Probe je
# Epoche wiederholen“). Zwei Läufe warm vom ZZ-TF1 Ep. 3, gleiche Einstellungen wie data/bpic17_psp_real_zaehler_zeit_tf1.sh, 6 Epochen:
#   l2null       --regularization 0 (L2-Term der LSTM-Zellen im Verlust aus)
#   l2kontrolle  Standard 1e-4 (Kontrolle: Warmstart setzt Optimierer und GradNorm-Gewichte zurück)
# Start nacheinander (je Training ~16–20 GB RAM beim Laden; Start erst bei ≥ 24 GB frei), dann parallel auf der GPU. Begleiter
# results_100k/l2_test_20261202/begleiter_l2.py sichert je Epoche den Checkpoint und lässt die TF-Probe Nachfassen laufen.
# Aufruf (tmux psp_l2): bash bpic17_psp_l2_test.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
OUT=$P/scripts/results_100k/l2_test_20261202
BASE=$P/scripts/results_100k/zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep3.pkl
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $OUT/fortschritt.log; }
free_gb() { awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo; }
wait_ram() { while [ "$(free_gb)" -lt "$1" ]; do sleep 60; done; }
start() {  # $1 Lauf, $2 Zusatz-Argumente
  local TAG=real_alle_s60_normal_zaehler_zeit_tf1_ep3_$1
  local LOG=$P/data/PSP_$TAG.log
  wait_ram 24
  note "Training $1 beginnt (frei $(free_gb) GB)"
  echo "######## Training $1 ($(date +%H:%M:%S))" >> "$LOG"
  ( .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs 6 --learning-rate 1e-4 \
      --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
      --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --init-from "$BASE" $2 2>&1 \
      | grep --line-buffered -v -E "$FILTER" >> "$LOG"
    [ -e $P/models/psp_model_durchlaufzeit_$TAG.pkl ] && note "Training $1 fertig" || note "Training $1 ABBRUCH" ) &
  # warten, bis der Loader fertig ist (Trainer gestartet), bevor der nächste Lauf lädt
  until grep -q -E "Mini baches|Abbruch|Error" "$LOG" 2>/dev/null; do sleep 30; done
  note "Training $1: Laden fertig (frei $(free_gb) GB)"
}
mkdir -p $OUT
.venv/bin/python -u $OUT/begleiter_l2.py > $OUT/begleiter.log 2>&1 &
start l2null "--regularization 0"
start l2kontrolle ""
wait
note "Alles fertig"
