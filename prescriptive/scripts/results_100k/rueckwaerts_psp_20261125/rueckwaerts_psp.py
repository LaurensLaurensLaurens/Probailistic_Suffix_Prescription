"""PSP mit Rückwärtsinduktion für die Konformitätsaufgabe (2026-11-25, Nutzer: „dann mach das hier: PSP mit Rückwärtsinduktion“).

Gegenstück zu rueckwaerts_cf_20261124/rueckwaerts.py (Forest 71,6 → 76,4 %). Das PSP bewertet bisher kurzsichtig: seine Netze sind auf
Bank-Logs trainiert, an späteren Wahlpunkten entscheidet in den gelernten Fortsetzungen also die Bank. Hier lernen die Netze eines Punkts
auf Simulator-Logs, in denen die späteren Punkte schon nach der gelernten PSP-Politik entschieden werden.

Stufen in umgekehrter Reihenfolge der Wahlpunkte im Fall (wie der Forest):
  1 angebot_nachlegen  – nach nachlegen kommt kein Wahlpunkt mehr: die sw0-Netze (Bank-Log) gelten unverändert
  2 annehmen_nach_vervollstaendigung, 3 annehmen_bei_konzept, 4 handle_leads – je Stufe:
    huelle K      Hülle für die Log-Erzeugung: sw0-Hülle (option_learner_k3x4sw0_schlank_crn.pkl), an den Punkten früherer Stufen
                  die schon trainierten rw-Netze (models/psp_model_durchlaufzeit_k3x4rw_<kurz>.pkl), schlank, keyed_noise
    simulieren K  LAEUFE Simulatorläufe mit Effekten v3 (Katalog d_oe_zustand_20261115 wie online_konformanz.py), je Lauf WARM Bank-Fälle,
                  FENSTER Fälle mit Politik, COOL Bank-Fälle (Last wie online). Politik PSPStufenPolitik: Stufenpunkt zufällig
                  (gleichverteilt über die zulässigen Optionen, nur bei ≥ 2), spätere Punkte die PSP-Politik der Hülle
                  (KonformanzPolicy, ZIEHUNGEN Ziehungen, first_only nachlegen), frühere Punkte Bank. Gespeichert werden nur die
                  Fenster-Fälle (log_raw.pkl, Training der Stufen-Netze mit train_psp_real --log-pickle) und choices.csv.
    wahrheit K    Alignments der Fenster-Fälle (conformance_probe), je Teilgruppe der Effektregeln (online_konformanz.Orakel.gruppe)
                  mittlere Abweichungen je Option an den zufälligen Entscheidungen des Stufenpunkts = Wirkung mit PSP danach
                  (gruppen.csv / gruppen.md; zum Vergleich wahrheit_f.csv mit Bank danach und die Forest-Stufen).
  endhuelle       Hülle aller Stufen: nachlegen sw0, nach V. / konzept / leads rw → models/psp_model_durchlaufzeit_option_learner_k3x4rw.pkl
                  und _schlank_crn.pkl (Online-Arm konformanz_rw in online_konformanz.py).
Die Netze trainiert data/bpic17_psp_konformanz_rueckwaerts.sh (Hebel b: route_gradients, warm vom sw0-Netz derselben Option).

Näherung (Laufzeit): die Log-Erzeugung entscheidet an den späteren Punkten mit ZIEHUNGEN = 100 statt 300 Ziehungen (online ≈ 13 s je
Entscheidung mit 300); die spätere Politik in den Logs ist damit etwas verrauschter als online.
Aufruf im Ordner process-simulation-engine: .venv/bin/python -u <dieses Skript> huelle|simulieren|wahrheit K | endhuelle
Umgebung: RWP_LAEUFE (16), RWP_FENSTER (600), RWP_PROZESSE (16), RWP_ZIEHUNGEN (100), RWP_PROBE=1 → Ordner probe/, Modelle dort.
"""
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time
import warnings

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PROBE = bool(os.environ.get("RWP_PROBE"))
OUT = HERE/"probe" if PROBE else HERE
K = ROOT/"prescriptive/scripts/results_100k/kuenstliche_effekte_20261120"
SOURCE = ROOT/"prescriptive/policies/ev_policy_event_costs/results/d_oe_zustand_20261115"
MODELS = ROOT/"prescriptive/models"
EFFEKTE = "kuenstliche_effekte/effekte_v3.yaml"
SW0 = MODELS/"psp_model_durchlaufzeit_option_learner_k3x4sw0_schlank_crn.pkl"
LAEUFE = int(os.environ.get("RWP_LAEUFE", 16))
FENSTER = int(os.environ.get("RWP_FENSTER", 600))
PROZESSE = int(os.environ.get("RWP_PROZESSE", 16))
ZIEHUNGEN = int(os.environ.get("RWP_ZIEHUNGEN", 100))
WARM, COOL = 700, 700
FIRST_ONLY = ("angebot_nachlegen",)
NACHLEGEN = "angebot_nachlegen"
# Stufe: (Punkt, Kürzel, [(Options-Token, Netz-Kürzel)])
STUFEN = {2: ("annehmen_nach_vervollstaendigung", "nachv", [("A_Accepted|complete", "nachv_annehmen"),
                                                            ("W_Complete application|resume", "nachv_weiter")]),
          3: ("annehmen_bei_konzept", "konzept", [("A_Accepted|complete", "konzept_annehmen"),
                                                  ("W_Complete application|start", "konzept_bearbeiten")]),
          4: ("handle_leads", "leads", [("W_Handle leads|start", "leads_rueckruf"), ("W_Handle leads|withdraw", "leads_zurueck")])}
