#!/bin/bash
# sw0-Rezept auf allen 8 Konformitätsnetzen (2026-11-24, Nutzer: „ja“). sw0 (bpic17_psp_lernbarkeit_gewichte.sh) hat an konzept/
# vervollständigen als erstes den betragsabhängigen Übergang gelernt (Teacher Forcing 0,236 / 0,094, gezogen 23,0 / 8,2 %; befunde 14:30):
# Statik-Abbildung in jeden Decoder-Schritt (static_in_decoder, mit 0 begonnen, LR 1e-2), nur sie lernt (static_only, Rest = k3x4ol
# eingefroren), und nur über den abgeschwächten Event-Verlust (--task-weights 1,0), 2 Epochen; je Netz warm von SEINEM k3x4ol-Netz.
# k3x4sw0_konzept_bearbeiten gibt es schon (Lernbarkeitstest) und wird übernommen.
#   Stränge A (konzept_annehmen, nachv_annehmen, nachlegen_weiteres) und B (nachv_weiter, nachlegen_senden, 15 min später) sofort;
#   Strang C (leads_rueckruf, leads_zurueck) erst nach dem Ende der Online-Auswertung konformanz_sim (Speicher). Je Netz: ≥ 20 GB frei
#   und < 3 Trainings.
# Danach: Hülle option_learner_k3x4sw0(_schlank_crn).pkl, Prüfungen (uebergang_lehrer k3x4ol vs sw0 → sw0_alle_uebergang.md,
# konzept_effekt_gezogen → konzept_effekt_gezogen_sw0_alle.md, konformanz_unsicherheit → konformanz_unsicherheit_sw0.md), dann Online-Arm
# konformanz_sw0 (12 Seeds, 300 Ziehungen) – wartet, bis der Arm in online_konformanz.py eingetragen ist und keine andere
# Online-Auswertung läuft (die Datei wird während konformanz_sim nicht geändert).
# Log: results_100k/statik_decoder_20261124/sw0_alle.log. Aufruf (tmux): bash bpic17_psp_konformanz_sw0.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
SD=$P/scripts/results_100k/statik_decoder_20261124
LOGP=$K/log_effekte_v3_x4/log_raw.pkl
OL_CRN=$P/models/psp_model_durchlaufzeit_option_learner_k3x4_schlank_crn.pkl
H=$P/models/psp_model_durchlaufzeit_option_learner_k3x4sw0.pkl
H_CRN=${H%.pkl}_schlank_crn.pkl
AWKFILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super[(][)][.]__init__'
COMMON="--cases 0 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --only-points --only-points-validation --load-chunks 16 --log-pickle $LOGP --static-in-decoder --static-only --static-learning-rate 1e-2 --task-weights 1,0"
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
echo 1000 > /proc/self/oom_score_adj 2>/dev/null  # bei Speichermangel zuerst diese Läufe
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $SD/sw0_alle.log; }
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
  local TAG=k3x4sw0_$3 MODEL=$P/models/psp_model_durchlaufzeit_k3x4sw0_$3.pkl SRC=$P/models/psp_model_durchlaufzeit_k3x4ol_$3.pkl
  for VERSUCH in 1 2 3; do
    [ -e "$MODEL" ] && break
    while [ "$(frei)" -lt 20 ] || [ "$(trainings)" -ge 3 ]; do sleep 120; done
    rm -rf "$P/models/psp_training_$TAG"
    note "$TAG beginnt (2 Epochen, Versuch $VERSUCH, frei $(frei) GB, Trainings $(trainings))"
    .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --epochs 2 --learning-rate 1e-4 $COMMON \
        --point "$1" --option "$2" --init-from "$SRC" --vocab-from "$SRC" 2>&1 \
        | awk -v f="$AWKFILTER" '/Error/ || $0 !~ f { print; fflush() }' >> "$P/data/PSP_$TAG.log"
    [ -e "$MODEL" ] && break
    if [ $VERSUCH -lt 3 ] && tail -50 "$P/data/PSP_$TAG.log" | grep -q MemoryError; then note "$TAG: MemoryError, neuer Versuch in 10 Minuten"; sleep 600; else break; fi
  done
  [ -e "$MODEL" ] || { note "Abbruch: $TAG"; return 1; }
  note "$TAG fertig"
}

