"""Begleiter ZZ mit TF-Stufen (2026-12-02, Nutzer: „ZZ, TF und 1e-4, jede Epoche mit 0,02 TF weniger, Rest auf 0; wenn es anhält, kann
ich nachtrainieren, also weitere Epochen dranhängen“).

Ein Aufruf begleitet einen Teil (data/bpic17_psp_zz_tfstufen.sh <teil> <epochen>): Tag real_alle_s60_normal_zaehler_zeit_tfstufen_teil<k>.
Je fertiger Epoche (Gesamtepoche aus der Zeile „Gesamtepoche: N“ im Trainingslog):
- last.pt und resume.pt sichern (checkpoints/ep<N>.pt, checkpoints/resume_ep<N>.pt – von jedem Stand aus kann weitertrainiert werden);
- auswertbares Modell bauen (modelle/ep<N>.pkl, Testfälle von ZZ-TF1);
- Event-TF-Probe Nachfassen (event_probe_tfstufen_ep<N>) und freies Ziehen auf den Testprefixen (freies_ziehen_tfstufen_ep<N>, mit
  Gültigkeit der Übergänge), beides in batch_besetzung_20261202/;
- Verlaufstabelle verlauf.md neu (alle bisherigen Epochen, auch früherer Teile).
Liest nur aus dem Training. Aufruf im Ordner process-simulation-engine: <venv>/python begleiter_tfstufen.py <teil> <epochen>
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
P = ROOT/"prescriptive"
OUT = Path(__file__).resolve().parent
PROBE = P/"scripts/results_100k/batch_besetzung_20261202"
REFERENCE = P/"models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
TEIL, EPOCHEN = int(sys.argv[1]), int(sys.argv[2])
TAG = f"real_alle_s60_normal_zaehler_zeit_tfstufen_teil{TEIL}"
ENV = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "PSP_CATALOG": str(P/"data/catalog_neue_punkte_zuteilung_random.yaml")}
PY = str(ROOT/"process-simulation-engine/.venv/bin/python")
CWD = ROOT/"process-simulation-engine"
sys.path.insert(0, str(PROBE))
from event_probe_lernkurve import TRANS  # noqa: E402


def note(text):
    with open(OUT/"fortschritt.log", "a") as handle:
        handle.write(f"{time.strftime('%Y-%m-%d %H:%M')} teil{TEIL}: {text}\n")


def done_epochs():
    log = P/f"data/PSP_{TAG}.log"
    if not log.exists():
        return []
    text = log.read_text(errors="ignore")
    totals = [int(x) for x in re.findall(r"Gesamtepoche: (\d+)", text)]
    tfs = [float(x) for x in re.findall(r"Teacher forcing ratio: ([0-9.eE-]+)", text)]
    finished = len(re.findall(r"Validation Loss for Scheduler", text))
    return list(zip(totals[:finished], tfs[:finished]))


def run(args, log, env=None):
    with open(log, "w") as handle:
        return subprocess.run(args, cwd=CWD, env=env or ENV, stdout=handle, stderr=subprocess.STDOUT).returncode


def build(checkpoint, target):
    code = f"""
