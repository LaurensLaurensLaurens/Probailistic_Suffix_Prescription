"""
Personaleinsatz der nächsten Woche aus der PSP-Vorhersage (Vorgabe des Nutzers, 15.12.2026).

Am Sonntag sagt das PSP (Kalender-Zeit, Epoche 1) für jede Stunde der Woche und jeden W_-Schritt die Arbeit voraus: gezogene Sessions der offenen Fälle mit ihrer
gezogenen Dauer (Start bis Ende, höchstens 2 h), gemittelt über 300 Suffixe je Fall (Läufe bis 15.12. hatten 100, samples aus config.yaml). Arbeit, die das PSP nicht sehen kann (neue Anträge, nicht offene Fälle), kommt als Mittel
der 4 Wochen davor dazu. Ein ganzzahliges Programm (HiGHS über scipy.milp) setzt dann die Mitarbeiter ein:
- Schichten: Jeder Mitarbeiter hat je Monat genau die Schichten, die er in diesem Monat gearbeitet hat (Blöcke vom ersten bis zum letzten Event, getrennt bei Pausen
  über 60 Minuten, auf Viertelstunden gerundet; Tage mit mindestens 5 Events). Jede Schicht ist im Monat höchstens so oft einsetzbar, wie er sie gearbeitet hat; den Tag
  wählt das Programm (Mo-Sa, im selben Monat). Höchstens eine Schicht je Mitarbeiter und Tag, niemand muss arbeiten. In früheren Wochen des Monats eingesetzte Schichten
  sind verbraucht.
- Berechtigung: Schritt a nur für Mitarbeiter, die a im Log mindestens 30-mal ausgeführt haben (haben das weniger als 3 geschafft: mindestens einmal).
- Jede Stunde Anwesenheit gibt rho x 60 Minuten Arbeit (rho 1: ohne Pause durcharbeiten; kleiner = Puffer).
- Jede Arbeit muss spätestens in der nächsten Stunde begonnen sein, in der jemand da sein kann; Arbeit in Stunden, in denen niemand da sein kann (Nacht, Sonntag),
  zählt für die nächste mögliche Stunde.
- Aktionen (Wunsch des Nutzers, 16.12.2026): Menschliche A_/O_-Events außerhalb jeder W_-Session des Falls (bis 60 s neben einer Session zählt als darin) sind
  Zeitpunkte ohne Dauer; ihre Zeit wird nicht verändert und sie belegen keine Kapazität. Events derselben Person im selben Fall höchstens 10 min auseinander sind eine
  Aktion; ihre Art ist die Gruppe des ersten Events (GROUPS). In jeder Stunde mit erwarteten Aktionen einer Art soll ein für die Art Berechtigter anwesend sein
  (Berechtigung wie oben, Zählung je Aktivität der Gruppe); fehlt er, kostet das ACTION_PENALTY je erwarteter Aktion. PSP-Aktionen: gezogene A_/O_-Events außerhalb
  gezogener Sessions, gewichtet mit dem Anteil, den im echten Log außerhalb von Sessions eine Person (nicht User_1) ausführt (das PSP zieht keine Ressource).
  Sessiongrenze ist nur ein Event, das wirklich öffnet (start/resume eines nicht offenen Schritts) oder schließt (suspend/complete/ate_abort/withdraw eines offenen);
  sonst fiele O_Accepted, das im Log in derselben Sekunde wie das ate_abort eines pausierten Schritts steht, fast immer weg.
- Ziel: wenigste Schichtstunden; Arbeit, die so nicht zu decken ist, nur gegen hohe Strafe.
Vergleich: perfekte Voraussicht (echte Arbeit der Woche), üblich (Mittel der 4 Wochen davor), Ist (die echten Schichten der Woche, ohne Planung).
Bewertung: Nachspiel mit den echten Aufgaben der Woche (echter Start = frühester Beginn, echte Dauer): Jede Aufgabe geht an den berechtigten Eingeteilten, der sie am
frühesten beginnen kann (nur innerhalb seiner Blöcke, eine Aufgabe nach der anderen). Eine Aktion ist sofort bedient, wenn zu ihrem echten Zeitpunkt ein für ihre
Art berechtigter Eingeplanter in einem seiner Blöcke ist; sonst wartet sie bis zum nächsten Blockbeginn eines Berechtigten (keiner in der Woche: aktion_niemand).
Vorsicht: Für Trainingsfälle hat das PSP die Suffixe im Training gesehen; seine Abweichung wird für Test- und Trainingsfälle getrennt ausgegeben.

Aufruf aus multi-instance/ (GPU zum Ziehen, einmalig rund 45 Minuten, Ziehungen 2,1 GB; danach rund 1,5 h nur CPU; Lauf 16.12. zusammen 2 h 17 min):
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore plan_staff_week.py --out results/einsatzplan_aktionen
Probe ohne PSP: ... plan_staff_week.py --out results/einsatzplan_probe --weeks 2 --without-psp
"""
import argparse
import gc
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

import check_week_forecast as week
from check_week_forecast import CASE, TERMINAL