strang() {  # $1 Kürzel (Leerzeichen-getrennt)
  for KURZ in $1; do
    local ZEILE; ZEILE=$(grep ";$KURZ\$" <<< "$NETZE")
    IFS=';' read -r PUNKT OPT _ <<< "$ZEILE"
    netz "$PUNKT" "$OPT" "$KURZ" || return 1
  done
}

note "Beginn (frei $(frei) GB, Trainings $(trainings))"
[ -e "$P/models/psp_model_durchlaufzeit_k3x4sw0_konzept_bearbeiten.pkl" ] && note "k3x4sw0_konzept_bearbeiten übernommen (Lernbarkeitstest 14:16)"
strang "konzept_annehmen nachv_annehmen nachlegen_weiteres" & PA=$!
sleep 900
strang "nachv_weiter nachlegen_senden" & PB=$!
( while online_laeuft; do sleep 120; done; note "Online-Auswertung beendet, Strang C beginnt"; strang "leads_rueckruf leads_zurueck" ) & PC=$!
FEHLER=0
for PID in $PA $PB $PC; do wait $PID || FEHLER=1; done
[ $FEHLER -eq 0 ] || { note "Abbruch im Training"; exit 1; }

# Hülle aus den 8 sw0-Netzen, schlanke Kopie mit keyed_noise
PAARE=()
while IFS=';' read -r PUNKT OPT KURZ; do PAARE+=("$PUNKT=$OPT=$P/models/psp_model_durchlaufzeit_k3x4sw0_$KURZ.pkl"); done <<< "$NETZE"
CUDA_VISIBLE_DEVICES="" .venv/bin/python ../prescriptive/policies/ev_policy/option_learner_policy.py "$H" "${PAARE[@]}" >> $SD/sw0_alle.log 2>&1 || { note "Abbruch: Hülle"; exit 1; }
CUDA_VISIBLE_DEVICES="" .venv/bin/python - "$H" "$H_CRN" <<'PYEOF' >> $SD/sw0_alle.log 2>&1 || { note "Abbruch: schlanke Kopie"; exit 1; }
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
for key, net in hull.netze.items():
    w = net.net.decoder.input_proj.static_projection.weight.detach()
    print(f"  {key}: Statik-Abbildung Norm {w.norm():.3f}, Betragsspalte {w[:, -1].norm():.3f}")
PYEOF
note "Hülle gebaut ($H_CRN), Prüfungen beginnen"

UL_HUELLEN="k3x4ol=$OL_CRN;k3x4sw0=$H_CRN" UL_NAME=sw0_alle_uebergang .venv/bin/python -u $SD/uebergang_lehrer.py 120 10 \
    > $SD/sw0_alle_uebergang.log 2>&1 && note "Teacher Forcing fertig" || note "Teacher Forcing FEHLER (weiter)"
DIAG_HUELLE=$H_CRN DIAG_NAME=konzept_effekt_gezogen_sw0_alle .venv/bin/python -u $K/diagnose/konzept_effekt_gezogen.py 120 30 \
    > $SD/konzept_effekt_sw0_alle.log 2>&1 && note "gezogen fertig" || note "gezogen FEHLER (weiter)"
KU_MODELL=$H_CRN KU_NAME=konformanz_unsicherheit_sw0 .venv/bin/python -u $K/diagnose/konformanz_unsicherheit.py 6 60 > $SD/konformanz_unsicherheit_sw0.log 2>&1 \
    && note "Diagnose fertig: $(grep -E '^Gesamt' $K/diagnose/konformanz_unsicherheit_sw0.md)" || note "Diagnose FEHLER (weiter)"

# Online: Arm muss in online_konformanz.py stehen (wird nach konformanz_sim eingetragen); keine andere Online-Auswertung parallel
until grep -q '"konformanz_sw0"' $K/online_konformanz.py && ! online_laeuft; do sleep 120; done
note "Online-Auswertung konformanz_sw0 beginnt (12 Seeds, 300 Ziehungen)"
.venv/bin/python -u $K/online_konformanz.py konformanz_sw0 0-11 12 > $K/online_konformanz_sw0.log 2>&1 \
    && note "Online fertig: $(grep -E '^konformanz_sw0 ' $K/online_konformanz.md | head -1)" || { note "FEHLER: Online konformanz_sw0"; exit 1; }
note "Alles fertig"
