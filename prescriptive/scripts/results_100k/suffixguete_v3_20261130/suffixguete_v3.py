"""Suffixgüte und Gültigkeit der gezogenen Suffixe im Simulator v3 (2026-11-30, Nutzer: „ja, miss DLS und Verstöße in v3“).

Zweck: die Netze aus v3 bei gleicher Suffixgüte vergleichen (bisher gab es in v3 nur Teacher-Forcing-Proben je Effekt).

Zustände: erste Entscheidung je Wahlpunkt und Fall in den Bank-Läufen v3 (kuenstliche_effekte_20261120/online_konformanz/bank_seed*,
nicht im Training): erstes Auslöser-Event, auf das direkt eine Option folgt (= Option der Bank). Je Punkt bis zu N Zustände (zufällig).
Je Zustand und Modell D gezogene Suffixe MIT DER OPTION DER BANK (option_suffixes wie online, keyed_noise der Modelldatei), verglichen mit
der echten Fortsetzung des Simulators ab der Option. Anders als psp_suffixguete.py (BPIC17: zufällige Prefixlängen der Testfälle) nur an
Wahlpunkten – die Option-Netze (sw0, sw0sv) ziehen nur dort. Absolute Werte sind daher nicht mit den BPIC17-Zahlen vergleichbar.

Maße (wie psp_suffixguete.py), Suffix = Events nach dem Options-Event:
  Schritt k: häufigstes gezogenes Token an Position k gleich dem echten (nur Zustände mit echtem Event dort); DLS je Ziehung gemittelt;
  Suffixlänge-MAE; Abstand Schritt 1 MAE (h); Restzeit ab dem Options-Event (Summe der gezogenen Abstände bei time_from „gaps“, sonst
  letzte gezogene Zeit): MAE, Fehler (gezogen − echt), CRPS, Abdeckung des 80-%-Intervalls.
Gültigkeit (wie psp_register/uebergaenge_pruefen.py), geprüft auf [Option] + Suffix: Übergänge zwischen Events und Lifecycle-Folgen
innerhalb einer Aktivität aus 80 % der Fälle des 4-fachen v3-Logs (log_effekte_v3_x4, enthält die Effekt-Übergänge), Regel der
Optionsprüfung (WorkState). Fehlalarm-Rate: die übrigen 20 % des Logs und die echten Fortsetzungen der Bank-Läufe.

Aufruf im Ordner process-simulation-engine:
  .venv/bin/python -u <dieses Skript> [Zustände je Punkt] [Ziehungen] [Prozesse]      (SUFFIX_V3_KLEIN=1: Rauchtest in rauchtest/)
"""
from collections import Counter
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
M = ROOT/"prescriptive/models"
MODELLE = {
    "simv3 (Basis ZZ-TF1)": M/"psp_model_durchlaufzeit_simv3_s60_zaehler_zeit_tf1.pkl",
    "v3zdms": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms_crn.pkl",
    "v3zsw0": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsw0_crn.pkl",
    "v3zsi": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsi_crn.pkl",
    "v3zsi2": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsi2_crn.pkl",
    "sw0 (Option-Netze)": M/"psp_model_durchlaufzeit_option_learner_k3x4sw0_schlank_crn.pkl",
    "sw0sv (Option-Netze)": M/"psp_model_durchlaufzeit_option_learner_k3x4sw0sv_schlank_crn.pkl",
}
KLEIN = os.environ.get("SUFFIX_V3_KLEIN") == "1"
N = int(sys.argv[1]) if len(sys.argv) > 1 else (8 if KLEIN else 250)
D = int(sys.argv[2]) if len(sys.argv) > 2 else (10 if KLEIN else 50)
PROZESSE = int(sys.argv[3]) if len(sys.argv) > 3 else (4 if KLEIN else 14)
OUT = HERE/("rauchtest" if KLEIN else ".")
if KLEIN:
    MODELLE = {k: v for k, v in MODELLE.items() if k in ("v3zdms", "sw0sv (Option-Netze)")}
