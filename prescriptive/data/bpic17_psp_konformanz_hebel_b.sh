#!/bin/bash
# Hebel b für die Konformität (2026-11-25, Nutzer: „okay dann setze hebel b um“). psp_model route_gradients: Statik-Abbildung,
# Decoder-LSTM und Event-Köpfe lernen nur über den Event-Verlust, Zeitköpfe nur über den Zeitverlust, Encoder/Embeddings/Eingangsprojektion
# eingefroren; Loss Attenuation, Dropout-Masken, Ziehen unverändert. Je Netz warm von SEINEM k3x4sw0-Netz (mit Abbildung), 3 Epochen,
# LR 1e-4, Statik-LR 1e-2. Rauchtest (statik_decoder_20261124/hebel_b/rauchtest.log): nur die vorgesehenen Gruppen ändern sich.
#   Stufe 1: konzept_annehmen + konzept_bearbeiten, vorläufige Hülle (übrige 6 Netze sw0) → Teacher Forcing + gezogene Raten.
#     Tor: W_Validate fehlt nach annehmen ≥ 11k ≥ 0,50 und < 11k ≤ 0,35 (Log 0,682 / 0,276; sw0 0,342 / 0,268) UND A_Complete doppelt
#     nach vervollständigen < 11k ≥ 0,18 und ≥ 11k ≤ 0,12 (Log 0,299 / 0; sw0 0,230 / 0,082).
#   Stufe 2 (nur wenn bestanden): übrige 6 Netze, Hülle option_learner_k3x4hb(_schlank_crn).pkl, Diagnose konformanz_unsicherheit,
#     Online-Arm konformanz_hb (12 Seeds, 300 Ziehungen), Wahlen je Teilgruppe.
# Je Netz: ≥ 20 GB frei und < 3 Trainings (parallel läuft bpic17_psp_durchlaufzeit_hebel_b.sh).
# Log: results_100k/statik_decoder_20261124/hebel_b/konformanz.log. Aufruf (tmux): bash bpic17_psp_konformanz_hebel_b.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
SD=$P/scripts/results_100k/statik_decoder_20261124
HB=$SD/hebel_b
LOGP=$K/log_effekte_v3_x4/log_raw.pkl
SW0_CRN=$P/models/psp_model_durchlaufzeit_option_learner_k3x4sw0_schlank_crn.pkl
H1=$P/models/psp_model_durchlaufzeit_option_learner_k3x4hb_konzept.pkl
H=$P/models/psp_model_durchlaufzeit_option_learner_k3x4hb.pkl
AWKFILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super[(][)][.]__init__'
COMMON="--cases 0 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --only-points --only-points-validation --load-chunks 16 --log-pickle $LOGP --static-in-decoder --static-learning-rate 1e-2 --route-gradients"
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
echo 1000 > /proc/self/oom_score_adj 2>/dev/null
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $HB/konformanz.log; }
frei() { free -g | awk '/Mem:/ {print $7}'; }
trainings() { pgrep -fc "scripts/train_psp_real.py" ; }
online_laeuft() { pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null; }

NETZE="annehmen_bei_konzept;A_Accepted|complete;konzept_annehmen
annehmen_bei_konzept;W_Complete application|start;konzept_bearbeiten
annehmen_nach_vervollstaendigung;A_Accepted|complete;nachv_annehmen
annehmen_nach_vervollstaendigung;W_Complete application|resume;nachv_weiter
angebot_nachlegen;O_Create Offer|complete;nachlegen_weiteres
angebot_nachlegen;O_Sent (mail and online)|complete;nachlegen_senden
handle_leads;W_Handle leads|start;leads_rueckruf
handle_leads;W_Handle leads|withdraw;leads_zurueck"

