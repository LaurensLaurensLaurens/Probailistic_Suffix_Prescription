"""
Sagen die nachtrainierten Optionsnetze aus Run_Echt_15_RCT0_Rev4 die Zeiten besser voraus als ihr Ausgangsnetz?

Die 8 Netze (je Wahlpunkt und Option eines) wurden ab ZZ-TF1 Epoche 15 auf dem echten Log weitertrainiert, nur ab dem Options-Event ihres
Wahlpunkts, zuletzt mit einem Verlust auf die Restzeit des Falls. Verglichen wird an genau diesen Stellen, nur Testfälle, erster Besuch je Fall:
- nächster W_: erster Beginn (start/resume) eines W_-Schritts mehr als 12 Stunden nach dem Options-Event (der allererste folgt fast immer nach
  Minuten); Median über 100 Suffixe gegen den tatsächlichen
- zu: Anteil der gezogenen Beginne in Wochenstunden, in denen im Trainingslog praktisch niemand beginnt (Nacht, Sonntag)
- Restzeit: Mittel der Suffixe bis zum Fallende gegen die tatsächliche
Vergleich ohne PSP: Median bzw. Mittel der Trainingsfälle am selben Options-Event. Es wird nichts trainiert.

Aufruf aus multi-instance/ (GPU):
    ../../../process-simulation-engine/.venv/bin/python -u -W ignore check_retrained_nets.py --out results/nachtrainiert
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import check_week_forecast as week
from check_psp_value import CLOSED
from check_week_forecast import CASE

MODELS = week.FOLDER.parents[1] / "models"
BASE = MODELS / "psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
NETS = {("annehmen_bei_konzept", "A_Accepted|complete"): "konzept_annehmen", ("annehmen_bei_konzept", "W_Complete application|start"): "konzept_bearbeiten",
        ("annehmen_nach_vervollstaendigung", "A_Accepted|complete"): "nachv_annehmen", ("annehmen_nach_vervollstaendigung", "W_Complete application|resume"): "nachv_weiter",
        ("angebot_nachlegen", "O_Create Offer|complete"): "nachlegen_weiteres", ("angebot_nachlegen", "O_Sent (mail and online)|complete"): "nachlegen_senden",
        ("handle_leads", "W_Handle leads|start"): "leads_rueckruf", ("handle_leads", "W_Handle leads|withdraw"): "leads_zurueck"}
DAY, PAUSE = 86400.0, 12 * 3600.0


def is_begin(label):
    return label.startswith("W_") and label.endswith(("|start", "|resume"))


def visits(model, log):
    """Erster Besuch je Fall und Option: Nummer des Options-Events, Abstand zum nächsten W_-Beginn (NaN: keiner) und zum Fallende in Sekunden."""
    from interventions import option_token
    labels = (log["concept:name"] + "|" + log["lifecycle:transition"]).to_numpy()
    begin, seconds = np.array([is_begin(l) for l in labels]), log["sekunden"].to_numpy()
    offset = {c: (i[0], i[-1] + 1) for c, i in log.groupby(CASE, sort=False).indices.items()}
    rows = []
    for point, found in model.samples(log).items():
        for case, (_, end, _), option in found:
            if (point, option_token(option)) not in NETS:
                continue
            first, last = offset[str(case)]
            at = first + end
            assert labels[at] == option_token(option), (case, labels[at], option)
            nxt = np.flatnonzero(begin[at + 1:last] & (seconds[at + 1:last] > seconds[at] + PAUSE))
            rows.append({"fall": str(case), "netz": NETS[point, option_token(option)], "n": end + 1, "jetzt": seconds[at],
                         "naechster": seconds[at + 1 + nxt[0]] - seconds[at] if len(nxt) else np.nan, "rest": seconds[last - 1] - seconds[at]})
    return pd.DataFrame(rows).drop_duplicates(["fall", "netz"]).reset_index(drop=True)


def draw(path, part, log, samples=100):
    """Je Zeile von part die Suffixe: (Zeile, Suffix, Zeitpunkt) aller W_-Beginne und (Zeile, Suffix, Restzeit)."""
    from batch_allocation.config import load_config
    from batch_allocation.contracts import CaseState
    from batch_allocation.sampler import SuffixSampler
    from batch_allocation.sessions import observed
    from prescriptive.estimators.psp_model import PSPModel
    import torch
    model = PSPModel.load(str(path))
    assert set(part["fall"]) <= {str(c) for c in model.test_cases}, "Testfälle im Training gesehen"
    assert not model.params.get("keyed_noise") and model.time_on_event() and model.lifecycle_tokens
    sampler = SuffixSampler(load_config(samples=samples, base_events=100, max_extra_events=0), model=model)
    torch.manual_seed(0)
    cases = {c: g for c, g in log[log[CASE].isin(set(part["fall"]))].groupby(CASE, sort=False)}
    jobs = []
    for case, n, now in zip(part["fall"], part["n"], part["jetzt"]):
        prefix = tuple(cases[case].drop(columns="sekunden").iloc[:n].to_dict("records"))
        jobs.append((CaseState(case, prefix, float(now), observed(prefix)[0]), samples))
    starts, rest = [], []
    for k in range(0, len(jobs), 400):
        for line, (draws, _) in enumerate(sampler._fill(jobs[k:k + 400], 0.0), start=k):
            for s, (events, ended) in enumerate(draws):
                starts += [(line, s, t) for label, t in events if is_begin(label)]
                rest.append((line, s, events[-1][1] if events else np.nan, ended))
    sampler.net.cpu()
    torch.cuda.empty_cache()
    return pd.DataFrame(starts, columns=["zeile", "suffix", "zeit"]), pd.DataFrame(rest, columns=["zeile", "suffix", "ende", "fertig"])


def hour_of_week(seconds):
    t = pd.to_datetime(np.asarray(seconds, dtype=float), unit="s", utc=True).tz_convert("Europe/Amsterdam")
    return np.asarray(t.weekday * 24 + t.hour)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cases", type=int, default=800, help="höchstens so viele Testfälle je Netz")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    log, unseen, sessions, _, _ = week.load_weeks()
    from prescriptive.estimators.psp_model import PSPModel
    v = visits(PSPModel.load(str(MODELS / "psp_model_durchlaufzeit_ol_konzept_annehmen_sv.pkl")), log)
    unseen = {str(c) for c in unseen}
    train, test = v[~v["fall"].isin(unseen)], v[v["fall"].isin(unseen)]
    share = np.bincount(hour_of_week(sessions.loc[~sessions["case"].astype(str).isin(unseen), "start"]), minlength=168)
    closed = share / share.sum() < CLOSED
    rows, single = [], []
    for name in NETS.values():
        part = test[test["netz"] == name]
        part = part.sample(min(args.cases, len(part)), random_state=0).reset_index(drop=True)
        usual = train[train["netz"] == name]
        has = part["naechster"].notna().to_numpy()
        real, rest = part["naechster"].to_numpy() / DAY, part["rest"].to_numpy() / DAY
        for label, path in (("Ausgangsnetz", BASE), ("nachtrainiert", MODELS / f"psp_model_durchlaufzeit_ol_{name}_sv.pkl"), ("ohne PSP", None)):
            begun = time.time()
            if path is None:
                median, mean = np.full(len(part), usual["naechster"].median() / DAY), np.full(len(part), usual["rest"].mean() / DAY)
                low, high = np.nanquantile(usual["naechster"] / DAY, [0.1, 0.9])
                low, high, night, none = np.full(len(part), low), np.full(len(part), high), np.nan, usual["naechster"].isna().mean()
            else:
                starts, ends = draw(path, part, log)
                night = closed[hour_of_week(starts["zeit"])].mean()
                first = starts[starts["zeit"] > part["jetzt"].to_numpy()[starts["zeile"]] + PAUSE].groupby(["zeile", "suffix"])["zeit"].min().reset_index()
                first["tage"] = (first["zeit"] - part["jetzt"].to_numpy()[first["zeile"]]) / DAY
                g = first.groupby("zeile")["tage"]
                median, low, high = (g.quantile(q).reindex(range(len(part))).to_numpy() for q in (0.5, 0.1, 0.9))
                none = 1 - len(first) / len(ends)
                ends["tage"] = (ends["ende"] - part["jetzt"].to_numpy()[ends["zeile"]]) / DAY
                mean = ends.groupby("zeile")["tage"].mean().reindex(range(len(part))).to_numpy()
            ok = has & np.isfinite(median)
            error = np.abs(median - real)[ok]
            single.append(pd.DataFrame({"netz": name, "modell": label, "fall": part["fall"], "ist": real, "vorher": median, "unten": low, "oben": high, "rest": rest, "rest_vorher": mean}))
            rows.append({"netz": name, "modell": label, "faelle": int(ok.sum()), "ist_median": np.median(real[ok]), "fehler_mittel": error.mean(), "fehler_median": np.median(error),
                         "unter_4h": (error < 4 / 24).mean(), "unter_1_tag": (error < 1).mean(), "schief": (median - real)[ok].mean(), "in_spanne": ((real >= low) & (real <= high))[ok].mean(),
                         "spanne": np.median((high - low)[ok]), "zu": night, "kein_w": none, "kein_w_ist": (~has).mean(), "rest_ist": rest.mean(), "rest_psp": np.nanmean(mean),
                         "rest_fehler": np.nanmean(np.abs(mean - rest)), "rest_korr": pd.Series(mean).corr(pd.Series(rest), method="spearman") if path else np.nan})
            print(f"{name} {label}: {len(part)} Fälle, {time.time() - begun:.0f} s", flush=True)
    single = pd.concat(single, ignore_index=True)
    single.to_csv(out / "je_fall.csv", index=False)
    table = pd.DataFrame(rows)
    numeric = table.columns[3:]
    total = table.groupby("modell", sort=False).apply(lambda g: pd.Series({c: np.average(g[c], weights=g["faelle"]) for c in numeric} | {"faelle": g["faelle"].sum()}), include_groups=False).reset_index()
    table = pd.concat([table, total.assign(netz="alle (Mittel)")], ignore_index=True)
    table.to_csv(out / "vergleich.csv", index=False)
    # gepaart je Fall: Ausgangsnetz minus nachtrainiert
    single["fehler"], single["rest_fehler"] = (single["vorher"] - single["ist"]).abs(), (single["rest_vorher"] - single["rest"]).abs()
    pairs = single.pivot(index=["netz", "fall"], columns="modell", values=["fehler", "rest_fehler"])
    for what in ("fehler", "rest_fehler"):
        d = (pairs[what]["Ausgangsnetz"] - pairs[what]["nachtrainiert"]).dropna()
        by_case = d.groupby("fall").agg(["sum", "size"])
        se = np.sqrt(((by_case["sum"] - d.mean() * by_case["size"]) ** 2).sum()) / len(d)
        print(f"{what}: nachtrainiert besser um {d.mean():+.3f} ± {se:.3f} Tage ({len(d):,} Besuche)")
    real_begin = sessions[sessions["case"].astype(str).isin(unseen)]
    print(f"geschlossen sind {closed.mean():.2f} der Wochenstunden; tatsächliche Beginne darin: {closed[hour_of_week(real_begin['start'])].mean():.4f}")
    with pd.option_context("display.width", 240, "display.max_columns", 40):
        print(table.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
