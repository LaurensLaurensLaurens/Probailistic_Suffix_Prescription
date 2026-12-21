"""Probe: wie hängen die gezogenen Effekte vom Betrag ab? (2026-11-29, Nutzer: „ja, lass die Probe laufen“; Fragen aus der Analyse der
Wahlen von konformanz_v3zdms: Konzept ab 11k kaum „andere Option“, Leads ohne Effekt 75 % „andere Option“).

Zustände: erste Besuche von annehmen_bei_konzept und handle_leads in den Bank-Läufen des Simulators v3
(kuenstliche_effekte_20261120/online_konformanz/bank_seed*, nicht im Training), je Betragsklasse bis zu N Zustände; je Zustand und Option
D gezogene Suffixe (option_suffixes wie online, keyed_noise der Modelldatei). Je Suffix (ganzer Fall = Prefix + Option + Suffix):
  - Abweichungen gegen BPIC17_ToBe_angepasst (wie KonformanzPolicy.bewerten)
  - konzept: W_Validate application fehlt nach dem Wahlpunkt; A_Complete ≥ 2-mal
Wahrheit (eingebaute Effekte v3): konzept annehmen & ≥ 11k → 40 % W_Validate fehlt; vervollständigen & < 11k → 30 % A_Complete doppelt;
leads: keine Conformance-Effekte (nur Zeit, < 11k). Dazu die Raten im Trainings-Log (log_effekte_v3, Fortsetzung mit der Option der Bank).
Modelle: v3zdms (ein Netz, zwei Decoder) und sw0sv (Option-Netze) zum Vergleich.
Ausgabe sonde_v3.md / sonde_v3.csv hier. Aufruf im Ordner process-simulation-engine:
  .venv/bin/python -u <dieses Skript> [Zustände je Klasse] [Ziehungen] [Prozesse]
"""
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import os
from pathlib import Path
import sys
import time
import warnings

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
K = ROOT/"prescriptive/scripts/results_100k/kuenstliche_effekte_20261120"
SOURCE = ROOT/"prescriptive/policies/ev_policy_event_costs/results/d_oe_zustand_20261115"
MODELLE = {"v3zdms": ROOT/"prescriptive/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms_crn.pkl",
           "sw0sv": ROOT/"prescriptive/models/psp_model_durchlaufzeit_option_learner_k3x4sw0sv_schlank_crn.pkl"}
if os.environ.get("SONDE_MODELLE"):  # Name=Pfad,Name=Pfad
    MODELLE = {kv.split("=", 1)[0]: Path(kv.split("=", 1)[1]) for kv in os.environ["SONDE_MODELLE"].split(",")}
NAME = os.environ.get("SONDE_NAME", "sonde_v3")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
D = int(sys.argv[2]) if len(sys.argv) > 2 else 30
PROZESSE = int(sys.argv[3]) if len(sys.argv) > 3 else 6
os.environ["PSP_CATALOG"] = str(SOURCE/"catalog.yaml")
os.environ["CUDA_VISIBLE_DEVICES"] = ""
for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[key] = "1"
warnings.filterwarnings("ignore")
sys.path.insert(0, str(ROOT))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

CASE, ACT, LC, TIME = "case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp"
PUNKTE = ("annehmen_bei_konzept", "handle_leads")
REGEL = {"annehmen_bei_konzept": "A_Accepted", "handle_leads": "W_Handle leads|withdraw"}
KLASSEN = [0, 5000, 8000, 11000, 15000, 25000, np.inf]
NAMEN = ["< 5k", "5–8k", "8–11k", "11–15k", "15–25k", "≥ 25k"]


def klasse(betrag):
    return NAMEN[int(np.searchsorted(KLASSEN, float(betrag), side="right")) - 1]


def merkmale(toks):
    """toks ab dem Wahlpunkt (Option + Rest)."""
    acts = [t.split("|")[0] for t in toks]
    return {"a_complete_doppelt": float(acts.count("A_Complete") >= 2), "validate_fehlt": float("W_Validate application" not in acts)}


def zustaende():
    from interventions import option_token
    import interventions
    interventions.CANDIDATES_FILE = str(SOURCE/"catalog.yaml")
    from prescriptive.estimators.psp_model import PSPModel
    punkte = PSPModel.load(str(next(iter(MODELLE.values())))).points
    out = []
    zaehler = {}
    for ordner in sorted((K/"online_konformanz").glob("bank_seed*")):
        e = pd.read_pickle(ordner/"events.pkl").sort_values([CASE, TIME], kind="stable")
        for case, t in e.groupby(CASE, sort=False):
            t = t.reset_index(drop=True)
            toks = [f"{a}|{l}" for a, l in zip(t[ACT], t[LC])]
            for name in PUNKTE:
                p = punkte[name]
                ausloeser = f"{p.activity}|{p.lifecycle}"
                if ausloeser not in toks[:-1]:
                    continue
                i = toks.index(ausloeser)
                kl = klasse(t["case:RequestedAmount"].iloc[0])
                if zaehler.get((name, kl), 0) >= N:
                    continue
                zaehler[(name, kl)] = zaehler.get((name, kl), 0) + 1
                out.append({"punkt": name, "klasse": kl, "case": str(case), "prefix": t.iloc[:i + 1].to_dict("records"),
                            "jetzt": pd.Timestamp(t.loc[i, TIME]).timestamp()})
    return out


