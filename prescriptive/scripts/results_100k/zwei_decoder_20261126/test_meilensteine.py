"""Prüfungen Meilenstein-Verlust (2026-11-27, Nutzer: „okay“ zu „Zeitverlust je Meilenstein“).

Netz von ZZ-TF1 (last.pt) mit Zeit-Decoder-Kopie, 64 Referenzproben, CPU.
M1  Restzeiten mit Meilensteinen bitgenau wie ohne (die Buchführung verbraucht keine Zufallszahlen)
M2  gezogene Tage bis zum ersten Auftreten stimmen mit einer Nachrechnung aus der Spur (Event, Zeit, beendet je Schritt) überein
M3  milestone_crps = fairer CRPS je Paar, unabhängig mit numpy nachgerechnet (nur Paare mit echtem Auftreten und ≥ 2 Ziehungen)
M4  Gradient des Meilenstein-CRPS nur im Zeit-Decoder
M5  echte Ziele (_milestone_targets) für die 64 Referenzproben stimmen mit einer unabhängigen Rechnung aus dem Log überein
M6  Trainerschritt time_only mit Suffix- und Meilenstein-Verlust: endlich, Paare gezählt, Encoder und Event-Decoder unverändert
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python <dieses Skript>
"""
import copy
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("tsv", HERE/"test_suffixverlust.py")
tsv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tsv)
tzd = tsv.tzd
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from prescriptive.estimators import psp_model as pm  # noqa: E402
from prescriptive.estimators import zwei_decoder as zd  # noqa: E402

ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def fair_crps(x, y):
    x = np.asarray(x, float)
    n = len(x)
    return np.abs(x - y).mean() - np.abs(x[:, None] - x[None, :]).sum() / (2 * n * (n - 1))


