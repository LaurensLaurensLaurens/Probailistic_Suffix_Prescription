#!/bin/bash
# Ein Modell für beide Ziele, Schritt 2 (2026-11-26, Nutzer: „ja, setz das auf“): den sw0-Netzen fehlt die Stufe B mit Suffix-Verlust,
# die olsv für die Durchlaufzeit hatte (ohne sie hat jedes Options-Netz eigenen Zeitversatz → dlz_sw0 legt bei nachlegen fast immer nach).
# Rezept wie olsv Stufe B (bpic17_psp_option_learner.sh): warm vom Netz k3x4sw0_<kurz> (Statik-Abbildung wird mitgeladen), alle Gewichte,
# GradNorm, LR 3e-5, --sequence-loss, KEINE Kalibrierung; Daten v3-Log ×4. Epochen: olsv hatte 10 (Aktion) / 5 (Referenz) auf dem echten
# Log; der v3-Log ×4 hat je Netz ~4,3-mal so viele Proben → 3 / 2 Epochen (etwa so viele Schritte wie olsv). Stufe B belegt ≈ 12 GB GPU:
# eine zur Zeit. Danach Hülle option_learner_k3x4sw0sv(_schlank_crn).pkl und Online im Simulator v3 (12 Seeds, 300 Ziehungen):
#   dlz_sw0sv         dieselbe Hülle nach der Durchlaufzeit (DLZPolicy)
#   konformanz_sw0sv  dieselbe Hülle nach der Konformität (KonformanzPolicy)
# dann Wahlen je Teilgruppe (ein_modell_20261125/wahlen.py). Log: results_100k/ein_modell_20261125/suffix_verlust/fortschritt.log.
# Aufruf (tmux): bash bpic17_psp_ein_modell_sv.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
E=$P/scripts/results_100k/ein_modell_20261125
SV=$E/suffix_verlust
LOGP=$K/log_effekte_v3_x4/log_raw.pkl
H=$P/models/psp_model_durchlaufzeit_option_learner_k3x4sw0sv.pkl
H_CRN=${H%.pkl}_schlank_crn.pkl
AWKFILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super[(][)][.]__init__'
COMMON="--cases 0 --learning-rate 3e-5 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --only-points --only-points-validation --load-chunks 16 --log-pickle $LOGP --static-in-decoder --sequence-loss"
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
echo 1000 > /proc/self/oom_score_adj 2>/dev/null
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $SV/fortschritt.log; }
frei() { free -g | awk '/Mem:/ {print $7}'; }
gpu_frei() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1; }
online_laeuft() { pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null; }

# Punkt;Options-Token;Kürzel;Epochen – nachlegen zuerst (dort lag der Fehler von dlz_sw0)
NETZE="angebot_nachlegen;O_Create Offer|complete;nachlegen_weiteres;3
angebot_nachlegen;O_Sent (mail and online)|complete;nachlegen_senden;2
annehmen_bei_konzept;A_Accepted|complete;konzept_annehmen;3
annehmen_bei_konzept;W_Complete application|start;konzept_bearbeiten;2
annehmen_nach_vervollstaendigung;A_Accepted|complete;nachv_annehmen;3
annehmen_nach_vervollstaendigung;W_Complete application|resume;nachv_weiter;2
handle_leads;W_Handle leads|start;leads_rueckruf;3
handle_leads;W_Handle leads|withdraw;leads_zurueck;2"