CASE, ACT, LC, TIME = "case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp"
if multiprocessing.current_process().name != "MainProcess":
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["PSP_CATALOG"] = str(SOURCE/"catalog.yaml")
warnings.filterwarnings("ignore")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/"prescriptive"))
sys.path.insert(0, str(K))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402


def note(text):
    line = f"{time.strftime('%Y-%m-%d %H:%M')} {text}"
    OUT.mkdir(exist_ok=True)
    with open(OUT/"fortschritt.log", "a") as f:
        f.write(line + "\n")
    print(line, flush=True)


def ordner(k):
    d = OUT/f"stufe{k}_{STUFEN[k][1]}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def netz_pfad(kurz):
    return (OUT if PROBE else MODELS)/f"psp_model_durchlaufzeit_k3x4rw_{kurz}.pkl"


def spaetere(k):
    """Wahlpunkte nach dem Stufenpunkt im Fall: nachlegen und die Punkte der früheren Stufen."""
    return [NACHLEGEN] + [STUFEN[j][0] for j in sorted(STUFEN) if j < k]


def hulle_bauen(ersetzen, ziel):
    """sw0-Hülle laden, die Netze in ersetzen {(Punkt, Token): Pfad} austauschen, schlank + keyed_noise speichern."""
    from prescriptive.estimators.psp_model import PSPModel
    hull = PSPModel.load(str(SW0))
    for key, pfad in ersetzen.items():
        if key not in hull.netze:
            raise KeyError(f"Hülle kennt {key} nicht")
        net = PSPModel.load(str(pfad))
        if isinstance(getattr(net.encoder_decoder, "event_log", None), pd.DataFrame):
            net.encoder_decoder.event_log = net.encoder_decoder.event_log.head(0).copy()  # nur im Training gebraucht
        net.params = {**(net.params or {}), "keyed_noise": True}
        hull.netze[key] = net
    hull.params = {**(hull.params or {}), "keyed_noise": True}
    hull.save(str(ziel))
    return hull


def trainierte(bis):
    """{(Punkt, Token): Pfad} der rw-Netze aller Stufen < bis (müssen existieren)."""
    out = {}
    for j in sorted(STUFEN):
        if j >= bis:
            continue
        punkt, _, netze = STUFEN[j]
        for token, kurz in netze:
            if not netz_pfad(kurz).exists():
                raise FileNotFoundError(f"Stufe {j}: {netz_pfad(kurz)} fehlt")
            out[(punkt, token)] = netz_pfad(kurz)
    return out


def cmd_huelle(k):
    ziel = ordner(k)/"huelle.pkl"
    ersetzen = trainierte(k)
    hull = hulle_bauen(ersetzen, ziel)
    note(f"Stufe {k}: Hülle {ziel.name} (rw-Netze an {sorted({p for p, _ in ersetzen}) or 'keinem Punkt'}, sonst sw0; "
         f"PSP entscheidet in der Log-Erzeugung an {spaetere(k)})")
    return hull


class PSPStufenPolitik:
    """Zufällig am Stufenpunkt (nur bei ≥ 2 Optionen; first_only-Punkte nur beim ersten Besuch), PSP an den späteren Punkten, sonst Bank."""

    def __init__(self, stufenpunkt, huelle, spaeter, seed, ziehungen):
        from prescriptive.policies.konformanz_policy import KonformanzPolicy
        self.stufenpunkt, self.spaeter = stufenpunkt, set(spaeter)
        self.psp = KonformanzPolicy(str(huelle), seed=seed, samples=ziehungen, first_only=FIRST_ONLY)
        self.rng = np.random.default_rng(seed)
        self.zufall, self.psp_gefragt = 0, 0

    def choose(self, point, case, options, time_, engine):
        from prescriptive.policies.ev_policy.rueckwaerts_forest import erster_besuch
        if point.name == self.stufenpunkt:
            if len(options) < 2 or (point.name in FIRST_ONLY and not erster_besuch(point, case.prefix)):
                return None
            self.zufall += 1
            return options[int(self.rng.integers(len(options)))]
        if point.name in self.spaeter:
            self.psp_gefragt += 1
            return self.psp.choose(point, case, options, time_, engine)
        return None