DAY, LIMIT, PAUSE, LEAST, HOURS, WORKDAYS, M = 86400.0, 7200.0, 3600.0, 5, 168, 6, 100
SYSTEM, ELIGIBLE, PRIOR = "User_1", 30, 4
RHOS = [0.5, 0.75, 1.0]
PENALTY = 100.0  # Stunden je Stunde ungedeckter Arbeit
SUFFIXES, CHUNK = 300, 400  # Suffixe je Fall (Vorgabe des Nutzers); Fälle je Ziehblock
# Aktionen außerhalb jeder W_-Session (16.12.2026): Zeitpunkte ohne Dauer, für die ein Berechtigter anwesend sein muss. Art = Gruppe ihres ersten Events.
GROUPS = {"Angebot annehmen": ("O_Accepted", "A_Pending"), "Antrag annehmen": ("A_Accepted",),
          "Angebot erstellen und senden": ("O_Create Offer", "O_Created", "O_Sent (mail and online)", "O_Sent (online only)"),
          "Ablehnen": ("A_Denied", "O_Refused"), "Stornieren": ("A_Cancelled", "O_Cancelled"), "Rücklauf erfassen": ("O_Returned",)}
KINDS = list(GROUPS) + ["sonstige"]
GROUP_OF = {a: k for k, g in enumerate(GROUPS.values()) for a in g}
NEAR, GAP = 60.0, 600.0  # bis 60 s neben einer Session zählt als in der Session; Events derselben Aktion höchstens 10 min auseinander
ACTION_PENALTY = PENALTY  # Strafe je erwarteter Aktion, für die in ihrer Stunde kein Berechtigter da ist
TZ = "Europe/Amsterdam"
RUN = week.FOLDER.parents[1] / "scripts/results_100k/kalender_zeit_20261214"
EXAMPLE = "2016-09-12"
DATA = {}  # wird vor dem Verteilen auf Prozesse gefüllt


def monday(now):
    """Montag 0 Uhr Ortszeit, ohne Zeitzone."""
    return pd.Timestamp(now, unit="s", tz="UTC").tz_convert(TZ).tz_localize(None).normalize()


def stamp(local):
    """Ortszeit ohne Zeitzone -> Sekunden UTC."""
    return pd.Timestamp(local).tz_localize(TZ).timestamp()


def hour_of_week(seconds, start):
    local = pd.to_datetime(np.asarray(seconds, dtype=float), unit="s", utc=True).tz_convert(TZ).tz_localize(None)
    return np.clip(np.floor((local - start).total_seconds().to_numpy() / 3600).astype(int), 0, HOURS - 1)


def shift_patterns(log):
    """Je Mitarbeitertag die Blöcke (Ortszeit in Stunden, Viertelstunden) und die Stunden."""
    e = log.loc[log["org:resource"].astype(str) != SYSTEM, ["org:resource", "sekunden"]].dropna()
    local = pd.to_datetime(e["sekunden"], unit="s", utc=True).dt.tz_convert(TZ).dt.tz_localize(None)
    e = e.assign(datum=local.dt.normalize(), h=(local - local.dt.normalize()).dt.total_seconds() / 3600)
    rows = []
    for (who, day), g in e.groupby(["org:resource", "datum"], sort=False):
        if len(g) < LEAST:
            continue
        h = np.sort(g["h"].to_numpy())
        cut = np.flatnonzero(np.diff(h) > PAUSE / 3600)
        blocks = []
        for a, b in zip(np.floor(np.r_[h[0], h[cut + 1]] * 4) / 4, np.ceil(np.r_[h[cut], h[-1]] * 4) / 4):
            b = max(b, a + 0.25)
            if blocks and a <= blocks[-1][1]:
                blocks[-1] = (blocks[-1][0], max(blocks[-1][1], b))
            else:
                blocks.append((a, b))
        rows.append({"resource": str(who), "datum": day, "monat": day.to_period("M"), "bloecke": tuple(blocks), "stunden": sum(b - a for a, b in blocks)})
    return pd.DataFrame(rows)


def presence(blocks):
    """Anwesende Minuten je Uhrzeitstunde 0..23."""
    v = np.zeros(24)
    for a, b in blocks:
        for h in range(int(a), int(np.ceil(b))):
            v[min(h, 23)] += 60 * max(0.0, min(b, h + 1) - max(a, h))
    return v


def kind_of(activity):
    return GROUP_OF.get(activity, len(GROUPS))


def outside_events(log, sessions):
    """A_/O_-Events, die in keiner W_-Session des Falls liegen, auch nicht bis 60 s davor oder danach. Spalte mensch: von einer Person, nicht vom System."""
    e = log.loc[~log["concept:name"].str.startswith("W_"), [CASE, "concept:name", "org:resource", "sekunden"]].reset_index(drop=True)
    t = e["sekunden"].to_numpy()
    busy = {case: (g["start"].to_numpy() - NEAR, g["end"].to_numpy() + NEAR) for case, g in sessions.groupby("case")}
    inside = np.zeros(len(e), dtype=bool)
    for case, ix in e.groupby(CASE, sort=False).indices.items():
        if case in busy:
            a, b = busy[case]
            inside[ix] = ((a[None, :] <= t[ix, None]) & (t[ix, None] <= b[None, :])).any(1)
    out = e[~inside].copy()
    out["mensch"] = out["org:resource"].map(lambda r: isinstance(r, str) and r != SYSTEM)
    return out


def real_actions(out):
    """Aktionen von Menschen: Events derselben Person im selben Fall, höchstens 10 min auseinander; Zeitpunkt und Art des ersten Events."""
    h = out[out["mensch"]].sort_values([CASE, "sekunden"], kind="stable")
    new = (h[CASE] != h[CASE].shift()) | (h["org:resource"] != h["org:resource"].shift()) | (h["sekunden"] - h["sekunden"].shift() > GAP)
    first = h[new.to_numpy()]
    return pd.DataFrame({"fall": first[CASE].to_numpy(), "person": first["org:resource"].astype(str).to_numpy(), "zeit": first["sekunden"].to_numpy(),
                         "typ": first["concept:name"].map(kind_of).to_numpy()})


