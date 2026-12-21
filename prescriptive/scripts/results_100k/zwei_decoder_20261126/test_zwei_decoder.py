"""Prüfungen für zwei Decoder (prescriptive/estimators/zwei_decoder.py, 2026-11-26), auf Netzebene (ohne psp_model-Anschlüsse).

Netz von ZZ-TF1 (Checkpoint last.pt), 64 Referenzproben × 60 Schritte, CPU.
A  gleiche Dropout-Masken (time_masks_shared): TwoDecoderNet = Ausgangsnetz bitgenau (Training TF 1 und TF 0,5, Validierung, inference
   über mehrere Schritte, time_prediction = decoder.numeric_prediction)
B  eigene Masken (Standard): Event-Ausgaben weiter bitgenau, Zeitausgaben anders (eigene Dropout-Stichprobe)
C  Gradienten: Event-Verlust erreicht nur den Event-Decoder (+ Encoder bei encoder "event"), Zeitverlust nur den Zeit-Decoder
D  ein Schritt des Trainers: Encoder, Zeitköpfe des Event-Decoders und Event-Köpfe des Zeit-Decoders unverändert, beide LSTMs gelernt
E  Eingabe-Dropout je Decoder (input_dropout / time_input_dropout)
F  Speichern und Laden (Checkpoint wie der Trainer, pickle wie PSPModel.save)
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python <dieses Skript> <scratch-Ordner>
"""
import copy
from pathlib import Path
import pickle
import sys
import warnings

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ZZ = ROOT/"prescriptive/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
ZZ_CKPT = ROOT/"prescriptive/models/psp_training_real_alle_s60_normal_zaehler_zeit_tf1/last.pt"
sys.path.insert(0, str(ROOT))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import torch  # noqa: E402
from prescriptive.estimators.psp_model import PSPModel  # noqa: E402
from prescriptive.estimators import zwei_decoder as zd  # noqa: E402
from loss.losses import Loss  # noqa: E402
from model.dropout_uncertainty_enc_dec_LSTM.dropout_uncertainty_model import DropoutUncertaintyEncoderDecoderLSTM  # noqa: E402

ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def batch(psp, split):
    loader = torch.utils.data.DataLoader(dataset=psp.reference, batch_size=64, shuffle=False)
    _, cats, nums, eos, zero_paddings, cats_static, nums_static, _ = next(iter(loader))
    statics = (cats_static if cats_static is not None and cats_static.numel() else None,
               nums_static if nums_static is not None and nums_static.numel() else None)
    return {"prefixes": [[c[:, :-split] for c in cats], [x[:, :-split] for x in nums]],
            "suffixes": [[c[:, -split:] for c in cats], [x[:, -split:] for x in nums]],
            "static_inputs": None if statics == (None, None) else statics,
            "prefix_mask": zero_paddings[:, :-split], "eos": eos[:, -split:]}


def vorwaerts(n, daten, saat=7, tf=1.0):
    torch.manual_seed(saat)
    return n(prefixes=daten["prefixes"], static_inputs=daten["static_inputs"], suffixes=daten["suffixes"],
             teacher_forcing_ratio=tf, prefix_mask=daten["prefix_mask"])[0]


def gleich(a, b, kinds=(0, 1)):
    return all(torch.equal(a[i][k], b[i][k]) for i in kinds for k in a[i])


def kette(n, daten, schritte=8, saat=11):
    """inference wie draw_cases: erster Aufruf mit dem Prefix, dann je Schritt argmax-Event + Zeiten zu diesem Event zurück."""
    torch.manual_seed(saat)
    ausgaben = []
    preds, hidden, _ = n.inference(prefix=daten["prefixes"], static_inputs=daten["static_inputs"], mask=daten["prefix_mask"])
    for _ in range(schritte):
        ids = preds[0][0]["concept:name_mean"].argmax(dim=-1)
        means, logvars = zd.time_heads(n, hidden, ids)
        ausgaben.append((preds, means, logvars))
        last = ([ids.reshape(-1, 1)], [means[k].reshape(-1, 1) for k in means])
        preds, hidden = n.inference(last_event=last, hx=hidden)
    return ausgaben


