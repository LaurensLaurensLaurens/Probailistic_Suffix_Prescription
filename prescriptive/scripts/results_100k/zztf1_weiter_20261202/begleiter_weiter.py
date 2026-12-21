"""Begleiter „ZZ-TF1 länger trainieren“ (2026-12-02, Plan des Nutzers):

  Ep. 15 → 18       drei Epochen mit 1e-4 (warm vom fertigen ZZ-TF1)       erste Beobachtung, ob die Effekte wieder wachsen
  ab Ep. 18, Lauf A drei weitere Epochen mit 1e-4                           Kontrolle, insgesamt sechs zusätzliche Epochen
  ab Ep. 18, Lauf B dieselben drei Epochen mit 1e-5                         direkter Lernratenvergleich bei gleicher Dauer

Je fertiger Epoche: last.pt sichern (checkpoints/<lauf>_ep<k>.pt), auswertbares Modell bauen (modelle/<lauf>_ep<k>.pkl, Testfälle von
ZZ-TF1), Event-TF-Probe Nachfassen (batch_besetzung_20261202/event_probe_nachfassen.py, Ausgabe event_probe_weiter_<lauf>_ep<k>) und
Lernkurve neu (event_probe_lernkurve.md). Wenn alle neun Stände geprüft sind: freies Ziehen auf den Testprefixen für Ep. 18, A ep21,
B ep21 (ZIEH_NAME freies_ziehen_weiter) mit Auswertung. Liest nur aus dem Training. Aufruf im Ordner process-simulation-engine.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[4]
P = ROOT/"prescriptive"
OUT = Path(__file__).resolve().parent
PROBE = P/"scripts/results_100k/batch_besetzung_20261202"
REFERENCE = P/"models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
BASE = "real_alle_s60_normal_zaehler_zeit_tf1_weiter"
RUNS = {"s1": (f"{BASE}18", "ZZ-TF1", 15), "A": (f"{BASE}21_lr1e4", "A (1e-4)", 18), "B": (f"{BASE}21_lr1e5", "B (1e-5)", 18)}
EPOCHS = 3
ENV = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "PSP_CATALOG": str(P/"data/catalog_neue_punkte_zuteilung_random.yaml")}
PY = str(ROOT/"process-simulation-engine/.venv/bin/python")
CWD = ROOT/"process-simulation-engine"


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
    note(f"Event-Probe {label} fertig (Lernkurve event_probe_lernkurve.md aktualisiert)")


def main():
    for folder in ("checkpoints", "modelle", "logs"):
        (OUT/folder).mkdir(exist_ok=True)
    saved = {run: 0 for run in RUNS}
    note("Begleiter gestartet")
    while min(saved.values()) < EPOCHS:
        for run, (tag, prefix, offset) in RUNS.items():
            done, last = epochs_done(tag), P/f"models/psp_training_{tag}/last.pt"
            if done > saved[run] and last.exists():
                time.sleep(30)  # last.pt ist nach der Validierung geschrieben; kurz warten, falls der Trainer noch schreibt
                if done > saved[run]+1:
                    note(f"{run}: Epochen {saved[run]+1}–{done-1} verpasst (nur last.pt von Epoche {done} gesichert)")
                saved[run] = done
                epoch = offset+done
                checkpoint = OUT/f"checkpoints/{run}_ep{epoch}.pt"
                shutil.copy2(last, checkpoint)
                target = OUT/f"modelle/{run}_ep{epoch}.pkl"
                try:
                    build(tag, checkpoint, target)
                    note(f"{run}: Epoche {epoch} gesichert und gebaut")
                    probe(f"{prefix} ep{epoch}", f"event_probe_weiter_{run}_ep{epoch}", target)
                except subprocess.CalledProcessError as error:
                    note(f"{run}: Bau Epoche {epoch} FEHLER ({error.returncode})")
        time.sleep(60)
    note("Alle neun Stände geprüft; freies Ziehen beginnt (Ep. 18, A ep21, B ep21)")
    models = [f"ZZ-TF1 ep18={OUT/'modelle/s1_ep18.pkl'}", f"A (1e-4) ep21={OUT/'modelle/A_ep21.pkl'}", f"B (1e-5) ep21={OUT/'modelle/B_ep21.pkl'}"]
    with open(OUT/"logs/freies_ziehen.log", "w") as handle:
        result = subprocess.run([PY, "-u", str(PROBE/"freies_ziehen_nachfassen.py"), *models], cwd=CWD,
                                env={**ENV, "ZIEH_NAME": "freies_ziehen_weiter"}, stdout=handle, stderr=subprocess.STDOUT)
    if result.returncode == 0:
        subprocess.run([PY, str(PROBE/"freies_ziehen_auswerten.py"), "freies_ziehen_weiter"], cwd=CWD, env=ENV,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        note("freies Ziehen fertig: batch_besetzung_20261202/freies_ziehen_weiter_auswertung.md")
    else:
        note(f"freies Ziehen FEHLER (Code {result.returncode})")
    note("Begleiter fertig")


if __name__ == "__main__":
    main()
