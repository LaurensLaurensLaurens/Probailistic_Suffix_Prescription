#!/bin/bash
# Optionen je Wahlpunkt ausbalancieren (2026-12-02, Nutzer: „ja, mach das Ausbalancieren nach den Online-Läufen“).
# Start nach der v3zsgk-Kette (zeitklassen_20261201/fortschritt_zsgk.fertig oder tmux psp_v3zsgk weg) und ≥ 30 GB frei.
# Warm aus v3zsgk (Event-Seite v3zsg, Zeit-Decoder v3zk; Startdatei hebel3_20261202/quelle_v3zsgk_skalierer_v3zsg.pkl mit den kodierten
# Klassengrenzen für den Skalierer des 4-fachen Logs, siehe quelle_umskalieren.py), Daten wie v3zsg (Wahlpunkt-Proben des 4-fachen v3-Logs,
# Vokabular v3zdms), aber --two-decoders frozen: die LSTM des Event-Decoders lernt mit (K4 hängt an der Falldauer, die nur über ihre Eingaben
# kommt), Zeit-Decoder lernt mit Zeitklassen + β 1 weiter. 4 Epochen, LR 1e-4, Statik-Abbildung 1e-2, Interaktion 64, kein Eingabe-Dropout.
#   v3zsgb  Schrittgewichte C50 × b (Optionen je Punkt ausbalanciert, hebel3_20261202/gewichte_C50_ausgeglichen.csv)
#   v3zsgc  Kontrolle: nur C50 (hebel2_20261201/gewichte_C50.csv) – trennt Ausgleich von Moduswechsel
# Je Modell: Prüfung des Skalierers (muss v3zsg gleichen), keyed-Kopie; nach v3zsgb: TF-Proben K1/K2 + K3/K4 (v3zsgk, v3zsgb), Prüfstand v3zsgb,
# Suffixgüte v3zsgk/v3zsgb; nach v3zsgc dasselbe mit allen drei. Kein Online-Lauf (braucht OK).
# Protokoll scripts/results_100k/hebel3_20261202/fortschritt.log, Merker fortschritt.fertig (ok | abbruch). Aufruf (tmux): bash <dieses Skript>
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
R=$P/scripts/results_100k
Z=$R/zwei_decoder_20261126
OUT=$R/hebel3_20261202
VORHER=$R/zeitklassen_20261201/fortschritt_zsgk.fertig
L4=$R/sim_basis_20261123/log_x4_basisvokabular.pkl
VOKABULAR=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms.pkl
QUELLE=$OUT/quelle_v3zsgk_skalierer_v3zsg.pkl
SG=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsg.pkl
SGK=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsgk_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
rm -f $OUT/fortschritt.fertig
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
ende() { echo "$1" > $OUT/fortschritt.fertig; note "Ende: $1"; exit 0; }
modell() { echo $P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_$1.pkl; }
crn() { echo $P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_$1_crn.pkl; }
cd $ROOT/process-simulation-engine || exit 1
[ -e $QUELLE ] && [ -e $SGK ] || { note "FEHLER Startdatei fehlt"; ende abbruch; }

auswerten() {  # $1 = Liste Name=Pfad der Proben/Suffixgüte, $2 = neues Modell (Prüfstand), $3 = Kennung
    note "TF-Proben K1/K2 und K3/K4 ($3)"
    TF_SONDE_MODELLE="$1" TF_SONDE_NAME=tf_sonde_ausgleich_$3 CUDA_VISIBLE_DEVICES="" $PY -u $Z/tf_sonde.py 8 > $OUT/tf_sonde_$3.log 2>&1 \
        || note "FEHLER K1/K2 (siehe tf_sonde_$3.log)"
    TF_SONDE_MODELLE="$1" TF_SONDE_NAME=tf_sonde_nachlegen_ausgleich_$3 CUDA_VISIBLE_DEVICES="" $PY -u $Z/tf_sonde_nachlegen.py 8 \
        > $OUT/tf_sonde_nachlegen_$3.log 2>&1 || note "FEHLER K3/K4 (siehe tf_sonde_nachlegen_$3.log)"
    note "Proben fertig: $Z/tf_sonde_ausgleich_$3.md, $Z/tf_sonde_nachlegen_ausgleich_$3.md"
    S=$R/pruefstand_v3_20261130/pruefstand_v3.py
    while [ "$(frei)" -lt 24 ]; do sleep 120; done
    note "Prüfstand v3: Modell $2"
    $PY -u $S modell --name $2 --model $(crn $2) --states 300 --draws 50 --workers 14 2>&1 | grep -E "MODELL|Traceback|Error" >> $OUT/fortschritt.log \
        || note "FEHLER Prüfstand $2 (weiter)"
    NAMEN=v3zdms,v3zsw0,v3zsi2,v3zsg,sw0sv,v3ztl,v3zd,v3ze0,v3ze75,v3zsgk,v3zsgb
    [ -e $R/pruefstand_v3_20261130/modelle/v3zsgc.pkl ] && NAMEN=$NAMEN,v3zsgc
    $PY -u $S auswerten --names $NAMEN > $OUT/pruefstand_auswerten_$3.log 2>&1 \
        && cp $R/pruefstand_v3_20261130/pruefstand_v3.md $OUT/pruefstand_v3_$3.md \
        && cp $R/pruefstand_v3_20261130/pruefstand_v3_merkmale.csv $OUT/pruefstand_v3_merkmale_$3.csv || note "FEHLER Prüfstand Auswertung (weiter)"
    $PY - $OUT/pruefstand_v3_merkmale_$3.csv <<'PYEOF' >> $OUT/fortschritt.log 2>&1
import sys
import pandas as pd
d = pd.read_csv(sys.argv[1])
r = d[d.merkmal == "rest"].assign(fehler=lambda x: (x.modell_wirkung - x.wahr_wirkung).abs())
ziel = r[r.gruppe.str.startswith(("nach V. / ziel_in", "leads / betrag_unter=11000"))]
for m in ("v3zsg", "v3zsgk", "v3zsgc", "v3zsgb", "sw0sv"):
    a = r[r.modell == m]
    if len(a):
        print(f"Prüfstand {m}: Restzeit-Wirkung |Fehler| alle Zellen {a.fehler.mean():.2f} d, Ziel-Zellen {ziel[ziel.modell == m].fehler.mean():.2f} d, "
              f"Korrelation {a.modell_wirkung.corr(a.wahr_wirkung):.2f}, Vorzeichen {int(((a.modell_wirkung > 0) == (a.wahr_wirkung > 0)).sum())}/{len(a)}, "
              f"mittlere |Wirkung| {a.modell_wirkung.abs().mean():.2f} (wahr {a.wahr_wirkung.abs().mean():.2f})")
nl = r[r.gruppe.str.startswith("nachlegen")].pivot_table(index="gruppe", columns="modell", values="modell_wirkung")
nl["wahr"] = r[r.gruppe.str.startswith("nachlegen")].groupby("gruppe").wahr_wirkung.first()
print(nl[[c for c in ("v3zsgk", "v3zsgc", "v3zsgb", "wahr") if c in nl]].round(2).to_string())
PYEOF
    note "Suffixgüte ($3)"
    while [ "$(frei)" -lt 30 ]; do sleep 120; done
    SUFFIX_V3_MODELLE="$1" SUFFIX_V3_OUT=ausgleich_$3 $PY -u $R/suffixguete_v3_20261130/suffixguete_v3.py 250 50 8 > $OUT/suffixguete_$3.log 2>&1 \
        || note "FEHLER Suffixgüte (siehe suffixguete_$3.log)"
    note "Suffixgüte fertig: suffixguete_v3_20261130/ausgleich_$3/"
}

