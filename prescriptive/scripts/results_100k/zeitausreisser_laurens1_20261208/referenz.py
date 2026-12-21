"""Vergleichswerte aus dem v5-RCT-Trainingslog (60k Fälle) für messung.py: ab dem ersten Besuch je Entscheidungspunkt
Restzeit und Zahl der folgenden Events, dazu die einzelnen Zeitabstände zwischen aufeinanderfolgenden Events.
Ausgabe referenz.json. Aufruf im Ordner process-simulation-engine.
"""
import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT/"prescriptive/data/rct_bpic17_sim_v5_kontext_60k"
OUT = Path(__file__).resolve().parent
Q = [.5, .9, .99, .999, 1]


def quantiles(values):
    return {str(q): float(np.quantile(values, q)) for q in Q}


log = pd.read_pickle(DATA/"log_raw.pkl")[["case:concept:name", "time:timestamp"]]
log["t"] = pd.to_datetime(log["time:timestamp"], utc=True).astype("int64")/1e9
log = log.sort_values(["case:concept:name", "t"], kind="stable")
gaps = log.groupby("case:concept:name")["t"].diff().dropna().values/86400
ends = log.groupby("case:concept:name")["t"].max()
times = log.groupby("case:concept:name")["t"].apply(np.asarray)
choices = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(str(DATA/"run*_choices.pkl")))])
choices = choices[choices.kind == "control_flow"].drop_duplicates(["case", "point"])
choices = choices[choices.case.isin(ends.index)]
remaining = (choices.case.map(ends) - choices.time).values/86400
after = np.asarray([int((times[c] > t).sum()) for c, t in zip(choices.case, choices.time)])
result = {"cases": int(len(ends)), "decisions_first_visit": int(len(choices)),
          "remaining_days": quantiles(remaining), "remaining_mean_days": float(remaining.mean()),
          "events_after_decision": quantiles(after), "share_events_after_over_100": float((after > 100).mean()),
          "gap_days": quantiles(gaps), "share_gaps_over_30d": float((gaps > 30).mean()),
          "remaining_share_over_100d": float((remaining > 100).mean()), "remaining_share_over_200d": float((remaining > 200).mean())}
(OUT/"referenz.json").write_text(json.dumps(result, indent=1))
print(json.dumps(result, indent=1))