if os.environ.get("SUFFIX_V3_MODELLE"):  # 2026-11-30: weitere Modelle (Name=Pfad,Name=Pfad), Ausgabe im Unterordner SUFFIX_V3_OUT
    MODELLE = {kv.split("=", 1)[0]: Path(kv.split("=", 1)[1]) for kv in os.environ["SUFFIX_V3_MODELLE"].split(",")}
    OUT = HERE/os.environ.get("SUFFIX_V3_OUT", "zusatz")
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
DAY, HOUR = 86400.0, 3600.0
SCHRITTE = (1, 2, 3, 5, 10, 20)
ENDE = "Ende"
PUNKT_KURZ = {"annehmen_bei_konzept": "konzept", "annehmen_nach_vervollstaendigung": "nach V.", "angebot_nachlegen": "nachlegen",
              "handle_leads": "leads"}


def tokens_aus(frame):
    return [f"{str(a).strip()}|{l}" for a, l in zip(frame[ACT], frame[LC].fillna("complete").astype(str))]


# ---------------------------------------------------------------- Zustände
def zustaende():
    from interventions import option_token
    import interventions
    interventions.CANDIDATES_FILE = str(SOURCE/"catalog.yaml")
    from prescriptive.estimators.psp_model import PSPModel
    punkte = PSPModel.load(str(MODELLE.get("v3zdms", next(iter(MODELLE.values()))))).points
    alle = []
    for ordner in sorted((K/"online_konformanz").glob("bank_seed*")):
        e = pd.read_pickle(ordner/"events.pkl").sort_values([CASE, TIME], kind="stable")
        for case, t in e.groupby(CASE, sort=False):
            t = t.reset_index(drop=True)
            toks = tokens_aus(t)
            sek = [pd.Timestamp(x).timestamp() for x in t[TIME]]
            for name, p in punkte.items():
                ausloeser = f"{p.activity}|{p.lifecycle}"
                optionen = {option_token(o): o for o in p.options}
                i = next((k for k in range(len(toks) - 1) if toks[k] == ausloeser and toks[k + 1] in optionen), None)
                if i is None:
                    continue
                o = i + 1
                alle.append({"punkt": name, "seed_ordner": ordner.name, "case": str(case), "option": optionen[toks[o]],
                             "option_token": toks[o], "prefix": t.iloc[:o].to_dict("records"), "jetzt": sek[o],
                             "rest": toks[o + 1:], "abstand1": sek[o + 1] - sek[o] if o + 1 < len(sek) else None,
                             "restzeit": sek[-1] - sek[o]})
    rng = np.random.default_rng(0)
    out = []
    for name in punkte:
        teil = [z for z in alle if z["punkt"] == name]
        wahl = rng.choice(len(teil), min(N, len(teil)), replace=False) if teil else []
        out += [teil[j] for j in sorted(wahl)]
    return out, {name: sum(z["punkt"] == name for z in alle) for name in punkte}


# ---------------------------------------------------------------- Maße
def event_mass(wahr, gezogen):
    from prescriptive.estimators.kpis import dls
    out = {}
    for k in SCHRITTE:
        at = Counter(s[k - 1] if len(s) >= k else ENDE for s in gezogen).most_common(1)[0][0]
        out[f"Schritt {k}"] = float(at == wahr[k - 1]) if len(wahr) >= k else np.nan
    out["DLS"] = float(np.mean([dls(s, wahr) for s in gezogen]))
    out["Suffixlänge-MAE"] = abs(np.mean([len(s) for s in gezogen]) - len(wahr))
    out["Suffixlänge gezogen"] = float(np.mean([len(s) for s in gezogen]))
    out["Suffixlänge echt"] = float(len(wahr))
    return out