netz() {  # $1 Punkt, $2 Options-Token, $3 Kürzel
  local TAG=k3x4hb_$3 MODEL=$P/models/psp_model_durchlaufzeit_k3x4hb_$3.pkl SRC=$P/models/psp_model_durchlaufzeit_k3x4sw0_$3.pkl
  for VERSUCH in 1 2 3; do
    [ -e "$MODEL" ] && break
    while [ "$(frei)" -lt 20 ] || [ "$(trainings)" -ge 3 ]; do sleep 120; done
    rm -rf "$P/models/psp_training_$TAG"
    note "$TAG beginnt (3 Epochen, Versuch $VERSUCH, frei $(frei) GB, Trainings $(trainings))"
    .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --epochs 3 --learning-rate 1e-4 $COMMON \
        --point "$1" --option "$2" --init-from "$SRC" --vocab-from "$SRC" 2>&1 \
        | awk -v f="$AWKFILTER" '/Error/ || $0 !~ f { print; fflush() }' >> "$P/data/PSP_$TAG.log"
    [ -e "$MODEL" ] && break
    if [ $VERSUCH -lt 3 ] && tail -50 "$P/data/PSP_$TAG.log" | grep -q MemoryError; then note "$TAG: MemoryError, neuer Versuch in 10 Minuten"; sleep 600; else break; fi
  done
  [ -e "$MODEL" ] || { note "Abbruch: $TAG"; return 1; }
  note "$TAG fertig; je Aufgabe vorher: $(grep 'Validierung je Aufgabe' $P/data/PSP_$TAG.log | head -1 | sed 's/.*Aufgabe: //'); nachher: $(grep 'Validierung je Aufgabe' $P/data/PSP_$TAG.log | tail -1 | sed 's/.*Aufgabe: //')"
}

strang() {  # $1 Kürzel (Leerzeichen-getrennt)
  for KURZ in $1; do
    local ZEILE; ZEILE=$(grep ";$KURZ\$" <<< "$NETZE")
    IFS=';' read -r PUNKT OPT _ <<< "$ZEILE"
    netz "$PUNKT" "$OPT" "$KURZ" || return 1
  done
}

huelle() {  # $1 Ziel, $2 Kürzel, die aus k3x4hb kommen (Rest k3x4sw0)
  local PAARE=() PUNKT OPT KURZ QUELLE
  while IFS=';' read -r PUNKT OPT KURZ; do
    QUELLE=k3x4sw0; [[ " $2 " == *" $KURZ "* ]] && QUELLE=k3x4hb
    PAARE+=("$PUNKT=$OPT=$P/models/psp_model_durchlaufzeit_${QUELLE}_$KURZ.pkl")
  done <<< "$NETZE"
  CUDA_VISIBLE_DEVICES="" .venv/bin/python ../prescriptive/policies/ev_policy/option_learner_policy.py "$1" "${PAARE[@]}" >> $HB/konformanz.log 2>&1 || return 1
  CUDA_VISIBLE_DEVICES="" .venv/bin/python - "$1" "${1%.pkl}_schlank_crn.pkl" <<'PYEOF' >> $HB/konformanz.log 2>&1
import sys
sys.path.insert(0, "..")
from prescriptive.helpers.datasets import add_paths
add_paths()
import pandas as pd
from prescriptive.estimators.psp_model import PSPModel
hull = PSPModel.load(sys.argv[1])
for m in [hull] + list(dict.fromkeys(hull.netze.values())):
    if isinstance(getattr(m.encoder_decoder, "event_log", None), pd.DataFrame):
        m.encoder_decoder.event_log = m.encoder_decoder.event_log.head(0).copy()  # nur im Training gebraucht (huelle_schlank.py)
    m.params = {**(m.params or {}), "keyed_noise": True}
hull.save(sys.argv[2])
print(f"schlanke Kopie mit keyed_noise: {sys.argv[2]}")
PYEOF
}

note "Beginn Stufe 1 (frei $(frei) GB, Trainings $(trainings))"
strang "konzept_annehmen" & PA=$!
sleep 600
strang "konzept_bearbeiten" & PB=$!
FEHLER=0
for PID in $PA $PB; do wait $PID || FEHLER=1; done
[ $FEHLER -eq 0 ] || { note "Abbruch im Training (Stufe 1)"; exit 1; }
huelle "$H1" "konzept_annehmen konzept_bearbeiten" || { note "Abbruch: vorläufige Hülle"; exit 1; }
H1_CRN=${H1%.pkl}_schlank_crn.pkl
UL_HUELLEN="k3x4sw0=$SW0_CRN;k3x4hb=$H1_CRN" UL_NAME=hebel_b/uebergang .venv/bin/python -u $SD/uebergang_lehrer.py 120 10 \
    > $HB/uebergang.log 2>&1 && note "Teacher Forcing fertig (hebel_b/uebergang.md)" || note "Teacher Forcing FEHLER (weiter)"