def simulator():
    import interventions
    interventions.CANDIDATES_FILE = str(SOURCE/"catalog.yaml")
    from prescriptive.helpers.datasets import load_dataset
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator
    raw, _, _ = load_dataset("bpic17")
    return Simulator("bpic17", preprocess("bpic17", raw, verbose=False))


def lauf(task):
    k, r, huelle, punkt, spaeter, ziehungen = task
    import torch
    torch.set_num_threads(1)
    import kuenstliche_effekte as ke
    ke.aktivieren(ke.laden(EFFEKTE))
    start = time.time()
    policy = PSPStufenPolitik(punkt, huelle, spaeter, seed=8000 + 100 * k + r, ziehungen=ziehungen)
    events, choices = simulator().run(WARM + FENSTER + COOL, policy=policy, window=(WARM, WARM + FENSTER), seed=9000 + 100 * k + r)
    nummer = events[CASE].astype(str).str.rsplit("_", n=1).str[-1].astype(int)
    events = events.loc[nummer.ge(WARM) & nummer.lt(WARM + FENSTER)].copy()
    events[CASE] = f"P{k}_{r}_" + events[CASE].astype(str)
    choices = choices.copy()
    cnum = choices["case"].astype(str).str.rsplit("_", n=1).str[-1].astype(int)
    choices = choices.loc[cnum.ge(WARM) & cnum.lt(WARM + FENSTER)].copy()
    choices["case"] = f"P{k}_{r}_" + choices["case"].astype(str)
    entscheidungen = pd.DataFrame(policy.psp.entscheidungen)
    info = {"lauf": r, "faelle": int(events[CASE].nunique()), "zufall": policy.zufall, "psp_gefragt": policy.psp_gefragt,
            "psp_entschieden": len(entscheidungen), "sekunden": round(time.time() - start)}
    print(f"Stufe {k} Lauf {r}: {info}", flush=True)
    return events, choices, entscheidungen, info


def cmd_simulieren(k):
    d = ordner(k)
    if (d/"log_raw.pkl").exists():
        note(f"Stufe {k}: Log gibt es schon, übersprungen")
        return
    punkt = STUFEN[k][0]
    huelle = d/"huelle.pkl"
    if not huelle.exists():
        raise FileNotFoundError(huelle)
    t0 = time.time()
    note(f"Stufe {k} ({punkt}): Log beginnt, {LAEUFE} × {FENSTER} Fenster-Fälle (+{WARM} / {COOL} Bank), {ZIEHUNGEN} Ziehungen, "
         f"{PROZESSE} Prozesse")
    tasks = [(k, r, str(huelle), punkt, spaetere(k), ZIEHUNGEN) for r in range(LAEUFE)]
    with ProcessPoolExecutor(PROZESSE, mp_context=multiprocessing.get_context("spawn")) as pool:
        teile = list(pool.map(lauf, tasks))
    raw = pd.concat([t[0] for t in teile], ignore_index=True)
    pd.concat([t[1] for t in teile], ignore_index=True).to_csv(d/"choices.csv", index=False)
    pd.concat([t[2].assign(lauf=t[3]["lauf"]) for t in teile if len(t[2])], ignore_index=True).to_csv(d/"psp_entscheidungen.csv", index=False)
    infos = [t[3] for t in teile]
    (d/"laeufe.json").write_text(json.dumps(infos, indent=1))
    raw.to_pickle(d/"log_raw.pkl")
    gesamt = {key: sum(i[key] for i in infos) for key in ("faelle", "zufall", "psp_gefragt", "psp_entschieden")}
    note(f"Stufe {k}: Log fertig ({time.time() - t0:.0f} s): {gesamt}; Sekunden je Lauf {min(i['sekunden'] for i in infos)}–"
         f"{max(i['sekunden'] for i in infos)}")


