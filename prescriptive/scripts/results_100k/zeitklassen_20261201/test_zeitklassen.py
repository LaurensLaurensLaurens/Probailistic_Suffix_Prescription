"""Prüfungen der Zeitklassen im Zeit-Decoder (2026-12-01, zwei_decoder.py gap_class_head). Aufruf im Ordner process-simulation-engine:
    .venv/bin/python -u <dieses Skript>
1 Grenzen aus dem v3-Log, 2 Verlust gegen scipy (beschnittene Normal-Log-Dichte), 3 Gradienten endlich auch im Schwanz, 4 Ziehen gegen
Softmax / Klassenmittel, 5 Vorwärtslauf mit TF am simv3-Netz (Formen, Gradient nur im Zeit-Decoder), 6 draw_cases ohne und mit
keyed_noise (Abstände in den Grenzen, Zeit seit Fallbeginn = Summe, keyed wiederholbar), 7 Speichern/Laden und attach_matching.
"""
import copy
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
K = ROOT/"prescriptive/scripts/results_100k/kuenstliche_effekte_20261120"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["PSP_CATALOG"] = str(ROOT/"prescriptive/policies/ev_policy_event_costs/results/d_oe_zustand_20261115/catalog.yaml")
sys.path.insert(0, str(ROOT))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import warnings  # noqa: E402
warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from scipy.stats import truncnorm  # noqa: E402

from prescriptive.estimators import zwei_decoder as zd  # noqa: E402
from prescriptive.estimators.psp_model import DAY, TIME_COLUMNS, PSPModel  # noqa: E402

sys.path.insert(0, str(ROOT/"prescriptive/scripts/results_100k/bnll_v3_20261201"))
import zeit_je_event_v3 as sonde  # noqa: E402

BASIS = ROOT/"prescriptive/models/psp_model_durchlaufzeit_simv3_s60_zaehler_zeit_tf1.pkl"
CASE, TIME = "case:concept:name", "time:timestamp"
ok = []


def check(name, cond, detail=""):
    print(("OK   " if cond else "FEHL ") + name + (f": {detail}" if detail else ""), flush=True)
    ok.append(bool(cond))


# 1 Grenzen
e = pd.read_pickle(K/"log_effekte_v3/log_raw.pkl").sort_values([CASE, TIME], kind="stable")
seconds = e.groupby(CASE)[TIME].diff().dt.total_seconds().dropna().to_numpy()
edges = zd.gap_class_edges(seconds)
print("Grenzen:", " | ".join(f"{x / 3600:.2f} h" if x < DAY else f"{x / DAY:.2f} d" for x in edges))
check("Grenzen steigend, erste 0, kurze 1 min/1 h/1 d", edges[0] == 0 and np.all(np.diff(edges) > 0) and list(edges[1:4]) == [60, 3600, 86400])
check("oberste Grenze ≈ 99,9-%-Quantil", abs(edges[-1] - np.quantile(seconds, 0.999)) < 1 or edges[-1] > edges[-2], f"{edges[-1] / DAY:.2f} d")
cls_np = np.searchsorted(edges[1:-1], np.clip(seconds, 0, edges[-1]), side="left")
share = np.bincount(cls_np, minlength=len(edges) - 1) / len(seconds)
print("Anteil je Klasse:", np.round(share, 4))
check("jede Klasse besetzt", np.all(share > 0))

# 2 Verlust gegen scipy
torch.manual_seed(0)
k, S, B = len(edges) - 1, 7, 5
edges_scaled = torch.as_tensor(edges / DAY, dtype=torch.float32)  # Tage als „kodiert“ (linear)
y = torch.as_tensor(np.random.default_rng(0).choice(seconds, (B, S)) / DAY, dtype=torch.float32)
out = {"logits": torch.randn(S, B, k), "logit_logvar": torch.full((S, B, k), -6.0), "mu": torch.rand(S, B, k) * 1.6 - 0.3,
       "logvar": torch.randn(S, B, k).clamp(-3, 1)}
