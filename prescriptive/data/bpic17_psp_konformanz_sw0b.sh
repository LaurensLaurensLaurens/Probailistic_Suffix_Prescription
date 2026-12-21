#!/bin/bash
# sw0: Netz „konzept annehmen“ länger trainieren (2026-11-24, Nutzer: „Mach beides“). Nach 2 Epochen hat k3x4sw0_konzept_annehmen den
# Effekt v3 „annehmen & ≥ 11k → 40 % W_Validate ausgelassen“ kaum gelernt (gezogen 0,268 / 0,342 bei < 11k / ≥ 11k, Log 0,276 / 0,682;
# befunde 19:20 / 19:35). Hier: dasselbe Rezept (static_in_decoder, static_only, task_weights 1,0, Statik-LR 1e-2), warm vom sw0-Netz
# MIT seiner Abbildung (psp_model init_from lädt sie seit 2026-11-24 mit), 4 weitere Epochen → k3x4sw0e6_konzept_annehmen.
# Hülle option_learner_k3x4sw0b = k3x4sw0 mit diesem Netz statt konzept_annehmen. Prüfungen: Teacher Forcing (sw0 vs sw0b) und gezogene
# Raten. Tor vor dem Online-Test: W_Validate fehlt gezogen nach annehmen bei ≥ 11k ≥ 0,50 und bei < 11k ≤ 0,35. Danach Online-Arm
# konformanz_sw0b (12 Seeds, 300 Ziehungen), Diagnose konformanz_unsicherheit, Wahlen je Teilgruppe.
# Log: results_100k/statik_decoder_20261124/sw0b.log. Aufruf (tmux): bash bpic17_psp_konformanz_sw0b.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
SD=$P/scripts/results_100k/statik_decoder_20261124
LOGP=$K/log_effekte_v3_x4/log_raw.pkl
SW0_CRN=$P/models/psp_model_durchlaufzeit_option_learner_k3x4sw0_schlank_crn.pkl
H=$P/models/psp_model_durchlaufzeit_option_learner_k3x4sw0b.pkl
H_CRN=${H%.pkl}_schlank_crn.pkl
SRC=$P/models/psp_model_durchlaufzeit_k3x4sw0_konzept_annehmen.pkl
TAG=k3x4sw0e6_konzept_annehmen
MODEL=$P/models/psp_model_durchlaufzeit_$TAG.pkl
AWKFILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super[(][)][.]__init__'
COMMON="--cases 0 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --only-points --only-points-validation --load-chunks 16 --log-pickle $LOGP --static-in-decoder --static-only --static-learning-rate 1e-2 --task-weights 1,0"
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
cd $ROOT/process-simulation-engine
echo 1000 > /proc/self/oom_score_adj 2>/dev/null
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $SD/sw0b.log; }
frei() { free -g | awk '/Mem:/ {print $7}'; }
trainings() { pgrep -fc "scripts/train_psp_real.py" ; }
online_laeuft() { pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null; }

note "Beginn (frei $(frei) GB, Trainings $(trainings))"
for VERSUCH in 1 2 3; do
  [ -e "$MODEL" ] && break
  while [ "$(frei)" -lt 20 ] || [ "$(trainings)" -ge 3 ]; do sleep 120; done
  rm -rf "$P/models/psp_training_$TAG"
  note "$TAG beginnt (4 Epochen warm von k3x4sw0_konzept_annehmen, Versuch $VERSUCH, frei $(frei) GB, Trainings $(trainings))"
  .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --epochs 4 --learning-rate 1e-4 $COMMON \
      --point annehmen_bei_konzept --option "A_Accepted|complete" --init-from "$SRC" --vocab-from "$SRC" 2>&1 \
      | awk -v f="$AWKFILTER" '/Error/ || $0 !~ f { print; fflush() }' >> "$P/data/PSP_$TAG.log"
  [ -e "$MODEL" ] && break
  if [ $VERSUCH -lt 3 ] && tail -50 "$P/data/PSP_$TAG.log" | grep -q MemoryError; then note "$TAG: MemoryError, neuer Versuch in 10 Minuten"; sleep 600; else break; fi
done
[ -e "$MODEL" ] || { note "Abbruch: $TAG"; exit 1; }
grep -q "Gewichte übernommen aus $SRC" "$P/data/PSP_$TAG.log" || { note "Abbruch: Warmstart nicht im Log"; exit 1; }
note "$TAG fertig (Val-Verlust je Epoche: $(grep 'Validation Loss for Scheduler' $P/data/PSP_$TAG.log | awk '{print $NF}' | tr '\n' ' '))"

