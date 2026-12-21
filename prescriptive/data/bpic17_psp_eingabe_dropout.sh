#!/bin/bash
# Pilot Eingabe-Dropout (2026-11-25): ZZ-TF1 warm weitertrainiert, Teacher Forcing 1 bleibt, dazu
#   --input-dropout <Anteil>   in diesem Anteil der Teacher-Forcing-Schritte (je Fall und Schritt gelost, nie Schritt 0) bekommt
#                              der Decoder statt des echten vorigen Events einen lernbaren Masken-Vektor; Ziel bleibt das echte
#                              nächste Event → Anreiz, Zustand und Option aus Prefix / Gedächtnis zu tragen, ohne das versetzte
#                              Ziel des freien Laufs
# Sonst alles wie data/bpic17_psp_real_zaehler_zeit_tf1.sh (ZZ-TF1), alle Fälle, 4 Epochen, LR 1e-4, GPU.
# Aufruf: bpic17_psp_eingabe_dropout.sh <Anteil> <Kürzel> [<wartet auf Log>]
#   z. B. 0.25 25 (sofort) und 0.5 50 <Log des ersten Laufs> (startet erst, wenn der erste Lauf geladen hat und danach
#   ≥ 24 GB Arbeitsspeicher frei sind, zweimal im Abstand von 5 min gemessen; psp_rw online belegt am 25.11. abends ~27 GB)
# Begleiter (Checkpoint je Epoche, Prüfreihe nach Epoche 1, 2, 3 und am fertigen Modell, Suffixgüte + Gültigkeit):
# scripts/results_100k/eingabe_dropout_20261125/begleiter.py <Kürzel> (tmux psp_ed<Kürzel>_begleiter)
RATE=${1:?Anteil fehlt}
CODE=${2:?Kürzel fehlt}
WARTE_AUF=${3:-}
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
TAG=real_alle_s60_normal_zaehler_zeit_tf1_ed$CODE
LOG=$P/data/PSP_$TAG.log
MODEL=$P/models/psp_model_durchlaufzeit_$TAG.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl
FILTER='FutureWarning|applied = df|cuda|CUDA|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml
export FILTER
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
cd $ROOT/process-simulation-engine || exit 1
if [ -n "$WARTE_AUF" ]; then
    echo "######## Warte auf geladenen ersten Lauf ($WARTE_AUF) und ≥ 24 GB frei ($(date +%H:%M:%S))" | tee -a "$LOG"
    until grep -q "Epoch \[1/" "$WARTE_AUF" 2>/dev/null; do
        grep -q "Abbruch im Training" "$WARTE_AUF" 2>/dev/null && break
        sleep 60
    done
    while true; do
        if [ "$(frei)" -ge 24 ]; then sleep 300; [ "$(frei)" -ge 24 ] && break; fi
        sleep 120
    done
fi
echo "######## Training, input_dropout $RATE, 4 Epochen ($(date +%H:%M:%S), frei $(frei) GB)" | tee -a "$LOG"
[ -e "$MODEL" ] || .venv/bin/python -u ../prescriptive/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs 4 --learning-rate 1e-4 \
    --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps \
    --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
    --init-from "$QUELLE" --input-dropout $RATE 2>&1 | filtere | tee -a "$LOG"
[ -e "$MODEL" ] || { echo "######## Abbruch im Training ($(date +%H:%M:%S))" | tee -a "$LOG"; exit 1; }
echo "######## Training fertig ($(date +%H:%M:%S))" | tee -a "$LOG"
