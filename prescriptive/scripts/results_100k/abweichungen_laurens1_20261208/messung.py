"""Warum sagt Laurens-1 ~5 Abweichungen je Fall voraus statt ~1,2? Und helfen Übergangsregeln? (2026-12-08)

Anlass: Probelauf der CV/ERM-Policy (results/cv_smoke_20261208): alle Entscheidungen im Modus „Abweichungen
minimieren“, weil V_D nie ≤ 2. Vorprüfung: gezogene Suffixe ordnen Angebotsereignisse oft falsch (O_Created nach
O_Sent, A_Complete doppelt).
Aufbau wie zeitausreisser_laurens1_20261208/messung.py (ep20, dieselben 10 Entscheidungen, alle Optionen, 300 Suffixe),
aber wie in der neuen Policy: eine Decoder-Maske je Entscheidung (shared), Horizont 100, D = Abweichungen von Präfix +
Suffix. Zwei Varianten: ohne Regeln (wie jetzt) und mit Übergangsregeln aus dem v5-RCT-Log (nur beobachtete Paare
Aktivität|Lifecycle → Aktivität|Lifecycle und beobachtete Fallenden; _transition_masks im Modell).
Ausgabe ergebnis.json/.md. Aufruf im Ordner process-simulation-engine.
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
RUN = ROOT/"prescriptive/policies/uncertainty_policy/results/online_200_ep20_q80_20261206_1228"
OUT = Path(__file__).resolve().parent
RCT = ROOT/"prescriptive/data/rct_bpic17_sim_v5_kontext_60k"
PM = str((ROOT/"process_models/BPIC17_ToBe_angepasst.bpmn").resolve())
K, J, HORIZON, BLOCKS, WORKERS = 10, 30, 100, 5, 12
sys.path[:0] = [str(ROOT), str(ROOT/"process-simulation-engine")]


def rules():
    log = pd.read_pickle(RCT/"log_raw.pkl")[["case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp"]]
    log = log.assign(t=pd.to_datetime(log["time:timestamp"], utc=True)).sort_values(["case:concept:name", "t"], kind="stable")
    tokens = (log["concept:name"].astype(str)+"|"+log["lifecycle:transition"].astype(str)).to_numpy()
    case = log["case:concept:name"].to_numpy()
    same = case[1:] == case[:-1]
    return {"pairs": sorted(set(zip(tokens[:-1][same], tokens[1:][same]))), "ends": sorted(set(tokens[np.r_[~same, True]]))}


def _init(rule):
    global MODEL
    from prescriptive.policies.uncertainty_policy.sampler import _load
    MODEL = _load(str(RUN/"checkpoint"), str(RUN/"catalog.yaml"), K, "shared")
    if rule is not None:
        MODEL.transition_rules = rule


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
    D = [abweichungen(prefix+projektion_tokens([x[0] for x in s]), PM) for s in drawn]
    T = [float(np.maximum([x[2] for x in s], 0).sum()/86400) for s in drawn]
    return key, option, begin, D, T, ended, [len(s) for s in drawn]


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
    rule = rules()
    (OUT/"uebergangsregeln.json").write_text(json.dumps({**rule, "quelle": str(RCT/"log_raw.pkl")}, ensure_ascii=False))
    result = {"design": {"run": str(RUN), "K": K, "J": J, "horizon": HORIZON, "decoder_masks": "shared", "pairs": len(rule["pairs"]),
                         "ends": len(rule["ends"])}, "variants": {}}
    for name, value in (("ohne_regeln", None), ("mit_regeln", rule)):
        start = time.time()
        rows = {}
        with ProcessPoolExecutor(max_workers=WORKERS, mp_context=multiprocessing.get_context("spawn"), initializer=_init,
                                 initargs=(value,)) as pool:
            for key, option, begin, D, T, ended, length in pool.map(_job, jobs):
                rows.setdefault((key, option), []).append((begin, D, T, ended, length))
        options = []
        for k, point, rs, prefix in chosen:
            for r in rs:
                parts = sorted(rows[(k, r["variant"])], key=lambda x: x[0])
                D = np.concatenate([p[1] for p in parts]);T = np.concatenate([p[2] for p in parts])
                options.append({"point": point, "option": r["variant"], "observed": r["variant"] == r["observed_action"],
                                "D_mean": float(D.mean()), "p_conform": float((D == 0).mean()), "D_q90": float(np.quantile(D, .9)),
                                "T_median": float(np.median(T)), "T_mean": float(T.mean()),
                                "truncated": float(1-np.mean(np.concatenate([p[3] for p in parts]))),
                                "length_mean": float(np.mean(np.concatenate([p[4] for p in parts]))),
                                "D_real_case": int(cases.loc[r["case"], "conformance_deviations"])})
        obs = [o for o in options if o["observed"]]
        result["variants"][name] = {"seconds": time.time()-start, "options": options,
            "observed_option": {"D_model_mean": float(np.mean([o["D_mean"] for o in obs])),
                                "D_real_mean": float(np.mean([o["D_real_case"] for o in obs])),
                                "p_conform_model": float(np.mean([o["p_conform"] for o in obs])),
                                "conform_real": float(np.mean([o["D_real_case"] == 0 for o in obs])),
                                "T_median_model": float(np.median([o["T_median"] for o in obs])),
                                "truncated_share": float(np.mean([o["truncated"] for o in obs])),
                                "length_mean": float(np.mean([o["length_mean"] for o in obs]))}}
        print(name, json.dumps(result["variants"][name]["observed_option"]), flush=True)
    (OUT/"ergebnis.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
