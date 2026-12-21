"""Prüfungen time_static (2026-11-30, Nutzer: „ja, mach das mit der Statik im Zeit-Decoder“).

Netz von ZZ-TF1 (last.pt), 64 Referenzproben, CPU. Aufbau wie in fit bei v3zdms: attach_time_decoder, _attach_static (Event-Decoder),
dann _attach_time_static (Zeit-Decoder, mit Interaktion der Breite BREITE).
Z1  Ausgänge 0: Training (TF 1) und Ziehen (inference-Kette) bitgenau wie ohne; Hooks _keep_static / _keep_last_event je genau einmal
Z2  Zeit-Statik ≠ 0: Event-Ausgaben bitgenau, Zeit-Ausgaben anders (Training und Ziehen)
Z3  Gradienten: Zeitverlust erreicht alle Gewichte der Zeit-Statik, Event-Verlust keines; Zeitverlust erreicht die Event-Statik nicht
Z4  Checkpoint: _load_net baut Zeit-Statik und Interaktion mit derselben Breite wieder auf, Gewichte und Ausgaben gleich
Z5  PSPModel speichern / laden: Ziehungen über option_suffixes gleich
Z6  time_only: ein Trainerschritt ändert nur Gewichte des Zeit-Decoders, darunter die Zeit-Statik; Event-Seite und Encoder bitgenau
Z7  Ablehnungen: ohne Zeit-Decoder, doppelt angehängt
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python <dieses Skript> <scratch-Ordner>
"""
import copy
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ZD_TESTS = HERE.parent/"zwei_decoder_20261126"
spec = importlib.util.spec_from_file_location("tzd", ZD_TESTS/"test_zwei_decoder.py")
tzd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tzd)
import torch  # noqa: E402
from prescriptive.estimators import psp_model as pm  # noqa: E402
from prescriptive.estimators import zwei_decoder as zd  # noqa: E402

BREITE = 32
ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def ohne_zeit(basis, shared=True):
    n = zd.attach_time_decoder(copy.deepcopy(basis), shared_masks=shared)
    pm._attach_static(n)
    return n.train()


def bauen(basis, shared=True):
    n = ohne_zeit(basis, shared)
    pm._attach_time_static(n, BREITE)
    return n.train()


def zeit_statik(n):
    return pm._time_static_parameters(n)


def stoeren(n, sd=0.5):
    with torch.no_grad():
        n.time_decoder.input_proj.static_projection.weight.normal_(0, sd)
        n.time_decoder.input_proj.interaction_out.weight.normal_(0, sd)


def event_teil(a, b):
    return all(torch.equal(a[i][k], b[i][k]) for i in (0, 1) for k in a[i] if k.startswith("concept:name"))


def zeit_teil_anders(a, b):
    return any(not torch.equal(a[1][k], b[1][k]) for k in a[1] if not k.startswith("concept:name"))


