"""Zeit-Sonde v3 (2026-11-30, Nutzer „ja“ zur Diagnose nach v3zts/v3ztl): Wo geht die Zeitwirkung verloren?

Die Restzeit-Wirkung je Zelle steht im Trainings-Log klar als Gruppenunterschied (zeit_statik_20261130/gruppenmittel_restzeit.md),
die Netze bringen online nur etwa ein Viertel davon. Hier auf denselben Zuständen wie der Prüfstand v3 (wahrheit/: je Fall genau eine
geloste Entscheidung, sonst Bank, Effekte v3; 300 Zustände je Zelle, gleiche Auswahl wie pruefstand_v3 modell), je Zustand die WAHRE
Option mit ihrer wahren Fortsetzung, gemessen ab dem Options-Event:
  wahr      Restzeit nach dem Options-Event (Summe der wahren Abstände) und der „Effekt-Spalt“ = Abstand vor dem ersten W_* start/resume
            nach der Option (dort legt der Simulator eine Verzögerung ab, kuenstliche_effekte/__init__.py)
  tf_mc     Teacher Forcing: wahres Event und wahre Zeiten Schritt für Schritt zurück ins Netz, MC-Dropout wie beim Ziehen (Mittel über
            Durchläufe); je Schritt der Erwartungswert des gezogenen Abstands E[max(0, X)], X ~ N(μ, σ²) aus den Zeitköpfen zum wahren
            Event (wie draw_cases: Normal ziehen, im Suffix auf ≥ 0 begrenzt), summiert über die wahren Schritte
  tf_ohne   dasselbe ohne Dropout (alle Masken = 1, Mittelwert-Netz)
  frei      frei gezogen wie online (option_suffixes mit der wahren Option, keyed_noise der Datei), Mittel über D Ziehungen
Wirkung = Mittel andere Option − Mittel Regel-Option je Zelle (die Option ist gelost, also unverzerrt). Lesart:
  tf_mc ≈ wahr, frei klein → geht beim freien Ziehen verloren; tf_ohne ≈ wahr, tf_mc klein → MC-Dropout verdünnt die Bedingung;
  schon tf_ohne klein → nicht gelernt (Training/Verlust). T-Learner-Hülle: je Option das Netz ihres Arms.
Aufruf im Ordner process-simulation-engine: .venv/bin/python -u <dieses Skript> [--je-zelle 300] [--durchlaeufe 4] [--ziehungen 30] [--prozesse 6]
    [--modelle name=pfad,...] [--klein]
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
from pathlib import Path
import sys
import time
import warnings

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
R = HERE.parent
sys.path.insert(0, str(R/"pruefstand_v3_20261130"))
import pruefstand_v3 as V  # noqa: E402  (setzt P.TRUTH auf die v3-Wahrheit, Katalog, Pfade)
P = V.P
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

M = R.parents[1]/"models"
MODELLE = {"v3zdms": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zdms_crn.pkl",
           "v3zts": M/"psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zts_crn.pkl",
           "v3ztl": M/"psp_model_durchlaufzeit_t_learner_v3ztl_schlank_crn.pkl"}
DAY = 86400.0
MAXS = 60
BATCH = 64


def wartespalt(tok):
    akt, _, lc = tok.partition("|")
    return akt.startswith("W_") and lc in ("start", "resume")


def zustaende(je_zelle):
    truth = V.tabelle()
    rng = np.random.default_rng(11)  # wie pruefstand_v3.run_model: dieselben Zustände
    picked = pd.concat([part.iloc[rng.permutation(len(part))[:je_zelle]] for _, part in truth.groupby("zelle", sort=False)])
    out, cache, aus = [], {}, 0
    for s in picked.sort_values(["ordner", "case"]).to_dict("records"):
        if s["ordner"] not in cache:
            cache = {s["ordner"]: P.by_case(pd.read_pickle(P.TRUTH/s["ordner"]/"events.pkl"))}
        part, _ = cache[s["ordner"]][str(s["case"])]
        prefix, tokens, gaps = P.split(cache[s["ordner"]], s)
        k = len(prefix)
        S = min(len(tokens) - 1, MAXS)
        if S < 1:
            aus += 1
            continue
        j = next((i for i in range(1, S + 1) if wartespalt(tokens[i])), None)
        out.append({"zelle": s["zelle"], "punkt": s["point"], "option": s["choice"], "rule": bool(s["rule"]), "ordner": s["ordner"],
                    "case": str(s["case"]), "time": s["time"], "prefix": prefix, "records": part.iloc[:k + 1 + S].to_dict("records"),
                    "k": k, "S": S, "j": j, "option_token": tokens[0],
                    "wahr_rest": float(np.sum(gaps[1:1 + S])), "wahr_spalt": float(gaps[j]) if j is not None else np.nan})
    return out, aus


def netz_fuer(modell, option):
    return modell.model_for(option) if hasattr(modell, "aktion") else modell


class OhneDropout:
    """Alle MC-Dropout-Masken = 1 (Mittelwert-Netz), solange der Block läuft."""

    def __init__(self, net):
        self.klassen = {type(m) for m in net.modules() if hasattr(m, "_mc_dropout_sample_mask")}

    def __enter__(self):
        import torch
        self.alt = {k: k._mc_dropout_sample_mask for k in self.klassen}
        for k in self.klassen:
            def eins(cell, B, device):
                return (torch.ones(4, B, cell.input_size, device=device), torch.ones(4, B, cell.hidden_size, device=device))
            k._mc_dropout_sample_mask = eins
        return self

    def __exit__(self, *args):
        for k, f in self.alt.items():
            k._mc_dropout_sample_mask = f


def tf_lauf(modell, liste, saat):
    """Je Zustand (Restzeit-Erwartung über die wahren Schritte, Erwartung am Effekt-Spalt) unter Teacher Forcing, in Tagen."""
    import torch
    from scipy.stats import norm
    from prescriptive.estimators.psp_model import TIME_COLUMNS, _time_heads
    ev = modell._evaluator()
    ref = modell.reference
    names = [entry[0] for entry in ref.all_categories[0]]
    ai = ev.prefix_cat_attributes.index("concept:name")
    num_at = [ev.prefix_num_attributes.index(name) for name in ev.all_num_attributes]
    scaler = modell.encoder_decoder.continuous_encoders[TIME_COLUMNS[1]]
    key = TIME_COLUMNS[1]
    assert "concept:name" in names
    net = modell.net
    net.eval()
    rest, spalt = np.zeros(len(liste)), np.full(len(liste), np.nan)
    for b in range(0, len(liste), BATCH):
        teil = liste[b:b + BATCH]
        prefixe, ganze = [], []
        for f in teil:
            p = modell._encode(f["records"][:f["k"] + 1])
            g = modell._encode(f["records"])
            assert p[3] == f["k"] + 1 and g[3] == len(f["records"]), (p[3], g[3], f["k"], len(f["records"]))
            prefixe.append(p)
            ganze.append(g)
        cats, nums, static, mask = modell._batch(prefixe, 1)
        rows = len(teil)
        schritte = max(f["S"] for f in teil)
        wahr_ids = torch.zeros(rows, schritte, dtype=torch.long)
        wahr_num = torch.zeros(len(num_at), rows, schritte)
        for r, (f, g) in enumerate(zip(teil, ganze)):
            L = len(f["records"])
            breite = g[0][0][ai].shape[1]
            for s in range(schritte):
                e = min(f["k"] + 1 + s, L - 1)
                spalte = breite - L + e
                assert spalte >= 0, "Fall länger als das Fenster"
                wahr_ids[r, s] = g[0][0][ai][0, spalte].long()
                for jj, n in enumerate(num_at):
                    wahr_num[jj, r, s] = g[0][1][n][0, spalte]
        torch.manual_seed(saat + b)
        with torch.no_grad():
            pred, hidden, _ = net.inference(prefix=[cats, nums], static_inputs=static, mask=mask)
            for s in range(schritte):
                means, logvars = _time_heads(net, hidden, wahr_ids[:, s])
                mu = means[key + "_mean"].reshape(-1).double().numpy() * scaler.scale_[0] + scaler.mean_[0]
                sd = np.maximum(np.exp(0.5 * logvars[key + "_var"].reshape(-1).double().numpy()) * scaler.scale_[0], 1e-9)
                erw = (mu * norm.cdf(mu / sd) + sd * norm.pdf(mu / sd)) / DAY
                for r, f in enumerate(teil):
                    if s < f["S"]:
                        rest[b + r] += erw[r]
                        if f["j"] is not None and s == f["j"] - 1:
                            spalt[b + r] = erw[r]
                last = ([wahr_ids[:, s].reshape(rows, 1)], [wahr_num[jj, :, s].reshape(rows, 1) for jj in range(len(num_at))])
                pred, hidden = net.inference(last_event=last, hx=hidden)
    return rest, spalt


def ziehen(task):
    nummer, pfad, D, liste = task
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    m = PSPModel.load(pfad)
    m.set_threads(1)
    out = []
    for i, f in enumerate(liste):
        torch.manual_seed(52000 + 997 * nummer + i)
        drawn, _ = m.option_suffixes(m.points[f["punkt"]], f["prefix"], [f["option"]], f["time"], D)
        rests, spalte = [], []
        for x in drawn[0]:
            toks, gs = [str(n) for n, _, _ in x], [float(g) / DAY for _, _, g in x]
            if toks and toks[0].split("|")[0] == f["option_token"].split("|")[0]:
                toks, gs = toks[1:], gs[1:]
            rests.append(sum(gs))
            jj = next((i2 for i2, t in enumerate(toks) if wartespalt(t)), None)
            if jj is not None:
                spalte.append(gs[jj])
        out.append((f["idx"], float(np.mean(rests)), float(np.mean(spalte)) if spalte else np.nan))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--je-zelle", type=int, default=300)
    ap.add_argument("--durchlaeufe", type=int, default=4)
    ap.add_argument("--ziehungen", type=int, default=30)
    ap.add_argument("--prozesse", type=int, default=6)
    ap.add_argument("--modelle", default=None)
    ap.add_argument("--klein", action="store_true")
    args = ap.parse_args()
    if args.klein:
        args.je_zelle, args.durchlaeufe, args.ziehungen, args.prozesse = 6, 1, 3, 2
    modelle = MODELLE if not args.modelle else {kv.split("=", 1)[0]: Path(kv.split("=", 1)[1]) for kv in args.modelle.split(",")}
    out_dir = HERE/("rauchtest" if args.klein else ".")
    out_dir.mkdir(exist_ok=True)
    start = time.time()
    import torch
    torch.set_num_threads(4)
    from prescriptive.estimators.psp_model import PSPModel
    liste, aus = zustaende(args.je_zelle)
    for i, f in enumerate(liste):
        f["idx"] = i
    print(f"{len(liste)} Zustände ({aus} ohne Fortsetzung), {time.time() - start:.0f} s", flush=True)
    tab = pd.DataFrame([{k: f[k] for k in ("zelle", "punkt", "option", "rule", "case", "S", "j", "wahr_rest", "wahr_spalt")} for f in liste])
    for name, pfad in modelle.items():
        modell = PSPModel.load(str(pfad))
        modell.set_threads(4)
        for art in ("tf_mc", "tf_ohne"):
            rest, spalt = np.zeros(len(liste)), np.zeros(len(liste))
            laeufe = args.durchlaeufe if art == "tf_mc" else 1
            for d in range(laeufe):
                r_d, s_d = np.zeros(len(liste)), np.full(len(liste), np.nan)
                for option in sorted({f["option"] for f in liste}):
                    idx = [f["idx"] for f in liste if f["option"] == option]
                    netz = netz_fuer(modell, option)
                    teil = [liste[i] for i in idx]
                    if art == "tf_ohne":
                        with OhneDropout(netz.net):
                            a, b = tf_lauf(netz, teil, 9000 + 100 * d)
                    else:
                        a, b = tf_lauf(netz, teil, 9000 + 100 * d)
                    r_d[idx], s_d[idx] = a, b
                rest += r_d
                spalt += s_d
            tab[f"{name}|{art}|rest"] = rest / laeufe
            tab[f"{name}|{art}|spalt"] = spalt / laeufe
            print(f"{name} {art} fertig ({time.time() - start:.0f} s)", flush=True)
        del modell
        teile = [(w, str(pfad), args.ziehungen, liste[w::args.prozesse]) for w in range(args.prozesse)]
        with ProcessPoolExecutor(args.prozesse, mp_context=multiprocessing.get_context("spawn")) as pool:
            erg = [x for part in pool.map(ziehen, teile) for x in part]
        frei = pd.DataFrame(erg, columns=["idx", "rest", "spalt"]).set_index("idx").sort_index()
        tab[f"{name}|frei|rest"] = frei["rest"].to_numpy()
        tab[f"{name}|frei|spalt"] = frei["spalt"].to_numpy()
        print(f"{name} frei fertig ({time.time() - start:.0f} s)", flush=True)
    tab.to_csv(out_dir/"zeit_sonde_v3.csv", index=False)
    auswerten(tab, list(modelle), out_dir, args, time.time() - start)


def auswerten(tab, namen, out_dir, args, sekunden):
    arten = ("tf_mc", "tf_ohne", "frei")
    zeilen, lage = [], []
    for zelle, t in tab.groupby("zelle", sort=False):
        a, b = t[t.rule], t[~t.rule]
        for groesse in ("rest", "spalt"):
            def w(spalte):
                return float(b[spalte].mean() - a[spalte].mean())
            se = float(np.sqrt(a[f"wahr_{groesse}"].var() / len(a) + b[f"wahr_{groesse}"].var() / len(b)))
            z = {"zelle": zelle[:70], "größe": groesse, "n Regel/andere": f"{len(a)}/{len(b)}", "wahr": w(f"wahr_{groesse}"), "SE": se}
            for n in namen:
                for art in arten:
                    z[f"{n} {art}"] = w(f"{n}|{art}|{groesse}")
            zeilen.append(z)
        lz = {"zelle": zelle[:70], "wahr": float(a["wahr_rest"].mean())}
        for n in namen:
            for art in arten:
                lz[f"{n} {art}"] = float(a[f"{n}|{art}|rest"].mean())
        lage.append(lz)
    wirk = pd.DataFrame(zeilen)
    rest = wirk[wirk["größe"] == "rest"]
    zus = []
    for n in namen:
        for art in arten:
            m = rest[f"{n} {art}"]
            zus.append({"modell": n, "art": art, "|Fehler| (d)": float((m - rest.wahr).abs().mean()),
                        "Korrelation": float(np.corrcoef(m, rest.wahr)[0, 1]), "Vorzeichen richtig": int((np.sign(m) == np.sign(rest.wahr)).sum()),
                        "Steigung (Modell auf wahr, durch 0)": float((m * rest.wahr).sum() / (rest.wahr ** 2).sum()),
                        "mittlere |Wirkung|": float(m.abs().mean()), "wahr mittlere |Wirkung|": float(rest.wahr.abs().mean())})
    zus = pd.DataFrame(zus)
    fmt = {"float_format": lambda x: f"{x:.2f}"}
    text = (f"# Zeit-Sonde v3 – wo geht die Zeitwirkung verloren? ({time.strftime('%Y-%m-%d %H:%M')})\n\n"
            f"Zustände des Prüfstands v3 ({args.je_zelle} je Zelle, wahre gelöste Option mit wahrer Fortsetzung), Zeiten ab dem Options-Event "
            f"in Tagen. tf_mc = Teacher Forcing mit MC-Dropout ({args.durchlaeufe} Durchläufe), tf_ohne = Teacher Forcing ohne Dropout, "
            f"frei = gezogen wie online ({args.ziehungen} Ziehungen). Wirkung = andere − Regel-Option. Spalt = Abstand vor dem ersten "
            f"W_* start/resume nach der Option (Ort der eingebauten Verzögerung).\n\n"
            f"## Zusammenfassung Restzeit-Wirkung über die Zellen\n```\n{zus.to_string(index=False, **fmt)}\n```\n\n"
            f"## Restzeit-Wirkung je Zelle\n```\n{rest.drop(columns='größe').to_string(index=False, **fmt)}\n```\n\n"
            f"## Wirkung auf den Effekt-Spalt je Zelle\n```\n{wirk[wirk['größe'] == 'spalt'].drop(columns='größe').to_string(index=False, **fmt)}\n```\n\n"
            f"## Lage: Restzeit unter der Regel-Option je Zelle\n```\n{pd.DataFrame(lage).to_string(index=False, **fmt)}\n```\n\n"
            f"Laufzeit {sekunden:.0f} s\n")
    (out_dir/"zeit_sonde_v3.md").write_text(text)
    wirk.to_csv(out_dir/"zeit_sonde_v3_wirkungen.csv", index=False)
    zus.to_csv(out_dir/"zeit_sonde_v3_zusammenfassung.csv", index=False)
    print(text, flush=True)


if __name__ == "__main__":
    main()
