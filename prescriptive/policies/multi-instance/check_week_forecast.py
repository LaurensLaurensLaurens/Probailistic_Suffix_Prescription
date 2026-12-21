"""
Sagt das PSP am Sonntagabend voraus, welche W_-Schritte in der nächsten Woche in einem Fall vorkommen, und in welcher Schicht?

Echtes BPIC17-Log, nur Testfälle, die das PSP im Training nicht gesehen hat. Stand ist Sonntag 24:00 (Ortszeit), die Woche geht von
Montag bis einschließlich Sonntag. Offen ist ein Fall, der begonnen hat und noch kein A_Pending, A_Cancelled oder A_Denied hat. "Kommt vor"
heißt: Jemand beginnt den Schritt (start oder resume) in dieser Woche bzw. Schicht. Schichten sind 4 Stunden lang: 5-9, 9-13, 13-17, 17-21,
21-1 und 1-5 Uhr Ortszeit, also 42 je Woche. Vorhersage ist der Anteil der 100 Suffixe, in denen das passiert. Zum Vergleich:
- letztes Event: Häufigkeit bei den Trainingsfällen mit demselben letzten Event (Woche), dazu das übliche Schichtprofil des Schritts (Schicht)
- PSP x Profil: ob der Schritt in der Woche vorkommt, sagt das PSP, die Schicht sagt das übliche Profil
- Boosting: Klassifikator auf denselben Wochen und den Trainingsfällen (letztes Event, Wartezeit, Alter, Zähler, Antrag; Schicht)

Aufruf aus multi-instance/ (zieht zuerst, wenn es noch keine Vorhersagen gibt; braucht dafür die GPU):
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_week_forecast.py --out results/woche
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

FOLDER = Path(__file__).resolve().parent
sys.path[:0] = [str(FOLDER), str(FOLDER.parents[2])]
CASE, WEEK = "case:concept:name", 7 * 86400.0
TERMINAL = ("A_Pending", "A_Cancelled", "A_Denied")
STATICS = ["case:RequestedAmount", "case:ApplicationType", "case:LoanGoal"]
SUNDAYS = pd.date_range("2016-02-07", "2016-12-18", freq="7D")
ANY = "irgendein W_-Schritt"
SHIFT, SHIFTS = 4, 42
DAYS = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def cutoffs():
    """Montag 0:00 Ortszeit in Sekunden (UTC)."""
    return [(s + pd.Timedelta(days=1)).tz_localize("Europe/Amsterdam").timestamp() for s in SUNDAYS]


def shifts(seconds, now):
    """Nummer der Schicht 0..41 ab Montag 5 Uhr Ortszeit; Montag 0-5 Uhr zählt zur letzten (praktisch leer). Sommerzeit berücksichtigt."""
    local = pd.to_datetime(np.asarray(seconds, dtype=float), unit="s", utc=True).tz_convert("Europe/Amsterdam").tz_localize(None)
    monday = pd.to_datetime(np.asarray(now, dtype=float), unit="s", utc=True).tz_convert("Europe/Amsterdam").tz_localize(None)
    return np.floor(((local - monday).total_seconds().to_numpy() / 3600 - 5) / SHIFT).astype(int) % SHIFTS


def case_weeks(log, sessions, activities):
    """Eine Zeile je offenem Fall und Sonntag: Merkmale aus dem Prefix, Zahl der Starts je Schritt in der Woche danach."""
    starts = {case: (g["start"].to_numpy(), g["activity"].to_numpy()) for case, g in sessions.groupby("case")}
    rows = []
    for case, group in log.groupby(CASE, sort=False):
        times, names = group["sekunden"].to_numpy(), group["concept:name"].to_numpy()
        labels = (group["concept:name"] + "|" + group["lifecycle:transition"]).to_numpy()
        closed = times[np.isin(names, TERMINAL)]
        closed = closed[0] if len(closed) else np.inf
        begun, what = starts.get(case, (np.array([]), np.array([])))
        for now in cutoffs():
            if times[0] >= now or closed < now:
                continue
            n = int(np.searchsorted(times, now, side="left"))
            row = {"fall": case, "jetzt": now, "events": n, "letztes": labels[n - 1], "wartet_tage": (now - times[n - 1]) / 86400, "alter_tage": (now - times[0]) / 86400,
                   "angebote": int((names[:n] == "O_Created").sum()), "validierungen": int((names[:n] == "A_Validating").sum()), "fehlt_etwas": int((names[:n] == "A_Incomplete").sum())}
            inside = (begun >= now) & (begun < now + WEEK)
            for a in activities:
                row[f"bisher_{a}"] = int(((begun < now) & (what == a)).sum())
                row[f"ist_{a}"] = int((inside & (what == a)).sum())
            rows.append(row)
    return pd.DataFrame(rows)


def draw(log, weeks, activities, out, seen_ok=False, make=None):
    """Zieht je Zeile von weeks 100 Suffixe (make: Einstellungen -> anderer Sampler). Liefert die Starts in der Woche (Zeile, Suffix, Schritt, Zeitpunkt) und je Zeile die Zahl der Suffixe."""
    from batch_allocation.config import load_config
    from batch_allocation.contracts import Binding, CaseState, StateSnapshot
    from batch_allocation.sampler import SuffixSampler
    from batch_allocation.sessions import observed
    # 60 Events reichen für eine Woche; was danach beginnt, liegt fast immer später
    sampler = (make or SuffixSampler)(load_config(base_events=60, max_extra_events=0))
    if not seen_ok and not set(weeks["fall"]) <= {str(c) for c in sampler.model.test_cases}:
        raise ValueError("Es sind Fälle dabei, die das PSP im Training gesehen hat")
    cases = {case: g.drop(columns="sekunden").to_dict("records") for case, g in log.groupby(CASE, sort=False)}
    seconds = {case: g["sekunden"].to_numpy() for case, g in log.groupby(CASE, sort=False)}
    number, rows, size = {a: k for k, a in enumerate(activities)}, [], np.zeros(len(weeks), dtype=int)
    for now, part in weeks.groupby("jetzt"):
        begun, states = time.time(), []
        for case, n in zip(part["fall"], part["events"]):
            prefix = tuple(cases[case][:n])
            counts, opened = observed(prefix)
            last = float(seconds[case][n - 1])
            states.append(CaseState(case, prefix, last, counts, tuple(Binding(a, None, last) for a in opened)))
        sampler.cache.clear()  # jede Woche frisch gezogen
        found = sampler.forecast(StateSnapshot(float(now), tuple(states), {}, None, 0))
        for line, case in zip(part.index, part["fall"]):
            size[line] = len(found[case].samples)
            rows += [(line, k, number[s.activity], s.start) for k, suffix in enumerate(found[case].samples)
                     for s in suffix if not s.known and now <= s.start < now + WEEK]
        print(f"{pd.Timestamp(now, unit='s'):%Y-%m-%d %H:%M} UTC: {len(part)} offene Testfälle, {time.time() - begun:.0f} s, {sampler.stats}", flush=True)
    table = {"starts": pd.DataFrame(rows, columns=["zeile", "suffix", "schritt", "start"]), "suffixe": size, "activities": activities}
    pd.to_pickle(table, out)
    return table


def weekly_forecast(test, drawn, activities):
    """Je Fallwoche und Schritt: Anteil der Suffixe mit mindestens einem Start, mittlere Zahl der Starts."""
    starts, m = drawn["starts"], np.maximum(drawn["suffixe"], 1)
    out = {"suffixe": drawn["suffixe"]}
    share = lambda d: d.drop_duplicates(["zeile", "suffix"]).groupby("zeile").size().reindex(range(len(test)), fill_value=0).to_numpy() / m
    for k, a in enumerate(activities):
        part = starts[starts["schritt"] == k]
        out[f"psp_{a}"] = share(part)
        out[f"zahl_{a}"] = part.groupby("zeile").size().reindex(range(len(test)), fill_value=0).to_numpy() / m
    out[f"psp_{ANY}"] = share(starts)
    return pd.DataFrame(out)


def actual_shifts(weeks, sessions, activities):
    """Wahr/falsch je Fallwoche, Schritt und Schicht, dazu die Schicht des ersten Starts in der Woche (-1: keiner)."""
    hit = np.zeros((len(weeks), len(activities), SHIFTS), dtype=bool)
    first = np.full((len(weeks), len(activities)), -1)
    s = weeks[["fall", "jetzt"]].reset_index(names="zeile").merge(sessions[["case", "activity", "start"]], left_on="fall", right_on="case")
    s = s[(s["start"] >= s["jetzt"]) & (s["start"] < s["jetzt"] + WEEK)].sort_values("start", kind="stable")
    s["nr"], s["schicht"] = s["activity"].map({a: k for k, a in enumerate(activities)}), shifts(s["start"], s["jetzt"])
    hit[s["zeile"], s["nr"], s["schicht"]] = True
    f = s.drop_duplicates(["zeile", "nr"])
    first[f["zeile"], f["nr"]] = f["schicht"]
    return hit, first


def forecast_shifts(test, drawn, activities):
    """Je Fallwoche, Schritt und Schicht der Anteil der Suffixe mit einem Start darin; ebenso nur für den ersten Start."""
    d = drawn["starts"].sort_values("start", kind="stable").copy()
    d["schicht"] = shifts(d["start"], test["jetzt"].to_numpy()[d["zeile"]])
    m = np.maximum(drawn["suffixe"], 1)[:, None, None]
    found = []
    for keys in (["zeile", "suffix", "schritt", "schicht"], ["zeile", "suffix", "schritt"]):
        p = np.zeros((len(test), len(activities), SHIFTS))
        e = d.drop_duplicates(keys)
        np.add.at(p, (e["zeile"], e["schritt"], e["schicht"]), 1.0)
        found.append(p / m)
    return found


def shift_boosting(train, test, hit, k):
    """Wahrscheinlichkeit je Schicht aus einem Klassifikator über (Fallwoche, Schicht), nur Schichten mit nennenswert vielen Starts."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    used = np.flatnonzero(hit[:, k].sum(0) >= 30)
    x, z = features(train, train), features(train, test)
    def expand(f):
        g = f.loc[f.index.repeat(len(used))].reset_index(drop=True).astype(np.float32)
        g.insert(1, "schicht", np.tile(used, len(f)).astype(np.float32))
        g["tag"], g["tageszeit"] = g["schicht"] // 6, g["schicht"] % 6
        return g
    model = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, max_leaf_nodes=63, min_samples_leaf=100, categorical_features=[0], random_state=0)
    model.fit(expand(x), hit[:, k][:, used].reshape(-1))
    p = np.zeros((len(test), SHIFTS))
    p[:, used] = model.predict_proba(expand(z))[:, 1].reshape(len(test), -1)
    return p


