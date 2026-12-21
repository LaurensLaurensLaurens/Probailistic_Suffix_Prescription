#!/bin/bash
# tlsvk-Kette warm vom ZZ-TF1 Ep. 6 statt Ep. 15 (2026-12-02, Nutzer: „Frühere Checkpoints (Ep. 3–6) als Basis für T-Learner oder
# Suffix-Verlust nehmen statt Ep. 15“). Anlass: TF-Probe Nachfassen – ZZ-TF1 kennt den Effekt bei Ep. 3 / 6 zu 104 / 95 %, bei Ep. 15 nur
# zu 69 %. Ep. 6 statt Ep. 3: fast gleicher Effekt, deutlich bessere allgemeine Suffixgüte (Kreuzentropie 0,355 vs. 0,397).
# Einziger Unterschied zur alten Kette (bpic17_psp_t_learner.sh → bpic17_psp_suffix_verlust.sh → bpic17_psp_suffix_kalibrierung.sh)
# ist die Basis; Rezept je Stufe unverändert:
#   1. T-Learner-Arme: nur Wahlpunkt-Proben je Gruppe, TF 1, LR 3e-5, Aktion 40 / Referenz 20 Epochen
#   2. Suffix-Verlust (--sequence-loss), warm von 1., Aktion 10 / Referenz 5
#   3. + Kalibrierung (--sequence-calibration 3), warm von 2., Aktion 10 / Referenz 5
# Danach Hülle + Kopie mit keyed_noise, TF-Probe und freies Ziehen Nachfassen (batch_besetzung_20261202), Prüfreihe (Register) und
# Online-Test Aufbau F (12 Seeds × 200, 300 Ziehungen, first_only, Arm tlsvk6_fest300) mit Auswertung gegen tlsvk_fest300.
# Trainings nacheinander (je ~16 GB RAM), Start erst bei ≥ 20 GB frei. Aufruf (tmux psp_tl6): bash bpic17_psp_tl_ep6.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
OUT=$P/scripts/results_100k/tl_ep6_20261202
V=$P/scripts/results_100k/modellvergleich_20261116
B=$P/scripts/results_100k/batch_besetzung_20261202
BASE0=$P/scripts/results_100k/zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep6.pkl
HULL=$P/models/psp_model_durchlaufzeit_t_learner_ep6_svk.pkl
HULL_CRN=$P/models/psp_model_durchlaufzeit_t_learner_ep6_svk_crn.pkl
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $OUT/fortschritt.log; }
free_gb() { awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo; }
train() {  # $1 Stufe (leer, sv, svk), $2 Arm, $3 Basis, $4 Epochen, $5 Zusatz-Argumente
  local SUFFIX=$([ -n "$1" ] && echo "_$1")
  local TAG=real_alle_s60_normal_zaehler_zeit_tf1ep6_t_$2$SUFFIX
  local LOG=$P/data/PSP_$TAG.log
  local MODEL=$P/models/psp_model_durchlaufzeit_$TAG.pkl
  while [ "$(free_gb)" -lt 20 ]; do sleep 60; done
  note "Training ${1:-arm} $2 beginnt ($4 Epochen, frei $(free_gb) GB)"
  echo "######## Training ${1:-arm} $2 ($(date +%H:%M:%S))" >> "$LOG"
  [ -e "$MODEL" ] || .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs $4 --learning-rate 3e-5 \
      --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
      --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
      --only-points --only-points-validation --arm $2 --init-from "$3" $5 2>&1 | grep --line-buffered -v -E "$FILTER" >> "$LOG"
  [ -e "$MODEL" ] || { note "Abbruch im Training ${1:-arm} $2"; exit 1; }
  note "Training ${1:-arm} $2 fertig"
}
M=$P/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1ep6_t
for ARM in aktion referenz; do train "" $ARM "$BASE0" $([ $ARM = aktion ] && echo 40 || echo 20) ""; done
for ARM in aktion referenz; do train sv $ARM "${M}_$ARM.pkl" $([ $ARM = aktion ] && echo 10 || echo 5) "--sequence-loss"; done
for ARM in aktion referenz; do train svk $ARM "${M}_${ARM}_sv.pkl" $([ $ARM = aktion ] && echo 10 || echo 5) "--sequence-loss --sequence-calibration 3"; done
CUDA_VISIBLE_DEVICES="" .venv/bin/python ../prescriptive/policies/ev_policy/t_learner_policy.py "${M}_aktion_svk.pkl" "${M}_referenz_svk.pkl" "$HULL" \
    >> $OUT/fortschritt.log 2>&1 || { note "Abbruch: Hülle"; exit 1; }
CUDA_VISIBLE_DEVICES="" .venv/bin/python - "$HULL" "$HULL_CRN" >> $OUT/fortschritt.log 2>&1 <<'EOF' || { note "Abbruch: Kopie keyed_noise"; exit 1; }
import sys
sys.path.insert(0, "..")
from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import PSPModel
hull = PSPModel.load(sys.argv[1])
for m in (hull, hull.aktion):
    m.params = {**(m.params or {}), "keyed_noise": True}
hull.save(sys.argv[2])
print(f"Kopie mit keyed_noise gespeichert: {sys.argv[2]}")
EOF
note "Hülle und Kopie mit keyed_noise gebaut; TF-Probe und freies Ziehen beginnen"
PROBE_NAME=tf_probe_tlsvk6 .venv/bin/python -u $B/tf_probe_nachfassen.py "tlsvk6 (Basis Ep. 6)=$HULL_CRN" > $OUT/tf_probe.log 2>&1 \
  && note "TF-Probe: $(grep -E '^tlsvk6' $OUT/tf_probe.log | head -1)" || note "TF-Probe FEHLER"
ZIEH_NAME=freies_ziehen_tlsvk6 .venv/bin/python -u $B/freies_ziehen_nachfassen.py "tlsvk6 (Basis Ep. 6)=$HULL_CRN" > $OUT/freies_ziehen.log 2>&1 \
  && note "freies Ziehen fertig" || note "freies Ziehen FEHLER"
.venv/bin/python -u $P/scripts/results_100k/suffix_verlust_20261119/pruefreihe.py \
    "t_ep6_svk_crn=T-Learner ep6 Suffix-Verlust + Kalibrierung (Zufallszahlen je Event)=$HULL_CRN" > $OUT/pruefreihe.log 2>&1
note "Prüfreihe fertig, Online-Test 12 Seeds beginnt (tlsvk6_fest300)"
.venv/bin/python -u $V/f_zwoelf_seeds.py --arms tlsvk6_fest300 --seeds 0-11 --workers 12 > $OUT/online_tlsvk6.log 2>&1
note "Online-Test beendet (Code $?, $(grep -c COMPLETE $OUT/online_tlsvk6.log) Seeds)"
.venv/bin/python -u $V/f_zwoelf_auswerten.py > $OUT/online_auswertung.log 2>&1
.venv/bin/python -u $V/abweichungen_regel.py > $OUT/abweichungen.log 2>&1
note "$(grep -E '^ *tlsvk6_fest300 ' $V/f_zwoelf_auswertung.md | head -1)"
note "$(grep -E 'tlsvk6_fest300' $V/f_zwoelf_auswertung.md | grep -E 'schneller' | tr -s ' ' | tr '\n' ';')"
note "Alles fertig"