def zeit_mass(abstand1, restzeit, erste, rest):
    y, x = restzeit / DAY, np.asarray(rest, dtype=float) / DAY
    low, high = np.quantile(x, [0.1, 0.9])
    erste = np.asarray(erste, dtype=float)
    return {"Abstand Schritt 1 MAE (h)": abs(erste.mean() - abstand1) / HOUR if len(erste) and abstand1 is not None else np.nan,
            "Restzeit MAE (Tage)": abs(x.mean() - y), "Restzeit Fehler (Tage)": x.mean() - y,
            "Restzeit CRPS (Tage)": np.abs(x - y).mean() - 0.5 * np.abs(x[:, None] - x[None, :]).mean(),
            "Abdeckung 80 %": float(low <= y <= high), "Restzeit gezogen (Tage)": x.mean(), "Restzeit echt (Tage)": y}


_UEB = {}


def uebergaenge_lernen():
    """Übergänge zwischen Events und innerhalb von Aktivitäten aus 80 % der Fälle des 4-fachen v3-Logs; 20 % als Prüffälle."""
    raw = pd.read_pickle(K/"log_effekte_v3_x4/log_raw.pkl").sort_values([CASE, TIME], kind="stable")
    raw = raw.assign(tok=tokens_aus(raw))
    faelle = raw[CASE].unique()
    lernen = set(np.random.default_rng(0).choice(faelle, int(0.8 * len(faelle)), replace=False))
    between, within, pruef = set(), set(), []
    for case, toks in raw.groupby(CASE, sort=False)["tok"]:
        toks = list(toks)
        if case in lernen:
            between.update(zip(toks[:-1], toks[1:]))
            last = {}
            for tok in toks:
                a, _, l = tok.rpartition("|")
                within.add((a, last.get(a, "keins"), l))
                last[a] = l
        else:
            pruef.append(toks)
    return between, within, pruef, len(faelle)


def pruefen(tokens):
    """Verstöße in [Option] + Suffix: zwischen Events, innerhalb einer Aktivität (nur Paare im Suffix), Regel der Optionsprüfung."""
    from interventions.work_state import WorkState
    between, within = _UEB["between"], _UEB["within"]
    b = sum((x, y) not in between for x, y in zip(tokens[:-1], tokens[1:]))
    w, regel, last, state = 0, 0, {}, WorkState()
    for tok in tokens:
        a, _, l = tok.rpartition("|")
        if a in last:
            w += (a, last[a], l) not in within
            regel += not state.permits(tok)
        last[a] = l
        state.push(tok)
    return b, w, regel


def gueltigkeit(quelle, punkt, folgen):
    arr = np.array([pruefen(list(t)) for t in folgen])
    n = sum(len(t) for t in folgen)
    return {"Quelle": quelle, "punkt": punkt, "Suffixe": len(folgen), "Events je Suffix": n / len(folgen),
            "mit Verstoß zwischen": (arr[:, 0] > 0).mean(), "mit Verstoß innerhalb": (arr[:, 1] > 0).mean(),
            "mit Verstoß Optionsprüfung": (arr[:, 2] > 0).mean(),
            "Verstöße zwischen je 100 Events": 100 * arr[:, 0].sum() / n, "Verstöße innerhalb je 100 Events": 100 * arr[:, 1].sum() / n,
            "_b": int(arr[:, 0].sum()), "_w": int(arr[:, 1].sum()), "_n": n}


# ---------------------------------------------------------------- Ziehen
def _init(between, within):
    _UEB.update(between=between, within=within)


