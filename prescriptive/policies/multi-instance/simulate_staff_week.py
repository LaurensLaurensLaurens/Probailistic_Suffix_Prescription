"""
Personaleinsatz aus plan_staff_week.py im BPIC17-Simulator (Wunsch des Nutzers, 17.12.2026): Wie verändert sich die Durchlaufzeit, wenn wochenweise
nach Plan besetzt wird?

Der Simulator (process-simulation-engine/simulation/case_engine_lifecycle_aware.py) bleibt unverändert und läuft wie die Bank (Zuteilung learned, Control
Flow der Bank, Berechtigung OrdinoR mit mindestens 30 Ausführungen). Von außen ersetzt wird nur sein Dienstplan (engine.allocator.availability, PlanRoster):
In den geplanten Wochen ist im Dienst, wen der Plan der Woche einsetzt, in jeder vollen Stunde, die einer seiner Blöcke berührt (wie der Dienstplan des
Simulators: von der Stunde des ersten bis zur Stunde des letzten Events). Sonntags in geplanten Wochen niemand. Außerhalb der geplanten Wochen gilt der
Dienstplan des Simulators (echte Arbeitstage aus dem Log).

Geschlossener Kreis: Ein Beobachter (engine.observer, jede Minute) plant an jedem Montag 0:00 Ortszeit vom 8.2. bis 19.12.2016 die Woche mit solve_week aus
plan_staff_week.py, aus dem Zustand der Simulation:
- psp: 300 Suffixe je offenem simuliertem Fall (Kalender-PSP ep1, wie plan_staff_week); Arbeit und Aktionen der übrigen Fälle: Mittel der 4 simulierten Vorwochen
- ueblich: Mittel der 4 simulierten Vorwochen
- perfekt: die simulierte Arbeit derselben Woche im Lauf ohne Planung (--method ist, derselbe Seed, --reference); nur ungefähr perfekt, weil der Plan den
  Verlauf verschiebt
- ist: keine Planung, Dienstplan des Simulators; liefert die Vergleichswerte und die Wochenraster für perfekt
Zwei Kontrollen (19.12.), um Unterschiede zu ist einzuordnen:
- alle: jede echte Schicht aus dem Schichtvorrat an ihrem echten Tag, eingegeben wie ein Plan (Montag bis Samstag), also ohne Einsparung
- stoerung: wie ist, nur am Montag, 8.2., von 12 bis 13 Uhr niemand im Dienst; danach derselbe Dienstplan, der Unterschied zu ist ist also reiner Zufall
Schichtvorrat, Aktionen und Strafen wie in plan_staff_week.py; Berechtigung für W_-Schritte wie im Simulator (engine.eligible_for), für Aktionen wie dort.
Aktionen (A_/O_ außerhalb von Sessions) warten im Simulator nie; gezählt wird nur, ob ein Berechtigter im Dienst war (Aktionen der Simulation wie beim PSP
gewichtet mit dem Personenanteil im echten Log, sim_actions).

--replay ORDNER setzt die fertigen Pläne eines früheren Laufs (plaene.csv) wieder ein, ohne zu planen: derselbe Verlauf in 5 min. --events speichert alle Events.
--ersatzperson EVENTS.pkl (Versuch, 19.12.): Das Verlaufsmodell des Simulators sieht statt des wirklichen Bearbeiters einer Session eine zufällige Person, gezogen
aus allen, die diesen Schritt in EVENTS.pkl (Lauf ist) begonnen haben, abhängig nur von Fall, Schritt und Nummer der Session, also in allen Läufen gleich.
Dienstplan, Zuteilung und Warten bleiben echt. Was dann vom Unterschied zwischen zwei Läufen übrig bleibt, liegt nicht daran, wer gearbeitet hat.

Gemessen: Durchlaufzeit je Fall (erstes bis letztes Event), Wartezeit auf Mitarbeiter (engine.waits), Schichtstunden der Pläne, Aktionen mit Berechtigtem im Dienst.

Aufruf aus multi-instance/ (zuerst ist, dann die anderen mit demselben Seed):
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore simulate_staff_week.py --method ist --seed 0 --out results/einsatz_sim/s0_ist
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore simulate_staff_week.py --method psp --rho 1.0 --seed 0 --reference results/einsatz_sim/s0_ist \
        --out results/einsatz_sim/s0_psp_1.0
Probe: --stop 2016-02-22 beendet die Simulation an diesem Montag.
"""
import argparse
import bisect
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]

