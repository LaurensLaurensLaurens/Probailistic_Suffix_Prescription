"""AIPW-Richtung von olsvcf (2026-12-01): dieselben 200 Testentscheidungen je Wahlpunkt wie psp_rauschen.py (gleiche Auswahl, rng 0),
PSP-Werte aus der olsv-Messung (option_learner_20261122/rauschen_ol_sv_crn/entscheidungen.csv, 100 Ziehungen je Option, keyed_noise).
Wahl wie psp_cf_policy.py: nicht unterscheidbar, wenn |Diff| < 1,96 · SE gepaart, dann entscheidet der Causal Forest
(models/cate_model_cf_durchlaufzeit_real_alle.pkl, Option mit dem größten Wert, Referenz 0), sonst das PSP (Diff > 0: Aktion).
Online zieht olsvcf 300 Suffixe je Option; hier 100 wie bei allen Modellen im Bild, daher entscheidet der Forest hier öfter.
Schreibt rauschen_olsvcf/rauschen.csv (Form wie psp_rauschen.summarize; „Vorzeichen wie AIPW (alle)“ und „Anteil Aktion nach Mittel“
nach der endgültigen Wahl, Effekt und Rauschen = PSP) und entscheidungen.csv.
Aufruf (im Ordner process-simulation-engine, PSP_CATALOG wie bei psp_rauschen): .venv/bin/python -u <dieses Skript>
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
P = ROOT/"prescriptive"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(P))
sys.path.insert(0, str(P/"scripts"))
QUELLE = P/"scripts/results_100k/option_learner_20261122/rauschen_ol_sv_crn"
MODELL = P/"models/psp_model_durchlaufzeit_option_learner_sv_crn.pkl"
FOREST = P/"models/cate_model_cf_durchlaufzeit_real_alle.pkl"
Z = 1.96


def main():
    from helpers.datasets import CASE, TIMESTAMP, add_paths
    add_paths()
    from helpers.datasets import load_dataset
    from preprocessing import preprocess
    from prescriptive.estimators.cate_model import CATEModel
    from prescriptive.estimators.psp_model import PSPModel
    from psp_diagnose import AIPW, ORDER
    from psp_rauschen import summarize

    psp = pd.read_csv(QUELLE/"entscheidungen.csv")
    raw, _, _ = load_dataset("bpic17")
    log = preprocess("bpic17", raw)
    del raw
    model = PSPModel.load(str(MODELL))
    forest = CATEModel.load(str(FOREST))
    forest.set_threads(4)
    test = log[log[CASE].astype(str).isin(set(map(str, model.test_cases)))].sort_values([CASE, TIMESTAMP], kind="stable")
    samples = model.samples(test)
    rng = np.random.default_rng(0)  # Auswahl wie psp_rauschen.main (200 Entscheidungen, halb Aktion, halb Referenz)
    rows = []
    for name in ORDER:
        if name not in model.points:
            continue
        seen, decisions = set(), []
        for case_id, (part, cut, now), option in samples.get(name, []):
            if case_id not in seen:
                seen.add(case_id)
                decisions.append((case_id, part.iloc[:cut].to_dict("records"), now, option))
        action = [d for d in decisions if d[3] == ORDER[name][0]]
        reference = [d for d in decisions if d[3] != ORDER[name][0]]
        pick = [action[i] for i in rng.choice(len(action), min(100, len(action)), replace=False)] + \
               [reference[i] for i in rng.choice(len(reference), min(100, len(reference)), replace=False)]
        point, options = model.points[name], list(ORDER[name])
        for case_id, events, now, _ in pick:
            werte = forest.values(point, events, options, now)
            rows.append({"Wahlpunkt": name, "Fall": case_id, "Forest Aktion": bool(np.argmax(werte) == 0), "Forest tau": float(werte[0] - werte[1])})
    forest_table = pd.DataFrame(rows)
    assert len(forest_table) == len(psp) and (forest_table["Fall"].astype(str).values == psp["Fall"].astype(str).values).all(), \
        "Entscheidungen stimmen nicht mit der olsv-Messung überein"
    table = psp.copy()
    table["Forest Aktion"], table["Forest tau"] = forest_table["Forest Aktion"].values, forest_table["Forest tau"].values
    table["unsicher"] = table["Diff"].abs() < Z * table["SE gepaart"]
    table["Aktion gewählt"] = np.where(table["unsicher"], table["Forest Aktion"], table["Diff"] > 0)
    summary = summarize(table)
    for name, t in table.groupby("Wahlpunkt", sort=False):
        aipw_aktion = AIPW[name] > 0  # AIPW-Richtung = Aktion, wenn der AIPW-Effekt positiv ist
        summary.at["Vorzeichen wie AIPW (alle)", name] = float((t["Aktion gewählt"] == aipw_aktion).mean())
        summary.at["Anteil Aktion nach Mittel", name] = float(t["Aktion gewählt"].mean())
        summary.at["Anteil Forest entschieden", name] = float(t["unsicher"].mean())
        summary.at["Forest: Vorzeichen wie AIPW (wo er entscheidet)", name] = \
            float((t.loc[t["unsicher"], "Forest Aktion"] == aipw_aktion).mean()) if t["unsicher"].any() else np.nan
        summary.at["PSP allein: Vorzeichen wie AIPW (alle)", name] = float(((t["Diff"] > 0) == aipw_aktion).mean())
    target = OUT/"rauschen_olsvcf"
    os.makedirs(target, exist_ok=True)
    table.to_csv(target/"entscheidungen.csv", index=False)
    summary.to_csv(target/"rauschen.csv")
    with pd.option_context("display.width", 250, "display.max_columns", 20):
        print(summary.round(3).to_string())


if __name__ == "__main__":
    main()
