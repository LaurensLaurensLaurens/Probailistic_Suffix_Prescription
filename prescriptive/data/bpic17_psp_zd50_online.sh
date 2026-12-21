#!/bin/bash
# zd50 ohne Training prüfen (2026-11-26, Nutzer: „Mach erstmal nur das“): Modellkopie mit keyed_noise
# (models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1_zd50_crn.pkl, sonst unverändert)
# 1  psp_rauschen auf der Kopie (wie in der Prüfreihe: 200 Testentscheidungen je Punkt, 100 Ziehungen) → Entscheidungsrauschen mit
#    Kopplung, Vergleich mit pilot_zd50/rauschen_final (ohne keyed_noise)
# 2  online wie der Option-Learner: Aufbau F, 12 Seeds × 200 Fälle, 300 Ziehungen fest, keyed_noise, first_only angebot_nachlegen
#    (Arm zd50_fest300 in f_zwoelf_seeds.py; bank / regel / olsv_fest300 liegen schon vor), 12 Prozesse
# 3  f_zwoelf_auswerten.py, abweichungen_regel.py, Register (online_sammeln.py, register_erstellen.py)
# Protokoll: scripts/results_100k/zwei_decoder_20261126/online_zd50/fortschritt.log. Aufruf (tmux): bash bpic17_psp_zd50_online.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
V=$P/scripts/results_100k/modellvergleich_20261116
R=$P/scripts/results_100k/psp_register
OUT=$P/scripts/results_100k/zwei_decoder_20261126/online_zd50
MODEL=$P/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1_zd50_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
cd $ROOT/process-simulation-engine || exit 1
[ -e $MODEL ] || { note "FEHLER: $MODEL fehlt"; exit 1; }

note "1 psp_rauschen mit keyed_noise beginnt"
CUDA_VISIBLE_DEVICES="" PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml \
    $PY -u $P/scripts/psp_rauschen.py --model $MODEL --workers 4 --threads 2 --out $OUT/rauschen_crn > $OUT/rauschen_crn.log 2>&1 \
    && note "1 psp_rauschen fertig" || note "FEHLER: psp_rauschen (siehe rauschen_crn.log), weiter mit online"

while [ "$(frei)" -lt 36 ]; do sleep 120; done
note "2 online zd50_fest300 beginnt (12 Seeds, 12 Prozesse, frei $(frei) GB)"
$PY -u $V/f_zwoelf_seeds.py --arms zd50_fest300 --seeds 0-11 --workers 12 > $OUT/online.log 2>&1
note "2 online beendet (Code $?, $(grep -c COMPLETE $OUT/online.log) Läufe)"

$PY -u $V/f_zwoelf_auswerten.py > $OUT/auswertung.log 2>&1 || note "FEHLER: f_zwoelf_auswerten.py"
$PY -u $V/abweichungen_regel.py > $OUT/abweichungen.log 2>&1 || note "FEHLER: abweichungen_regel.py"
$PY -u $R/online_sammeln.py > $OUT/online_sammeln.log 2>&1 && $PY -u $R/register_erstellen.py > $OUT/register.log 2>&1 || note "FEHLER: Register"
note "$(grep -E '^ *zd50_fest300 ' $V/f_zwoelf_auswertung.md | head -1)"
note "$(grep -E 'schneller als zd50_fest300|zd50_fest300 schneller' $V/f_zwoelf_auswertung.md | tr -s ' ' | tr '\n' ';')"
note "Alles fertig"