def align_teil(teil):
    import conformance_probe as cp
    return [(c, int(cost // 10000)) for c, _, cost, _ in cp.align(teil)]


def cmd_wahrheit(k):
    import conformance_probe as cp
    from interventions import option_at, choice_points
    import interventions
    interventions.CANDIDATES_FILE = str(SOURCE/"catalog.yaml")
    d = ordner(k)
    punkt = STUFEN[k][0]
    raw = pd.read_pickle(d/"log_raw.pkl")
    if (d/"abweichungen.csv").exists():
        abw = pd.read_csv(d/"abweichungen.csv", index_col=0).iloc[:, 0]
    else:
        proj = cp.projektion(raw)
        faelle = proj[CASE].drop_duplicates().tolist()
        teile = [proj[proj[CASE].isin(set(faelle[i::PROZESSE * 4]))] for i in range(PROZESSE * 4)]
        with ProcessPoolExecutor(PROZESSE, mp_context=multiprocessing.get_context("spawn")) as pool:
            abw = pd.Series(dict(x for part in pool.map(align_teil, teile) for x in part), name="abweichungen")
        abw.to_csv(d/"abweichungen.csv")
    argv, env = sys.argv, {key: os.environ.get(key) for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}
    sys.argv = sys.argv[:1]  # online_konformanz liest beim Import seine Kommandozeile und setzt Thread-Variablen
    import online_konformanz as ok
    sys.argv = argv
    for key, v in env.items():
        os.environ.pop(key, None) if v is None else os.environ.__setitem__(key, v)
    orakel = ok.Orakel()
    p = next(q for q in choice_points("bpic17") if q.name == punkt)
    ch = pd.read_csv(d/"choices.csv")
    ch = ch[(ch.point == punkt) & (ch.options >= 2)]
    zeilen = []
    for case, t in raw.sort_values([CASE, TIME], kind="stable").groupby(CASE, sort=False):
        if str(case) not in set(ch.case.astype(str)):
            continue
        toks = list(zip(t[ACT].astype(str), t[LC].astype(str)))
        erste, start = t.iloc[0], t[TIME].iloc[0]
        for i, (a, l) in enumerate(toks[:-1]):
            if (a, l) == (p.activity, p.lifecycle):
                option = option_at(toks[i + 1][0], toks[i + 1][1], p.options)
                if option is None:
                    continue
                dauer = (t[TIME].iloc[i] - start).total_seconds() / 86400
                gruppe = orakel.gruppe({"case:RequestedAmount": erste["case:RequestedAmount"], "case:LoanGoal": erste["case:LoanGoal"],
                                        "case:ApplicationType": erste["case:ApplicationType"], "dauer_tage": dauer}, punkt)
                zeilen.append({"case": str(case), "option": option, "gruppe": gruppe, "abw": float(abw.get(str(case), np.nan))})
                break  # erste Entscheidung je Fall (nachlegen kommt hier nicht vor)
    df = pd.DataFrame(zeilen)
    ref, akt = p.options[0], p.options[1]
    tab = []
    for g, t in df.groupby("gruppe"):
        a, r_ = t[t.option == akt].abw, t[t.option == ref].abw
        se = np.sqrt(a.var(ddof=1) / max(len(a), 1) + r_.var(ddof=1) / max(len(r_), 1))
        tab.append({"Punkt": punkt, "Gruppe": g, "Fälle": len(t), "Anteil Aktion": round((t.option == akt).mean(), 3),
                    f"Abw. {akt} − {ref} (PSP danach)": a.mean() - r_.mean(), "SE": se})
    tab = pd.DataFrame(tab)
    tab.to_csv(d/"gruppen.csv", index=False)
    text = (f"# Stufe {k} ({punkt}): Wirkung der Option mit PSP an den späteren Punkten ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
            f"{df.case.nunique():,} Fälle mit zufälliger Wahl; Abweichungen je Fall {abw.mean():.3f}, konform {100 * (abw == 0).mean():.1f} %.\n\n"
            f"```\n{tab.round(3).to_string(index=False)}\n```\n")
    (d/"gruppen.md").write_text(text)
    note(f"Stufe {k}: Wahrheit mit PSP danach → {d.name}/gruppen.md; " + "; ".join(
        f"{r['Gruppe']}: {r[f'Abw. {akt} − {ref} (PSP danach)']:+.3f} ± {r['SE']:.3f}" for _, r in tab.iterrows()))


def cmd_endhuelle():
    ziel = (OUT if PROBE else MODELS)/"psp_model_durchlaufzeit_option_learner_k3x4rw_schlank_crn.pkl"
    ersetzen = trainierte(max(STUFEN) + 1)
    hulle_bauen(ersetzen, ziel)
    note(f"Endhülle {ziel.name}: nachlegen sw0, rw-Netze an {sorted({p for p, _ in ersetzen})}")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    befehl = sys.argv[1]
    if befehl == "endhuelle":
        return cmd_endhuelle()
    k = int(sys.argv[2])
    if k not in STUFEN:
        raise SystemExit(f"Stufe {k} unbekannt (2–4)")
    {"huelle": cmd_huelle, "simulieren": cmd_simulieren, "wahrheit": cmd_wahrheit}[befehl](k)


if __name__ == "__main__":
    main()