def kette_gleich(a, b):
    """inference liefert [[kat. Mittel, Zahlen-Mittel], [kat. log-Var., Zahlen-log-Var.]] (eine Ebene mehr als forward)."""
    ok = True
    for (pa, ma, la), (pb, mb, lb) in zip(a, b):
        ok &= all(torch.equal(pa[m][kind][k], pb[m][kind][k]) for m in (0, 1) for kind in (0, 1) for k in pa[m][kind])
        ok &= all(torch.equal(ma[k], mb[k]) for k in ma) and all(torch.equal(la[k], lb[k]) for k in la)
    return ok


def verluste(daten, preds, cat_index, num_index):
    loss = Loss(beta_nll=0.0)
    cat = sum(loss.loss_attenuation_cross_entropy(pred_logits=preds[0][k], pred_logvars=preds[0][k[:-5] + "_var"], T=30,
                                                  targets=daten["suffixes"][0][cat_index[k[:-5]]].long(), eos_paddings=daten["eos"])
              for k in preds[0] if k.endswith("_mean"))
    num = sum(loss.loss_attenuation_mse(pred_means=preds[1][k], pred_logvars=preds[1][k[:-5] + "_var"],
                                        targets=daten["suffixes"][1][num_index[k[:-5]]], eos_paddings=daten["eos"])
              for k in preds[1] if k.endswith("_mean"))
    return cat, num


def null(grads):
    return all(g is None or float(g.abs().sum()) == 0.0 for g in grads)


