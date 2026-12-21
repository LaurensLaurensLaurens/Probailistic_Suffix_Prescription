#!/bin/bash
# Statik im Zeit-Decoder (2026-11-30, Nutzer: „ja, mach das mit der Statik im Zeit-Decoder“): warm aus v3zdms (zwei Decoder, Fallmerkmale
# im Event-Decoder, Zeit-Decoder mit Suffix- + Meilenstein-Verlust), --two-decoders time_only: nur der Zeit-Decoder lernt, dazu neu die
# Statik-Abbildung + [Fallmerkmale, letztes Prefix-Event = Option] → tanh(64) vor dem Zeit-Decoder (psp_model time_static, Lernrate 1e-3),
# nur über den Zeitverlust (per Schritt + Suffix + Meilensteine, Zeit-Eingabe-Dropout 0,5 wie v3zdms Stufe 2). Wahlpunkt-Proben des
# 4-fachen v3-Logs (wie v3zsw0), 2 Epochen. Danach: Prüfung (nur Zeit-Decoder geändert), keyed-Kopie, Prüfstand v3 (Tor: Restzeit-Wirkung
# an nach V. Car/Ablösung und leads < 11k mindestens 0,3 d näher an der Wahrheit als v3zdms), Suffixgüte v3, online dlz_v3zts, dann
# konformanz_v3zts, Wahlen je Teilgruppe. Protokoll scripts/results_100k/zeit_statik_20261130/fortschritt.log.
ROOT=/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription
P=$ROOT/prescriptive
R=$P/scripts/results_100k
K=$R/kuenstliche_effekte_20261120
OUT=$R/zeit_statik_20261130
L4=$R/sim_basis_20261123/log_x4_basisvokabular.pkl
QUELLE=$P/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms.pkl
T=simv3_zaehler_zeit_tf1_v3zts
M=$P/models/psp_model_durchlaufzeit_$T.pkl
CRN=$P/models/psp_model_durchlaufzeit_${T}_crn.pkl
PY=$ROOT/process-simulation-engine/.venv/bin/python
FILTER='FutureWarning|applied = df|cuInit|hasattr|pin_memory|super\(\).__init__|warnings.warn'
export PSP_CATALOG=$P/data/catalog_neue_punkte_zuteilung_random.yaml FILTER
mkdir -p $OUT
note() { echo "$(date '+%Y-%m-%d %H:%M') $1" | tee -a $OUT/fortschritt.log; }
frei() { awk '/MemAvailable/ { print int($2/1048576) }' /proc/meminfo; }
filtere() { awk '/Error|Exception/ || $0 !~ ENVIRON["FILTER"] { print; fflush() }'; }
ende() { note "$1"; echo "$2" > $OUT/fortschritt.fertig; exit 0; }
cd $ROOT/process-simulation-engine || exit 1
while [ "$(frei)" -lt 30 ]; do sleep 120; done
if [ ! -e $M ]; then
    note "Training $T beginnt (2 Epochen, frei $(frei) GB)"
    $PY -u $P/scripts/train_psp_real.py --tag $T --cases 0 --epochs 2 --learning-rate 1e-4 --point-weight 3 --catalog-points --suffix-size 60 \
        --statics-without-future --time-from gaps --counters --time-on-event --teacher-forcing 1.0 --option-in-encoder-after-training \
        --only-points --only-points-validation --load-chunks 16 --log-pickle $L4 --vocab-from $QUELLE --init-from $QUELLE \
        --two-decoders time_only --static-in-decoder --sequence-loss --milestone-loss --time-input-dropout 0.5 \
        --time-static --time-static-interaction 64 --time-static-learning-rate 1e-3 2>&1 | filtere >> $P/data/PSP_$T.log
    [ -e $M ] || ende "FEHLER Training (siehe data/PSP_$T.log)" abbruch
    note "Training fertig: $(grep -E 'Validierung je Aufgabe|Suffix-Verlust Zeit-Decoder' $P/data/PSP_$T.log | tr '\n' ';' | cut -c1-900)"
