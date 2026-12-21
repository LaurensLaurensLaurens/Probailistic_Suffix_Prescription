#!/bin/bash
# static_interaction im einzelnen Netz (2026-11-29, Nutzer: „ja“ zu „Option in jedem Decoder-Schritt“): wie v3zsw0 (bpic17_psp_v3_sw0.sh: warm
# aus v3zdms, --two-decoders static_map, lineare Statik-Abbildung LR 1e-2, nur Event-Verlust, Wahlpunkt-Proben des 4-fachen v3-Logs, 2 Epochen),
# dazu die nichtlineare Abbildung [Fallmerkmale, letztes Prefix-Event] → tanh(64) → jeder Schritt des Event-Decoders (--static-interaction 64,
# LR 1e-3, Ausgang mit 0 begonnen). Einziger Unterschied zu v3zsw0 ist die Interaktion. Danach keyed-Kopie (Prüfung: nur Statik-Abbildung
# geändert, neu nur interaction_*), Probe sonde_v3 (v3zsi gegen v3zsw0), online konformanz_v3zsi + dlz_v3zsi (dieselbe Datei).
# Protokoll scripts/results_100k/zwei_decoder_20261126/v3/fortschritt_si.log.
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
Z=$P/scripts/results_100k/zwei_decoder_20261126
OUT=$Z/v3
L4=$P/scripts/results_100k/sim_basis_20261123/log_x4_basisvokabular.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms.pkl
VERGLEICH=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsw0_crn.pkl
T=simv3_zaehler_zeit_tf1_v3zsi
M=$P/models/psp_model_durchlaufzeit_$T.pkl
CRN=$P/models/psp_model_durchlaufzeit_${T}_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt_si.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
cd $ROOT/process-simulation-engine || exit 1
while [ "$(frei)" -lt 30 ]; do sleep 120; done
if [ ! -e $M ]; then
    note "Training $T beginnt (2 Epochen, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T --cases 0 --epochs 2 --learning-rate 1e-3 --point-weight 3 --catalog-points --suffix-size 60 \
        --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
        --only-points --only-points-validation --load-chunks 16 --log-pickle $L4 --vocab-from $QUELLE --init-from $QUELLE \
        --two-decoders static_map --static-in-decoder --static-learning-rate 1e-2 --static-interaction 64 2>&1 | filtere >> $P/data/PSP_$T.log
    [ -e $M ] || { note "FEHLER Training (siehe data/PSP_$T.log)"; exit 1; }
    note "Training fertig: $(grep 'Validierung je Aufgabe' $P/data/PSP_$T.log | tr '\n' ';' | cut -c1-400)"
fi
CUDA_VISIBLE_DEVICES="" $PY - $M $CRN $QUELLE <<'PYEOF'
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
import torch
from prescriptive.estimators.psp_model import PSPModel
m, q = PSPModel.load(sys.argv[1]), PSPModel.load(sys.argv[3])
a, b = q.net.state_dict(), m.net.state_dict()
anders = [k for k in a if not torch.equal(a[k], b[k])]
neu = sorted(set(b) - set(a))
assert anders == ["decoder.input_proj.static_projection.weight"], anders  # von der Quelle nur die Statik-Abbildung geändert
assert neu == ["decoder.input_proj.interaction_embedding.weight", "decoder.input_proj.interaction_hidden.bias",
               "decoder.input_proj.interaction_hidden.weight", "decoder.input_proj.interaction_out.weight"], neu
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
print("Kopie mit keyed_noise:", sys.argv[2], "| geändert:", anders, "| neu:", neu,
      "| mittlerer Betrag interaction_out:", float(b["decoder.input_proj.interaction_out.weight"].abs().mean()))
PYEOF
[ -e $CRN ] || { note "FEHLER keyed-Kopie / Prüfung"; exit 1; }
note "Probe sonde_v3 (v3zsi gegen v3zsw0) beginnt"
SONDE_MODELLE="v3zsi=$CRN,v3zsw0=$VERGLEICH" SONDE_NAME=sonde_v3_zsi CUDA_VISIBLE_DEVICES="" $PY -u $Z/sonde_v3.py 40 30 6 > $Z/sonde_v3_zsi.log 2>&1 \
    && note "Probe fertig: $Z/sonde_v3_zsi.md" || note "FEHLER Probe (siehe sonde_v3_zsi.log), Online läuft trotzdem"
while pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null || [ "$(frei)" -lt 36 ]; do sleep 120; done
note "Online konformanz_v3zsi + dlz_v3zsi beginnt (12 Seeds je Arm, 12 Prozesse, frei $(frei) GB)"
$PY -u $K/online_konformanz.py konformanz_v3zsi,dlz_v3zsi 0-11 12 > $OUT/online_si.log 2>&1 || note "FEHLER Online (siehe online_si.log)"
note "Online beendet: $(grep -c '^COMPLETE' $OUT/online_si.log) Läufe"
for A in konformanz_v3zsi dlz_v3zsi konformanz_v3zsw0 dlz_v3zsw0 konformanz_v3zdms dlz_v3zdms regel bank orakel orakel_dlz konformanz_sw0sv dlz_sw0sv cf_rueckwaerts; do
    note "$(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
note "Alles fertig"