def main(scratch):
    torch.set_num_threads(4)
    psp = PSPModel.load(str(ZZ))
    split = int(psp.reference.min_suffix_size)
    daten = batch(psp, split)
    basis = PSPModel._load_net(str(ZZ_CKPT))
    print(f"Batch: {daten['prefixes'][0][0].shape[0]} Proben, Decoder-Schritte {split}; Netz {type(basis).__name__}", flush=True)

    # A: gleiche Masken → bitgenau wie das Ausgangsnetz
    orig = copy.deepcopy(basis).train()
    zwei = zd.attach_time_decoder(copy.deepcopy(basis), shared_masks=True).train()
    pruefe("Klasse TwoDecoderNet, Zeit-Decoder eigene Gewichte (keine geteilten Tensoren)",
           type(zwei).__name__ == "TwoDecoderNet" and not ({id(p) for p in zwei.decoder.parameters()} & {id(p) for p in zwei.time_decoder.parameters()}))
    with torch.no_grad():
        pruefe("A1 Training TF 1: alle Ausgaben bitgenau wie das Ausgangsnetz", gleich(vorwaerts(orig, daten), vorwaerts(zwei, daten)))
        pruefe("A2 Training TF 0,5 (gemischt, argmax-Rückführung): bitgenau", gleich(vorwaerts(orig, daten, tf=0.5), vorwaerts(zwei, daten, tf=0.5)))
        orig.eval(), zwei.eval()
        pruefe("A3 Validierung (eval, argmax-Rückführung): bitgenau", gleich(vorwaerts(orig, daten), vorwaerts(zwei, daten)))
    pruefe("A4 inference über 8 Schritte + Zeitköpfe zum Event (time_heads): bitgenau", kette_gleich(kette(orig, daten), kette(zwei, daten)))

    # B: eigene Masken (Standard)
    eigen = zd.attach_time_decoder(copy.deepcopy(basis)).train()
    orig.train()
    with torch.no_grad():
        po, pe = vorwaerts(orig, daten), vorwaerts(eigen, daten)
    pruefe("B1 eigene Masken: Event-Ausgaben bitgenau", gleich(po, pe, kinds=(0,)))
    abweichung = max(float((po[1][k] - pe[1][k]).abs().max()) for k in po[1])
    pruefe("B2 eigene Masken: Zeitausgaben anders (eigene Dropout-Stichprobe)", not gleich(po, pe, kinds=(1,)), f"max. Abweichung {abweichung:.3g}")

    # C: Gradienten
    for modus in ("frozen", "event"):  # time_only (27.11.) hat keinen Event-Gradienten, geprüft in test_suffixverlust.py S5
        n = zd.attach_time_decoder(copy.deepcopy(basis)).train()
        _, (event, zeit) = zd.two_decoder_groups(n, 1e-4, encoder=modus)
        encoder = list(n.encoder.parameters())
        preds, _, _, (cat_index, num_index) = n(prefixes=daten["prefixes"], static_inputs=daten["static_inputs"], suffixes=daten["suffixes"],
                                                teacher_forcing_ratio=1.0, prefix_mask=daten["prefix_mask"])
        cat, num = verluste(daten, preds, cat_index, num_index)
        g_cat_zeit = torch.autograd.grad(cat, zeit, retain_graph=True, allow_unused=True)
        g_num_event = torch.autograd.grad(num, event, retain_graph=True, allow_unused=True)
        g_cat_event = torch.autograd.grad(cat, event, retain_graph=True, allow_unused=True)
        g_num_zeit = torch.autograd.grad(num, zeit, retain_graph=True, allow_unused=True)
        pruefe(f"C {modus}: Event-Verlust → nichts am Zeit-Decoder, Zeitverlust → nichts am Event-Decoder/Encoder",
               null(g_cat_zeit) and null(g_num_event))
        pruefe(f"C {modus}: Event-Verlust erreicht den Event-Decoder, Zeitverlust den Zeit-Decoder",
               not null(g_cat_event) and not null(g_num_zeit))
        if modus == "frozen":
            pruefe("C frozen: Encoder eingefroren", not any(p.requires_grad for p in encoder))
        else:
            ids = {id(p) for p in encoder}
            g_enc = [g for p, g in zip(event, g_cat_event) if id(p) in ids]
            pruefe("C event: Encoder bekommt Gradient vom Event-Verlust", len(g_enc) == len(encoder) and not null(g_enc))

    # D: ein Trainerschritt
    from trainer.trainer import Trainer
    n = zd.attach_time_decoder(copy.deepcopy(basis)).train()
    groups, (event, zeit) = zd.two_decoder_groups(n, 1e-3)
    vorher = {name: p.detach().clone() for name, p in n.named_parameters()}
    tr = object.__new__(zd.two_decoder_trainer(Trainer, event, zeit))
    tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, Loss(beta_nll=0.0)
    tr.gn_weights = torch.ones(3)
    tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
    tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-3, weight_decay=0)
    (cat_l, num_l), total = tr.train_epoch_gradnorm(daten["prefixes"], daten["suffixes"], eos_paddings=daten["eos"],
                                                    prefix_mask=daten["prefix_mask"], static_inputs=daten["static_inputs"])
    geaendert = {name for name, p in n.named_parameters() if not torch.equal(p.detach(), vorher[name])}
    zeitkoepfe_event = {f"decoder.{name}" for name, _ in n.decoder.named_parameters()
                        if name.startswith(("output_layers.case_elapsed_time", "output_layers.event_elapsed_time", "num_condition"))}
    eventkoepfe_zeit = {f"time_decoder.{name}" for name, _ in n.time_decoder.named_parameters() if name.startswith("output_layers.concept:name")}
    pruefe("D Verluste endlich", bool(torch.isfinite(total)), f"Event {', '.join(f'{k} {float(v):.3f}' for k, v in cat_l.items())}; "
           f"Zeit {', '.join(f'{k} {float(v):.3f}' for k, v in num_l.items())}")
    pruefe("D Encoder unverändert", not any(name.startswith(("encoder.", "embeddings_enc", "embeddings_static_enc")) for name in geaendert))
    pruefe("D Zeitköpfe des Event-Decoders und Event-Köpfe des Zeit-Decoders unverändert",
           not (geaendert & (zeitkoepfe_event | eventkoepfe_zeit)), f"{len(zeitkoepfe_event)} + {len(eventkoepfe_zeit)} Tensoren")
    pruefe("D beide Decoder-LSTMs und beide Kopfgruppen gelernt",
           all(any(name.startswith(prefix) for name in geaendert) for prefix in
               ("decoder.first_layer", "time_decoder.first_layer", "decoder.output_layers.concept:name", "time_decoder.output_layers.event_elapsed_time")))

    # E: Eingabe-Dropout je Decoder
    n = copy.deepcopy(basis)
    n.decoder.add_input_dropout()
    with torch.no_grad():
        n.decoder.input_mask_vector.fill_(0.123)
    n = zd.attach_time_decoder(n).train()
    pruefe("E Zeit-Decoder hat eigenen Masken-Vektor", getattr(n.time_decoder, "input_mask_vector", None) is not None
           and n.time_decoder.input_mask_vector is not n.decoder.input_mask_vector)

    def maskenanteile(net):
        gesehen = {"decoder": [], "time_decoder": []}
        haken = [getattr(net, name).input_proj.register_forward_pre_hook(lambda m, a, name=name: gesehen[name].append(a[0].detach().clone()))
                 for name in gesehen]
        with torch.no_grad():
            vorwaerts(net, daten)
        for h in haken:
            h.remove()
        anteile = {}
        for name, eingaben in gesehen.items():
            vektor = getattr(net, name).input_mask_vector.detach()
            treffer = torch.stack([torch.all(e[0] == vektor, dim=1) for e in eingaben[1:]])  # ohne Schritt 0
            anteile[name] = treffer
        return anteile

    n.input_dropout, n.time_input_dropout = 0.25, 0.0
    a = maskenanteile(n)
    pruefe("E input_dropout 0,25 / time 0: Event-Decoder ≈ 25 % maskiert, Zeit-Decoder nie",
           abs(float(a["decoder"].float().mean()) - 0.25) < 0.03 and not bool(a["time_decoder"].any()),
           f"{float(a['decoder'].float().mean()):.3f} / {float(a['time_decoder'].float().mean()):.3f}")
    n.time_input_dropout = 0.25
    a = maskenanteile(n)
    pruefe("E beide 0,25: beide ≈ 25 %, Masken unabhängig",
           all(abs(float(a[k].float().mean()) - 0.25) < 0.03 for k in a) and not torch.equal(a["decoder"], a["time_decoder"]),
           f"{float(a['decoder'].float().mean()):.3f} / {float(a['time_decoder'].float().mean()):.3f}, "
           f"gemeinsam {float((a['decoder'] & a['time_decoder']).float().mean()):.3f}")
    n.input_dropout = n.time_input_dropout = 0.0
    n.eval()
    a = maskenanteile(n)
    pruefe("E Validierung maskiert nie", not bool(a["decoder"].any() or a["time_decoder"].any()))

    # F: Speichern und Laden
    n = zd.attach_time_decoder(copy.deepcopy(basis))
    with torch.no_grad():  # Zeit-Decoder verändern, damit die Prüfung etwas sieht
        for p in n.time_decoder.parameters():
            p.add_(0.01 * torch.randn_like(p))
    pfad = Path(scratch)/"zwei_decoder_ckpt.pt"
    n.save(str(pfad))
    ckpt = torch.load(pfad, weights_only=False, map_location="cpu")
    kwargs = {"static_data_set_categories": None, "static_enc_feat": None, **ckpt["kwargs"]}
    kwargs.pop("static_input_size_enc", None)
    neu = zd.attach_time_decoder(DropoutUncertaintyEncoderDecoderLSTM(**kwargs))
    neu.load_state_dict(ckpt["model_state_dict"], strict=True)
    pfad.unlink()
    pruefe("F Checkpoint (state_dict mit time_decoder.*) strikt geladen, Gewichte gleich",
           any(k.startswith("time_decoder.") for k in ckpt["model_state_dict"])
           and all(torch.equal(a, b) for a, b in zip(n.state_dict().values(), neu.state_dict().values())))
    n.eval(), neu.eval()
    n.time_masks_shared = neu.time_masks_shared = True
    kette(n, daten, schritte=2)  # setzt _inference_time_hidden
    zurueck = pickle.loads(pickle.dumps(n))
    pruefe("F pickle: Klasse bleibt, Zustand der Ziehung fällt weg",
           type(zurueck).__name__ == "TwoDecoderNet" and not hasattr(zurueck, "_inference_time_hidden"))
    with torch.no_grad():
        pruefe("F geladen = gespeichert (Validierung und inference)", gleich(vorwaerts(n, daten), vorwaerts(zurueck, daten))
               and gleich(vorwaerts(n, daten), vorwaerts(neu, daten)) and kette_gleich(kette(n, daten), kette(zurueck, daten)))

    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
