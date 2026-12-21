"""Begleiter „ZZ-TF1 30 Epochen weiter“ (2026-12-07, data/bpic17_psp_zztf1_weiter51.sh).

Training warm von A ep21 (…_tf1_weiter21_lr1e4), 30 Epochen, LR 1e-4 fest, TF 1 → ZZ-TF1 ep22 … ep51. Der Archivierer sichert jede
Epoche nach checkpoints/ep001 … ep030 (Trainingsepoche k = ZZ-TF1-Epoche 21 + k). Dieser Begleiter baut jede dritte Epoche
(k = 3, 6, …, 30 → ZZ-TF1 ep24, ep27, …, ep51) als auswertbares Modell (modelle/ep<N>.pkl, Testfälle von ZZ-TF1) und läuft die
Event-TF-Probe Nachfassen (batch_besetzung_20261202/event_probe_nachfassen.py, Ausgabe event_probe_weiter51_ep<N>), danach die
Lernkurve (event_probe_lernkurve.md, Kopie hier). Gleiche Probe und Kennzahlen wie beim Weitertrainieren am 02.12. (ep16–21).
Liest nur aus Archiv und Modellen, nur CPU. Aufruf im Ordner process-simulation-engine.
"""
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[4]
P = ROOT/"prescriptive"
OUT = Path(__file__).resolve().parent
ARCHIVE = OUT/"checkpoints"
PROBE = P/"scripts/results_100k/batch_besetzung_20261202"
REFERENCE = P/"models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
OFFSET, EPOCHS, EVERY = 21, 30, 3
ENV = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "PSP_CATALOG": str(P/"data/catalog_neue_punkte_zuteilung_random.yaml")}
PY = str(ROOT/"process-simulation-engine/.venv/bin/python")
CWD = ROOT/"process-simulation-engine"


def note(text):
    with open(OUT/"fortschritt.log", "a") as handle:
        handle.write(f"{time.strftime('%Y-%m-%d %H:%M')} Begleiter: {text}\n")


def build(checkpoint, target):
    code = f"""
import sys; sys.path.insert(0, {str(ROOT)!r})
from prescriptive.helpers.datasets import add_paths; add_paths()
from prescriptive.estimators.psp_model import PSPModel
model = PSPModel.load({str(ARCHIVE/'model.pkl')!r})
model.net = PSPModel._load_net({str(checkpoint)!r}); model.net.eval()
model.params["option_as"] = "encoder"
reference = PSPModel.load({str(REFERENCE)!r})
model.test_cases, model.trained_on = reference.test_cases, {{"echter Log": "bpic17", "outcome": "durchlaufzeit"}}
assert model.counters() and model.time_on_event() and len(model.test_cases) == 6301
model.save({str(target)!r})
"""
    subprocess.run([PY, "-c", code], cwd=CWD, env=ENV, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def probe(label, name, model):
    with open(OUT/f"logs/{name}.log", "w") as handle:
        result = subprocess.run([PY, "-u", str(PROBE/"event_probe_nachfassen.py"), f"{label}={model}"], cwd=CWD,
                                env={**ENV, "EVENT_NAME": name}, stdout=handle, stderr=subprocess.STDOUT)
    if result.returncode != 0:
        note(f"Event-Probe {label} FEHLER (Code {result.returncode})")
        return
    subprocess.run([PY, str(PROBE/"event_probe_lernkurve.py")], cwd=CWD, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copy2(PROBE/"event_probe_lernkurve.md", OUT/"event_probe_lernkurve.md")
    note(f"Event-Probe {label} fertig (event_probe_lernkurve.md aktualisiert)")


def finished():
    log = OUT/"fortschritt.log"
    return log.exists() and "Archiv abgeschlossen" in log.read_text(errors="ignore")


def main():
    for folder in ("modelle", "logs"):
        (OUT/folder).mkdir(exist_ok=True)
    todo = list(range(EVERY, EPOCHS+1, EVERY))
    note(f"gestartet; prüft Trainingsepochen {todo} (ZZ-TF1 ep{OFFSET+todo[0]} … ep{OFFSET+todo[-1]})")
    while todo:
        done_now = False
        for k in list(todo):
            folder = ARCHIVE/f"ep{k:03d}"
            if not (folder/"snapshot.json").exists():
                continue
            epoch = OFFSET+k
            target = OUT/f"modelle/ep{epoch}.pkl"
            try:
                build(folder/"last.pt", target)
                note(f"ZZ-TF1 ep{epoch} (Trainingsepoche {k}) gebaut")
                probe(f"ZZ-TF1 ep{epoch}", f"event_probe_weiter51_ep{epoch}", target)
            except subprocess.CalledProcessError as error:
                note(f"Bau ZZ-TF1 ep{epoch} FEHLER ({error.returncode})")
            todo.remove(k)
            done_now = True
        if todo and not done_now:
            if finished():
                note(f"Training/Archiv beendet; nicht vorhandene Stände übersprungen: {[OFFSET+k for k in todo]}")
                break
            time.sleep(120)
    note("fertig")


if __name__ == "__main__":
    main()
