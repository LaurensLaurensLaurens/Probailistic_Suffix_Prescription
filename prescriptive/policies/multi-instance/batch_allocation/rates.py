"""
Stundensätze je Mitarbeiter in €/h. Für BPIC17 gibt es keine echten Sätze: rates_bpic17.yaml enthält KÜNSTLICHE, feste Sätze in
drei Stufen, zufällig und ohne Bezug zu Erfahrung oder Tätigkeit vergeben (Nutzer, 12.12.2026). Ergebnisse in € sind deshalb nur
Vergleiche unter dieser Annahme.

Neu erzeugen: python -m batch_allocation.rates (aus multi-instance/, überschreibt nichts)
"""
import math
from pathlib import Path

import numpy as np
import yaml

TIERS, SEED = (40.0, 55.0, 70.0), 2017


def synthetic_rates(resources, tiers=TIERS, seed=SEED):
    """Gleich große Stufen, zufällig auf die Mitarbeiter verteilt."""
    resources = sorted(set(resources))
    levels = np.array([tiers[k % len(tiers)] for k in range(len(resources))])
    return {r: float(x) for r, x in zip(resources, np.random.default_rng(seed).permutation(levels))}


def load_rates(path, required=()):
    """Alle Sätze müssen vorhanden, endlich und nicht negativ sein; fehlende gelten nie als 0."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    rates = {}
    for resource, value in data["eur_per_hour"].items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"Stundensatz von {resource} ist ungültig: {value!r}")
        rates[str(resource)] = float(value)
    missing = sorted(set(required) - set(rates))
    if missing:
        raise ValueError(f"Stundensatz fehlt für: {', '.join(missing)}")
    return rates


def write_rates(path, resources):
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    body = {"hinweis": "KÜNSTLICHE Stundensätze, keine echten Kosten der Bank; drei feste Stufen, zufällig vergeben",
            "waehrung": "EUR", "stufen": list(TIERS), "seed": SEED, "eur_per_hour": synthetic_rates(resources)}
    path.write_text(yaml.safe_dump(body, allow_unicode=True, sort_keys=False), encoding="utf-8")


if __name__ == "__main__":
    from batch_allocation.config import PROJECT, load_config
    import sys
    sys.path.insert(0, str(PROJECT))
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    from resources.datasets import system_users
    target = load_config().rates_path
    log, _, _ = load_dataset("bpic17")
    staff = set(log["org:resource"].dropna().astype(str)) - set(map(str, system_users("bpic17", log)))
    write_rates(target, staff)
    print(f"{len(staff)} Mitarbeiter -> {target}")
