"""Begleiter der Kontrolle ED0 (ZZ-TF1 warm + 1 Epoche ohne Eingabe-Dropout; 2026-11-25).

Nutzt die Prüfreihe aus begleiter.py unverändert (Modul geladen, Pfade umgesetzt), wartet auf das fertige Modell und prüft es
als Stand „ep1“ (vergleichbar mit pilot_ed25/pruefung_ep1.md). Ergebnisse in pilot_ed0/. Aufruf im Ordner process-simulation-engine.
"""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import begleiter as b  # noqa: E402  (ohne __main__: Kürzel 25, wird hier überschrieben)

b.CODE, b.NAME = "0", "ED0"
b.TAG = "real_alle_s60_normal_zaehler_zeit_tf1_ed0"
b.LOG = b.P/f"data/PSP_{b.TAG}.log"
b.FOLDER = b.P/f"models/psp_training_{b.TAG}"
b.FINAL = b.P/f"models/psp_model_durchlaufzeit_{b.TAG}.pkl"
b.OUT = Path(__file__).resolve().parent/"pilot_ed0"


def main():
    b.OUT.mkdir(exist_ok=True)
    b.note("Begleiter Kontrolle gestartet")
    while not b.FINAL.exists():
        if "Abbruch im Training" in (b.LOG.read_text(errors="ignore") if b.LOG.exists() else ""):
            b.note("Training abgebrochen, Begleiter endet")
            return
        time.sleep(60)
    time.sleep(60)
    b.note("Fertiges Modell gefunden, Prüfung beginnt")
    b.battery(b.FINAL, "ep1")
    b.note("Begleiter fertig")


if __name__ == "__main__":
    main()