def action_eligible(log):
    """Berechtigt für eine Art: hat ein Event ihrer Gruppe mindestens 30-mal gemacht (schaffen das weniger als 3: mindestens einmal)."""
    e = log[~log["concept:name"].str.startswith("W_")]
    e = e[e["org:resource"].map(lambda r: isinstance(r, str) and r != SYSTEM)]
    count = e.groupby(["concept:name", "org:resource"]).size()
    found = {}
    for k in range(len(KINDS)):
        mine = count[[kind_of(a) == k for a in count.index.get_level_values(0)]]
        best = mine.groupby(level=1).max() if len(mine) else pd.Series(dtype=int)
        found[k] = set(best.index[best >= ELIGIBLE]) if (best >= ELIGIBLE).sum() >= 3 else set(best.index)
    return found


def suffix_actions(events, known, weights):
    """Aktionen eines gezogenen Suffixes: A_/O_-Events, während keine W_-Session offen ist und nicht bis 60 s neben Beginn oder Ende einer Session,
    hintereinander höchstens 10 min auseinander. Gewicht: Anteil der Events dieser Aktivität außerhalb von Sessions, die im Log eine Person macht
    (das PSP zieht keine Mitarbeiter, Systemereignisse wie die automatische Stornierung sonst mitgezählt). Liefert [(Art, Zeitpunkt, Gewicht)]."""
    from batch_allocation.sessions import CLOSING, OPENING, split
    opened, marks, cand = set(known), [], []
    for label, t in events:
        activity, lifecycle = split(label)
        if activity.startswith("W_"):
            # nur echte Grenzen: ein Beginn, der eine Session öffnet, ein Ende, das eine offene schließt (ate_abort eines pausierten Schritts ist keine;
            # genau dabei passiert im Log meist O_Accepted > A_Pending)
            if lifecycle in OPENING and activity not in opened:
                opened.add(activity)
                marks.append(t)
            elif lifecycle in CLOSING and activity in opened:
                opened.discard(activity)
                marks.append(t)
            cand.append(None)
        else:
            cand.append((activity, t) if not opened else None)
    marks = np.sort(np.asarray(marks))
    found, last = [], None
    for c in cand:
        if c is not None and len(marks):
            k = np.searchsorted(marks, c[1])
            if (k < len(marks) and marks[k] - c[1] <= NEAR) or (k > 0 and c[1] - marks[k - 1] <= NEAR):
                c = None
        if c is None:
            last = None
            continue
        if last is None or c[1] - last > GAP:
            found.append((kind_of(c[0]), c[1], weights.get(c[0], 0.0)))
        last = c[1]
    return found


def to_possible(x, possible):
    """Bedarf in Stunden ohne mögliche Anwesenheit zur nächsten möglichen Stunde; liefert auch, was am Wochenende übrig bleibt."""
    out, carry = np.zeros_like(x), np.zeros(x.shape[0])
    for t in range(HOURS):
        carry += x[:, t]
        if possible[t]:
            out[:, t], carry = carry, np.zeros(x.shape[0])
    return out, carry.sum()


