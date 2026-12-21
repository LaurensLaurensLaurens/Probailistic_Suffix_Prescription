#!/bin/bash
# Online-Test zdsvtd (2026-11-27, Nutzer: „okay“): wie zd50_fest300 – Aufbau F, 12 Seeds × 200 Fälle, 300 Ziehungen fest, keyed_noise
# (Kopie ..._zdsvtd_crn.pkl), first_only angebot_nachlegen, 12 Prozesse; danach Auswertung, Abweichungen, Register.
# Protokoll scripts/results_100k/zwei_decoder_20261126/online_zdsvtd/fortschritt.log. Aufruf (tmux): bash bpic17_psp_zdsvtd_online.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
V=$P/scripts/results_100k/modellvergleich_20261116
R=$P/scripts/results_100k/psp_register
OUT=$P/scripts/results_100k/zwei_decoder_20261126/online_zdsvtd
PY=$ROOT/process-simulation-engine/.venv/bin/python
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
cd $ROOT/process-simulation-engine || exit 1
while [ "$(frei)" -lt 36 ]; do sleep 120; done
note "online zdsvtd_fest300 beginnt (12 Seeds, 12 Prozesse, frei $(frei) GB)"
$PY -u $V/f_zwoelf_seeds.py --arms zdsvtd_fest300 --seeds 0-11 --workers 12 > $OUT/online.log 2>&1
note "online beendet (Code $?, $(grep -c COMPLETE $OUT/online.log) Läufe)"
$PY -u $V/f_zwoelf_auswerten.py > $OUT/auswertung.log 2>&1 || note "FEHLER: f_zwoelf_auswerten.py"
$PY -u $V/abweichungen_regel.py > $OUT/abweichungen.log 2>&1 || note "FEHLER: abweichungen_regel.py"
$PY -u $R/online_sammeln.py > $OUT/online_sammeln.log 2>&1 && $PY -u $R/register_erstellen.py > $OUT/register.log 2>&1 || note "FEHLER: Register"
note "$(grep -E '^ *zdsvtd_fest300 ' $V/f_zwoelf_auswertung.md | head -1)"
note "$(grep -E 'schneller als zdsvtd_fest300' $V/f_zwoelf_auswertung.md | tr -s ' ' | tr '\n' ';')"
note "Alles fertig"
