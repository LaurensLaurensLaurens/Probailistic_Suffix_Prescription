"""Zielfreier Prüfstand im Simulator v3 (2026-11-30, Nutzer: „Durchlaufzeit: an der Zeitseite ansetzen. Vorher sollte ein Prüfstand in v3
messen, wie groß die Zeitwirkungen je Option wirklich sind“).

Wie pruefstand_20261126/pruefstand.py (dessen Funktionen werden benutzt): je Fall genau EINE geloste Entscheidung (erster Besuch der Gruppe,
50/50), sonst entscheidet die Bank; Katalog d_oe_zustand_20261115 (Aufbau F). Neu:
  - in jedem Wahrheitslauf die Effekte v3 (process-simulation-engine/kuenstliche_effekte/effekte_v3.yaml), eigener Ordner hier
  - Teilgruppe je Zustand wie Orakel.gruppe (Bedingungen der Effektregeln am Punkt: Betrag, Ziel, Falldauer bei der Entscheidung, Besuch)
  - Modellzustände je (Gruppe, Teilgruppe) geschichtet (bis --states je Zelle), damit seltene Teilgruppen (nachlegen ≥ 1,71 d) genug Zustände haben
  - Auswertung je Zelle (Gruppe / Teilgruppe): wahre Wirkung (andere − Regel-Option) und Lage auf Restzeit, Meilensteine (Tage bis zum ersten
    Auftreten ab dem Entscheidungs-Event), Zahl der Events, Endzustände; je Modell dieselben Größen aus den gezogenen Suffixen.
Aufruf im Ordner process-simulation-engine:
  .venv/bin/python -u <dieses Skript> wahrheit --seeds 0-15 --workers 12
  .venv/bin/python -u <dieses Skript> modell --name v3zdms --model <pkl> --states 300 --draws 50 --workers 14
  .venv/bin/python -u <dieses Skript> auswerten --names v3zdms,sw0sv
  (--klein: Rauchtest mit 600 Ankünften, Ordner rauchtest/)
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"pruefstand_20261126"))
import pruefstand as P  # noqa: E402  (setzt PSP_CATALOG auf Aufbau F, Threads 1, CUDA aus)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

EFFEKTE = "kuenstliche_effekte/effekte_v3.yaml"
OUT = HERE
P.TRUTH, P.MODELS = HERE/"wahrheit", HERE/"modelle"
MEILENSTEINE = ["t:A_Validating", "t:O_Accepted", "t:A_Pending", "t:A_Cancelled"]
SCHLUESSEL = ["rest", "n_events", "t:O_Sent (mail and online)", "t:W_Call after offers", *MEILENSTEINE, "ende_A_Pending", "ende_A_Cancelled",
              "cnt:O_Create Offer"]


def simulate_v3(task):
    import kuenstliche_effekte as ke
    ke.aktivieren(ke.laden(EFFEKTE))
    return P.simulate(task)


def teilgruppen(truth):
    """Teilgruppe je Zustand wie online_konformanz.Orakel.gruppe: Texte der Bedingungen aller Effektregeln am Punkt, die zutreffen."""
    import kuenstliche_effekte as ke
    eff = ke.laden(EFFEKTE)
    out = []
    for r in truth.to_dict("records"):
        regeln = [x for regeln in ((eff.get("punkte") or {}).get(r["point"]) or {}).values() for x in regeln]
        zeile = {k: r.get(k) for k in P.STATICS}
        zeile["dauer_tage"] = r["alter"]
        texte = sorted({", ".join(f"{k}={v}" for k, v in x.items() if k in ke.BEDINGUNGEN) for x in regeln
                        if ke.trifft_zu(x, zeile, r["alter"], int(r["visit"]))})
        out.append(" | ".join(texte) if texte else "keine")
    return out


def tabelle():
    truth = P.load_truth()
    truth["teilgruppe"] = teilgruppen(truth)
    truth["zelle"] = truth["gruppe"] + " / " + truth["teilgruppe"]
    return truth


def run_model(args):
    truth = tabelle()
    rng = np.random.default_rng(11)
    picked = pd.concat([part.iloc[rng.permutation(len(part))[:args.states]] for _, part in truth.groupby("zelle", sort=False)])
    picked = picked.sort_values(["ordner", "case"]).to_dict("records")
    tasks = [(w, str(Path(args.model).resolve()), args.draws, picked[w::args.workers], str(P.TRUTH)) for w in range(args.workers)]
    started = time.time()
    with ProcessPoolExecutor(args.workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        frame = pd.concat(list(pool.map(P.draw, tasks)), ignore_index=True)
    P.MODELS.mkdir(parents=True, exist_ok=True)
    frame.to_pickle(P.MODELS/f"{args.name}.pkl")
    (P.MODELS/f"{args.name}.json").write_text(json.dumps({"model": str(Path(args.model).resolve()), "states_per_cell": args.states,
                                                          "draws": args.draws, "seconds": time.time()-started}, indent=1))
    print(f"MODELL {args.name}: {frame.case.nunique()} Fälle, {len(frame)} Zeilen, {time.time()-started:.0f} s", flush=True)


def evaluate(args):
    truth = tabelle()
    names = args.names.split(",")
    cols = [c for c in truth.columns if c.startswith(("occ:", "cnt:", "t:", "pos:", "ende_")) or c in ("rest", "n_events")]
    et = P.effects_truth(truth.assign(gruppe=truth.zelle), cols)
    occ = truth.groupby("zelle")[[c for c in cols if c.startswith("occ:")]].mean()

    def ok(r):
        if not r.wahr_se > 0:
            return False
        k = P.kind_of(r.merkmal)
        if k in ("occ", "cnt", "t", "pos"):
            rate = occ.loc[r.gruppe, f"occ:{r.merkmal.split(':', 1)[1]}"]
            return rate >= 0.02 and (k != "occ" or rate <= 0.98) and min(r.n_regel, r.n_andere) >= 50
        return True

    et = et[et.apply(ok, axis=1)].copy()
    zellen = truth.groupby("zelle", sort=False).agg(n=("case", "size"), gruppe=("gruppe", "first")).reset_index()
    lines = [f"# Zielfreier Prüfstand im Simulator v3 ({time.strftime('%Y-%m-%d %H:%M')})", "",
             f"Wahrheit: {len(truth)} geloste Zustände (eine Entscheidung je Fall, Bank sonst, Effekte v3), {truth.ordner.nunique()} Läufe. "
             "Wirkung = andere Option − Regel-Option; Zeiten in Tagen ab dem Entscheidungs-Event (t: = bis zum ersten Auftreten, nur Fälle "
             "mit Auftreten), rest = Restzeit. Zelle = Gruppe / Teilgruppe der Effektregeln.", "",
             "## Wahre Wirkung je Zelle (andere − Regel, ± SE)", "```"]
    wahr = et[et.merkmal.isin(SCHLUESSEL)].copy()
    wahr["wert"] = wahr.apply(lambda r: f"{r.wahr_wirkung:+.2f} ± {r.wahr_se:.2f}", axis=1)
    tab = wahr.pivot(index="gruppe", columns="merkmal", values="wert").reindex(columns=[c for c in SCHLUESSEL if c in set(wahr.merkmal)])
    tab.insert(0, "Zustände", zellen.set_index("zelle").n.reindex(tab.index))
    with pd.option_context("display.width", 320, "display.max_columns", 40, "display.max_rows", 400, "display.max_colwidth", 60):
        lines += [tab.to_string(), "```", "", "## Wahre Lage unter der Regel-Option je Zelle (Tage bzw. Anteil)", "```"]
        lage = wahr.pivot(index="gruppe", columns="merkmal", values="wahr_regel").reindex(columns=tab.columns[1:])
        lines += [lage.round(2).to_string(), "```", ""]
        summary, detail = [], []
        for name in names:
            drawn = pd.read_pickle(P.MODELS/f"{name}.pkl").merge(truth[["ordner", "case", "zelle"]], on=["ordner", "case"])
            em = P.effects_model(drawn.assign(gruppe=drawn.zelle), cols)
            both = et.merge(em, on=["gruppe", "merkmal"])
            both["z_wirkung"] = (both.modell_wirkung-both.wahr_wirkung)/both.wahr_se
            both["modell"] = name
            detail.append(both)
            rest = both[both.merkmal == "rest"]
            meil = both[both.merkmal.isin(MEILENSTEINE)]
            zeiten = both[both.merkmal.str.startswith("t:")]
            sig = rest[np.abs(rest.wahr_wirkung/rest.wahr_se) > 2]
            summary.append({"modell": name, "Zellen": len(rest),
                            "Restzeit-Wirkung |Fehler| (d)": (rest.modell_wirkung-rest.wahr_wirkung).abs().mean(),
                            "Restzeit-Wirkung Korrelation über Zellen": rest.modell_wirkung.corr(rest.wahr_wirkung),
                            "Vorzeichen richtig (wahr |z|>2)": f"{(np.sign(sig.modell_wirkung) == np.sign(sig.wahr_wirkung)).sum()} / {len(sig)}",
                            "Restzeit-Wirkung Modell / wahr (Mittel |·|)": f"{rest.modell_wirkung.abs().mean():.2f} / {rest.wahr_wirkung.abs().mean():.2f}",
                            "Meilensteine-Wirkung |Fehler| (d)": (meil.modell_wirkung-meil.wahr_wirkung).abs().mean(),
                            "Lage Ereigniszeiten (Regel) |Fehler| (d)": (zeiten.modell_regel-zeiten.wahr_regel).abs().mean(),
                            "Lage Restzeit (Regel) |Fehler| (d)": (rest.modell_regel-rest.wahr_regel).abs().mean()})
        detail = pd.concat(detail, ignore_index=True)
        summary = pd.DataFrame(summary)
        detail.to_csv(OUT/"pruefstand_v3_merkmale.csv", index=False)
        summary.to_csv(OUT/"pruefstand_v3_zusammenfassung.csv", index=False)
        lines += ["## Zusammenfassung je Modell (Zeitseite)", "```", summary.round(3).to_string(index=False), "```", "",
                  "## Restzeit-Wirkung je Zelle: wahr ± SE und Modelle", "```"]
        r = detail[detail.merkmal == "rest"].pivot(index="gruppe", columns="modell", values="modell_wirkung").reindex(columns=names)
        w = et[et.merkmal == "rest"].set_index("gruppe")
        r.insert(0, "wahr", w.wahr_wirkung.reindex(r.index).map(lambda x: f"{x:+.2f}") + " ± " + w.wahr_se.reindex(r.index).map(lambda x: f"{x:.2f}"))
        lines += [r.round(2).to_string(), "```", "", "## Meilensteine je Zelle: Wirkung wahr / Modelle", "```"]
        m = detail[detail.merkmal.isin(MEILENSTEINE)].pivot_table(index=["gruppe", "merkmal"], columns="modell", values="modell_wirkung").reindex(columns=names)
        m.insert(0, "wahr", et[et.merkmal.isin(MEILENSTEINE)].set_index(["gruppe", "merkmal"]).wahr_wirkung.reindex(m.index))
        lines += [m.round(2).to_string(), "```", "", "## Lage unter der Regel-Option: Restzeit und Meilensteine, wahr / Modelle", "```"]
        lg = detail[detail.merkmal.isin(["rest", *MEILENSTEINE])].pivot_table(index=["gruppe", "merkmal"], columns="modell", values="modell_regel").reindex(columns=names)
        lg.insert(0, "wahr", et[et.merkmal.isin(["rest", *MEILENSTEINE])].set_index(["gruppe", "merkmal"]).wahr_regel.reindex(lg.index))
        lines += [lg.round(2).to_string(), "```", ""]
    (OUT/"pruefstand_v3.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines), flush=True)


def main():
    global OUT
    parser = argparse.ArgumentParser()
    parser.add_argument("modus", choices=["wahrheit", "modell", "auswerten"])
    parser.add_argument("--seeds", default="0-15")
    parser.add_argument("--groups", default=",".join(P.GROUPS))
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--name")
    parser.add_argument("--model")
    parser.add_argument("--names")
    parser.add_argument("--states", type=int, default=300, help="Zustände je Zelle (Gruppe / Teilgruppe)")
    parser.add_argument("--draws", type=int, default=50)
    parser.add_argument("--klein", action="store_true")
    args = parser.parse_args()
    if args.klein:
        P.ARRIVALS, P.WINDOW = 600, (100, 500)
        P.TRUTH, P.MODELS, OUT = HERE/"rauchtest/wahrheit", HERE/"rauchtest/modelle", HERE/"rauchtest"
    OUT.mkdir(parents=True, exist_ok=True)
    if args.modus == "wahrheit":
        tasks = [(g, s) for g in args.groups.split(",") for s in P.seeds_from(args.seeds)]
        with ProcessPoolExecutor(min(args.workers, len(tasks)), mp_context=multiprocessing.get_context("spawn"),
                                 initializer=P._init, initargs=(P.ARRIVALS, P.WINDOW, str(P.TRUTH))) as pool:
            for folder in pool.map(simulate_v3, tasks):
                print("fertig", folder, flush=True)
    elif args.modus == "modell":
        run_model(args)
    else:
        evaluate(args)


if __name__ == "__main__":
    main()