def main():
    torch.set_num_threads(4)
    psp = tzd.PSPModel.load(str(tzd.ZZ))
    split = int(psp.reference.min_suffix_size)
    daten = tzd.batch(psp, split)
    basis = tzd.PSPModel._load_net(str(tzd.ZZ_CKPT))
    s = tsv.einstellungen(psp)
    ref = psp.reference
    names = [entry[0] for entry in ref.all_categories[0]]
    ids = ref.all_categories[0][names.index(pm.ACTIVITY)][2]
    acts = sorted({str(label).split("|")[0] for label in ids if label != "EOS"})
    token_act = [-1] * (max(ids.values()) + 1)
    for label, number in ids.items():
        if label != "EOS":
            token_act[number] = acts.index(str(label).split("|")[0])
    sm = {**s, "milestones": True, "n_activities": len(acts), "activity_of_token": token_act}
    rows = slice(0, 16)
    prefixes = [[t[rows] for t in daten["prefixes"][0]], [t[rows] for t in daten["prefixes"][1]]]
    static = None if daten["static_inputs"] is None else tuple(t[rows] for t in daten["static_inputs"])
    mask = daten["prefix_mask"][rows]

    # M1 / M2
    n = zd.attach_time_decoder(copy.deepcopy(basis)).train()
    torch.manual_seed(21)
    ohne = zd.two_decoder_sequence_draws(n, prefixes, static, mask, s)
    torch.manual_seed(21)
    mit, first, spur = zd.two_decoder_sequence_draws(n, prefixes, static, mask, sm, trace=True)
    pruefe("M1 Restzeiten mit Meilensteinen bitgenau wie ohne", torch.equal(ohne.detach(), mit.detach()))
    rows_n = first.shape[0] * first.shape[1]
    erwartet = np.full((rows_n, len(acts)), np.nan)
    for event, total, done in spur:
        for r in range(rows_n):
            e = int(event[r])
            if bool(done[r]) or e >= len(token_act) or token_act[e] < 0:
                continue
            a = token_act[e]
            if np.isnan(erwartet[r, a]):
                erwartet[r, a] = float(total[r])
    got = first.detach().reshape(rows_n, -1).numpy()
    gleich = np.array_equal(np.isnan(got), np.isnan(erwartet)) and np.allclose(got[~np.isnan(got)], erwartet[~np.isnan(erwartet)])
    pruefe("M2 Tage bis zum ersten Auftreten wie aus der Spur nachgerechnet", gleich,
           f"{int((~np.isnan(got)).sum())} Einträge, je Ziehung im Mittel {(~np.isnan(got)).sum(axis=1).mean():.1f} Aktivitäten")

    # M3
    torch.manual_seed(3)
    f = torch.rand(4, 6, 5) * 20
    f[torch.rand(4, 6, 5) < 0.4] = float("nan")
    real = torch.rand(4, 5) * 20
    real[0, 1] = -1.0
    value, pairs = zd.milestone_crps(f, real)
    ref_vals = []
    for p_ in range(4):
        for a in range(5):
            x = f[p_, :, a].numpy()
            x = x[~np.isnan(x)]
            if real[p_, a] >= 0 and len(x) >= 2:
                ref_vals.append(fair_crps(x, float(real[p_, a])))
    pruefe("M3 milestone_crps = fairer CRPS je Paar", pairs == len(ref_vals) and abs(float(value) - np.mean(ref_vals)) < 1e-5,
           f"{pairs} Paare, {float(value):.4f} / {np.mean(ref_vals):.4f}")

    # M4
    n = zd.attach_time_decoder(copy.deepcopy(basis)).train()
    for p_ in n.parameters():
        p_.requires_grad_(True)
        p_.grad = None
    torch.manual_seed(22)
    _, first = zd.two_decoder_sequence_draws(n, prefixes, static, mask, sm)
    real = torch.full((first.shape[0], len(acts)), 5.0)
    zd.milestone_crps(first, real)[0].backward()
    def hat(prefix):
        return [p_.grad is not None and float(p_.grad.abs().sum()) > 0 for name, p_ in n.named_parameters() if name.startswith(prefix)]
    pruefe("M4 Gradient nur im Zeit-Decoder", any(hat("time_decoder.")) and not any(hat("encoder.")) and not any(hat("decoder.")))

    # M5: echte Ziele gegen eine unabhängige Rechnung
    from prescriptive.helpers.datasets import load_dataset
    from preprocessing import preprocess
    raw, _, _ = load_dataset("bpic17")
    log = preprocess("bpic17", raw)
    tensor, acts2, token_act2 = psp._milestone_targets(ref, log)
    cases = [str(c) for c in ref.case_ids]
    nums = [entry[0] for entry in ref.all_categories[1]]
    last = ref.encoder_decoder.window_size - ref.encoder_decoder.min_suffix_size - 1
    elapsed = psp._decode(ref.encoder_decoder.continuous_encoders[pm.TIME_COLUMNS[0]], ref.continuous_tensors[nums.index(pm.TIME_COLUMNS[0])][:, last])
    fehler, auftreten = 0, 0
    for i, case in enumerate(cases):
        part = log[log[pm.CASE].astype(str) == case].sort_values(pm.TIMESTAMP, kind="stable")
        t = (pd.to_datetime(part[pm.TIMESTAMP]) - pd.to_datetime(part[pm.TIMESTAMP]).iloc[0]).dt.total_seconds().to_numpy()
        a = part[pm.ACTIVITY].astype(str).str.strip().to_numpy()
        after = t > elapsed[i] + 1.0
        for k, name in enumerate(acts2):
            hit = np.flatnonzero(after & (a == name))
            want = (t[hit[0]] - elapsed[i]) / pm.DAY if len(hit) else -1.0
            auftreten += want >= 0
            fehler += abs(float(tensor[i, k]) - want) > 1e-3
    pruefe("M5 echte Ziele wie unabhängig aus dem Log gerechnet", fehler == 0 and acts2 == acts and token_act2 == token_act,
           f"{len(cases)} Proben × {len(acts2)} Aktivitäten, {auftreten} Auftreten, {fehler} Abweichungen")

    # M6: Trainerschritt
    from trainer.trainer import Trainer
    ziel = torch.full_like(daten["prefixes"][1][0], 12.0)
    ms = torch.full_like(daten["prefixes"][1][0], -1.0)
    ms[:, :len(acts)] = 4.0
    d = {"prefixes": [daten["prefixes"][0], daten["prefixes"][1] + [ziel, ms]],
         "suffixes": [daten["suffixes"][0], daten["suffixes"][1] + [ziel[:, :split], ms[:, :split]]]}
    n = zd.attach_time_decoder(copy.deepcopy(basis)).train()
    vorher = {k: v.detach().clone() for k, v in n.state_dict().items()}
    groups, (event, zeit) = zd.two_decoder_groups(n, 1e-3, "time_only")
    tr = object.__new__(zd.two_decoder_trainer(Trainer, event, zeit, sequence=sm))
    tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, tzd.Loss(beta_nll=0.0)
    tr.gn_weights = torch.ones(3)
    tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
    tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-3, weight_decay=0)
    torch.manual_seed(9)
    _, total = tr.train_epoch_gradnorm(d["prefixes"], d["suffixes"], eos_paddings=daten["eos"], prefix_mask=daten["prefix_mask"],
                                       static_inputs=daten["static_inputs"])
    nachher = n.state_dict()
    enc = [k for k in vorher if k.startswith(("encoder.", "embeddings_enc", "embeddings_static_enc", "decoder."))]
    tim = [k for k in vorher if k.startswith("time_decoder.")]
    st = tr.sequence_stats
    pruefe("M6 Trainerschritt mit Meilensteinen: endlich, Paare gezählt, nur Zeit-Decoder geändert",
           bool(torch.isfinite(total)) and st["paare"] > 0 and all(torch.equal(vorher[k], nachher[k]) for k in enc)
           and any(not torch.equal(vorher[k], nachher[k]) for k in tim),
           f"Restzeit-CRPS {st['crps']:.2f} d, Meilenstein-CRPS {st['meilensteine']:.2f} d, {st['paare']} Paare")
    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
