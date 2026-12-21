"""Woher kommen die extremen Restzeiten in den Laurens-1-Ziehungen? (2026-12-08, Nutzer: „ja“ zur Messung)

Befund vorher (befunde.md 2026-12-08 01:05/01:35): gezogene Restzeiten T bis 7 407 d (ep20), echte v5-Fälle höchstens 188 d.
Frage: lange Schleifen im Ereignispfad (Horizont 100 würde kappen) oder einzelne riesige Zeitabstände (Zeitvorhersage)?

Aufbau: ep20 mit Checkpoint, Katalog und Maskendesign (per_suffix) des Laufs online_200_ep20_q80_20261206_1228,
Horizont 512 wie dort. 10 Entscheidungen aus dessen Kalibrierung (2 je Punkt, Zufall Seed 20261208), alle Optionen, je
300 Suffixe (10 Masken × 30). Präfix aus calibration/events.pkl bis vor das beobachtete Options-Event. Je Suffix Aktivitäten
und Abstände werden gespeichert (ziehungen.pkl). Kontrolle: Median T der beobachteten Option gegen die gespeicherten Ziehungen.
Nur CPU. Aufruf im Ordner process-simulation-engine: .venv/bin/python <Pfad>/messung.py
"""
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
from pathlib import Path
import pickle
import sys
import time

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
RUN = ROOT/"prescriptive/policies/uncertainty_policy/results/online_200_ep20_q80_20261206_1228"
OUT = Path(__file__).resolve().parent
K, J, HORIZON, BLOCKS, WORKERS, SEED = 10, 30, 512, 5, 12, 20261208
sys.path[:0] = [str(ROOT), str(ROOT/"process-simulation-engine")]


def _init():
    global MODEL
    from prescriptive.policies.uncertainty_policy.sampler import _load
    MODEL = _load(str(RUN/"checkpoint"), str(RUN/"catalog.yaml"), K, "per_suffix")


def _job(args):
    import torch
    from interventions import option_token
    key, events, option, seed, begin, end = args
    torch.manual_seed(seed)
    MODEL._dropout_draw_slice = {"total_draws": K*J, "indices": list(range(begin, end))}
    try:
        drawn = MODEL.draw_cases([MODEL._encode(events)[:4]], end-begin, first=[option_token(option)],
                                 completion_steps=HORIZON)[0]
        ended = list(MODEL.last_draw_status["ended"][0])
    finally:
        MODEL.__dict__.pop("_dropout_draw_slice", None)
    return key, option, begin, [([x[0] for x in s], np.asarray([x[2] for x in s], dtype=float)) for s in drawn], ended


def prefix_before(case_events, record):
    """Events des Falls vor dem ersten beobachteten Options-Event ab dem Entscheidungszeitpunkt."""
    concept, _, life = record["observed_action"].partition("|")
    t = pd.Timestamp(record["time"], unit="s")
    ts = pd.to_datetime(case_events["time:timestamp"])
    hit = (ts >= t - pd.Timedelta(seconds=1)) & (case_events["concept:name"] == concept)
    if life:
        hit &= case_events["lifecycle:transition"] == life
    if not hit.any():
        return None
    position = int(np.argmax(hit.values))
    return case_events.iloc[:position].to_dict("records")


def main():
    collected = json.loads((RUN/"calibration/collected.json").read_text())
    records = [r for r in collected["records"] if r["variant"] != "__bank__"]
    index = collected["raw_index"]
    events = pd.read_pickle(RUN/"calibration/events.pkl")
    by_decision = {}
    for r in records:
        by_decision.setdefault(r["raw_index"], []).append(r)
    rng = np.random.default_rng(SEED)
    chosen = []
    for point in sorted({r["point"] for r in records}):
        keys = [k for k, rs in by_decision.items() if rs[0]["point"] == point]
        for k in rng.permutation(keys):
            if sum(1 for c in chosen if c[1] == point) == 2:
                break
            rs = by_decision[int(k)]
            case_events = events[events["case:concept:name"] == rs[0]["case"]]
            prefix = prefix_before(case_events, rs[0])
            if prefix:
                chosen.append((int(k), point, rs, prefix))
    stored = np.load(RUN/"calibration/collected.draws.npz")
    jobs = []
    for k, point, rs, prefix in chosen:
        seed = int(rng.integers(2**31-1))
        bounds = [(int(x[0]), int(x[-1])+1) for x in np.array_split(np.arange(K*J), BLOCKS)]
        for r in rs:
            jobs += [(k, prefix, r["variant"], seed, b, e) for b, e in bounds]
    start = time.time()
    print(f"{len(chosen)} Entscheidungen, {len(jobs)} Aufträge, {WORKERS} Prozesse", flush=True)
    rows = {}
    with ProcessPoolExecutor(max_workers=WORKERS, mp_context=multiprocessing.get_context("spawn"), initializer=_init) as pool:
        for n, (key, option, begin, suffixes, ended) in enumerate(pool.map(_job, jobs), 1):
            rows.setdefault((key, option), []).append((begin, suffixes, ended))
            if n % 25 == 0:
                print(f"{n}/{len(jobs)} nach {time.time()-start:.0f} s", flush=True)
    result = []
    for k, point, rs, prefix in chosen:
        for r in rs:
            parts = sorted(rows[(k, r["variant"])], key=lambda x: x[0])
            suffixes = [s for _, ss, _ in parts for s in ss]
            ended = [e for _, _, es in parts for e in es]
            prefix_name = next(i["array_prefix"] for i in index if i["raw_index"] == k and i["variant"] == r["variant"])
            result.append({"raw_index": k, "point": point, "case": r["case"], "option": r["variant"],
                           "observed": r["variant"] == r["observed_action"], "prefix_length": len(prefix),
                           "tokens": [s[0] for s in suffixes], "gaps_s": [s[1] for s in suffixes], "ended": ended,
                           "stored_T": stored[prefix_name+"_T"].reshape(-1)})
    with open(OUT/"ziehungen.pkl", "wb") as handle:
        pickle.dump({"design": {"run": str(RUN), "K": K, "J": J, "horizon": HORIZON, "decoder_masks": "per_suffix",
                                "seed": SEED, "seconds": time.time()-start}, "options": result}, handle)
    print(f"fertig nach {time.time()-start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