import plan_staff_week as psw  # noqa: E402
from plan_staff_week import (CASE, CHUNK, DAY, GAP, HOURS, KINDS, LIMIT, PRIOR, SUFFIXES, WORKDAYS, action_eligible, hour_of_week, kind_of,  # noqa: E402
                             monday, outside_events, placed, presence, shift_patterns, solve_week, stamp, suffix_actions)

HOUR = 3600.0
TRACK, FIRST, LAST = "2016-01-04", "2016-02-08", "2016-12-19"  # ab TRACK zählen simulierte Wochen; FIRST bis LAST wird geplant (Montage, wie plan_staff_week)
WINDOW = ("2016-02-08", "2016-11-28")  # Fälle, deren erstes Event hier liegt, gehen in die Durchlaufzeit ein (bis 24.12. meist fertig)
OPENING, CLOSING = ("start", "resume"), ("suspend", "complete", "ate_abort", "withdraw")


def utc_seconds(timestamp):
    """Zeitstempel der Engine (naive UTC) -> Sekunden."""
    return timestamp.replace(tzinfo=timezone.utc).timestamp()


class PlanRoster:
    """Dienstplan für die Engine: in geplanten Wochen der Plan der Woche, sonst der Dienstplan des Simulators (base)."""

    def __init__(self, base, system_users, starts, end):
        self.base, self.system_users, self.resources = base, set(system_users), base.resources
        self.starts, self.end = list(starts), end  # Montage 0:00 Ortszeit (Sekunden UTC) der geplanten Wochen, Ende der letzten
        self.blocks = {}  # Montag -> {Mitarbeiter: [(Beginn, Ende)]}; fehlt der Plan noch, ist niemand im Dienst

    def week_of(self, t):
        k = bisect.bisect_right(self.starts, t) - 1
        return self.starts[k] if k >= 0 and t < self.end else None

    def is_available(self, resource, current_time):
        if resource in self.system_users:
            return True
        t = utc_seconds(current_time)
        week = self.week_of(t)
        if week is None:
            return self.base.is_available(resource, current_time)
        return any(s < t + HOUR and e > t for s, e in self.blocks.get(week, {}).get(resource, ()))

    def on_duty(self, current_time):
        return {r for r in self.resources if r not in self.system_users and self.is_available(r, current_time)}


def sim_actions(frame, near, weights):
    """Aktionen der Simulation wie suffix_actions beim PSP: A_/O_-Events außerhalb von Sessions (auch nicht bis 60 s daneben), je Fall höchstens 10 min
    auseinander eine Aktion; Gewicht = Anteil, den im echten Log außerhalb von Sessions eine Person macht. Die Engine gibt solchen Events den letzten
    Mitarbeiter des Falls, auch der automatischen Stornierung; wer sie im Simulator macht, sagt also nichts."""
    out = outside_events(frame, near).sort_values([CASE, "sekunden"], kind="stable")
    new = (out[CASE] != out[CASE].shift()) | (out["sekunden"] - out["sekunden"].shift() > GAP)
    first = out[new.to_numpy()]
    acts = pd.DataFrame({"fall": first[CASE].to_numpy(), "zeit": first["sekunden"].to_numpy(), "typ": first["concept:name"].map(kind_of).to_numpy(),
                         "gewicht": first["concept:name"].map(weights).fillna(0.0).to_numpy()})
    return acts[acts["gewicht"] > 0].reset_index(drop=True)


def replace_holders(events_file, seed):
    """Case.holder liefert nur noch den Eingang des Verlaufsmodells; hier (nur im laufenden Prozess) durch eine vom Plan unabhängige Person ersetzt."""
    import hashlib
    from simulation.case_engine_lifecycle_aware import Case
    e = pd.read_pickle(events_file)
    e = e[e["concept:name"].str.startswith("W_") & e["lifecycle:transition"].isin(OPENING)]
    people = {a: g.to_numpy() for a, g in e.groupby("concept:name")["org:resource"]}
    original = Case.holder

    def holder(self, activity):
        real = original(self, activity)
        if real is None:
            return None
        step = activity if activity in self.sessions else next(reversed(self.sessions))
        if step not in people:
            return real
        done = sum(1 for x in self.prefix if x["concept:name"] == step and x["lifecycle:transition"] in CLOSING)  # bleibt während einer Session gleich
        number = int.from_bytes(hashlib.blake2b(f"{seed}|{self.case_id}|{step}|{done}".encode(), digest_size=8).digest(), "little")
        return people[step][number % len(people[step])]

    Case.holder = holder


