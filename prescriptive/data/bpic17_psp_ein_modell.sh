#!/bin/bash
# Ein Modell für beide Ziele? (2026-11-25, Nutzer: „ja, setz das auf“). Im Simulator mit Effekten v3 (Aufbau F, 12 Seeds × 200 Fälle)
# entscheiden dieselben Netze einmal nach der Konformität (konformanz_sw0, schon gelaufen) und einmal nach der Durchlaufzeit:
#   dlz_sw0     sw0-Netze, PSPPolicy (Restzeit aus den gezogenen Suffixen), 300 Ziehungen
#   dlz_ol300   k3x4ol-Netze vor sw0 (Kontrolle: schadet sw0 der Durchlaufzeit?)
#   dlz_tlsvk   bestes Durchlaufzeit-PSP aus dem BPIC17-Simulator (echter Log, kennt die Effekte v3 nicht)
#   orakel_dlz  Wahl je Teilgruppe nach der DLZ-Wahrheit (wahrheit_f_regel.csv; ein_modell_20261125/dlz_wahrheit.md)
# Arme in kuenstliche_effekte_20261120/online_konformanz.py (Ausgabe online_konformanz/<arm>_seed<s>/, Tabelle online_konformanz.md),
# danach Wahlen je Teilgruppe (ein_modell_20261125/wahlen.py). Wartet, bis kein anderer Online-Lauf läuft und genug Speicher frei ist;
# Prozesse nach freiem Speicher (2,5 GB je Prozess, 6–12).
# Log: results_100k/ein_modell_20261125/fortschritt.log. Aufruf (tmux): bash bpic17_psp_ein_modell.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
K=$P/scripts/results_100k/kuenstliche_effekte_20261120
E=$P/scripts/results_100k/ein_modell_20261125
ARME=dlz_sw0,dlz_ol300,dlz_tlsvk,orakel_dlz
cd $ROOT/process-simulation-engine
echo 1000 > /proc/self/oom_score_adj 2>/dev/null
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" >> $E/fortschritt.log; }
frei() { free -g | awk '/Mem:/ {print $7}'; }
online_laeuft() { pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null; }

note "Pipeline beginnt (frei $(frei) GB)"
while online_laeuft || [ "$(frei)" -lt 20 ]; do sleep 120; done
PROZESSE=$(( ($(frei) - 5) * 2 / 5 )); [ $PROZESSE -gt 12 ] && PROZESSE=12; [ $PROZESSE -lt 6 ] && PROZESSE=6
note "Online beginnt: $ARME, 12 Seeds, $PROZESSE Prozesse (frei $(frei) GB)"
.venv/bin/python -u $K/online_konformanz.py $ARME 0-11 $PROZESSE > $E/online.log 2>&1 \
    || { note "FEHLER: Online (siehe online.log)"; exit 1; }
for A in ${ARME//,/ }; do note "fertig: $(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
.venv/bin/python $E/wahlen.py dlz_sw0,dlz_ol300,dlz_tlsvk,orakel_dlz,konformanz_sw0,regel > $E/wahlen.log 2>&1 \
    && note "Wahlen je Teilgruppe fertig (wahlen.md)" || note "FEHLER: wahlen.py"
note "Alles fertig"
