"""
Das BILP: je Session genau ein Mitarbeiter, kein Mitarbeiter in zwei überlappenden Hüllen verschiedener Fälle, Kosten = mittlere
Dauer x Stundensatz. Solver: HiGHS über scipy.optimize.milp.

Die paarweise Regel x[i,r] + x[j,r] <= 1 steht hier je Zeitpunkt statt je Paar: unter allen Hüllen, die einen Zeitpunkt enthalten,
darf r höchstens einen Fall bedienen. Das ist dasselbe (überlappende Intervalle haben einen gemeinsamen Zeitpunkt), hat aber viel
weniger Zeilen und eine schärfere Relaxation. Die Belegung von r wird dabei fortgeschrieben (Belegung vorher - beendete + begonnene
Hüllen); so steht jede Hülle nur zweimal in den Zeilen statt an jedem Zeitpunkt, an dem sie offen ist. Hüllen desselben Falls
schließen einander nicht aus.

Erst das harte Modell. Ist es unlösbar: 1. möglichst viele Sessions abdecken (bekannte Anfragen vor Prognosen), 2. mit dieser
Abdeckung die Kosten minimieren. Laufende Bindungen sind fest; die auslösende Anfrage muss zugeordnet werden, wenn jemand frei ist.
"""
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

from batch_allocation.contracts import REQUESTED, RUNNING

HARD, LEXICOGRAPHIC, EMPTY, NO_SOLUTION = "hart", "lexikografisch", "leer", "ohne Lösung"


@dataclass
class Solution:
    mode: str
    proven_optimal: bool
    assignments: Dict[tuple, str]
    uncovered: List[tuple]
    cost: float
    runtime: float
    gap: Optional[float] = None
    infeasible: bool = False  # das harte Modell ist bewiesen unlösbar
    size: Dict[str, int] = field(default_factory=dict)


def conflict(a, b):
    """Halboffene Hüllen verschiedener Fälle, die sich überschneiden."""
    return a.case_id != b.case_id and max(a.start, b.start) < min(a.end, b.end)


def cliques(items):
    """Maximale Mengen gleichzeitig offener Hüllen (Indizes). Enden zählen vor Starts: [0,2) und [2,4) treffen sich nicht."""
    points = sorted([(item.end, 0, i) for i, item in enumerate(items)] + [(item.start, 1, i) for i, item in enumerate(items)])
    active, grown, result = set(), False, []
    for _, opens, i in points:
        if opens:
            active.add(i)
            grown = True
        else:
            if grown:
                result.append(frozenset(active))
                grown = False
            active.discard(i)
    return result


def case_jobs(members):
    """Zerlegt die Hüllen eines Falls in Abschnitte: (Beginn, Ende, offene Hüllen). members: [(Nummer, Item)]."""
    if len(members) == 1:
        (i, item), = members
        return [(item.start, item.end, (i,))]
    points = sorted({t for _, item in members for t in (item.start, item.end)})
    jobs = [(a, b, tuple(i for i, item in members if item.start <= a and item.end >= b)) for a, b in zip(points, points[1:])]
    return [job for job in jobs if job[2]]


class Model:
    """Spalten und Zeilen eines linearen Modells mit Variablen in [0, 1]."""

    def __init__(self):
        self.integral, self.data, self.row, self.column, self.low, self.high = [], [], [], [], [], []

    def variable(self, integral):
        self.integral.append(integral)
        return len(self.integral) - 1

    def add(self, entries, low, high):
        for column, value in entries:
            self.data.append(value), self.row.append(len(self.low)), self.column.append(column)
        self.low.append(low), self.high.append(high)

    def minimize(self, cost, seconds, gap):
        n = len(self.integral)
        matrix = coo_matrix((self.data, (self.row, self.column)), shape=(len(self.low), n)).tocsr()
        return milp(np.concatenate([cost, np.zeros(n - len(cost))]), constraints=LinearConstraint(matrix, self.low, self.high),
                    integrality=np.array(self.integral, dtype=int), bounds=Bounds(0, 1), options={"time_limit": seconds, "mip_rel_gap": gap})


def add_capacity(model, free, allowed, variables):
    """Je Mitarbeiter zu jedem Zeitpunkt höchstens ein Fall. Überlappende Hüllen eines Falls zählen gemeinsam (Maximum)."""
    for r in sorted({r for options in allowed for r in options}):
        cases = defaultdict(list)
        for i, item in enumerate(free):
            if (i, r) in variables:
                cases[item.case_id].append((i, item))
        if len(cases) < 2:
            continue
        jobs = []
        for members in cases.values():
            shared = {}
            for start, end, group in case_jobs(members):
                if len(group) == 1:
                    column = variables[(group[0], r)]
                elif group in shared:
                    column = shared[group]
                else:
                    column = shared[group] = model.variable(False)
                    for i in group:
                        model.add([(variables[(i, r)], 1.0), (column, -1.0)], -np.inf, 0.0)
                jobs.append((start, end, column))
        # Belegung an jedem Zeitpunkt, an dem nach einem Beginn wieder eine Hülle endet (Enden zählen vor Starts)
        points = sorted([(end, 0, column) for _, end, column in jobs] + [(start, 1, column) for start, _, column in jobs])
        before, change, grown = None, defaultdict(float), False
        for _, opens, column in points:
            if not opens and grown:
                load = model.variable(False)
                entries = [(load, -1.0)] + [(c, v) for c, v in change.items() if v] + ([] if before is None else [(before, 1.0)])
                model.add(entries, 0.0, 0.0)
                before, change, grown = load, defaultdict(float), False
            change[column] += 1.0 if opens else -1.0
            grown = grown or bool(opens)