netz() {  # $1 Punkt, $2 Options-Token, $3 Kürzel, $4 Epochen
  local TAG=k3x4sw0sv_$3 MODEL=$P/models/psp_model_durchlaufzeit_k3x4sw0sv_$3.pkl SRC=$P/models/psp_model_durchlaufzeit_k3x4sw0_$3.pkl
  for VERSUCH in 1 2 3; do
    [ -e "$MODEL" ] && break
    while [ "$(frei)" -lt 16 ] || [ "$(gpu_frei)" -lt 13000 ]; do sleep 120; done
    rm -rf "$P/models/psp_training_$TAG"
    note "$TAG beginnt ($4 Epochen, Versuch $VERSUCH, frei $(frei) GB, GPU frei $(gpu_frei) MiB)"
    .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --epochs $4 $COMMON \
        --point "$1" --option "$2" --init-from "$SRC" --vocab-from "$SRC" 2>&1 \
        | awk -v f="$AWKFILTER" '/Error/ || $0 !~ f { print; fflush() }' >> "$P/data/PSP_$TAG.log"
    [ -e "$MODEL" ] && break
    if [ $VERSUCH -lt 3 ] && tail -50 "$P/data/PSP_$TAG.log" | grep -qE "MemoryError|out of memory"; then
      note "$TAG: Speicher voll, neuer Versuch in 10 Minuten"; sleep 600
    else break; fi
  done
  [ -e "$MODEL" ] || { note "Abbruch: $TAG"; return 1; }
  note "$TAG fertig; $(grep -oE "'Proben': [0-9]+" $P/data/PSP_$TAG.log | tail -1); Epoche 1: $(grep 'Suffix-Verlust (CRPS' $P/data/PSP_$TAG.log | head -1 | sed 's/.*Training): //'); letzte: $(grep 'Suffix-Verlust (CRPS' $P/data/PSP_$TAG.log | tail -1 | sed 's/.*Training): //'); Val: $(grep 'Avg Standard Validation Loss' $P/data/PSP_$TAG.log | head -1 | grep -oE '[0-9.]+$') → $(grep 'Avg Standard Validation Loss' $P/data/PSP_$TAG.log | tail -1 | grep -oE '[0-9.]+$')"
}

note "Pipeline beginnt (frei $(frei) GB, GPU frei $(gpu_frei) MiB)"
while IFS=';' read -r -u 3 PUNKT OPT KURZ EP; do
  netz "$PUNKT" "$OPT" "$KURZ" "$EP" || { note "Abbruch im Training"; exit 1; }
done 3<<< "$NETZE"

PAARE=()
while IFS=';' read -r PUNKT OPT KURZ _; do PAARE+=("$PUNKT=$OPT=$P/models/psp_model_durchlaufzeit_k3x4sw0sv_$KURZ.pkl"); done <<< "$NETZE"
CUDA_VISIBLE_DEVICES="" .venv/bin/python ../prescriptive/policies/ev_policy/option_learner_policy.py "$H" "${PAARE[@]}" >> $SV/fortschritt.log 2>&1 \
    || { note "Abbruch: Hülle"; exit 1; }
CUDA_VISIBLE_DEVICES="" .venv/bin/python - "$H" "$H_CRN" <<'PYEOF' >> $SV/fortschritt.log 2>&1 || { note "Abbruch: schlanke Hülle"; exit 1; }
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
note "Hülle gebaut ($H_CRN)"

while online_laeuft || [ "$(frei)" -lt 20 ]; do sleep 120; done
PROZESSE=$(( ($(frei) - 5) * 2 / 5 )); [ $PROZESSE -gt 12 ] && PROZESSE=12; [ $PROZESSE -lt 6 ] && PROZESSE=6
note "Online beginnt: dlz_sw0sv,konformanz_sw0sv, 12 Seeds, $PROZESSE Prozesse (frei $(frei) GB)"
.venv/bin/python -u $K/online_konformanz.py dlz_sw0sv,konformanz_sw0sv 0-11 $PROZESSE > $SV/online.log 2>&1 \
    || { note "FEHLER: Online (siehe online.log)"; exit 1; }
for A in dlz_sw0sv konformanz_sw0sv; do note "fertig: $(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
.venv/bin/python $E/wahlen.py dlz_sw0sv,konformanz_sw0sv,dlz_sw0,konformanz_sw0,orakel_dlz,regel > $SV/wahlen.log 2>&1 \
    && note "Wahlen je Teilgruppe fertig (ein_modell_20261125/wahlen.md)" || note "FEHLER: wahlen.py"
note "Alles fertig"