import sys; sys.path.insert(0, {str(ROOT)!r})
from prescriptive.helpers.datasets import add_paths; add_paths()
from prescriptive.estimators.psp_model import PSPModel
model = PSPModel.load({str(P/f'models/psp_training_{TAG}/model.pkl')!r})
model.net = PSPModel._load_net({str(checkpoint)!r}); model.net.eval()
model.params["option_as"] = "encoder"
reference = PSPModel.load({str(REFERENCE)!r})
model.test_cases, model.trained_on = reference.test_cases, {{"echter Log": "bpic17", "outcome": "durchlaufzeit"}}
assert model.counters() and model.time_on_event() and len(model.test_cases) == 6301
model.save({str(target)!r})
"""
    subprocess.run([PY, "-c", code], cwd=CWD, env=ENV, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def event_row(epoch):
    path = PROBE/f"event_probe_tfstufen_ep{epoch}.csv.gz"
    if not path.exists():
        return {}
    frame = pd.read_csv(path)
    frame = frame[frame.menge == "training"]
    row = {}
    for current, nxt, name in TRANS:
        sub = frame[frame.aktuell == current]
        real = sub.loc[sub.option == "extra", f"y_{nxt}"].mean()-sub.loc[sub.option == "senden", f"y_{nxt}"].mean()
        model = sub.loc[sub.option == "extra", f"p_{nxt}"].mean()-sub.loc[sub.option == "senden", f"p_{nxt}"].mean()
        row[f"TF: {name}"] = f"{model/real:.0%}"
    return row


def draw_row(epoch):
    drawn, echt = PROBE/f"freies_ziehen_tfstufen_ep{epoch}_je_fall.pkl", PROBE/f"freies_ziehen_tfstufen_ep{epoch}_echt.pkl"
    if not drawn.exists():
        return {}
    d, e = pd.read_pickle(drawn), pd.read_pickle(echt)
    obs = d[d.gezogen_option == d.beobachtet]
    row = {}
    for col, name in (("phase_schritte", "Nachfass-Schritte"), ("o_sent", "O_Sent"), ("restzeit", "Restzeit d")):
        g = obs.groupby("beobachtet")[col].mean()
        r = e.groupby("option")[f"echt_{col}"].mean()
        row[f"gezogen Δ {name} (echt)"] = f"{g['extra']-g['senden']:+.2f} ({r['extra']-r['senden']:+.2f})"
    row["ungültig zwischen / innerhalb je 100"] = f"{obs.ungueltig_zwischen_je100.mean():.1f} / {obs.ungueltig_innerhalb_je100.mean():.1f}"
    row["ohne Ende"] = f"{obs.ohne_ende.mean():.0%}"
    return row


def table():
    rows = []
    for path in sorted(OUT.glob("modelle/ep*.pkl"), key=lambda p: int(p.stem[2:])):
        epoch = int(path.stem[2:])
        tf = max(0.0, 1.0-0.02*(epoch-1))
        rows.append({"Epoche": epoch, "TF": f"{tf:.2f}", **event_row(epoch), **draw_row(epoch)})
    if not rows:
        return
    frame = pd.DataFrame(rows).fillna("–")
    lines = ["# ZZ mit TF-Stufen (−0,02 je Epoche, LR 1e-4 fest): Verlauf je Epoche", "",
             "TF-Spalten: Event-TF-Probe, Anteil der echten Differenz extra − senden (Trainingsfälle). gezogen: freies Ziehen auf 650 extra / "
             "1.300 senden Testprefixen, beobachtete Option, Differenz extra − senden (echt in Klammern); Gültigkeit gegen die im echten Log "
             "beobachteten Übergänge (echt ≈ 0).", "",
             "| " + " | ".join(frame.columns) + " |", "|" + "---|"*len(frame.columns)]
    lines += ["| " + " | ".join(str(v) for v in r) + " |" for r in frame.itertuples(index=False)]
    (OUT/"verlauf.md").write_text("\n".join(lines)+"\n")


def check(epoch, tf):
    folder = P/f"models/psp_training_{TAG}"
    time.sleep(30)  # last.pt / resume.pt sind nach der Validierung geschrieben; kurz warten, falls der Trainer noch schreibt
    checkpoint = OUT/f"checkpoints/ep{epoch}.pt"
    shutil.copy2(folder/"last.pt", checkpoint)
    if (folder/"resume.pt").exists():
        shutil.copy2(folder/"resume.pt", OUT/f"checkpoints/resume_ep{epoch}.pt")
    target = OUT/f"modelle/ep{epoch}.pkl"
    try:
        build(checkpoint, target)
    except subprocess.CalledProcessError as error:
        note(f"Epoche {epoch}: Bau FEHLER ({error.returncode})")
        return
    code = run([PY, "-u", str(PROBE/"event_probe_nachfassen.py"), f"ZZ-TF-Stufen ep{epoch}={target}"], OUT/f"logs/event_ep{epoch}.log",
               {**ENV, "EVENT_NAME": f"event_probe_tfstufen_ep{epoch}"})
    code2 = run([PY, "-u", str(PROBE/"freies_ziehen_nachfassen.py"), f"ZZ-TF-Stufen ep{epoch}={target}"], OUT/f"logs/ziehen_ep{epoch}.log",
                {**ENV, "ZIEH_NAME": f"freies_ziehen_tfstufen_ep{epoch}", "ZIEH_WORKERS": "8"})
    table()
    note(f"Epoche {epoch} (TF {tf:.2f}) geprüft (Event-Probe Code {code}, freies Ziehen Code {code2}); verlauf.md aktualisiert")


def main():
    for folder in ("checkpoints", "modelle", "logs"):
        (OUT/folder).mkdir(exist_ok=True)
    seen = set()
    note(f"Begleiter gestartet ({EPOCHEN} Epochen)")
    while len(seen) < EPOCHEN:
        for epoch, tf in done_epochs():
            if epoch not in seen:
                seen.add(epoch)
                check(epoch, tf)
        if (P/f"models/psp_model_durchlaufzeit_{TAG}.pkl").exists() and len(seen) >= len(done_epochs()) and len(seen) < EPOCHEN:
            note(f"Training fertig nach {len(seen)} statt {EPOCHEN} Epochen?")
            break
        time.sleep(60)
    note("Begleiter fertig")


if __name__ == "__main__":
    main()
