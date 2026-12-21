"""Zielfreier Prüfstand für PSP-Modelle (2026-11-26, Ziel des Nutzers: ein Modell, das die richtigen Events an den richtigen Positionen
zu den richtigen Zeitpunkten aus dem Prefix vorhersagt und zwischen Optionen unterscheidet; der Outcome ist Sache der Policy).

Gemessen wird nicht ein Outcome, sondern die bedingte Verteilung der Suffixe je Option gegen die Simulator-Wahrheit.

wahrheit   Simulatorläufe (korrigierter Simulator, Katalog d_oe_zustand_20261115 mit zufälliger Zuteilung wie Aufbau F). Je Gruppe
           (konzept, nach V., nachlegen 1. Besuch, nachlegen ab 2. Besuch, leads) eigene Läufe: je Fall wird genau EINE Entscheidung
           50/50 gelost (der erste Besuch der Gruppe), alles andere entscheidet die Bank. Gespeichert: der Zustand (Fall, Punkt,
           Besuch, Optionen, Wahl, Zeit), die Events der Fälle mit Losentscheidung (für Prefix und echte Fortsetzung).
           Weil gelost wird, sind Gruppen- und Teilgruppen-Mittel je Option unverzerrte Wahrheiten; die eine echte Fortsetzung
           je Zustand ist eine Ziehung aus der wahren bedingten Verteilung (für fallgenaue Bewertung mit proper scores).
modell     für ein Modell an einer Stichprobe der Zustände je Option D Suffixe ziehen (option_suffixes, wie online) und je Zustand
           und Option die Merkmale mitteln; für die gewählte Option zusätzlich die Bewertungen gegen die echte Fortsetzung.
auswerten  Tabellen (pruefstand.md): Optionswirkung je Merkmal (Modell gegen Wahrheit), Lage je Option, fallgenaue Güte
           gegenüber dem Gruppenmittel (Skill), Optionswirkung in Teilgruppen des Prefix.

Merkmale je Suffix (ab der Entscheidung, die Option ist das erste Event, Zeiten in Tagen ab dem Entscheidungs-Event):
  je Aktivität a: tritt auf (occ), Anzahl Events (cnt), Tage bis zum ersten Auftreten (t), Position des ersten Auftretens (pos);
  dazu Zahl der Events, Restzeit, Endzustand (A_Pending / A_Cancelled / A_Denied / ohne).
Aufruf im Ordner process-simulation-engine:
  .venv/bin/python -u <dieses Skript> wahrheit --seeds 0-7 --workers 8
  .venv/bin/python -u <dieses Skript> modell --name ZD50 --model <pkl> --states 500 --draws 50 --workers 8
  .venv/bin/python -u <dieses Skript> auswerten --names ZZ-TF1,ZD50
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"modellvergleich_20261116"))
import d_ohne_ziehungen as base  # noqa: E402  (setzt PSP_CATALOG auf den Katalog von Aufbau F, Threads 1, CUDA aus)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

GROUPS = {"konzept": ("annehmen_bei_konzept", None), "nach V.": ("annehmen_nach_vervollstaendigung", None),
          "nachlegen 1. Besuch": ("angebot_nachlegen", 1), "nachlegen ab 2. Besuch": ("angebot_nachlegen", 2),
          "leads": ("handle_leads", None)}
ACTIVITIES = ['A_Accepted', 'A_Cancelled', 'A_Complete', 'A_Concept', 'A_Create Application', 'A_Denied', 'A_Incomplete', 'A_Pending',
              'A_Submitted', 'A_Validating', 'O_Accepted', 'O_Cancelled', 'O_Create Offer', 'O_Created', 'O_Refused', 'O_Returned',
              'O_Sent (mail and online)', 'O_Sent (online only)', 'W_Call after offers', 'W_Call incomplete files',
              'W_Complete application', 'W_Handle leads', 'W_Validate application', 'W_Assess potential fraud',
              'W_Personal Loan collection', 'W_Shortened completion']
ENDS = ("A_Pending", "A_Cancelled", "A_Denied", "ohne")
ARRIVALS, WINDOW = 3000, (500, 2500)
TRUTH = HERE/"wahrheit"
MODELS = HERE/"modelle"
STATICS = ("case:LoanGoal", "case:ApplicationType", "case:RequestedAmount")


def visits_of(point, prefix):
    if point != "angebot_nachlegen":
        return 1
    return sum(1 for e in prefix if str(e.get(base.ACT)).strip() == "O_Created")


class OneDecision:
    """Je Fall wird genau eine Entscheidung gelost: der erste Besuch der Gruppe (nachlegen ab 2.: der erste Besuch mit Nummer ≥ 2)."""

    def __init__(self, group, seed):
        self.point, self.visit = GROUPS[group]
        self.rng = np.random.default_rng(7000+seed)
        self.drawn = {}

    def choose(self, point, case, options, at, engine):
        if point.name != self.point or len(options) != 2 or case.case_id in self.drawn:
            return None
        visit = visits_of(self.point, case.prefix)
        if self.visit == 1 and visit != 1 or self.visit == 2 and visit < 2:
            return None
        choice = options[int(self.rng.integers(2))]
        self.drawn[case.case_id] = {"case": case.case_id, "point": self.point, "visit": visit, "options": list(options),
                                    "choice": choice, "time": float(at)}
        return choice


def tokens_of(part):
    return (part[base.ACT].astype(str).str.strip()+"|"+part[base.LIFE].astype(str)).tolist()


def features(tokens, gaps_days):
    """Merkmale eines Suffix (Tokens Aktivität|Lifecycle ab dem Options-Event, Abstände in Tagen ab dem Entscheidungs-Event)."""
    out = {"n_events": float(len(tokens)), "rest": float(np.sum(gaps_days))}
    end = base.end_state(tokens)
    out.update({f"ende_{e}": float(end == e) for e in ENDS})
    elapsed = np.cumsum(gaps_days) if len(gaps_days) else np.array([])
    acts = [t.split("|")[0] for t in tokens]
    for a in ACTIVITIES:
        where = [i for i, x in enumerate(acts) if x == a]
        out[f"occ:{a}"] = float(bool(where))
        out[f"cnt:{a}"] = float(len(where))
        out[f"t:{a}"] = float(elapsed[where[0]]) if where else np.nan
        out[f"pos:{a}"] = float(where[0]) if where else np.nan
    return out


def simulate(task):
    group, seed = task
    import interventions
    interventions.CANDIDATES_FILE = str(base.SOURCE/"catalog.yaml")
    from prescriptive.helpers.datasets import load_dataset
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator
    started = time.time()
    raw, _, _ = load_dataset("bpic17")
    sim = Simulator("bpic17", preprocess("bpic17", raw))
    policy = OneDecision(group, seed)
    events, _ = sim.run(ARRIVALS, policy=policy, window=WINDOW, seed=seed)
    events = events[events[base.CASE].isin(set(policy.drawn))].sort_values([base.CASE, base.TIME], kind="stable").reset_index(drop=True)
    states = pd.DataFrame(list(policy.drawn.values()))
    states.insert(0, "seed", seed)
    states.insert(0, "gruppe", group)
    folder = TRUTH/f"{group.replace(' ', '_').replace('.', '')}_seed{seed}"
    folder.mkdir(parents=True, exist_ok=True)
    events.to_pickle(folder/"events.pkl")
    states.to_pickle(folder/"zustaende.pkl")
    print(f"WAHRHEIT {group} Seed {seed}: {len(states)} Zustände, {time.time()-started:.0f} s", flush=True)
    return str(folder)


def by_case(events):
    """Events je Fall (Teil-DataFrame und Zeitstempel in Sekunden), einmal je Ordner."""
    stamps = pd.to_datetime(events[base.TIME]).map(lambda t: t.timestamp()).to_numpy()
    out = {}
    for case, index in events.groupby(base.CASE, sort=False).indices.items():
        out[str(case)] = (events.iloc[index].reset_index(drop=True), stamps[index])
    return out


def split(parts, state):
    """Prefix (Liste von dicts bis zum Entscheidungs-Event) und echte Fortsetzung (Tokens, Abstände in Tagen) eines Zustands."""
    part, stamps = parts[str(state["case"])]
    k = int(np.searchsorted(stamps, state["time"]+1e-6, side="right"))
    tokens = tokens_of(part)
    gaps = list(np.diff(stamps[k-1:])/base.DAY)
    return part.iloc[:k].to_dict("records"), tokens[k:], gaps


def load_truth():
    cache = TRUTH/"tabelle.pkl"
    folders = sorted(TRUTH.glob("*_seed*"))
    if cache.exists() and json.loads((TRUTH/"tabelle.json").read_text())["ordner"] == [f.name for f in folders]:
        return pd.read_pickle(cache)
    frames, skipped = [], 0
    for folder in folders:
        parts = by_case(pd.read_pickle(folder/"events.pkl"))
        states = pd.read_pickle(folder/"zustaende.pkl")
        rows = []
        for s in states.to_dict("records"):
            prefix, tokens, gaps = split(parts, s)
            if not tokens or tokens[0].split("|")[0] != str(s["choice"]).split("|")[0]:
                skipped += 1
                continue  # Option nicht als nächstes Event des Falls
            first = prefix[0]
            rows.append({**s, "ordner": folder.name, "rule": s["choice"] == base.RULE[s["point"]],
                         "alter": (s["time"]-pd.Timestamp(first[base.TIME]).timestamp())/base.DAY,
                         "angebote_vorher": sum(1 for e in prefix if str(e.get(base.ACT)).strip() == "O_Create Offer"),
                         **{k: first.get(k) for k in STATICS}, **features(tokens, gaps)})
        frames.append(pd.DataFrame(rows))
    table = pd.concat(frames, ignore_index=True)
    table.to_pickle(cache)
    (TRUTH/"tabelle.json").write_text(json.dumps({"ordner": [f.name for f in folders], "zustaende": len(table), "ausgelassen": skipped}))
    print(f"Wahrheit: {len(table)} Zustände, {skipped} ausgelassen (Option nicht nächstes Event)", flush=True)
    return table


def crps(samples, y, fair=True):
    """CRPS einer Stichprobe gegen einen Wert (energy form). fair: unverzerrt für die Verteilung hinter einer endlichen Stichprobe
    (Abstandsterm mit n(n−1) statt n², Ferro 2014) – sonst würden wenige Ziehungen bestraft."""
    x = np.sort(np.asarray(samples, dtype=float))
    n = len(x)
    if n == 0 or not np.isfinite(y):
        return np.nan
    term1 = np.abs(x-y).mean()
    term2 = (2*np.arange(1, n+1)-n-1).dot(x)/(n*(n-1) if fair and n > 1 else n*n)
    return term1-term2


SCORE_NUM = ["rest", "n_events"]
SCORE_TIME = [f"t:{a}" for a in ACTIVITIES]


def draw(task):
    number, model_path, draws, states, truth_dir = task
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    model = PSPModel.load(model_path)
    model.set_threads(1)
    cache, rows = {}, []
    for index, s in enumerate(states):
        if s["ordner"] not in cache:
            cache = {s["ordner"]: by_case(pd.read_pickle(Path(truth_dir)/s["ordner"]/"events.pkl"))}
        prefix, tokens, gaps = split(cache[s["ordner"]], s)
        truth = features(tokens, gaps)
        torch.manual_seed(31000+997*number+index)
        drawn, _ = model.option_suffixes(model.points[s["point"]], prefix, list(s["options"]), s["time"], draws)
        for option, suffixes in zip(s["options"], drawn):
            rows_f = []
            for x in suffixes:
                toks, gs = [n for n, _, _ in x], [g/base.DAY for _, _, g in x]
                if not model.option_in_encoder():  # wie punkte_alle.py: die Option steht dann nicht im gezogenen Suffix
                    toks, gs = [option]+toks, [0.0]+gs
                rows_f.append(features(toks, gs))
            table = pd.DataFrame(rows_f)
            row = {"gruppe": s["gruppe"], "ordner": s["ordner"], "case": s["case"], "option": option,
                   "rule": option == base.RULE[s["point"]], "gewaehlt": option == s["choice"], **table.mean().to_dict()}
            if option == s["choice"]:  # fallgenaue Bewertung gegen die echte Fortsetzung
                for f in [c for c in table.columns if c.startswith(("occ:", "ende_"))]:
                    m = table[f].mean()  # unverzerrter Brier-Wert der Wahrscheinlichkeit hinter den Ziehungen
                    row[f"brier|{f}"] = (m-truth[f])**2-m*(1-m)/(len(table)-1)
                for f in SCORE_NUM:
                    row[f"crps|{f}"] = crps(table[f], truth[f])
                for f in SCORE_TIME:
                    hit = table[f].dropna()
                    row[f"crps|{f}"] = crps(hit, truth[f]) if len(hit) >= 5 and np.isfinite(truth[f]) else np.nan
            rows.append(row)
    return pd.DataFrame(rows)


def run_model(args):
    truth = load_truth()
    rng = np.random.default_rng(11)
    picked = pd.concat([part.iloc[rng.permutation(len(part))[:args.states]] for _, part in truth.groupby("gruppe", sort=False)])
    picked = picked.sort_values(["ordner", "case"]).to_dict("records")
    tasks = [(w, str(Path(args.model).resolve()), args.draws, picked[w::args.workers], str(TRUTH)) for w in range(args.workers)]
    started = time.time()
    with ProcessPoolExecutor(args.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        frame = pd.concat(list(pool.map(draw, tasks)), ignore_index=True)
    MODELS.mkdir(exist_ok=True)
    frame.to_pickle(MODELS/f"{args.name}.pkl")
    (MODELS/f"{args.name}.json").write_text(json.dumps({"model": str(Path(args.model).resolve()), "states_per_group": args.states,
                                                        "draws": args.draws, "seconds": time.time()-started}, indent=1))
    print(f"MODELL {args.name}: {frame.case.nunique()} Fälle, {len(frame)} Zeilen, {time.time()-started:.0f} s", flush=True)


def effects_truth(truth, cols):
    """Je Gruppe und Merkmal: Mittel je Option, Wirkung (andere − Regel) und SE aus den gelosten Zuständen."""
    rows = []
    for g, part in truth.groupby("gruppe", sort=False):
        a, b = part[part.rule], part[~part.rule]
        for f in cols:
            xa, xb = a[f].dropna(), b[f].dropna()
            if len(xa) < 20 or len(xb) < 20:
                continue
            rows.append({"gruppe": g, "merkmal": f, "wahr_regel": xa.mean(), "wahr_andere": xb.mean(), "wahr_wirkung": xb.mean()-xa.mean(),
                         "wahr_se": np.sqrt(xa.var()/len(xa)+xb.var()/len(xb)), "n_regel": len(xa), "n_andere": len(xb)})
    return pd.DataFrame(rows)


def effects_model(drawn, cols):
    rows = []
    for g, part in drawn.groupby("gruppe", sort=False):
        wide = {f: part.pivot_table(index=["ordner", "case"], columns="rule", values=f) for f in cols if f in part}
        for f, w in wide.items():
            if True not in w or False not in w:
                continue
            if f.startswith(("t:", "pos:")):  # bedingtes Mittel: je Zustand mit der Wahrscheinlichkeit des Auftretens gewichtet (wie die Wahrheit)
                p = part.pivot_table(index=["ordner", "case"], columns="rule", values="occ:"+f.split(":", 1)[1]).reindex(w.index)
                level = {r: float((w[r]*p[r]).sum()/p[r][w[r].notna()].sum()) if p[r][w[r].notna()].sum() > 0 else np.nan for r in (True, False)}
                rows.append({"gruppe": g, "merkmal": f, "modell_regel": level[True], "modell_andere": level[False],
                             "modell_wirkung": level[False]-level[True], "modell_se": np.nan})
                continue
            d = (w[False]-w[True]).dropna()
            rows.append({"gruppe": g, "merkmal": f, "modell_regel": w[True].mean(), "modell_andere": w[False].mean(),
                         "modell_wirkung": d.mean(), "modell_se": d.std(ddof=1)/np.sqrt(len(d)) if len(d) > 1 else np.nan})
    return pd.DataFrame(rows)


def kind_of(f):
    return f.split(":")[0] if ":" in f else ("ende" if f.startswith("ende_") else f)


def evaluate(args):
    truth = load_truth()
    names = args.names.split(",")
    cols = [c for c in truth.columns if c.startswith(("occ:", "cnt:", "t:", "pos:", "ende_")) or c in ("rest", "n_events")]
    et = effects_truth(truth, cols)
    lines = [f"# Zielfreier Prüfstand ({time.strftime('%Y-%m-%d %H:%M')})", "",
             f"Wahrheit: {len(truth)} geloste Zustände ({truth.groupby('gruppe').size().to_dict()}), "
             f"Ordner {truth.ordner.nunique()}. Wirkung = andere Option − Regel-Option. z = (Modell − Wahrheit) / SE der Wahrheit.", ""]
    summary, detail = [], []
    for name in names:
        drawn = pd.read_pickle(MODELS/f"{name}.pkl")
        em = effects_model(drawn, cols)
        both = et.merge(em, on=["gruppe", "merkmal"])
        # nur Merkmale mit tragfähiger Wahrheit: Auftreten in ≥ 2 % der Zustände je Option bzw. Zeiten / Positionen mit ≥ 50 Fällen
        occ = truth.groupby("gruppe")[[c for c in cols if c.startswith("occ:")]].mean()
        def ok(r):
            if not r.wahr_se > 0:
                return False
            k = kind_of(r.merkmal)
            if k in ("occ", "cnt", "t", "pos"):
                a = r.merkmal.split(":", 1)[1]
                rate = occ.loc[r.gruppe, f"occ:{a}"]
                return rate >= 0.02 and (k != "occ" or rate <= 0.98) and min(r.n_regel, r.n_andere) >= 50
            return True
        both = both[both.apply(ok, axis=1)].copy()
        both["z_wirkung"] = (both.modell_wirkung-both.wahr_wirkung)/both.wahr_se
        both["z_lage_regel"] = (both.modell_regel-both.wahr_regel)/both.wahr_se
        both["modell"] = name
        detail.append(both)
        for (g, k), part in both.groupby(["gruppe", both.merkmal.map(kind_of)], sort=False):
            truth_sig = part[np.abs(part.wahr_wirkung/part.wahr_se) > 3]
            summary.append({"modell": name, "gruppe": g, "art": k, "merkmale": len(part),
                            "davon Wirkung wahr ≠ 0 (|z|>3)": len(truth_sig),
                            "Korrelation Wirkung Modell/Wahrheit": part.modell_wirkung.corr(part.wahr_wirkung) if len(part) > 2 else np.nan,
                            "Vorzeichen richtig (wahr ≠ 0)": (np.sign(truth_sig.modell_wirkung) == np.sign(truth_sig.wahr_wirkung)).mean() if len(truth_sig) else np.nan,
                            "median |z| Wirkung": part.z_wirkung.abs().median(),
                            "Anteil |z| > 3 Wirkung": (part.z_wirkung.abs() > 3).mean()})
    detail = pd.concat(detail, ignore_index=True)
    summary = pd.DataFrame(summary)
    detail.to_csv(HERE/"pruefstand_merkmale.csv", index=False)
    summary.to_csv(HERE/"pruefstand_zusammenfassung.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_rows", 400):
        lines += ["## Optionswirkung je Gruppe und Merkmalsart", "```", summary.round(3).to_string(index=False), "```", ""]
        key = ["rest", "n_events", "ende_A_Cancelled", "ende_A_Pending", "cnt:O_Create Offer", "occ:O_Sent (mail and online)",
               "t:A_Validating", "t:O_Accepted", "t:A_Cancelled", "occ:W_Call incomplete files", "cnt:W_Validate application"]
        view = detail[detail.merkmal.isin(key)][["modell", "gruppe", "merkmal", "wahr_wirkung", "wahr_se", "modell_wirkung", "z_wirkung",
                                                 "wahr_regel", "modell_regel"]]
        lines += ["## Wichtige Merkmale: Wirkung und Lage (Regel-Option)", "```", view.round(3).to_string(index=False), "```", ""]
        # fallgenaue Güte gegenüber dem Gruppenmittel (gleiche Gruppe und Option, ohne Prefix-Information)
        skill = []
        for name in names:
            drawn = pd.read_pickle(MODELS/f"{name}.pkl")
            chosen = drawn[drawn.gewaehlt]
            for g, part in chosen.groupby("gruppe", sort=False):
                tg = truth[truth.gruppe == g]
                merged = part.merge(tg[["ordner", "case"]+cols], on=["ordner", "case"], suffixes=("", "_wahr"))
                for kind, prefix in (("Auftreten (Brier)", "brier|occ:"), ("Endzustand (Brier)", "brier|ende_")):
                    fs = [c for c in part.columns if c.startswith(prefix)]
                    m_score, b_score = [], []
                    for c in fs:
                        f = c.split("|", 1)[1]
                        rate = tg.groupby("rule")[f].mean()
                        base_p = merged.rule.map(rate)
                        if tg[f].mean() < 0.02 or tg[f].mean() > 0.98:
                            continue
                        m_score.append(merged[c].mean())
                        b_score.append(((base_p-merged[f+"_wahr"])**2).mean())
                    if b_score:
                        skill.append({"modell": name, "gruppe": g, "art": kind, "Merkmale": len(b_score),
                                      "Modell": np.mean(m_score), "Gruppenmittel": np.mean(b_score), "Skill": 1-np.sum(m_score)/np.sum(b_score)})
                for f in SCORE_NUM+SCORE_TIME:
                    c = f"crps|{f}"
                    if c not in part or merged[c].notna().sum() < 50:
                        continue
                    sub = merged[merged[c].notna()]
                    pools = {r: tg.loc[tg.rule == r, f].dropna().to_numpy() for r in (True, False)}
                    b = np.mean([crps(pools[r], y, fair=False) for r, y in zip(sub.rule, sub[f+"_wahr"])])
                    skill.append({"modell": name, "gruppe": g, "art": f"CRPS {f}", "Merkmale": len(sub), "Modell": sub[c].mean(),
                                  "Gruppenmittel": b, "Skill": 1-sub[c].mean()/b})
        skill = pd.DataFrame(skill)
        skill.to_csv(HERE/"pruefstand_skill.csv", index=False)
        main = skill[~skill.art.str.startswith("CRPS t:") | skill.art.isin(["CRPS t:A_Validating", "CRPS t:O_Accepted", "CRPS t:A_Cancelled", "CRPS t:A_Pending"])]
        lines += ["## Fallgenaue Güte der gewählten Option gegen die echte Fortsetzung (Skill > 0: besser als das Gruppenmittel ohne Prefix)",
                  "```", main.round(3).to_string(index=False), "```", ""]
        # Teilgruppen des Prefix: Wirkung auf die Restzeit und den Storno-Anteil
        truth = truth.assign(betrag=pd.qcut(truth["case:RequestedAmount"].astype(float), 3, labels=["Betrag niedrig", "Betrag mittel", "Betrag hoch"], duplicates="drop"),
                             alter_k=truth.groupby("gruppe")["alter"].transform(
                                 lambda a: pd.qcut(a.rank(method="first"), 3, labels=["jung", "mittel", "alt"]).astype(str)))
        sub_rows = []
        for name in names:
            drawn = pd.read_pickle(MODELS/f"{name}.pkl").merge(truth[["ordner", "case", "betrag", "alter_k", "case:ApplicationType"]], on=["ordner", "case"])
            for split_by in ("betrag", "alter_k", "case:ApplicationType"):
                for (g, v), part in truth.groupby(["gruppe", split_by], sort=False, observed=True):
                    mp = drawn[(drawn.gruppe == g) & (drawn[split_by] == v)]
                    for f in ("rest", "ende_A_Cancelled"):
                        a, b = part[part.rule][f], part[~part.rule][f]
                        w = mp.pivot_table(index=["ordner", "case"], columns="rule", values=f)
                        if len(a) < 30 or len(b) < 30 or True not in w or False not in w or len(w) < 20:
                            continue
                        sub_rows.append({"modell": name, "gruppe": g, "teilung": split_by, "wert": v, "merkmal": f,
                                         "wahr": b.mean()-a.mean(), "se": np.sqrt(a.var()/len(a)+b.var()/len(b)),
                                         "modell_wirkung": (w[False]-w[True]).mean(), "zustaende_modell": len(w)})
        sub_rows = pd.DataFrame(sub_rows)
        sub_rows.to_csv(HERE/"pruefstand_teilgruppen.csv", index=False)
        if len(sub_rows):
            sub_rows["z"] = (sub_rows.modell_wirkung-sub_rows.wahr)/sub_rows.se
            lines += ["## Optionswirkung in Teilgruppen des Prefix", "```", sub_rows.round(3).to_string(index=False), "```", ""]
    (HERE/"pruefstand.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


def seeds_from(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b)+1)) if b else [int(a)]
    return out


def main():
    global ARRIVALS, WINDOW, TRUTH, MODELS
    parser = argparse.ArgumentParser()
    parser.add_argument("modus", choices=["wahrheit", "modell", "auswerten"])
    parser.add_argument("--seeds", default="0-7")
    parser.add_argument("--groups", default=",".join(GROUPS))
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--name")
    parser.add_argument("--model")
    parser.add_argument("--names")
    parser.add_argument("--states", type=int, default=500)
    parser.add_argument("--draws", type=int, default=50)
    parser.add_argument("--klein", action="store_true", help="Rauchtest: 600 Ankünfte, Fenster 100–500, Ordner rauchtest/")
    args = parser.parse_args()
    if args.klein:
        ARRIVALS, WINDOW = 600, (100, 500)
        TRUTH, MODELS = HERE/"rauchtest/wahrheit", HERE/"rauchtest/modelle"
        globals()["HERE"] = HERE/"rauchtest"
    if args.modus == "wahrheit":
        tasks = [(g, s) for g in args.groups.split(",") for s in seeds_from(args.seeds)]
        with ProcessPoolExecutor(min(args.workers, len(tasks)), mp_context=multiprocessing.get_context("spawn"),
                                 initializer=_init, initargs=(ARRIVALS, WINDOW, str(TRUTH))) as pool:
            for folder in pool.map(simulate, tasks):
                print("fertig", folder, flush=True)
    elif args.modus == "modell":
        run_model(args)
    else:
        evaluate(args)


def _init(arrivals, window, truth):
    global ARRIVALS, WINDOW, TRUTH
    ARRIVALS, WINDOW, TRUTH = arrivals, tuple(window), Path(truth)


if __name__ == "__main__":
    main()
