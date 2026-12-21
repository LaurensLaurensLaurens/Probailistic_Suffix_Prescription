"""Standardverluste: echte vs. vorhergesagte Decoder-Vorgänger, gleiche Validierungsfälle.

Eine zufällige Schnittstelle je Fall, bis 60 echte Folgeevents; EOS und Padding
werden nicht gewertet. Kontrollierte Stichprobe, keine Rekonstruktion des gesamten
geloggten Validierungsverlustes. Nur der Modus des übergeordneten forward-Zweigs
wird für TF1 umgeschaltet; alle Kindmodule bleiben im selben eval-Modus. Kein
Training, keine Gradienten, kein Eingriff in den laufenden Trainer.
"""
import json
import os
from pathlib import Path
import sys
import time
import warnings

ROOT = Path(__file__).resolve().parents[2]
os.environ["CUDA_VISIBLE_DEVICES"] = ""
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
BASE = ROOT / "prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203"
OUT = BASE / "tf10_step005/val_loss_probe_20261204"
OUT.mkdir(exist_ok=True)
os.environ["MPLCONFIGDIR"] = str(OUT / "matplotlib")
os.environ["PSP_CATALOG"] = str(BASE / "catalog.yaml")
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore", message="DataFrameGroupBy.apply operated.*", category=FutureWarning)

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import PSPModel, VALIDATION_SHARE
from prescriptive.helpers.training import test_cases

CASE = "case:concept:name"
TIME = "time:timestamp"
N, STEPS, BATCH = 512, 60, 64


def prepare(model):
    raw = pd.read_pickle(ROOT / "prescriptive/data/rct_bpic17_sim_v5_kontext_60k/log_raw.pkl")
    ids = np.sort(raw[CASE].astype(str).unique())
    test = test_cases(pd.DataFrame({CASE: ids}))
    remaining = ids[~np.isin(ids, list(test))]
    rng_split = np.random.RandomState(42)
    rng_split.shuffle(remaining)
    val = remaining[:int(VALIDATION_SHARE*len(remaining))]
    rng = np.random.default_rng(34918)
    selected = set(rng.choice(np.sort(val), N, replace=False))
    assert not (selected & test)
    raw = raw[raw[CASE].isin(selected)].sort_values([CASE, TIME], kind="stable")
    encoded, targets, metadata = [], [], []
    for case, part in raw.groupby(CASE, sort=True):
        events = part.to_dict("records")
        if len(events) < 3:
            continue
        cut = int(rng.integers(1, len(events)))
        count = min(STEPS, len(events)-cut)
        prefix, full = model._encode(events[:cut]), model._encode(events)
        enc = prefix[:4]
        cats, nums = [], []
        for src, dst in ((full[0][0], cats), (full[0][1], nums)):
            for tensor in src:
                z = torch.zeros(1, STEPS, dtype=tensor.dtype)
                z[:, :count] = tensor[:, -len(events):][:, cut:cut+count]
                dst.append(z)
        mask = torch.zeros(1, STEPS)
        mask[:, :count] = 1
        encoded.append(enc)
        targets.append((cats, nums, mask))
        metadata.append({"case": case, "prefix_events": cut, "suffix_events": count})
    pd.DataFrame(metadata).to_csv(OUT / "cases.csv", index=False)
    return encoded, targets, metadata


