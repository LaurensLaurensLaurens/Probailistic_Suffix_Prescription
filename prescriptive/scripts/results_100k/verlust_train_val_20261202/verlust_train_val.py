"""2026-12-02 (Nutzer: „für ZZ-TF1 Trainings- und Validierungsverlust pro Epoche vergleichen, getrennt für Ereignis und Zeit – trifft das LSTM
die Zeiten der Trainingsfälle immer genauer, während seine Zeitprognosen auf neuen Fällen schlechter werden?“).

Der Trainer schreibt die Verluste je Ausgabe nur in einen stummen Writer; deshalb hier nachgerechnet auf den gespeicherten Checkpoints
(Ep. 3 / 6 / 9 / 12 / 15 = final). Drei Fallmengen:
- Training: Fälle, auf denen ZZ-TF1 trainiert wurde,
- Validierung: die Validierungsfälle des Trainers (15 : 80 des Trainingspools, nie trainiert),
- Test: test_cases (nie gesehen).
Training/Validierung werden wie in PSPModel.fit nachgebaut (np.random.seed(seed), EventLogLoader, EventLogSplitter mischt die Fälle);
geprüft wird der Nachbau an den Skalierern, die der Loader nur auf den Trainingsfällen anpasst (Mittel und Zahl der Zeilen müssen exakt
gleich sein wie im gespeicherten Modell).
Messung wie verlust_diagnose_20261117/verlust_je_ausgabe.py: je Fall ein zufälliger Schnitt (≥ 5 Events Prefix), Ziel = die nächsten L
echten Events, dieselben Fälle für alle Checkpoints. Zwei Modi (2. Argument):
- frei: net.eval() – das Modell nimmt dann IMMER den Validierungszweig (dropout_uncertainty_model.py forward, „validation“): frei laufend
  mit argmax-Rückkopplung, die TF-Quote wird ignoriert. Genau so rechnet der Trainer seinen Validierungsverlust (auch in TF1-Läufen).
- tf: net.train() + Teacher Forcing 1 – wie der Trainingsverlust (Dropout aktiv), Mittel über PASSES Dropout-Durchgänge je Fall.
Je Ausgabe: Aktivität (Kreuzentropie der Logits, Treffer), Fallzeit und Abstand (attenuiert mit Log-Varianz auf [−6, 6], MSE der
Standardwerte, MAE in Tagen). SE über Fälle.
Aufruf im Ordner process-simulation-engine: .venv/bin/python <dieses Skript> [Fälle je Menge] [frei|tf]"""
import os
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("PSP_CATALOG", str(ROOT/"prescriptive/data/catalog_neue_punkte_zuteilung_random.yaml"))
sys.path.insert(0, str(ROOT))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from prescriptive.estimators.psp_model import PSPModel, CASE, TIMESTAMP  # noqa: E402

OUT = Path(__file__).resolve().parent
N_CASES = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
MODE = sys.argv[2] if len(sys.argv) > 2 else "tf"
assert MODE in ("frei", "tf")
PASSES = 3 if MODE == "tf" else 1
L = 10
CHUNK = 250
R = ROOT/"prescriptive/scripts/results_100k"
FINAL = ROOT/"prescriptive/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
MODELS = {3: R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep3.pkl",
          6: R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep6.pkl",
          9: R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep9.pkl",
          12: R/"zaehler_zeit_tf1_20261117/modelle/psp_zztf1_ep12.pkl",
          15: FINAL}
SPLIT = OUT/"split_zztf1.pkl"


def split():
    """Trainings- und Validierungsfälle von ZZ-TF1 wie in PSPModel.fit; geprüft an den Skalierern."""
    if SPLIT.exists():
        return pickle.load(open(SPLIT, "rb"))
    from helpers.datasets import load_dataset
    from helpers.training import test_cases
    from preprocessing import preprocess
    from event_log_loader.new_event_log_loader_v2 import EventLogLoader
    model = PSPModel.load(str(FINAL))
    raw, _, _ = load_dataset("bpic17")
    log = preprocess("bpic17", raw)
    del raw
    held_out = test_cases(log)
    assert set(map(str, held_out)) == set(map(str, model.test_cases)), "test_cases weichen ab"
    train = log[~log[CASE].astype(str).isin(set(map(str, held_out)))]
    del log
    cases = np.sort(train[CASE].astype(str).unique())  # train_cases 0: alle Fälle (wie fit)
    train = train[train[CASE].astype(str).isin(set(cases))].sort_values([CASE, TIMESTAMP], kind="stable")
    np.random.seed(model.seed)
    torch.manual_seed(model.seed)
    loader = EventLogLoader(event_log_location=model.view(train), event_log_properties=model.properties())
    name = loader.event_log.case_name
    result = {"train": sorted(map(str, loader.train_df[name].unique())), "val": sorted(map(str, loader.val_df[name].unique())),
              "test": sorted(map(str, model.test_cases))}
    check = []
    for feature, encoder in model.encoder_decoder.continuous_encoders.items():
        rebuilt = loader.encoder_decoder.continuous_encoders[feature]
        check.append((feature, float(encoder.n_samples_seen_), float(rebuilt.n_samples_seen_), float(encoder.mean_[0]), float(rebuilt.mean_[0])))
    result["check"] = check
    ok = all(a == b and abs(c - d) <= 1e-9 * max(1.0, abs(c)) for _, a, b, c, d in check)
    print("Nachbau Split:", len(result["train"]), "Training,", len(result["val"]), "Validierung,", len(result["test"]), "Test; Skalierer gleich:", ok)
    for row in check:
        print("  ", row)
    if not ok:
        sys.exit("Split-Nachbau stimmt nicht mit dem Modell überein – Abbruch")
    pickle.dump(result, open(SPLIT, "wb"))
    return result


