#!/bin/bash
# v3-Kontrolle Eingabe-Dropout (2026-12-01, Nutzer: „ja, mach danach die v3-Kontrolle ohne Dropout und mit 0,75“).
# Genau Stufe 1 von bpic17_psp_v3_zwei_decoder.sh (v3zd: warm aus simv3, --two-decoders frozen, Statik im Event-Decoder mit LR 1e-2,
# 4 Epochen, LR 1e-4, TF 1, ohne β, ohne Zeitklassen), einziger Unterschied der Anteil des Eingabe-Dropouts im Event-Decoder:
#   v3ze0  = 0 (kein Eingabe-Dropout)   v3zd = 0,5 (vorhanden)   v3ze75 = 0,75
# Wartet, bis die v3zk-Kette fertig ist (zeitklassen_20261201/fortschritt.fertig oder tmux psp_v3zk weg) und ≥ 36 GB frei sind; die beiden
# Trainings nacheinander (Speicher). Danach: keyed-Kopien; Teacher-Forcing-Proben K1/K2 (zwei_decoder_20261126/tf_sonde.py → tf_sonde_ed.md)
# und K3/K4 (tf_sonde_nachlegen.py → tf_sonde_nachlegen_ed.md) für v3ze0 / v3zd / v3ze75; Prüfstand v3 (Restzeit-Wirkung je Option ×
# Teilgruppe, frei gezogen) für v3zd, v3ze0, v3ze75; Suffixgüte v3 (DLS, Länge, Gültigkeit, Restzeit) für alle drei.
# Protokoll scripts/results_100k/eingabe_dropout_v3_20261201/fortschritt.log, Merker fortschritt.fertig (ok | abbruch).
# Aufruf (tmux): bash <dieses Skript>
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
R=$P/scripts/results_100k
K=$R/kuenstliche_effekte_20261120
Z=$R/zwei_decoder_20261126
OUT=$R/eingabe_dropout_v3_20261201
VORHER=$R/zeitklassen_20261201/fortschritt.fertig
LOG1=$K/log_effekte_v3/log_raw.pkl
BASIS=$P/models/psp_model_durchlaufzeit_simv3_s60_zaehler_zeit_tf1.pkl
ZD_CRN=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zd_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
mkdir -p $OUT
rm -f $OUT/fortschritt.fertig
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
ende() { echo "$1" > $OUT/fortschritt.fertig; note "Ende: $1"; exit 0; }
modell() { echo $P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_$1.pkl; }
crn() { echo $P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_$1_crn.pkl; }
COMMON="--cases 0 --learning-rate 1e-4 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps
        --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --log-pickle $LOG1"
cd $ROOT/process-simulation-engine || exit 1
[ -e $ZD_CRN ] || { note "FEHLER v3zd-Kopie fehlt: $ZD_CRN"; ende abbruch; }

