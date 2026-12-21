"""Zeiten je Event unter Teacher Forcing (2026-12-01, Nutzer: „trenne simv3 auf zwei Decoder, mach β-NLL und sieh nach, wie gut die
Zeiten vorhergesagt werden“).

Fälle: Bank-Läufe im Simulator v3 (kuenstliche_effekte_20261120/online_konformanz/bank_seed*, nicht im Training), je Fall ein zufälliger
Schnitt; danach die echten Events mit Teacher Forcing 1 (der Zeitkopf bekommt wie im Training das echte Event des Schritts und die
echte Vorgeschichte). Je echtem Schritt: Event, echter Abstand davor, μ und σ des Abstandskopfs (bei zwei Decodern: Zeit-Decoder).

Maße (Tage):
  μ          Mittel des Kopfs; Fehler = μ − echt, MAE = |μ − echt|
  gezogen    Mittel des gezogenen Abstands max(0, μ + σ·z), wie draw_cases ihn ausgibt: μ·Φ(μ/σ) + σ·φ(μ/σ)
  Abdeckung  echter Abstand im 80-%-Intervall der bei 0 abgeschnittenen Normalverteilung (Soll 80 %)
  CRPS       der abgeschnittenen Normalverteilung, aus 64 Zügen je Schritt
  Event-Bedingung: Streuung der Event-Mittel (gewichtet mit Schritten) von μ bzw. echt; Korrelation der Event-Mittel
  Summe über den echten Pfad (nur Fälle, deren Rest ganz ins Fenster passt): Σ gezogen − Σ echt = Restzeitfehler OHNE Pfadfehler
Zeitklassen-Modelle (2026-12-01, zwei_decoder gap_class_head): μ = Mittel der Mischung (Klassenwahrscheinlichkeiten mit Logit-Rauschen wie beim
Ziehen, 16 Rauschzüge, × Mittel der beschnittenen Normalverteilung je Klasse), σ = SD von 64 Zügen; gezogen = μ (kein Abschneiden mehr);
Abdeckung = 10–90-%-Quantil der 64 Züge; CRPS aus denselben Zügen; dazu Klasse richtig (argmax) und P(echte Klasse), je Klasse in je_klasse_<name>.csv.
Aufruf im Ordner process-simulation-engine:
    .venv/bin/python -u <dieses Skript> [Fälle] name=modell.pkl [name=modell.pkl ...]
Ausgabe: schritte_<name>.csv.gz, je_event_<name>.csv, zeit_je_event.md (alle bisher gemessenen Modelle)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent/"sonde"
ROOT = Path(__file__).resolve().parents[4]
K = ROOT/"prescriptive/scripts/results_100k/kuenstliche_effekte_20261120"
SOURCE = ROOT/"prescriptive/policies/ev_policy_event_costs/results/d_oe_zustand_20261115"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["PSP_CATALOG"] = str(SOURCE/"catalog.yaml")
sys.path.insert(0, str(ROOT))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import warnings  # noqa: E402
warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from scipy.stats import norm  # noqa: E402

CASE, ACT, LC, TIME = "case:concept:name", "concept:name", "lifecycle:transition", "time:timestamp"
DAY = 86400.0
BATCH = 100
Z80 = norm.ppf(0.9)
torch.set_num_threads(int(os.environ.get("ZEIT_THREADS", "8")))


def token(e):
    return f"{str(e[ACT]).strip()}|{e.get(LC) or 'complete'}"


def faelle(n):
    alle = []
    for ordner in sorted((K/"online_konformanz").glob("bank_seed*")):
        e = pd.read_pickle(ordner/"events.pkl").sort_values([CASE, TIME], kind="stable")
        for case, t in e.groupby(CASE, sort=False):
            alle.append((f"{ordner.name}/{case}", t.reset_index(drop=True).to_dict("records")))
    rng = np.random.default_rng(0)
    wahl = rng.choice(len(alle), min(n, len(alle)), replace=False)
    out = []
    for j in sorted(wahl):
        name, events = alle[j]
        cut = int(rng.integers(1, len(events) - 1))  # mindestens ein Event im Prefix und eins im Suffix
        out.append((name, events[:cut], events[cut:]))
    return out


def klassen_schritte(net, model, chunk, lengths, s_nums):
    """Zeitklassen: je echtem Schritt (Fall, Schritt) Mischungsmittel, SD, Abdeckung, CRPS und Klassenkennzahlen aus net._gap_class_outputs."""
    from scipy.stats import truncnorm
    from prescriptive.estimators.zwei_decoder import gap_class_targets
    head = net.time_decoder.gap_class_head
    out = {k: v.detach().double() for k, v in net._gap_class_outputs.items()}  # Schritte x Batch x K
    edges = head.edges_seconds.numpy() / DAY
    S, B, K = out["logits"].shape
    gap_index = net.output_feature_indeces[1][TIME_COLUMNS_GAP]
    echte_klasse, _ = gap_class_targets(s_nums[gap_index].double(), head.edges_scaled.double())
    sel = [(k, r) for r in range(B) for k in range(lengths[r])]
    ks, rs = np.array([a for a, _ in sel]), np.array([b for _, b in sel])
    logits, lv = out["logits"][ks, rs], out["logit_logvar"][ks, rs].clamp(-6, 6)
    g = torch.Generator().manual_seed(1)
    if model._evaluator().use_variance_cat:
        rausch = torch.randn((16,) + tuple(logits.shape), generator=g, dtype=torch.float64)
        p = torch.softmax(logits.unsqueeze(0) + torch.exp(0.5 * lv).unsqueeze(0) * rausch, dim=-1).mean(0).numpy()
    else:
        p = torch.softmax(logits, dim=-1).numpy()
    mu = out["mu"][ks, rs].numpy()
    sig = np.exp(0.5 * out["logvar"][ks, rs].clamp(-6, 6).numpy())
    a_, b_ = -mu / sig, (1 - mu) / sig
    with np.errstate(all="ignore"):
        eu = truncnorm.mean(a_, b_, loc=mu, scale=sig)
    eu = np.clip(np.where(np.isfinite(eu), eu, np.clip(mu, 0, 1)), 0, 1)
    breite = np.diff(edges)
    mittel = (p * (edges[:-1] + eu * breite)).sum(1)
    rng = np.random.default_rng(2)
    n, Z = len(sel), 64
    kum = np.cumsum(p, 1)
    c = (rng.random((n, Z, 1)) > kum[:, None, :]).sum(-1).clip(0, K - 1)
    rows = np.arange(n)[:, None]
    with np.errstate(all="ignore"):
        z = truncnorm.ppf(rng.random((n, Z)), a_[rows, c], b_[rows, c])
    u = np.clip(np.where(np.isfinite(z), mu[rows, c] + sig[rows, c] * z, np.clip(mu[rows, c], 0, 1)), 0, 1)
    x = edges[c] + u * breite[c]
    kl = echte_klasse.t().numpy()[ks, rs]
    return {"ks": ks, "rs": rs, "mu": mittel, "sigma": x.std(1), "gezogen": mittel, "x": x, "klasse": kl,
            "p_klasse": p[np.arange(n), kl], "klasse_argmax": p.argmax(1), "p": p, "eu": eu}


TIME_COLUMNS_GAP = "event_elapsed_time"


def teacher_forced(model, cases):
    net = model.net
    S = net.seq_len_pred
    gap_scaler = model.encoder_decoder.continuous_encoders["event_elapsed_time"]
    names = model._evaluator().inverted_suffix_categories[0]
    from prescriptive.estimators.psp_model import PSPModel
    rows = []
    for b in range(0, len(cases), BATCH):
        chunk = cases[b:b + BATCH]
        chunk = [(c, p, s[:S]) for c, p, s in chunk]
        enc_p = [model._encode(p) for _, p, _ in chunk]
        enc_f = [model._encode(p + s) for _, p, s in chunk]
        cats, nums, static, mask = model._batch([e[:4] for e in enc_p], 1)
        fcats, fnums, _, _ = model._batch([e[:4] for e in enc_f], 1)
        lengths = [len(s) for _, _, s in chunk]

        def suffix_of(full):
            return torch.stack([torch.cat([full[r, full.shape[1] - L:], torch.zeros(S - L, dtype=full.dtype)]) for r, L in enumerate(lengths)])
        s_cats = [suffix_of(c) for c in fcats]
        s_nums = [suffix_of(x) for x in fnums]
        net.train()  # MC-Dropout-Maske wie beim Ziehen, eine Maske je Batch
        torch.manual_seed(0)
        try:
            with torch.no_grad():
                pred = net(prefixes=[cats, nums], static_inputs=static, suffixes=[s_cats, s_nums], teacher_forcing_ratio=1.0,
                           prefix_mask=mask)[0]
        finally:
            net.eval()
        B = len(chunk)
        mu = PSPModel._decode(gap_scaler, pred[1]["event_elapsed_time_mean"].reshape(S, B)).reshape(S, B) / DAY
        lv = pred[1]["event_elapsed_time_var"].reshape(S, B).numpy()
        sigma = np.exp(0.5 * np.clip(lv, -6, 6)) * gap_scaler.scale_[0] / DAY
        target_ids = s_cats[0].T.numpy()
        klassen = None
        if getattr(net, "_gap_class_outputs", None) is not None:  # Zeitklassen-Modell
            klassen = klassen_schritte(net, model, chunk, lengths, s_nums)
            platz = {(int(k), int(r)): i for i, (k, r) in enumerate(zip(klassen["ks"], klassen["rs"]))}
        for r, (case, prefix, suffix) in enumerate(chunk):
            vorher = pd.Timestamp(prefix[-1][TIME])
            for k, e in enumerate(suffix):
                tok = token(e)
                if str(names.get(int(target_ids[k, r]))) != tok:
                    raise RuntimeError(f"Ausrichtung falsch: {names.get(int(target_ids[k, r]))} statt {tok}")
                jetzt = pd.Timestamp(e[TIME])
                echt = (jetzt - vorher).total_seconds() / DAY
                zeile = {"fall": case, "schritt": k, "event": tok, "echt": echt, "mu": float(mu[k, r]), "sigma": float(sigma[k, r])}
                if klassen is not None:
                    i = platz[(k, r)]
                    x = klassen["x"][i]
                    lo, hi = np.quantile(x, [0.1, 0.9])
                    zeile.update({"mu": float(klassen["mu"][i]), "sigma": float(klassen["sigma"][i]), "gezogen": float(klassen["gezogen"][i]),
                                  "abgedeckt": float(lo <= echt <= hi),
                                  "crps": float(np.abs(x - echt).mean() - 0.5 * np.abs(x[:, None] - x[None, :]).mean()),
                                  "klasse": int(klassen["klasse"][i]), "p_klasse": float(klassen["p_klasse"][i]),
                                  "klasse_richtig": float(klassen["klasse_argmax"][i] == klassen["klasse"][i]),
                                  **{f"p{j}": float(v) for j, v in enumerate(klassen["p"][i])}})
                rows.append(zeile)
                vorher = jetzt
        print(f"  {min(b + BATCH, len(cases))}/{len(cases)} Fälle", flush=True)
    return pd.DataFrame(rows)


def kennzahlen(frame, vollstaendig):
    mu, s, y = frame["mu"].to_numpy(), np.maximum(frame["sigma"].to_numpy(), 1e-9), frame["echt"].to_numpy()
    if "klasse" not in frame:  # Normalkopf: bei 0 abgeschnitten wie draw_cases (Zeitklassen: schon aus den Zügen gerechnet)
        a = mu / s
        frame["gezogen"] = mu * norm.cdf(a) + s * norm.pdf(a)
        lo, hi = np.maximum(mu - Z80 * s, 0.0), np.maximum(mu + Z80 * s, 0.0)
        frame["abgedeckt"] = ((y >= lo) & (y <= hi)).astype(float)
        rng = np.random.default_rng(1)
        crps = np.empty(len(mu))
        for a0 in range(0, len(mu), 4000):
            sl = slice(a0, a0 + 4000)
            x = np.maximum(mu[sl, None] + s[sl, None] * rng.standard_normal((len(mu[sl]), 64)), 0.0)
            crps[sl] = np.abs(x - y[sl, None]).mean(1) - 0.5 * np.abs(x[:, :, None] - x[:, None, :]).mean((1, 2))
        frame["crps"] = crps
    gesamt = {"Schritte": len(frame), "μ Fehler": (frame["mu"] - frame["echt"]).mean(), "μ MAE": (frame["mu"] - frame["echt"]).abs().mean(),
              "gezogen Fehler": (frame["gezogen"] - frame["echt"]).mean(), "Abdeckung 80 %": frame["abgedeckt"].mean(),
              "CRPS": frame["crps"].mean(), "σ Median": frame["sigma"].median()}
    je = frame.groupby("event").agg(n=("echt", "size"), echt=("echt", "mean"), echt_median=("echt", "median"), mu=("mu", "mean"),
                                    mae=("mu", lambda v: (v - frame.loc[v.index, "echt"]).abs().mean()), sigma=("sigma", "mean"),
                                    gezogen=("gezogen", "mean"), abdeckung=("abgedeckt", "mean"), crps=("crps", "mean"))
    je = je[je["n"] >= int(os.environ.get("ZEIT_MIN_N", "100"))].sort_values("echt", ascending=False)
    w = je["n"].to_numpy()

    def streuung(v):
        return float(np.sqrt(np.average((v - np.average(v, weights=w)) ** 2, weights=w)))
    gesamt["Streuung Event-Mittel echt"] = streuung(je["echt"].to_numpy())
    gesamt["Streuung Event-Mittel μ"] = streuung(je["mu"].to_numpy())
    gesamt["Korrelation Event-Mittel"] = float(np.corrcoef(je["echt"], je["mu"])[0, 1])
    summen = frame[frame["fall"].isin(vollstaendig)].groupby("fall")[["echt", "mu", "gezogen"]].sum()
    gesamt["Fälle Summe"] = len(summen)
    gesamt["Σ echt Mittel"] = summen["echt"].mean()
    gesamt["Σ μ Fehler"] = (summen["mu"] - summen["echt"]).mean()
    gesamt["Σ gezogen Fehler"] = (summen["gezogen"] - summen["echt"]).mean()
    gesamt["Σ gezogen MAE"] = (summen["gezogen"] - summen["echt"]).abs().mean()
    if "klasse" in frame:
        gesamt["Klasse richtig (argmax)"] = frame["klasse_richtig"].mean()
        gesamt["P(echte Klasse) Mittel"] = frame["p_klasse"].mean()
    return gesamt, je


def je_klasse(frame, edges_days):
    """Zeitklassen: je Klasse echter Anteil gegen mittlere vorhergesagte Wahrscheinlichkeit, echtes Mittel in der Klasse."""
    K = len(edges_days) - 1
    zeilen = []
    for j in range(K):
        drin = frame["klasse"] == j
        zeilen.append({"klasse": f"{edges_days[j]:.4g}–{edges_days[j + 1]:.4g} d", "Anteil echt": drin.mean(), "P vorhergesagt": frame[f"p{j}"].mean(),
                       "echt Mittel in Klasse": frame.loc[drin, "echt"].mean(), "n": int(drin.sum())})
    return pd.DataFrame(zeilen).set_index("klasse")


def md(df):
    """Markdown-Tabelle ohne tabulate (nicht in der venv)."""
    kopf = [str(df.index.name or "")] + [str(c) for c in df.columns]
    zeilen = ["| " + " | ".join(kopf) + " |", "|" + "|".join("---" for _ in kopf) + "|"]
    for i, r in df.iterrows():
        zeilen.append("| " + " | ".join([str(i)] + [f"{v:.3f}" if isinstance(v, float) else str(v) for v in r]) + " |")
    return "\n".join(zeilen)


def bericht():
    gesamt = {p.stem.removeprefix("gesamt_"): pd.read_csv(p, index_col=0).iloc[:, 0] for p in sorted(HERE.glob("gesamt_*.csv"))}
    if not gesamt:
        return
    g = pd.DataFrame(gesamt)
    zeilen = ["# Zeiten je Event unter Teacher Forcing (Simulator v3, Bank-Fälle)", "",
              "Echte Vorgeschichte und echtes Event je Schritt; nur der Abstand davor wird vorhergesagt. „gezogen“ = Mittel von max(0, μ + σz),",
              "so wie draw_cases ihn ausgibt. Σ = Summe über den echten Pfad (Restzeitfehler ohne Pfadfehler). Werte in Tagen.", "",
              md(g.round(3)), ""]
    for name in g.columns:
        je = pd.read_csv(HERE/f"je_event_{name}.csv", index_col=0)
        zeilen += [f"## {name}: Events mit dem längsten echten Abstand", "", md(je.head(12).round(2)), ""]
        if (HERE/f"je_klasse_{name}.csv").exists():
            zeilen += [f"## {name}: je Zeitklasse", "", md(pd.read_csv(HERE/f"je_klasse_{name}.csv", index_col=0).round(4)), ""]
    (HERE/"zeit_je_event.md").write_text("\n".join(zeilen))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 and "=" not in sys.argv[1] else 1500
    modelle = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    from prescriptive.estimators.psp_model import PSPModel
    cases = faelle(n)
    for name, pfad in modelle.items():
        print(f"{name}: {pfad}", flush=True)
        m = PSPModel.load(pfad)
        S = m.net.seq_len_pred
        vollstaendig = {c for c, _, s in cases if len(s) <= S}
        frame = teacher_forced(m, cases)
        gesamt, je = kennzahlen(frame, vollstaendig)
        if "klasse" in frame:
            edges_days = m.net.time_decoder.gap_class_head.edges_seconds.numpy() / DAY
            je_klasse(frame, edges_days).to_csv(HERE/f"je_klasse_{name}.csv")
            print(je_klasse(frame, edges_days).round(4).to_string(), flush=True)
        frame.to_csv(HERE/f"schritte_{name}.csv.gz", index=False)
        je.to_csv(HERE/f"je_event_{name}.csv")
        pd.Series(gesamt, name=name).to_csv(HERE/f"gesamt_{name}.csv")
        print(pd.Series(gesamt).round(3).to_string(), flush=True)
    bericht()