def arbeit(aufgabe):
    name, pfad, nummer, liste = aufgabe
    import torch
    torch.set_num_threads(1)
    import interventions
    interventions.CANDIDATES_FILE = str(SOURCE/"catalog.yaml")
    from prescriptive.estimators.psp_model import PSPModel
    start = time.time()
    m = PSPModel.load(str(pfad))
    m.set_threads(1)
    zeilen, folgen, beispiele = [], [], []
    for j, z in enumerate(liste):
        p = m.points[z["punkt"]]
        # Option-Learner-Hülle: model_for(punkt, option); T-Learner-Hülle (2026-11-30 v3ztl): model_for(option)
        netz = m.model_for(p, z["option"]) if hasattr(m, "netze") else m.model_for(z["option"]) if hasattr(m, "aktion") else m
        luecken = netz.params.get("time_from") == "gaps"
        torch.manual_seed(7000 + 1000 * nummer + j)
        gezogen, elapsed = m.option_suffixes(p, z["prefix"], [z["option"]], z["jetzt"], D)
        toks, erste, rest = [], [], []
        for s in gezogen[0]:
            s = [(str(x[0]), float(x[1]), float(x[2])) for x in s]
            if s and s[0][0] == z["option_token"]:  # option_as encoder: das Suffix beginnt mit dem Options-Event
                t_opt, s = s[0][1], s[1:]
            else:
                t_opt = float(elapsed)
            toks.append([x[0] for x in s])
            if s:
                erste.append(s[0][2])
            rest.append(sum(x[2] for x in s) if luecken else (max(x[1] for x in s) - t_opt if s else 0.0))
            folgen.append((z["punkt"], [z["option_token"]] + toks[-1]))
        if j < 2 and nummer == 0:
            beispiele.append(f"{name} | {z['punkt']} | {z['option_token']} | elapsed {float(elapsed):.0f} s | erstes Element "
                             f"{gezogen[0][0][0] if gezogen[0][0] else '-'} | gezogen {toks[0][:8]} | echt {z['rest'][:8]}")
        zeilen.append({"modell": name, "punkt": z["punkt"], "case": z["case"], "option": z["option_token"],
                       **event_mass(z["rest"], toks), **zeit_mass(z["abstand1"], z["restzeit"], erste, rest)})
    gueltig = [gueltigkeit(name, punkt, [f for q, f in folgen if q == punkt]) for punkt in sorted({q for q, _ in folgen})]
    print(f"{name} Teil {nummer}: {len(liste)} Zustände, {time.time() - start:.0f} s", flush=True)
    for b in beispiele:
        print("  Beispiel:", b, flush=True)
    return pd.DataFrame(zeilen), pd.DataFrame(gueltig)


def zusammen_gueltig(frame):
    """Teilergebnisse je (Quelle, Punkt) bzw. je Quelle zusammenfassen (Anteile nach Suffixen, Raten nach Events gewichtet)."""
    def agg(g):
        s = g["Suffixe"].sum()
        return pd.Series({"Suffixe": s, "Events je Suffix": g["_n"].sum() / s,
                          **{c: (g[c] * g["Suffixe"]).sum() / s for c in ("mit Verstoß zwischen", "mit Verstoß innerhalb", "mit Verstoß Optionsprüfung")},
                          "Verstöße zwischen je 100 Events": 100 * g["_b"].sum() / g["_n"].sum(),
                          "Verstöße innerhalb je 100 Events": 100 * g["_w"].sum() / g["_n"].sum()})
    return frame.groupby("Quelle", sort=False).apply(agg), frame.groupby(["Quelle", "punkt"], sort=False).apply(agg)


