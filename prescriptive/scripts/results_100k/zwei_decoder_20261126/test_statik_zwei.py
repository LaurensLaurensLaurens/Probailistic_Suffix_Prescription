"""Prüfungen Fallmerkmale im Event-Decoder bei zwei Decodern (2026-11-27, Nutzer: „ja“ – Schritt zum Test „ein Modell, zwei Ziele“ in v3).

Netz von ZZ-TF1 (last.pt), 64 Referenzproben, CPU. Reihenfolge wie in fit: erst attach_time_decoder (Kopie des einfachen Decoders),
dann _attach_static (Abbildung der Fallmerkmale nur im Event-Decoder, mit 0 begonnen).
S1  Abbildung = 0: Netz rechnet bitgenau wie ohne (Training TF 1 mit gleichen Masken)
S2  Abbildung ≠ 0: Event-Ausgaben ändern sich, Zeit-Ausgaben bleiben bitgenau (der Zeit-Decoder hat keine Abbildung)
S3  Gradienten: Event-Verlust erreicht die Abbildung, Zeitverlust nicht
S4  Checkpoint: _load_net baut TwoDecoderNet mit Abbildung nur im Event-Decoder, Gewichte und Ausgaben gleich
S5  PSPModel speichern / laden und Ziehen über option_suffixes (8 Entscheidungszustände): gleiche Ziehungen
S6  static_map (sw0-Rezept im einzelnen Netz): ein Trainerschritt ändert nur die Statik-Abbildung
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python <dieses Skript> <scratch-Ordner>
"""
import copy
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("tzd", HERE/"test_zwei_decoder.py")
tzd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tzd)
import torch  # noqa: E402
from prescriptive.estimators import psp_model as pm  # noqa: E402
from prescriptive.estimators import zwei_decoder as zd  # noqa: E402

ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def bauen(basis, shared=True):
    n = zd.attach_time_decoder(copy.deepcopy(basis), shared_masks=shared)
    pm._attach_static(n)
    return n.train()


