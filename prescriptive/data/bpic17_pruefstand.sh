#!/bin/bash
# Zielfreier Prüfstand (2026-11-26, Nutzer: „Fang mit Punkt 1 an“), kein Training. scripts/results_100k/pruefstand_20261126/pruefstand.py
# 1  warten, bis der Online-Test zd50 (bpic17_psp_zd50_online.sh) fertig ist und ≥ 30 GB frei sind
# 2  Wahrheit: je Gruppe Simulatorläufe mit genau einer gelosten Entscheidung je Fall (Bank sonst), Seeds 0-7, für
#    „nachlegen ab 2. Besuch“ (seltener) zusätzlich Seeds 8-15; 3.000 Ankünfte, gewertet 500-2.499
# 3  Kopien mit keyed_noise von ZZ-TF1 und ED50 (zd50 und olsv haben sie schon)
# 4  je Modell 500 Zustände je Gruppe, 50 Ziehungen je Option: ZZ-TF1, ED50, ZD50, OLSV (Option-Learner, bestes PSP online ohne Kalibrierung)
# 5  auswerten → pruefstand_20261126/pruefstand.md
# Protokoll pruefstand_20261126/fortschritt.log. Aufruf (tmux): bash bpic17_pruefstand.sh
set -o pipefail
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
W=$P/scripts/results_100k/pruefstand_20261126
S=$W/pruefstand.py
M=$P/models
PY=$ROOT/process-simulation-engine/.venv/bin/python
ONLINE=$P/scripts/results_100k/zwei_decoder_20261126/online_zd50/fortschritt.log
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $W/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { grep -v -E "FutureWarning|applied = df|warnings.warn"; }
cd $ROOT/process-simulation-engine || exit 1
note "Kette beginnt, warte auf den Online-Test zd50"
until grep -q -E "Alles fertig" $ONLINE 2>/dev/null; do sleep 60; done
while pgrep -f "f_zwoelf_seeds.py" > /dev/null || [ "$(frei)" -lt 30 ]; do sleep 60; done

note "2 Wahrheit beginnt (frei $(frei) GB)"
$PY -u $S wahrheit --seeds 0-7 --workers 8 2>&1 | filtere > $W/wahrheit.log || { note "FEHLER Wahrheit"; exit 1; }
$PY -u $S wahrheit --groups "nachlegen ab 2. Besuch" --seeds 8-15 --workers 8 2>&1 | filtere >> $W/wahrheit.log || { note "FEHLER Wahrheit 2"; exit 1; }
note "2 Wahrheit fertig: $(ls -d $W/wahrheit/*_seed* | wc -l) Läufe"

for X in real_alle_s60_normal_zaehler_zeit_tf1 real_alle_s60_normal_zaehler_zeit_tf1_ed50; do
    [ -e $M/psp_model_durchlaufzeit_${X}_crn.pkl ] || CUDA_VISIBLE_DEVICES="" $PY - $M/psp_model_durchlaufzeit_$X.pkl $M/psp_model_durchlaufzeit_${X}_crn.pkl <<'EOF'
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import PSPModel
m = PSPModel.load(sys.argv[1])
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
print("Kopie mit keyed_noise:", sys.argv[2])
EOF
done

for PAAR in "ZZ-TF1=real_alle_s60_normal_zaehler_zeit_tf1_crn" "ED50=real_alle_s60_normal_zaehler_zeit_tf1_ed50_crn" \
            "ZD50=real_alle_s60_normal_zaehler_zeit_tf1_zd50_crn" "OLSV=option_learner_sv_crn"; do
    NAME=${PAAR%%=*}; DATEI=$M/psp_model_durchlaufzeit_${PAAR#*=}.pkl
    note "4 Modell $NAME beginnt"
    $PY -u $S modell --name $NAME --model $DATEI --states 500 --draws 50 --workers 8 2>&1 | filtere >> $W/modelle.log \
        && note "4 Modell $NAME fertig" || note "FEHLER Modell $NAME"
done

$PY -u $S auswerten --names ZZ-TF1,ED50,ZD50,OLSV 2>&1 | filtere > $W/auswerten.log && note "5 Auswertung fertig (pruefstand.md)" || note "FEHLER Auswertung"
note "Alles fertig"
