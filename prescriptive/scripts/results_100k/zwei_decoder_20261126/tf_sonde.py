"""Teacher-Forcing-Probe (2026-11-29, nach der Probe sonde_v3_zsi: v3zsi zieht das Auslassen der Prüfung ebenso wenig wie v3zsw0).

Frage: Hat das Netz die konzept-Effekte unter Teacher Forcing gelernt (dann liegt es am Ziehen), oder gar nicht (dann am Training)?
Fälle: alle ersten Besuche von annehmen_bei_konzept in den Bank-Läufen v3 (kuenstliche_effekte_20261120/online_konformanz/bank_seed*,
nicht im Training), mit der Option der Bank und dem wirklich simulierten Rest des Falls (Protokoll nach den eingebauten Abweichungen).
Je Fall: Prefix bis einschließlich Options-Event kodiert (wie beim Ziehen und wie die Wahlpunkt-Proben im Training), dann Schritt für
Schritt das wahre nächste Event mit seinen wahren Zeiten zurück ins Netz (inference wie draw_cases, nur ohne Ziehen). Abgelesen:
  V  an der Stelle, an der im Log das erste W_Validate application nach der Option steht (nur Fälle mit Prüfung): Wahrscheinlichkeit,
     die das Netz W_Validate application (alle Lifecycles) gibt. Wahr bei annehmen ≥ 11k: Prüfung in 40 % ausgelassen → dort
     ≈ 0,6 × derselbe Wert bei < 11k bzw. bei vervollständigen; ohne gelernten Effekt kein Unterschied.
  A  direkt nach dem ersten A_Complete|complete nach der Option: Wahrscheinlichkeit für ein zweites A_Complete|complete. Wahr: bei
     vervollständigen < 11k 30 %, sonst 0 (dazu die Rate im Log).
Netz wie beim Ziehen (eval; das MC-Dropout der LSTM-Zellen wirkt auch so, psp_model fit/_load_net): Mittel der Softmax über M Durchläufe
mit eigenen Dropout-Masken je Durchlauf, ohne das Logit-Rauschen (σ liegt an der unteren Klemme, siehe 26.11.). Modelle nacheinander geladen (Speicher). Ausgabe tf_sonde.md / tf_sonde.csv hier.
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python -u <dieses Skript> [Durchläufe mit Dropout] [Fälle je Klasse]
"""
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
MODELLE = {"v3zsi": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsi_crn.pkl",
           "v3zsw0": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsw0_crn.pkl",
           "v3zdms": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms_crn.pkl"}
if os.environ.get("TF_SONDE_MODELLE"):  # Name=Pfad,Name=Pfad (Pfad: Modelldatei oder Checkpoint-Ordner mit model.pkl + last.pt)
    MODELLE = {kv.split("=", 1)[0]: Path(kv.split("=", 1)[1]) for kv in os.environ["TF_SONDE_MODELLE"].split(",")}
NAME = os.environ.get("TF_SONDE_NAME", "tf_sonde")
DURCHLAEUFE = int(sys.argv[1]) if len(sys.argv) > 1 else 8
JE_KLASSE = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
os.environ["PSP_CATALOG"] = str(SOURCE/"catalog.yaml")
os.environ["CUDA_VISIBLE_DEVICES"] = ""
warnings.filterwarnings("ignore")
sys.path.insert(0, str(ROOT))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402

CASE, ACT, LC, TIME = "case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp"
PUNKT = "annehmen_bei_konzept"
KLASSEN = [0, 5000, 8000, 11000, 15000, 25000, np.inf]
NAMEN = ["< 5k", "5–8k", "8–11k", "11–15k", "15–25k", "≥ 25k"]
VALIDATE, COMPLETE = "W_Validate application", "A_Complete|complete"
MAX_SCHRITTE = 60
BATCH = 64


def klasse(betrag):
    return NAMEN[int(np.searchsorted(KLASSEN, float(betrag), side="right")) - 1]


def faelle(punkt):
    from interventions import option_token
    optionen = {option_token(o): o for o in punkt.options}
    ausloeser = f"{punkt.activity}|{punkt.lifecycle}"
    out, zaehler = [], {}
    for ordner in sorted((K/"online_konformanz").glob("bank_seed*")):
        e = pd.read_pickle(ordner/"events.pkl").sort_values([CASE, TIME], kind="stable")
        eff = pd.read_csv(ordner/"effekte.csv")
        eff = eff[(eff["point"] == PUNKT) & (eff["besuch"] == 1)]
        angewandt = dict(zip(eff["case"].astype(str), eff["abweichung_angewandt"].fillna(0).astype(int)))
        for case, t in e.groupby(CASE, sort=False):
            t = t.reset_index(drop=True)
            toks = [f"{a}|{l}" for a, l in zip(t[ACT], t[LC])]
            if ausloeser not in toks[:-1]:
                continue
            o = toks.index(ausloeser) + 1  # Options-Event
            if toks[o] not in optionen:
                continue
            kl = klasse(t["case:RequestedAmount"].iloc[0])
            schluessel = (toks[o], kl)
            if zaehler.get(schluessel, 0) >= JE_KLASSE:
                continue
            zaehler[schluessel] = zaehler.get(schluessel, 0) + 1
            rest = toks[o + 1:]
            v = next((k for k, x in enumerate(rest) if x.split("|")[0] == VALIDATE), None)
            c = next((k for k, x in enumerate(rest) if x == COMPLETE), None)
            out.append({"seed_ordner": ordner.name, "case": str(case), "klasse": kl, "option": toks[o], "o": o,
                        "records": t.to_dict("records"), "schritt_v": v, "schritt_a": None if c is None or c + 1 >= len(rest) else c + 1,
                        "validate_fehlt": float(v is None), "ausgelassen": angewandt.get(str(case), 0),
                        "a_doppelt": float(c is not None and c + 1 < len(rest) and rest[c + 1] == COMPLETE)})
    return out


def tf_wahrscheinlichkeiten(modell, liste, dropout, saat):
    """Je Fall die Wahrscheinlichkeiten an den Stellen V und A (None, wo es die Stelle nicht gibt)."""
    ev = modell._evaluator()
    ref = modell.reference
    names = [entry[0] for entry in ref.all_categories[0]]
    ids = ref.all_categories[0][names.index("concept:name")][2]
    v_ids = torch.tensor([n for lab, n in ids.items() if str(lab).split("|")[0] == VALIDATE])
    a_id = ids[COMPLETE]
    ai = ev.prefix_cat_attributes.index("concept:name")
    num_at = [ev.prefix_num_attributes.index(name) for name in ev.all_num_attributes]
    net = modell.net
    net.train() if dropout else net.eval()
    out = []
    for b in range(0, len(liste), BATCH):
        teil = liste[b:b + BATCH]
        prefixe, ganze = [], []
        for f in teil:
            p = modell._encode(f["records"][:f["o"] + 1])
            g = modell._encode(f["records"])
            assert p[3] == f["o"] + 1 and g[3] == len(f["records"]), (p[3], g[3], f["o"], len(f["records"]))
            prefixe.append(p)
            ganze.append(g)
        cats, nums, static, mask = modell._batch(prefixe, 1)
        rows = len(teil)
        schritte = max(max((f["schritt_v"] or 0), (f["schritt_a"] or 0)) for f in teil) + 1
        schritte = min(schritte, MAX_SCHRITTE)
        # wahre Events nach der Option: Spalte im Fenster des ganzen Falls (rechtsbündig, letzte Spalte = letztes Event)
        wahr_ids = torch.zeros(rows, schritte, dtype=torch.long)
        wahr_num = torch.zeros(len(num_at), rows, schritte)
        for r, (f, g) in enumerate(zip(teil, ganze)):
            L = len(f["records"])
            breite = g[0][0][ai].shape[1]
            for s in range(schritte):
                e = min(f["o"] + 1 + s, L - 1)  # nach dem Fallende: letztes Event wiederholt (wird nicht abgelesen)
                spalte = breite - L + e
                assert spalte >= 0, "Fall länger als das Fenster"
                wahr_ids[r, s] = g[0][0][ai][0, spalte].long()
                for j, n in enumerate(num_at):
                    wahr_num[j, r, s] = g[0][1][n][0, spalte]
        torch.manual_seed(saat + b)
        p_v, p_a = [None] * rows, [None] * rows
        p_wahr, p_wahr_n = np.zeros(rows), np.zeros(rows)  # Plausibilität: P(wahres nächstes Event) je Schritt bis zum Fallende
        rest_len = [len(f["records"]) - f["o"] - 1 for f in teil]
        with torch.no_grad():
            pred, hidden, _ = net.inference(prefix=[cats, nums], static_inputs=static, mask=mask)
            for s in range(schritte):
                probs = torch.softmax(pred[0][0]["concept:name_mean"].reshape(rows, -1).double(), dim=-1)
                for r, f in enumerate(teil):
                    if s < rest_len[r]:
                        p_wahr[r] += float(probs[r, wahr_ids[r, s]])
                        p_wahr_n[r] += 1
                    if f["schritt_v"] == s:
                        p_v[r] = float(probs[r, v_ids].sum())
                    if f["schritt_a"] == s:
                        p_a[r] = float(probs[r, a_id])
                last = ([wahr_ids[:, s].reshape(rows, 1)], [wahr_num[j, :, s].reshape(rows, 1) for j in range(len(num_at))])
                pred, hidden = net.inference(last_event=last, hx=hidden)
        out += list(zip(p_v, p_a, (p_wahr / np.maximum(p_wahr_n, 1)).tolist()))
    return out


def laden(pfad):
    """Modelldatei oder Checkpoint-Ordner (model.pkl + last.pt, wie PSPModel.load_checkpoint)."""
    from prescriptive.estimators.psp_model import PSPModel
    return PSPModel.load_checkpoint(str(pfad)) if Path(pfad).is_dir() else PSPModel.load(str(pfad))


def main():
    start = time.time()
    torch.set_num_threads(4)
    import interventions
    interventions.CANDIDATES_FILE = str(SOURCE/"catalog.yaml")
    from prescriptive.estimators.psp_model import PSPModel
    erstes = laden(next(iter(MODELLE.values())))
    liste = faelle(erstes.points[PUNKT])
    del erstes
    print(f"{len(liste)} Fälle ({time.time() - start:.0f} s)", flush=True)
    zeilen = pd.DataFrame([{k: v for k, v in f.items() if k != "records"} for f in liste])
    for name, pfad in MODELLE.items():
        modell = laden(pfad)
        modell.set_threads(4)
        for art, dropout in (("mc", False),):
            laeufe = DURCHLAEUFE
            summe_v, summe_a, summe_w = np.zeros(len(liste)), np.zeros(len(liste)), np.zeros(len(liste))
            for d in range(laeufe):
                werte = tf_wahrscheinlichkeiten(modell, liste, dropout, saat=7000 + 100 * d)
                summe_v += np.array([np.nan if v is None else v for v, _, _ in werte])
                summe_a += np.array([np.nan if a is None else a for _, a, _ in werte])
                summe_w += np.array([w for _, _, w in werte])
            zeilen[f"{name}_{art}_p_validate"] = summe_v / laeufe
            zeilen[f"{name}_{art}_p_a_doppelt"] = summe_a / laeufe
            zeilen[f"{name}_{art}_p_wahr"] = summe_w / laeufe
            print(f"{name} {art} fertig ({time.time() - start:.0f} s), mittlere P(wahres nächstes Event) "
                  f"{float(np.mean(summe_w / laeufe)):.3f}", flush=True)
        del modell
    zeilen.to_csv(HERE/f"{NAME}.csv", index=False)
    reihen = {"option": zeilen["option"], "klasse": pd.Categorical(zeilen["klasse"], NAMEN, ordered=True)}
    gruppen = zeilen.assign(**reihen).groupby(["option", "klasse"], observed=True)
    log = gruppen.agg(faelle=("case", "size"), validate_fehlt=("validate_fehlt", "mean"), ausgelassen=("ausgelassen", "mean"),
                      mit_pruefung=("schritt_v", lambda x: int(x.notna().sum())), a_doppelt=("a_doppelt", "mean"),
                      mit_a_stelle=("schritt_a", lambda x: int(x.notna().sum())))
    spalten_v = [c for c in zeilen if c.endswith("_p_validate")]
    spalten_a = [c for c in zeilen if c.endswith("_p_a_doppelt")]
    pv = gruppen[spalten_v].mean().rename(columns=lambda c: c.replace("_p_validate", ""))
    pa = gruppen[spalten_a].mean().rename(columns=lambda c: c.replace("_p_a_doppelt", ""))
    # Doppel-Rate im Log an der Stelle A, nur Fälle mit dieser Stelle (Vergleichswert zu pa)
    pa.insert(0, "log_rate", gruppen.apply(lambda g: float(g.loc[g["schritt_a"].notna(), "a_doppelt"].mean())))
    with open(HERE/f"{NAME}.md", "w") as f:
        f.write(f"# Teacher-Forcing-Probe konzept ({time.strftime('%Y-%m-%d %H:%M')})\n\n")
        f.write("Erste Besuche von annehmen_bei_konzept in den Bank-Läufen v3 (nicht im Training), Option der Bank, wahrer Rest des Falls "
                "Schritt für Schritt zurück ins Netz. Wahrheit v3: annehmen & ≥ 11k → Prüfung in 40 % ausgelassen; vervollständigen & "
                "< 11k → A_Complete in 30 % doppelt. mc = Mittel der Softmax über "
                f"{DURCHLAEUFE} Durchläufe mit Dropout-Masken wie beim Ziehen (ohne Logit-Rauschen).\n\n")
        f.write("## Log (Bank-Läufe)\n```\n" + log.to_string(float_format=lambda x: f"{x:.3f}") + "\n```\n\n")
        f.write("## V: P(W_Validate application) an der Stelle der ersten Prüfung im Log (nur Fälle mit Prüfung)\n"
                "Gelernter Effekt: bei annehmen ≥ 11k ≈ 0,6 × dem Wert bei < 11k bzw. bei vervollständigen.\n```\n"
                + pv.to_string(float_format=lambda x: f"{x:.3f}") + "\n```\n\n")
        f.write("## A: P(zweites A_Complete|complete) direkt nach dem ersten A_Complete\n"
                "Gelernter Effekt: ≈ log_rate (vervollständigen < 11k ≈ 0,3, sonst ≈ 0).\n```\n"
                + pa.to_string(float_format=lambda x: f"{x:.3f}") + "\n```\n\n")
        pw = zeilen[[c for c in zeilen if c.endswith("_p_wahr")]].mean().rename(lambda c: c.replace("_p_wahr", ""))
        f.write("Plausibilität (Schritte richtig zugeordnet): mittlere P(wahres nächstes Event) je Schritt bis zum Fallende\n```\n"
                + pw.to_string(float_format=lambda x: f"{x:.3f}") + "\n```\n\n")
        f.write(f"Laufzeit {time.time() - start:.0f} s\n")
    print(open(HERE/f"{NAME}.md").read(), flush=True)


if __name__ == "__main__":
    main()
