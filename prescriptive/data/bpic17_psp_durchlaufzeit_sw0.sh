#!/bin/bash
# sw0-Rezept auf die Durchlaufzeit übertragen (2026-11-24, Nutzer: „Mach beides“). Grundlage olsv (8 Netze je Wahlpunkt und Option,
# warm vom ZZ-TF1, Suffix-Verlust, echter Log; online +2,46, mit Forest-Rückfall +2,64, Regel +2,63): je Netz Statik-Abbildung in jeden
# Decoder-Schritt (static_in_decoder, mit 0 begonnen, LR 1e-2), nur sie lernt (static_only, Rest = ol_<kurz>_sv eingefroren), nur über
# den abgeschwächten Event-Verlust (--task-weights 1,0, kein Suffix-Verlust), 2 Epochen – wie konformanz_sw0 (75,9 %, befunde 21:50).
# Tags olsw0_<kurz>; Hülle option_learner_svsw0(_schlank_crn).pkl; Wirkungsdiagnose (suffix_verlust_20261119/wirkung.py, mit olsv zum
# Vergleich) + Prognose; Online-Test Aufbau L (korrigierter Simulator, 12 Seeds × 200, Arm olsw0_fest300), Auswertung, Register.
# Zwei Stränge (je 4 Netze); je Netz ≥ 20 GB frei und < 3 Trainings (parallel läuft bpic17_psp_konformanz_sw0b.sh).
# Log: results_100k/statik_decoder_20261124/dlz_sw0.log. Aufruf (tmux): bash bpic17_psp_durchlaufzeit_sw0.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
SD=$P/scripts/results_100k/statik_decoder_20261124
SV=$P/scripts/results_100k/suffix_verlust_20261119
V=$P/scripts/results_100k/modellvergleich_20261116
R=$P/scripts/results_100k/psp_register
H=$P/models/psp_model_durchlaufzeit_option_learner_svsw0.pkl
H_CRN=${H%.pkl}_schlank_crn.pkl
AWKFILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super[(][)][.]__init__'
COMMON="--cases 0 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --only-points --only-points-validation --load-chunks 4 --static-in-decoder --static-only --static-learning-rate 1e-2 --task-weights 1,0"
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
echo 1000 > /proc/self/oom_score_adj 2>/dev/null
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $SD/dlz_sw0.log; }
frei() { free -g | awk '/Mem:/ {print $7}'; }
trainings() { pgrep -fc "scripts/train_psp_real.py" ; }

NETZE="annehmen_bei_konzept;A_Accepted|complete;konzept_annehmen
annehmen_bei_konzept;W_Complete application|start;konzept_bearbeiten
annehmen_nach_vervollstaendigung;A_Accepted|complete;nachv_annehmen
annehmen_nach_vervollstaendigung;W_Complete application|resume;nachv_weiter
angebot_nachlegen;O_Create Offer|complete;nachlegen_weiteres
angebot_nachlegen;O_Sent (mail and online)|complete;nachlegen_senden
handle_leads;W_Handle leads|start;leads_rueckruf
handle_leads;W_Handle leads|withdraw;leads_zurueck"

netz() {  # $1 Punkt, $2 Options-Token, $3 Kürzel
  local TAG=olsw0_$3 MODEL=$P/models/psp_model_durchlaufzeit_olsw0_$3.pkl SRC=$P/models/psp_model_durchlaufzeit_ol_$3_sv.pkl
  for VERSUCH in 1 2 3; do
    [ -e "$MODEL" ] && break
    while [ "$(frei)" -lt 20 ] || [ "$(trainings)" -ge 3 ]; do sleep 120; done
    rm -rf "$P/models/psp_training_$TAG"
    note "$TAG beginnt (2 Epochen, Versuch $VERSUCH, frei $(frei) GB, Trainings $(trainings))"
    .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --epochs 2 --learning-rate 3e-5 $COMMON \
        --point "$1" --option "$2" --init-from "$SRC" --vocab-from "$SRC" 2>&1 \
        | awk -v f="$AWKFILTER" '/Error/ || $0 !~ f { print; fflush() }' >> "$P/data/PSP_$TAG.log"
    [ -e "$MODEL" ] && break
    if [ $VERSUCH -lt 3 ] && tail -50 "$P/data/PSP_$TAG.log" | grep -q MemoryError; then note "$TAG: MemoryError, neuer Versuch in 10 Minuten"; sleep 600; else break; fi
  done
  [ -e "$MODEL" ] || { note "Abbruch: $TAG"; return 1; }
  note "$TAG fertig (Val-Verlust: $(grep 'Validation Loss for Scheduler' $P/data/PSP_$TAG.log | awk '{print $NF}' | tr '\n' ' '))"
}

