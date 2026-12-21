"""Nachholen (2026-12-03): der Begleiter endete um 00:23 mit der tmux-Sitzung (bpic17_psp_zztf1_weiter.sh wartete nur auf die Trainings).
Fehlend: B ep21 (last.pt von B = Ep. 21, vom Trainer um 00:23 geschrieben) sichern, bauen, Event-Probe; danach das freie Ziehen für
Ep. 18 / A ep21 / B ep21 mit Auswertung – genau wie das Ende von begleiter_weiter.main(). Aufruf im Ordner process-simulation-engine."""
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import begleiter_weiter as b  # noqa: E402


def main():
    tag = b.RUNS["B"][0]
    checkpoint, target = b.OUT/"checkpoints/B_ep21.pt", b.OUT/"modelle/B_ep21.pkl"
    if not target.exists():
        shutil.copy2(b.P/f"models/psp_training_{tag}/last.pt", checkpoint)
        b.build(tag, checkpoint, target)
        b.note("B: Epoche 21 nachgeholt (Begleiter war mit der tmux-Sitzung beendet), gesichert und gebaut")
        b.probe("B (1e-5) ep21", "event_probe_weiter_B_ep21", target)
    b.note("Alle neun Stände geprüft; freies Ziehen beginnt (Ep. 18, A ep21, B ep21)")
    models = [f"ZZ-TF1 ep18={b.OUT/'modelle/s1_ep18.pkl'}", f"A (1e-4) ep21={b.OUT/'modelle/A_ep21.pkl'}", f"B (1e-5) ep21={target}"]
    with open(b.OUT/"logs/freies_ziehen.log", "w") as handle:
        result = subprocess.run([b.PY, "-u", str(b.PROBE/"freies_ziehen_nachfassen.py"), *models], cwd=b.CWD,
                                env={**b.ENV, "ZIEH_NAME": "freies_ziehen_weiter"}, stdout=handle, stderr=subprocess.STDOUT)
    if result.returncode == 0:
        subprocess.run([b.PY, str(b.PROBE/"freies_ziehen_auswerten.py"), "freies_ziehen_weiter"], cwd=b.CWD, env=b.ENV,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        b.note("freies Ziehen fertig: batch_besetzung_20261202/freies_ziehen_weiter_auswertung.md")
    else:
        b.note(f"freies Ziehen FEHLER (Code {result.returncode})")
    b.note("Begleiter (Nachholen) fertig")


if __name__ == "__main__":
    main()
