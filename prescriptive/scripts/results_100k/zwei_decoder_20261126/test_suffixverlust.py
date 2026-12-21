"""Prüfungen Suffix-Verlust nur auf dem Zeit-Decoder (2026-11-26, Nutzer: „Probiere das schon mal“).

Netz von ZZ-TF1 (last.pt), 64 Referenzproben, CPU.
S1  mit festen Dropout-Masken (Masken = 1, kein Zufall in den Zellen): two_decoder_sequence_draws mit Zeit-Decoder-Kopie zieht
    bitgenau dieselben Restzeiten wie psp_model._sequence_draws am Ausgangsnetz (gleiche Zufallsfolge für Events und Zeiten)
S2  Gradient des CRPS erreicht nur den Zeit-Decoder (LSTM und Zeitköpfe), nicht Encoder und Event-Decoder
S3  ein Trainerschritt mit und ohne Suffix-Verlust (gleiche Saat): Encoder und Event-Decoder danach bitgenau gleich, Zeit-Decoder verschieden;
    Statistik des Suffix-Verlusts geschrieben; Verluste endlich
S4  Kalibrierung wird abgelehnt\nS5  time_only: nur der Zeit-Decoder lernt
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python <dieses Skript>
"""
import copy
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("tzd", HERE/"test_zwei_decoder.py")
tzd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tzd)  # Pfade, PSPModel, zd, Loss, batch(), pruefe-Liste
import torch  # noqa: E402
from prescriptive.estimators import psp_model as pm  # noqa: E402
from prescriptive.estimators import zwei_decoder as zd  # noqa: E402
from model.dropout_uncertainty_enc_dec_LSTM import dropout_uncertainty_LSTM_cell as cell  # noqa: E402

ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def einstellungen(psp):
    ref = psp.reference
    names = [entry[0] for entry in ref.all_categories[0]]
    scaler = psp.encoder_decoder.continuous_encoders[pm.TIME_COLUMNS[1]]
    return {**pm.SEQUENCE, "draws": 8, "batch": 16, "max_steps": 40,
            "eos_id": int(ref.all_categories[0][names.index(pm.ACTIVITY)][2]["EOS"]),
            "window": int(psp.encoder_decoder.window_size), "suffix": int(psp.encoder_decoder.min_suffix_size),
            "gap_mean": float(scaler.mean_[0]), "gap_scale": float(scaler.scale_[0])}


def ohne_zufall_in_masken():
    original = cell.DropoutUncertaintyLSTMCell._mc_dropout_sample_mask if hasattr(cell, "DropoutUncertaintyLSTMCell") else None
    klasse = next(v for v in vars(cell).values() if isinstance(v, type) and hasattr(v, "_mc_dropout_sample_mask"))
    original = klasse._mc_dropout_sample_mask

    def fest(self, B, device):
        zx = [torch.ones(B, self.input_size, device=device) for _ in range(4)]
        zh = [torch.ones(B, self.hidden_size, device=device) for _ in range(4)]
        return zx, zh
    klasse._mc_dropout_sample_mask = fest
    return klasse, original


