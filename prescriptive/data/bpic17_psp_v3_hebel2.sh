#!/bin/bash
# Hebel 2 (2026-12-01, Nutzer: „ja, fang mit der Vorbereitung an“; Start braucht OK): wie Hebel 1 (bpic17_psp_v3_si2.sh: warm aus v3zsi,
# static_map, Statik-Abbildung LR 1e-2, Interaktion LR 1e-2, 10 Epochen, Wahlpunkt-Proben des 4-fachen v3-Logs), EINZIGER Unterschied:
# --step-weights results_100k/hebel2_20261201/gewichte_C50.csv – Event-Verlust je Decoder-Schritt nach Kontext gewichtet (Schema C50:
# 0,5 + 0,5 · Σ I(nächstes Event; Fallmerkmal | Wahlpunkt, Option, voriges Event); K1-Kontext Gewicht 10,4, Anteil am Verlust 0,08 → 0,9 %).
# Vergleich v3zsg gegen v3zsi2 trennt also genau die Wirkung der Gewichte.
# Je Epoche: last.pt nach v3/sg_epochen/epK, tf_sonde.py darauf (tf_sonde_sg_epK), Verlauf tf_sonde_sg_verlauf.md. Danach: Prüfung des
# Warmstarts, keyed-Kopie (nur Statik-Abbildung + Interaktion geändert), Probe sonde_v3 (v3zsg gegen v3zsi2), Teacher-Forcing-Probe nachlegen
# (K3 / K4, v3zsg gegen v3zsi2). Kein Online-Lauf (braucht OK). Wartet, bis die Basis auf dem doppelten Log fertig ist
# (basis_x2_20261201/fortschritt.fertig) und ≥ 30 GB frei sind. Protokoll scripts/results_100k/zwei_decoder_20261126/v3/fortschritt_sg.log.
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
Z=$P/scripts/results_100k/zwei_decoder_20261126
OUT=$Z/v3
SN=$OUT/sg_epochen
L4=$P/scripts/results_100k/sim_basis_20261123/log_x4_basisvokabular.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsi.pkl
VOKABULAR=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms.pkl
VERGLEICH=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsi2_crn.pkl
GEWICHTE=$P/scripts/results_100k/hebel2_20261201/gewichte_C50.csv
BASIS_FERTIG=$P/scripts/results_100k/basis_x2_20261201/fortschritt.fertig
T=simv3_zaehler_zeit_tf1_v3zsg
M=$P/models/psp_model_durchlaufzeit_$T.pkl
CRN=$P/models/psp_model_durchlaufzeit_${T}_crn.pkl
CK=$P/models/psp_training_$T
ENDE=$OUT/sg_training_ende
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
mkdir -p $OUT $SN
rm -f $ENDE
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt_sg.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }

schnappschuesse() {  # last.pt nach jeder Epoche sichern (wird von der nächsten überschrieben); Nummer = Zahl der „saving model“ im Log
    local letzte=0 alt="" neu neu2 e
    while [ ! -e $ENDE ]; do
        if [ -e $CK/last.pt ]; then
            neu=$(stat -c %Y $CK/last.pt)
            if [ "$neu" != "$alt" ]; then
                sleep 20
                neu2=$(stat -c %Y $CK/last.pt)
                if [ "$neu2" = "$neu" ]; then
                    alt=$neu
                    e=$(grep -c '^saving model' $P/data/PSP_$T.log)
                    if [ "$e" -gt "$letzte" ]; then
                        mkdir -p $SN/ep$e
                        cp $CK/last.pt $SN/ep$e/last.pt && ln -sf $CK/model.pkl $SN/ep$e/model.pkl
                        letzte=$e; note "Epoche $e gesichert"
                    fi
                fi
            fi
        fi
        sleep 15
    done
}