def main(scratch):
    torch.set_num_threads(4)
    psp = tzd.PSPModel.load(str(tzd.ZZ))
    split = int(psp.reference.min_suffix_size)
    daten = tzd.batch(psp, split)
    basis = tzd.PSPModel._load_net(str(tzd.ZZ_CKPT))

    # S1
    ohne = zd.attach_time_decoder(copy.deepcopy(basis), shared_masks=True).train()
    mit = bauen(basis)
    a, b = tzd.vorwaerts(ohne, daten), tzd.vorwaerts(mit, daten)
    proj = mit.decoder.input_proj
    pruefe("S1 Abbildung 0: bitgenau wie ohne", tzd.gleich(a, b) and isinstance(proj, pm._StaticProjection)
           and not isinstance(mit.time_decoder.input_proj, pm._StaticProjection),
           f"Abbildung {tuple(proj.static_projection.weight.shape)} nur im Event-Decoder")

    # S2
    with torch.no_grad():
        proj.static_projection.weight.normal_(0, 0.5)
    c = tzd.vorwaerts(mit, daten)
    event_anders = any(not torch.equal(b[0][k], c[0][k]) for k in b[0])
    zeit_gleich = all(torch.equal(b[0][k], c[0][k]) for k in b[0] if not k.startswith("concept:name")) and \
        all(torch.equal(b[1][k], c[1][k]) for k in b[1] if not k.startswith("concept:name"))
    pruefe("S2 Abbildung ≠ 0: Event-Ausgaben anders, Zeit-Ausgaben bitgenau", event_anders and zeit_gleich)

    # S3
    n = bauen(basis, shared=False)
    with torch.no_grad():
        n.decoder.input_proj.static_projection.weight.normal_(0, 0.1)
    for p in n.parameters():
        p.requires_grad_(True)
    preds, _, _, (cat_index, num_index) = n(prefixes=daten["prefixes"], static_inputs=daten["static_inputs"], suffixes=daten["suffixes"],
                                            teacher_forcing_ratio=1.0, prefix_mask=daten["prefix_mask"])
    cat, num = tzd.verluste(daten, preds, cat_index, num_index)
    w = list(n.decoder.input_proj.static_projection.parameters())
    g_cat = torch.autograd.grad(cat, w, retain_graph=True, allow_unused=True)
    g_num = torch.autograd.grad(num, w, allow_unused=True)
    pruefe("S3 Event-Verlust erreicht die Abbildung, Zeitverlust nicht", not tzd.null(g_cat) and tzd.null(g_num))

    # S4
    ckpt = Path(scratch)/"statik_zwei_last.pt"
    mit.save(str(ckpt))
    geladen = tzd.PSPModel._load_net(str(ckpt))
    gleich_w = all(torch.equal(x, y) for x, y in zip(mit.state_dict().values(), geladen.state_dict().values())) and \
        list(mit.state_dict()) == list(geladen.state_dict())
    geladen.time_masks_shared = True
    pruefe("S4 Checkpoint: TwoDecoderNet, Abbildung nur im Event-Decoder, Gewichte und Ausgaben gleich",
           type(geladen).__name__ == "TwoDecoderNet" and isinstance(geladen.decoder.input_proj, pm._StaticProjection)
           and not isinstance(geladen.time_decoder.input_proj, pm._StaticProjection) and gleich_w
           and tzd.gleich(tzd.vorwaerts(geladen.train(), daten), c))
    ckpt.unlink()

    # S5: Ziehen über PSPModel (Zustände wie test_anschluesse / test_rollout)
    spec2 = importlib.util.spec_from_file_location("tan", HERE/"test_anschluesse.py")
    tan = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(tan)
    modell = tzd.PSPModel.load(str(tzd.ZZ))
    modell.set_threads(4)
    modell.net = mit.eval()
    erste = tan.ziehen(modell, n=10)
    pfad = Path(scratch)/"statik_zwei.pkl"
    modell.save(str(pfad))
    zurueck = tzd.PSPModel.load(str(pfad))
    zurueck.set_threads(4)
    zweite = tan.ziehen(zurueck, n=10)
    pruefe("S5 Speichern / Laden: Ziehungen über option_suffixes gleich", erste == zweite and type(zurueck.net).__name__ == "TwoDecoderNet",
           f"{len(erste)} Zustände, {sum(len(s) for _, d, _ in erste for s in d)} Suffix-Listen")
    pfad.unlink()
    # S6: static_map (sw0-Rezept im einzelnen Netz) – ein Trainerschritt ändert nur die Statik-Abbildung
    from trainer.trainer import Trainer
    n = bauen(basis, shared=False)
    try:
        zd.two_decoder_groups(zd.attach_time_decoder(copy.deepcopy(basis)), 1e-2, "static_map")
        ohne_abbildung = False
    except ValueError:
        ohne_abbildung = True
    vorher = {k: v.detach().clone() for k, v in n.state_dict().items()}
    groups, (event, zeit) = zd.two_decoder_groups(n, 1e-2, "static_map")
    tr = object.__new__(zd.two_decoder_trainer(Trainer, event, zeit))
    tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, tzd.Loss(beta_nll=0.0)
    tr.gn_weights = torch.ones(3)
    tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
    tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-2, weight_decay=0)
    _, total = tr.train_epoch_gradnorm(daten["prefixes"], daten["suffixes"], eos_paddings=daten["eos"], prefix_mask=daten["prefix_mask"],
                                       static_inputs=daten["static_inputs"])
    nachher = n.state_dict()
    geaendert = [k for k in vorher if not torch.equal(vorher[k], nachher[k])]
    pruefe("S6 static_map: nur die Statik-Abbildung lernt; ohne Abbildung abgelehnt",
           ohne_abbildung and len(zeit) == 0 and geaendert == ["decoder.input_proj.static_projection.weight"] and bool(torch.isfinite(total)),
           f"geändert: {geaendert}")
    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