DIAG_HUELLE=$H1_CRN DIAG_NAME=konzept_effekt_gezogen_hb .venv/bin/python -u $K/diagnose/konzept_effekt_gezogen.py 120 30 \
    > $HB/konzept_effekt.log 2>&1 || { note "Abbruch: gezogene Raten"; exit 1; }
G=$K/diagnose/konzept_effekt_gezogen_hb.md
VH=$(awk '$1=="gezogen" && $2=="A_Accepted" && $3=="≥" {print $NF}' $G)
VN=$(awk '$1=="gezogen" && $2=="A_Accepted" && $3=="<" {print $NF}' $G)
DN=$(awk '$1=="gezogen" && $2=="W_Complete" && $4=="<" {print $7}' $G)
DH=$(awk '$1=="gezogen" && $2=="W_Complete" && $4=="≥" {print $7}' $G)
note "gezogen: W_Validate fehlt nach annehmen < 11k $VN / ≥ 11k $VH (Log 0,276 / 0,682; sw0 0,268 / 0,342); A_Complete doppelt nach vervollständigen < 11k $DN / ≥ 11k $DH (Log 0,299 / 0; sw0 0,230 / 0,082)"
if ! awk -v vh="$VH" -v vn="$VN" -v dn="$DN" -v dh="$DH" 'BEGIN { exit !(vh != "" && vn != "" && dn != "" && dh != "" && vh >= 0.50 && vn <= 0.35 && dn >= 0.18 && dh <= 0.12) }'; then
  note "Tor NICHT bestanden – keine Stufe 2, kein Online-Test"; note "Alles fertig"; exit 0
fi
note "Tor bestanden, Stufe 2 beginnt"

strang "nachv_annehmen nachlegen_weiteres leads_rueckruf" & PA=$!
sleep 600
strang "nachv_weiter nachlegen_senden leads_zurueck" & PB=$!
FEHLER=0
for PID in $PA $PB; do wait $PID || FEHLER=1; done
[ $FEHLER -eq 0 ] || { note "Abbruch im Training (Stufe 2)"; exit 1; }
ALLE="konzept_annehmen konzept_bearbeiten nachv_annehmen nachv_weiter nachlegen_weiteres nachlegen_senden leads_rueckruf leads_zurueck"
huelle "$H" "$ALLE" || { note "Abbruch: Hülle"; exit 1; }
H_CRN=${H%.pkl}_schlank_crn.pkl
note "Hülle gebaut ($H_CRN)"
KU_MODELL=$H_CRN KU_NAME=konformanz_unsicherheit_hb .venv/bin/python -u $K/diagnose/konformanz_unsicherheit.py 6 60 > $HB/konformanz_unsicherheit.log 2>&1 \
    && note "Diagnose fertig: $(grep -E '^Gesamt' $K/diagnose/konformanz_unsicherheit_hb.md)" || note "Diagnose FEHLER (weiter)"
while online_laeuft || [ "$(frei)" -lt 20 ]; do sleep 120; done
note "Online-Auswertung konformanz_hb beginnt (12 Seeds, 300 Ziehungen)"
.venv/bin/python -u $K/online_konformanz.py konformanz_hb 0-11 12 > $K/online_konformanz_hb.log 2>&1 \
    && note "Online fertig: $(grep -E '^konformanz_hb ' $K/online_konformanz.md | head -1)" || { note "FEHLER: Online konformanz_hb"; exit 1; }
.venv/bin/python $P/scripts/results_100k/rollout_cf_20261123/forest_wahlen.py cf_rueckwaerts,orakel,regel,konformanz_ol300,konformanz_sw0,konformanz_hb \
    > $HB/forest_wahlen.log 2>&1 && note "Wahlen je Teilgruppe fertig" || note "FEHLER: forest_wahlen"
note "Alles fertig"