def main():
    torch.set_num_threads(4)
    psp = tzd.PSPModel.load(str(tzd.ZZ))
    split = int(psp.reference.min_suffix_size)
    daten = tzd.batch(psp, split)
    basis = tzd.PSPModel._load_net(str(tzd.ZZ_CKPT))
    s = einstellungen(psp)
    rows = slice(0, 16)
    prefixes = [[t[rows] for t in daten["prefixes"][0]], [t[rows] for t in daten["prefixes"][1]]]
    static = None if daten["static_inputs"] is None else tuple(t[rows] for t in daten["static_inputs"])
    mask = daten["prefix_mask"][rows]
    print(f"16 Prefixe × {s['draws']} Ziehungen, höchstens {s['max_steps']} Schritte", flush=True)

    # S1: feste Masken → bitgenau
    klasse, original = ohne_zufall_in_masken()
    try:
        a = copy.deepcopy(basis).train()
        b = zd.attach_time_decoder(copy.deepcopy(basis)).train()
        torch.manual_seed(5)
        ra = pm._sequence_draws(a, prefixes, static, mask, s)
        torch.manual_seed(5)
        rb = zd.two_decoder_sequence_draws(b, prefixes, static, mask, s)
        pruefe("S1 feste Masken: zwei Decoder (Kopie) ziehen bitgenau wie _sequence_draws", torch.equal(ra.detach(), rb.detach()),
               f"Mittel {float(ra.mean()):.2f} / {float(rb.mean()):.2f} Tage")
    finally:
        klasse._mc_dropout_sample_mask = original

    # S2: Gradient nur in den Zeit-Decoder
    n = zd.attach_time_decoder(copy.deepcopy(basis)).train()
    for p in n.parameters():
        p.requires_grad_(True)
        p.grad = None
    torch.manual_seed(6)
    drawn = zd.two_decoder_sequence_draws(n, prefixes, static, mask, s)
    real = torch.full((drawn.shape[0],), 10.0)
    pm._crps(drawn, real).mean().backward()
    def hat(prefix):
        return [p.grad is not None and float(p.grad.abs().sum()) > 0 for name, p in n.named_parameters() if name.startswith(prefix)]
    pruefe("S2 Gradient erreicht Zeit-Decoder-LSTM und Zeitköpfe", any(hat("time_decoder.first_layer")) and any(hat("time_decoder.output_layers.event_elapsed_time")))
    pruefe("S2 kein Gradient in Encoder und Event-Decoder", not any(hat("encoder.")) and not any(hat("embeddings_enc")) and not any(hat("decoder.")),
           f"Encoder {sum(hat('encoder.'))}, Event-Decoder {sum(hat('decoder.'))} Tensoren mit Gradient")

    # S3: ein Trainerschritt mit / ohne Suffix-Verlust
    from trainer.trainer import Trainer
    ziel = torch.full_like(daten["prefixes"][1][0], 12.0)  # echte Restzeit (Tage) als letzter Zahlen-Tensor, wie fit sie anhängt
    ziel[::5] = -1.0  # einige Proben ohne Restzeit
    mit = {"prefixes": [daten["prefixes"][0], daten["prefixes"][1] + [ziel]],
           "suffixes": [daten["suffixes"][0], daten["suffixes"][1] + [ziel[:, :split] if ziel.shape[1] >= split else ziel]]}
    stand = {}
    for label, seq in (("ohne", None), ("mit", s)):
        n = zd.attach_time_decoder(copy.deepcopy(basis)).train()
        groups, (event, zeit) = zd.two_decoder_groups(n, 1e-3)
        tr = object.__new__(zd.two_decoder_trainer(Trainer, event, zeit, sequence=seq))
        tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, tzd.Loss(beta_nll=0.0)
        tr.gn_weights = torch.ones(3)
        tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
        tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-3, weight_decay=0)
        d = mit if seq is not None else daten
        torch.manual_seed(9)
        (cat_l, num_l), total = tr.train_epoch_gradnorm(d["prefixes"], d["suffixes"], eos_paddings=daten["eos"],
                                                        prefix_mask=daten["prefix_mask"], static_inputs=daten["static_inputs"])
        stand[label] = ({k: v.detach().clone() for k, v in n.state_dict().items()}, float(total), tr.sequence_stats)
    a, b = stand["ohne"][0], stand["mit"][0]
    enc = [k for k in a if k.startswith(("encoder.", "embeddings_enc", "embeddings_static_enc"))]
    dec = [k for k in a if k.startswith("decoder.")]
    tim = [k for k in a if k.startswith("time_decoder.")]
    pruefe("S3 Verluste endlich, Suffix-Verlust gerechnet", all(map(lambda x: x == x and abs(x) < 1e9, (stand["ohne"][1], stand["mit"][1])))
           and stand["mit"][2] is not None and stand["mit"][2]["batches"] == 1,
           f"gesamt ohne {stand['ohne'][1]:.3f} / mit {stand['mit'][1]:.3f}; CRPS {stand['mit'][2]['crps']:.2f} d, gezogen {stand['mit'][2]['drawn']:.2f}, echt {stand['mit'][2]['real']:.2f}")
    pruefe("S3 Encoder und Event-Decoder mit und ohne Suffix-Verlust bitgenau gleich", all(torch.equal(a[k], b[k]) for k in enc + dec), f"{len(enc)} + {len(dec)} Tensoren")
    pruefe("S3 Zeit-Decoder mit Suffix-Verlust anders", any(not torch.equal(a[k], b[k]) for k in tim))

    # S5: time_only – nur der Zeit-Decoder lernt (Encoder und Event-Decoder eingefroren), mit Suffix-Verlust
    n = zd.attach_time_decoder(copy.deepcopy(basis)).train()
    vorher = {k: v.detach().clone() for k, v in n.state_dict().items()}
    groups, (event, zeit) = zd.two_decoder_groups(n, 1e-3, "time_only")
    tr = object.__new__(zd.two_decoder_trainer(Trainer, event, zeit, sequence=s))
    tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, tzd.Loss(beta_nll=0.0)
    tr.gn_weights = torch.ones(3)
    tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
    tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-3, weight_decay=0)
    torch.manual_seed(9)
    _, total = tr.train_epoch_gradnorm(mit["prefixes"], mit["suffixes"], eos_paddings=daten["eos"], prefix_mask=daten["prefix_mask"],
                                       static_inputs=daten["static_inputs"])
    nachher = n.state_dict()
    pruefe("S5 time_only: keine Event-Gewichte, Encoder und Event-Decoder unverändert, Zeit-Decoder gelernt",
           len(event) == 0 and len(groups) == 1 and all(torch.equal(vorher[k], nachher[k]) for k in enc + dec)
           and any(not torch.equal(vorher[k], nachher[k]) for k in tim) and bool(torch.isfinite(total)))

    # S4: Kalibrierung abgelehnt
    try:
        zd.two_decoder_trainer(Trainer, [], [], sequence={**s, "calibration": 1.0})
        pruefe("S4 Kalibrierung abgelehnt", False)
    except ValueError:
        pruefe("S4 Kalibrierung abgelehnt", True)
    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