def main():
    start = time.time()
    OUT.mkdir(exist_ok=True)
    zust, verfuegbar = zustaende()
    print(f"{len(zust)} Zustände (verfügbar je Punkt {verfuegbar}), {time.time() - start:.0f} s", flush=True)
    between, within, pruef, n_faelle = uebergaenge_lernen()
    _init(between, within)
    print(f"Übergänge aus {int(0.8 * n_faelle):,} von {n_faelle:,} Fällen des 4-fachen v3-Logs: {len(between)} zwischen Events, "
          f"{len(within)} innerhalb; {time.time() - start:.0f} s", flush=True)
    referenz = [gueltigkeit("v3-Log, 20 % Prüffälle (ganze Fälle, Fehlalarm)", "alle", pruef)]
    for punkt in sorted({z["punkt"] for z in zust}):
        referenz.append(gueltigkeit("Simulator, echte Fortsetzung (Bank-Läufe)", punkt,
                                    [[z["option_token"]] + z["rest"] for z in zust if z["punkt"] == punkt]))
    teile = max(1, PROZESSE * 2 // len(MODELLE))
    rng = np.random.default_rng(1)
    order = rng.permutation(len(zust))
    aufgaben = [(name, pfad, w, [zust[i] for i in order[w::teile]]) for name, pfad in MODELLE.items() for w in range(teile)]
    with ProcessPoolExecutor(PROZESSE, mp_context=multiprocessing.get_context("spawn"), initializer=_init,
                             initargs=(between, within)) as pool:
        ergebnisse = list(pool.map(arbeit, aufgaben))
    zeilen = pd.concat([e[0] for e in ergebnisse], ignore_index=True)
    gueltig = pd.concat([pd.DataFrame(referenz), *[e[1] for e in ergebnisse]], ignore_index=True)
    zeilen.to_csv(OUT/"suffixguete_v3_zustaende.csv", index=False)
    gueltig.to_csv(OUT/"suffixguete_v3_gueltigkeit_teile.csv", index=False)
    reihen = list(MODELLE)
    mass = zeilen.drop(columns=["case", "option"])
    gesamt = mass.drop(columns="punkt").groupby("modell", sort=False).mean().loc[reihen]
    je_punkt = mass.groupby(["modell", "punkt"], sort=False).mean()
    g_gesamt, g_punkt = zusammen_gueltig(gueltig)
    gesamt.to_csv(OUT/"suffixguete_v3.csv")
    je_punkt.to_csv(OUT/"suffixguete_v3_je_punkt.csv")
    g_gesamt.to_csv(OUT/"gueltigkeit_v3.csv")
    g_punkt.to_csv(OUT/"gueltigkeit_v3_je_punkt.csv")
    spalten_e = [f"Schritt {k}" for k in SCHRITTE] + ["DLS", "Suffixlänge-MAE", "Suffixlänge gezogen", "Suffixlänge echt"]
    spalten_z = ["Abstand Schritt 1 MAE (h)", "Restzeit MAE (Tage)", "Restzeit Fehler (Tage)", "Restzeit CRPS (Tage)", "Abdeckung 80 %",
                 "Restzeit gezogen (Tage)", "Restzeit echt (Tage)"]
    dls_punkt = je_punkt["DLS"].unstack("punkt").rename(columns=PUNKT_KURZ).loc[reihen]
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        text = (f"# Suffixgüte und Gültigkeit im Simulator v3 ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
                f"Erste Entscheidung je Wahlpunkt in den Bank-Läufen v3 (nicht im Training), Option der Bank, bis {N} Zustände je Punkt "
                f"({len(zust)} insgesamt; verfügbar {verfuegbar}), {D} Ziehungen je Zustand (option_suffixes wie online). Suffix = Events "
                f"nach dem Options-Event, Restzeit ab dem Options-Event. Gültigkeit auf [Option] + Suffix gegen Übergänge aus 80 % des "
                f"4-fachen v3-Logs. Nur an Wahlpunkten gemessen → absolut nicht mit den BPIC17-Werten (zufällige Prefixe) vergleichbar.\n\n"
                f"## Events (Mittel über alle Zustände)\n```\n{gesamt[spalten_e].round(3).to_string()}\n```\n\n"
                f"## DLS je Wahlpunkt\n```\n{dls_punkt.round(3).to_string()}\n```\n\n"
                f"## Zeiten\n```\n{gesamt[spalten_z].round(2).to_string()}\n```\n\n"
                f"## Gültigkeit (alle Punkte)\n```\n{g_gesamt.round(3).to_string()}\n```\n\n"
                f"## Gültigkeit je Wahlpunkt\n```\n{g_punkt.round(3).to_string()}\n```\n\n"
                f"Laufzeit {time.time() - start:.0f} s\n")
    (OUT/"suffixguete_v3.md").write_text(text)
    print(text, flush=True)


if __name__ == "__main__":
    main()
