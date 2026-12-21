#!/bin/bash
# sw0-Rezept im einzelnen Netz (2026-11-29, Nutzer: „okay. Probieren wir erstmal das“): warm aus v3zdms (zwei Decoder, Fallmerkmale im
# Event-Decoder, Zeit-Decoder mit Suffix- + Meilenstein-Verlust), --two-decoders static_map: nur die Statik-Abbildung des Event-Decoders lernt
# (LR 1e-2), nur über den Event-Verlust, alles andere eingefroren; Daten: Proben am Options-Event aller Wahlpunkte des 4-fachen v3-Logs
# (log_x4_basisvokabular, --only-points, --load-chunks 16), 2 Epochen (wie sw0). Danach keyed-Kopie und online konformanz_v3zsw0 + dlz_v3zsw0
# (dieselbe Datei für beide Bewertungen). Protokoll scripts/results_100k/zwei_decoder_20261126/v3/fortschritt_sw0.log.
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
OUT=$P/scripts/results_100k/zwei_decoder_20261126/v3
L4=$P/scripts/results_100k/sim_basis_20261123/log_x4_basisvokabular.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms.pkl
T=simv3_zaehler_zeit_tf1_v3zsw0
M=$P/models/psp_model_durchlaufzeit_$T.pkl
CRN=$P/models/psp_model_durchlaufzeit_${T}_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt_sw0.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
cd $ROOT/process-simulation-engine || exit 1
while [ "$(frei)" -lt 30 ]; do sleep 120; done
if [ ! -e $M ]; then
    note "Training $T beginnt (2 Epochen, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T --cases 0 --epochs 2 --learning-rate 1e-4 --point-weight 3 --catalog-points --suffix-size 60 \
        --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
        --only-points --only-points-validation --load-chunks 16 --log-pickle $L4 --vocab-from $QUELLE --init-from $QUELLE \
        --two-decoders static_map --static-in-decoder --static-learning-rate 1e-2 2>&1 | filtere >> $P/data/PSP_$T.log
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
assert anders == ["decoder.input_proj.static_projection.weight"], anders  # nur die Statik-Abbildung hat sich geändert
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
print("Kopie mit keyed_noise:", sys.argv[2], "| geändert:", anders)
PYEOF
[ -e $CRN ] || { note "FEHLER keyed-Kopie / Prüfung"; exit 1; }
while pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null || [ "$(frei)" -lt 36 ]; do sleep 120; done
note "Online konformanz_v3zsw0 + dlz_v3zsw0 beginnt (12 Seeds je Arm, 12 Prozesse, frei $(frei) GB)"
$PY -u $K/online_konformanz.py konformanz_v3zsw0,dlz_v3zsw0 0-11 12 > $OUT/online_sw0.log 2>&1 || note "FEHLER Online (siehe online_sw0.log)"
note "Online beendet: $(grep -c '^COMPLETE' $OUT/online_sw0.log) Läufe"
for A in konformanz_v3zsw0 dlz_v3zsw0 konformanz_v3zdms dlz_v3zdms regel bank orakel orakel_dlz konformanz_sw0 konformanz_sw0sv dlz_sw0sv cf_rueckwaerts; do
    note "$(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
note "Alles fertig"
