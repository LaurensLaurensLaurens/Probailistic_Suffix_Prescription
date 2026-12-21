#!/bin/bash
# PSP mit Rückwärtsinduktion für die Konformität (2026-11-25, Nutzer: „dann mach das hier: PSP mit Rückwärtsinduktion“).
# Gegenstück zum Forest cf_rueckwaerts (76,4 %). Stufen: nachlegen bleibt sw0 (danach kein Wahlpunkt); dann je Stufe 2 nach V., 3 konzept,
# 4 leads (results_100k/rueckwaerts_psp_20261125/rueckwaerts_psp.py):
#   huelle      Hülle für die Log-Erzeugung (sw0, an den Punkten früherer Stufen die neuen rw-Netze)
#   simulieren  16 Läufe × 600 Fenster-Fälle im Simulator mit Effekten v3: Stufenpunkt zufällig, spätere Punkte PSP (100 Ziehungen), frühere Bank
#   wahrheit    Wirkung der Option je Teilgruppe mit PSP danach (im Hintergrund)
#   Training    die zwei Netze des Stufenpunkts auf dem Stufen-Log (--log-pickle), Hebel b (route_gradients), warm vom sw0-Netz derselben Option,
#               3 Epochen, LR 1e-4, Statik-LR 1e-2 → models/psp_model_durchlaufzeit_k3x4rw_<kurz>.pkl
# Danach Endhülle option_learner_k3x4rw_schlank_crn.pkl, Diagnose konformanz_unsicherheit, Online-Arm konformanz_rw (12 Seeds, 300 Ziehungen),
# Wahlen je Teilgruppe. Je Training ≥ 20 GB frei und < 3 Trainings; Log-Erzeugung erst bei ≥ 30 GB frei.
# Log: results_100k/rueckwaerts_psp_20261125/fortschritt.log. Aufruf (tmux): bash bpic17_psp_konformanz_rueckwaerts.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
RW=$P/scripts/results_100k/rueckwaerts_psp_20261125
S=$RW/rueckwaerts_psp.py
H_CRN=$P/models/psp_model_durchlaufzeit_option_learner_k3x4rw_schlank_crn.pkl
AWKFILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super[(][)][.]__init__'
export RWP_LAEUFE=16 RWP_FENSTER=600 RWP_PROZESSE=16 RWP_ZIEHUNGEN=100
cd $ROOT/process-simulation-engine
echo 1000 > /proc/self/oom_score_adj 2>/dev/null
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $RW/fortschritt.log; }
frei() { free -g | awk '/Mem:/ {print $7}'; }
trainings() { pgrep -fc "scripts/train_psp_real.py" ; }
online_laeuft() { pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null; }

netz() {  # $1 Stufen-Log, $2 Punkt, $3 Options-Token, $4 Kürzel
  local TAG=k3x4rw_$4 MODEL=$P/models/psp_model_durchlaufzeit_k3x4rw_$4.pkl SRC=$P/models/psp_model_durchlaufzeit_k3x4sw0_$4.pkl
  for VERSUCH in 1 2 3; do
    [ -e "$MODEL" ] && break
    while [ "$(frei)" -lt 20 ] || [ "$(trainings)" -ge 3 ]; do sleep 120; done
    rm -rf "$P/models/psp_training_$TAG"
    note "$TAG beginnt (3 Epochen, Versuch $VERSUCH, frei $(frei) GB, Trainings $(trainings))"
    PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG \
        --epochs 3 --learning-rate 1e-4 --cases 0 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
        --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --only-points --only-points-validation \
        --load-chunks 2 --log-pickle "$1" --static-in-decoder --static-learning-rate 1e-2 --route-gradients \
        --point "$2" --option "$3" --init-from "$SRC" --vocab-from "$SRC" 2>&1 \
        | awk -v f="$AWKFILTER" '/Error/ || $0 !~ f { print; fflush() }' >> "$P/data/PSP_$TAG.log"
    [ -e "$MODEL" ] && break
    if [ $VERSUCH -lt 3 ] && tail -50 "$P/data/PSP_$TAG.log" | grep -q MemoryError; then note "$TAG: MemoryError, neuer Versuch in 10 Minuten"; sleep 600; else break; fi
  done
  [ -e "$MODEL" ] || { note "Abbruch: $TAG"; return 1; }
  note "$TAG fertig; je Aufgabe vorher: $(grep 'Validierung je Aufgabe' $P/data/PSP_$TAG.log | head -1 | sed 's/.*Aufgabe: //'); nachher: $(grep 'Validierung je Aufgabe' $P/data/PSP_$TAG.log | tail -1 | sed 's/.*Aufgabe: //'); Proben: $(grep -oE "'Proben': [0-9]+" $P/data/PSP_$TAG.log | tail -1)"
}

