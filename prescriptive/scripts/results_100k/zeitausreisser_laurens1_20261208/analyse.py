"""Auswertung von messung.py: Kontrolle gegen die gespeicherten Ziehungen, Herkunft der langen Restzeiten (Länge vs.
einzelne Abstände), Wirkung von Horizont 100. Ausgabe analyse.json und analyse.md. Aufruf im Ordner process-simulation-engine.
"""
from collections import Counter
import json
from pathlib import Path
import pickle

import numpy as np

OUT = Path(__file__).resolve().parent
data = pickle.loads((OUT/"ziehungen.pkl").read_bytes())
ref = json.loads((OUT/"referenz.json").read_text())
Q = [.5, .9, .99, .999, 1]


def q(values):
    return [round(float(np.quantile(values, x)), 1) for x in Q]


options = data["options"]
suffixes = [(o, toks, np.maximum(g, 0)/86400) for o in options for toks, g in zip(o["tokens"], o["gaps_s"])]
T = np.asarray([g.sum() for _, _, g in suffixes])
L = np.asarray([len(g) for _, _, g in suffixes])
gmax = np.asarray([g.max() for _, _, g in suffixes])
T100 = np.asarray([g[:100].sum() for _, _, g in suffixes])
ended = np.asarray([e for o in options for e in o["ended"]])
gaps = np.concatenate([g for _, _, g in suffixes])
neg = sum(int((g < 0).sum()) for o in options for g in o["gaps_s"])
stored = np.concatenate([o["stored_T"] for o in options])
control = [(o["option"], round(float(np.median([np.maximum(g, 0).sum()/86400 for g in o["gaps_s"]])), 1),
            round(float(np.median(o["stored_T"])), 1)) for o in options]
result = {"options": len(options), "suffixes": int(len(T)), "ended_share": float(ended.mean()),
          "T_new_quantiles": q(T), "T_stored_same_options_quantiles": q(stored),
          "control_median_new_vs_stored": control,
          "length_quantiles": q(L), "share_length_over_100": float((L > 100).mean()),
          "real_events_after_decision_quantiles": [ref["events_after_decision"][str(x)] for x in Q],
          "real_share_events_after_over_100": ref["share_events_after_over_100"],
          "gap_days_quantiles": [round(float(np.quantile(gaps, x)), 3) for x in Q],
          "real_gap_days_quantiles": [round(ref["gap_days"][str(x)], 3) for x in Q],
          "share_gaps_over_30d": float((gaps > 30).mean()), "real_share_gaps_over_30d": ref["share_gaps_over_30d"],
          "share_gaps_over_real_max": float((gaps > ref["gap_days"]["1"]).mean()), "negative_gaps_clipped": neg,
          "share_T_over_100d": float((T > 100).mean()), "share_T_over_200d": float((T > 200).mean()),
          "real_share_remaining_over_100d": ref["remaining_share_over_100d"]}
for limit in (100, 200):
    sel = T > limit
    result[f"T_over_{limit}"] = {
        "n": int(sel.sum()),
        "length_quantiles": q(L[sel]),
        "share_length_over_100": float((L[sel] > 100).mean()),
        "share_largest_gap_over_half_T": float((gmax[sel] > T[sel]/2).mean()),
        "largest_gap_days_quantiles": q(gmax[sel]),
        "share_still_over_limit_after_horizon_100": float((T100[sel] > limit).mean()),
        "share_still_over_limit_without_largest_gap": float(((T - gmax)[sel] > limit).mean()),
        "most_frequent_activity_share_in_suffix": q([Counter(t).most_common(1)[0][1]/len(t)
                                                     for (_, t, _), s in zip(suffixes, sel) if s]),
        "top_activities": Counter(Counter(t).most_common(1)[0][0] for (_, t, _), s in zip(suffixes, sel) if s).most_common(5)}
result["T_horizon_100_quantiles"] = q(T100)
result["share_T_horizon_100_over_200d"] = float((T100 > 200).mean())
cap = ref["gap_days"]["1"]
Tcap = np.asarray([np.minimum(g, cap).sum() for _, _, g in suffixes])
result["T_gaps_capped_at_real_max_quantiles"] = q(Tcap)
Tboth = np.asarray([np.minimum(g[:100], cap).sum() for _, _, g in suffixes])
result["T_horizon_100_and_cap_quantiles"] = q(Tboth)
result["real_remaining_quantiles"] = [round(ref["remaining_days"][str(x)], 1) for x in Q]
(OUT/"analyse.json").write_text(json.dumps(result, indent=1, ensure_ascii=False))
print(json.dumps(result, indent=1, ensure_ascii=False))
