"""Zustände an Wahlpunkten mit Merkmalen und echter Fortsetzung (2026-12-01, Nutzer: „prüfe lieber, warum das Bestimmen der
fallgenauen Länge so schlecht ist“).

Je Fall und Wahlpunkt der erste Besuch: Auslöser-Event, direkt gefolgt von einer Option (wie suffixguete_v3.zustaende). Je Zustand:
Merkmale aus dem Prefix bis einschließlich Options-Event und die echte Fortsetzung (Länge = Events nach dem Options-Event, Restzeit,
Zählung je Aktivität).

Merkmalsgruppen
  A (sieht auch der PSP): Punkt, Option, Prefixlänge, Zähler je Token, Zeit seit Fallbeginn, letzter Abstand, Wochentag, Stunde,
    letzte drei Token, Mitarbeiter des Auslösers, LoanGoal, ApplicationType, RequestedAmount.
  B (nur der Simulator sieht sie): Attribute des letzten O_Create Offer (OfferedAmount, NumberOfTerms, MonthlyCost,
    FirstWithdrawalAmount; Eingang des Simulator-LSTM), Kalendermonat.

Testzustände: genau die Auswahl von suffixguete_v3 (bank_seed*, je Punkt 400, rng 0), dazu alle übrigen Bank-Zustände.
Ausgabe: zustaende_train.pkl (4-facher v3-Log, Trainingslog von v3zsg), zustaende_test.pkl.
Aufruf in process-simulation-engine: .venv/bin/python -u <dieses Skript>
"""
import os
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
K = ROOT/"prescriptive/scripts/results_100k/kuenstliche_effekte_20261120"
TRAIN = ROOT/"prescriptive/scripts/results_100k/sim_basis_20261123/log_x4_basisvokabular.pkl"
CASE, ACT, LC, TIME, RES = "case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp", "org:resource"
DAY, HOUR = 86400.0, 3600.0
OFFER = ["OfferedAmount", "NumberOfTerms", "MonthlyCost", "FirstWithdrawalAmount"]
# Wahlpunkte (Modell v3zsg, Katalog d_oe_zustand_20261115), Reihenfolge wie PSPModel.points
PUNKTE = {
    "angebot_nachlegen": ("O_Created|complete", ["O_Sent (mail and online)|complete", "O_Create Offer|complete"]),
    "annehmen_bei_konzept": ("A_Concept|complete", ["W_Complete application|start", "A_Accepted|complete"]),
    "annehmen_nach_vervollstaendigung": ("W_Complete application|suspend", ["W_Complete application|resume", "A_Accepted|complete"]),
    "handle_leads": ("W_Handle leads|schedule", ["W_Handle leads|withdraw", "W_Handle leads|start"]),
}
N_AUSWAHL = 400


def tokens_aus(frame):
    return [f"{str(a).strip()}|{l}" for a, l in zip(frame[ACT], frame[LC].fillna("complete").astype(str))]


