#!/bin/bash
# Hebel b für die Durchlaufzeit (2026-11-25, Nutzer: „okay dann setze hebel b um“; Frage dahinter: wird ein Modell mit dem
# Statik-Rezept auf der Durchlaufzeit schlechter? olsw0 (nur Abbildung, nur Event-Verlust) war es: Regel 0,55 ± 0,25 d schneller).
# psp_model route_gradients: Statik-Abbildung (neu, mit 0 begonnen), Decoder-LSTM und Event-Köpfe nur über den Event-Verlust, Zeitköpfe nur
# über den Zeitverlust, Rest eingefroren. Je Netz warm von SEINEM olsv-Netz (ol_<kurz>_sv, echter Log), 3 Epochen, LR 3e-5 (wie olsv),
# Statik-LR 1e-2, kein Suffix-Verlust in diesem Schritt (die Zeitköpfe bleiben aber am Zeitverlust).
# Tags olhb_<kurz>; Hülle option_learner_svhb(_schlank_crn).pkl; Wirkungsdiagnose + Prognose; Online-Test Aufbau L (Arm olhb_fest300),
# Auswertung, Register. Zwei Stränge; je Netz ≥ 20 GB frei und < 3 Trainings (parallel bpic17_psp_konformanz_hebel_b.sh).
# Log: results_100k/statik_decoder_20261124/hebel_b/durchlaufzeit.log. Aufruf (tmux): bash bpic17_psp_durchlaufzeit_hebel_b.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
SD=$P/scripts/results_100k/statik_decoder_20261124
HB=$SD/hebel_b
SV=$P/scripts/results_100k/suffix_verlust_20261119
V=$P/scripts/results_100k/modellvergleich_20261116
R=$P/scripts/results_100k/psp_register
H=$P/models/psp_model_durchlaufzeit_option_learner_svhb.pkl
H_CRN=${H%.pkl}_schlank_crn.pkl
AWKFILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super[(][)][.]__init__'
COMMON="--cases 0 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --only-points --only-points-validation --load-chunks 4 --static-in-decoder --static-learning-rate 1e-2 --route-gradients"
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
echo 1000 > /proc/self/oom_score_adj 2>/dev/null
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $HB/durchlaufzeit.log; }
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
  local TAG=olhb_$3 MODEL=$P/models/psp_model_durchlaufzeit_olhb_$3.pkl SRC=$P/models/psp_model_durchlaufzeit_ol_$3_sv.pkl
  for VERSUCH in 1 2 3; do
    [ -e "$MODEL" ] && break
    while [ "$(frei)" -lt 20 ] || [ "$(trainings)" -ge 3 ]; do sleep 120; done
    rm -rf "$P/models/psp_training_$TAG"
    note "$TAG beginnt (3 Epochen, Versuch $VERSUCH, frei $(frei) GB, Trainings $(trainings))"
    .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --epochs 3 --learning-rate 3e-5 $COMMON \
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

note "Beginn (frei $(frei) GB, Trainings $(trainings))"
sleep 300  # die Konformitäts-Pipeline lädt zuerst
strang "nachlegen_weiteres konzept_annehmen nachv_annehmen leads_rueckruf" & PA=$!
sleep 600
strang "nachlegen_senden konzept_bearbeiten nachv_weiter leads_zurueck" & PB=$!
FEHLER=0
for PID in $PA $PB; do wait $PID || FEHLER=1; done
[ $FEHLER -eq 0 ] || { note "Abbruch im Training"; exit 1; }

PAARE=()
while IFS=';' read -r PUNKT OPT KURZ; do PAARE+=("$PUNKT=$OPT=$P/models/psp_model_durchlaufzeit_olhb_$KURZ.pkl"); done <<< "$NETZE"
CUDA_VISIBLE_DEVICES="" .venv/bin/python ../prescriptive/policies/ev_policy/option_learner_policy.py "$H" "${PAARE[@]}" >> $HB/durchlaufzeit.log 2>&1 || { note "Abbruch: Hülle"; exit 1; }
CUDA_VISIBLE_DEVICES="" .venv/bin/python - "$H" "$H_CRN" <<'PYEOF' >> $HB/durchlaufzeit.log 2>&1 || { note "Abbruch: schlanke Kopie"; exit 1; }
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

export WIRKUNG_LABEL="Netz je Wahlpunkt und Option + Suffix-Verlust + Hebel b" WIRKUNG_OUT=wirkung_olhb \
       WIRKUNG_EXTRA=$SV/wirkung_option_learner/ziehungen.pkl:$SV/wirkung_olsw0/ziehungen.pkl
.venv/bin/python -u $SV/wirkung.py "$H" > $HB/wirkung.log 2>&1 && note "Wirkungsdiagnose fertig" || note "Wirkungsdiagnose FEHLER (weiter)"
.venv/bin/python -u $SV/prognose.py > $HB/prognose.log 2>&1
note "Prognose: $(grep -E 'Hebel b' $SV/wirkung_olhb/prognose.md | tr -s ' ')"
unset WIRKUNG_LABEL WIRKUNG_OUT WIRKUNG_EXTRA

while pgrep -f "modellvergleich_20261116/f_zwoelf_seeds.py" > /dev/null || [ "$(frei)" -lt 20 ]; do sleep 120; done
note "Online-Test 12 Seeds beginnt (olhb_fest300)"
.venv/bin/python -u $V/f_zwoelf_seeds.py --arms olhb_fest300 --seeds 0-11 --workers 12 > $HB/online_olhb.log 2>&1
note "Online-Test beendet (Code $?, $(grep -c COMPLETE $HB/online_olhb.log) Seeds)"
.venv/bin/python -u $V/f_zwoelf_auswerten.py > $HB/auswertung.log 2>&1
.venv/bin/python -u $V/abweichungen_regel.py > $HB/abweichungen.log 2>&1
(cd $R && $ROOT/process-simulation-engine/.venv/bin/python online_sammeln.py > /dev/null 2>&1 && $ROOT/process-simulation-engine/.venv/bin/python register_erstellen.py > $HB/register.log 2>&1)
note "$(grep -E '^ *olhb_fest300 ' $V/f_zwoelf_auswertung.md | head -1)"
note "$(grep -E 'als olhb_fest300' $V/f_zwoelf_auswertung.md | tr -s ' ' | tr '\n' ';')"
note "Alles fertig"