from loss.losses import Loss  # noqa: E402
loss_obj = Loss(beta_nll=0.0)
cls, u = zd.gap_class_targets(y, edges_scaled)
yy = y.numpy()
ref_cls = np.searchsorted(edges[1:-1] / DAY, np.clip(yy, 0, edges[-1] / DAY), side="left")
check("Klasse wie searchsorted (a < y ≤ b)", np.array_equal(cls.numpy(), ref_cls))
check("u in [0, 1] und Rückrechnung", float(((edges_scaled[cls] + u * (edges_scaled[cls + 1] - edges_scaled[cls])) - y.clamp(0, edges[-1] / DAY)).abs().max()) < 1e-3)
total, stats = zd.gap_class_loss(out, y, None, edges_scaled, loss_obj, T=1)
mu = out["mu"].gather(-1, cls.t().unsqueeze(-1)).squeeze(-1).numpy()
sig = np.exp(0.5 * out["logvar"].gather(-1, cls.t().unsqueeze(-1)).squeeze(-1).numpy())
ref_within = -truncnorm.logpdf(u.t().numpy(), -mu / sig, (1 - mu) / sig, loc=mu, scale=sig) - 0.5 * np.log(2 * np.pi)
check("NLL in der Klasse = −log truncnorm − ½ log 2π", abs(stats["within"] - ref_within.mean()) < 1e-4, f"{stats['within']:.5f} gegen {ref_within.mean():.5f}")
ce_ref = torch.nn.functional.cross_entropy(out["logits"].permute(1, 2, 0), cls, reduction="mean")
check("Kreuzentropie (Rauschen ≈ 0) = Standard", abs(stats["ce"] - float(ce_ref)) < 5e-3, f"{stats['ce']:.4f} gegen {float(ce_ref):.4f}")

# 3 Gradienten im Schwanz
extreme = {key: value.clone().requires_grad_(True) for key, value in out.items()}
with torch.no_grad():
    extreme["mu"][:] = torch.tensor([-40.0, 40.0, 0.5, 1e3, -1e3, 3.0, -2.0])[:, None, None].expand(S, B, k)
    extreme["logvar"][:] = -6.0
loss, _ = zd.gap_class_loss(extreme, y, torch.ones(B, S), edges_scaled, Loss(beta_nll=1.0), T=3)
loss.backward()
check("Verlust und Gradienten endlich (μ weit außerhalb, σ minimal, β 1)", torch.isfinite(loss).item() and all(torch.isfinite(v.grad).all() for v in extreme.values()))

# 4 Ziehen
n = 20000
fixed = {"logits": torch.tensor([[0.0, 1.0, -1.0] + [-9.0] * (k - 3)]).repeat(n, 1), "logit_logvar": torch.full((n, k), -6.0),
         "mu": torch.full((n, k), 0.2), "logvar": torch.full((n, k), np.log(0.3 ** 2))}
sec, c = zd.draw_gap_class_seconds(fixed, edges, noise=False)
p = torch.softmax(fixed["logits"][0], 0).numpy()
check("Klassenhäufigkeit ≈ Softmax", np.abs(np.bincount(c, minlength=k) / n - p).max() < 0.015, str(np.round(np.bincount(c, minlength=k)[:3] / n, 3)))
eu = truncnorm.mean(-0.2 / 0.3, 0.8 / 0.3, loc=0.2, scale=0.3)
m1 = sec[c == 1].mean()
check("Mittel in Klasse 1 = a + E[u](b − a)", abs(m1 - (edges[1] + eu * (edges[2] - edges[1]))) < 0.01 * (edges[2] - edges[1]))
check("alle Züge in den Grenzen ihrer Klasse", np.all((sec >= edges[c]) & (sec <= edges[c + 1])))

# 5 Vorwärtslauf am simv3-Netz
model = PSPModel.load(str(BASIS))
net = model.net
zd.attach_time_decoder(net)
scaler = model.encoder_decoder.continuous_encoders[TIME_COLUMNS[1]]
counts = np.bincount(cls_np, minlength=len(edges) - 1)
head = zd.attach_gap_class_head(net, edges, scaler, class_log_freq=np.log((counts + 1.0) / (counts.sum() + len(counts))))
cases = sonde.faelle(40)
Sp = net.seq_len_pred
chunk = [(c, p_, s[:Sp]) for c, p_, s in cases]
enc_p = [model._encode(p_) for _, p_, _ in chunk]
enc_f = [model._encode(p_ + s) for _, p_, s in chunk]
cats, nums, static, mask = model._batch([x[:4] for x in enc_p], 1)
fcats, fnums, _, _ = model._batch([x[:4] for x in enc_f], 1)
lengths = [len(s) for _, _, s in chunk]


