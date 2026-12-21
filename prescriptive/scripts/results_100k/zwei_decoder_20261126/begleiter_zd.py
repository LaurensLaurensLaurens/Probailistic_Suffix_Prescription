"""Begleiter des Piloten zwei Decoder (2026-11-26). Aufruf: begleiter_zd.py <Kürzel> [<Epochen>] (z. B. zd50 oder zdsv 2), im Ordner process-simulation-engine.

Nutzt den Begleiter der Eingabe-Dropout-Piloten (eingabe_dropout_20261125/begleiter.py) unverändert, nur mit umgesetzten Pfaden:
Checkpoint je Epoche, Prüfreihe nach Epoche 1, 2, 3 und am fertigen Modell (psp_rauschen, punkte_alle, nachlegen, Gedächtnis,
Suffixgüte mit ZZ-TF1 final, Gültigkeit), Ergebnisse in pilot_<Kürzel>/ (pruefung_<stand>.md, fortschritt.log). Die Modelle
der Checkpoints baut _load_net (erkennt time_decoder.* → TwoDecoderNet); zusätzlich wird hier geprüft, dass es TwoDecoderNet ist.
"""
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"eingabe_dropout_20261125"))
import begleiter as b  # noqa: E402  (ohne __main__: Kürzel 25, wird hier überschrieben)

CODE = sys.argv[1] if __name__ == "__main__" else "zd50"
EPOCHS = int(sys.argv[2]) if __name__ == "__main__" and len(sys.argv) > 2 else 4  # 26.11.: Epochen des Trainings (Prüfungen nach 1 … EPOCHS−1 und am Ende)
b.EPOCHS, b.CHECKS = EPOCHS, tuple(range(1, EPOCHS))
b.CODE, b.NAME = CODE, CODE.upper()
b.TAG = f"real_alle_s60_normal_zaehler_zeit_tf1_{CODE}"
b.LOG = b.P/f"data/PSP_{b.TAG}.log"
b.FOLDER = b.P/f"models/psp_training_{b.TAG}"
b.FINAL = b.P/f"models/psp_model_durchlaufzeit_{b.TAG}.pkl"
b.OUT = Path(__file__).resolve().parent/f"pilot_{CODE}"
_build = b.build


def build(checkpoint, label):
    target = _build(checkpoint, label)
    code = f"""
import sys; sys.path.insert(0, {str(b.ROOT)!r})
from prescriptive.helpers.datasets import add_paths; add_paths()
from prescriptive.estimators.psp_model import PSPModel
model = PSPModel.load({str(target)!r})
assert type(model.net).__name__ == "TwoDecoderNet", type(model.net).__name__
"""
    subprocess.run([b.PY, "-c", code], cwd=b.ROOT/"process-simulation-engine", env=b.ENV, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return target


b.build = build

if __name__ == "__main__":
    b.main()
