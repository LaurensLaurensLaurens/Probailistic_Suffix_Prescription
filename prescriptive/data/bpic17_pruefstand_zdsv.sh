#!/bin/bash
# Prüfstand für den Pilot zdsv (2026-11-26): wartet auf das fertige Modell, baut die Kopie mit keyed_noise, zieht 500 Zustände je Gruppe
# (50 Ziehungen je Option) und wertet mit ZZ-TF1, ED50, ZD50, OLSV, ZDSV neu aus (pruefstand_20261126/pruefstand.md).
set -o pipefail
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
W=$P/scripts/results_100k/pruefstand_20261126
M=$P/models
CODE=${1:-zdsv}  # 26.11. abends: Kürzel als Argument (zdsv, zdsvtd)
NAME=$(echo $CODE | tr a-z A-Z)
X=real_alle_s60_normal_zaehler_zeit_tf1_$CODE
PY=$ROOT/process-simulation-engine/.venv/bin/python
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $W/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
cd $ROOT/process-simulation-engine || exit 1
note "$CODE: warte auf das fertige Modell"
until [ -e $M/psp_model_durchlaufzeit_$X.pkl ]; do grep -q "Abbruch im Training" $P/data/PSP_$X.log && { note "$CODE: Training abgebrochen"; exit 1; }; sleep 60; done
sleep 60
while [ "$(frei)" -lt 24 ]; do sleep 60; done
CUDA_VISIBLE_DEVICES="" $PY - $M/psp_model_durchlaufzeit_$X.pkl $M/psp_model_durchlaufzeit_${X}_crn.pkl <<'PYEOF'
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import PSPModel
m = PSPModel.load(sys.argv[1])
assert type(m.net).__name__ == "TwoDecoderNet"
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
PYEOF
note "$CODE: Modell $NAME beginnt"
$PY -u $W/pruefstand.py modell --name $NAME --model $M/psp_model_durchlaufzeit_${X}_crn.pkl --states 500 --draws 50 --workers 6 2>&1 \
    | grep -v -E "FutureWarning|applied = df|warnings.warn" >> $W/modelle.log && note "$CODE: Modell $NAME fertig" || { note "FEHLER Modell $NAME"; exit 1; }
$PY -u $W/pruefstand.py auswerten --names ZZ-TF1,ED50,ZD50,OLSV,ZDSV${CODE:+$([ $CODE != zdsv ] && echo ,$NAME)} 2>&1 | grep -v -E "FutureWarning|applied = df|warnings.warn" > $W/auswerten.log \
    && note "$CODE: Auswertung fertig (pruefstand.md)" || note "FEHLER Auswertung"
note "$CODE: Alles fertig"
