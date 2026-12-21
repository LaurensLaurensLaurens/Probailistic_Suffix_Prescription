"""TF-Probe „Nachfassen nach Extra-Angebot“ je Checkpoint (2026-12-02, Nutzer: „ja, mach die TF-Probe auf den Checkpoints“).

Frage: Kennt das Netz unter Teacher Forcing 1 die längere Nachfass-Dauer nach einem Extra-Angebot? (Im echten Log +1,63 ± 0,22 d,
Trainingsfälle, batch_besetzung.md; gezogen liefert ZZ-TF1 nur 0,29–0,53 d.) Die Probe trennt die Zeitseite vom Event-Pfad: die
Events sind die echten, nur die Abstände kommen vom Netz.

- Feste Fälle: echte Testfälle (test_cases von ZZ-TF1, kein Modell hat sie gesehen) mit Nachlegen-Entscheidung (erstes O_Created, nächstes
  Event O_Sent → senden, O_Create Offer → extra) und Phase (erstes W_Call after offers|start danach bis erstes W_Validate application|start
  danach), Phase innerhalb der 60 Decoder-Schritte. Alle Extra-Fälle, bis zu N_SENDEN zufällige senden-Fälle (Saat 0).
- Prefix = Events bis einschließlich Options-Event (wie die Wahlpunkt-Proben im Training), Decoder bekommt die echten folgenden Events
  (TF 1) bis zum Ende der Phase, danach Nullen (Decoder kausal, die Phase bleibt unberührt).
- Je Fall: Summe der vorhergesagten Abstände über die Phasen-Schritte, K MC-Dropout-Durchläufe gemittelt; zwei Fassungen:
  „mu“ = Summe der Mittelwerte, „gezogen“ = Erwartung des wie beim Ziehen bei 0 abgeschnittenen Normalwerts (μ + σ·z, Untergrenze 0).
  Prüfsumme: die dekodierten echten Abstände der Phase müssen die echte Dauer ergeben.
- T-Learner-Hüllen: Extra-Fälle über das Aktions-Netz (model.aktion), senden-Fälle über das Referenz-Netz.

Aufruf im Ordner process-simulation-engine: .venv/bin/python <dieses Skript> [label=pfad ...]
Ergebnis: tf_probe_nachfassen.csv / .md (eine Zeile je Modell, wird je fertigem Modell ergänzt), tf_probe_faelle.csv
"""
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("PSP_CATALOG", str(ROOT/"prescriptive/data/catalog_neue_punkte_zuteilung_random.yaml"))
sys.path.insert(0, str(ROOT))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

OUT = Path(__file__).resolve().parent
R = ROOT/"prescriptive/scripts/results_100k"
M = ROOT/"prescriptive/models"
NAME = os.environ.get("PROBE_NAME", "tf_probe_nachfassen")  # Ausgabedateien <NAME>.csv / .md (parallele Aufrufe getrennt)
N_SENDEN, K, CHUNK, WORKERS, THREADS, S = int(os.environ.get("PROBE_SENDEN", 1200)), int(os.environ.get("PROBE_K", 4)), 256, 4, 4, 60
MODELS = {
    "ZZ-TF1 ep3": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep3.pkl",
    "ZZ-TF1 ep6": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep6.pkl",
    "ZZ-TF1 ep9": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep9.pkl",
    "ZZ-TF1 ep12": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep12.pkl",
    "ZZ-TF1 final": M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl",
    "ZZ ep3": R/"zaehler_zeit_20261116/modelle/psp_zz_ep3.pkl",
    "ZZ ep5": R/"zaehler_zeit_20261116/modelle/psp_zz_ep5.pkl",
    "ZZ ep7": R/"zaehler_zeit_20261116/modelle/psp_zz_ep7.pkl",
    "ZZ ep9": R/"zaehler_zeit_20261116/modelle/psp_zz_ep9.pkl",
    "ZZ ep11": R/"zaehler_zeit_20261116/modelle/psp_zz_ep11.pkl",
    "ZZ final": M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit.pkl",
    "ZZU-TF1 final": M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_uhren_tf1.pkl",
    "ZZ-TF1 + Restzeit-Hilfsziel": M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1_restzeit.pkl",
    "ZZ-TF1 (RCT)": M/"psp_model_durchlaufzeit_rct_zaehler_zeit_tf1.pkl",
    "T-Learner (ZZ-TF1)": M/"psp_model_durchlaufzeit_t_learner_zztf1.pkl",
    "T-Learner Suffix-Verlust (tlsv)": M/"psp_model_durchlaufzeit_t_learner_sv_crn.pkl",
    "T-Learner Suffix-Verlust + Kalibrierung (tlsvk)": M/"psp_model_durchlaufzeit_t_learner_svk_crn.pkl",
}
if len(sys.argv) > 1:
    MODELS = dict(a.split("=", 1) for a in sys.argv[1:])