note "Warte auf das Ende der v3zsgk-Kette (tmux psp_v3zsgk) und ≥ 30 GB frei"
while [ ! -e $VORHER ] && tmux has-session -t =psp_v3zsgk 2>/dev/null; do sleep 120; done
for LAUF in "v3zsgb:$OUT/gewichte_C50_ausgeglichen.csv" "v3zsgc:$R/hebel2_20261201/gewichte_C50.csv"; do
    NAME=${LAUF%%:*}; TAB=${LAUF#*:}
    T=simv3_zaehler_zeit_tf1_$NAME
    M=$(modell $NAME)
    while [ "$(frei)" -lt 30 ]; do sleep 120; done
    if [ ! -e $M ]; then
        note "Training $NAME beginnt (warm v3zsgk, frozen, Gewichte $(basename $TAB), 4 Epochen, frei $(frei) GB)"
        $PY -u $P/scripts/train_psp_real.py --tag $T --cases 0 --epochs 4 --learning-rate 1e-4 --point-weight 3 --catalog-points --suffix-size 60 \
            --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
            --only-points --only-points-validation --load-chunks 16 --log-pickle $L4 --vocab-from $VOKABULAR --init-from $QUELLE \
            --two-decoders frozen --static-in-decoder --static-learning-rate 1e-2 --static-interaction 64 --step-weights $TAB \
            --beta-nll 1.0 --gap-class-head 2>&1 | filtere >> $P/data/PSP_$T.log
        [ -e $M ] || { note "FEHLER Training $NAME (siehe data/PSP_$T.log)"; ende abbruch; }
        note "Training $NAME fertig: $(grep 'Zeitklassen (Training' $P/data/PSP_$T.log | tail -1 | cut -c1-150)"
    fi
    CUDA_VISIBLE_DEVICES="" $PY - $M $(crn $NAME) $SG <<'PYEOF' >> $OUT/fortschritt.log 2>&1
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import PSPModel
m, sg = PSPModel.load(sys.argv[1]), PSPModel.load(sys.argv[3])
a, b = m.encoder_decoder.continuous_encoders["event_elapsed_time"], sg.encoder_decoder.continuous_encoders["event_elapsed_time"]
gleich = abs(a.mean_[0] - b.mean_[0]) < 1e-6 and abs(a.scale_[0] - b.scale_[0]) < 1e-6
print(f"Skalierer Abstand wie v3zsg: {gleich} (mean {a.mean_[0]:.1f}/{b.mean_[0]:.1f}, scale {a.scale_[0]:.1f}/{b.scale_[0]:.1f})")
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
print("Kopie mit keyed_noise:", sys.argv[2])
PYEOF
    [ -e $(crn $NAME) ] || { note "FEHLER keyed-Kopie $NAME"; ende abbruch; }
    if [ $NAME = v3zsgb ]; then
        auswerten "v3zsgk=$SGK,v3zsgb=$(crn v3zsgb)" v3zsgb b
    else
        auswerten "v3zsgk=$SGK,v3zsgc=$(crn v3zsgc),v3zsgb=$(crn v3zsgb)" v3zsgc bc
    fi
done
ende ok