def arbeit(aufgabe):
    nummer, liste = aufgabe
    import torch
    torch.set_num_threads(1)
    from interventions import option_token
    from prescriptive.estimators.psp_model import PSPModel
    from prescriptive.policies.konformanz_policy import abweichungen, mit_option, projektion_events, projektion_tokens, MODELL
    modelle = {n: PSPModel.load(str(p)) for n, p in MODELLE.items()}
    zeilen = []
    for j, z in enumerate(liste):
        for n, m in modelle.items():
            m.set_threads(1)
            p = m.points[z["punkt"]]
            torch.manual_seed(5000 + 1000 * nummer + j)
            drawn, _ = m.option_suffixes(p, z["prefix"], list(p.options), z["jetzt"], D)
            vorne = projektion_events(z["prefix"])
            for option, suffixes in zip(p.options, drawn):
                tok = option_token(option)
                werte = []
                for s in suffixes:
                    labels = mit_option(tok, [str(x[0]) for x in s])
                    werte.append({"abweichungen": abweichungen(vorne + projektion_tokens(labels), MODELL), **merkmale(labels)})
                w = pd.DataFrame(werte).mean().to_dict()
                zeilen.append({"modell": n, "punkt": z["punkt"], "klasse": z["klasse"], "case": z["case"], "option": option,
                               "regel": option == REGEL[z["punkt"]], **w})
    return pd.DataFrame(zeilen)


def log_raten():
    raw = pd.read_pickle(K/"log_effekte_v3/log_raw.pkl").sort_values([CASE, TIME], kind="stable")
    raw["tok"] = raw[ACT].astype(str) + "|" + raw[LC].fillna("complete").astype(str)
    z = []
    for _, t in raw.groupby(CASE, sort=False):
        toks = t.tok.tolist()
        if "A_Concept|complete" not in toks[:-1]:
            continue
        i = toks.index("A_Concept|complete")
        nxt = toks[i + 1]
        option = "A_Accepted" if nxt.startswith("A_Accepted") else ("W_Complete application|start" if nxt == "W_Complete application|start" else None)
        if option is None:
            continue
        z.append({"klasse": klasse(t["case:RequestedAmount"].iloc[0]), "option": option, **merkmale(toks[i + 1:])})
    return pd.DataFrame(z)


def main():
    start = time.time()
    zust = zustaende()
    print(f"{len(zust)} Zustände ({pd.DataFrame(zust).groupby(['punkt', 'klasse']).size().to_dict()}), {time.time() - start:.0f} s", flush=True)
    rng = np.random.default_rng(3)
    order = rng.permutation(len(zust))
    aufgaben = [(w, [zust[i] for i in order[w::PROZESSE]]) for w in range(PROZESSE)]
    with ProcessPoolExecutor(PROZESSE, mp_context=multiprocessing.get_context("spawn")) as pool:
        d = pd.concat(list(pool.map(arbeit, aufgaben)), ignore_index=True)
    d.to_csv(HERE/f"{NAME}.csv", index=False)
    ordnung = {k: i for i, k in enumerate(NAMEN)}
    zeilen = []
    for (n, punkt, kl), g in d.groupby(["modell", "punkt", "klasse"]):
        w = g.pivot_table(index="case", columns="regel", values=["abweichungen", "validate_fehlt", "a_complete_doppelt"])
        zeilen.append({"modell": n, "punkt": punkt, "klasse": kl, "zustaende": len(w),
                       "abw_regel": w["abweichungen"][True].mean(), "abw_andere": w["abweichungen"][False].mean(),
                       "abw_andere_minus_regel": (w["abweichungen"][False] - w["abweichungen"][True]).mean(),
                       "anteil_andere_besser": ((w["abweichungen"][False] - w["abweichungen"][True]) < 0).mean(),
                       "validate_fehlt_regel": w["validate_fehlt"][True].mean(), "a_complete_doppelt_andere": w["a_complete_doppelt"][False].mean()})
    t = pd.DataFrame(zeilen)
    t["k"] = t.klasse.map(ordnung)
    t = t.sort_values(["punkt", "modell", "k"]).drop(columns="k")
    lr = log_raten().groupby(["option", "klasse"]).agg(n=("validate_fehlt", "size"), validate_fehlt=("validate_fehlt", "mean"),
                                                       a_complete_doppelt=("a_complete_doppelt", "mean")).reset_index()
    lr["k"] = lr.klasse.map(ordnung)
    lr = lr.sort_values(["option", "k"]).drop(columns="k")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        text = (f"# Probe v3: gezogene Effekte je Betragsklasse ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
                f"Erste Besuche konzept / leads aus den Bank-Läufen v3, bis {N} Zustände je Klasse, {D} Ziehungen je Option. Wahrheit v3: konzept "
                f"annehmen & ≥ 11k → 40 % W_Validate fehlt (Konformität: andere Option besser); vervollständigen & < 11k → 30 % A_Complete doppelt "
                f"(Regel besser); leads: keine Conformance-Effekte.\n\n## Gezogen (je Zustand gemittelt; abw = Abweichungen je Fall)\n```\n"
                f"{t.round(3).to_string(index=False)}\n```\n\n## Trainings-Log log_effekte_v3 (Option der Bank)\n```\n{lr.round(3).to_string(index=False)}\n```\n\n"
                f"Laufzeit {time.time() - start:.0f} s\n")
    (HERE/f"{NAME}.md").write_text(text)
    print(text, flush=True)


if __name__ == "__main__":
    main()