proben() {  # Teacher-Forcing-Probe je gesicherter Epoche, der Reihe nach (Marke „geprobt“ im Ordner)
    local d k naechste
    while true; do
        naechste=""
        for d in $(ls -d $SN/ep* 2>/dev/null | sort -V); do
            [ -e $d/geprobt ] || { naechste=$d; break; }
        done
        if [ -n "$naechste" ]; then
            k=${naechste##*/ep}
            TF_SONDE_MODELLE="sg_ep$k=$naechste" TF_SONDE_NAME=tf_sonde_sg_ep$k CUDA_VISIBLE_DEVICES="" $PY -u $Z/tf_sonde.py 8 > $SN/tf_sonde_ep$k.log 2>&1 \
                && note "TF-Probe Epoche $k fertig" || note "FEHLER TF-Probe Epoche $k (siehe $SN/tf_sonde_ep$k.log)"
            touch $naechste/geprobt
            $PY $Z/tf_sonde_verlauf.py 'tf_sonde_sg_ep*.csv' $Z/tf_sonde_sg_verlauf.md > /dev/null 2>&1
        elif [ -e $ENDE ]; then
            break
        else
            sleep 30
        fi
    done
}

cd $ROOT/process-simulation-engine || exit 1
while [ ! -f $BASIS_FERTIG ] || [ "$(frei)" -lt 30 ]; do sleep 120; done
if [ ! -e $M ]; then
    schnappschuesse &
    S_PID=$!
    proben &
    P_PID=$!
    note "Training $T beginnt (10 Epochen, warm aus v3zsi, LR Interaktion 1e-2, Schrittgewichte C50, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T --cases 0 --epochs 10 --learning-rate 1e-2 --point-weight 3 --catalog-points --suffix-size 60 \
        --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
        --only-points --only-points-validation --load-chunks 16 --log-pickle $L4 --vocab-from $VOKABULAR --init-from $QUELLE \
        --two-decoders static_map --static-in-decoder --static-learning-rate 1e-2 --static-interaction 64 --step-weights $GEWICHTE 2>&1 | filtere >> $P/data/PSP_$T.log
    sleep 60  # letzte Epoche noch sichern
    touch $ENDE
    wait $S_PID
    wait $P_PID
    [ -e $M ] || { note "FEHLER Training (siehe data/PSP_$T.log)"; exit 1; }
    note "Training fertig: $(grep 'Validierung je Aufgabe' $P/data/PSP_$T.log | sed 's/PSP zwei Decoder Validierung je Aufgabe: //' | tr '\n' ';' | cut -c1-900)"
    VOR=$(grep -m1 'Validierung je Aufgabe' $P/data/PSP_$T.log | sed -E 's/.*concept:name ([0-9.]+).*/\1/')
    awk -v v="$VOR" 'BEGIN { exit !(v > 9.37 && v < 9.47) }' && note "Warmstart geprüft: Validierung concept vor Epoche 1 $VOR (v3zsi nach Epoche 2: 9.4238)" \
        || note "WARNUNG Warmstart: Validierung concept vor Epoche 1 $VOR statt ≈ 9.42 (v3zsi)"
fi
CUDA_VISIBLE_DEVICES="" $PY - $M $CRN $QUELLE <<'PYEOF'
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
import torch
from prescriptive.estimators.psp_model import PSPModel
m, q = PSPModel.load(sys.argv[1]), PSPModel.load(sys.argv[3])
a, b = q.net.state_dict(), m.net.state_dict()
anders = [k for k in a if not torch.equal(a[k], b[k])]
neu = sorted(set(b) - set(a))
erlaubt = {"decoder.input_proj.static_projection.weight", "decoder.input_proj.interaction_embedding.weight",
           "decoder.input_proj.interaction_hidden.bias", "decoder.input_proj.interaction_hidden.weight", "decoder.input_proj.interaction_out.weight"}
assert set(anders) <= erlaubt and "decoder.input_proj.interaction_out.weight" in anders, anders
assert not neu, neu
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
print("Kopie mit keyed_noise:", sys.argv[2], "| geändert gegenüber v3zsi:", anders,
      "| mittlerer Betrag interaction_out:", float(b["decoder.input_proj.interaction_out.weight"].abs().mean()),
      "(v3zsi", float(a["decoder.input_proj.interaction_out.weight"].abs().mean()), ")")
PYEOF
[ -e $CRN ] || { note "FEHLER keyed-Kopie / Prüfung"; exit 1; }
note "Probe sonde_v3 (v3zsg gegen v3zsi2) beginnt"
SONDE_MODELLE="v3zsg=$CRN,v3zsi2=$VERGLEICH" SONDE_NAME=sonde_v3_zsg CUDA_VISIBLE_DEVICES="" $PY -u $Z/sonde_v3.py 40 30 6 > $Z/sonde_v3_zsg.log 2>&1 \
    && note "Probe fertig: $Z/sonde_v3_zsg.md" || note "FEHLER Probe (siehe sonde_v3_zsg.log)"
note "Teacher-Forcing-Probe nachlegen (K3 / K4) beginnt"
TF_SONDE_MODELLE="v3zsg=$CRN,v3zsi2=$VERGLEICH" TF_SONDE_NAME=tf_sonde_nachlegen_sg CUDA_VISIBLE_DEVICES="" $PY -u $Z/tf_sonde_nachlegen.py 8 \
    > $Z/tf_sonde_nachlegen_sg.log 2>&1 && note "Probe nachlegen fertig: $Z/tf_sonde_nachlegen_sg.md" || note "FEHLER Probe nachlegen (siehe tf_sonde_nachlegen_sg.log)"
note "Alles fertig"