def solve(items, rates, seconds=60.0, mip_rel_gap=1e-6, tie_break=1e-7, trigger=None):
    """items: DemandItem mit eligible (laufende: fixed_resource); trigger: Schlüssel der auslösenden Anfrage."""
    started = time.perf_counter()
    fixed = [item for item in items if item.kind == RUNNING]
    free = [item for item in items if item.kind != RUNNING]
    assignments = {item.key: item.fixed_resource for item in fixed}
    if not free:
        return Solution(EMPTY, True, assignments, [], 0.0, time.perf_counter() - started)
    blocked = defaultdict(list)
    for item in fixed:
        blocked[item.fixed_resource].append(item)
    allowed = [[r for r in item.eligible if not any(conflict(item, other) for other in blocked[r])] for item in free]
    rank = {r: k for k, r in enumerate(sorted({r for options in allowed for r in options}))}
    variables = {(i, r): None for i, options in enumerate(allowed) for r in options}
    for number, key in enumerate(variables):
        variables[key] = number
    n_x = len(variables)
    cost = np.array([free[i].mean_hours * rates[r] for i, r in variables]) if n_x else np.zeros(0)
    tie = np.array([tie_break * rank[r] for _, r in variables]) if n_x else np.zeros(0)

    def build():
        model = Model()
        for _ in variables:
            model.variable(True)
        add_capacity(model, free, allowed, variables)
        return model

    n_u = len(free)
    once = [[(variables[(i, r)], 1.0) for r in allowed[i]] for i in range(n_u)]
    model = build()
    size = {"sessions": n_u, "laufend": len(fixed), "variablen": len(model.integral), "kapazitaetszeilen": len(model.low), "ohne_kandidat": sum(not o for o in allowed)}

    def finish(x, mode, optimal, gap, infeasible):
        chosen = {free[i].key: r for (i, r), k in variables.items() if x[k] > 0.5}
        missing = [item.key for item in free if item.key not in chosen]
        total = float(sum(cost[k] for k in variables.values() if x[k] > 0.5))
        return Solution(mode, optimal, {**assignments, **chosen}, missing, total, time.perf_counter() - started, gap, infeasible, size)

    infeasible = size["ohne_kandidat"] > 0
    if not infeasible:
        for row in once:
            model.add(row, 1.0, 1.0)
        result = model.minimize(cost + tie, seconds, mip_rel_gap)
        if result.x is not None:
            return finish(result.x, HARD, result.status == 0, result.mip_gap, False)
        if result.status != 2:  # Zeitlimit ohne zulässige Lösung: nichts bewiesen, der Aufrufer braucht einen sicheren Ersatz
            return Solution(NO_SOLUTION, False, assignments, [item.key for item in free], float("nan"), time.perf_counter() - started, None, False, size)
        infeasible = True
        model = build()
    if not variables:
        return finish([], LEXICOGRAPHIC, True, None, infeasible)

    # Lexikografisch: jede Session höchstens einmal, 1. gewichtete Abdeckung maximieren, 2. bei gleicher Abdeckung Kosten minimieren
    weight = [n_u + 1.0 if item.kind == REQUESTED else 1.0 for item in free]  # eine Anfrage wiegt mehr als alle Prognosen
    for i, row in enumerate(once):
        if row:
            model.add(row, 1.0 if free[i].key == trigger else 0.0, 1.0)
    value = np.array([weight[i] for i, _ in variables])
    exact = 0.9 / sum(weight)  # die Abdeckung ist ganzzahlig: ein Abstand unter 1 beweist das Optimum
    first = model.minimize(-value, seconds, exact)
    if first.x is None:
        return Solution(NO_SOLUTION, False, assignments, [item.key for item in free], float("nan"), time.perf_counter() - started, None, infeasible, size)
    best = float(value @ np.round(first.x[:len(value)]))
    model.add(list(enumerate(value)), best - 0.5, np.inf)
    second = model.minimize(cost + tie, seconds, mip_rel_gap)
    if second.x is None:
        return finish(first.x, LEXICOGRAPHIC, False, None, infeasible)
    return finish(second.x, LEXICOGRAPHIC, first.status == 0 and second.status == 0, second.mip_gap, infeasible)
