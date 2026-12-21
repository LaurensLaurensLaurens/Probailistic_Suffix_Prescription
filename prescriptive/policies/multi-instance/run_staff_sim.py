"""
Startet die Läufe von simulate_staff_week.py für mehrere Seeds und rho, höchstens --parallel gleichzeitig (Speicher: rund 4-8 GB je Lauf, Grenze 56 GB).
Reihenfolge: ist (liefert perfekt die Wochenraster), psp (am längsten), ueblich, perfekt (erst wenn ist desselben Seeds fertig ist).
Fertige Läufe (zusammenfassung.json vorhanden) werden übersprungen; ein angefangener Ordner ohne Zusammenfassung wird umbenannt (_abgebrochen_<Zeit>).

Aufruf aus multi-instance/, in tmux:
    ../../../process-simulation-engine/.venv/bin/python -u run_staff_sim.py --out results/einsatz_sim --seeds 0 1 --rhos 0.75 1.0 --parallel 6
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    parser.add_argument("--rhos", type=float, nargs="+", default=[0.75, 1.0])
    parser.add_argument("--methods", nargs="+", default=["psp", "ueblich", "perfekt"])
    parser.add_argument("--parallel", type=int, default=6)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(f"s{s}_ist", ["--method", "ist", "--seed", str(s)], None) for s in args.seeds]
    for method in ("psp", "ueblich", "perfekt"):
        if method in args.methods:
            jobs += [(f"s{s}_{method}_{r}", ["--method", method, "--rho", str(r), "--seed", str(s)] + (["--reference", str(out / f"s{s}_ist")] if method == "perfekt" else []),
                      f"s{s}_ist" if method == "perfekt" else None) for s in args.seeds for r in args.rhos]
    done = lambda name: (out / name / "zusammenfassung.json").exists()
    waiting = []
    for name, extra, need in jobs:
        if done(name):
            print(f"{name}: schon fertig", flush=True)
            continue
        if (out / name).exists():
            (out / name).rename(out / f"{name}_abgebrochen_{time.strftime('%Y%m%d_%H%M%S')}")
        waiting.append((name, extra, need))
    running = {}
    while waiting or running:
        for name, proc in list(running.items()):
            if proc.poll() is not None:
                print(f"{time.strftime('%H:%M:%S')} {name}: Ende, Code {proc.returncode}", flush=True)
                running.pop(name)
        for job in list(waiting):
            name, extra, need = job
            if len(running) >= args.parallel:
                break
            if need is not None and not done(need):
                if need not in running and not any(j[0] == need for j in waiting):
                    print(f"{name}: {need} ist gescheitert, ausgelassen", flush=True)
                    waiting.remove(job)
                continue
            log = (out / f"{name}.log").open("w")
            running[name] = subprocess.Popen([sys.executable, "-u", "-W", "ignore", str(FOLDER / "simulate_staff_week.py"), *extra, "--out", str(out / name)],
                                             cwd=FOLDER, stdout=log, stderr=subprocess.STDOUT)
            print(f"{time.strftime('%H:%M:%S')} {name}: gestartet", flush=True)
            waiting.remove(job)
        time.sleep(20)
    print("alle Läufe beendet", flush=True)


if __name__ == "__main__":
    main()