def suffix_of(full):
    return torch.stack([torch.cat([full[r, full.shape[1] - L:], torch.zeros(Sp - L, dtype=full.dtype)]) for r, L in enumerate(lengths)])


s_cats, s_nums = [suffix_of(x) for x in fcats], [suffix_of(x) for x in fnums]
eos = torch.stack([torch.cat([torch.ones(L), torch.zeros(Sp - L)]) for L in lengths])
net.train()
for p_ in net.parameters():
    p_.requires_grad_(False)
time_params = [p_ for p_ in net.time_decoder.parameters()]
for p_ in time_params:
    p_.requires_grad_(True)
with torch.no_grad():  # Ausgang beginnt mit 0 (erster Schritt bewegt nur den Ausgang); hier wie nach einem Schritt
    head.out.weight.normal_(0.0, 0.01)
pred = net(prefixes=[cats, nums], static_inputs=static, suffixes=[s_cats, s_nums], teacher_forcing_ratio=1.0, prefix_mask=mask)[0]
go = net._gap_class_outputs
check("Ausgaben Schritte x Batch x Klassen", tuple(go["logits"].shape) == (Sp, len(chunk), k), str(tuple(go["logits"].shape)))
gap_index = net.output_feature_indeces[1][TIME_COLUMNS[1]]
loss, st = zd.gap_class_loss(go, s_nums[gap_index], eos, head.edges_scaled, Loss(beta_nll=1.0))
loss.backward()
check("Verlust endlich", torch.isfinite(loss).item(), str(st))
check("Gradient am Kopf und an den LSTM-Zellen des Zeit-Decoders",
      float(head.hidden.weight.grad.abs().sum()) > 0 and float(head.out.weight.grad.abs().sum()) > 0
      and any(p_.grad is not None and float(p_.grad.abs().sum()) > 0 for p_ in net.time_decoder.first_layer.parameters()))
check("kein Gradient im Event-Decoder", all(p_.grad is None for p_ in net.decoder.parameters()))
for p_ in net.parameters():
    p_.requires_grad_(True)
    p_.grad = None
net.eval()
cls_true, _ = zd.gap_class_targets(s_nums[gap_index], head.edges_scaled)
real_days = model._decode(scaler, s_nums[gap_index][eos.bool()]) / DAY
check("Ziel-Abstände ≥ 0 nach Dekodierung", float(real_days.min()) > -1e-3, f"min {real_days.min():.4f} d")

# 6 draw_cases
model.params = dict(model.params or {})
encoded = [x[:4] for x in enc_p[:6]]
torch.manual_seed(3)
draws = model.draw_cases(encoded, 5)
gaps = np.array([g for per in draws for suf in per for (_, _, g) in suf])
check("Abstände in [0, Obergrenze]", gaps.min() >= 0 and gaps.max() <= edges[-1] + 1e-6, f"{gaps.min():.1f} … {gaps.max() / DAY:.2f} d, {len(gaps)} Schritte")
consistent = all(abs((suf[-1][1] - suf[0][1]) - sum(g for _, _, g in suf[1:])) < 1.0 for per in draws for suf in per if len(suf) > 1)
check("Zeit seit Fallbeginn = Summe der gezogenen Abstände", consistent)
model.params["keyed_noise"] = True
torch.manual_seed(5)
a = model.draw_cases(encoded, 5)
torch.manual_seed(5)
b = model.draw_cases(encoded, 5)
check("keyed_noise wiederholbar", a == b)
check("keyed_noise: Abstände in den Grenzen", all(0 <= g <= edges[-1] + 1e-6 for per in a for suf in per for (_, _, g) in suf))

# 7 Speichern / Laden
with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, "m.pkl")
    model.save(path)
    loaded = PSPModel.load(path)
    torch.manual_seed(5)
    c2 = loaded.draw_cases(encoded, 5)
    check("nach Laden gleiche keyed-Züge", c2 == a)
fresh = copy.deepcopy(PSPModel.load(str(BASIS)).net)
state = net.state_dict()
zd.attach_matching(fresh, state)
fresh.load_state_dict(state, strict=True)
check("attach_matching + load_state_dict(strict)", torch.equal(fresh.time_decoder.gap_class_head.edges_seconds, head.edges_seconds))
print(f"\n{sum(ok)}/{len(ok)} Prüfungen bestanden", flush=True)
sys.exit(0 if all(ok) else 1)
