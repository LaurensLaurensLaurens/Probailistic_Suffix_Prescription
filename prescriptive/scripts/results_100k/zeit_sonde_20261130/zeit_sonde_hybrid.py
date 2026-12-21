"""Hybrid-Probe zur Zeit-Sonde v3 (2026-11-30, Nutzer „ja, mach die Hybrid-Probe“): Geht die Restzeit-Wirkung im freien Lauf über den
Event-Pfad oder über die eigenen gezogenen Zeiten (Zeit-Exposure) verloren?

Gleiche 3.000 Zustände wie zeit_sonde_v3.py (wahre gelöste Option, wahre Fortsetzung). Neue Art:
  hybrid    wahre Events Schritt für Schritt zurück ins Netz (wie Teacher Forcing), aber als Zeiten die vom Netz selbst GEZOGENEN Werte
            (case_elapsed_time und event_elapsed_time je aus ihrem Kopf zum wahren Event, Normal, kodiert und ungesperrt wie in
            draw_cases); MC-Dropout wie beim Ziehen; je Schritt gemessen der Erwartungswert des Abstands E[max(0, X)] wie in tf_mc.
Vergleich (aus zeit_sonde_v3.csv übernommen): tf_mc (wahre Events + wahre Zeiten) und frei (gezogene Events + gezogene Zeiten).
  tf_mc − hybrid  = Anteil der Zeit-Exposure (gepaart, gleiche Events, rauscharm)
  hybrid − frei   = Anteil des Event-Pfads (gezogene statt wahre Events)
  hybrid_kum (--kumuliert, 23:20): wie hybrid, aber case_elapsed_time = Fallzeit am Options-Event + Summe der gezogenen Abstände (≥ 0)
            statt unabhängig aus dem eigenen Kopf gezogen (Abstand wie in draw_cases ungesperrt zurück). Trennt (A) unstimmige Fallzeit im
            freien Ziehen von (B) das Netz trägt die Verkürzung nicht selbst. Liest zeit_sonde_hybrid.csv, schreibt zeit_sonde_hybrid_kum.*
Aufruf im Ordner process-simulation-engine: .venv/bin/python -u <dieses Skript> [--durchlaeufe 4] [--kumuliert] [--klein]
"""
import argparse
from pathlib import Path
import sys
import time
import warnings

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import zeit_sonde_v3 as Z  # noqa: E402  (importiert pruefstand_v3, Zustände, Modelle)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

DAY = Z.DAY
BATCH = Z.BATCH


