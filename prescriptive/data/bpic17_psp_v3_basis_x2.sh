#!/bin/bash
# Basis v3 auf dem doppelten Simulator-Log (2026-12-01, Nutzer: „über Nacht … das Basismodell auf dem vierfachen Eventlog trainieren“ →
# 4-fach passt mit allen Prefixen nicht in den Speicher → „dann mach halt doppelten“). Alles wie die Basis simv3_s60_zaehler_zeit_tf1
# (bpic17_psp_konformanz_sim_basis.sh: ZZ-TF1, point-weight 3, Katalog zuteilung_random), aber Log = Läufe K0–K15 des 4-fachen Logs
# (64k Fälle, log_x2_basisvokabular.pkl), Warmstart aus der 1-fach-Basis, 3 Epochen (≈ 2,6 h je Epoche), Laden in 16 Stücken mit allen
# Prefixen (neu: --load-share 1, results_100k/basis_x2_20261201/anschluss.py). Ablauf:
#   1. warten, bis Online v3ztl (Pipeline t_learner_v3) fertig ist und kein Prozess mehr psp_model nutzt
#   2. Referenz vorher, Änderung anwenden, prüfen (bei Fehler zurückspielen und Abbruch)
#   3. Rauchtest 300 Fälle, 1 Epoche (danach seine Dateien weg)
#   4. Training simv3x2_s60_zaehler_zeit_tf1 (GPU)
#   5. Teacher-Forcing-Probe alte vs. neue Basis (K1 Prüfung auslassen, K2 doppeltes A_Complete; tf_sonde.py)
# Protokoll results_100k/basis_x2_20261201/fortschritt.log, Merker fortschritt.fertig (ok | abbruch). Aufruf (tmux): bash bpic17_psp_v3_basis_x2.sh
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
R=$P/scripts/results_100k
OUT=$R/basis_x2_20261201
A=$OUT/anschluss.py
L2=$OUT/log_x2_basisvokabular.pkl
BASIS=$P/models/psp_model_durchlaufzeit_simv3_s60_zaehler_zeit_tf1.pkl
TAG=simv3x2_s60_zaehler_zeit_tf1
M=$P/models/psp_model_durchlaufzeit_$TAG.pkl
RT=rauchtest_basis_x2
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
REZEPT="--learning-rate 1e-4 --point-weight 3 --catalog-points --suffix-size 60 --statics-without-future --time-from gaps --counters
 --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training --log-pickle $L2 --init-from $BASIS --vocab-from $BASIS"
rm -f $OUT/fortschritt.fertig
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
ende() { note "$1"; echo "$2" > $OUT/fortschritt.fertig; exit 0; }
cd $ROOT/process-simulation-engine || exit 1

note "Pipeline Basis 2-fach beginnt; warte auf Online v3ztl und freie psp_model-Nutzer"
while [ ! -f $R/t_learner_v3_20261130/fortschritt.fertig ] \
      || pgrep -f "online_konformanz.py|train_psp_real.py|zeit_sonde|pruefstand_v3.py|suffixguete_v3.py|tf_sonde|wahlen_v3.py" > /dev/null; do
    sleep 60
done
note "Online v3ztl fertig ($(cat $R/t_learner_v3_20261130/fortschritt.fertig)); frei $(frei) GB"

# 2. Änderung anwenden und prüfen
CUDA_VISIBLE_DEVICES="" $PY $A referenz 2>&1 | grep -E "REFERENZ|Error|Traceback" >> $OUT/fortschritt.log
[ -f $OUT/referenz.json ] || ende "FEHLER Referenz" abbruch
CUDA_VISIBLE_DEVICES="" $PY $A anwenden >> $OUT/fortschritt.log 2>&1 || ende "FEHLER Anwenden (nichts geändert)" abbruch
if ! CUDA_VISIBLE_DEVICES="" $PY $A pruefen > $OUT/pruefung.log 2>&1; then
    CUDA_VISIBLE_DEVICES="" $PY $A zurueck >> $OUT/fortschritt.log 2>&1
    ende "FEHLER Prüfung (siehe pruefung.log), Änderung zurückgespielt" abbruch
fi
note "Prüfung: $(grep -v -i warn $OUT/pruefung.log | grep -E '^train|^val|PRÜFUNG' | tr '\n' ' ' | cut -c1-400)"

# 3. Rauchtest
$PY -c 'import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)' 2>/dev/null || ende "FEHLER keine GPU" abbruch
rm -rf $P/models/psp_training_$RT $P/models/psp_model_durchlaufzeit_$RT.pkl
$PY -u $P/scripts/train_psp_real.py --tag $RT --cases 300 --epochs 1 $REZEPT --load-chunks 2 --load-share 1.0 2>&1 | filtere > $OUT/rauchtest.log
if [ ! -e $P/models/psp_model_durchlaufzeit_$RT.pkl ] || ! grep -q "PSP load_share train" $OUT/rauchtest.log; then
    ende "FEHLER Rauchtest (siehe rauchtest.log)" abbruch
fi
note "Rauchtest ok: $(grep 'PSP load_share train' $OUT/rauchtest.log | tail -1 | cut -c1-160)"
rm -rf $P/models/psp_training_$RT $P/models/psp_model_durchlaufzeit_$RT.pkl

# 4. Training
while [ "$(frei)" -lt 45 ]; do sleep 120; done
note "Training $TAG beginnt (3 Epochen, frei $(frei) GB)"
$PY -u $P/scripts/train_psp_real.py --tag $TAG --cases 0 --epochs 3 $REZEPT --load-chunks 16 --load-share 1.0 2>&1 | filtere >> $P/data/PSP_$TAG.log
[ -e $M ] || ende "FEHLER Training (siehe data/PSP_$TAG.log; Checkpoints in models/psp_training_$TAG)" abbruch
note "Training fertig: $(grep -E "PSP: .*Proben am Wahlpunkt|'Validierungsverlust letzte Epoche'" $P/data/PSP_$TAG.log | tail -1 | cut -c1-200); \
$(grep -oE "Validation Loss[^,]*|Validierungsverlust[^,]*" $P/data/PSP_$TAG.log | tail -3 | tr '\n' ' ')"

# 5. Teacher-Forcing-Probe alte vs. neue Basis
note "TF-Probe alte vs. neue Basis"
TF_SONDE_MODELLE="simv3_basis=$BASIS,simv3x2_basis=$M" TF_SONDE_NAME=tf_sonde_basis_x2 \
    $PY -u $R/zwei_decoder_20261126/tf_sonde.py 8 > $OUT/tf_sonde.log 2>&1 \
    && cp $R/zwei_decoder_20261126/tf_sonde_basis_x2.md $R/zwei_decoder_20261126/tf_sonde_basis_x2.csv $OUT/ \
    || note "FEHLER TF-Probe (siehe tf_sonde.log)"
ende "Alles fertig" ok
