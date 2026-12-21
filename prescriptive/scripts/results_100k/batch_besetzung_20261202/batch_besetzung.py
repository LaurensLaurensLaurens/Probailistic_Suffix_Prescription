"""Wie viele verschiedene Fälle tragen je Batch Information zum Effekt „Nachfassen nach Extra-Angebot“? (2026-12-02)

Anregung des Nutzers: je Batch zählen, wie viele unterschiedliche Fälle mit und ohne Extra-Angebot am Nachlegen-Punkt vorkommen
(zehn Prefixe desselben Falls tragen weniger unabhängige Information als zehn Fälle); bei einseitig besetzten Batches Batchgröße
testweise verdoppeln.

Nachbau der Trainingsproben von ZZ-TF1 (real_alle_s60_normal_zaehler_zeit_tf1) ohne den Loader:
- echter Log wie train_psp_real.py (load_dataset + preprocess, Testfälle helpers.training.test_cases weg);
- Trainingsfälle: 20.482 zufällige der übrigen 25.208 (der Loader teilt mit eigener Saat; nur die Zusammensetzung zählt hier);
- je Fall mit n Events die Prefixe k = 1 … n, Decoder-Fenster = Events k … k+59 (suffix_size 60);
- Wahlpunkt-Proben x3: Prefix endet am Options-Event von angebot_nachlegen (2 Kopien extra); die übrigen Wahlpunkt-Kopien als
  „sonstige“ Proben aufgefüllt, so dass die Gesamtzahl wie im Training 933.392 / 782.630 der Grundproben ist;
- gemischt wie DataLoader(shuffle=True), Batches zu 256 (Training) und 512 (verdoppelt).

Effekt-Phase je Fall (wie nachlegen_auswerten.py): Entscheidung = erstes O_Created, Option = nächstes Event (O_Sent → senden,
O_Create Offer → extra); Phase = Events nach dem ersten „W_Call after offers|start“ bis einschließlich zum ersten
„W_Validate application|start“ danach (deren Abstände ergeben „Nachfassen bis Validierung“). Eine Probe trägt Information zum Effekt,
wenn ihr Decoder-Fenster mindestens einen Schritt der Phase enthält (unter TF 1 steht die Entscheidung dann in der echten Historie).

Aufruf im Ordner process-simulation-engine:  ../process-simulation-engine/.venv/bin/python <dieses Skript>
"""
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd

PRESCRIPTIVE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PRESCRIPTIVE))
from helpers.datasets import CASE, ACTIVITY, LIFECYCLE, TIMESTAMP, add_paths

OUT = Path(__file__).resolve().parent
SUFFIX, TRAIN_CASES, BASE_SAMPLES, ALL_SAMPLES = 60, 20482, 782630, 933392
EPOCHS = 3


def phases(log):
    rows = []
    for case, part in log.groupby(CASE, sort=False):
        act = part[ACTIVITY].astype(str).str.strip().to_numpy()
        life = part[LIFECYCLE].astype(str).str.strip().to_numpy()
        n = len(act)
        row = {"case": case, "n": n, "option": None, "call": -1, "val": -1, "d": -1}
        hits = np.flatnonzero(act == "O_Created")
        if len(hits) and hits[0]+1 < n:
            d = int(hits[0])
            nxt = act[d+1]
            option = "senden" if nxt.startswith("O_Sent") else "extra" if nxt == "O_Create Offer" else None
            row.update(d=d, option=option)
            if option:
                calls = [i for i in range(d+2, n) if act[i] == "W_Call after offers" and life[i] == "start"]
                if calls:
                    vals = [i for i in range(calls[0]+1, n) if act[i] == "W_Validate application" and life[i] == "start"]
                    if vals:
                        times = part[TIMESTAMP].to_numpy()
                        days = float((times[vals[0]] - times[calls[0]]) / np.timedelta64(1, "D"))
                        row.update(call=calls[0], val=vals[0], dauer=days)
        rows.append(row)
    return pd.DataFrame(rows)


def samples(cases):
    """Je Probe: Fallnummer, Gruppe (0 sonstige, 1 senden, 2 extra), Zahl der Phasen-Schritte im Decoder-Fenster."""
    case_ix, group, steps = [], [], []
    for i, r in enumerate(cases.itertuples()):
        k = np.arange(1, r.n+1)
        g = {"senden": 1, "extra": 2}.get(r.option, 0) if r.call >= 0 else 0
        lo, hi = r.call+1, r.val  # Phasen-Schritte (Events), Fenster k … k+SUFFIX-1
        s = np.clip(np.minimum(hi, k+SUFFIX-1) - np.maximum(lo, k) + 1, 0, None) if g else np.zeros_like(k)
        copies = [np.arange(r.n)]
        if r.option and r.d+2 <= r.n:  # Wahlpunkt-Probe nachlegen: Prefix endet am Options-Event (Länge d+2), zwei Kopien extra
            copies.append(np.repeat(r.d+1, 2))
        idx = np.concatenate(copies)
        case_ix.append(np.full(len(idx), i)); steps.append(s[idx]); group.append(np.where(s[idx] > 0, g, 0))
    return np.concatenate(case_ix), np.concatenate(group), np.concatenate(steps)