def hybrid_lauf(modell, liste, saat, kumuliert=False):
    """Je Zustand (Restzeit-Erwartung, Erwartung am Effekt-Spalt) in Tagen: wahre Events, eigene gezogene Zeiten als Eingabe."""
    import torch
    from scipy.stats import norm
    from prescriptive.estimators.psp_model import TIME_COLUMNS, _time_heads
    ev = modell._evaluator()
    ref = modell.reference
    names = [entry[0] for entry in ref.all_categories[0]]
    ai = ev.prefix_cat_attributes.index("concept:name")
    assert "concept:name" in names
    assert list(ev.all_num_attributes) == TIME_COLUMNS[:2], ev.all_num_attributes
    scaler = modell.encoder_decoder.continuous_encoders[TIME_COLUMNS[1]]
    key = TIME_COLUMNS[1]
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
        sc0 = modell.encoder_decoder.continuous_encoders[TIME_COLUMNS[0]]
        reached = modell._decode(sc0, nums[ev.prefix_num_attributes.index(TIME_COLUMNS[0])][:, -1])  # wie draw_cases
        wahr_ids = torch.zeros(rows, schritte, dtype=torch.long)
        for r, (f, g) in enumerate(zip(teil, ganze)):
            L = len(f["records"])
            breite = g[0][0][ai].shape[1]
            for s in range(schritte):
                e = min(f["k"] + 1 + s, L - 1)
                spalte = breite - L + e
                assert spalte >= 0, "Fall länger als das Fenster"
                wahr_ids[r, s] = g[0][0][ai][0, spalte].long()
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
                # wie draw_cases (_draw_times): je Zahlen-Eingang ein Normalwert aus seinem Kopf, kodiert, ungesperrt zurück ins Netz
                gezogen = [torch.normal(means[n + "_mean"].reshape(-1, 1), torch.exp(0.5 * logvars[n + "_var"].reshape(-1, 1)))
                           for n in ev.all_num_attributes]
                if kumuliert:  # Fallzeit stimmig zu den gezogenen Abständen (wie die Zweige gap_classes / gap_tokens in draw_cases)
                    reached = reached + np.maximum(modell._decode(scaler, gezogen[1]), 0.0)
                    gezogen[0] = modell._encode_values(sc0, reached)
                last = ([wahr_ids[:, s].reshape(rows, 1)], [x.reshape(rows, 1) for x in gezogen])
                pred, hidden = net.inference(last_event=last, hx=hidden)
    return rest, spalt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--durchlaeufe", type=int, default=4)
    ap.add_argument("--klein", action="store_true")
    ap.add_argument("--kumuliert", action="store_true")
    args = ap.parse_args()
    art = "hybrid_kum" if args.kumuliert else "hybrid"
    stamm = "zeit_sonde_hybrid_kum" if args.kumuliert else "zeit_sonde_hybrid"
    je_zelle = 6 if args.klein else 300
    if args.klein:
        args.durchlaeufe = 1
    out_dir = HERE/("rauchtest" if args.klein else ".")
    start = time.time()
    import torch
    torch.set_num_threads(4)
    from prescriptive.estimators.psp_model import PSPModel
    liste, aus = Z.zustaende(je_zelle)
    for i, f in enumerate(liste):
        f["idx"] = i
    tab = pd.read_csv(out_dir/("zeit_sonde_hybrid.csv" if args.kumuliert else "zeit_sonde_v3.csv"))
    assert len(tab) == len(liste), (len(tab), len(liste))
    assert (tab.case.astype(str).to_numpy() == np.array([f["case"] for f in liste])).all()
    assert (tab.option.to_numpy() == np.array([f["option"] for f in liste])).all()
    assert np.allclose(tab.wahr_rest.to_numpy(), [f["wahr_rest"] for f in liste])
    print(f"{len(liste)} Zustände, gleich wie zeit_sonde_v3.csv, {time.time() - start:.0f} s", flush=True)
    namen = list(Z.MODELLE)
    for name, pfad in Z.MODELLE.items():
        modell = PSPModel.load(str(pfad))
        modell.set_threads(4)
        rest, spalt = np.zeros(len(liste)), np.zeros(len(liste))
        for d in range(args.durchlaeufe):
            for option in sorted({f["option"] for f in liste}):
                idx = [f["idx"] for f in liste if f["option"] == option]
                a, b = hybrid_lauf(Z.netz_fuer(modell, option), [liste[i] for i in idx], 19000 + 100 * d, args.kumuliert)
                rest[idx] += a
                spalt[idx] += b
        tab[f"{name}|{art}|rest"] = rest / args.durchlaeufe
        tab[f"{name}|{art}|spalt"] = spalt / args.durchlaeufe
        del modell
        print(f"{name} {art} fertig ({time.time() - start:.0f} s)", flush=True)
    tab.to_csv(out_dir/f"{stamm}.csv", index=False)
    arten = ("tf_mc", "hybrid", "hybrid_kum", "frei") if args.kumuliert else ("tf_mc", "hybrid", "frei")
    auswerten(tab, namen, out_dir, args, time.time() - start, arten, stamm)


def wirkung(t, spalte):
    a, b = t[t.rule], t[~t.rule]
    return float(b[spalte].mean() - a[spalte].mean())


def se_diff(t, x, y):
    """SE der Wirkungsdifferenz (x − y) aus den Differenzen je Zustand (gepaart über Zustände)."""
    d = t[x] - t[y]
    a, b = d[t.rule], d[~t.rule]
    return float(np.sqrt(a.var() / len(a) + b.var() / len(b)))


