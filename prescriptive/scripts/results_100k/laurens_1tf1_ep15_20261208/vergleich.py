"""Laurens-1TF1 ep15 gegen Laurens-1 ep20 an denselben 10 Entscheidungen (2026-12-08, Nutzer: Policy auf dem letzten
fertigen TF1-Stand auf dem simulierten Datensatz).

Wie in der CV/ERM-Policy: eine Decoder-Maske je Entscheidung (shared), Horizont 100, Option als erstes Decoder-Event,
D = Abweichungen von Präfix + Suffix, T ungedeckelt und gedeckelt (Deckel je Event-Typ aus cv_smoke_20261208/cv_reference.json).
Entscheidungen und Präfixe wie zeitausreisser_laurens1_20261208/messung.py (Kalibrierung des ep20-Laufs).
Ausgabe vergleich.json/.md. Aufruf im Ordner process-simulation-engine.
"""
from concurrent.futures import ProcessPoolExecutor
import importlib.util
import json
import multiprocessing
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
RUN = ROOT/"prescriptive/policies/uncertainty_policy/results/online_200_ep20_q80_20261206_1228"
REF = ROOT/"prescriptive/policies/uncertainty_policy/results/cv_smoke_20261208/cv_reference.json"
PM = str((ROOT/"process_models/BPIC17_ToBe_angepasst.bpmn").resolve())
MODELS = {"Laurens-1 ep20 (TF 0,5)": (RUN/"checkpoint", RUN/"catalog.yaml"),
          "Laurens-1TF1 ep15 (TF 1)": (OUT/"checkpoint_inference", OUT/"catalog.yaml")}
K, J, HORIZON, BLOCKS, WORKERS = 10, 30, 100, 5, 12
sys.path[:0] = [str(ROOT), str(ROOT/"process-simulation-engine")]


def _init(checkpoint, catalog):
    global MODEL, CAPS, DEFAULT
    from prescriptive.policies.uncertainty_policy.sampler import _load
    MODEL = _load(str(checkpoint), str(catalog), K, "shared")
    ref = json.loads(REF.read_text());CAPS, DEFAULT = ref["gap_caps_days"], ref["default_gap_cap_days"]


def _job(args):
    import torch
    from interventions import option_token
    from prescriptive.policies.konformanz_policy import abweichungen, projektion_events, projektion_tokens
    key, events, option, seed, begin, end = args
    torch.manual_seed(seed)
    MODEL._dropout_draw_slice = {"total_draws": K*J, "indices": list(range(begin, end))}
    try:
        drawn = MODEL.draw_cases([MODEL._encode(events)[:4]], end-begin, first=[option_token(option)], completion_steps=HORIZON)[0]
        ended = list(MODEL.last_draw_status["ended"][0])
    finally:
        MODEL.__dict__.pop("_dropout_draw_slice", None)
    prefix = projektion_events(events)
    out = []
    for s in drawn:
        gaps = np.maximum([x[2] for x in s], 0)/86400
        caps = np.asarray([CAPS.get(str(x[0]), DEFAULT) for x in s])
        out.append((abweichungen(prefix+projektion_tokens([x[0] for x in s]), PM), float(gaps.sum()),
                    float(np.minimum(gaps, caps).sum()), len(s)))
    return key, option, begin, out, ended


def main():
    spec = importlib.util.spec_from_file_location("zeit", ROOT/"prescriptive/scripts/results_100k/zeitausreisser_laurens1_20261208/messung.py")
    zeit = importlib.util.module_from_spec(spec);spec.loader.exec_module(zeit)
    collected = json.loads((RUN/"calibration/collected.json").read_text())
    records = [r for r in collected["records"] if r["variant"] != "__bank__"]
    events = pd.read_pickle(RUN/"calibration/events.pkl")
    cases = pd.read_csv(RUN/"calibration/cases.csv").set_index("case")
    by_decision = {}
    for r in records:by_decision.setdefault(r["raw_index"], []).append(r)
    rng = np.random.default_rng(zeit.SEED)
    chosen = []
    for point in sorted({r["point"] for r in records}):
        keys = [k for k, rs in by_decision.items() if rs[0]["point"] == point]
        for k in rng.permutation(keys):
            if sum(1 for c in chosen if c[1] == point) == 2:break
            rs = by_decision[int(k)]
            prefix = zeit.prefix_before(events[events["case:concept:name"] == rs[0]["case"]], rs[0])
            if prefix:chosen.append((int(k), point, rs, prefix))
    jobs = []
    for k, point, rs, prefix in chosen:
        seed = int(rng.integers(2**31-1))
        for r in rs:
            jobs += [(k, prefix, r["variant"], seed, int(x[0]), int(x[-1])+1) for x in np.array_split(np.arange(K*J), BLOCKS)]
    result = {}
    for name, (checkpoint, catalog) in MODELS.items():
        start = time.time()
        rows = {}
        with ProcessPoolExecutor(max_workers=WORKERS, mp_context=multiprocessing.get_context("spawn"), initializer=_init,
                                 initargs=(checkpoint, catalog)) as pool:
            for key, option, begin, out, ended in pool.map(_job, jobs):
                rows.setdefault((key, option), []).append((begin, out, ended))
        options, allT, allTc = [], [], []
        for k, point, rs, prefix in chosen:
            for r in rs:
                parts = sorted(rows[(k, r["variant"])], key=lambda x: x[0])
                arr = np.asarray([o for p in parts for o in p[1]], dtype=float)
                ended = np.concatenate([p[2] for p in parts])
                allT.append(arr[:, 1]);allTc.append(arr[:, 2])
                options.append({"point": point, "option": r["variant"], "observed": r["variant"] == r["observed_action"],
                                "D_mean": float(arr[:, 0].mean()), "p_conform": float((arr[:, 0] == 0).mean()),
                                "T_mean": float(arr[:, 1].mean()), "Tc_mean": float(arr[:, 2].mean()),
                                "length_mean": float(arr[:, 3].mean()), "truncated": float(1-ended.mean()),
                                "D_real_case": int(cases.loc[r["case"], "conformance_deviations"])})
        T, Tc = np.concatenate(allT), np.concatenate(allTc)
        obs = [o for o in options if o["observed"]]
        q = lambda x: [round(float(v), 1) for v in np.quantile(x, [.5, .99, .999, 1])]
        result[name] = {"seconds": round(time.time()-start), "options": options,
            "summary": {"D_model_observed": float(np.mean([o["D_mean"] for o in obs])),
                        "D_real_observed": float(np.mean([o["D_real_case"] for o in obs])),
                        "p_conform_model_observed": float(np.mean([o["p_conform"] for o in obs])),
                        "conform_real_observed": float(np.mean([o["D_real_case"] == 0 for o in obs])),
                        "T_quantiles_50_99_999_max": q(T), "T_capped_quantiles": q(Tc), "T_mean": float(T.mean()),
                        "T_capped_mean": float(Tc.mean()), "share_T_over_200d": float((T > 200).mean()),
                        "length_mean": float(np.mean([o["length_mean"] for o in options])),
                        "truncated_share": float(np.mean([o["truncated"] for o in options]))}}
        print(name, json.dumps(result[name]["summary"], ensure_ascii=False), flush=True)
    (OUT/"vergleich.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