def solve_week(demand, acts, pool, remaining, months, eligible, act_eligible, rho):
    """Wenigste Schichtstunden für die Woche. demand: Minuten je Schritt und Stunde der Woche; acts: erwartete Aktionen je Art und Stunde.
    Liefert gewählte (Muster, Tag), Fehlmenge (Minuten-Stunden), ungedeckte Aktionen, verworfene Arbeit, verworfene Aktionen, Status."""
    cand = [(p, d) for d in range(WORKDAYS) for p in np.flatnonzero((pool["monat"] == months[d]).to_numpy()) if remaining[p] > 0]
    pres = np.stack(pool["anwesend"].to_numpy())
    possible = np.zeros(HOURS, dtype=bool)
    for p, d in cand:
        possible[d * 24: d * 24 + 24] |= pres[p] > 0
    need, dropped = to_possible(demand, possible)
    act_need, act_dropped = to_possible(acts, possible)
    steps = np.flatnonzero(need.sum(1) > 0)
    hours = np.flatnonzero(possible)
    who = pool["resource"].to_numpy()

    cost, kind, ub, rows, cols, vals, lower, upper = [], [], [], [], [], [], [], []
    def var(c, integer, top=np.inf):
        cost.append(c)
        kind.append(integer)
        ub.append(1.0 if integer else top)
        return len(cost) - 1
    def row(entries, lo, hi):
        r = len(lower)
        for col, val in entries:
            rows.append(r)
            cols.append(col)
            vals.append(val)
        lower.append(lo)
        upper.append(hi)

    n = {(p, d): var(pool["stunden"].iat[p], True) for p, d in cand}
    by_pattern, by_person = {}, {}
    for p, d in cand:
        by_pattern.setdefault(p, []).append(n[p, d])
        by_person.setdefault((who[p], d), []).append(p)
    for p, cols_p in by_pattern.items():
        row([(c, 1.0) for c in cols_p], -np.inf, remaining[p])
    served = {(a, t): [] for a in steps for t in hours}
    for (person, d), pats in by_person.items():
        row([(n[p, d], 1.0) for p in pats], -np.inf, 1.0)
        mine = [a for a in steps if person in eligible[a]]
        if not mine:
            continue
        for h in np.flatnonzero(pres[pats].sum(0) > 0):
            z = {a: var(0.0, False) for a in mine}
            for a, c in z.items():
                served[a, d * 24 + h].append(c)
            row([(c, 1.0) for c in z.values()] + [(n[p, d], -rho * pres[p, h]) for p in pats if pres[p, h] > 0], -np.inf, 0.0)
    for a in steps:
        before = None
        for t in hours:
            b, s = var(1e-4, False), var(PENALTY / 60, False)
            row([(b, 1.0)] + ([(before, -1.0)] if before is not None else []) + [(c, 1.0) for c in served[a, t]], need[a, t], np.inf)
            row([(b, 1.0), (s, -1.0)], -np.inf, need[a, t])
            before = b
    # Aktionen: y = Anteil der Stunde, in dem ein für die Art Berechtigter da ist (anwesende Minuten / 60, höchstens 1); was fehlt, kostet je erwarteter Aktion
    covered, constant = [], 0.0
    on_day = {}
    for p, d in cand:
        on_day.setdefault(d, []).append(p)
    for g in np.flatnonzero(act_need.sum(1) > 0):
        for t in hours[act_need[g, hours] > 0]:
            d, h = divmod(int(t), 24)
            here = [(n[p, d], -pres[p, h] / 60) for p in on_day.get(d, []) if pres[p, h] > 0 and who[p] in act_eligible[g]]
            y = var(-ACTION_PENALTY * act_need[g, t], False, 1.0)
            row([(y, 1.0)] + here, -np.inf, 0.0)
            covered.append((y, act_need[g, t]))
            constant += ACTION_PENALTY * act_need[g, t]
    size, cost, kind = len(cost), np.array(cost), np.array(kind, dtype=int)
    rules = [LinearConstraint(coo_matrix((vals, (rows, cols)), shape=(len(lower), size)).tocsr(), lower, upper)]
    penal = cost == PENALTY / 60
    ys, cs = np.array([y for y, _ in covered], dtype=int), np.array([c for _, c in covered])
    missing = lambda x: float(cs @ (1 - x[ys])) if len(ys) else 0.0  # erwartete Aktionen ohne Berechtigten
    penalty = lambda x: PENALTY / 60 * x[penal].sum() + ACTION_PENALTY * missing(x)
    began, high = time.time(), np.array(ub)
    # 1. ohne Ganzzahligkeit: untere Schranke; 2. ganzzahlig nur mit den Schichten, die dort vorkommen; reicht das nicht, das ganze Programm
    lp = milp(cost, constraints=rules, integrality=np.zeros(size, dtype=int), bounds=Bounds(np.zeros(size), high))
    if lp.x is None:
        raise RuntimeError(f"keine Lösung ohne Ganzzahligkeit: {lp.message}")
    low, top = np.zeros(size), high.copy()
    ints = np.flatnonzero(kind == 1)
    top[ints[lp.x[ints] < 1e-6]] = 0
    low[ints[lp.x[ints] > 1 - 1e-6]] = 1
    result, how = milp(cost, constraints=rules, integrality=kind, bounds=Bounds(low, top), options={"time_limit": 60, "mip_rel_gap": 0.01}), "eingeschränkt"
    if result.x is None or penalty(result.x) > penalty(lp.x) + PENALTY / 2:  # mehr als eine halbe Stunde Arbeit (oder eine halbe Aktion) zusätzlich ungedeckt
        whole = milp(cost, constraints=rules, integrality=kind, bounds=Bounds(np.zeros(size), high), options={"time_limit": 180, "mip_rel_gap": 0.01})
        if whole.x is not None and (result.x is None or whole.fun < result.fun):  # der bessere der beiden Pläne (bis 15.12. abends: immer der ganze)
            result, how = whole, "ganz"
        else:
            how = "eingeschränkt, ganz schlechter"
    if result.x is None:
        raise RuntimeError(f"kein Plan: {result.message}")
    chosen = [(p, d) for (p, d), c in n.items() if result.x[c] > 0.5]
    total, bound = result.fun + constant, lp.fun + constant  # Zielwert mit der festen Strafe für Aktionen, damit die Lücke positiv bleibt
    gap = (total - bound) / max(total, 1e-9)
    return chosen, result.x[penal].sum(), missing(result.x), dropped, act_dropped, f"{how} {time.time() - began:.0f}s Abstand zur Schranke {gap:.3f}"


def replay(workers, tasks, eligible):
    """Echte Aufgaben der Woche, der Reihe nach an den berechtigten Eingeteilten, der am frühesten beginnen kann. Wartezeit in Sekunden (nan: in der Woche nicht begonnen)."""
    names = sorted(workers)
    blocks = [sorted(workers[w]) for w in names]
    free = np.zeros(len(names))
    allowed = {a: [k for k, w in enumerate(names) if w in eligible[a]] for a in eligible}
    wait = np.full(len(tasks), np.nan)
    for i, (release, length, a) in enumerate(zip(tasks["start"].to_numpy(), tasks["dauer"].to_numpy(), tasks["schritt"].to_numpy())):
        best, pick = np.inf, -1
        for k in allowed[a]:
            t0 = max(release, free[k])
            for s, e in blocks[k]:
                if e > t0:
                    begin = max(t0, s)
                    if begin < best:
                        best, pick = begin, k
                    break
        if pick >= 0:
            free[pick] = best + length
            wait[i] = best - release
    return wait