def evaluate(model, encoded, targets, metadata, epoch):
    rows = []
    net = model.net
    cat_indices, num_indices = net.data_indices_dec
    cat_name = next(iter(net.output_feature_indeces[0]))
    # data_indices_dec: Listen von Positionen in den vollständigen Prefix-/Suffix-Features.
    for start in range(0, len(encoded), BATCH):
        stop = min(start+BATCH, len(encoded))
        cats, nums, static, prefix_mask = model._batch(encoded[start:stop], 1)
        subset = targets[start:stop]
        suffix_cats = [torch.cat([r[0][i] for r in subset]) for i in range(len(subset[0][0]))]
        suffix_nums = [torch.cat([r[1][i] for r in subset]) for i in range(len(subset[0][1]))]
        valid = torch.cat([r[2] for r in subset])
        first = None
        for mode in ("true_previous", "predicted_previous"):
            net.eval()
            # Nur der forward-Zweig ändert sich; Dropout-/Untermodulmodi sind identisch.
            net.training = mode == "true_previous"
            torch.manual_seed(71482+start)
            with torch.no_grad():
                pred = net(prefixes=[cats, nums], static_inputs=static,
                           suffixes=[suffix_cats, suffix_nums], teacher_forcing_ratio=1.0,
                           prefix_mask=prefix_mask)[0]
            net.eval()
            logits = pred[0][cat_name+"_mean"].permute(1, 2, 0)
            truth = suffix_cats[cat_indices[0]].long()
            losses = {"event_ce": F.cross_entropy(logits, truth, reduction="none")}
            losses["event_error"] = logits.argmax(1).ne(truth).float()
            for name, index in net.output_feature_indeces[1].items():
                mean = pred[1][name+"_mean"].squeeze(-1).T
                target = suffix_nums[num_indices[index]]
                losses[name+"_mse"] = (mean-target).square()
            first_now = {k: v[:, 0].clone() for k, v in losses.items()}
            if first is None:
                first = first_now
            else:
                assert all(torch.allclose(first[k], first_now[k]) for k in first), "Schritt 1 unterscheidet sich zwischen Feedback-Modi"
            for i, record in enumerate(metadata[start:stop]):
                count = int(valid[i].sum())
                r = {**record, "epoch": epoch, "feedback": mode}
                for name, loss in losses.items():
                    r[name] = float((loss[i]*valid[i]).sum()/count)
                    r[name+"_first"] = float(loss[i, 0])
                r["standard_loss"] = r["event_ce"]+sum(r[n+"_mse"] for n in net.output_feature_indeces[1])
                rows.append(r)
        print(f"Epoche {epoch}: {stop}/{len(encoded)} Fälle", flush=True)
    return rows


def main():
    torch.set_num_threads(1)
    start = time.monotonic()
    source = BASE / "tf10_step005/diagnose_ep3_20261204/checkpoint"
    model = PSPModel.load_checkpoint(str(source))
    model.set_threads(1)
    print("Modell geladen; Fälle vorbereiten", flush=True)
    encoded, targets, metadata = prepare(model)
    print("Fälle vorbereitet", len(metadata), flush=True)
    rows = evaluate(model, encoded, targets, metadata, 3)
    model.net = PSPModel._load_net(str(BASE / "tf10_step005/diagnose_ep6_20261204/checkpoint/last.pt"))
    model.net.eval()
    rows += evaluate(model, encoded, targets, metadata, 6)
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / "per_case.csv", index=False)
    columns = ["standard_loss", "event_ce", "event_error", "case_elapsed_time_mse", "event_elapsed_time_mse",
               "event_ce_first", "event_error_first", "case_elapsed_time_mse_first", "event_elapsed_time_mse_first"]
    summary = frame.groupby(["epoch", "feedback"])[columns].mean()
    summary.to_csv(OUT / "summary.csv")
    result = {"cases": len(metadata), "sampling": "512 zufällige Validierungsfälle, ein zufälliger Prefix je Fall, bis 60 echte Suffixevents; EOS/Padding ausgeschlossen",
              "validation_cases_total": 8999, "seed": 34918, "runtime_seconds": time.monotonic()-start,
              "train_validation_feedback": "training=TF1, validation=argmax autoregressive; verified from model.forward",
              "child_module_modes": "eval in both conditions; only parent branch flag differs",
              "summary": summary.reset_index().to_dict("records")}
    (OUT / "summary.json").write_text(json.dumps(result, indent=2))
    (OUT / "auswertung.html").write_text("<!doctype html><meta charset='utf-8'><h1>Validierungsverlust: Feedback-Probe</h1><p>"+result["sampling"]+". Kontrollierte Stichprobe mit gleichen Untermodulmodi; keine Rekonstruktion des vollständigen Trainingslogs. Schritt 1 in beiden Feedback-Modi auf Gleichheit geprüft.</p>"+summary.round(5).to_html())
    print(summary.round(5).to_string(), flush=True)
    print("FERTIG", result["runtime_seconds"], flush=True)


if __name__ == "__main__":
    main()