note "Warte auf das Ende der v3zk-Kette (tmux psp_v3zk) und ≥ 36 GB frei"
while [ ! -e $VORHER ] && tmux has-session -t =psp_v3zk 2>/dev/null; do sleep 120; done
for LAUF in "v3ze0:" "v3ze75:--input-dropout 0.75"; do
    NAME=${LAUF%%:*}; DROPOUT=${LAUF#*:}
    T=simv3_zaehler_zeit_tf1_$NAME
    M=$(modell $NAME)
    while [ "$(frei)" -lt 36 ]; do sleep 120; done
    if [ ! -e $M ]; then
        note "Training $NAME beginnt (v3zd-Rezept, Eingabe-Dropout ${DROPOUT:-aus}, 4 Epochen, frei $(frei) GB)"
        $PY -u $P/scripts/train_psp_real.py --tag $T $COMMON --epochs 4 --init-from $BASIS --two-decoders frozen $DROPOUT \
            --static-in-decoder --static-learning-rate 1e-2 2>&1 | filtere >> $P/data/PSP_$T.log
        [ -e $M ] || { note "FEHLER Training $NAME (siehe data/PSP_$T.log)"; ende abbruch; }
        note "Training $NAME fertig: $(grep 'Validierung je Aufgabe' $P/data/PSP_$T.log | tail -1 | cut -c1-160)"
    fi
    if [ ! -e $(crn $NAME) ]; then  # Kopie mit keyed_noise (wie die übrigen v3-Netze in Prüfstand und Suffixgüte)
        CUDA_VISIBLE_DEVICES="" $PY - $M $(crn $NAME) <<'PYEOF'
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
print("Kopie mit keyed_noise:", sys.argv[2])
PYEOF
        [ -e $(crn $NAME) ] || { note "FEHLER keyed-Kopie $NAME"; ende abbruch; }
    fi
done

MODELLE="v3ze0=$(crn v3ze0),v3zd=$ZD_CRN,v3ze75=$(crn v3ze75)"
note "Teacher-Forcing-Probe K1/K2 (konzept) für v3ze0, v3zd, v3ze75"
TF_SONDE_MODELLE="$MODELLE" TF_SONDE_NAME=tf_sonde_ed CUDA_VISIBLE_DEVICES="" $PY -u $Z/tf_sonde.py 8 > $OUT/tf_sonde_ed.log 2>&1 \
    && note "K1/K2 fertig: $Z/tf_sonde_ed.md" || note "FEHLER K1/K2 (siehe tf_sonde_ed.log)"
note "Teacher-Forcing-Probe K3/K4 (nachlegen) für v3ze0, v3zd, v3ze75"
TF_SONDE_MODELLE="$MODELLE" TF_SONDE_NAME=tf_sonde_nachlegen_ed CUDA_VISIBLE_DEVICES="" $PY -u $Z/tf_sonde_nachlegen.py 8 > $OUT/tf_sonde_nachlegen_ed.log 2>&1 \
    && note "K3/K4 fertig: $Z/tf_sonde_nachlegen_ed.md" || note "FEHLER K3/K4 (siehe tf_sonde_nachlegen_ed.log)"

S=$R/pruefstand_v3_20261130/pruefstand_v3.py
for NAME in v3zd v3ze0 v3ze75; do
    F=$(crn $NAME)
    while [ "$(frei)" -lt 24 ]; do sleep 120; done
    note "Prüfstand v3: Modell $NAME"
    $PY -u $S modell --name $NAME --model $F --states 300 --draws 50 --workers 14 2>&1 | grep -E "MODELL|Traceback|Error" >> $OUT/fortschritt.log \
        || note "FEHLER Prüfstand Modell $NAME (weiter)"
done
NAMEN=v3zdms,v3zsw0,v3zsi2,v3zsg,sw0sv,v3ztl,v3zd,v3ze0,v3ze75
$PY -u $S auswerten --names $NAMEN > $OUT/pruefstand_auswerten.log 2>&1 \
    && cp $R/pruefstand_v3_20261130/pruefstand_v3.md $OUT/pruefstand_v3_mit_ed.md \
    && cp $R/pruefstand_v3_20261130/pruefstand_v3_merkmale.csv $OUT/pruefstand_v3_merkmale_mit_ed.csv || note "FEHLER Prüfstand Auswertung (weiter)"
$PY - $OUT/pruefstand_v3_merkmale_mit_ed.csv <<'PYEOF' >> $OUT/fortschritt.log 2>&1
import sys
import pandas as pd
d = pd.read_csv(sys.argv[1])
r = d[d.merkmal == "rest"].assign(fehler=lambda x: (x.modell_wirkung - x.wahr_wirkung).abs())
ziel = r[r.gruppe.str.startswith(("nach V. / ziel_in", "leads / betrag_unter=11000"))]
for m in ("v3ze0", "v3zd", "v3ze75", "v3zdms", "v3zsg", "sw0sv"):
    a = r[r.modell == m]
    if len(a):
        print(f"Prüfstand {m}: Restzeit-Wirkung |Fehler| alle Zellen {a.fehler.mean():.2f} d, Ziel-Zellen {ziel[ziel.modell == m].fehler.mean():.2f} d, "
              f"Korrelation {a.modell_wirkung.corr(a.wahr_wirkung):.2f}, Vorzeichen {int(((a.modell_wirkung > 0) == (a.wahr_wirkung > 0)).sum())}/{len(a)}, "
              f"mittlere |Wirkung| {a.modell_wirkung.abs().mean():.2f} (wahr {a.wahr_wirkung.abs().mean():.2f})")
PYEOF

note "Suffixgüte v3 für v3ze0, v3zd, v3ze75, frei $(frei) GB"
while [ "$(frei)" -lt 30 ]; do sleep 120; done
SUFFIX_V3_MODELLE="$MODELLE" SUFFIX_V3_OUT=eingabe_dropout $PY -u $R/suffixguete_v3_20261130/suffixguete_v3.py 250 50 8 \
    > $OUT/suffixguete.log 2>&1 || note "FEHLER Suffixgüte (siehe suffixguete.log)"
note "Suffixgüte fertig: Ergebnisse in suffixguete_v3_20261130/eingabe_dropout/"
ende ok
