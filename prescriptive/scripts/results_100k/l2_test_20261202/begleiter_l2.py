"""Begleiter L2-Test (2026-12-02, Nutzer: „Den L2-Term testen, z. B. ZZ-TF1 ab Ep. 3 einige Epochen ohne L2 weitertrainieren und die
Probe je Epoche wiederholen“).

Zwei Läufe warm vom ZZ-TF1 Ep. 3 (Checkpoint zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep3.pkl), gleiche Einstellungen wie ZZ-TF1
(TF 1, LR 1e-4, Zähler, Zeit je Event), EPOCHEN Epochen; einziger Unterschied: l2null mit --regularization 0, l2kontrolle mit dem
Standard 1e-4 (Kontrolle für den Neustart von Optimierer und GradNorm-Gewichten beim Warmstart).

Je fertiger Epoche: last.pt sichern (checkpoints/<lauf>_ep<k>.pt), auswertbares Modell bauen (modelle/<lauf>_ep<k>.pkl, Testfälle von
ZZ-TF1) und die TF-Probe Nachfassen laufen lassen (batch_besetzung_20261202/tf_probe_nachfassen.py, Ausgabe tf_probe_l2_<lauf>_ep<k>.csv);
am Ende Tabelle tf_probe_l2.md. Liest nur aus dem Training. Aufruf im Ordner process-simulation-engine: <venv>/python begleiter_l2.py
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
P = ROOT/"prescriptive"
OUT = Path(__file__).resolve().parent
PROBE = P/"scripts/results_100k/batch_besetzung_20261202"
REFERENCE = P/"models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
EPOCHEN = int(os.environ.get("L2_EPOCHEN", 6))
RUNS = {"l2null": "real_alle_s60_normal_zaehler_zeit_tf1_ep3_l2null", "l2kontrolle": "real_alle_s60_normal_zaehler_zeit_tf1_ep3_l2kontrolle"}
ENV = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "PSP_CATALOG": str(P/"data/catalog_neue_punkte_zuteilung_random.yaml")}
PY = str(ROOT/"process-simulation-engine/.venv/bin/python")


def note(text):
    with open(OUT/"fortschritt.log", "a") as handle:
        handle.write(f"{time.strftime('%Y-%m-%d %H:%M')} {text}\n")


def epochs_done(tag):
    log = P/f"data/PSP_{tag}.log"
    return len(re.findall(r"Validation Loss for Scheduler", log.read_text(errors="ignore"))) if log.exists() else 0


def build(tag, checkpoint, target):
    code = f"""
import sys; sys.path.insert(0, {str(ROOT)!r})
from prescriptive.helpers.datasets import add_paths; add_paths()
from prescriptive.estimators.psp_model import PSPModel
model = PSPModel.load({str(P/f'models/psp_training_{tag}/model.pkl')!r})
model.net = PSPModel._load_net({str(checkpoint)!r}); model.net.eval()
model.params["option_as"] = "encoder"
reference = PSPModel.load({str(REFERENCE)!r})
model.test_cases, model.trained_on = reference.test_cases, {{"echter Log": "bpic17", "outcome": "durchlaufzeit"}}
assert model.counters() and model.time_on_event() and len(model.test_cases) == 6301
model.save({str(target)!r})
"""
    subprocess.run([PY, "-c", code], cwd=ROOT/"process-simulation-engine", env=ENV, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def probe(run, epoch, model):
    name = f"tf_probe_l2_{run}_ep{epoch}"
    with open(OUT/f"logs/{name}.log", "w") as handle:
        result = subprocess.run([PY, "-u", str(PROBE/"tf_probe_nachfassen.py"), f"{run} ep{epoch}={model}"], cwd=ROOT/"process-simulation-engine",
                                env={**ENV, "PROBE_NAME": name}, stdout=handle, stderr=subprocess.STDOUT)
    if result.returncode == 0 and (PROBE/f"{name}.csv").exists():
        shutil.copy2(PROBE/f"{name}.csv", OUT/f"{name}.csv")
        row = pd.read_csv(OUT/f"{name}.csv").iloc[0]
        note(f"TF-Probe {run} ep{epoch} (Start = ZZ-TF1 ep3, also Gesamtepoche {3+epoch}): gez. {row.gezogen_diff:+.2f}, mu {row.mu_diff:+.2f} "
             f"(echt {row.dauer_diff:+.2f})")
    else:
        note(f"TF-Probe {run} ep{epoch} FEHLER (Code {result.returncode})")


def table():
    rows = [pd.read_csv(f) for f in sorted(OUT.glob("tf_probe_l2_*_ep*.csv"))]
    if not rows:
        return
    frame = pd.concat(rows, ignore_index=True)
    cols = ["modell", "gezogen_diff", "gezogen_diff_se", "anteil_gezogen", "mu_diff", "mu_diff_se", "anteil_mu", "dauer_diff"]
    lines = ["# L2-Test: TF-Probe Nachfassen je Epoche (Start ZZ-TF1 Ep. 3: gez. +1,46, mu +1,12; Original mit L2 Ep. 6 / 9: gez. +1,34 / +1,26)", "",
             "| " + " | ".join(cols) + " |", "|" + "---|"*len(cols)]
    for r in frame[cols].itertuples(index=False):
        lines.append("| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    (OUT/"tf_probe_l2.md").write_text("\n".join(lines)+"\n")


def main():
    for folder in ("checkpoints", "modelle", "logs"):
        (OUT/folder).mkdir(exist_ok=True)
    saved = {run: 0 for run in RUNS}
    note("Begleiter gestartet")
    while min(saved.values()) < EPOCHEN:
        for run, tag in RUNS.items():
            done, last = epochs_done(tag), P/f"models/psp_training_{tag}/last.pt"
            if done > saved[run] and last.exists():
                time.sleep(30)  # last.pt ist nach der Validierung geschrieben; kurz warten, falls der Trainer noch schreibt
                epoch = done
                checkpoint = OUT/f"checkpoints/{run}_ep{epoch}.pt"
                shutil.copy2(last, checkpoint)
                if done > saved[run]+1:
                    note(f"{run}: Epochen {saved[run]+1}–{done-1} verpasst (nur last.pt von Epoche {done} gesichert)")
                saved[run] = done
                target = OUT/f"modelle/{run}_ep{epoch}.pkl"
                try:
                    build(tag, checkpoint, target)
                    note(f"{run}: Epoche {epoch} gesichert und gebaut")
                    probe(run, epoch, target)
                    table()
                except subprocess.CalledProcessError as error:
                    note(f"{run}: Bau Epoche {epoch} FEHLER ({error.returncode})")
        time.sleep(60)
    note("Begleiter fertig")


if __name__ == "__main__":
    main()
