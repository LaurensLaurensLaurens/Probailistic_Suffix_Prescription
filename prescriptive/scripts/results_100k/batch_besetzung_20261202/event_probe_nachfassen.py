"""Event-TF-Probe Nachfassen (2026-12-02, Nutzer: „ja, halte beide an und mach die Event-Probe“).

Frage: Hat der Event-Decoder gelernt, dass nach einem Extra-Angebot in der Nachfass-Phase andere Übergänge folgen? Im echten Log
(alle Fälle) nach W_Call after offers|suspend: neues Angebot 0,10 (extra) vs. 0,06 (senden), Abbruch ate_abort 0,43 vs. 0,48; nach
A_Complete: O_Cancelled 0,05 vs. 0,00 – zusammen etwa +1 Nachfass-Schritt, der Kern des Nachfass-Effekts (befunde 2026-12-02 15:25).

- Fälle mit Nachfass-Phase (erstes W_Call after offers|start bis erstes W_Validate application|start nach der Nachlegen-Entscheidung,
  innerhalb der 60 Decoder-Schritte): „test“ = die festen Testfälle der TF-Probe (tf_probe_faelle.pkl, 413 extra / 1.200 senden),
  „training“ = N_TRAIN je Option zufällige Nicht-Testfälle (Training + Validierung der Netze; Saat 1).
- Prefix bis einschließlich Options-Event, Decoder mit den echten Events (TF 1). An jeder Stelle der Phase, deren echtes aktuelles Event
  ein Entscheidungs-Event ist (DEC), die vorhergesagte Verteilung des nächsten Events: K MC-Durchläufe, je Durchlauf Logits mit Rauschen
  wie beim Ziehen (σ = exp(½·clamp(logvar, −6, 6))), Softmax, gemittelt.
- Je Modell, Fallmenge, aktuellem Event und Option: mittlere vorhergesagte Wahrscheinlichkeit je nächstem Event vs. echte Häufigkeit
  an denselben Stellen; Differenz extra − senden Modell vs. echt. T-Learner-Hüllen: extra über den Aktions-Arm, senden über die Referenz.

Aufruf im Ordner process-simulation-engine: .venv/bin/python <dieses Skript> [label=pfad ...]
Ergebnis: event_probe_nachfassen.csv (lang) und .md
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
K, CHUNK, WORKERS, THREADS, S = 8, 256, 4, 4, 60
N_TRAIN = int(os.environ.get("EVENT_N_TRAIN", 1500))
NAME = os.environ.get("EVENT_NAME", "event_probe_nachfassen")  # Ausgabedateien <NAME>.csv.gz / .md
CALL = "W_Call after offers"
DEC = (f"{CALL}|suspend", f"{CALL}|resume", "A_Complete|complete", "O_Sent (mail and online)|complete")
NEXT = (f"{CALL}|resume", f"{CALL}|ate_abort", "O_Create Offer|complete", "O_Cancelled|complete", f"{CALL}|suspend",
        "O_Sent (mail and online)|complete", "A_Cancelled|complete")
MODELS = {
    "ZZ-TF1 ep3": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep3.pkl",
    "ZZ-TF1 ep12": R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep12.pkl",
    "ZZ-TF1 final": M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl",
    "ZZ final": M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit.pkl",
    "T-Learner (ZZ-TF1)": M/"psp_model_durchlaufzeit_t_learner_zztf1.pkl",
    "T-Learner Suffix-Verlust + Kalibrierung (tlsvk)": M/"psp_model_durchlaufzeit_t_learner_svk_crn.pkl",
}
if len(sys.argv) > 1:
    MODELS = dict(a.split("=", 1) for a in sys.argv[1:])


def training_cases():
    from prescriptive.estimators.psp_model import PSPModel
    raw = pd.read_pickle(ROOT/"prescriptive/data/cache/bpic17_raw.pkl")
    raw["time:timestamp"] = raw["time:timestamp"].dt.tz_convert("UTC").dt.tz_localize(None)
    raw["concept:name"] = raw["concept:name"].astype(str).str.strip()
    test = set(map(str, PSPModel.load(str(M/"psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl")).test_cases))
    rows = []
    for case, part in raw.groupby("case:concept:name", sort=False):
        if str(case) in test:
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
        calls = [i for i in range(d+2, len(act)) if act[i] == CALL and life[i] == "start"] if option else []
        vals = [i for i in range(calls[0]+1, len(act)) if act[i] == "W_Validate application" and life[i] == "start"] if calls else []
        if not vals or vals[0]-(d+2) >= S:
            continue
        rows.append({"case": str(case), "option": option, "d": d, "call": calls[0], "val": vals[0], "events": events})
    frame = pd.DataFrame(rows)
    rng = np.random.default_rng(1)
    keep = np.concatenate([rng.choice(frame.index[frame.option == o].to_numpy(), min(N_TRAIN, int((frame.option == o).sum())), replace=False)
                           for o in ("extra", "senden")])
    return frame.loc[np.sort(keep)].reset_index(drop=True)


def run_net(model, net, rows):
    """Je Entscheidungs-Stelle der Phase: Fall, Option, aktuelles und echtes nächstes Event, vorhergesagte Wahrscheinlichkeiten (NEXT + Rest)."""
    import torch
    from prescriptive.estimators.psp_model import ACTIVITY
    names = [c[0] for c in net.data_set_categories[0]]
    ids = net.data_set_categories[0][names.index(ACTIVITY)][2]
    index = {label: number for label, number in ids.items()}
    want = [index.get(t) for t in NEXT]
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
        probs = None
        for k in range(K):
            torch.manual_seed(k)
            net.train()
            with torch.no_grad():
                pred = net(prefixes=[cats, nums], static_inputs=static, suffixes=[s_cats, s_nums], teacher_forcing_ratio=1.0, prefix_mask=mask)[0]
            net.eval()
            logits = pred[0][ACTIVITY+"_mean"].reshape(S, len(part), -1)
            std = torch.exp(0.5*torch.clamp(pred[0][ACTIVITY+"_var"].reshape(S, len(part), -1), min=-6.0, max=6.0))
            p = torch.softmax(logits + std*torch.randn_like(logits), dim=-1).numpy()
            probs = p if probs is None else probs + p
        probs /= K
        for i, r in enumerate(part.itertuples()):
            tok = [f"{str(e['concept:name'])}|{str(e['lifecycle:transition']).strip()}" for e in r.events]
            for pos in range(r.call, r.val):  # aktuelles Event an pos, Vorhersage des Events an pos+1 = Decoder-Schritt pos+1-(d+2)
                if tok[pos] not in DEC:
                    continue
                j = pos+1-(r.d+2)
                row = {"case": r.case, "option": r.option, "aktuell": tok[pos], "echt_naechstes": tok[pos+1]}
                for t, w in zip(NEXT, want):
                    row[f"p_{t}"] = float(probs[j, i, w]) if w is not None else np.nan
                    row[f"y_{t}"] = float(tok[pos+1] == t)
                out.append(row)
    return pd.DataFrame(out)


def evaluate(task):
    label, path = task
    import torch
    torch.set_num_threads(THREADS)
    from prescriptive.estimators.psp_model import PSPModel
    model = PSPModel.load(str(path))
    action = getattr(model, "aktion", None)
    frames = []
    for menge, file in (("test", "tf_probe_faelle.pkl"), ("training", "event_probe_training_faelle.pkl")):
        rows = pd.read_pickle(OUT/file)
        if action is None:
            res = run_net(model, model.net, rows)
        else:
            res = pd.concat([run_net(action, action.net, rows[rows.option == "extra"]), run_net(model, model.net, rows[rows.option == "senden"])],
                            ignore_index=True)
        res.insert(0, "menge", menge)
        res.insert(0, "modell", label)
        frames.append(res)
    print(f"{label} fertig", flush=True)
    return pd.concat(frames, ignore_index=True)


def main():
    if not (OUT/"event_probe_training_faelle.pkl").exists():
        training_cases().to_pickle(OUT/"event_probe_training_faelle.pkl")
    with ProcessPoolExecutor(WORKERS) as pool:
        frame = pd.concat(list(pool.map(evaluate, list(MODELS.items()))), ignore_index=True)
    frame.to_csv(OUT/f"{NAME}.csv.gz", index=False)
    lines = ["# Event-TF-Probe Nachfassen (2026-12-02)", "",
             "Unter TF 1 an jeder Entscheidungs-Stelle der Nachfass-Phase: mittlere vorhergesagte Wahrscheinlichkeit des nächsten Events (mit "
             "Logit-Rauschen wie beim Ziehen, 8 MC-Durchläufe) vs. echte Häufigkeit an denselben Stellen. Zellen: extra / senden / Differenz.", ""]
    for menge in ("training", "test"):
        part = frame[frame.menge == menge]
        n_cases = part.groupby("option").case.nunique().to_dict()
        lines += [f"## {menge} (Fälle extra {n_cases.get('extra', 0)}, senden {n_cases.get('senden', 0)})", ""]
        for current in DEC:
            sub = part[part.aktuell == current]
            if sub.empty:
                continue
            n = sub[sub.modell == sub.modell.iloc[0]].groupby("option").size().to_dict()
            lines += [f"### nach {current} (Stellen extra {n.get('extra', 0)}, senden {n.get('senden', 0)})", "",
                      "| nächstes Event | echt | " + " | ".join(MODELS) + " |", "|" + "---|"*(len(MODELS)+2)]
            first = sub[sub.modell == list(MODELS)[0]]
            for t in NEXT:
                ye, ys = first.loc[first.option == "extra", f"y_{t}"].mean(), first.loc[first.option == "senden", f"y_{t}"].mean()
                if max(ye, ys) < 0.01:
                    continue
                cells = [f"{ye:.3f} / {ys:.3f} / {ye-ys:+.3f}"]
                for label in MODELS:
                    m = sub[sub.modell == label]
                    pe, ps = m.loc[m.option == "extra", f"p_{t}"].mean(), m.loc[m.option == "senden", f"p_{t}"].mean()
                    cells.append(f"{pe:.3f} / {ps:.3f} / {pe-ps:+.3f}")
                lines.append(f"| {t} | " + " | ".join(cells) + " |")
            lines.append("")
    (OUT/f"{NAME}.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
