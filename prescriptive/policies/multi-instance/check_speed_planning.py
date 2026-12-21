"""
Lohnt sich Vorausplanung, wenn die Dauer vom Mitarbeiter abhängt? Nachspiel der Aufgaben aus check_scarcity.py („billigster Freier“).

Dauer einer Aufgabe bei Mitarbeiter r: tatsächliche Dauer, umgerechnet mit den Tempofaktoren aus dem echten Log (check_employee_speed.py).
Verglichen werden drei Sofortregeln, die niemanden planen, und das Optimum bei bekannter Zukunft zu den Startzeiten der besten Sofortregel
(niemand wartet länger; BILP mit eigener Dauer je Mitarbeiter, auf 0,1 % genau oder nach 10 min je Block die beste Lösung, dann steht
der größte verbliebene Abstand in abstand_*):
- billigster: kleinster Stundensatz        - schnellster: kleinster Tempofaktor
- günstigster: kleinster Stundensatz x Tempofaktor, also die kleinsten erwarteten Kosten

--execute: Plan, der alle künftigen Aufgaben und ihre Startzeiten kennt, aber nur die mittlere Dauer je Tätigkeit. Er wird im Nachspiel
ausgeführt: Ist der Geplante gerade nicht frei, gilt die Sofortregel „günstigster“.

--rolling: bei jeder neuen Aufgabe neu geplant, alle Aufgaben der nächsten 30 min bekannt (Startzeit und Tätigkeit). Wie lange jemand dabei
als belegt gilt, sagt die Angabe dahinter: mittel (mittlere Dauer je Tätigkeit), median (typische Dauer, bei laufenden Aufgaben die typische
Restdauer), genau (exakte Dauer jeder Aufgabe, auch in den Kosten; nur zur Kontrolle, kann niemand wissen). Nur die aktuelle Aufgabe wird danach vergeben. Wartende Aufgaben gehen wie bei der Sofortregel an den günstigsten Freien.

--split: Gegenprobe. Gewählt wird mit den Tempofaktoren der ersten Hälfte des Logs, abgerechnet mit denen der zweiten.
Aufgaben über 2 h bleiben weg (0,3 %); sie würden im BILP mehrere Tage verketten.

Aufruf aus multi-instance/, je Seed und Personalstufe, danach die Übersicht:
    ../../../process-simulation-engine/.venv/bin/python -W ignore check_speed_planning.py --seed 0 --share 1.0 --out results/tempo
    ../../../process-simulation-engine/.venv/bin/python -W ignore check_speed_planning.py --report --out results/tempo
"""
import argparse
import heapq
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]
HOUR, DAY, LIMIT = 3600.0, 86400.0, 2.0  # LIMIT: längste Aufgabe in Stunden