class Tracker:
    """Liest die simulierten Events wochenweise: W_-Sessions und Aktionen je Schritt bzw. Art und Stunde, getrennt nach am Montag offenen und übrigen Fällen."""

    def __init__(self, activities, weeks, weights):
        self.weights = weights
        self.number = {a: k for k, a in enumerate(activities)}
        self.A, self.G = len(activities), len(KINDS)
        self.weeks = weeks  # Montage (Sekunden UTC), aufsteigend
        self.ptr, self.carry = 0, []
        self.open, self.sessions, self.first = {}, [], {}  # (Fall, Schritt) -> Zeile; [Fall, Nummer, Beginn, Ende]; Montag -> erste Session ab dann
        self.open_cases, self.grids, self.act_grids, self.actions = {}, {}, {}, {}

    def read(self, engine):
        rows = self.carry
        for e in engine.events[self.ptr:]:
            activity, lifecycle, case, t = e["concept:name"], e["lifecycle:transition"], e[CASE], utc_seconds(e["time:timestamp"])
            if activity.startswith("W_"):
                key = (case, activity)
                if lifecycle in OPENING and key not in self.open:
                    self.open[key] = len(self.sessions)
                    self.sessions.append([case, self.number.get(activity, -1), t, np.nan])
                elif lifecycle in CLOSING and key in self.open:
                    self.sessions[self.open.pop(key)][3] = t
            rows.append((case, activity, e["org:resource"], t))
        self.ptr = len(engine.events)
        return rows

    def turn(self, engine, now, k):
        """Montag k beginnt (now: etwas danach): die Woche davor abschließen, die offenen Fälle merken."""
        rows = self.read(engine)
        T = self.weeks[k]
        starts = [s[2] for s in self.sessions]
        self.first[T] = bisect.bisect_left(starts, T, lo=self.first.get(self.weeks[k - 1], 0) if k else 0)
        self.carry = [r for r in rows if r[3] >= T]
        if k:
            M = self.weeks[k - 1]
            begin = monday(M)
            opened = self.open_cases[M]
            grid = np.zeros((2, self.A, HOURS))
            part = [s for s in self.sessions[self.first[M]:self.first[T]] if s[1] >= 0]
            if part:
                start = np.array([s[2] for s in part])
                end = np.array([s[3] for s in part])
                length = np.clip(np.where(np.isnan(end), T - start, end - start), 0, LIMIT)
                flag = np.array([0 if s[0] in opened else 1 for s in part])
                np.add.at(grid, (flag, np.array([s[1] for s in part]), hour_of_week(start, begin)), length / 60)
            self.grids[M] = grid
            frame = pd.DataFrame([r for r in rows if M <= r[3] < T], columns=[CASE, "concept:name", "org:resource", "sekunden"])
            lo = self.first.get(self.weeks[k - 2], 0) if k >= 2 else 0
            near = pd.DataFrame(self.sessions[lo:], columns=["case", "schritt", "start", "end"])
            near["end"] = near["end"].fillna(now)
            acts = sim_actions(frame, near, self.weights) if len(frame) else pd.DataFrame(columns=["fall", "zeit", "typ", "gewicht"])
            acts = acts[(acts["zeit"] >= M) & (acts["zeit"] < T)].reset_index(drop=True)
            act_grid = np.zeros((2, self.G, HOURS))
            if len(acts):
                flag = np.array([0 if c in opened else 1 for c in acts["fall"]])
                np.add.at(act_grid, (flag, acts["typ"].to_numpy(dtype=int), hour_of_week(acts["zeit"].to_numpy(), begin)), acts["gewicht"].to_numpy())
            self.act_grids[M], self.actions[M] = act_grid, acts
        self.open_cases[T] = {c.case_id for c in engine.cases.values() if c.prefix}

    def history(self, T):
        """Die PRIOR Wochen vor T (Montage), die schon abgeschlossen sind."""
        k = self.weeks.index(T)
        return [self.weeks[j] for j in range(max(0, k - PRIOR), k) if self.weeks[j] in self.grids]


