"""
Warum findet plan_staff_week.py in den PSP-Suffixen kaum Aktionen „Angebot annehmen“ (O_Accepted > A_Pending) außerhalb von W_-Sessions? (16.12.2026)
Vergleicht für die offenen Fälle eines Sonntags mit echtem O_Accepted in der Woche danach: Umgebung des echten O_Accepted im Log und Umgebung der gezogenen
O_Accepted in den Suffixen (welche W_-Session ist offen, Abstand zum nächsten W_-Event, liegt es in der Woche).

Aufruf aus multi-instance/:
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_action_draws.py --out results/aktionen_ziehung.log
"""
import argparse
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_week_forecast import CASE
from plan_staff_week import DAY, KINDS, RUN, suffix_actions


def context(events, i, before=3, after=2):
    t0 = events[i][1]
    return " | ".join(f"{label} ({(t - t0) / 60:+.0f} min)" for label, t in events[max(0, i - before): i + after + 1])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cases", type=int, default=60)
    parser.add_argument("--samples", type=int, default=50)
    args = parser.parse_args()
    args.out = args.out.resolve()  # das Laden des Logs wechselt das Arbeitsverzeichnis
    log, _, _, _, weeks = week.load_weeks()
    now = float(sorted(set(weeks["jetzt"]))[0])
    lines = []
    say = lambda s: (print(s, flush=True), lines.append(s))

    labels = log["concept:name"] + "|" + log["lifecycle:transition"]
    log = log.assign(label=labels)
    accepted = set(log.loc[(log["concept:name"] == "O_Accepted") & (log["sekunden"] >= now) & (log["sekunden"] < now + 7 * DAY), CASE])
    rows = weeks[(weeks["jetzt"] == now) & weeks["fall"].isin(accepted)].head(args.cases)
    say(f"Sonntag {pd.Timestamp(now, unit='s'):%Y-%m-%d}: {len(rows)} offene Fälle mit echtem O_Accepted in der Woche")

    # echte Umgebung
    say("\nEcht, Umgebung von O_Accepted (die ersten 8 Fälle):")
    for case in rows["fall"].head(8):
        g = log[log[CASE] == case]
        ev = list(zip(g["label"], g["sekunden"]))
        i = [k for k, (l, _) in enumerate(ev) if l.startswith("O_Accepted")][0]
        say(f"  {context(ev, i)}")

    # gezogene Umgebung
    import torch
    from batch_allocation.config import load_config
    from batch_allocation.contracts import Binding, CaseState
    from batch_allocation.sessions import CLOSING, OPENING, observed, split
    from calendar_sampler import CalendarSampler
    config = load_config(base_events=60, max_extra_events=0, samples=args.samples, min_count=min(70, args.samples))
    sampler = CalendarSampler(config, RUN / "checkpoints/ep001")
    torch.manual_seed(0)
    cases = {case: g.drop(columns=["sekunden", "label"]).to_dict("records") for case, g in log[log[CASE].isin(set(rows["fall"]))].groupby(CASE, sort=False)}
    seconds = {case: g["sekunden"].to_numpy() for case, g in log[log[CASE].isin(set(rows["fall"]))].groupby(CASE, sort=False)}
    states = []
    for case, n in zip(rows["fall"], rows["events"]):
        prefix = tuple(cases[case][:n])
        counts, opened = observed(prefix)
        last = float(seconds[case][n - 1])
        states.append(CaseState(case, prefix, last, counts, tuple(Binding(a, None, last) for a in opened)))
    found = sampler._fill([(s, config.samples) for s in states], now)
    total, in_week, where, nearest, ends, examples = 0, 0, Counter(), [], Counter(), []
    for state, (draws, _) in zip(states, found):
        for events, ended in draws:
            ends[ended] += 1
            opened = {b.activity for b in state.running}
            for k, (label, t) in enumerate(events):
                activity, lifecycle = split(label)
                if activity.startswith("W_"):
                    if lifecycle in OPENING:
                        opened.add(activity)
                    elif lifecycle in CLOSING:
                        opened.discard(activity)
                if activity == "O_Accepted":
                    total += 1
                    in_week += now <= t < now + 7 * DAY
                    where[" + ".join(sorted(opened)) or "keine Session offen"] += 1
                    w_times = [s for l, s in events if l.startswith("W_") and not l.endswith("|schedule")]
                    nearest.append(min((abs(s - t) for s in w_times), default=np.inf))
                    if len(examples) < 8:
                        examples.append(context(events, k))
                    break
    # was suffix_actions daraus macht (Gewicht 1), gegen die echten Aktionen dieser Fälle in der Woche
    kinds = Counter()
    for state, (draws, _) in zip(states, found):
        known = {b.activity: b.since for b in state.running}
        for events, _ in draws:
            kinds.update(KINDS[g] for g, t, _ in suffix_actions(events, known, {}) if now <= t < now + 7 * DAY)
    say("Aktionen je Fall und Woche nach suffix_actions (ungewichtet): " + ", ".join(f"{k} {v / args.samples / len(states):.2f}" for k, v in kinds.most_common()))
    n_draws = sum(ends.values())
    say(f"\nGezogen: {n_draws} Suffixe, {total} mit O_Accepted ({total / n_draws:.1%}), davon in der Woche {in_week}; Suffix endet mit EOS: {ends[True] / n_draws:.1%}")
    say("Offene W_-Session beim gezogenen O_Accepted: " + ", ".join(f"{k} {v / max(total, 1):.0%}" for k, v in where.most_common(6)))
    near = np.array(nearest)
    say(f"Abstand zum nächsten W_-Event: Median {np.median(near) / 60:.1f} min, bis 60 s {(near <= 60).mean():.0%}")
    say("Beispiele gezogen:")
    for e in examples:
        say(f"  {e}")
    args.out.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