STUFEN="2;annehmen_nach_vervollstaendigung;nachv;A_Accepted|complete;nachv_annehmen;W_Complete application|resume;nachv_weiter
3;annehmen_bei_konzept;konzept;A_Accepted|complete;konzept_annehmen;W_Complete application|start;konzept_bearbeiten
4;handle_leads;leads;W_Handle leads|start;leads_rueckruf;W_Handle leads|withdraw;leads_zurueck"

note "Pipeline beginnt (frei $(frei) GB)"
while IFS=';' read -r -u 3 STUFE PUNKT KURZ OPT1 NETZ1 OPT2 NETZ2; do
  LOG=$RW/stufe${STUFE}_$KURZ/log_raw.pkl
  if [ -e "$P/models/psp_model_durchlaufzeit_k3x4rw_$NETZ1.pkl" ] && [ -e "$P/models/psp_model_durchlaufzeit_k3x4rw_$NETZ2.pkl" ]; then
    note "Stufe $STUFE: beide Netze gibt es schon, übersprungen"; continue
  fi
  if [ ! -e "$LOG" ]; then
    .venv/bin/python -u $S huelle $STUFE >> $RW/stufe$STUFE.log 2>&1 || { note "Abbruch: Hülle Stufe $STUFE"; exit 1; }
    while [ "$(frei)" -lt 30 ]; do sleep 120; done
    .venv/bin/python -u $S simulieren $STUFE >> $RW/stufe$STUFE.log 2>&1 || { note "Abbruch: Log Stufe $STUFE"; exit 1; }
  fi
  ( .venv/bin/python -u $S wahrheit $STUFE >> $RW/stufe$STUFE.log 2>&1 || note "FEHLER: Wahrheit Stufe $STUFE (weiter)" ) &
  netz "$LOG" "$PUNKT" "$OPT1" "$NETZ1" & PA=$!
  sleep 300
  netz "$LOG" "$PUNKT" "$OPT2" "$NETZ2" & PB=$!
  FEHLER=0
  for PID in $PA $PB; do wait $PID || FEHLER=1; done
  [ $FEHLER -eq 0 ] || { note "Abbruch im Training (Stufe $STUFE)"; exit 1; }
  wait  # Wahrheit
done 3<<< "$STUFEN"

.venv/bin/python -u $S endhuelle >> $RW/endhuelle.log 2>&1 || { note "Abbruch: Endhülle"; exit 1; }
KU_MODELL=$H_CRN KU_NAME=konformanz_unsicherheit_rw .venv/bin/python -u $K/diagnose/konformanz_unsicherheit.py 6 60 > $RW/konformanz_unsicherheit.log 2>&1 \
    && note "Diagnose fertig: $(grep -E '^Gesamt' $K/diagnose/konformanz_unsicherheit_rw.md)" || note "Diagnose FEHLER (weiter)"
while online_laeuft || [ "$(frei)" -lt 20 ]; do sleep 120; done
note "Online-Auswertung konformanz_rw beginnt (12 Seeds, 300 Ziehungen)"
.venv/bin/python -u $K/online_konformanz.py konformanz_rw 0-11 12 > $K/online_konformanz_rw.log 2>&1 \
    && note "Online fertig: $(grep -E '^konformanz_rw ' $K/online_konformanz.md | head -1)" || { note "FEHLER: Online konformanz_rw"; exit 1; }
.venv/bin/python $P/scripts/results_100k/rollout_cf_20261123/forest_wahlen.py cf_rueckwaerts,orakel,regel,konformanz_sw0,konformanz_hb,konformanz_rw \
    > $RW/forest_wahlen.log 2>&1 && note "Wahlen je Teilgruppe fertig" || note "FEHLER: forest_wahlen"
note "Alles fertig"
