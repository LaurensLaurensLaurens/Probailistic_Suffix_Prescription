"""Teacher-Forcing-Probe für die nachlegen-Effekte K3 / K4 (2026-11-30, Nutzer: „und K3 und K4?“; Gegenstück zu tf_sonde.py für K1 / K2).

Effekte v3 (process-simulation-engine/kuenstliche_effekte/effekte_v3.yaml), beide nur beim ersten Besuch von angebot_nachlegen:
  K3  senden (O_Sent) bei Falldauer ≥ 1,71 d → 50 %: das nächste W_Call after offers fehlt im Protokoll (alle seine Events).
  K4  weiteres Angebot (O_Create Offer) bei Falldauer < 0,84 d → 60 %: das nächste O_Created steht erst nach dem folgenden Event.
Fälle: alle ersten Besuche von angebot_nachlegen in den Bank-Läufen v3 (kuenstliche_effekte_20261120/online_konformanz/bank_seed*, nicht im
Training), Option und Falldauer aus effekte.csv (dauer_tage, wie die Effekt-Schicht sie prüft). Je Fall Prefix bis einschließlich Option,
dann der wahre Rest Schritt für Schritt zurück ins Netz (wie tf_sonde.py). Abgelesen:
  W  an der Stelle des ersten W_Call after offers nach der Option (nur Fälle mit W_Call): P(W_Call after offers, alle Lifecycles).
     Gelernt: bei senden ≥ 1,71 d ≈ halb so groß wie in den übrigen Gruppen. Log: Anteil Fälle, bei denen nach dem häufigsten Vorgänger-
     Token des W_Call (erstes Auftreten nach der Option) wirklich W_Call folgt – derselbe Übergang einschließlich der Fälle mit Auslassen.
  C  direkt nach der Option: P(O_Created|complete). Gelernt: nach weiterem Angebot < 0,84 d ≈ 0,4, sonst ≈ Log. Log: Anteil rest[0] = O_Created.
  P(wahres nächstes Event) je Schritt (Plausibilität).
Modelle: Einzelnetze (eine Datei) und sw0sv (Netz je Option; jedes nur auf den Fällen seiner Option, wie beim Ziehen der Hülle).
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python -u <dieses Skript> [Durchläufe mit Dropout]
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
SENDEN, WEITERES = "O_Sent (mail and online)|complete", "O_Create Offer|complete"
# Name → Pfad (für alle Fälle) oder {Option: Pfad} (Netz je Option)
MODELLE = {"v3zdms": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms_crn.pkl",
           "v3zsw0": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsw0_crn.pkl",
           "v3zsi": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsi_crn.pkl",
           "sw0sv": {SENDEN: M/"psp_model_durchlaufzeit_k3x4sw0sv_nachlegen_senden.pkl",
                     WEITERES: M/"psp_model_durchlaufzeit_k3x4sw0sv_nachlegen_weiteres.pkl"}}
if os.environ.get("TF_SONDE_MODELLE"):  # Name=Pfad,Name=Pfad (Pfad: Modelldatei, ein Netz für alle Optionen)
    MODELLE = {kv.split("=", 1)[0]: Path(kv.split("=", 1)[1]) for kv in os.environ["TF_SONDE_MODELLE"].split(",")}
NAME = os.environ.get("TF_SONDE_NAME", "tf_sonde_nachlegen")
DURCHLAEUFE = int(sys.argv[1]) if len(sys.argv) > 1 else 8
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
PUNKT = "angebot_nachlegen"
AUSLOESER = "O_Created|complete"
WCALL, OCREATED = "W_Call after offers", "O_Created|complete"
GRUPPEN = ["< 0,84 d", "0,84–1,71 d", "≥ 1,71 d"]
MAX_SCHRITTE = 60
BATCH = 64


def gruppe(dauer):
    return GRUPPEN[0] if dauer < 0.84 else (GRUPPEN[1] if dauer < 1.71 else GRUPPEN[2])


def faelle():
    out, ohne = [], 0
    for ordner in sorted((K/"online_konformanz").glob("bank_seed*")):
        e = pd.read_pickle(ordner/"events.pkl").sort_values([CASE, TIME], kind="stable")
        eff = pd.read_csv(ordner/"effekte.csv")
        eff = eff[(eff["point"] == PUNKT) & (eff["besuch"] == 1)].drop_duplicates("case")
        info = {str(c): (o, float(d), int(a)) for c, o, d, a in
                zip(eff["case"], eff["option"], eff["dauer_tage"], eff["abweichung_angewandt"].fillna(0))}
        for case, t in e.groupby(CASE, sort=False):
            if str(case) not in info:
                continue
            t = t.reset_index(drop=True)
            toks = [f"{a}|{l}" for a, l in zip(t[ACT], t[LC])]
            o = next((k + 1 for k in range(len(toks) - 1) if toks[k] == AUSLOESER and toks[k + 1] in (SENDEN, WEITERES)), None)
            option, dauer, angewandt = info[str(case)]
            if o is None or toks[o] != option:
                ohne += 1
                continue
            rest = toks[o + 1:]
            w = next((k for k, x in enumerate(rest) if x.split("|")[0] == WCALL), None)
            out.append({"seed_ordner": ordner.name, "case": str(case), "option": option, "gruppe": gruppe(dauer), "dauer": dauer, "o": o,
                        "records": t.to_dict("records"), "rest": rest, "schritt_w": w if w is not None and w < MAX_SCHRITTE else None,
                        "wcall_fehlt": float(w is None), "angewandt": angewandt,
                        "c_wahr": float(len(rest) > 0 and rest[0] == OCREATED)})
    return out, ohne


def tf(modell, liste, saat):
    """Je Fall P(W_Call) an der Stelle W, P(O_Created) an der Stelle 0, mittlere P(wahres nächstes Event)."""
    ref = modell.reference
    names = [entry[0] for entry in ref.all_categories[0]]
    ids = ref.all_categories[0][names.index("concept:name")][2]
    w_ids = torch.tensor([n for lab, n in ids.items() if str(lab).split("|")[0] == WCALL])
    c_id = ids[OCREATED]
    ev = modell._evaluator()
    ai = ev.prefix_cat_attributes.index("concept:name")
    num_at = [ev.prefix_num_attributes.index(name) for name in ev.all_num_attributes]
    net = modell.net.eval()  # MC-Dropout der LSTM-Zellen wirkt auch im eval-Modus (wie beim Ziehen)
    out = []
    for b in range(0, len(liste), BATCH):
        teil = liste[b:b + BATCH]
        schritte = min(max((f["schritt_w"] or 0) for f in teil) + 1, MAX_SCHRITTE)
        prefixe, ganze, laengen = [], [], []
        for f in teil:
            p = modell._encode(f["records"][:f["o"] + 1])
            L = min(len(f["records"]), f["o"] + 1 + schritte)  # nur so weit, wie abgelesen wird
            g = modell._encode(f["records"][:L])
            assert p[3] == f["o"] + 1 and g[3] == L, (p[3], g[3], f["o"], L)
            prefixe.append(p)
            ganze.append(g)
            laengen.append(L)
        cats, nums, static, mask = modell._batch(prefixe, 1)
        rows = len(teil)
        wahr_ids = torch.zeros(rows, schritte, dtype=torch.long)
        wahr_num = torch.zeros(len(num_at), rows, schritte)
        for r, (f, g, L) in enumerate(zip(teil, ganze, laengen)):
            breite = g[0][0][ai].shape[1]
            for s in range(schritte):
                e = min(f["o"] + 1 + s, L - 1)
                spalte = breite - L + e
                assert spalte >= 0, "Fall länger als das Fenster"
                wahr_ids[r, s] = g[0][0][ai][0, spalte].long()
                for j, n in enumerate(num_at):
                    wahr_num[j, r, s] = g[0][1][n][0, spalte]
        torch.manual_seed(saat + b)
        p_w, p_c = [None] * rows, [None] * rows
        p_wahr, p_n = np.zeros(rows), np.zeros(rows)
        rest_len = [L - f["o"] - 1 for f, L in zip(teil, laengen)]
        with torch.no_grad():
            pred, hidden, _ = net.inference(prefix=[cats, nums], static_inputs=static, mask=mask)
            for s in range(schritte):
                probs = torch.softmax(pred[0][0]["concept:name_mean"].reshape(rows, -1).double(), dim=-1)
                for r, f in enumerate(teil):
                    if s < rest_len[r]:
                        p_wahr[r] += float(probs[r, wahr_ids[r, s]])
                        p_n[r] += 1
                    if s == 0:
                        p_c[r] = float(probs[r, c_id])
                    if f["schritt_w"] == s:
                        p_w[r] = float(probs[r, w_ids].sum())
                last = ([wahr_ids[:, s].reshape(rows, 1)], [wahr_num[j, :, s].reshape(rows, 1) for j in range(len(num_at))])
                pred, hidden = net.inference(last_event=last, hx=hidden)
        out += list(zip(p_w, p_c, (p_wahr / np.maximum(p_n, 1)).tolist()))
    return out


def laden(pfad):
    from prescriptive.estimators.psp_model import PSPModel
    return PSPModel.load(str(pfad))


def log_w(d):
    """Übergang vom häufigsten Vorgänger des W_Call nach W_Call, einschließlich der Fälle mit Auslassen (erstes Auftreten nach der Option)."""
    vor = d[d["schritt_w"].notna()].apply(lambda f: (f["rest"][int(f["schritt_w"]) - 1] if f["schritt_w"] > 0 else f["option"]), axis=1)
    if vor.empty:
        return np.nan, None
    token = vor.value_counts().index[0]

    def folgt(f):
        kette = [f["option"]] + list(f["rest"])
        k = next((i for i, x in enumerate(kette[:-1]) if x == token), None)
        return np.nan if k is None else float(kette[k + 1].split("|")[0] == WCALL)
    return float(d.apply(folgt, axis=1).mean()), token


def main():
    start = time.time()
    torch.set_num_threads(4)
    import interventions
    interventions.CANDIDATES_FILE = str(SOURCE/"catalog.yaml")
    liste, ohne = faelle()
    print(f"{len(liste)} Fälle, {ohne} ohne passende Option im Protokoll ({time.time() - start:.0f} s)", flush=True)
    zeilen = pd.DataFrame([{k: v for k, v in f.items() if k not in ("records", "rest")} for f in liste])
    for name, pfad in MODELLE.items():
        teile = pfad.items() if isinstance(pfad, dict) else [(None, pfad)]
        for spalte in ("p_w", "p_c", "p_wahr"):
            zeilen[f"{name}_{spalte}"] = np.nan
        for option, p in teile:
            index = [i for i, f in enumerate(liste) if option is None or f["option"] == option]
            modell = laden(p)
            modell.set_threads(4)
            summe = np.zeros((len(index), 3))
            for d in range(DURCHLAEUFE):
                werte = tf(modell, [liste[i] for i in index], saat=7000 + 100 * d)
                summe += np.array([[np.nan if w is None else w, c, x] for w, c, x in werte], dtype=float)
            zeilen.loc[index, f"{name}_p_w"] = summe[:, 0] / DURCHLAEUFE
            zeilen.loc[index, f"{name}_p_c"] = summe[:, 1] / DURCHLAEUFE
            zeilen.loc[index, f"{name}_p_wahr"] = summe[:, 2] / DURCHLAEUFE
            print(f"{name} {option or 'alle'} fertig ({time.time() - start:.0f} s)", flush=True)
            del modell
    zeilen.to_csv(HERE/f"{NAME}.csv", index=False)
    voll = pd.DataFrame(liste)
    namen = list(MODELLE)
    teile_md = []
    for option, kurz in ((SENDEN, "senden"), (WEITERES, "weiteres Angebot")):
        z, v = zeilen[zeilen["option"] == option], voll[voll["option"] == option]
        tab_w, tab_c = {}, {}
        info = {}
        for g in GRUPPEN:
            zg, vg = z[z["gruppe"] == g], v[v["gruppe"] == g]
            lw, token = log_w(vg)
            info[g] = {"Fälle": len(zg), "mit W_Call": int(zg["schritt_w"].notna().sum()), "W_Call fehlt (Log)": zg["wcall_fehlt"].mean(),
                       "Abweichung angewandt (Anteil)": float((zg["angewandt"] > 0).mean()), "Vorgänger": token}
            tab_w[g] = {"Log": lw, **{n: zg[f"{n}_p_w"].mean() for n in namen}}
            tab_c[g] = {"Log": zg["c_wahr"].mean(), **{n: zg[f"{n}_p_c"].mean() for n in namen}}
        teile_md.append(f"## nach {kurz}\n\nFälle je Gruppe\n```\n{pd.DataFrame(info).to_string(float_format=lambda x: f'{x:.3f}')}\n```\n\n"
                        f"W: P(W_Call after offers) an der Stelle des ersten W_Call (Log: Übergang vom häufigsten Vorgänger)\n```\n"
                        f"{pd.DataFrame(tab_w).to_string(float_format=lambda x: f'{x:.3f}')}\n```\n\n"
                        f"C: P(O_Created|complete) direkt nach der Option (Log: Anteil O_Created direkt danach)\n```\n"
                        f"{pd.DataFrame(tab_c).to_string(float_format=lambda x: f'{x:.3f}')}\n```\n")
    pw = {n: float(zeilen[f"{n}_p_wahr"].mean()) for n in namen}
    with open(HERE/f"{NAME}.md", "w") as f:
        f.write(f"# Teacher-Forcing-Probe nachlegen, K3 / K4 ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
                "Erste Besuche von angebot_nachlegen in den Bank-Läufen v3 (nicht im Training), Option der Bank, wahrer Rest Schritt für Schritt "
                "zurück ins Netz. Wahrheit v3: K3 senden & ≥ 1,71 d → W_Call after offers in 50 % ausgelassen (W dort ≈ halb so groß); "
                f"K4 weiteres Angebot & < 0,84 d → O_Created in 60 % vertauscht (C dort ≈ 0,4). Mittel über {DURCHLAEUFE} Dropout-Durchläufe. "
                "sw0sv: Netz je Option.\n\n" + "\n".join(teile_md)
                + f"\nPlausibilität: mittlere P(wahres nächstes Event) {', '.join(f'{n} {x:.3f}' for n, x in pw.items())}\n\n"
                f"Laufzeit {time.time() - start:.0f} s\n")
    print(open(HERE/f"{NAME}.md").read(), flush=True)


if __name__ == "__main__":
    main()
