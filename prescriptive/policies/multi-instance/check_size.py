"""
Für wie viele aktive Fälle ist das harte BILP mit der Hüllen-Regel lösbar? Aus den gespeicherten Plänen von measure_coverage.py werden
zufällig n aktive Fälle behalten, wahlweise auch nur ein Teil der Mitarbeiter. Ohne PSP und ohne neue Simulation.

- nach Spezifikation: jede Session braucht einen Geeigneten, der am P10-Start im Dienst ist
- nur Hüllen: Sessions ohne Geeigneten im Dienst zählen nicht mit; übrig bleibt allein der Engpass durch überlappende Hüllen

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -W ignore check_size.py --out results/groesse.csv
"""
import argparse
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER))
SIZES, STAFF, REPEATS = (10, 20, 30, 40, 60, 80, 120, 200, 400, 800), (1.0, 0.5), 3


def job(args):
    from dataclasses import replace
    from batch_allocation import bilp
    from batch_allocation.config import load_config
    from batch_allocation.contracts import RUNNING
    from batch_allocation.rates import load_rates
    number, plan, active = args
    rates, rng, rows = load_rates(load_config().rates_path), np.random.default_rng(number), []
    cases = sorted({i.case_id for i in plan["items"]})
    people = sorted(rates)
    for share in STAFF:
        for size in SIZES:
            for _ in range(REPEATS):
                # Auch aktive Fälle ohne Session in der Karte zählen zu den n Fällen
                chosen = {cases[k] for k in rng.choice(active, size, replace=False) if k < len(cases)}
                staff = set(rng.choice(people, int(round(share * len(people))), replace=False))
                items = [replace(i, eligible=[r for r in i.eligible if r in staff]) for i in plan["items"] if i.case_id in chosen]
                free = [i for i in items if i.kind != RUNNING]
                served = [i for i in items if i.kind == RUNNING or i.eligible]
                solution = bilp.solve(served, rates, seconds=30)
                open_ = len(solution.uncovered)
                rows.append({"plan": number, "personal": share, "faelle": size, "sessions": len(free), "ohne_dienst": len(free) - sum(bool(i.eligible) for i in free),
                             "im_dienst": len({r for i in free for r in i.eligible}), "offen_huellen": open_, "loesbar_spez": len(free) == len(served) - (len(items) - len(free)) and not open_,
                             "loesbar_huellen": not open_, "abdeckung_spez": 1 - (open_ + len(free) + len(items) - len(free) - len(served)) / max(len(free), 1),
                             "abdeckung_huellen": 1 - open_ / max(sum(bool(i.eligible) for i in free), 1)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    jobs = []
    for seed in (0, 1):
        folder = FOLDER / f"results/abdeckung_seed{seed}"
        active = pd.read_csv(folder / "plaene.csv")["aktive_faelle"]
        for k, plan in enumerate(pickle.loads((folder / "plans.pkl").read_bytes())):
            if k % 2 == 0:  # der zweite Plan eines Paars liegt nur 5 min später
                jobs.append((100 * seed + k, plan, int(active[k])))
    with Pool(12) as pool:
        table = pd.DataFrame([row for rows in pool.imap_unordered(job, jobs) for row in rows])
    table.to_csv(out, index=False)
    mean = table.groupby(["personal", "faelle"])[["sessions", "im_dienst", "loesbar_spez", "loesbar_huellen", "abdeckung_spez", "abdeckung_huellen"]].mean()
    print(mean.sort_index(ascending=[False, True]).round(3).to_string())


if __name__ == "__main__":
    main()