def cuts(raw, grouped, names, rng):
    """Je Fall ein zufälliger Schnitt: (Prefix, Prefix + L Events); nur Fälle mit ≥ L + 6 Events."""
    chosen = []
    for case in rng.permutation(names):
        part = grouped.get(case)
        if part is None or len(part) < L + 6:
            continue
        events = part.sort_values("time:timestamp", kind="stable").to_dict("records")
        cut = int(rng.integers(5, len(events) - L + 1))
        chosen.append((case, events[:cut], events[:cut + L]))
        if len(chosen) >= N_CASES:
            break
    return chosen


def measure(model, cases):
    """Je Fall die Verluste je Ausgabe (Mittel über die L Schritte und die Dropout-Durchgänge)."""
    runs = []
    for p in range(PASSES):
        torch.manual_seed(p)
        frame = measure_once(model, cases)
        runs.append(frame.set_index("fall"))
    return (sum(runs) / len(runs)).reset_index()


def measure_once(model, cases):
    net = model.net
    if MODE == "tf":
        net.train()
    else:
        net.eval()
    S = net.seq_len_pred
    cat_names = [c[0] for c in net.data_set_categories[0]]
    num_names = [c[0] for c in net.data_set_categories[1]]
    parts = []
    for start in range(0, len(cases), CHUNK):
        chunk = cases[start:start + CHUNK]
        prefixes = [model._encode(p) for _, p, _ in chunk]
        fulls = [model._encode(f) for _, _, f in chunk]
        cats, nums, static, mask = model._batch([(e[0], e[1], e[2], e[3]) for e in prefixes], 1)
        fcats, fnums, _, _ = model._batch([(e[0], e[1], e[2], e[3]) for e in fulls], 1)
        s_cats = [torch.cat([c[:, -L:], torch.zeros(c.shape[0], S - L, dtype=c.dtype)], dim=1) for c in fcats]
        s_nums = [torch.cat([x[:, -L:], torch.zeros(x.shape[0], S - L, dtype=x.dtype)], dim=1) for x in fnums]
        with torch.no_grad():
            predictions = net(prefixes=[cats, nums], static_inputs=static, suffixes=[s_cats, s_nums], teacher_forcing_ratio=1.0,
                              prefix_mask=mask)[0]
        n = len(chunk)
        frame = {"fall": [c for c, _, _ in chunk]}
        for key, value in predictions[0].items():
            if not key.endswith("_mean"):
                continue
            name = key[:-5]
            logits = value.reshape(S, n, -1)[:L]
            target = s_cats[cat_names.index(name)][:, :L].T.long()
            ce = torch.nn.functional.cross_entropy(logits.reshape(-1, logits.shape[-1]), target.reshape(-1), reduction="none").reshape(L, n)
            frame[f"{name}|CE"] = ce.mean(0).numpy()
            frame[f"{name}|Treffer"] = (logits.argmax(-1) == target).float().mean(0).numpy()
        for key, value in predictions[1].items():
            if not key.endswith("_mean"):
                continue
            name = key[:-5]
            mean = value.reshape(S, n)[:L]
            logvar = predictions[1][f"{name}_var"].reshape(S, n)[:L]
            target = s_nums[num_names.index(name)][:, :L].T.float()
            clamped = logvar.clamp(-6, 6)
            scale = model.encoder_decoder.continuous_encoders[name].scale_[0]
            frame[f"{name}|attenuiert"] = (0.5 * (torch.exp(-clamped) * (target - mean) ** 2 + clamped)).mean(0).numpy()
            frame[f"{name}|MSE"] = ((target - mean) ** 2).mean(0).numpy()
            frame[f"{name}|MAE Tage"] = ((target - mean).abs() * scale / 86400).mean(0).numpy()
            frame[f"{name}|Logvar"] = logvar.mean(0).numpy()
        parts.append(pd.DataFrame(frame))
    return pd.concat(parts, ignore_index=True)


def main():
    sets = split()
    raw = pd.read_pickle(ROOT/"prescriptive/data/cache/bpic17_raw.pkl")
    raw["time:timestamp"] = raw["time:timestamp"].dt.tz_convert("UTC").dt.tz_localize(None)
    raw["concept:name"] = raw["concept:name"].astype(str).str.strip()
    grouped = {str(c): p for c, p in raw.groupby("case:concept:name", sort=False)}
    rng = np.random.default_rng(0)
    chosen = {label: cuts(raw, grouped, sets[key], rng) for label, key in (("Training", "train"), ("Validierung", "val"), ("Test", "test"))}
    del raw
    print({k: len(v) for k, v in chosen.items()}, flush=True)
    rows = []
    for epoch, path in MODELS.items():
        model = PSPModel.load(str(path))
        torch.manual_seed(0)
        for label, cases in chosen.items():
            frame = measure(model, cases)
            frame.insert(0, "menge", label)
            frame.insert(0, "epoche", epoch)
            rows.append(frame)
        print(f"Ep. {epoch} fertig", flush=True)
        del model
    per_case = pd.concat(rows, ignore_index=True)
    per_case.to_csv(OUT/f"verlust_je_fall_{MODE}.csv", index=False)
    metrics = [c for c in per_case.columns if "|" in c]
    summary = per_case.groupby(["epoche", "menge"])[metrics].agg(["mean", "sem"])
    summary.to_csv(OUT/f"verlust_train_val_{MODE}.csv")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 50)
    print(per_case.groupby(["menge", "epoche"])[metrics].mean().T.round(4).to_string())


if __name__ == "__main__":
    main()