fi
CUDA_VISIBLE_DEVICES="" $PY - $M $CRN $QUELLE <<'PYEOF' >> $OUT/fortschritt.log 2>&1
import sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths
add_paths()
import torch
from prescriptive.estimators.psp_model import PSPModel, _StaticProjection
m, q = PSPModel.load(sys.argv[1]), PSPModel.load(sys.argv[3])
a, b = q.net.state_dict(), m.net.state_dict()
neu = [k for k in b if k not in a]
anders = [k for k in a if k in b and not torch.equal(a[k], b[k])]
fehlt = [k for k in a if k not in b and k != "time_decoder.input_proj.weight" and k != "time_decoder.input_proj.bias"]
assert isinstance(m.net.time_decoder.input_proj, _StaticProjection), "keine Zeit-Statik"
assert all(k.startswith("time_decoder.") for k in neu + anders) and not fehlt, (neu, anders, fehlt)  # Event-Seite und Encoder unverändert
m.params = {**(m.params or {}), "keyed_noise": True}
m.save(sys.argv[2])
w = b["time_decoder.input_proj.static_projection.weight"]
print(f"Kopie mit keyed_noise: {sys.argv[2]} | neu {len(neu)}, geändert {len(anders)} Tensoren, alle im Zeit-Decoder; "
      f"|Zeit-Statik| {float(w.norm()):.3f}, |Interaktion aus| {float(b['time_decoder.input_proj.interaction_out.weight'].norm()):.3f}")
PYEOF
[ -e $CRN ] || ende "FEHLER keyed-Kopie / Prüfung (siehe fortschritt.log)" abbruch
note "Prüfstand v3: Modell v3zts"
S=$R/pruefstand_v3_20261130/pruefstand_v3.py
$PY -u $S modell --name v3zts --model $CRN --states 300 --draws 50 --workers 14 2>&1 | grep -E "MODELL|Traceback|Error" >> $OUT/fortschritt.log \
    || ende "FEHLER Prüfstand Modell" abbruch
$PY -u $S auswerten --names v3zdms,v3zts,sw0sv,simv3_basis,v3zsw0 > $R/pruefstand_v3_20261130/auswerten_v3zts.log 2>&1 || ende "FEHLER Prüfstand Auswertung" abbruch
cp $R/pruefstand_v3_20261130/pruefstand_v3.md $OUT/pruefstand_v3_mit_v3zts.md
note "Suffixgüte v3: v3zdms, v3zts"
SUFFIX_V3_MODELLE="v3zdms=$QUELLE,v3zts=$CRN" SUFFIX_V3_OUT=v3zts $PY -u $R/suffixguete_v3_20261130/suffixguete_v3.py 400 50 14 \
    > $OUT/suffixguete_v3zts.log 2>&1 || note "FEHLER Suffixgüte (weiter)"
TOR=$($PY - $R/pruefstand_v3_20261130/pruefstand_v3_merkmale.csv <<'PYEOF'
import sys
import pandas as pd
d = pd.read_csv(sys.argv[1])
r = d[d.merkmal == "rest"].assign(fehler=lambda x: (x.modell_wirkung - x.wahr_wirkung).abs())
ziel = r[r.gruppe.str.startswith(("nach V. / ziel_in", "leads / betrag_unter=11000"))]
z = ziel.groupby("modell").fehler.mean()
alle = r.groupby("modell").fehler.mean()
ok = z["v3zts"] <= z["v3zdms"] - 0.3
print(f"{'BESTANDEN' if ok else 'NICHT_BESTANDEN'} Ziel-Zellen |Fehler| v3zts {z['v3zts']:.2f} / v3zdms {z['v3zdms']:.2f} d; "
      f"alle Zellen v3zts {alle['v3zts']:.2f} / v3zdms {alle['v3zdms']:.2f} d")
PYEOF
)
note "Tor Prüfstand: $TOR"
case "$TOR" in BESTANDEN*) ;; *) ende "Tor nicht bestanden – kein Online-Test" tor;; esac
for ARM in dlz_v3zts konformanz_v3zts; do
    while pgrep -f "kuenstliche_effekte_20261120/online_konformanz.py" > /dev/null || [ "$(frei)" -lt 36 ]; do sleep 120; done
    note "Online $ARM beginnt (12 Seeds, 12 Prozesse, frei $(frei) GB)"
    $PY -u $K/online_konformanz.py $ARM 0-11 12 > $OUT/online_$ARM.log 2>&1 || note "FEHLER Online $ARM (siehe online_$ARM.log)"
    note "Online $ARM beendet: $(grep -c '^COMPLETE' $OUT/online_$ARM.log) Läufe"
    for A in $ARM dlz_v3zdms konformanz_v3zdms regel bank orakel_dlz konformanz_sw0sv dlz_sw0sv cf_rueckwaerts; do
        note "$(grep -E "^$A " $K/online_konformanz.md | head -1)"; done
done
$PY -u $R/zwei_decoder_20261126/wahlen_v3.py konformanz_v3zts,dlz_v3zts,konformanz_v3zdms,dlz_v3zdms,orakel,orakel_dlz,konformanz_sw0sv,dlz_sw0sv,cf_rueckwaerts,regel \
    > $OUT/wahlen.log 2>&1 && cp $R/zwei_decoder_20261126/wahlen_v3.md $OUT/wahlen_v3zts.md || note "FEHLER Wahlen"
ende "Alles fertig" ok
