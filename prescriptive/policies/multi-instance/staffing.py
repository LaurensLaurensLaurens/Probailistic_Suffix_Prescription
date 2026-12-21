"""
Weniger Mitarbeiter im laufenden Engine-Objekt, ohne eine Datei des Simulators zu ändern: Wer nicht zur Auswahl gehört, steht nie im
Dienstplan. Berechtigungen, Ankünfte und Dienstzeiten der übrigen bleiben gleich.
"""
import numpy as np
import pandas as pd

HOUR = 3600.0


def duty_table(engine, resources, activities, rates, begin, end):
    """Je Mitarbeiter: Dienststunden in [begin, end), dazu Spalten für Tätigkeiten und Lohnstufen."""
    eligible = {a: set(resources.eligible(a)) for a in activities}
    staff = set().union(*eligible.values())
    hours = pd.Series([r for h in range(int(begin // HOUR), int(end // HOUR)) for r in engine._on_duty_at(h * HOUR) if r in staff]).value_counts()
    table = pd.DataFrame({"stunden": hours}).sort_index()
    for a, members in eligible.items():
        table[a] = table["stunden"] * table.index.isin(members)
    for tier in sorted(set(rates.values())):
        table[f"{tier:g} €"] = table["stunden"] * (table.index.map(rates) == tier)
    return table


def keep_share(table, share, seed=2017, draws=20000):
    """
    Zufällige Auswahl mit dem Anteil share der Mitarbeiter, die je Tätigkeit und Lohnstufe möglichst genau diesen Anteil der Dienststunden
    behält (beste von draws Auswahlen). So wird das Team kleiner, aber nicht anders zusammengesetzt.
    """
    if share >= 1:
        return list(table.index), 0.0
    rng, count = np.random.default_rng(seed), int(round(share * len(table)))
    values = table.to_numpy(dtype=float)
    total = values.sum(axis=0)
    best, chosen = np.inf, None
    for _ in range(draws):
        pick = rng.permutation(len(table))[:count]
        error = np.abs(values[pick].sum(axis=0) / total - share).max()
        if error < best:
            best, chosen = error, pick
    return sorted(table.index[chosen]), float(best)


def restrict(engine, keep):
    """Nur keep (und die Systemnutzer) stehen noch im Dienstplan."""
    keep = set(keep) | set(engine.system_users)
    engine.allocator.availability.resources = [r for r in engine.allocator.availability.resources if r in keep]
    engine._on_duty.clear()
