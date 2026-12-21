"""Freie Suffixe und kontextabhängige Aktionskontraste auf unberührten v5-RCT-Testfällen.

Liest einen eingefrorenen Checkpoint; das laufende Training wird nicht verändert.
Übergänge werden ausschließlich aus dem tatsächlichen Trainingsteil abgeleitet.
Aktionskontraste beziehen sich auf realisierte RCT-Outcomes, nicht auf die additiven
Vorgaben der Effektkonfiguration. Ein Fall wird nur beim ersten Besuch ausgewertet;
Entscheidungen mit nur einer verfügbaren Option sind ausgeschlossen.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import hashlib
import html
import itertools
import json
import multiprocessing
import os
from pathlib import Path
import shutil
import sys
import time
import warnings

ROOT = Path(__file__).resolve().parents[2]
os.environ["CUDA_VISIBLE_DEVICES"] = ""
for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
warnings.filterwarnings("ignore", message="DataFrameGroupBy.apply operated.*", category=FutureWarning)

CASE, ACT, LC, TIME = "case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp"
DAY = 86400.
BASE = ROOT / "prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203"
DEFAULT_MODEL = ROOT / "prescriptive/models/psp_training_bpic17_sim_v5_kontext_rct60k_zz_tf10_step005_teil1"
METRICS = ("rest_tage", "abweichungen", "events", "ohne_ende", "duplicate_complete", "validate_start")


def setup(catalog):
    os.environ["PSP_CATALOG"] = str(catalog)
    from prescriptive.helpers.datasets import add_paths
    add_paths()


def snapshot(source, out):
    import torch
    target = out / "checkpoint"
    target.mkdir(exist_ok=True)
    if not (target / "snapshot.json").exists():
        # resume.pt wird atomar gespeichert; Gewichte gegen last.pt prüfen.
        for _ in range(3):
            for name in ("model.pkl", "last.pt", "resume.pt"):
                shutil.copyfile(source / name, target / name)
            resume = torch.load(target / "resume.pt", map_location="cpu", weights_only=False)
            last = torch.load(target / "last.pt", map_location="cpu", weights_only=False)
            if resume["model"].keys() == last["model_state_dict"].keys() and all(
                    torch.equal(v, last["model_state_dict"][k]) for k, v in resume["model"].items()):
                break
        else:
            raise RuntimeError("Kein konsistenter Checkpoint kopiert")
        meta = {"epoch": int(resume["epoch"]), "teacher_forcing": resume["teacher_forcing"],
                "source": str(source), "created": datetime.now().astimezone().isoformat(),
                "sha256": {n: hashlib.sha256((target / n).read_bytes()).hexdigest()
                           for n in ("model.pkl", "last.pt", "resume.pt")}}
        (target / "snapshot.json").write_text(json.dumps(meta, indent=2))
    return json.loads((target / "snapshot.json").read_text())


def context(point, first, age):
    small = float(first["case:RequestedAmount"]) < 11000
    if point in ("handle_leads", "annehmen_bei_konzept"):
        return "Betrag < 11.000" if small else "Betrag >= 11.000"
    if point == "annehmen_nach_vervollstaendigung":
        if age >= 1:
            return "Dauer >= 1 Tag"
        return "< 1 Tag, Auto/Umschuldung" if first["case:LoanGoal"] in ("Car", "Existing loan takeover") else "< 1 Tag, anderer Zweck"
    if point == "channel+angebot_nachlegen":
        return "Dauer >= 1,71 Tage" if age >= 1.71 else ("< 1,71 Tage, Betrag < 11.000" if small else "< 1,71 Tage, Betrag >= 11.000")
    if point == "neues_angebot_beim_nachfassen":
        return "Dauer >= 7 Tage" if age >= 7 else ("< 7 Tage, Limit raise" if first["case:ApplicationType"] == "Limit raise" else "< 7 Tage, anderer Antragstyp")
    raise ValueError(point)


def tokens(events):
    return [str(e[ACT]) + "|" + str(e.get(LC, "complete")) for e in events]


def metrics(prefix, suffix, gaps, trans, align=True):
    from interventions.work_state import WorkState
    from prescriptive.policies.konformanz_policy import abweichungen, projektion_tokens
    before = tokens(prefix)
    prev, last = before[-1], {}
    for token in before:
        a, _, lc = token.rpartition("|")
        last[a] = lc
    state = WorkState.from_events(prefix)
    between = within = within_total = state_bad = 0
    for token in suffix:
        between += (prev, token) not in trans["between"]
        a, _, lc = token.rpartition("|")
        if a in last:
            within_total += 1
            within += (a, last[a], lc) not in trans["within"]
        state_bad += not state.permits(token)
        state.push(token)
        last[a], prev = lc, token
    full = before + suffix
    return {"rest_tage": float(np.sum(gaps)), "events": len(suffix),
            "bad_between": between, "bad_within": within, "within_total": within_total,
            "state_bad": state_bad, "any_bad": bool(between or within),
            "ohne_ende": not state.business_end, "offene_arbeit": bool(state.active),
            "duplicate_complete": full.count("A_Complete|complete") > 1,
            "validate_start": "W_Validate application|start" in full,
            "abweichungen": abweichungen(projektion_tokens(full)) if align else np.nan}


def prepare(args):
    from prescriptive.helpers.training import test_cases
    from prescriptive.estimators.psp_model import PSPModel, VALIDATION_SHARE
    from interventions import option_token
    from event_log_loader.new_event_log_loader_v2 import EventLogSplitter
    from types import SimpleNamespace
    raw = pd.read_pickle(args.data / "log_raw.pkl").sort_values([CASE, TIME], kind="stable")
    ids = np.sort(raw[CASE].astype(str).unique())
    test = test_cases(pd.DataFrame({CASE: ids}))
    remaining = ids[~np.isin(ids, list(test))]
    np.random.seed(42)
    train, val, _ = EventLogSplitter(VALIDATION_SHARE, 0).split(SimpleNamespace(df=pd.DataFrame({CASE: remaining}), case_name=CASE))
    train_ids = set(train[CASE])
    assert not (train_ids & test)
    trans = {"between": set(), "within": set()}
    training = raw[raw[CASE].isin(train_ids)][[CASE, ACT, LC]].copy()
    training["token"] = training[ACT].astype(str) + "|" + training[LC].astype(str)
    for _, values in training.groupby(CASE, sort=False).token:
        values = list(values)
        trans["between"].update(zip(values, values[1:]))
        last = {}
        for t in values:
            a, _, lc = t.rpartition("|")
            if a in last:
                trans["within"].add((a, last[a], lc))
            last[a] = lc
    pd.to_pickle(trans, args.out / "transitions.pkl")
    del training
    heldout = {str(c): d.to_dict("records") for c, d in raw[raw[CASE].isin(test)].groupby(CASE, sort=False)}
    del raw
    choices = pd.concat([pd.read_pickle(p) for p in sorted(args.data.glob("run*_choices.pkl"))], ignore_index=True)
    choices = choices[choices.case.isin(test)].drop_duplicates(["case", "point"], keep="first")
    model = PSPModel.load(str(args.out / "checkpoint/model.pkl"))
    rejected, notes = Counter(), Counter()
    cached = {}
    if args.reuse_truth and (args.out / "truth.pkl").exists():
        cached = {(r["case"], r["point"]): r for r in pd.read_pickle(args.out / "truth.pkl").to_dict("records")}
    records, truth = [], []
    started = time.monotonic()
    for row in choices.itertuples():
        if row.options < 2:
            rejected["only_one_option"] += 1
            continue
        point = model.points[row.point]
        options = list(point.options)
        if row.options != len(options):
            rejected["reduced_option_set"] += 1
            continue
        events = heldout[row.case]
        # Uhrzeit ist im Rohlog auf Mikrosekunden gerundet.
        ts = np.array([pd.Timestamp(e[TIME]).timestamp() for e in events])
        index = int(np.searchsorted(ts, row.time + 0.000002, side="right")) - 1
        if index < 0 or abs(ts[index] - row.time) > .00001:
            rejected["decision_missing"] += 1
            continue
        if events[index][ACT] != point.activity or str(events[index][LC]) != str(point.lifecycle):
            rejected["decision_token_mismatch"] += 1
            continue
        observed = next((o for o in options if option_token(o) == option_token(row.choice)), None)
        if observed is None or index + 1 >= len(events):
            rejected["unknown_option_or_no_following_event"] += 1
            continue
        immediate_match = tokens([events[index + 1]])[0] == option_token(observed)
        if not immediate_match:
            notes["included_non_immediate_option"] += 1
        prefix, suffix = events[:index + 1], events[index + 1:]
        age = (row.time - ts[0]) / DAY
        group = context(row.point, events[0], age)
        r = {"case": row.case, "point": row.point, "group": group, "observed": observed,
             "now": row.time, "prefix": prefix, "options": options}
        records.append(r)
        truth.append(cached.get((row.case, row.point)) or
                     ({k: r[k] for k in ("case", "point", "group", "observed")} |
                      metrics(prefix, tokens(suffix), np.diff(ts[index:]) / DAY, trans)))
        if len(truth) % 5000 == 0:
            print(f"Echte erste Entscheidungen: {len(truth)}, {time.monotonic()-started:.1f}s", flush=True)
    frame = pd.DataFrame(records)
    selected = frame.groupby(["point", "group"], group_keys=False, sort=True).sample(
        n=args.prefixes, random_state=1934).reset_index(drop=True)
    selected["seed"] = np.arange(len(selected)) + 438200
    selected.to_pickle(args.out / "prefixes.pkl")
    pd.DataFrame(truth).to_pickle(args.out / "truth.pkl")
    pd.DataFrame(truth).to_csv(args.out / "rct_erste_entscheidungen.csv", index=False)
    meta = {"train_cases": len(train_ids), "validation_cases": len(val), "test_cases": len(test),
            "eligible_first_decisions": len(truth), "selected_prefixes": len(selected),
            "prefixes_per_group": args.prefixes, "draws_per_option": args.draws,
            "rejected": dict(rejected), "notes": dict(notes), "transitions_between": len(trans["between"]),
            "transitions_within": len(trans["within"]), "seed": 1934,
            "catalog": str(args.catalog), "dataset": str(args.data)}
    (args.out / "design.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2), flush=True)


def draw_job(job):
    out, catalog, chunk, part, draws = job
    setup(catalog)
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    model = PSPModel.load_checkpoint(str(out / "checkpoint"))
    model.set_threads(1)
    model.params["option_as"] = "encoder"
    # Prüfen ohne nachträgliche Übergangs-/Work-State-Masken oder Kalibrierung.
    assert not getattr(model, "transition_rules", None)
    assert not getattr(model, "work_state_constraints", False)
    assert not getattr(model, "option_gap_distributions", None)
    trans = pd.read_pickle(out / "transitions.pkl")
    rows, raw_draws = [], []
    start = time.monotonic()
    for i, r in enumerate(part):
        torch.manual_seed(int(r["seed"]))
        point = model.points[r["point"]]
        drawn, _ = model.option_suffixes(point, r["prefix"], r["options"], r["now"], draws)
        for option, suffixes in zip(r["options"], drawn):
            raw_draws.append({k: r[k] for k in ("case", "point", "group", "observed")} |
                             {"option": option, "suffixes": suffixes})
            measurements = [metrics(r["prefix"], [s[0] for s in suffix], [s[2]/DAY for s in suffix], trans)
                            for suffix in suffixes]
            means = pd.DataFrame(measurements).mean().to_dict()
            rows.append({k: r[k] for k in ("case", "point", "group", "observed")} |
                        {"option": option, "draws": draws} | means)
        if (i+1) % 10 == 0 or i == len(part)-1:
            print(f"Teil {chunk}: {i+1}/{len(part)} Prefixe, {time.monotonic()-start:.1f}s", flush=True)
            pd.DataFrame(rows).to_pickle(out / f"draws_chunk{chunk}.pkl")
            pd.to_pickle(raw_draws, out / f"suffixes_chunk{chunk}.pkl")
    return rows


def contrast(frame, left, right, column, paired=False):
    if paired:
        pivot = frame.pivot(index="case", columns="option", values=column)
        d = pivot[right] - pivot[left]
        return float(d.mean()), float(d.std(ddof=1)/np.sqrt(len(d)))
    a = frame.loc[frame.observed == left, column]
    b = frame.loc[frame.observed == right, column]
    return float(b.mean()-a.mean()), float(np.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b)))


def report(args):
    truth = pd.read_pickle(args.out / "truth.pkl")
    predicted = pd.read_pickle(args.out / "predicted.pkl")
    summaries, contrasts = [], []
    for (point, group), part in predicted.groupby(["point", "group"], sort=True):
        real = truth[(truth.point == point) & (truth.group == group)]
        options = list(part.option.unique())
        for option in options:
            a, b = real[real.observed == option], part[part.option == option]
            summaries.append({"point": point, "group": group, "option": option,
                              "rct_cases": len(a), "model_prefixes": len(b),
                              **{f"rct_{k}": a[k].mean() for k in METRICS},
                              **{f"model_{k}": b[k].mean() for k in METRICS}})
        for left, right in itertools.combinations(options, 2):
            for metric in ("rest_tage", "abweichungen", "duplicate_complete", "validate_start"):
                actual, se = contrast(real, left, right, metric)
                estimate, model_se = contrast(part, left, right, metric, paired=True)
                contrasts.append({"point": point, "group": group, "left": left, "right": right,
                                  "metric": metric, "rct_right_minus_left": actual, "rct_se": se,
                                  "model_right_minus_left": estimate, "model_se_prefix": model_se,
                                  "same_direction": actual * estimate > 0,
                                  "rct_clear": abs(actual) > 1.96 * se,
                                  "model_clear": abs(estimate) > 1.96 * model_se,
                                  "difference": estimate-actual})
    effects = pd.DataFrame(contrasts)
    means = pd.DataFrame(summaries)
    interactions = []
    for (point, left, right, metric), part in effects.groupby(["point", "left", "right", "metric"]):
        for a, b in itertools.combinations(part.to_dict("records"), 2):
            actual = b["rct_right_minus_left"] - a["rct_right_minus_left"]
            estimate = b["model_right_minus_left"] - a["model_right_minus_left"]
            se = np.hypot(a["rct_se"], b["rct_se"])
            model_se = np.hypot(a["model_se_prefix"], b["model_se_prefix"])
            interactions.append({"point": point, "left": left, "right": right, "metric": metric,
                                 "group_a": a["group"], "group_b": b["group"],
                                 "rct_interaction": actual, "rct_se": se, "model_interaction": estimate,
                                 "model_se_prefix": model_se, "same_direction": actual*estimate > 0,
                                 "rct_clear": abs(actual) > 1.96*se,
                                 "model_clear": abs(estimate) > 1.96*model_se,
                                 "rct_reversal": a["rct_right_minus_left"]*b["rct_right_minus_left"] < 0,
                                 "model_reversal": a["model_right_minus_left"]*b["model_right_minus_left"] < 0})
    interactions = pd.DataFrame(interactions)
    interactions.to_csv(args.out / "kontext_interaktionen.csv", index=False)
    effects.to_csv(args.out / "effektkontraste.csv", index=False)
    means.to_csv(args.out / "gruppenmittel.csv", index=False)
    selected = pd.read_pickle(args.out / "prefixes.pkl")
    observed = predicted[predicted.option == predicted.observed]
    true_selected = truth.merge(selected[["case", "point"]], on=["case", "point"], validate="1:1")
    validity = []
    for source, f in (("Modell, beobachtete Aktion", observed), ("RCT, dieselben Prefixe", true_selected),
                      ("Modell, alle Aktionen", predicted)):
        validity.append({"source": source, "prefix_options": len(f),
                         "suffixes": int(f.draws.sum()) if "draws" in f else len(f),
                         "events_total": float((f.events*f.draws).sum()) if "draws" in f else int(f.events.sum()),
                         "bad_between_total": float((f.bad_between*f.draws).sum()) if "draws" in f else int(f.bad_between.sum()),
                         "bad_within_total": float((f.bad_within*f.draws).sum()) if "draws" in f else int(f.bad_within.sum()),
                         "bad_between_per100_events": 100*f.bad_between.sum()/f.events.sum(),
                         "bad_within_per100_events": 100*f.bad_within.sum()/f.events.sum(),
                         "bad_within_per100_repeat_transitions": 100*f.bad_within.sum()/f.within_total.sum(),
                         "state_bad_per100_events": 100*f.state_bad.sum()/f.events.sum(),
                         "suffixes_with_bad_pct": 100*f.any_bad.mean(),
                         "missing_business_end_pct": 100*f.ohne_ende.mean(),
                         "open_work_pct": 100*f.offene_arbeit.mean(),
                         "remaining_days": f.rest_tage.mean(), "events": f.events.mean(),
                         "conformance_deviations": f.abweichungen.mean()})
    validity = pd.DataFrame(validity)
    validity.to_csv(args.out / "uebergaenge.csv", index=False)
    # Häufigste konkrete Fehler bleiben neben den Raten nachprüfbar.
    from prescriptive.estimators.psp_model import PSPModel
    metadata_model = PSPModel.load(str(args.out / "checkpoint/model.pkl"))
    prefix_capacity = metadata_model.encoder_decoder.window_size - metadata_model.encoder_decoder.min_suffix_size
    del metadata_model
    trans = pd.read_pickle(args.out / "transitions.pkl")
    prefix_map = {(r["case"], r["point"]): tokens(r["prefix"]) for r in selected.to_dict("records")}
    bad_pairs, bad_lifecycles = Counter(), Counter()
    cap_count = cap_without_end = missing_without_cap = inspected = 0
    for path in sorted(args.out.glob("suffixes_chunk[0-9]*.pkl")):
        for r in pd.read_pickle(path):
            if r["option"] != r["observed"]:
                continue
            before = prefix_map[(r["case"], r["point"])]
            for suffix in r["suffixes"]:
                inspected += 1
                # Encoder-Option ist bereits enthalten; danach gilt das normale draw_cases-Limit.
                capped = len(suffix) >= 1 + max(prefix_capacity-len(before), 1)
                missing = not any(t.startswith(("A_Pending|", "A_Cancelled|", "A_Denied|")) for t in before + [s[0] for s in suffix])
                cap_count += capped
                cap_without_end += capped and missing
                missing_without_cap += missing and not capped
                previous = before[-1]
                last = {t.rpartition("|")[0]: t.rpartition("|")[2] for t in before}
                for token, _, _ in suffix:
                    a, _, lc = token.rpartition("|")
                    if (previous, token) not in trans["between"]:
                        bad_pairs[(previous, token)] += 1
                    if a in last and (a, last[a], lc) not in trans["within"]:
                        bad_lifecycles[(a, last[a], lc)] += 1
                    previous, last[a] = token, lc
    error_rows = [{"type": "between", "from": a, "to": b, "count": n}
                  for (a, b), n in bad_pairs.most_common()]
    error_rows += [{"type": "within", "activity": a, "from": b, "to": c, "count": n}
                   for (a, b, c), n in bad_lifecycles.most_common()]
    error_types = pd.DataFrame(error_rows)
    error_types.to_csv(args.out / "fehlerarten.csv", index=False)
    assert np.isclose(sum(bad_pairs.values()), (observed.bad_between*observed.draws).sum())
    assert np.isclose(sum(bad_lifecycles.values()), (observed.bad_within*observed.draws).sum())
    counts = {}
    for metric in ("rest_tage", "abweichungen"):
        f = effects[effects.metric == metric]
        clear = f[f.rct_clear]
        counts[metric] = {"contrasts": len(f), "same_direction": int(f.same_direction.sum()),
                          "rct_clear": len(clear), "rct_clear_same_direction": int(clear.same_direction.sum()),
                          "both_clear_same_direction": int((clear.same_direction & clear.model_clear).sum()),
                          "mae": float(f.difference.abs().mean())}
        interactions_clear = interactions[(interactions.metric == metric) & interactions.rct_clear]
        counts[metric]["clear_context_interactions"] = len(interactions_clear)
        counts[metric]["context_same_direction"] = int(interactions_clear.same_direction.sum())
        counts[metric]["context_both_clear_same_direction"] = int(
            (interactions_clear.same_direction & interactions_clear.model_clear).sum())
    result = {"checkpoint": json.loads((args.out / "checkpoint/snapshot.json").read_text()),
              "design": json.loads((args.out / "design.json").read_text()),
              "validity": validity.to_dict("records"), "effects": counts,
              "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "option_as": "encoder", "additional_sampling_constraints": False,
              "end_diagnostics": {"observed_action_suffixes": inspected, "at_decoder_limit": cap_count,
                                  "at_limit_without_business_end": cap_without_end,
                                  "without_end_before_limit": missing_without_cap,
                                  "prefix_capacity": int(prefix_capacity)}}
    (args.out / "summary.json").write_text(json.dumps(result, indent=2))
    shutil.copyfile(Path(__file__), args.out / "evaluate_v5_checkpoint.py")
    texts = ["<!doctype html><meta charset='utf-8'><title>v5 Checkpoint-Diagnose</title>",
             "<style>body{font-family:system-ui;margin:32px}table{border-collapse:collapse;font-size:13px}td,th{padding:7px;border:1px solid #ccc}th{background:#eee}p{max-width:1000px}</style>",
             f"<h1>v5: Diagnose nach Epoche {result['checkpoint']['epoch']}</h1>",
             "<p>Freie, ungefilterte Suffixe; Option im Encoder. Nur Testfälle, erste Besuche und echte Auswahl zwischen mehreren Aktionen. "
             "Kontexte sind am Entscheidungszeitpunkt definiert. Gleich viele zufällige Prefixe je Kontext; keine repräsentative Gewichtung nach Häufigkeit im Gesamtdatensatz.</p>",
             "<h2>Übergänge</h2><p>Unbekannte Übergänge gegenüber dem tatsächlichen Trainingsteil. Zwischen: direkt benachbarte Aktivität|Lifecycle-Tokens. "
             "Innerhalb: aufeinanderfolgende Lifecycle-Zustände derselben Aktivität, einschließlich Prefixhistorie. Die beiden Fehlerarten können sich überlappen. "
             "Absichtlich erzeugte Konformanzabweichungen werden durch BPMN-Alignments separat bewertet. Kein fachliches Ende kann auch aus dem regulären Decoder-Längenlimit entstehen.</p>",
             validity.round(4).to_html(index=False),
             "<pre>"+html.escape(json.dumps(result["end_diagnostics"], indent=2))+"</pre>",
             "<h2>Häufigste unbekannte Übergänge</h2>", error_types.head(15).to_html(index=False),
             "<h2>Aktionsunterschiede</h2><p>Kontrast = rechte minus linke Aktion, bei Restzeit und Abweichungen ist kleiner besser. "
             "RCT: realisierte Outcomes aller passenden Testfälle; Modell: gepaarte Optionen auf identischen Prefixen mit gemeinsamen Zufallszahlen. "
             "Konformanz = Alignment-Abweichungen der vollständigen Spur inklusive Prefix. SE-Modell beschreibt die Streuung über Prefixe und Ziehungen, keine Unsicherheit über trainierte Gewichte. "
             "95%-Grenze als deskriptive Orientierung ohne Korrektur für Mehrfachvergleiche. Eine zufällig passende Richtung allein beweist kein gelerntes Muster. "
             "Die späteren RCT-Aktionen sind ebenfalls randomisiert; die absoluten vorgegebenen Tage sind kein direktes Vergleichsziel für den gesamten verbleibenden Verlauf.</p>",
             "<pre>"+html.escape(json.dumps(counts, indent=2))+"</pre>",
             effects[effects.metric.isin(["rest_tage", "abweichungen"])].round(4).to_html(index=False),
             "<h2>Kontextabhängigkeit</h2><p>Differenz der Aktionskontraste zwischen Kontext B und A: prüft, ob die Wirkung mit dem Kontext variiert. "
             "Gleiche Richtung des Aktionskontrasts in mehreren Gruppen allein belegt diese Kontextabhängigkeit nicht.</p>",
             interactions[interactions.metric.isin(["rest_tage", "abweichungen"])].round(4).to_html(index=False),
             "<h2>Gruppenmittel</h2>", means.round(4).to_html(index=False),
             "<h2>Versuchsdesign und Ausschlüsse</h2><pre>"+html.escape(json.dumps(result['design'], indent=2))+"</pre>"]
    (args.out / "auswertung.html").write_text("\n".join(texts))
    print(json.dumps(result, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "prescriptive/data/rct_bpic17_sim_v5_kontext_60k")
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--out", type=Path, default=BASE / "tf10_step005/diagnose_ep3_20261204")
    parser.add_argument("--catalog", type=Path, default=BASE / "catalog.yaml")
    parser.add_argument("--prefixes", type=int, default=40)
    parser.add_argument("--draws", type=int, default=20)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--reuse-truth", action="store_true", help="Unveränderte RCT-Metriken aus demselben Ausgabeordner wiederverwenden")
    parser.add_argument("--mode", choices=("prepare", "draw", "report", "all", "smoke"), default="all")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "matplotlib").mkdir(exist_ok=True)
    os.environ["MPLCONFIGDIR"] = str(args.out / "matplotlib")
    setup(args.catalog)
    if args.mode in ("all", "prepare"):
        print("Snapshot:", snapshot(args.model, args.out), flush=True)
        prepare(args)
    if args.mode == "smoke":
        f = pd.read_pickle(args.out / "prefixes.pkl").groupby("point", sort=False).head(1)
        start = time.monotonic()
        r = draw_job((args.out, args.catalog, "smoke", f.to_dict("records"), args.draws))
        print("SMOKE", len(r), time.monotonic()-start, flush=True)
    if args.mode in ("all", "draw"):
        design = json.loads((args.out / "design.json").read_text())
        f = pd.read_pickle(args.out / "prefixes.pkl")
        chunks = [f.iloc[i::args.workers].to_dict("records") for i in range(args.workers)]
        jobs = [(args.out, args.catalog, i, c, design["draws_per_option"]) for i, c in enumerate(chunks)]
        rows = []
        with ProcessPoolExecutor(args.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
            for part in pool.map(draw_job, jobs):
                rows.extend(part)
        pd.DataFrame(rows).to_pickle(args.out / "predicted.pkl")
    if args.mode in ("all", "draw", "report"):
        report(args)


if __name__ == "__main__":
    main()