strang() {  # $1 Kürzel (Leerzeichen-getrennt)
  for KURZ in $1; do
    local ZEILE; ZEILE=$(grep ";$KURZ\$" <<< "$NETZE")
    IFS=';' read -r PUNKT OPT _ <<< "$ZEILE"
    netz "$PUNKT" "$OPT" "$KURZ" || return 1
  done
}

note "Beginn (frei $(frei) GB, Trainings $(trainings))"
sleep 300  # das Konformitäts-Training (sw0b) lädt zuerst
strang "nachlegen_weiteres konzept_annehmen nachv_annehmen leads_rueckruf" & PA=$!
sleep 600
strang "nachlegen_senden konzept_bearbeiten nachv_weiter leads_zurueck" & PB=$!
FEHLER=0
for PID in $PA $PB; do wait $PID || FEHLER=1; done
[ $FEHLER -eq 0 ] || { note "Abbruch im Training"; exit 1; }

PAARE=()
while IFS=';' read -r PUNKT OPT KURZ; do PAARE+=("$PUNKT=$OPT=$P/models/psp_model_durchlaufzeit_olsw0_$KURZ.pkl"); done <<< "$NETZE"
CUDA_VISIBLE_DEVICES="" .venv/bin/python ../prescriptive/policies/ev_policy/option_learner_policy.py "$H" "${PAARE[@]}" >> $SD/dlz_sw0.log 2>&1 || { note "Abbruch: Hülle"; exit 1; }
CUDA_VISIBLE_DEVICES="" .venv/bin/python - "$H" "$H_CRN" <<'PYEOF' >> $SD/dlz_sw0.log 2>&1 || { note "Abbruch: schlanke Kopie"; exit 1; }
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
note "Hülle gebaut ($H_CRN), Wirkungsdiagnose beginnt"

export WIRKUNG_LABEL="Netz je Wahlpunkt und Option + Suffix-Verlust + Statik im Decoder (sw0)" WIRKUNG_OUT=wirkung_olsw0 \
       WIRKUNG_EXTRA=$SV/wirkung_option_learner/ziehungen.pkl:$SV/wirkung_kalibrierung/ziehungen.pkl
.venv/bin/python -u $SV/wirkung.py "$H" > $SD/dlz_sw0_wirkung.log 2>&1 && note "Wirkungsdiagnose fertig" || note "Wirkungsdiagnose FEHLER (weiter)"
.venv/bin/python -u $SV/prognose.py > $SD/dlz_sw0_prognose.log 2>&1
note "Prognose: $(grep -E 'Statik im Decoder' $SV/wirkung_olsw0/prognose.md | tr -s ' ')"
unset WIRKUNG_LABEL WIRKUNG_OUT WIRKUNG_EXTRA

while pgrep -f "modellvergleich_20261116/f_zwoelf_seeds.py" > /dev/null || [ "$(frei)" -lt 20 ]; do sleep 120; done
note "Online-Test 12 Seeds beginnt (olsw0_fest300)"
.venv/bin/python -u $V/f_zwoelf_seeds.py --arms olsw0_fest300 --seeds 0-11 --workers 12 > $SD/dlz_sw0_online.log 2>&1
note "Online-Test beendet (Code $?, $(grep -c COMPLETE $SD/dlz_sw0_online.log) Seeds)"
.venv/bin/python -u $V/f_zwoelf_auswerten.py > $SD/dlz_sw0_auswertung.log 2>&1
.venv/bin/python -u $V/abweichungen_regel.py > $SD/dlz_sw0_abweichungen.log 2>&1
(cd $R && $ROOT/process-simulation-engine/.venv/bin/python online_sammeln.py > /dev/null 2>&1 && $ROOT/process-simulation-engine/.venv/bin/python register_erstellen.py > $SD/dlz_sw0_register.log 2>&1)
note "$(grep -E '^ *olsw0_fest300 ' $V/f_zwoelf_auswertung.md | head -1)"
note "$(grep -E 'als olsw0_fest300' $V/f_zwoelf_auswertung.md | tr -s ' ' | tr '\n' ';')"
note "Alles fertig"
