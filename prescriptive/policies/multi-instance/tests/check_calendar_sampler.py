"""
Prüft ein PSP mit Kalender-Zeit (estimators/kalender_zeit.py) an echten Prefixen:
1. Training und Ziehen rechnen gleich: ohne Dropout dieselben Zustände des Zeit-Decoders und dieselbe Uhr, wenn man die echten Events einzeln hineingibt; die Uhr stimmt mit dem Log.
2. Die Event-Seite ist die des Ausgangsnetzes: gleiche Logits nach denselben Events.
3. CalendarSampler zieht dieselbe Verteilung wie PSPModel.draw_cases (Maßstab: Abstand zweier Ziehungen mit draw_cases).
Aufruf aus multi-instance/: ../../../process-simulation-engine/.venv/bin/python -W ignore tests/check_calendar_sampler.py MODELL AUSGANGSMODELL
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import torch

FOLDER = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]
paths = [Path(p).resolve() for p in sys.argv[1:3]]
from prescriptive.helpers.datasets import add_paths
add_paths()
from batch_allocation.config import PROJECT, load_config
from calendar_sampler import CalendarSampler
from prescriptive.estimators.psp_model import TIMESTAMP, PSPModel

EVENTS = PROJECT / "prescriptive/policies/uncertainty_policy/results/cv_olsv_smoke_20261208/events.pkl"
N, M, STEPS, LENGTHS = 1500, 8000, 10, (4, 12, 18, 25)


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
            for edge in (600, 4 * 3600, 86400, 7 * 86400):
                u, v = np.mean(np.asarray(p) < edge), np.mean(np.asarray(q) < edge)
                w = (u * len(p) + v * len(q)) / (len(p) + len(q))
                if 0.02 < w < 0.98:
                    times.append((u - v) / np.sqrt(w * (1 - w) * (1 / len(p) + 1 / len(q))))
    return f"Events RMS {np.sqrt(np.mean(np.square(tokens))):.2f} max {np.max(np.abs(tokens)):.1f}; Zeiten RMS {np.sqrt(np.mean(np.square(times))):.2f} max {np.max(np.abs(times)):.1f}"


torch.set_num_threads(16)
config = load_config(max_extra_events=0)
sampler, reference, base = CalendarSampler(config, paths[0]), PSPModel.load(str(paths[0])), PSPModel.load(str(paths[1]))
cases = [case.to_dict("records") for _, case in pd.read_pickle(EVENTS).groupby("case:concept:name", sort=False) if len(case) >= 40][:4]

# 1. und 2. ohne Dropout
net, plain, K = reference.net, base.net.eval(), 12
for part in (net, plain):
    for module in part.modules():
        if hasattr(module, "p_logit"):
            module.p_logit = 0.0
worst, seconds, logits = 0.0, 0.0, 0.0
for case, n in zip(cases, LENGTHS):
    (cats, nums), static, mask, length, _ = reference._encode(case[:n + K])
    assert length == n + K
    cut = lambda tensors, part: [t[:, part] for t in tensors]
    head, tail = slice(-length, -K), slice(-K, None)
    prefix, suffix, valid = [cut(cats, head), cut(nums, head)], [cut(cats, tail), cut(nums, tail)], mask[:, head]
    net.seq_len_pred = K
    with torch.no_grad():
        hidden, events, utc, following, gap, _ = net(prefixes=prefix, static_inputs=static, suffixes=suffix, prefix_mask=valid)
        prediction, state, _ = net.inference(prefix=prefix, static_inputs=static, mask=valid)
        other, other_state, _ = plain.inference(prefix=[prefix[0], prefix[1][:-2]], static_inputs=static, mask=valid)
        for k in range(K):
            worst = max(worst, float((net._inference_time_hidden[0] - hidden[k]).abs().max()), float((net._inference_now - utc[k]).abs().max()))
            logits = max(logits, float((prediction[0][0]["concept:name_mean"] - other[0][0]["concept:name_mean"]).abs().max()))
            stamp = pd.to_datetime(case[n - 1 + k][TIMESTAMP], utc=True).timestamp()
            seconds = max(seconds, abs(stamp - float(net._inference_now[0])))
            event = ([suffix[0][0][:, k:k + 1]], [suffix[1][net.elapsed_index][:, k:k + 1], suffix[1][net.gap_index][:, k:k + 1]])
            prediction, state = net.inference(last_event=event, hx=state)
            other, other_state = plain.inference(last_event=event, hx=other_state)
print(f"Training gegen Ziehen, größter Unterschied: Zustand und Uhr {worst:.1e}; Uhr gegen Log {seconds:.2f} s; Event-Logits gegen Ausgangsnetz {logits:.1e}")
assert worst < 1e-3 and seconds < 2 and logits < 1e-4

# 3. Verteilungen, wieder mit Dropout
reference = PSPModel.load(str(paths[0]))
prefixes = [case[:n] for case, n in zip(cases, LENGTHS)]
batch, encoded = sampler.encode(prefixes), [reference._encode(prefix)[:4] for prefix in prefixes]
for k, (tensors, static, mask, length) in enumerate(encoded):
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
print("bei gleicher Verteilung RMS um 1 | Original gegen Original | Sampler gegen Original")
for k in range(len(prefixes)):
    print(f"{len(prefixes[k]):3d} Events | {scores(first[k], second[k])} | {scores(mine[k], first[k] + second[k])}", flush=True)