def replay_actions(workers, acts, act_eligible):
    """Aktionen der Woche zu ihrem echten Zeitpunkt, ohne Dauer: sofort, wenn ein für die Art berechtigter Eingeteilter gerade in einem Block ist, sonst ab dem
    nächsten Blockbeginn eines Berechtigten. Niemand wird dadurch belegt. Wartezeit in Sekunden (nan: in der Woche niemand)."""
    blocks = {w: sorted(b) for w, b in workers.items()}
    allowed = {g: [w for w in blocks if w in act_eligible[g]] for g in act_eligible}
    wait = np.full(len(acts), np.nan)
    for i, (t, g) in enumerate(zip(acts["zeit"].to_numpy(), acts["typ"].to_numpy())):
        best = np.inf
        for w in allowed[g]:
            for s, e in blocks[w]:
                if e > t:
                    best = min(best, max(0.0, s - t))
                    break
            if best == 0:
                break
        if best < np.inf:
            wait[i] = best
    return wait


def score_actions(wait, kinds):
    done = ~np.isnan(wait)
    out = {"aktionen": len(wait), "aktion_sofort": float((wait == 0).sum() / max(len(wait), 1)), "aktion_bis_1h": float((wait <= 3600).sum() / max(len(wait), 1)),
           "aktion_warten_mittel_h": float(wait[done].mean() / 3600) if done.any() else np.nan, "aktion_niemand": float(1 - done.mean()) if len(wait) else np.nan}
    for k, name in enumerate(KINDS):
        mine = kinds == k
        out[f"sofort_{name}"] = float((wait[mine] == 0).mean()) if mine.any() else np.nan
    return out


def placed(pool, chosen, start):
    """Blöcke in Sekunden UTC je Mitarbeiter für die gewählten (Muster, Tag)."""
    out = {}
    for p, d in chosen:
        day = start + pd.Timedelta(days=d)
        out.setdefault(pool["resource"].iat[p], []).extend((stamp(day + pd.Timedelta(hours=a)), stamp(day + pd.Timedelta(hours=b))) for a, b in pool["bloecke"].iat[p])
    return out


def score(wait, hours, shifts, extra):
    done = ~np.isnan(wait)
    w = wait[done] / 3600
    return {"stunden": hours, "schichten": shifts, "aufgaben": len(wait), "nicht_begonnen": 1 - done.mean(), "warten_mittel_h": w.mean() if len(w) else np.nan,
            "warten_p90_h": np.quantile(w, 0.9) if len(w) else np.nan, "bis_1h": (w <= 1).sum() / len(wait), "ueber_4h": (w > 4).sum() / len(wait), **extra}


def chain(job):
    """Ein Verfahren und ein rho über alle Wochen; der Vorrat an Schichten je Monat wird verbraucht."""
    method, rho = job
    d = DATA
    pool, rows, example = d["pool"], [], []
    remaining = pool["anzahl"].to_numpy().copy()
    for w, now in enumerate(d["nows"]):
        start = monday(now)
        months = [(start + pd.Timedelta(days=k)).to_period("M") for k in range(WORKDAYS)]
        chosen, slack, missing, dropped, act_dropped, status = solve_week(d["bedarf"][method][w], d["aktionen_bedarf"][method][w], pool, remaining, months,
                                                                          d["berechtigt"], d["aktion_berechtigt"], rho)
        for p, _ in chosen:
            remaining[p] -= 1
        workers = placed(pool, chosen, start)
        wait = replay(workers, d["aufgaben"][w], d["berechtigt"])
        acts = d["aktionen"][w]
        act_wait = replay_actions(workers, acts, d["aktion_berechtigt"])
        rows.append({"woche": start.date(), "verfahren": method, "rho": rho, **score(wait, sum(pool["stunden"].iat[p] for p, _ in chosen), len(chosen),
                                                                                    {"fehlmenge_plan_h": slack / 60, "ohne_moegliche_stunde_h": dropped / 60,
                                                                                     "aktionen_ungedeckt_plan": missing, "aktionen_ohne_moegliche_stunde": act_dropped,
                                                                                     **score_actions(act_wait, acts["typ"].to_numpy()), "loeser": status})})
        if str(start.date()) == EXAMPLE:
            for p, day in chosen:
                example.append({"verfahren": method, "rho": rho, "tag": (start + pd.Timedelta(days=day)).date(), "mitarbeiter": pool["resource"].iat[p],
                                "bloecke": " + ".join(f"{a:05.2f}-{b:05.2f}" for a, b in pool["bloecke"].iat[p]), "stunden": pool["stunden"].iat[p],
                                "gearbeitet_am": ", ".join(str(x.date()) for x in pool["tage"].iat[p])})
        print(f"{method} rho {rho} {start.date()}: {len(chosen)} Schichten, {rows[-1]['stunden']:.0f} h, bis 1 h {rows[-1]['bis_1h']:.3f}, "
              f"Aktionen sofort {rows[-1]['aktion_sofort']:.3f}, {status}", flush=True)
    return rows, example