def batches(case_ix, group, steps, size, rng, filler):
    n = len(case_ix)+filler
    rows = []
    for _ in range(EPOCHS):
        order = rng.permutation(n)
        for start in range(0, n, size):
            b = order[start:start+size]
            b = b[b < len(case_ix)]  # aufgefüllte sonstige Wahlpunkt-Kopien tragen nichts zum Effekt bei
            row = {"proben": min(size, n-start)}
            for g, name in ((1, "senden"), (2, "extra")):
                m = b[group[b] == g]
                row[f"proben_{name}"] = len(m)
                row[f"faelle_{name}"] = len(np.unique(case_ix[m]))
                row[f"schritte_{name}"] = int(steps[m].sum())
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    add_paths()
    from helpers.datasets import load_dataset
    from helpers.training import test_cases
    from preprocessing import preprocess
    raw, _, _ = load_dataset("bpic17")
    log = preprocess("bpic17", raw)
    del raw
    held_out = test_cases(log)
    log = log[~log[CASE].astype(str).isin(held_out)]
    pool = np.sort(log[CASE].astype(str).unique())
    chosen = set(np.random.default_rng(0).choice(pool, TRAIN_CASES, replace=False))
    log = log[log[CASE].astype(str).isin(chosen)].sort_values([CASE, TIMESTAMP], kind="stable")
    cases = phases(log)
    case_ix, group, steps = samples(cases)
    base = int(cases.n.sum())
    target = int(round(ALL_SAMPLES * base / BASE_SAMPLES))
    filler = max(target-len(case_ix), 0)
    lines = ["# Batch-Besetzung „Nachfassen nach Extra-Angebot“ (ZZ-TF1-Proben nachgebaut, 2026-12-02)", "",
             f"- Trainingsfälle {len(cases):,}, Grundproben {base:,} (Training: {BASE_SAMPLES:,}), mit Wahlpunkt-Kopien {target:,} "
             f"(davon nachlegen-Kopien {len(case_ix)-base:,}, sonstige aufgefüllt {filler:,})."]
    with_phase = cases[cases.call >= 0]
    for name in ("senden", "extra"):
        c = with_phase[with_phase.option == name]
        m = group == {"senden": 1, "extra": 2}[name]
        per_case = pd.Series(case_ix[m]).value_counts()
        lines.append(f"- {name}: {len(c):,} Fälle mit Phase (Nachfassen → Validierung), Phase im Mittel {float((c.val-c.call).mean()):.1f} "
                     f"Schritte; {int(m.sum()):,} Proben je Epoche mit Phase im Fenster = {per_case.mean():.1f} Proben je Fall "
                     f"(Median {per_case.median():.0f}), {int(steps[m].sum()):,} Phasen-Schritte je Epoche "
                     f"= {steps[m].sum()/len(c):.0f} je Fall.")
    a, b = with_phase.loc[with_phase.option == "extra", "dauer"], with_phase.loc[with_phase.option == "senden", "dauer"]
    se = float(np.sqrt(a.var()/len(a) + b.var()/len(b)))
    lines.append(f"- Echter Log (Trainingsfälle, nicht randomisiert): Nachfassen bis Validierung extra {a.mean():.2f} d (SD {a.std():.2f}, "
                 f"Median {a.median():.2f}), senden {b.mean():.2f} d (SD {b.std():.2f}, Median {b.median():.2f}); Differenz "
                 f"{a.mean()-b.mean():+.2f} ± {se:.2f} d (Simulator-Wahrheit RCT +1,92).")
    lines.append(f"- Nachlegen-Fälle ohne Phase (keine Validierung nach dem Nachfassen o. Ä.): senden "
                 f"{int(((cases.option == 'senden') & (cases.call < 0)).sum()):,}, extra {int(((cases.option == 'extra') & (cases.call < 0)).sum()):,}.")
    rng = np.random.default_rng(1)
    for size in (256, 512):
        t = batches(case_ix, group, steps, size, rng, filler)
        lines += ["", f"## Batchgröße {size} ({len(t):,} Batches über {EPOCHS} Epochen)", "",
                  "| Größe je Batch | Mittel | 5 % | Median | 95 % | Anteil Batches mit 0 | Anteil ≤ 2 |", "|---|---|---|---|---|---|---|"]
        for col in ("proben_senden", "faelle_senden", "proben_extra", "faelle_extra", "schritte_senden", "schritte_extra"):
            q = t[col].quantile([0.05, 0.5, 0.95])
            lines.append(f"| {col} | {t[col].mean():.1f} | {q[0.05]:.0f} | {q[0.5]:.0f} | {q[0.95]:.0f} | {(t[col] == 0).mean():.1%} | "
                         f"{(t[col] <= 2).mean():.1%} |")
        dup = (t.proben_extra - t.faelle_extra).sum() / max(t.proben_extra.sum(), 1)
        lines.append(f"\nExtra-Proben im selben Batch aus einem schon vertretenen Fall: {dup:.1%}; "
                     f"senden: {(t.proben_senden - t.faelle_senden).sum() / max(t.proben_senden.sum(), 1):.1%}.")
        t.to_csv(OUT/f"batches_{size}.csv", index=False)
    cases.to_csv(OUT/"faelle_phase.csv", index=False)
    (OUT/"batch_besetzung.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