def auswerten(tab, namen, out_dir, args, sekunden, arten=("tf_mc", "hybrid", "frei"), stamm="zeit_sonde_hybrid"):
    hybride = arten[1:-1]
    zeilen, zerl, lage = [], [], []
    for zelle, t in tab.groupby("zelle", sort=False):
        for groesse in ("rest", "spalt"):
            z = {"zelle": zelle[:70], "größe": groesse, "wahr": wirkung(t, f"wahr_{groesse}")}
            for n in namen:
                for art in arten:
                    z[f"{n} {art}"] = wirkung(t, f"{n}|{art}|{groesse}")
            zeilen.append(z)
        zz = {"zelle": zelle[:70], "wahr": wirkung(t, "wahr_rest")}
        for n in namen:
            tf, fr = f"{n}|tf_mc|rest", f"{n}|frei|rest"
            for h in hybride:
                hy, k = f"{n}|{h}|rest", "" if h == "hybrid" else f" [{h}]"
                zz[f"{n} Zeit (tf−hyb){k}"] = wirkung(t, tf) - wirkung(t, hy)
                zz[f"{n} SE Zeit{k}"] = se_diff(t, tf, hy)
                zz[f"{n} Event (hyb−frei){k}"] = wirkung(t, hy) - wirkung(t, fr)
                zz[f"{n} SE Event{k}"] = se_diff(t, hy, fr)
        zerl.append(zz)
        a = t[t.rule]
        lz = {"zelle": zelle[:70], "wahr": float(a["wahr_rest"].mean())}
        for n in namen:
            for art in arten:
                lz[f"{n} {art}"] = float(a[f"{n}|{art}|rest"].mean())
        lage.append(lz)
    wirk = pd.DataFrame(zeilen)
    rest = wirk[wirk["größe"] == "rest"]
    spl = wirk[wirk["größe"] == "spalt"]
    zus = []
    for n in namen:
        for art in arten:
            m, ms = rest[f"{n} {art}"], spl[f"{n} {art}"]
            zus.append({"modell": n, "art": art, "Rest mittlere |Wirkung|": float(m.abs().mean()),
                        "Rest Steigung auf tf_mc": float((m * rest[f'{n} tf_mc']).sum() / (rest[f'{n} tf_mc'] ** 2).sum()),
                        "Rest Korrelation mit tf_mc": float(np.corrcoef(m, rest[f"{n} tf_mc"])[0, 1]),
                        "Rest Steigung auf wahr": float((m * rest.wahr).sum() / (rest.wahr ** 2).sum()),
                        "Spalt |Fehler|": float((ms - spl.wahr).abs().mean()),
                        "Lage Regel-Option Mittel": float(np.mean([x[f"{n} {art}"] for x in lage]))})
    zus = pd.DataFrame(zus)
    zerl = pd.DataFrame(zerl)
    zus_zerl = []
    for n in namen:
        for h in hybride:
            k = "" if h == "hybrid" else f" [{h}]"
            zus_zerl.append({"modell": n, "hybrid": h, "mittlere |Wirkung| tf_mc": float(rest[f"{n} tf_mc"].abs().mean()),
                             "mittlere |Zeit-Anteil| (tf−hyb)": float(zerl[f"{n} Zeit (tf−hyb){k}"].abs().mean()),
                             "mittlere SE Zeit": float(zerl[f"{n} SE Zeit{k}"].mean()),
                             "mittlere |Event-Anteil| (hyb−frei)": float(zerl[f"{n} Event (hyb−frei){k}"].abs().mean()),
                             "mittlere SE Event": float(zerl[f"{n} SE Event{k}"].mean())})
    zus_zerl = pd.DataFrame(zus_zerl)
    fmt = {"float_format": lambda x: f"{x:.2f}"}
    text = (f"# Hybrid-Probe v3 – Event-Pfad oder Zeit-Exposure? ({time.strftime('%Y-%m-%d %H:%M')}; Arten {', '.join(arten)})\n\n"
            f"Gleiche Zustände wie zeit_sonde_v3.md. tf_mc = wahre Events + wahre Zeiten, hybrid = wahre Events + eigene gezogene Zeiten "
            f"({args.durchlaeufe} Durchläufe, MC-Dropout), frei = gezogene Events + gezogene Zeiten (30 Ziehungen). Wirkung = andere − Regel-Option, "
            f"Tage. Zerlegung des Verlusts tf_mc → frei: Zeit-Anteil = Wirkung tf_mc − hybrid (gepaart, gleiche Events), Event-Anteil = hybrid − frei; "
            f"SE aus den Differenzen je Zustand. Lesart: hybrid ≈ tf_mc → Zeit-Exposure harmlos, Verlust liegt im Event-Pfad; hybrid ≈ frei → "
            f"eigene Zeiten zerstören die Wirkung.\n\n"
            f"## Zusammenfassung\n```\n{zus.to_string(index=False, **fmt)}\n```\n\n"
            f"## Zerlegung des Verlusts (Mittel über Zellen)\n```\n{zus_zerl.to_string(index=False, **fmt)}\n```\n\n"
            f"## Restzeit-Wirkung je Zelle\n```\n{rest.drop(columns='größe').to_string(index=False, **fmt)}\n```\n\n"
            f"## Zerlegung je Zelle\n```\n{zerl.to_string(index=False, **fmt)}\n```\n\n"
            f"## Effekt-Spalt-Wirkung je Zelle\n```\n{spl.drop(columns='größe').to_string(index=False, **fmt)}\n```\n\n"
            f"## Lage: Restzeit unter der Regel-Option je Zelle\n```\n{pd.DataFrame(lage).to_string(index=False, **fmt)}\n```\n\n"
            f"Laufzeit {sekunden:.0f} s\n")
    (out_dir/f"{stamm}.md").write_text(text)
    wirk.to_csv(out_dir/f"{stamm}_wirkungen.csv", index=False)
    zerl.to_csv(out_dir/f"{stamm}_zerlegung.csv", index=False)
    zus.to_csv(out_dir/f"{stamm}_zusammenfassung.csv", index=False)
    print(text, flush=True)


if __name__ == "__main__":
    main()
