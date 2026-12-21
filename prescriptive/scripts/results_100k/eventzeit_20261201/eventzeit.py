"""Event-Bedingung der Zeitköpfe (2026-12-01, Nutzer: „zieht der Zeit-Decoder in Abhängigkeit vom Event-Decoder?“).

Nur Gewichte, kein Ziehen: Bei time_on_event ist der Abstand vor dem Event des Schritts t
    μ = Kopf(h_t) + emb(Event_t)·w_μ + b_μ,   log σ² = Kopf'(h_t) + emb(Event_t)·w_σ + b_σ,
wobei h_t (Zeit-Decoder) nur die Events bis t−1 kennt. Der Event-Anteil ist also das Einzige, womit das gezogene Event
seinen eigenen Abstand verschiebt. Hier je Event: Versatz von μ (Tage) und σ-Faktor exp(½·Versatz log σ²), daneben der
wahre Abstand vor dem Event im 4-fachen v3-Log. Aufruf im Ordner process-simulation-engine:
    .venv/bin/python <dieses Skript> [modell.pkl ...]   (Standard v3zsg; Ausgabe eventzeit_<name>.csv/.md hier)
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from prescriptive.estimators.psp_model import PSPModel  # noqa: E402

LOG = ROOT/"prescriptive/scripts/results_100k/kuenstliche_effekte_20261120/log_effekte_v3_x4/log_raw.pkl"


def wahre_abstaende():
    log = pd.read_pickle(LOG).sort_values(["case:concept:name", "time:timestamp"], kind="stable")
    tok = log["concept:name"].astype(str) + "|" + log["lifecycle:transition"].astype(str)
    gap = pd.to_datetime(log["time:timestamp"]).groupby(log["case:concept:name"]).diff().dt.total_seconds() / 86400
    return pd.DataFrame({"tok": tok, "gap": gap}).dropna().groupby("tok")["gap"].agg(["count", "mean", "median", "std"])


def versaetze(pfad):
    m = PSPModel.load(str(pfad))
    ed = m.encoder_decoder
    cats = list(ed.categorical_encoders["concept:name"].categories_[0])
    dec = m.net.time_decoder if getattr(m.net, "time_decoder", None) is not None else m.net.decoder
    if getattr(dec, "num_event_offsets", None) is not None:
        print("Hinweis: Modell hat eigene Versätze je Event (time_event_head) – hier nicht mitgerechnet")
    scale = ed.continuous_encoders["event_elapsed_time"].scale_[0] / 86400
    with torch.no_grad():
        E = dec.num_condition_embedding.weight
        w = dec.num_condition_weights
        mu = (E @ w["event_elapsed_time_mean_w"].t() + w["event_elapsed_time_mean_b"]).squeeze(1).numpy() * scale
        lv = (E @ w["event_elapsed_time_var_w"].t() + w["event_elapsed_time_var_b"]).squeeze(1).numpy()
    if len(cats) != E.shape[0] - 1:
        raise ValueError(f"Vokabular {len(cats)} passt nicht zu {E.shape[0]} Embedding-Zeilen")
    return pd.DataFrame({"mu_versatz_d": mu, "sigma_faktor": np.exp(0.5 * lv)}, index=["<pad>"] + cats)


if __name__ == "__main__":
    modelle = sys.argv[1:] or [str(ROOT/"prescriptive/models/psp_model_durchlaufzeit_simv3_zaehler_zeit_tf1_v3zsg.pkl")]
    wahr = wahre_abstaende()
    for pfad in modelle:
        name = Path(pfad).stem.replace("psp_model_durchlaufzeit_", "")
        t = wahr.join(versaetze(pfad), how="left")
        t = t[t["count"] > 1000].sort_values("mean", ascending=False)
        t.round(4).to_csv(HERE/f"eventzeit_{name}.csv")
        w = np.average((t["mean"] - np.average(t["mean"], weights=t["count"]))**2, weights=t["count"]) ** 0.5
        zeilen = [f"# Event-Bedingung der Zeitköpfe: {name}", "",
                  f"SD der wahren Abstands-Mittel über Events (gewichtet) {w:.2f} d; SD des Mittel-Versatzes im Modell "
                  f"{t['mu_versatz_d'].std():.3f} d; σ-Faktor {t['sigma_faktor'].min():.2f} … {t['sigma_faktor'].max():.2f}.",
                  f"Korrelation wahres Mittel ~ Mittel-Versatz {np.corrcoef(t['mean'], t['mu_versatz_d'])[0, 1]:.2f}; "
                  f"log wahre SD ~ log σ-Faktor {np.corrcoef(np.log(t['std'].clip(lower=1e-4)), np.log(t['sigma_faktor']))[0, 1]:.2f}.",
                  "", "```", t.round(3).to_string(), "```"]
        (HERE/f"eventzeit_{name}.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
        print("\n".join(zeilen[:4]))