def draw_suffixes(log, rows, activities, weights, file):
    """Je offenem Fall und Sonntag 300 Suffixe mit dem PSP mit Kalender-Zeit (Epoche 1): die gezogenen W_-Sessions der Woche mit Ende (nan: abgeschnitten)
    und die Aktionen außerhalb gezogener Sessions (suffix_actions). Wie week.draw, aber die Rohziehungen direkt aus SuffixSampler._fill."""
    import torch
    from batch_allocation.config import load_config
    from batch_allocation.contracts import Binding, CaseState
    from batch_allocation.sessions import observed, parse
    from calendar_sampler import CalendarSampler
    config = load_config(base_events=60, max_extra_events=0, samples=SUFFIXES)
    sampler = CalendarSampler(config, RUN / "checkpoints/ep001")
    cases = {case: g.drop(columns="sekunden").to_dict("records") for case, g in log.groupby(CASE, sort=False)}
    seconds = {case: g["sekunden"].to_numpy() for case, g in log.groupby(CASE, sort=False)}
    number, size = {a: k for k, a in enumerate(activities)}, np.zeros(len(rows), dtype=int)
    session_parts, action_parts = [], []
    for w, (now, part) in enumerate(rows.groupby("jetzt")):
        began, now = time.time(), float(now)
        torch.manual_seed(int(np.random.SeedSequence([config.seed, w]).generate_state(1)[0]))
        got, acts = [], []
        lines, falls, counts_n = part.index.to_numpy(), part["fall"].to_numpy(), part["events"].to_numpy()
        for c0 in range(0, len(part), CHUNK):
            states = []
            for case, n in zip(falls[c0:c0 + CHUNK], counts_n[c0:c0 + CHUNK]):
                prefix = tuple(cases[case][:n])
                counts, opened = observed(prefix)
                last = float(seconds[case][n - 1])
                states.append(CaseState(case, prefix, last, counts, tuple(Binding(a, None, last) for a in opened)))
            for line, state, (draws, _) in zip(lines[c0:c0 + CHUNK], states, sampler._fill([(s, config.samples) for s in states], now)):
                size[line] = len(draws)
                known = {b.activity: b.since for b in state.running}
                for k, (events, ended) in enumerate(draws):
                    for s in parse(events, ended, state.counts, known, config.base_events):
                        if not s.known and now <= s.start < now + 7 * DAY:
                            got.append((line, k, number.get(s.activity, -1), s.start, np.nan if s.end is None else s.end))
                    acts += [(line, g, t, wt) for g, t, wt in suffix_actions(events, known, weights) if now <= t < now + 7 * DAY]
        session_parts.append(pd.DataFrame(got, columns=["zeile", "suffix", "schritt", "start", "ende"]))
        action_parts.append(pd.DataFrame(acts, columns=["zeile", "typ", "zeit", "gewicht"]))
        print(f"{pd.Timestamp(now, unit='s'):%Y-%m-%d} UTC: {len(part)} offene Fälle, {len(got):,} Sessions, {sum(a[3] for a in acts) / SUFFIXES:.0f} Aktionen erwartet, "
              f"{time.time() - began:.0f} s", flush=True)
    table = {"starts": pd.concat(session_parts, ignore_index=True), "aktionen": pd.concat(action_parts, ignore_index=True), "suffixe": size, "activities": activities,
             "gewichte": weights}
    pd.to_pickle(table, file)
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--weeks", type=int, default=None, help="nur die ersten so vielen Sonntage (Probe)")
    parser.add_argument("--without-psp", action="store_true", help="ohne PSP (Probe des Programms)")
    parser.add_argument("--rhos", type=float, nargs="+", default=RHOS)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, activities, weeks = week.load_weeks()
    nows = np.array(sorted(set(weeks["jetzt"])))[: args.weeks]
    s = sessions.assign(dauer=(sessions["end"] - sessions["start"]).clip(0, LIMIT), resource=sessions["resource"].astype(str))
    s["schritt"] = s["activity"].map({a: k for k, a in enumerate(activities)})

    # Berechtigungen
    count = s.groupby(["activity", "resource"]).size()
    eligible = {}
    for k, a in enumerate(activities):
        c = count.loc[a]
        eligible[k] = set(c.index[c >= ELIGIBLE]) if (c >= ELIGIBLE).sum() >= 3 else set(c.index)
    print("Berechtigte je Schritt:", {a: len(eligible[k]) for k, a in enumerate(activities)}, flush=True)

    # Schichten je Monat
    days = shift_patterns(log)
    pool = days.groupby(["resource", "monat", "bloecke"], sort=False).agg(anzahl=("datum", "size"), stunden=("stunden", "first"), tage=("datum", list)).reset_index()
    pool["anwesend"] = [presence(b) for b in pool["bloecke"]]
    print(f"{len(days):,} Mitarbeitertage, {len(pool):,} verschiedene Schichten je Mitarbeiter und Monat", flush=True)

    # Aktionen außerhalb jeder W_-Session: Zeitpunkte ohne Dauer, für die ein Berechtigter anwesend sein muss
    out_events = outside_events(log, sessions)
    weights = out_events.groupby("concept:name")["mensch"].mean().to_dict()
    actions = real_actions(out_events)
    act_eligible = action_eligible(log)
    G = len(KINDS)
    print(f"Aktionen außerhalb von W_-Sessions: {len(actions):,}, je Art", {KINDS[k]: int(v) for k, v in actions["typ"].value_counts().sort_index().items()}, flush=True)
    print("Berechtigte je Art:", {KINDS[k]: len(v) for k, v in act_eligible.items()}, flush=True)
    print("Anteil Person (nicht System) außerhalb von Sessions je Aktivität:", {a: round(v, 2) for a, v in sorted(weights.items())}, flush=True)

    # echte Arbeit (Minuten je Schritt und Stunde), getrennt nach offenen und übrigen Fällen
    first = log.groupby(CASE)["sekunden"].min()
    end = log[log["concept:name"].isin(TERMINAL)].groupby(CASE)["sekunden"].min().reindex(first.index, fill_value=np.inf)
    def real(now):
        start = monday(now)
        part = s[(s["start"] >= now) & (s["start"] < now + 7 * DAY)]
        open_ = ((part["case"].map(first) < now) & (part["case"].map(end) >= now)).to_numpy()
        grid = np.zeros((2, len(activities), HOURS))
        np.add.at(grid, (np.where(open_, 0, 1), part["schritt"].to_numpy(), hour_of_week(part["start"], start)), part["dauer"].to_numpy() / 60)
        return grid
    prior = lambda now, k: stamp(monday(now) - pd.Timedelta(days=7 * k))
    grids = {now: real(now) for now in nows}
    history = {now: [real(prior(now, k)) for k in range(1, PRIOR + 1)] for now in nows}
    demand = {"perfekte Voraussicht": [grids[now].sum(0) for now in nows], "üblich": [np.mean([g.sum(0) for g in history[now]], axis=0) for now in nows]}
    other = [np.mean([g[1] for g in history[now]], axis=0) for now in nows]
    def real_acts(now):
        start = monday(now)
        part = actions[(actions["zeit"] >= now) & (actions["zeit"] < now + 7 * DAY)]
        open_ = ((part["fall"].map(first) < now) & (part["fall"].map(end) >= now)).to_numpy()
        grid = np.zeros((2, G, HOURS))
        np.add.at(grid, (np.where(open_, 0, 1), part["typ"].to_numpy(), hour_of_week(part["zeit"], start)), 1.0)
        return grid
    act_grids = {now: real_acts(now) for now in nows}
    act_history = {now: [real_acts(prior(now, k)) for k in range(1, PRIOR + 1)] for now in nows}
    act_demand = {"perfekte Voraussicht": [act_grids[now].sum(0) for now in nows], "üblich": [np.mean([g.sum(0) for g in act_history[now]], axis=0) for now in nows]}
    act_other = [np.mean([g[1] for g in act_history[now]], axis=0) for now in nows]

    if not args.without_psp:
        file = out / "ziehungen_300_mit_aktionen.pkl"
        rows = weeks[weeks["jetzt"].isin(nows)].reset_index(drop=True)
        drawn = pd.read_pickle(file) if file.exists() else draw_suffixes(log, rows, activities, weights, file)
        if len(drawn["suffixe"]) != len(rows):
            raise ValueError("Ziehungen passen nicht zu den Fallwochen")
        st = drawn["starts"][drawn["starts"]["schritt"] >= 0].copy()
        st["dauer"] = (st["ende"] - st["start"]).clip(0, LIMIT)
        st["dauer"] = st["dauer"].fillna(st.groupby("schritt")["dauer"].transform("mean"))
        real_mean = s.groupby("schritt")["dauer"].mean()
        print("mittlere Dauer in Minuten, gezogen / echt:", {activities[k]: (round(v / 60, 1), round(real_mean[k] / 60, 1)) for k, v in st.groupby("schritt")["dauer"].mean().items()}, flush=True)
        n = np.maximum(drawn["suffixe"], 1)
        line_now = rows["jetzt"].to_numpy()
        test_row = rows["fall"].isin(unseen).to_numpy()
        psp = np.zeros((len(nows), 2, len(activities), HOURS))
        st["w"] = np.searchsorted(nows, line_now[st["zeile"].to_numpy()])
        for w, part in st.groupby("w"):
            now = nows[w]
            np.add.at(psp[w], (np.where(test_row[part["zeile"]], 0, 1), part["schritt"].to_numpy(), hour_of_week(part["start"], monday(now))),
                      part["dauer"].to_numpy() / 60 / n[part["zeile"]])
        demand["PSP"] = [psp[w].sum(0) + other[w] for w in range(len(nows))]
        ac = drawn["aktionen"]
        psp_acts = np.zeros((len(nows), 2, G, HOURS))
        ac_w = np.searchsorted(nows, line_now[ac["zeile"].to_numpy()])
        for w in np.unique(ac_w):
            part = ac[ac_w == w]
            np.add.at(psp_acts[w], (np.where(test_row[part["zeile"]], 0, 1), part["typ"].to_numpy(), hour_of_week(part["zeit"], monday(nows[w]))),
                      part["gewicht"].to_numpy() / n[part["zeile"]])
        act_demand["PSP"] = [psp_acts[w].sum(0) + act_other[w] for w in range(len(nows))]
        # Abweichung der offenen Fälle je Schritt und Tag, Test- und Trainingsfälle getrennt
        for i, name in enumerate(("Test", "Training")):
            y = np.zeros((len(nows), len(activities), 7))
            for w, now in enumerate(nows):
                part = s[(s["start"] >= now) & (s["start"] < now + 7 * DAY) & s["case"].isin(set(rows.loc[(line_now == now) & (test_row == (i == 0)), "fall"]))]
                np.add.at(y[w], (part["schritt"].to_numpy(), hour_of_week(part["start"], monday(now)) // 24), part["dauer"].to_numpy() / 60)
            p = psp[:, i].reshape(len(nows), len(activities), 7, 24).sum(3)
            print(f"offene {name}fälle: Arbeit je Woche PSP {p.sum() / len(nows) / 60:.1f} h, echt {y.sum() / len(nows) / 60:.1f} h, Abweichung je Schritt und Tag {np.abs(p - y).sum() / y.sum():.1%}", flush=True)
    for name, d in demand.items():
        total = np.array([x.sum() for x in d]) / 60
        print(f"Bedarf {name}: {total.mean():.0f} h je Woche", flush=True)
    # Wie gut trifft der Bedarf die echte Arbeit? Ganz und nur offene Fälle (nur dort unterscheiden sich PSP und üblich), je Schritt und Tag bzw. Stunde
    day = lambda x: np.asarray(x).reshape(len(nows), len(activities), 7, 24).sum(3)
    parts = {"ganz": {k: np.asarray(v) for k, v in demand.items()},
             "offen": {"perfekte Voraussicht": np.array([grids[now][0] for now in nows]), "üblich": np.array([np.mean([g[0] for g in history[now]], axis=0) for now in nows])}}
    if "PSP" in demand:
        parts["offen"]["PSP"] = psp.sum(1)
    rare = [k for k in range(len(activities)) if len(eligible[k]) < 40]
    for which, d in parts.items():
        y = d["perfekte Voraussicht"]
        for name, x in d.items():
            print(f"Treffer {which} {name}: Abweichung je Schritt und Tag {np.abs(day(x) - day(y)).sum() / y.sum():.1%}, je Schritt und Stunde {np.abs(x - y).sum() / y.sum():.1%}, "
                  f"Anteil seltene Schritte {x[:, rare].sum() / x.sum():.1%}, Schritt-Stunden mit Bedarf {(x > 0).mean():.1%}", flush=True)
    # dasselbe für die Aktionen (erwartete Zahl je Art und Stunde)
    day_g = lambda x: np.asarray(x).reshape(len(nows), G, 7, 24).sum(3)
    act_parts = {"ganz": {k: np.asarray(v) for k, v in act_demand.items()},
                 "offen": {"perfekte Voraussicht": np.array([act_grids[now][0] for now in nows]), "üblich": np.array([np.mean([g[0] for g in act_history[now]], axis=0) for now in nows])}}
    if "PSP" in act_demand:
        act_parts["offen"]["PSP"] = psp_acts.sum(1)
    for which, d in act_parts.items():
        y = d["perfekte Voraussicht"]
        for name, x in d.items():
            per_kind = {KINDS[k]: round(float(x[:, k].sum() / len(nows)), 1) for k in range(G)}
            print(f"Aktionen {which} {name}: je Woche {x.sum() / len(nows):.0f} {per_kind}, Abweichung je Art und Tag {np.abs(day_g(x) - day_g(y)).sum() / y.sum():.1%}, "
                  f"je Art und Stunde {np.abs(x - y).sum() / y.sum():.1%}, Art-Stunden mit Bedarf {(x > 0).mean():.1%}", flush=True)
    np.savez_compressed(out / "bedarf.npz", wochen=nows, **{f"{which}_{name}": x for which, d in parts.items() for name, x in d.items()},
                        **{f"aktion_{which}_{name}": x for which, d in act_parts.items() for name, x in d.items()})

    tasks = []
    for now in nows:
        part = s[(s["start"] >= now) & (s["start"] < now + 7 * DAY)].sort_values("start")
        tasks.append(part[["start", "dauer", "schritt"]].reset_index(drop=True))
    week_acts = [actions[(actions["zeit"] >= now) & (actions["zeit"] < now + 7 * DAY)].sort_values("zeit").reset_index(drop=True) for now in nows]
    DATA.update(pool=pool, nows=nows, bedarf=demand, berechtigt=eligible, aufgaben=tasks, aktionen_bedarf=act_demand, aktionen=week_acts, aktion_berechtigt=act_eligible)
    del log, sessions, weeks, s, grids, history, out_events, act_grids, act_history
    if not args.without_psp:
        del drawn, st, psp, rows, ac, psp_acts
    gc.collect()
    gc.freeze()  # Kindprozesse teilen den Speicher, ohne ihn beim Aufräumen zu kopieren

    # Ist: echte Schichten der Woche
    rows_ist = []
    for w, now in enumerate(nows):
        start = monday(now)
        mine = days[(days["datum"] >= start) & (days["datum"] < start + pd.Timedelta(days=7))]
        workers = {}
        for who, day, blocks in zip(mine["resource"], mine["datum"], mine["bloecke"]):
            workers.setdefault(who, []).extend((stamp(day + pd.Timedelta(hours=a)), stamp(day + pd.Timedelta(hours=b))) for a, b in blocks)
        act_wait = replay_actions(workers, week_acts[w], act_eligible)
        rows_ist.append({"woche": start.date(), "verfahren": "Ist", "rho": np.nan, **score(replay(workers, tasks[w], eligible), mine["stunden"].sum(), len(mine),
                                                                                         score_actions(act_wait, week_acts[w]["typ"].to_numpy()))})
    print("Ist:", pd.DataFrame(rows_ist)[["stunden", "bis_1h", "warten_mittel_h", "aktion_sofort", "aktion_bis_1h"]].mean().round(3).to_dict(), flush=True)

    jobs = [(m, r) for m in demand for r in args.rhos]
    with ProcessPoolExecutor(max_workers=len(jobs), mp_context=multiprocessing.get_context("fork")) as pool_exec:
        done = list(pool_exec.map(chain, jobs))
    table = pd.DataFrame(rows_ist + [r for rows, _ in done for r in rows])
    table.to_csv(out / "wochen.csv", index=False)
    example = pd.DataFrame([e for _, ex in done for e in ex])
    if len(example):
        example.sort_values(["verfahren", "rho", "tag", "bloecke"]).to_csv(out / f"plan_{EXAMPLE}.csv", index=False)
    cols = ["stunden", "schichten", "aufgaben", "nicht_begonnen", "warten_mittel_h", "warten_p90_h", "bis_1h", "ueber_4h", "fehlmenge_plan_h", "ohne_moegliche_stunde_h",
            "aktionen", "aktion_sofort", "aktion_bis_1h", "aktion_warten_mittel_h", "aktion_niemand", "aktionen_ungedeckt_plan"] + [f"sofort_{k}" for k in KINDS]
    summary = table.groupby(["verfahren", "rho"], dropna=False, sort=False)[cols].mean().reset_index()
    summary.to_csv(out / "zusammenfassung.csv", index=False)
    with pd.option_context("display.width", 230, "display.max_columns", 40, "display.max_rows", 200):
        print("ERGEBNIS\n" + summary.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