def replay(tasks, resources, speed, score, plan=None, choose=None):
    """
    tasks: [(Tätigkeit, bereit ab, Dauer in s bei Faktor 1)]. Wartende der Reihe nach. plan: je Aufgabe der geplante Mitarbeiter, gilt,
    wenn er frei ist. choose(Nummer, jetzt, Freie, Belegte mit Beginn und Tätigkeit): eigene Wahl für neue Aufgaben. Ergebnis je Aufgabe: Start, Dauer, Mitarbeiter.
    """
    skilled = {a: set(resources.eligible(a)) for a in {a for a, _, _ in tasks}}
    events, busy, waiting, retry, result = [(since, 1, k) for k, (_, since, _) in enumerate(tasks)], {}, [], None, [None] * len(tasks)
    heapq.heapify(events)
    while events:
        now, kind, value = heapq.heappop(events)
        if kind == 0:
            busy.pop(value)
        elif kind == 1:
            waiting.append(value)
        else:
            retry = None
        duty = resources.engine._on_duty_at(now)
        for k in [value] if kind == 1 else list(waiting):
            activity, _, base = tasks[k]
            free = [r for r in skilled[activity] & duty if r not in busy]
            if free:
                if choose is not None and kind == 1 and len(free) > 1:
                    r = choose(k, now, free, busy)
                else:
                    r = plan[k] if plan is not None and plan[k] in free else min(free, key=lambda r: (score(activity, r), r))
                length = base * speed(activity, r)
                busy[r] = (now, activity, now + length)
                waiting.remove(k)
                heapq.heappush(events, (now + length, 0, r))
                result[k] = (now, length, r)
        if waiting and retry is None:
            retry = (now // HOUR + 1) * HOUR
            heapq.heappush(events, (retry, 2, None))
    return result


def optimum(tasks, played, resources, rates, believed, speed):
    """
    Billigste Besetzung zu den Startzeiten von played, Dauer je Mitarbeiter verschieden; getrennt an Momenten ohne laufende Aufgabe.
    Belegt und abgerechnet wird mit den tatsächlichen Dauern (speed), die Plankosten rechnen mit den Faktoren believed.
    """
    from batch_allocation import bilp
    from batch_allocation.contracts import FORECAST, DemandItem
    order = sorted(range(len(tasks)), key=lambda k: played[k][0])
    blocks, latest = [], -np.inf
    for k in order:
        activity, _, base = tasks[k]
        start = played[k][0]
        options = {r: base * speed(activity, r) for r in resources.on_duty(activity, start)}
        if start >= latest:
            blocks.append([])
        latest = max(latest, start + max(options.values()))
        blocks[-1].append((DemandItem((str(k), activity, 1), FORECAST, 100, start, start, 0.0), options, k))
    total, worst = 0.0, 0.0
    for block in blocks:
        model = bilp.Model()
        variables = {(i, r): model.variable(True) for i, (_, options, _) in enumerate(block) for r in options}
        for r in {r for _, options, _ in block for r in options}:
            mine = [replace(item, end=item.start + max(options.get(r, 0.0), 1e-3)) for item, options, _ in block]
            bilp.add_capacity(model, mine, [[r] if r in options else [] for _, options, _ in block], {key: v for key, v in variables.items() if key[1] == r})
        for i, (_, options, _) in enumerate(block):
            model.add([(variables[(i, r)], 1.0) for r in options], 1.0, 1.0)
        price = []
        for i, r in variables:
            activity, _, base = tasks[block[i][2]]
            price.append(base * believed(activity, r) / HOUR * rates[r])
        result = model.minimize(np.array(price), 600, 1e-3)
        if result.x is None:
            raise RuntimeError(f"Block mit {len(block)} Aufgaben: {result.message}")
        worst = max(worst, result.mip_gap or 0.0)
        for (i, r), column in variables.items():
            if result.x[column] > 0.5:
                activity, _, base = tasks[block[i][2]]
                total += base * speed(activity, r) / HOUR * rates[r]
    return total, worst


class Rolling:
    """Plant bei jeder neuen Aufgabe die nächsten 30 min neu (Ankünfte bekannt) und gibt den Mitarbeiter für sie zurück."""

    def __init__(self, tasks, resources, rates, believed, speed, mode, horizon=1800.0):
        self.tasks, self.resources, self.rates, self.horizon, self.mode = tasks, resources, rates, horizon, mode
        self.believed, self.speed = believed, speed
        groups = pd.DataFrame(tasks, columns=["activity", "since", "base"]).groupby("activity")["base"]
        self.average, self.sorted = groups.mean(), {a: np.sort(g.to_numpy()) for a, g in groups}
        self.solved = self.changed = 0

    def length(self, k, r):
        """Dauer für die Plankosten."""
        activity, _, base = self.tasks[k]
        return (base if self.mode == "genau" else self.average[activity]) * self.believed(activity, r)

    def occupied(self, k, r):
        """Dauer, für die r als belegt gilt."""
        activity, _, base = self.tasks[k]
        if self.mode == "genau":
            return base * self.speed(activity, r)
        return (self.average[activity] if self.mode == "mittel" else float(np.median(self.sorted[activity]))) * self.believed(activity, r)

    def until(self, r, now, start, activity, end):
        """Bis wann r mit seiner laufenden Aufgabe noch belegt ist."""
        if self.mode == "genau":
            return end
        factor = self.believed(activity, r)
        if self.mode == "mittel":  # wer länger braucht als im Mittel, gilt noch für eine halbe mittlere Dauer als belegt
            return max(start + self.average[activity] * factor, now + 0.5 * self.average[activity] * factor)
        passed, known = (now - start) / factor, self.sorted[activity]
        longer = known[np.searchsorted(known, passed, side="right"):]
        return start + factor * float(np.median(longer)) if len(longer) else now + 60.0

    def __call__(self, k, now, free, busy):
        from batch_allocation import bilp
        from batch_allocation.contracts import FORECAST, DemandItem
        activity = self.tasks[k][0]
        price = lambda n, r: self.length(n, r) / HOUR * self.rates[r]
        best = min(free, key=lambda r: (price(k, r), r))
        until = {r: self.until(r, now, *job) for r, job in busy.items()}
        block, n = [(k, activity, now, free)], k + 1
        while n < len(self.tasks) and self.tasks[n][1] < now + self.horizon:
            a, since, _ = self.tasks[n]
            options = [r for r in self.resources.on_duty(a, since) if until.get(r, 0.0) <= since]
            if options:
                block.append((n, a, since, options))
            n += 1
        if not any(best in options and since < now + self.occupied(k, best) for _, _, since, options in block[1:]):
            return best  # niemand sonst braucht ihn, bevor er wieder frei ist
        model, mine, cost = bilp.Model(), {}, []
        for i, (number, a, since, options) in enumerate(block):
            row = []
            for r in options:
                column = model.variable(True)
                cost.append(price(number, r))
                row.append((column, 1.0))
                mine.setdefault(r, []).append((DemandItem((str(number), a, 1), FORECAST, 100, since, since + max(self.occupied(number, r), 1e-3), 0.0), column))
            model.add(row, 1.0 if i == 0 else 0.0, 1.0)
        for r, jobs in mine.items():
            bilp.add_capacity(model, [item for item, _ in jobs], [[r]] * len(jobs), {(i, r): column for i, (_, column) in enumerate(jobs)})
        cost = np.array(cost)
        result = model.minimize(cost - 2 * cost.max(), 10, 1e-4)
        self.solved += 1
        if result.x is None:
            return best
        chosen = free[int(np.argmax(result.x[:len(free)]))]
        self.changed += chosen != best
        return chosen


def expected_plan(tasks, played, resources, rates, believed):
    """Wie optimum, aber überall nur mit der mittleren Dauer je Tätigkeit. Passt nicht alles, bleiben Aufgaben ohne Plan (teuer bestraft)."""
    from batch_allocation import bilp
    from batch_allocation.contracts import FORECAST, DemandItem
    average = pd.DataFrame(tasks, columns=["activity", "since", "base"]).groupby("activity")["base"].mean()
    blocks, latest, plan = [], -np.inf, [None] * len(tasks)
    for k in sorted(range(len(tasks)), key=lambda k: played[k][0]):
        activity, start = tasks[k][0], played[k][0]
        options = {r: average[activity] * believed(activity, r) for r in resources.on_duty(activity, start)}
        if start >= latest:
            blocks.append([])
        latest = max(latest, start + max(options.values()))
        blocks[-1].append((DemandItem((str(k), activity, 1), FORECAST, 100, start, start, 0.0), options, k))
    worst = 0.0
    for block in blocks:
        model = bilp.Model()
        variables = {(i, r): model.variable(True) for i, (_, options, _) in enumerate(block) for r in options}
        for r in {r for _, options, _ in block for r in options}:
            mine = [replace(item, end=item.start + max(options.get(r, 0.0), 1e-3)) for item, options, _ in block]
            bilp.add_capacity(model, mine, [[r] if r in options else [] for _, options, _ in block], {key: v for key, v in variables.items() if key[1] == r})
        for i, (_, options, _) in enumerate(block):
            model.add([(variables[(i, r)], 1.0) for r in options], 0.0, 1.0)
        # Kosten minus Strafe: eine geplante Aufgabe lohnt sich immer
        price = np.array([block[i][1][r] / HOUR * rates[r] for i, r in variables])
        result = model.minimize(price - 2 * price.max(), 600, 1e-5)
        if result.x is None:
            raise RuntimeError(f"Block mit {len(block)} Aufgaben: {result.message}")
        worst = max(worst, result.mip_gap or 0.0)
        for (i, r), column in variables.items():
            if result.x[column] > 0.5:
                plan[block[i][2]] = r
    return plan, worst


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--share", type=float, default=1.0)
    parser.add_argument("--split", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--rolling", choices=["mittel", "median", "genau"])
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    out, seed, share = args.out.resolve(), args.seed, args.share
    if args.report:
        for name in ("planung", "gegenprobe", "ausgefuehrt", "ausgefuehrt-gegenprobe", *(f"rollierend-{m}{g}" for m in ("mittel", "median", "genau") for g in ("", "-gegenprobe"))):
            if not list(out.glob(f"{name}_*.json")):
                continue
            table = pd.DataFrame([json.loads(f.read_text()) for f in sorted(out.glob(f"{name}_*.json"))]).sort_values(["personal", "seed"], ascending=[False, True])
            table.to_csv(out / f"{name}.csv", index=False)
            with pd.option_context("display.width", 250, "display.max_columns", 40):
                table = table.drop(columns=[c for c in table if c.endswith("mittlere_dauer") or c == "aufgaben_kennen"])  # verworfene Fassung
                print(f"== {name}\n" + table[["personal", "seed", *[c for c in table if c.endswith("_kennen")]]].round(3).to_string(index=False))
                print(table.groupby("personal").mean().sort_index(ascending=False).T.round(3).to_string())
        return
    factors = pd.read_csv(out / "echt_mitarbeiter.csv")
    print("Tempofaktoren:", factors["faktor"].describe(percentiles=[0.1, 0.5, 0.9]).round(2).to_dict())
    kind = f"rollierend-{args.rolling}" if args.rolling else "ausgefuehrt" if args.execute else ""
    kind = (kind + "-gegenprobe" if args.split else kind) if kind else "gegenprobe" if args.split else "planung"
    target = out / f"{kind}_{round(100 * share)}_seed{seed}.json"
    if target.exists():
        return
    columns = ("faktor_frueh", "faktor_spaet") if args.split else ("faktor", "faktor")
    # Ohne Schätzung aus der ersten Hälfte gilt jemand als durchschnittlich; die Abrechnung nimmt dann den Faktor aus dem ganzen Log
    guess = {(a, r): max(f, 0.2) for a, r, f in factors[["taetigkeit", "mitarbeiter", columns[0]]].dropna().itertuples(index=False)}
    truth = {(a, r): max(f, 0.2) for a, r, f in factors.assign(x=factors[columns[1]].fillna(factors["faktor"]))[["taetigkeit", "mitarbeiter", "x"]].itertuples(index=False)}
    believed = lambda activity, r: guess.get((activity, r), 1.0)
    speed = lambda activity, r: truth.get((activity, r), 1.0)

    import tensorflow as tf
    tf.config.set_visible_devices([], "GPU")
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    from preprocessing import preprocess
    from simulation.case_engine_lifecycle_aware import build_engine, to_seconds
    from simulation.dataset_simulator import model_folder
    from batch_allocation.adapter import Resources
    from batch_allocation.config import load_config
    from batch_allocation.rates import load_rates
    from batch_allocation.sessions import WORK_PREFIX
    from check_scarcity import CASES, FIRST, LAST
    from staffing import duty_table, keep_share, restrict
    log, rates = preprocess("bpic17", load_dataset("bpic17")[0], verbose=False), load_rates(load_config().rates_path)
    engine = build_engine(log, CASES, seed, model_folder("bpic17"), allocation="learned", dataset="bpic17", permissions="ordinor")
    resources, begin = Resources(engine), to_seconds(engine.arrival_timestamps[0]) // DAY * DAY
    activities = [a for a in log["concept:name"].unique() if a.startswith(WORK_PREFIX) and resources.eligible(a)]
    if share < 1:
        restrict(engine, keep_share(duty_table(engine, resources, activities, rates, begin, begin + 75 * DAY), share)[0])
    s = pd.read_pickle(FOLDER / f"results/knappheit/personal{round(100 * share)}_billigster_seed{seed}.pkl")
    s = s[(s["since"] >= begin + FIRST * DAY) & (s["since"] < begin + LAST * DAY)].sort_values("since")
    kept = s[s["h"] <= LIMIT]
    tasks = [(a, since, h * HOUR / speed(a, r)) for a, since, h, r in kept[["activity", "since", "h", "resource"]].itertuples(index=False)]
    rules = {"billigster": lambda a, r: rates[r], "schnellster": believed, "günstigster": lambda a, r: rates[r] * believed(a, r)}
    played = {name: replay(tasks, resources, speed, score) for name, score in rules.items()}
    row = {"seed": seed, "personal": share, "aufgaben": len(tasks), "weggelassen": len(s) - len(kept)}
    for name, result in played.items():
        row[f"kosten_{name}"] = sum(length / HOUR * rates[r] for _, length, r in result)
        row[f"arbeit_h_{name}"] = sum(length for _, length, _ in result) / HOUR
        row[f"warten_h_{name}"] = float(np.mean([start - task[1] for task, (start, _, _) in zip(tasks, result)])) / HOUR
    row["tempo_kennen"] = 1 - row["kosten_günstigster"] / row["kosten_billigster"]
    if args.rolling:
        planner = Rolling(tasks, resources, rates, believed, speed, args.rolling)
        done = replay(tasks, resources, speed, rules["günstigster"], choose=planner)
        row["kosten_rollierend"] = sum(length / HOUR * rates[r] for _, length, r in done)
        row["warten_h_rollierend"] = float(np.mean([start - task[1] for task, (start, _, _) in zip(tasks, done)])) / HOUR
        row["anteil_geloest"], row["anteil_anders"] = planner.solved / len(tasks), planner.changed / len(tasks)
        row["rollierend_kennen"] = 1 - row["kosten_rollierend"] / row["kosten_günstigster"]
    elif args.execute:
        plan, row["abstand_plan"] = expected_plan(tasks, played["günstigster"], resources, rates, believed)
        done = replay(tasks, resources, speed, rules["günstigster"], plan)
        row["kosten_plan"] = sum(length / HOUR * rates[r] for _, length, r in done)
        row["warten_h_plan"] = float(np.mean([start - task[1] for task, (start, _, _) in zip(tasks, done)])) / HOUR
        row["plan_befolgt"] = float(np.mean([r == p for (_, _, r), p in zip(done, plan)]))
        row["plan_kennen"] = 1 - row["kosten_plan"] / row["kosten_günstigster"]
    else:
        row["kosten_optimum"], row["abstand_optimum"] = optimum(tasks, played["günstigster"], resources, rates, believed, speed)
        row["zukunft_kennen"] = 1 - row["kosten_optimum"] / row["kosten_günstigster"]
    target.write_text(json.dumps(row, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
