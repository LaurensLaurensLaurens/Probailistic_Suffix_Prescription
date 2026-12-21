"""v3zsg: je Zustand zwei unabhängige Sätze von je D Ziehungen (verschiedene Saaten), je Ziehung Länge, Restzeit und Zählung je
Aktivität (2026-12-01). Zweck: wie viel der Streuung der gezogenen Fallmittel ist Ziehungsrauschen (Split-Half-Reliabilität), und wie
hoch wäre r(Fallmittel, echte Länge) ohne Ziehungsrauschen. Zustände = Auswahl von suffixguete_v3 (1600, Option der Bank).
Aufruf in process-simulation-engine: .venv/bin/python -u <dieses Skript> [Modellpfad] [D] [Prozesse]
"""
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
# Argumente über die Umgebung an die gestarteten Prozesse (spawn führt dieses Modul mit dem überschriebenen sys.argv erneut aus)
ARGS = json.loads(os.environ.setdefault("LAENGE_SPLIT_ARGS", json.dumps(sys.argv[1:])))
MODELL = Path(ARGS[0]) if len(ARGS) > 0 else ROOT/"prescriptive/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsg_crn.pkl"
D = int(ARGS[1]) if len(ARGS) > 1 else 50
PROZESSE = int(ARGS[2]) if len(ARGS) > 2 else 12
sys.argv = [sys.argv[0], "400", str(D), str(PROZESSE)]  # suffixguete_v3 liest N, D, Prozesse beim Import
sys.path.insert(0, str(HERE.parent/"suffixguete_v3_20261130"))
import suffixguete_v3 as sg  # noqa: E402  (setzt PSP_CATALOG, CUDA aus, Pfade)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

AKT = ["W_Validate application", "W_Call incomplete files", "A_Incomplete", "W_Call after offers", "O_Create Offer",
       "A_Cancelled", "A_Pending", "A_Denied"]


def arbeit(aufgabe):
    nummer, liste = aufgabe
    import torch
    torch.set_num_threads(1)
    import interventions
    interventions.CANDIDATES_FILE = str(sg.SOURCE/"catalog.yaml")
    from prescriptive.estimators.psp_model import PSPModel
    m = PSPModel.load(str(MODELL))
    m.set_threads(1)
    zeilen = []
    for j, z in enumerate(liste):
        p = m.points[z["punkt"]]
        satz = {}
        for h in (0, 1):
            torch.manual_seed(500000 * (h + 1) + 1000 * nummer + j)
            gezogen, _ = m.option_suffixes(p, z["prefix"], [z["option"]], z["jetzt"], D)
            laengen, zeiten, zaehl = [], [], []
            for s in gezogen[0]:
                s = [(str(x[0]), float(x[1]), float(x[2])) for x in s]
                if s and s[0][0] == z["option_token"]:
                    s = s[1:]
                laengen.append(len(s))
                zeiten.append(sum(x[2] for x in s) / sg.DAY)
                zaehl.append([sum(x[0].rpartition("|")[0] == a for x in s) for a in AKT])
            satz[h] = (laengen, zeiten, zaehl)
        echt_zaehl = [sum(t.rpartition("|")[0] == a for t in z["rest"]) for a in AKT]
        zeilen.append({"punkt": z["punkt"], "seed_ordner": z["seed_ordner"], "case": z["case"], "option": z["option_token"],
                       "laenge": len(z["rest"]), "restzeit_d": z["restzeit"] / sg.DAY, "echt_zaehl": echt_zaehl,
                       "laengen_a": satz[0][0], "laengen_b": satz[1][0], "zeiten_a": satz[0][1], "zeiten_b": satz[1][1],
                       "zaehl_a": satz[0][2], "zaehl_b": satz[1][2]})
    return zeilen


def main():
    start = time.time()
    zust, _ = sg.zustaende()
    print(f"{len(zust)} Zustände, {time.time() - start:.0f} s", flush=True)
    teile = PROZESSE * 3
    aufgaben = [(w, zust[w::teile]) for w in range(teile)]
    with ProcessPoolExecutor(PROZESSE, mp_context=multiprocessing.get_context("spawn")) as pool:
        zeilen = [z for teil in pool.map(arbeit, aufgaben) for z in teil]
    out = pd.DataFrame(zeilen)
    out.to_pickle(HERE/f"ziehungen_split_{MODELL.stem}.pkl")
    print(f"fertig: {len(out)} Zustände, {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
