#!/bin/bash
# Pilot Suffix-Verlust nur auf dem Zeit-Decoder (2026-11-26, Nutzer: „Probiere das schon mal“ – Suffix-Verlust nur auf dem Zeit-Decoder).
# Warm aus zd50 (zwei Decoder, Eingabe-Dropout 0,5 im Event-Decoder, 4 Epochen). --two-decoders time_only: Encoder und Event-Decoder
# eingefroren (Events, Lead-Gewinn und Gültigkeit von zd50 bleiben), nur der Zeit-Decoder lernt: attenuierter Zeitverlust (TF 1) +
# Suffix-Verlust (CRPS frei gezogener Restzeiten gegen die echte Restzeit, Standard SEQUENCE: Gewicht 1, 16 Ziehungen, 32 Prefixe je Batch,
# höchstens 100 Schritte), ohne Kalibrierung. Events beim Ziehen aus dem Event-Decoder ohne Gradient (zwei_decoder.two_decoder_sequence_draws).
# Ziel: Zeitwirkung nach einem Zusatzangebot (nachlegen: Nachfassen bis Validierung zd50 0,26 statt 1,92 d) und gezogene Restzeiten
# allgemein. Alle Fälle, 2 Epochen (≈ 1 h je Epoche auf der GPU nach dem Rauchtest), LR 1e-4.
# Aufruf: bpic17_psp_zwei_decoder_sv.sh <Kürzel> [Epochen] [weitere Optionen]; Begleiter zwei_decoder_20261126/begleiter_zd.py <Kürzel> <Epochen>
# 26.11. abends (Nutzer: „ja“): zdsvtd = wie zdsv plus --time-input-dropout 0.5 (Eingabe-Dropout im Zeit-Decoder, ohne Kalibrierung)
# 27.11. (Nutzer: „okay“): zdms = wie zdsvtd plus --milestone-loss (fairer CRPS der Tage bis zum ersten Auftreten jeder Aktivität)
CODE=${1:?Kürzel fehlt}
EPOCHEN=${2:-2}
shift; shift
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
TAG=real_alle_s60_normal_zaehler_zeit_tf1_$CODE
LOG=$P/data/PSP_$TAG.log
MODEL=$P/models/psp_model_durchlaufzeit_$TAG.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1_zd50.pkl
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
export FILTER
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
cd $ROOT/process-simulation-engine || exit 1
while [ "$(frei)" -lt 24 ]; do sleep 120; done
echo "######## Training Suffix-Verlust Zeit-Decoder $CODE, $EPOCHEN Epochen, weitere Optionen: $* ($(date +%H:%M:%S), frei $(frei) GB)" | tee -a "$LOG"
[ -e "$MODEL" ] || .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs $EPOCHEN --learning-rate 1e-4 \
    --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
    --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
    --init-from "$QUELLE" --two-decoders time_only --sequence-loss "$@" 2>&1 | filtere | tee -a "$LOG"
[ -e "$MODEL" ] || { echo "######## Abbruch im Training ($(date +%H:%M:%S))" | tee -a "$LOG"; exit 1; }
echo "######## Training fertig ($(date +%H:%M:%S))" | tee -a "$LOG"