def psp_week(engine, sampler, config, now, begin, activities, weights, seed, k):
    """PSP-Bedarf der offenen simulierten Fälle (wie plan_staff_week.draw_suffixes): Minuten je Schritt und Stunde und erwartete Aktionen je Art und Stunde."""
    import torch
    from batch_allocation.contracts import Binding, CaseState
    from batch_allocation.sessions import observed, parse
    number = {a: j for j, a in enumerate(activities)}
    states = []
    for case in engine.cases.values():
        if not case.prefix:
            continue
        prefix = tuple(case.prefix)
        counts, opened = observed(prefix)
        last = utc_seconds(prefix[-1]["time:timestamp"])
        states.append(CaseState(case.case_id, prefix, last, counts, tuple(Binding(a, None, last) for a in opened)))
    torch.manual_seed(int(np.random.SeedSequence([seed, k]).generate_state(1)[0]))
    got, acts = [], []
    for c0 in range(0, len(states), CHUNK):
        part = states[c0:c0 + CHUNK]
        for state, (draws, _) in zip(part, sampler._fill([(s, config.samples) for s in part], now)):
            n = max(len(draws), 1)
            known = {b.activity: b.since for b in state.running}
            for events, ended in draws:
                for s in parse(events, ended, state.counts, known, config.base_events):
                    if not s.known and s.activity in number and now <= s.start < now + 7 * DAY:
                        got.append((number[s.activity], s.start, np.nan if s.end is None else s.end, n))
                acts += [(g, t, w / n) for g, t, w in suffix_actions(events, known, weights) if now <= t < now + 7 * DAY]
    grid, act_grid = np.zeros((len(activities), HOURS)), np.zeros((len(KINDS), HOURS))
    if got:
        st = pd.DataFrame(got, columns=["schritt", "start", "ende", "n"])
        st["dauer"] = (st["ende"] - st["start"]).clip(0, LIMIT)
        st["dauer"] = st["dauer"].fillna(st.groupby("schritt")["dauer"].transform("mean")).fillna(0.0)
        np.add.at(grid, (st["schritt"].to_numpy(), hour_of_week(st["start"].to_numpy(), begin)), st["dauer"].to_numpy() / 60 / st["n"].to_numpy())
    if acts:
        a = np.array(acts)
        np.add.at(act_grid, (a[:, 0].astype(int), hour_of_week(a[:, 1], begin)), a[:, 2])
    return grid, act_grid, len(states)


