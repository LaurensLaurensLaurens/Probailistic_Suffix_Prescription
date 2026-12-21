#!/bin/bash
# Pilot zwei Decoder (2026-11-26, Nutzer: „okay“ zum Vorschlag vom 26.11. 08:20): ZZ-TF1 warm, dazu ein eigener Zeit-Decoder
# (Kopie des Decoders, nur über den Zeitverlust trainiert), Encoder eingefroren (--two-decoders frozen), Eingabe-Dropout 0,5 nur im
# Event-Decoder (--input-dropout 0.5), Zeit-Decoder ohne Dropout (--time-input-dropout 0). Sonst wie ED50
# (data/bpic17_psp_eingabe_dropout.sh): Teacher Forcing 1, alle Fälle, 4 Epochen, LR 1e-4, GPU.
# Ziel: Gedächtnis / Nachlegen-Effekt wie ED50, gezogene Restzeiten nahe ZZ-TF1 (ED50 final −1,9 Tage).
# Aufruf: bpic17_psp_zwei_decoder.sh <Kürzel> <weitere Optionen>, z. B. zd50 --two-decoders frozen --input-dropout 0.5
# Begleiter: scripts/results_100k/zwei_decoder_20261126/begleiter_zd.py <Kürzel> (tmux psp_<Kürzel>_begleiter)
CODE=${1:?Kürzel fehlt}
shift
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
TAG=real_alle_s60_normal_zaehler_zeit_tf1_$CODE
LOG=$P/data/PSP_$TAG.log
MODEL=$P/models/psp_model_durchlaufzeit_$TAG.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
export FILTER
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
cd $ROOT/process-simulation-engine || exit 1
echo "######## Training zwei Decoder $CODE ($*), 4 Epochen ($(date +%H:%M:%S), frei $(frei) GB)" | tee -a "$LOG"
[ -e "$MODEL" ] || .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs 4 --learning-rate 1e-4 \
    --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
    --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
    --init-from "$QUELLE" "$@" 2>&1 | filtere | tee -a "$LOG"
[ -e "$MODEL" ] || { echo "######## Abbruch im Training ($(date +%H:%M:%S))" | tee -a "$LOG"; exit 1; }
echo "######## Training fertig ($(date +%H:%M:%S))" | tee -a "$LOG"
