"""
Zwei Rechnungen zu einem fertigen Lauf von measure_coverage.py, ohne neue Simulation:

1. Was kann eine bessere Zuteilung höchstens sparen? Alle tatsächlichen Anfragen ab dem ersten Plan werden mit ihren Zeiten und Dauern
   nachgespielt, auch mit dem Optimum bei bekannter Zukunft. Untergrenze: immer der billigste Geeignete im Dienst, auch wenn er belegt
   ist; billiger kann keine Policy sein, die sofort zuteilt. Annahme: Die Dauer hängt nicht vom Mitarbeiter ab (so rechnet auch das BILP).
2. Würde eine Arbeitszeitgrenze statt der Hüllen-Regel die Karte füllen? Je Session ein Mitarbeiter, der irgendwann zwischen P10 und P90
   des Starts im Dienst ist; je Mitarbeiter und Tag höchstens seine Dienststunden an erwarteter Arbeit (LP, also eine Obergrenze).

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -W ignore check_potential.py results/abdeckung_seed0
"""
import heapq
import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

FOLDER = Path(__file__).resolve().parent
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]
HOUR, DAY = 3600.0, 86400.0


def replay(requests, resources, rates, choose):
    """Spielt die Anfragen nach; choose(Kandidaten) wählt unter den freien Geeigneten. Ohne Freien: billigster im Dienst, gezählt."""
    busy, ends, cost, without = set(), [], 0.0, 0
    for activity, start, end in requests:
        while ends and ends[0][0] <= start:
            busy.discard(heapq.heappop(ends)[1])
        duty = resources.on_duty(activity, start)
        free = [r for r in duty if r not in busy]
        if not free:
            without += 1
        else:
            r = choose(free)
            busy.add(r)
            heapq.heappush(ends, (end, r))
        cost += (end - start) / HOUR * (rates[r] if free else min(rates[x] for x in duty))
    return cost, without


def clairvoyant(part, resources, rates):
    """Optimum bei bekannter Zukunft: dasselbe BILP mit den tatsächlichen Zeiten, getrennt an jedem Moment ohne laufende Session."""
    from batch_allocation import bilp
    from batch_allocation.contracts import FORECAST, DemandItem
    blocks, latest = [[]], -np.inf
    for case, activity, occurrence, start, end in part[["case", "activity", "occurrence", "start", "end"]].itertuples(index=False):
        if start >= latest:
            blocks.append([])
        latest = max(latest, end)
        blocks[-1].append(DemandItem((case, activity, occurrence), FORECAST, 100, start, end, (end - start) / HOUR, eligible=resources.on_duty(activity, start)))
    cost, without = 0.0, 0
    for items in filter(None, blocks):
        solution = bilp.solve(items, rates)
        if not solution.proven_optimal:
            raise RuntimeError(f"Block mit {len(items)} Sessions nicht bewiesen optimal")
        missing = set(solution.uncovered)
        without += len(missing)
        cost += solution.cost + sum(i.mean_hours * min(rates[r] for r in i.eligible) for i in items if i.key in missing)
    return cost, without


def allocation_table(part, dropped, longest, resources, rates, seed):
    requests = list(part[["activity", "start", "end"]].itertuples(index=False, name=None))
    length = (part["end"] - part["start"]).to_numpy() / HOUR
    bound = sum(h * min(rates[r] for r in resources.on_duty(a, s)) for h, (a, s, _) in zip(length, requests))
    rng = np.random.default_rng(seed)
    costs = {"Bank (tatsächliche Zuteilung)": (float(length @ part["resource"].map(rates).to_numpy()), 0),
             "zufälliger Freier": replay(requests, resources, rates, lambda free: free[rng.integers(len(free))]),
             "billigster Freier": replay(requests, resources, rates, lambda free: min(free, key=lambda r: (rates[r], r))),
             **({"Optimum bei bekannter Zukunft": clairvoyant(part, resources, rates)} if longest <= 12 else {}),
             "Untergrenze (Belegung ignoriert)": (bound, 0)}
    limit = "alle Sessions" if np.isinf(longest) else f"Sessions bis {longest} h"
    return [f"**{limit}:** {len(part)} Anfragen, {length.sum():.0f} h Arbeit, {dropped} weggelassen", "",
            "| Zuteilung | Kosten € | über Untergrenze | ohne Freien |", "| --- | --- | --- | --- |",
            *(f"| {name} | {cost:,.0f} | {cost / bound - 1:+.2%} | {without} |" for name, (cost, without) in costs.items()), ""]