def probe_cases():
    from prescriptive.estimators.psp_model import PSPModel
    raw = pd.read_pickle(ROOT/"prescriptive/data/cache/bpic17_raw.pkl")
    raw["time:timestamp"] = raw["time:timestamp"].dt.tz_convert("UTC").dt.tz_localize(None)
    raw["concept:name"] = raw["concept:name"].astype(str).str.strip()
    test = sorted(map(str, PSPModel.load(str(M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl")).test_cases))
    grouped = {str(c): p for c, p in raw.groupby("case:concept:name", sort=False)}
    rows = []
    for case in test:
        part = grouped.get(case)
        if part is None:
            continue
        events = part.sort_values("time:timestamp", kind="stable").to_dict("records")
        act = [str(e["concept:name"]) for e in events]
        life = [str(e["lifecycle:transition"]).strip() for e in events]
        if "O_Created" not in act:
            continue
        d = act.index("O_Created")
        if d+1 >= len(act):
            continue
        option = "senden" if act[d+1].startswith("O_Sent") else "extra" if act[d+1] == "O_Create Offer" else None
        calls = [i for i in range(d+2, len(act)) if act[i] == "W_Call after offers" and life[i] == "start"] if option else []
        vals = [i for i in range(calls[0]+1, len(act)) if act[i] == "W_Validate application" and life[i] == "start"] if calls else []
        if not vals or vals[0]-(d+2) >= S:
            continue
        call, val = calls[0], vals[0]
        days = (events[val]["time:timestamp"]-events[call]["time:timestamp"]).total_seconds()/86400
        rows.append({"case": case, "option": option, "d": d, "call": call, "val": val, "dauer": days, "events": events})
    frame = pd.DataFrame(rows)
    rng = np.random.default_rng(0)
    senden = frame.index[frame.option == "senden"].to_numpy()
    keep = np.concatenate([frame.index[frame.option == "extra"].to_numpy(), rng.choice(senden, min(N_SENDEN, len(senden)), replace=False)])
    return frame.loc[np.sort(keep)].reset_index(drop=True)


def run_net(model, net, rows):
    """Je Fall (Zeile von rows): Phasen-Summe mu / gezogen in Tagen (Mittel über K Durchläufe) und Prüfsumme der echten Abstände."""
    import torch
    from scipy.stats import norm
    name = "event_elapsed_time"
    scaler = model.encoder_decoder.continuous_encoders[name]
    scale, mean0 = float(scaler.scale_[0]), float(scaler.mean_[0])
    low = (0.0 - mean0) / scale
    num_names = [c[0] for c in net.data_set_categories[1]]
    out = []
    for start in range(0, len(rows), CHUNK):
        part = rows.iloc[start:start+CHUNK]
        prefixes = [model._encode(r.events[:r.d+2]) for r in part.itertuples()]
        fulls = [model._encode(r.events[:r.val+1]) for r in part.itertuples()]
        cats, nums, static, mask = model._batch([(e[0], e[1], e[2], e[3]) for e in prefixes], 1)
        fcats, fnums, _, _ = model._batch([(e[0], e[1], e[2], e[3]) for e in fulls], 1)
        steps = [r.val+1-(r.d+2) for r in part.itertuples()]
        s_cats, s_nums = [], []
        for src, dst in ((fcats, s_cats), (fnums, s_nums)):
            for t in src:
                z = torch.zeros(t.shape[0], S, dtype=t.dtype)
                for i, m in enumerate(steps):
                    z[i, :m] = t[i, -m:]
                dst.append(z)
        lo = np.array([r.call+1-(r.d+2) for r in part.itertuples()])
        hi = np.array([r.val-(r.d+2) for r in part.itertuples()])
        sel = np.zeros((S, len(part)), dtype=bool)
        for i in range(len(part)):
            sel[lo[i]:hi[i]+1, i] = True
        target = s_nums[num_names.index(name)].T.numpy().astype(float)  # S x B, skaliert
        check = ((target*scale+mean0)*sel).sum(0)/86400
        mus, draws = [], []
        for k in range(K):
            torch.manual_seed(k)
            net.train()
            with torch.no_grad():
                pred = net(prefixes=[cats, nums], static_inputs=static, suffixes=[s_cats, s_nums], teacher_forcing_ratio=1.0,
                           prefix_mask=mask)[0]
            net.eval()
            mu = pred[1][name+"_mean"].reshape(S, len(part)).numpy().astype(float)
            sd = np.exp(0.5*pred[1][name+"_var"].reshape(S, len(part)).numpy().astype(float))
            a = (mu-low)/sd
            clipped = low + (mu-low)*norm.cdf(a) + sd*norm.pdf(a)
            mus.append(((mu*scale+mean0)*sel).sum(0)/86400)
            draws.append(((clipped*scale+mean0)*sel).sum(0)/86400)
        out.append(pd.DataFrame({"case": part.case.to_numpy(), "mu": np.mean(mus, 0), "gezogen": np.mean(draws, 0), "pruef": check}))
    return pd.concat(out, ignore_index=True)


def evaluate(task):
    label, path = task
    import torch
    torch.set_num_threads(THREADS)
    from prescriptive.estimators.psp_model import PSPModel
    rows = pd.read_pickle(OUT/"tf_probe_faelle.pkl")
    model = PSPModel.load(str(path))
    action = getattr(model, "aktion", None)
    if action is None:
        res = run_net(model, model.net, rows)
    else:
        res = pd.concat([run_net(action, action.net, rows[rows.option == "extra"]),
                         run_net(model, model.net, rows[rows.option == "senden"])], ignore_index=True)
    res = res.merge(rows[["case", "option", "dauer"]], on="case")
    res.to_csv(OUT/f"tf_probe_je_fall_{label.replace(' ', '_').replace('/', '_')}.csv", index=False)
    row = {"modell": label, "n_extra": int((res.option == "extra").sum()), "n_senden": int((res.option == "senden").sum()),
           "pruef_max_abw_tage": float((res.pruef-res.dauer).abs().max())}
    for col in ("dauer", "mu", "gezogen"):
        e, s = res.loc[res.option == "extra", col], res.loc[res.option == "senden", col]
        row[f"{col}_extra"], row[f"{col}_senden"] = float(e.mean()), float(s.mean())
        row[f"{col}_diff"] = float(e.mean()-s.mean())
        row[f"{col}_diff_se"] = float(np.sqrt(e.var()/len(e)+s.var()/len(s)))
    row["anteil_mu"] = row["mu_diff"]/row["dauer_diff"]
    row["anteil_gezogen"] = row["gezogen_diff"]/row["dauer_diff"]
    print(f"{label}: echt {row['dauer_diff']:+.2f}, mu {row['mu_diff']:+.2f}, gezogen {row['gezogen_diff']:+.2f} "
          f"(Prüfsumme max. Abw. {row['pruef_max_abw_tage']:.4f} d)", flush=True)
    return row


def main():
    if (OUT/"tf_probe_faelle.pkl").exists():  # feste Fälle (deterministisch, einmal gebaut)
        rows = pd.read_pickle(OUT/"tf_probe_faelle.pkl")
    else:
        rows = probe_cases()
        rows.to_pickle(OUT/"tf_probe_faelle.pkl")
        rows.drop(columns="events").to_csv(OUT/"tf_probe_faelle.csv", index=False)
    print(f"Probe-Fälle: extra {int((rows.option == 'extra').sum())}, senden {int((rows.option == 'senden').sum())}", flush=True)
    results = []
    with ProcessPoolExecutor(WORKERS) as pool:
        for row in pool.map(evaluate, list(MODELS.items())):
            results.append(row)
            frame = pd.DataFrame(results)
            frame.to_csv(OUT/f"{NAME}.csv", index=False)
    frame = pd.DataFrame(results)
    cols = ["modell", "dauer_extra", "dauer_senden", "dauer_diff", "mu_extra", "mu_senden", "mu_diff", "mu_diff_se", "anteil_mu",
            "gezogen_extra", "gezogen_senden", "gezogen_diff", "gezogen_diff_se", "anteil_gezogen", "pruef_max_abw_tage"]
    lines = ["# TF-Probe Nachfassen nach Extra-Angebot (2026-12-02)", "",
             f"Feste echte Testfälle: extra {frame.n_extra.iloc[0]}, senden {frame.n_senden.iloc[0]}; Teacher Forcing 1, {K} MC-Durchläufe; "
             "Tage von W_Call after offers|start bis W_Validate application|start. dauer = echt, mu = Summe der vorhergesagten Mittel, "
             "gezogen = Erwartung mit Abschneiden bei 0 wie beim Ziehen; anteil = Modell-Differenz / echte Differenz.", "",
             "| " + " | ".join(cols) + " |", "|" + "---|"*len(cols)]
    for r in frame[cols].itertuples(index=False):
        lines.append("| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    (OUT/f"{NAME}.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
