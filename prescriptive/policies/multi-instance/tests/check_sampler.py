"""
Prüfung mit dem echten Modell (braucht den Checkpoint, einige Minuten): kodiert der Sampler wie PSPModel._encode, und zieht er dieselbe
Verteilung wie PSPModel.draw_cases? Als Maßstab dient der Abstand zweier unabhängiger Ziehungen mit draw_cases.
Aufruf aus multi-instance/: ../../../process-simulation-engine/.venv/bin/python -W ignore tests/check_sampler.py
"""
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import torch

FOLDER = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]
from prescriptive.helpers.datasets import add_paths
add_paths()
from batch_allocation.config import PROJECT, load_config
from batch_allocation.sampler import SuffixSampler, load_model

EVENTS = PROJECT / "prescriptive/policies/uncertainty_policy/results/cv_olsv_smoke_20261208/events.pkl"
N, M, STEPS = 2000, 10000, 10


def scores(a, b):
    """z-Werte der Anteile je Schritt und Event (erwartet mindestens 20 Treffer) und der mittleren Zeiten je Schritt."""
    tokens, times = [], []
    for k in range(STEPS):
        x, y = (Counter(s[k][0] if len(s) > k else "EOS" for s in side) for side in (a, b))
        for t in set(x) | set(y):
            p = (x[t] + y[t]) / (len(a) + len(b))
            if p * min(len(a), len(b)) >= 20 and p < 1:
                tokens.append((x[t] / len(a) - y[t] / len(b)) / np.sqrt(p * (1 - p) * (1 / len(a) + 1 / len(b))))
        p, q = ([s[k][1] for s in side if len(s) > k] for side in (a, b))
        if min(len(p), len(q)) > 200 and np.var(p) + np.var(q) > 0:
            times.append((np.mean(p) - np.mean(q)) / np.sqrt(np.var(p) / len(p) + np.var(q) / len(q)))
    return f"Events: RMS {np.sqrt(np.mean(np.square(tokens))):.2f}, max {np.max(np.abs(tokens)):.1f} ({len(tokens)}); Zeiten: RMS {np.sqrt(np.mean(np.square(times))):.2f}"


config = load_config(max_extra_events=0)
torch.set_num_threads(8)
reference, sampler = load_model(config.checkpoint_path), SuffixSampler(config)
log = pd.read_pickle(EVENTS)
prefixes = []
for (_, case), length in zip(log.groupby("case:concept:name", sort=False), (4, 12, 18, 25)):
    prefixes.append(case.to_dict("records")[:length])
batch = sampler.encode(prefixes)
encoded = [reference._encode(prefix)[:4] for prefix in prefixes]
for k, (tensors, static, mask, length) in enumerate(encoded):
    assert int(mask.sum()) == length == batch["lengths"][k]
    for mine, theirs in zip(batch["cats"] + batch["nums"], list(tensors[0]) + list(tensors[1])):
        assert torch.allclose(mine[k, -length:].cpu().float(), theirs[0, -length:].float(), atol=1e-5), "Kodierung weicht ab"
    for mine, theirs in zip(batch["static"], static):
        assert torch.allclose(mine[k].cpu().float(), theirs.reshape(-1).float(), atol=1e-5), "Fallattribute weichen ab"
print("Kodierung gleich für", len(prefixes), "Prefixe")


def original(seed):
    torch.manual_seed(seed)
    return [[[(label, np.sum([g for _, _, g in s[:j + 1]])) for j, (label, _, _) in enumerate(s)] for s in case]
            for case in reference.draw_cases(encoded, N, max_steps=STEPS)]


started = time.time()
first, second = original(1), original(2)
print(f"draw_cases (CPU): {(time.time() - started) / 2:.0f} s je Lauf")
torch.manual_seed(3)
started = time.time()
zero = torch.zeros(len(prefixes), dtype=torch.double, device=sampler.device)
known = torch.ones((len(prefixes), len(sampler.activities)), dtype=torch.bool, device=sampler.device)  # alles offen: nie vorzeitig enden
draws = sampler._draw(batch, np.repeat(np.arange(len(prefixes)), M), zero, known, torch.ones(len(prefixes), dtype=torch.bool, device=sampler.device))
mine = [[d[0] for d in draws[k * M:(k + 1) * M]] for k in range(len(prefixes))]
print(f"Sampler ({sampler.device}): {time.time() - started:.1f} s")
print("z-Werte, bei gleicher Verteilung RMS um 1 | Original gegen Original | Sampler gegen beide Originale zusammen")
for k in range(len(prefixes)):
    print(f"{len(prefixes[k]):3d} Events | {scores(first[k], second[k])} | {scores(mine[k], first[k] + second[k])}")