def load_limited(plan, resources, factor=1.0, shrink=1.0):
    """Anteil der Sessions, die mit einer Grenze der Arbeitszeit je Mitarbeiter und Tag höchstens besetzbar sind (LP)."""
    from batch_allocation.contracts import RUNNING
    free = [i for i in plan["items"] if i.kind != RUNNING]
    hours = defaultdict(set)  # (Mitarbeiter, Tag) -> Dienststunden ab jetzt
    options, any_duty = [], 0
    for item in free:
        found = set()
        last = max(item.start, item.start_p90 or item.start)
        for hour in range(int(item.start // HOUR), int(last // HOUR) + 1):
            for r in resources.on_duty(item.activity, hour * HOUR):
                found.add((r, hour * HOUR // DAY))
        any_duty += bool(found)
        options.append(found)
    for r, day in {pair for found in options for pair in found}:
        for hour in range(int(day * 24), int(day * 24) + 24):
            if hour >= int(plan["now"] // HOUR) and r in resources.engine._on_duty_at(hour * HOUR):
                hours[(r, day)].add(hour)
    columns = [(i, pair) for i, found in enumerate(options) for pair in found]
    rank = {pair: k for k, pair in enumerate(hours)}
    rows = [i for i, _ in columns] + [len(free) + rank[pair] for _, pair in columns]
    data = [1.0] * len(columns) + [free[i].mean_hours * shrink for i, _ in columns]
    matrix = coo_matrix((data, (rows, list(range(len(columns))) * 2)), shape=(len(free) + len(rank), len(columns))).tocsr()
    limit = [1.0] * len(free) + [factor * len(hours[pair]) for pair in rank]
    result = linprog(-np.ones(len(columns)), A_ub=matrix, b_ub=limit, bounds=(0, 1), method="highs")
    if result.status != 0:
        raise RuntimeError(result.message)
    return any_duty / len(free), -result.fun / len(free)


def main():
    folder = Path(sys.argv[1]).resolve()
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    plans = pickle.loads((folder / "plans.pkl").read_bytes())
    actual = pd.read_pickle(folder / "anfragen.pkl")

    import tensorflow as tf
    tf.config.set_visible_devices([], "GPU")
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    from preprocessing import preprocess
    from simulation.case_engine_lifecycle_aware import build_engine
    from simulation.dataset_simulator import model_folder
    from batch_allocation.adapter import Resources
    from batch_allocation.config import load_config
    from batch_allocation.rates import load_rates
    log = preprocess("bpic17", load_dataset("bpic17")[0], verbose=False)
    engine = build_engine(log, run["cases"], run["seed"], model_folder("bpic17"), allocation="learned", dataset="bpic17", permissions="ordinor")
    resources, rates = Resources(engine), load_rates(load_config().rates_path)

    actual = actual[[bool(resources.eligible(a)) for a in actual["activity"]]]
    # Nur der eingeschwungene Teil: vom ersten Plan bis eine Woche nach dem letzten
    part = actual[(actual["start"] >= plans[0]["now"] - 1e-3) & (actual["start"] < plans[-1]["now"] + 7 * DAY)]
    on_duty = np.array([r in resources.on_duty(a, s) for a, s, r in part[["activity", "start", "resource"]].itertuples(index=False)])
    part = part[on_duty]
    lines = [f"# Spielraum der Zuteilung ({folder.name})", "", f"Künstliche Stundensätze. {(~on_duty).sum()} Anfragen mit einem Mitarbeiter außerhalb des Dienstplans ausgelassen. "
             "Wenige extrem lange Sessions bestimmen sonst die Kosten, deshalb mehrere Höchstdauern.", ""]
    for longest in (np.inf, 12, 4, 1):
        kept = part[part["end"] - part["start"] <= longest * HOUR]
        lines += allocation_table(kept, len(part) - len(kept), longest, resources, rates, run["seed"])

    check = pd.read_csv(folder / "prognosen.csv")
    check = check[check["eingetreten"]]
    ratio = check["dauer_h"].mean() / check["dauer_prognose_h"].mean()
    rows = []
    for plan in plans:
        from batch_allocation.contracts import RUNNING
        mapped = {i.key for i in plan["items"] if i.kind != RUNNING}
        after = actual[actual["start"] >= plan["now"] - 1e-3]
        life = next((n for n, key in enumerate(zip(after["case"], after["activity"], after["occurrence"])) if key not in mapped), len(after))
        window, full = load_limited(plan, resources)
        rows.append({"am P10-Start jemand im Dienst": np.mean([bool(i.eligible) for i in plan["items"] if i.kind != RUNNING]), "im Startfenster P10–P90 jemand im Dienst": window,
                     "besetzbar mit Arbeitszeitgrenze": full, "besetzbar, Dauern auf tatsächliches Mittel verkleinert": load_limited(plan, resources, shrink=ratio)[1],
                     "Anfragen bis zur ersten, die nicht in der Karte steht": life})
    table = pd.DataFrame(rows)
    lines += ["", "# Arbeitszeitgrenze statt Hüllen-Regel", "", f"Verhältnis tatsächliche zu vorhergesagter Dauer: {ratio:.2f}", "", "| | Median | Min | Max |", "| --- | --- | --- | --- |"]
    lines += [f"| {c} | {table[c].median():.3g} | {table[c].min():.3g} | {table[c].max():.3g} |" for c in table]
    lines += ["", f"Mittelwert Anfragen bis zur ersten unbekannten: {table.iloc[:, -1].mean():.2f}"]
    (folder / "potenzial.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
