#!/bin/bash
# Kontrolle zum Eingabe-Dropout (2026-11-25, Nutzer: „ja“): ZZ-TF1 warm + 1 Epoche, genau wie ED25 / ED50, aber OHNE
# --input-dropout (Kürzel ED0). Trennt den Effekt des Eingabe-Dropouts von „eine Epoche mehr + neu gestarteter Optimierer /
# GradNorm“; Vergleich mit ED25 ep1 (pilot_ed25/pruefung_ep1.md).
# Startet erst, wenn ED25 fertig ist (oder abgebrochen) und danach ≥ 24 GB frei sind (zweimal im Abstand von 5 min); geändert
# 26.11. 00:05 (vorher: nach Epoche 1 von ED50 – hätte bei 24 GB frei neben ED25 + ED50 gestartet, Speicher zu knapp).
# Begleiter: scripts/results_100k/eingabe_dropout_20261125/kontrolle_begleiter.py (tmux psp_ed0_begleiter)
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
TAG=real_alle_s60_normal_zaehler_zeit_tf1_ed0
LOG=$P/data/PSP_$TAG.log
MODEL=$P/models/psp_model_durchlaufzeit_$TAG.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl
WARTE_AUF=$P/data/PSP_real_alle_s60_normal_zaehler_zeit_tf1_ed25.log
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
export FILTER
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
cd $ROOT/process-simulation-engine || exit 1
echo "######## Warte auf das Ende von ED25 und ≥ 24 GB frei ($(date +%H:%M:%S))" | tee -a "$LOG"
until grep -q -E "Training fertig|Abbruch im Training" "$WARTE_AUF" 2>/dev/null; do sleep 60; done
while true; do
    if [ "$(frei)" -ge 24 ]; then sleep 300; [ "$(frei)" -ge 24 ] && break; fi
    sleep 120
done
echo "######## Training Kontrolle ohne Eingabe-Dropout, 1 Epoche ($(date +%H:%M:%S), frei $(frei) GB)" | tee -a "$LOG"
[ -e "$MODEL" ] || .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs 1 --learning-rate 1e-4 \
    --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
    --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
    --init-from "$QUELLE" 2>&1 | filtere | tee -a "$LOG"
[ -e "$MODEL" ] || { echo "######## Abbruch im Training ($(date +%H:%M:%S))" | tee -a "$LOG"; exit 1; }
echo "######## Training fertig ($(date +%H:%M:%S))" | tee -a "$LOG"