def aus_log(log, quelle, vokabular):
    """Zustände eines Logs (DataFrame) als Liste von dicts; vokabular: Token-Liste für die Zähler."""
    log = log.sort_values([CASE, TIME], kind="stable").reset_index(drop=True)
    toks_all = np.array(tokens_aus(log), dtype=object)
    sek_all = (pd.to_datetime(log[TIME]) - pd.Timestamp(0)).dt.total_seconds().to_numpy()
    index = {t: k for k, t in enumerate(vokabular)}
    grenzen = np.flatnonzero(np.r_[True, log[CASE].to_numpy()[1:] != log[CASE].to_numpy()[:-1], True])
    cases = log[CASE].to_numpy()
    res = log[RES].astype(str).to_numpy()
    statik = log[["case:LoanGoal", "case:ApplicationType", "case:RequestedAmount"]].to_numpy()
    angebot = log[OFFER].to_numpy(dtype=float)
    acts = log[ACT].astype(str).to_numpy()
    zeilen = []
    for a, b in zip(grenzen[:-1], grenzen[1:]):
        toks, sek = toks_all[a:b], sek_all[a:b]
        n = len(toks)
        for punkt, (ausloeser, optionen) in PUNKTE.items():
            treffer = np.flatnonzero((toks[:-1] == ausloeser) & np.isin(toks[1:], optionen))
            if not len(treffer):
                continue
            i = int(treffer[0])
            o = i + 1
            zaehler = np.zeros(len(vokabular), dtype=np.int16)
            for t in toks[:o + 1]:
                zaehler[index[t]] += 1
            rest = toks[o + 1:]
            angebote = np.flatnonzero(acts[a:a + o + 1] == "O_Create Offer")
            letztes = angebot[a + angebote[-1]] if len(angebote) else np.full(len(OFFER), np.nan)
            jetzt = pd.Timestamp(sek[o], unit="s")
            zeilen.append({
                "quelle": quelle, "case": str(cases[a]), "punkt": punkt, "option": toks[o], "pos": o,
                "prefixlaenge": o + 1, "seit_beginn_d": (sek[o] - sek[0]) / DAY,
                "letzter_abstand_h": (sek[i] - sek[i - 1]) / HOUR if i > 0 else 0.0,
                "wochentag": jetzt.dayofweek, "stunde": jetzt.hour + jetzt.minute / 60, "monat": jetzt.month,
                "tok1": toks[i], "tok2": toks[i - 1] if i >= 1 else "<BOS>", "tok3": toks[i - 2] if i >= 2 else "<BOS>",
                "mitarbeiter": res[a + i], "LoanGoal": str(statik[a, 0]), "ApplicationType": str(statik[a, 1]),
                "RequestedAmount": float(statik[a, 2]) if statik[a, 2] == statik[a, 2] else np.nan,
                **{f"angebot_{c}": float(v) for c, v in zip(OFFER, letztes)},
                "zaehler": zaehler, "laenge": len(rest), "restzeit_d": (sek[-1] - sek[o]) / DAY,
                "rest": list(rest), "prefix_toks": tuple(toks[:o + 1]),
            })
    return zeilen


def main():
    start = time.time()
    test_frames = []
    for ordner in sorted((K/"online_konformanz").glob("bank_seed*")):
        e = pd.read_pickle(ordner/"events.pkl")
        e[CASE] = ordner.name + "/" + e[CASE].astype(str)
        test_frames.append(e)
    test_log = pd.concat(test_frames, ignore_index=True)
    train_log = pd.read_pickle(TRAIN)
    vokabular = sorted(set(tokens_aus(train_log)) | set(tokens_aus(test_log)))
    print(f"Logs geladen: train {train_log[CASE].nunique():,} Fälle, test {test_log[CASE].nunique():,}; {len(vokabular)} Token; "
          f"{time.time() - start:.0f} s", flush=True)
    # Test: dieselbe Auswahl wie suffixguete_v3.zustaende (Reihenfolge: Ordner sortiert, Fälle nach Sortierung, je Punkt rng 0)
    alle = []
    for frame in test_frames:
        alle += aus_log(frame, "test", vokabular)
    rng = np.random.default_rng(0)
    for punkt in PUNKTE:
        idx = [k for k, z in enumerate(alle) if z["punkt"] == punkt]
        wahl = set(rng.choice(len(idx), min(N_AUSWAHL, len(idx)), replace=False).tolist()) if idx else set()
        for j, k in enumerate(idx):
            alle[k]["auswahl"] = j in wahl
    test = pd.DataFrame(alle)
    test["seed_ordner"], test["case"] = test["case"].str.split("/", n=1).str[0], test["case"].str.split("/", n=1).str[1]
    test.to_pickle(HERE/"zustaende_test.pkl")
    print(f"Test: {len(test):,} Zustände, Auswahl {int(test['auswahl'].sum())}; {time.time() - start:.0f} s", flush=True)
    train = pd.DataFrame(aus_log(train_log, "train", vokabular))
    train.to_pickle(HERE/"zustaende_train.pkl")
    pd.Series(vokabular).to_csv(HERE/"vokabular.csv", index=False, header=False)
    print(f"Train: {len(train):,} Zustände aus {train['case'].nunique():,} Fällen; {time.time() - start:.0f} s", flush=True)
    print(train.groupby(["punkt", "option"])["laenge"].describe().round(1).to_string())


if __name__ == "__main__":
    main()