def score_shifts(train, test, sessions, drawn, activities, out):
    """Je Schritt: Wie gut trifft die Vorhersage die Schicht? Nur Schritte mit mindestens 50 Fallwochen."""
    hit, first = actual_shifts(test, sessions, activities)
    hit_train, _ = actual_shifts(train, sessions, activities)
    psp, psp_first = forecast_shifts(test, drawn, activities)
    rows, bins, plan = [], [], []
    for k, a in enumerate(activities):
        if (first[:, k] >= 0).sum() < 50:
            continue
        y = hit[:, k]
        profile = hit_train[:, k].sum(0) / hit_train[:, k].any(1).sum()  # übliches Profil, wenn der Schritt in der Woche vorkommt
        forecasts = {"psp": psp[:, k], "psp_profil": test[f"psp_{a}"].to_numpy()[:, None] * profile[None], "regel": test[f"letztes_{a}"].to_numpy()[:, None] * profile[None], "boosting": shift_boosting(train, test, hit_train, k)}
        happens = first[:, k] >= 0
        row = {"schritt": a, "fallwochen_mit_schritt": int(happens.sum()), "belegte_schichten": int(y.sum())}
        for name, p in forecasts.items():
            order = psp_first[:, k] if name == "psp" else p
            best = order.argmax(1)
            right = y[np.arange(len(y)), best]
            named = order.max(1) > 0  # ohne einen Start in der Woche nennt das PSP keine Schicht
            # Rang der richtigen Schicht; gleich wahrscheinliche Schichten zählen im Mittel
            true = order[np.arange(len(y)), np.maximum(first[:, k], 0)][:, None]
            rank = (order > true).sum(1) + ((order == true).sum(1) + 1) / 2
            row |= {f"{name}_trifft_schicht": (right & named)[happens].mean(),
                    f"{name}_trifft_tag": ((best // 6 == first[:, k] // 6) & named)[happens].mean(),
                    f"{name}_schichten_fuer_50": np.quantile(rank[happens], 0.5), f"{name}_schichten_fuer_90": np.quantile(rank[happens], 0.9),
                    f"{name}_auc": auc(y.reshape(-1), p.reshape(-1)), f"{name}_brier_gewinn": 1 - ((p - y) ** 2).mean() / (y.mean() * (1 - y.mean()))}
            for limit in (0.5, 0.7, 0.9):
                yes = p >= limit
                row |= {f"{name}_ab{int(100 * limit)}_ansagen": int(yes.sum()), f"{name}_ab{int(100 * limit)}_stimmt": y[yes].mean() if yes.any() else np.nan,
                        f"{name}_ab{int(100 * limit)}_gefunden": yes[y].mean()}
        rows.append(row)
        for low, high in ((0, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.01)):
            inside = (psp[:, k] >= low) & (psp[:, k] < high) & (psp[:, k] > 0)
            bins.append({"schritt": a, "von": low, "bis": min(high, 1), "ansagen": int(inside.sum()), "psp_sagt": psp[:, k][inside].mean() if inside.any() else np.nan,
                         "tritt_ein": y[inside].mean() if inside.any() else np.nan})
        # Summe über alle offenen Testfälle: Fälle mit dem Schritt je Schicht
        for now, lines in test.groupby("jetzt").indices.items():
            for s in range(SHIFTS):
                plan.append({"schritt": a, "jetzt": now, "schicht": s, "ist": int(y[lines, s].sum()), **{n: p[lines, s].sum() for n, p in forecasts.items()}})
    table, bins, plan = pd.DataFrame(rows), pd.DataFrame(bins), pd.DataFrame(plan)
    table.to_csv(out / "je_schicht.csv", index=False)
    bins.to_csv(out / "je_schicht_kalibrierung.csv", index=False)
    plan["tag"], plan["uhr"] = plan["schicht"] // 6, (plan["schicht"] % 6) * 4 + 5
    plan.to_csv(out / "je_schicht_summe.csv", index=False)
    print("\nSchichten (4 Stunden)\n" + table.set_index("schritt").T.round(3).to_string())
    print("\nKalibrierung je Schicht\n" + bins.round(3).to_string(index=False))
    rows = []
    for a, g in plan.groupby("schritt"):
        rows.append({"schritt": a, "faelle_je_schicht": g["ist"].mean(), **{f"{n}_fehler": (g[n] - g["ist"]).abs().sum() / g["ist"].sum() for n in ("psp", "psp_profil", "regel", "boosting")},
                     "unvermeidlich": poisson_error(g["boosting"]), **{f"{n}_korrelation": g[n].corr(g["ist"]) for n in ("psp", "psp_profil", "regel", "boosting")}})
    total = pd.DataFrame(rows)
    total.to_csv(out / "je_schicht_summe_kennzahlen.csv", index=False)
    print("\nSumme je Schicht über alle offenen Testfälle (Fehler = Summe der Abweichungen / Summe der Fälle)\n" + total.round(3).to_string(index=False))
    hours = plan.groupby(["schritt", "uhr"])[["ist", "psp"]].sum()
    print("\nFälle je Tageszeit, tatsächlich und PSP\n" + hours.round(0).unstack("uhr").to_string())
    days = plan.groupby(["schritt", "tag"])[["ist", "psp"]].sum()
    print("\nFälle je Wochentag, tatsächlich und PSP\n" + days.round(0).unstack("tag").to_string())


def poisson_error(expected):
    """Mittlerer Fehler, der bei perfekt bekannten Erwartungswerten allein durch Zufall bliebe."""
    draws = np.random.default_rng(0).poisson(np.maximum(expected.to_numpy(), 0)[None], (200, len(expected)))
    return float(np.abs(draws - expected.to_numpy()).sum() / draws.sum())


def features(reference, d):
    """Ohne Monat: Den Andrang in genau diesen Wochen würde ein Modell sonst aus den Trainingsfällen derselben Wochen kennen."""
    codes = {v: k for k, v in enumerate(sorted(set(reference["letztes"])))}
    return pd.DataFrame({"letztes": d["letztes"].map(codes), **{c: d[c] for c in d if c in ("events", "wartet_tage", "alter_tage", "angebote", "validierungen", "fehlt_etwas") or c.startswith(("bisher_", "case:"))}})


def baselines(train, test, activities):
    from sklearn.ensemble import HistGradientBoostingClassifier
    out, x, z = {}, features(train, train), features(train, test)
    for a in activities:
        y = train[f"ist_{a}"] > 0
        rate = y.groupby(train["letztes"]).agg(["sum", "size"])
        out[f"letztes_{a}"] = test["letztes"].map((rate["sum"] + 10 * y.mean()) / (rate["size"] + 10)).fillna(y.mean()).to_numpy()
        out[f"boosting_{a}"] = y.mean() if y.sum() < 50 else HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.05, min_samples_leaf=50, categorical_features=[0], random_state=0).fit(x, y).predict_proba(z)[:, 1]
    return pd.DataFrame(out, index=test.index)


def auc(y, p):
    rank = pd.Series(p).rank().to_numpy()
    n1 = int(y.sum())
    n0 = len(y) - n1
    return (rank[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan


def score(data, activity, rng, repeats=300):
    y = data[f"ist_{activity}"].to_numpy() > 0
    row = {"schritt": activity, "fallwochen": len(y), "kommt_vor": int(y.sum()), "anteil": y.mean(), "psp_mittel": data[f"psp_{activity}"].mean()}
    code = pd.factorize(data["fall"])[0]
    members = np.split(np.argsort(code, kind="stable"), np.cumsum(np.bincount(code))[:-1])
    picks = [np.concatenate([members[k] for k in rng.integers(0, len(members), len(members))]) for _ in range(repeats)]
    for name in ("psp", "letztes", "boosting"):
        p = np.broadcast_to(data[f"{name}_{activity}"].to_numpy(float), len(y))
        yes = p >= 0.5
        row |= {f"{name}_auc": auc(y, p), f"{name}_brier_gewinn": 1 - ((p - y) ** 2).mean() / (y.mean() * (1 - y.mean())),
                f"{name}_ja": int(yes.sum()), f"{name}_ja_stimmt": y[yes].mean() if yes.any() else np.nan, f"{name}_gefunden": yes[y].mean(), f"{name}_richtig": (yes == y).mean()}
        row[f"{name}_sicher"] = int((p >= 0.9).sum())
        row[f"{name}_sicher_stimmt"] = y[p >= 0.9].mean() if (p >= 0.9).any() else np.nan
        row[f"{name}_fast_nein"] = int((p <= 0.1).sum())
        row[f"{name}_fast_nein_kommt_doch"] = y[p <= 0.1].mean() if (p <= 0.1).any() else np.nan
    boot = np.array([[auc(y[i], data[f"{n}_{activity}"].to_numpy(float)[i]) for n in ("psp", "boosting")] for i in picks])
    row |= {"psp_auc_unten": np.nanquantile(boot[:, 0], 0.025), "psp_auc_oben": np.nanquantile(boot[:, 0], 0.975),
            "boosting_minus_psp_unten": np.nanquantile(boot[:, 1] - boot[:, 0], 0.025), "boosting_minus_psp_oben": np.nanquantile(boot[:, 1] - boot[:, 0], 0.975)}
    return row


def load_weeks():
    """Log, Testfälle, alle Starts, Schritte und die Fallwochen aller Fälle."""
    import tensorflow as tf
    tf.config.set_visible_devices([], "GPU")
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    from preprocessing import preprocess
    from prescriptive.helpers.training import test_cases
    from measure_coverage import requests_of
    log = preprocess("bpic17", load_dataset("bpic17")[0], verbose=False)
    log[CASE] = log[CASE].astype(str)
    stamps = pd.to_datetime(log["time:timestamp"], utc=True)
    log["sekunden"] = (stamps - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds()
    log = log.sort_values([CASE, "sekunden"], kind="stable").reset_index(drop=True)
    unseen = test_cases(log)
    sessions = requests_of(log.assign(**{"time:timestamp": pd.to_datetime(log["sekunden"], unit="s")}))
    activities = sorted(sessions["activity"].unique())
    print(f"{log[CASE].nunique():,} Fälle, davon {len(unseen):,} Testfälle; {len(sessions):,} Starts; Log bis {stamps.max()}", flush=True)

    weeks = case_weeks(log, sessions, activities)
    statics = log.groupby(CASE)[STATICS].first()
    for name in STATICS[1:]:
        statics[name] = statics[name].astype("category").cat.codes
    weeks = weeks.merge(statics, left_on="fall", right_index=True, how="left", validate="many_to_one")
    return log, unseen, sessions, activities, weeks


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--weeks", type=int, default=None, help="nur die ersten so vielen Sonntage (Probelauf)")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    log, unseen, sessions, activities, weeks = load_weeks()
    if args.weeks:
        weeks = weeks[weeks["jetzt"].isin(cutoffs()[:args.weeks])]
    train, test = weeks[~weeks["fall"].isin(unseen)].reset_index(drop=True), weeks[weeks["fall"].isin(unseen)].reset_index(drop=True)
    print(f"Fallwochen: {len(train):,} Training (nur Vergleichsverfahren), {len(test):,} Test", flush=True)

    path = out / "ziehungen.pkl"
    drawn = pd.read_pickle(path) if path.exists() else draw(log[log[CASE].isin(unseen)], test, activities, path)
    if len(drawn["suffixe"]) != len(test) or drawn["activities"] != activities:
        raise ValueError(f"{path} gehört zu anderen Fallwochen; löschen und neu ziehen")
    test = pd.concat([test, weekly_forecast(test, drawn, activities)], axis=1)
    for d in (train, test):
        d[f"ist_{ANY}"] = d[[f"ist_{a}" for a in activities]].sum(axis=1)
    print(f"ohne gültigen Suffix: {(test['suffixe'] == 0).sum()}, weniger als 100: {(test['suffixe'] < 100).sum()}", flush=True)
    test = pd.concat([test, baselines(train, test, activities + [ANY])], axis=1)
    test.to_pickle(out / "fallwochen.pkl")

    rng = np.random.default_rng(0)
    table = pd.DataFrame([score(test, a, rng) for a in activities + [ANY]])
    table.to_csv(out / "je_schritt.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 80, "display.max_rows", 100):
        print(table.set_index("schritt").T.round(3).to_string())

        print("\nKalibrierung: tatsächlicher Anteil je vorhergesagter Wahrscheinlichkeit (Anzahl)")
        for a in activities + [ANY]:
            if test[f"ist_{a}"].gt(0).sum() >= 50:
                bins = pd.cut(test[f"psp_{a}"], [-0.01, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0])
                g = (test[f"ist_{a}"] > 0).groupby(bins, observed=False).agg(["mean", "size"])
                print(f"{a:32}" + "  ".join(f"{i}: {m:.2f} ({int(k)})" for i, (m, k) in zip(g.index, g.to_numpy())))

        print("\nSumme über alle offenen Testfälle je Woche: Fälle mit dem Schritt, erwartet gegen tatsächlich")
        rows = []
        for a in activities:
            g = pd.DataFrame({"jetzt": test["jetzt"], "ist": (test[f"ist_{a}"] > 0).astype(float), "psp": test[f"psp_{a}"], "starts": test[f"ist_{a}"], "psp_starts": test[f"zahl_{a}"]}).groupby("jetzt").sum()
            everything = sessions[sessions["activity"] == a]
            # Anteil der Starts einer Woche, die zu Fällen gehören, die es am Sonntag noch nicht gab
            first = log.groupby(CASE)["sekunden"].first()
            inside = [(everything["start"] >= now) & (everything["start"] < now + WEEK) for now in cutoffs()]
            new = np.mean([(everything.loc[m, "case"].map(first) >= now).mean() for m, now in zip(inside, cutoffs()) if m.any()])
            rows.append({"schritt": a, "faelle_ist": g["ist"].mean(), "faelle_psp": g["psp"].mean(), "abweichung_je_woche": (g["psp"] - g["ist"]).abs().sum() / max(g["ist"].sum(), 1),
                         "korrelation": g["psp"].corr(g["ist"]), "starts_ist": g["starts"].mean(), "starts_psp": g["psp_starts"].mean(), "starts_neuer_faelle": new})
        weekly = pd.DataFrame(rows)
        weekly.to_csv(out / "je_woche.csv", index=False)
        print(weekly.round(3).to_string(index=False))
        score_shifts(train, test, sessions, drawn, activities, out)


if __name__ == "__main__":
    main()
