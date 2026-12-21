#!/bin/bash
# Wartet auf das Ende von bpic17_psp_kalender_zeit.sh und wertet die drei Stände aus (2026-12-14). Aufruf (tmux kalender_auswertung)
P=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription/prescriptive
F=$P/scripts/results_100k/kalender_zeit_20261214/fortschritt.log
until grep -q "Archiv abgeschlossen\|ABBRUCH" $F; do sleep 30; done
grep -q "Training ABBRUCH" $F && exit 1
cd $P/policies/multi-instance
../../../process-simulation-engine/.venv/bin/python -u -W ignore check_calendar_psp.py --out results/kalender > results/kalender/lauf.log 2>&1
echo "$(date '+%Y-%m-%d %H:%M') Auswertung Ende (Code $?)" >> $F