def coverage(roster, acts, act_eligible):
    """Anteil der Aktionen (gewichtet), zu deren Zeit (volle Stunde, wie die Engine) ein für ihre Art Berechtigter im Dienst ist."""
    if not len(acts):
        return np.nan, {}
    cache, hit = {}, []
    for t, g in zip(acts["zeit"].to_numpy(), acts["typ"].to_numpy(dtype=int)):
        hour = float(t // HOUR * HOUR)
        if (hour, g) not in cache:
            moment = datetime.fromtimestamp(hour, tz=timezone.utc).replace(tzinfo=None)
            cache[hour, g] = any(roster.is_available(r, moment) for r in act_eligible[g])
        hit.append(cache[hour, g])
    hit, w = np.array(hit, dtype=float), acts["gewicht"].to_numpy(dtype=float)
    kinds = acts["typ"].to_numpy(dtype=int)
    return float((hit * w).sum() / w.sum()), {KINDS[g]: float((hit * w)[kinds == g].sum() / w[kinds == g].sum()) for g in np.unique(kinds)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--method", choices=["ist", "perfekt", "ueblich", "psp", "alle", "stoerung"], required=True)
    parser.add_argument("--rho", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--reference", type=Path, default=None, help="Ordner des ist-Laufs mit demselben Seed (für perfekt)")
    parser.add_argument("--replay", type=Path, default=None, help="Ordner eines früheren Laufs: dessen Pläne abspielen statt neu planen")
    parser.add_argument("--events", action="store_true", help="alle Events als events.pkl speichern")
    parser.add_argument("--ersatzperson", type=Path, default=None, help="events.pkl des Laufs ist: zufällige Person als Modelleingang (Versuch)")
    parser.add_argument("--stop", default=None, help="Simulation an diesem Montag beenden (Probe)")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    reference_dir = args.reference.resolve() if args.reference else None  # vor dem Laden: load_dataset wechselt das Arbeitsverzeichnis
    surrogate = args.ersatzperson.resolve() if args.ersatzperson else None
    replay = None
    if args.replay:
        old = pd.read_csv(args.replay.resolve() / "plaene.csv", dtype={"mitarbeiter": str})
        replay = {w: list(zip(g["mitarbeiter"], g["bloecke"], g["tag"])) for w, g in old.groupby("woche")}
    out.mkdir(parents=True, exist_ok=False)
    if args.method == "perfekt" and args.reference is None and replay is None:
        parser.error("perfekt braucht --reference")
    began = time.time()

    import tensorflow as tf
    tf.config.set_visible_devices([], "GPU")  # die GPU gehört dem PSP
    import torch
    torch.set_num_threads(2)
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    from preprocessing import preprocess
    from simulation.case_engine_lifecycle_aware import build_engine
    from simulation.dataset_simulator import Simulator, model_folder
    from measure_coverage import requests_of

    log = preprocess("bpic17", load_dataset("bpic17")[0], verbose=False)
    real = log.copy()
    real[CASE] = real[CASE].astype(str)
    real["sekunden"] = (pd.to_datetime(real["time:timestamp"], utc=True) - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds()
    real = real.sort_values([CASE, "sekunden"], kind="stable").reset_index(drop=True)
    sessions = requests_of(real.assign(**{"time:timestamp": pd.to_datetime(real["sekunden"], unit="s")}))
    activities = sorted(sessions["activity"].unique())
    weights = outside_events(real, sessions).groupby("concept:name")["mensch"].mean().to_dict()
    act_eligible = action_eligible(real)
    days = shift_patterns(real)
    pool = days.groupby(["resource", "monat", "bloecke"], sort=False).agg(anzahl=("datum", "size"), stunden=("stunden", "first"), tage=("datum", list)).reset_index()
    pool["anwesend"] = [presence(b) for b in pool["bloecke"]]
    remaining = pool["anzahl"].to_numpy().copy()
    n_cases = real[CASE].nunique()
    del real, sessions
    print(f"Log geladen: {n_cases:,} Fälle, {len(pool):,} Schichten je Mitarbeiter und Monat, {time.time() - began:.0f} s", flush=True)

    engine = build_engine(log, n_cases, args.seed, model_folder("bpic17"), allocation="learned", dataset="bpic17", permissions="ordinor")
    if surrogate:
        replace_holders(surrogate, args.seed)
    engine.set_policy(None, Simulator("bpic17", log).points)
    eligible = {k: set(engine.eligible_for(a)) for k, a in enumerate(activities)}
    print("Berechtigte je Schritt (Simulator):", {a: len(eligible[k]) for k, a in enumerate(activities)}, "Systemnutzer:", sorted(engine.system_users), flush=True)

    weeks = [stamp(d) for d in pd.date_range(TRACK, pd.Timestamp(LAST) + pd.Timedelta(days=14), freq="7D")]
    planned = [stamp(d) for d in pd.date_range(FIRST, LAST, freq="7D")]
    starts, end = planned, stamp(pd.Timestamp(LAST) + pd.Timedelta(days=7))
    if args.method == "ist":
        starts = []
    elif args.method == "stoerung":
        starts, end = [planned[0] + 12 * HOUR], planned[0] + 13 * HOUR
    roster = PlanRoster(engine.allocator.availability, engine.system_users, starts, end)
    engine.allocator.availability = roster
    tracker = Tracker(activities, weeks, weights)
    reference = None
    if args.method == "perfekt" and replay is None:
        ref = np.load(reference_dir / "raster.npz")
        reference = {float(m): (a, g) for m, a, g in zip(ref["montage"], ref["arbeit"], ref["aktionen"])}
    sampler = config = None
    if args.method == "psp" and replay is None:
        from batch_allocation.config import load_config
        from calendar_sampler import CalendarSampler
        config = load_config(base_events=60, max_extra_events=0, samples=SUFFIXES)
        sampler = CalendarSampler(config, psw.RUN / "checkpoints/ep001")
    stop = stamp(args.stop) if args.stop else None
    rows, plans, used = [], [], {}
    clock = {"k": 0}

    def observe(now, engine):
        k = clock["k"]
        if k >= len(weeks) or now < weeks[k]:
            return
        clock["k"] += 1
        T = weeks[k]
        t0 = time.time()
        tracker.turn(engine, now, k)
        if stop is not None and T >= stop:
            engine.queue.clear()
            return
        if T not in planned or args.method in ("ist", "stoerung"):
            return
        begin = monday(T)
        if replay is not None:
            number = {(str(r), " + ".join(f"{a:05.2f}-{b:05.2f}" for a, b in bl), str(m)): p
                      for p, (r, bl, m) in enumerate(zip(pool["resource"], pool["bloecke"], pool["monat"]))}
            chosen = [(number[who, text, tag[:7]], (pd.Timestamp(tag) - pd.Timestamp(begin.date())).days) for who, text, tag in replay[str(begin.date())]]
            roster.blocks[T] = placed(pool, chosen, begin)
            rows.append({"woche": begin.date(), "stunden": float(sum(pool["stunden"].iat[p] for p, _ in chosen)), "schichten": len(chosen)})
            return
        if args.method == "alle":
            dates = {(begin + pd.Timedelta(days=d)).date(): d for d in range(WORKDAYS)}
            chosen = [(p, dates[d]) for p, tage in enumerate(pool["tage"]) for d in (pd.Timestamp(x).date() for x in tage) if d in dates]
            roster.blocks[T] = placed(pool, chosen, begin)
            rows.append({"woche": begin.date(), "stunden": float(sum(pool["stunden"].iat[p] for p, _ in chosen)), "schichten": len(chosen)})
            return
        hist = tracker.history(T)
        work = lambda m: tracker.grids[m].sum(0)
        acts = lambda m: tracker.act_grids[m].sum(0)
        other_work = np.mean([tracker.grids[m][1] for m in hist], axis=0)
        other_acts = np.mean([tracker.act_grids[m][1] for m in hist], axis=0)
        info = {}
        if args.method == "ueblich":
            demand, act_demand = np.mean([work(m) for m in hist], axis=0), np.mean([acts(m) for m in hist], axis=0)
        elif args.method == "perfekt":
            demand, act_demand = reference[T]
        else:
            t1 = time.time()
            grid, act_grid, n_open = psp_week(engine, sampler, config, now, begin, activities, weights, args.seed, k)
            demand, act_demand = grid + other_work, act_grid + other_acts
            info = {"psp_s": round(time.time() - t1), "offene_faelle": n_open}
        months = [(begin + pd.Timedelta(days=d)).to_period("M") for d in range(WORKDAYS)]
        chosen, slack, missing, dropped, act_dropped, status = solve_week(demand, act_demand, pool, remaining, months, eligible, act_eligible, args.rho)
        for p, _ in chosen:
            remaining[p] -= 1
        roster.blocks[T] = placed(pool, chosen, begin)
        used[T] = (demand, act_demand)
        hours = float(sum(pool["stunden"].iat[p] for p, _ in chosen))
        rows.append({"woche": begin.date(), "stunden": hours, "schichten": len(chosen), "bedarf_h": demand.sum() / 60, "aktionen_erwartet": act_demand.sum(),
                     "fehlmenge_plan_h": slack / 60, "aktionen_ungedeckt_plan": missing, "loeser": status, "sekunden": round(time.time() - t0), **info})
        for p, d in chosen:
            plans.append({"woche": begin.date(), "tag": (begin + pd.Timedelta(days=d)).date(), "mitarbeiter": pool["resource"].iat[p],
                          "bloecke": " + ".join(f"{a:05.2f}-{b:05.2f}" for a, b in pool["bloecke"].iat[p]), "stunden": pool["stunden"].iat[p]})
        print(f"{begin.date()} {args.method} rho {args.rho}: {len(chosen)} Schichten, {hours:.0f} h, Bedarf {demand.sum() / 60:.0f} h, Aktionen {act_demand.sum():.0f}, "
              f"{status}, {info}, Sim-Zeit bis hier {time.time() - began:.0f} s", flush=True)

    engine.observer, engine.observe_seconds = observe, 60.0
    t_sim = time.time()
    events = pd.DataFrame(engine.run(n_cases))
    print(f"Simulation fertig: {len(events):,} Events, {time.time() - t_sim:.0f} s", flush=True)

    if args.events:
        events.to_pickle(out / "events.pkl")

    # Ergebnisse
    events["sekunden"] = pd.to_datetime(events["time:timestamp"]).astype("int64") / 1e9
    cases = events.groupby(CASE).agg(erstes=("sekunden", "min"), letztes=("sekunden", "max"), events=("sekunden", "size"))
    w_open = events["concept:name"].str.startswith("W_") & events["lifecycle:transition"].isin(OPENING)
    cases["arbeitsschritte"] = events[w_open].groupby(CASE).size().reindex(cases.index, fill_value=0)
    waits = pd.DataFrame(engine.waits, columns=["case", "activity", "lifecycle", "seconds", "reason"])
    cases["warten_h"] = waits.groupby("case")["seconds"].sum().reindex(cases.index, fill_value=0.0) / 3600
    cases["warten_ueber_1h"] = waits[waits["seconds"] > 3600].groupby("case").size().reindex(cases.index, fill_value=0)
    cases["dlz_tage"] = (cases["letztes"] - cases["erstes"]) / DAY
    cases.reset_index().to_csv(out / "faelle.csv.gz", index=False)
    waits.to_csv(out / "wartezeiten.csv.gz", index=False)
    lo, hi = stamp(WINDOW[0]), stamp(WINDOW[1])
    inside = cases[(cases["erstes"] >= lo) & (cases["erstes"] < hi)]

    # Aktionen: Berechtigter im Dienst? (für alle Wochen, die der Tracker abgeschlossen hat)
    week_rows = {r["woche"]: r for r in rows}
    table = []
    for M in planned:
        if M not in tracker.actions:
            continue
        share, per_kind = coverage(roster, tracker.actions[M], act_eligible)
        key = monday(M).date()
        table.append({**week_rows.get(key, {"woche": key}), "aktionen": tracker.actions[M]["gewicht"].sum(), "aktion_im_dienst": share,
                      **{f"im_dienst_{name}": v for name, v in per_kind.items()}, "arbeit_sim_h": tracker.grids[M].sum() / 60})
    weekly = pd.DataFrame(table)
    weekly.to_csv(out / "wochen.csv", index=False)
    pd.DataFrame(plans).to_csv(out / "plaene.csv", index=False)
    done = [m for m in weeks if m in tracker.grids]
    np.savez_compressed(out / "raster.npz", montage=np.array(done), arbeit=np.array([tracker.grids[m].sum(0) for m in done]),
                        aktionen=np.array([tracker.act_grids[m].sum(0) for m in done]), arbeit_offen=np.array([tracker.grids[m][0] for m in done]),
                        bedarf_montage=np.array(list(used)), bedarf=np.array([v[0] for v in used.values()]) if used else np.zeros(0),
                        aktionen_bedarf=np.array([v[1] for v in used.values()]) if used else np.zeros(0))
    summary = {"verfahren": args.method, "rho": args.rho if args.method in ("perfekt", "ueblich", "psp") else None, "seed": args.seed, "faelle_fenster": len(inside),
               "dlz_mittel_tage": inside["dlz_tage"].mean(), "dlz_median_tage": inside["dlz_tage"].median(), "dlz_p90_tage": inside["dlz_tage"].quantile(0.9),
               "warten_je_fall_h": inside["warten_h"].mean(), "arbeitsschritte_je_fall": inside["arbeitsschritte"].mean(),
               "anteil_schritte_ueber_1h": inside["warten_ueber_1h"].sum() / max(inside["arbeitsschritte"].sum(), 1),
               "stunden_je_woche": weekly["stunden"].mean() if "stunden" in weekly else np.nan,
               "aktion_im_dienst": weekly["aktion_im_dienst"].mean() if len(weekly) else np.nan,
               "erzwungen": engine.forced_assignments, "abgeschnitten": len(engine.truncated_cases),
               "warten_gesamt_h_je_fall_nach_grund": {r: s / 3600 / max(len(cases), 1) for r, s in engine.waiting_seconds.items()},
               "laufzeit_s": round(time.time() - began)}
    (out / "zusammenfassung.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    (out / "run.json").write_text(json.dumps({**{k: str(v) for k, v in vars(args).items()}, "simulator": "bpic17, unverändert; Dienstplan von außen ersetzt",
                                              "zuteilung": "learned", "berechtigung": "ordinor, mindestens 30 Ausführungen", "control_flow": "Bank"},
                                             indent=1, ensure_ascii=False), encoding="utf-8")
    print("ERGEBNIS", json.dumps(summary, ensure_ascii=False, default=float), flush=True)


if __name__ == "__main__":
    main()
