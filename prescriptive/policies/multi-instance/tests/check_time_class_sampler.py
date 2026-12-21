"""
Zieht TimeClassSampler dieselbe Verteilung wie PSPModel.draw_cases? Wie tests/check_sampler.py, Maßstab ist der Abstand zweier Ziehungen mit draw_cases.
Aufruf aus multi-instance/: ../../../process-simulation-engine/.venv/bin/python -W ignore tests/check_time_class_sampler.py
"""
import sys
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
from check_time_models import PATHS
from prescriptive.estimators.psp_model import PSPModel
from time_class_sampler import TimeClassSampler

EVENTS = PROJECT / "prescriptive/policies/uncertainty_policy/results/cv_olsv_smoke_20261208/events.pkl"
N, M, STEPS = 1500, 8000, 10


def scores(a, b):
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
            for edge in (600, 4 * 3600, 86400, 7 * 86400):  # auch die Form der Zeitverteilung
                u, v = np.mean(np.asarray(p) < edge), np.mean(np.asarray(q) < edge)
                w = (u * len(p) + v * len(q)) / (len(p) + len(q))
                if 0.02 < w < 0.98:
                    times.append((u - v) / np.sqrt(w * (1 - w) * (1 / len(p) + 1 / len(q))))
    return f"Events RMS {np.sqrt(np.mean(np.square(tokens))):.2f} max {np.max(np.abs(tokens)):.1f}; Zeiten RMS {np.sqrt(np.mean(np.square(times))):.2f} max {np.max(np.abs(times)):.1f}"


torch.set_num_threads(16)
config = load_config(max_extra_events=0)
log = pd.read_pickle(EVENTS)
prefixes = [case.to_dict("records")[:length] for (_, case), length in zip(log.groupby("case:concept:name", sort=False), (4, 12, 18, 25))]
for name, path in PATHS.items():
    sampler, reference = TimeClassSampler(config, path), PSPModel.load(str(path))
    batch, encoded = sampler.encode(prefixes), [reference._encode(prefix)[:4] for prefix in prefixes]
    for k, (tensors, static, mask, length) in enumerate(encoded):
        assert int(mask.sum()) == length == batch["lengths"][k]
        for mine, theirs in zip(batch["cats"] + batch["nums"], list(tensors[0]) + list(tensors[1])):
            assert torch.allclose(mine[k, -length:].cpu().float(), theirs[0, -length:].float(), atol=1e-5), "Kodierung weicht ab"

    def original(seed):
        torch.manual_seed(seed)
        return [[[(label, np.sum([g for _, _, g in s[:j + 1]])) for j, (label, _, _) in enumerate(s)] for s in case] for case in reference.draw_cases(encoded, N, max_steps=STEPS)]

    first, second = original(1), original(2)
    torch.manual_seed(3)
    zero = torch.zeros(len(prefixes), dtype=torch.double, device=sampler.device)
    known = torch.ones((len(prefixes), len(sampler.activities)), dtype=torch.bool, device=sampler.device)
    draws = sampler._draw(batch, np.repeat(np.arange(len(prefixes)), M), zero, known, torch.ones(len(prefixes), dtype=torch.bool, device=sampler.device))
    mine = [[d[0] for d in draws[k * M:(k + 1) * M]] for k in range(len(prefixes))]
    print(f"{name}: bei gleicher Verteilung RMS um 1 | Original gegen Original | Sampler gegen Original")
    for k in range(len(prefixes)):
        print(f"{len(prefixes[k]):3d} Events | {scores(first[k], second[k])} | {scores(mine[k], first[k] + second[k])}", flush=True)