def main(scratch):
    torch.set_num_threads(4)
    psp = tzd.PSPModel.load(str(tzd.ZZ))
    split = int(psp.reference.min_suffix_size)
    daten = tzd.batch(psp, split)
    basis = tzd.PSPModel._load_net(str(tzd.ZZ_CKPT))

    # Z1
    a_net, b_net = ohne_zeit(basis), bauen(basis)
    a, b = tzd.vorwaerts(a_net, daten), tzd.vorwaerts(b_net, daten)
    ka, kb = tzd.kette(a_net.eval(), daten), tzd.kette(b_net.eval(), daten)
    hooks = list(b_net.encoder._forward_hooks.values())
    einmal = sum(h is pm._keep_static for h in hooks) == 1 and sum(h is pm._keep_last_event for h in hooks) == 1
    pruefe("Z1 Ausgänge 0: Training und Ziehen bitgenau wie ohne; Hooks je einmal",
           tzd.gleich(a, b) and tzd.kette_gleich(ka, kb) and einmal and isinstance(b_net.time_decoder.input_proj, pm._StaticProjection),
           f"{sum(p.numel() for p in zeit_statik(b_net)):,} Gewichte Zeit-Statik, Hooks {len(hooks)}")

    # Z2
    stoeren(b_net)
    c = tzd.vorwaerts(b_net.train(), daten)
    kc = tzd.kette(b_net.eval(), daten)
    # beim Ziehen gehen die Zeiten zurück in beide Decoder: bitgenau gleich nur der erste Schritt der Event-Seite
    kette_event = all(torch.equal(kb[0][0][m][0][k], kc[0][0][m][0][k]) for m in (0, 1) for k in kb[0][0][m][0])
    kette_zeit = any(not torch.equal(x[1][k], y[1][k]) for (x, y) in zip(kb, kc) for k in x[1])
    teile = {"Training Event gleich": event_teil(b, c), "Training Zeit anders": zeit_teil_anders(b, c),
             "Ziehen Schritt 1 Event gleich": kette_event, "Ziehen Zeit anders": kette_zeit}
    pruefe("Z2 Zeit-Statik ≠ 0: Event-Ausgaben bitgenau (Training TF 1, erster Ziehschritt), Zeit-Ausgaben anders",
           all(teile.values()), ", ".join(f"{k} {v}" for k, v in teile.items()))

    # Z3
    n = bauen(basis, shared=False)
    stoeren(n, 0.1)
    with torch.no_grad():
        n.decoder.input_proj.static_projection.weight.normal_(0, 0.1)
    for p in n.parameters():
        p.requires_grad_(True)
    preds, _, _, (cat_index, num_index) = n(prefixes=daten["prefixes"], static_inputs=daten["static_inputs"], suffixes=daten["suffixes"],
                                            teacher_forcing_ratio=1.0, prefix_mask=daten["prefix_mask"])
    cat, num = tzd.verluste(daten, preds, cat_index, num_index)
    w = zeit_statik(n)
    g_num = torch.autograd.grad(num, w, retain_graph=True, allow_unused=True)
    g_cat = torch.autograd.grad(cat, w, retain_graph=True, allow_unused=True)
    g_num_event = torch.autograd.grad(num, list(n.decoder.input_proj.static_projection.parameters()), allow_unused=True)
    alle = all(g is not None and float(g.abs().sum()) > 0 for g in g_num)
    pruefe("Z3 Zeitverlust erreicht alle Gewichte der Zeit-Statik, Event-Verlust keines; Event-Statik ohne Zeitgradient",
           alle and tzd.null(g_cat) and tzd.null(g_num_event), f"{len(w)} Tensoren")

    # Z4
    ckpt = Path(scratch)/"zeit_statik_last.pt"
    b_net.save(str(ckpt))
    geladen = tzd.PSPModel._load_net(str(ckpt))
    gleich_w = list(b_net.state_dict()) == list(geladen.state_dict()) and \
        all(torch.equal(x, y) for x, y in zip(b_net.state_dict().values(), geladen.state_dict().values()))
    geladen.time_masks_shared = True
    proj = geladen.time_decoder.input_proj
    pruefe("Z4 Checkpoint: Zeit-Statik + Interaktion gleicher Breite, Gewichte und Ausgaben gleich",
           type(geladen).__name__ == "TwoDecoderNet" and isinstance(proj, pm._StaticProjection)
           and proj.interaction_hidden.out_features == BREITE and gleich_w and tzd.gleich(tzd.vorwaerts(geladen.train(), daten), c))
    ckpt.unlink()

    # Z5
    spec2 = importlib.util.spec_from_file_location("tan", ZD_TESTS/"test_anschluesse.py")
    tan = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(tan)
    modell = tzd.PSPModel.load(str(tzd.ZZ))
    modell.set_threads(4)
    modell.net = b_net.eval()
    erste = tan.ziehen(modell, n=10)
    pfad = Path(scratch)/"zeit_statik.pkl"
    modell.save(str(pfad))
    zurueck = tzd.PSPModel.load(str(pfad))
    zurueck.set_threads(4)
    zweite = tan.ziehen(zurueck, n=10)
    pruefe("Z5 Speichern / Laden: Ziehungen über option_suffixes gleich",
           erste == zweite and isinstance(zurueck.net.time_decoder.input_proj, pm._StaticProjection),
           f"{len(erste)} Zustände")
    pfad.unlink()

    # Z6
    from trainer.trainer import Trainer
    n = bauen(basis, shared=False)
    vorher = {k: v.detach().clone() for k, v in n.state_dict().items()}
    groups, (event, zeit) = zd.two_decoder_groups(n, 1e-2, "time_only")
    ids = {id(p) for p in zeit}
    tr = object.__new__(zd.two_decoder_trainer(Trainer, event, zeit))
    tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, tzd.Loss(beta_nll=0.0)
    tr.gn_weights = torch.ones(3)
    tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
    tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-2, weight_decay=0)
    _, total = tr.train_epoch_gradnorm(daten["prefixes"], daten["suffixes"], eos_paddings=daten["eos"], prefix_mask=daten["prefix_mask"],
                                       static_inputs=daten["static_inputs"])
    nachher = n.state_dict()
    geaendert = [k for k in vorher if not torch.equal(vorher[k], nachher[k])]
    statik_keys = [k for k in geaendert if k.startswith("time_decoder.input_proj.") and ("static_projection" in k or "interaction_" in k)]
    pruefe("Z6 time_only: nur Zeit-Decoder ändert sich, Zeit-Statik in der Gruppe und geändert",
           all(k.startswith("time_decoder.") for k in geaendert) and all(id(p) in ids for p in zeit_statik(n))
           and "time_decoder.input_proj.static_projection.weight" in statik_keys and bool(torch.isfinite(total)),
           f"{len(geaendert)} Tensoren geändert, davon Zeit-Statik {statik_keys}")

    # Z7
    abgelehnt = 0
    try:
        pm._attach_time_static(copy.deepcopy(basis), 0)
    except ValueError:
        abgelehnt += 1
    try:
        pm._attach_time_static(bauen(basis), 0)
    except ValueError:
        abgelehnt += 1
    pruefe("Z7 abgelehnt: ohne Zeit-Decoder, doppelt", abgelehnt == 2)
    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