NETZE="annehmen_bei_konzept;A_Accepted|complete;$MODEL
annehmen_bei_konzept;W_Complete application|start;$P/models/psp_model_durchlaufzeit_k3x4sw0_konzept_bearbeiten.pkl
annehmen_nach_vervollstaendigung;A_Accepted|complete;$P/models/psp_model_durchlaufzeit_k3x4sw0_nachv_annehmen.pkl
annehmen_nach_vervollstaendigung;W_Complete application|resume;$P/models/psp_model_durchlaufzeit_k3x4sw0_nachv_weiter.pkl
angebot_nachlegen;O_Create Offer|complete;$P/models/psp_model_durchlaufzeit_k3x4sw0_nachlegen_weiteres.pkl
angebot_nachlegen;O_Sent (mail and online)|complete;$P/models/psp_model_durchlaufzeit_k3x4sw0_nachlegen_senden.pkl
handle_leads;W_Handle leads|start;$P/models/psp_model_durchlaufzeit_k3x4sw0_leads_rueckruf.pkl
handle_leads;W_Handle leads|withdraw;$P/models/psp_model_durchlaufzeit_k3x4sw0_leads_zurueck.pkl"
PAARE=()
while IFS=';' read -r PUNKT OPT PFAD; do PAARE+=("$PUNKT=$OPT=$PFAD"); done <<< "$NETZE"
CUDA_VISIBLE_DEVICES="" .venv/bin/python ../prescriptive/policies/ev_policy/option_learner_policy.py "$H" "${PAARE[@]}" >> $SD/sw0b.log 2>&1 || { note "Abbruch: Hülle"; exit 1; }
CUDA_VISIBLE_DEVICES="" .venv/bin/python - "$H" "$H_CRN" <<'PYEOF' >> $SD/sw0b.log 2>&1 || { note "Abbruch: schlanke Kopie"; exit 1; }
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

UL_HUELLEN="k3x4sw0=$SW0_CRN;k3x4sw0b=$H_CRN" UL_NAME=sw0b_uebergang .venv/bin/python -u $SD/uebergang_lehrer.py 120 10 \
    > $SD/sw0b_uebergang.log 2>&1 && note "Teacher Forcing fertig" || note "Teacher Forcing FEHLER (weiter)"
DIAG_HUELLE=$H_CRN DIAG_NAME=konzept_effekt_gezogen_sw0b .venv/bin/python -u $K/diagnose/konzept_effekt_gezogen.py 120 30 \
    > $SD/konzept_effekt_sw0b.log 2>&1 || { note "Abbruch: gezogene Raten"; exit 1; }
G=$K/diagnose/konzept_effekt_gezogen_sw0b.md
HOCH=$(awk '$1=="gezogen" && $2=="A_Accepted" && $3=="≥" {print $NF}' $G)
NIEDRIG=$(awk '$1=="gezogen" && $2=="A_Accepted" && $3=="<" {print $NF}' $G)
note "gezogen: W_Validate fehlt nach annehmen < 11k $NIEDRIG / ≥ 11k $HOCH (Log 0,276 / 0,682; sw0 0,268 / 0,342)"
if ! awk -v h="$HOCH" -v n="$NIEDRIG" 'BEGIN { exit !(h != "" && n != "" && h >= 0.50 && n <= 0.35) }'; then
  note "Tor NICHT bestanden (≥ 11k ≥ 0,50 und < 11k ≤ 0,35 verlangt) – kein Online-Test"; note "Alles fertig"; exit 0
fi
note "Tor bestanden"

while online_laeuft || [ "$(frei)" -lt 20 ]; do sleep 120; done
note "Online-Auswertung konformanz_sw0b beginnt (12 Seeds, 300 Ziehungen)"
.venv/bin/python -u $K/online_konformanz.py konformanz_sw0b 0-11 12 > $K/online_konformanz_sw0b.log 2>&1 \
    && note "Online fertig: $(grep -E '^konformanz_sw0b ' $K/online_konformanz.md | head -1)" || { note "FEHLER: Online konformanz_sw0b"; exit 1; }
KU_MODELL=$H_CRN KU_NAME=konformanz_unsicherheit_sw0b .venv/bin/python -u $K/diagnose/konformanz_unsicherheit.py 6 60 > $SD/konformanz_unsicherheit_sw0b.log 2>&1 \
    && note "Diagnose fertig: $(grep -E '^Gesamt' $K/diagnose/konformanz_unsicherheit_sw0b.md)" || note "Diagnose FEHLER (weiter)"
.venv/bin/python $P/scripts/results_100k/rollout_cf_20261123/forest_wahlen.py cf_rueckwaerts,cf_konformanz,orakel,regel,konformanz_ol300,konformanz_sim,konformanz_sw0,konformanz_sw0b \
    > $SD/forest_wahlen_sw0b.log 2>&1 && note "Wahlen je Teilgruppe fertig" || note "FEHLER: forest_wahlen"
note "Alles fertig"
