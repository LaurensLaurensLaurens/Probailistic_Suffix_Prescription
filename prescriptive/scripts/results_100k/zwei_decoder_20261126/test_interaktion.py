"""Prüfungen static_interaction (2026-11-29, Nutzer: „ja“ zu „Option in jedem Decoder-Schritt“).

Netz von ZZ-TF1 (last.pt), 64 Referenzproben, CPU. Aufbau wie in fit: attach_time_decoder, _attach_static, _attach_interaction.
I1  Ausgang 0: bitgenau wie ohne Interaktion; Prefixe rechtsbündig, der Hook hält das letzte Prefix-Token der Aktivitätsspalte fest
I2  Ausgang ≠ 0: Event-Ausgaben anders, Zeit-Ausgaben bitgenau; die Abbildung ist nicht additiv (Wechselwirkung Statik × Event)
I3  Gradienten: Event-Verlust erreicht alle Interaktions-Gewichte, Zeitverlust keines
I4  Checkpoint: _load_net baut die Interaktion mit derselben Breite wieder auf, Gewichte und Ausgaben gleich
I5  PSPModel speichern / laden, Ziehen über option_suffixes gleich; beim Ziehen sieht die Interaktion die Option als letztes Event
I6  static_map: ein Trainerschritt ändert nur Statik-Abbildung und Interaktion (Gruppe enthält alle Interaktions-Gewichte)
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

BREITE = 32
ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def bauen(basis, shared=True, breite=BREITE):
    n = zd.attach_time_decoder(copy.deepcopy(basis), shared_masks=shared)
    pm._attach_static(n)
    if breite:
        pm._attach_interaction(n, breite)
    return n.train()


def inter_namen(n):
    return [k for k, _ in n.decoder.input_proj.named_parameters() if k.startswith("interaction_")]


def main(scratch):
    torch.set_num_threads(4)
    psp = tzd.PSPModel.load(str(tzd.ZZ))
    split = int(psp.reference.min_suffix_size)
    daten = tzd.batch(psp, split)
    basis = tzd.PSPModel._load_net(str(tzd.ZZ_CKPT))

    # I1
    ohne, mit = bauen(basis, breite=0), bauen(basis)
    a, b = tzd.vorwaerts(ohne, daten), tzd.vorwaerts(mit, daten)
    ci = mit.encoder.count_index
    last = mit.encoder.__dict__.get("kept_last_event")
    rechts = bool((daten["prefix_mask"][:, -1] == 1).all())
    haelt = last is not None and torch.equal(last, daten["prefixes"][0][ci][:, -1].long())
    pruefe("I1 Ausgang 0: bitgenau wie ohne; letztes Prefix-Token festgehalten", tzd.gleich(a, b) and rechts and haelt,
           f"Breite {BREITE}, Vokabular {mit.encoder.count_size}, Statik {mit.decoder.input_proj.static_projection.in_features}, "
           f"{len(set(last.tolist()))} verschiedene letzte Events, letzte Spalte immer belegt: {rechts}")

    # I2
    proj = mit.decoder.input_proj
    with torch.no_grad():
        proj.interaction_out.weight.normal_(0, 0.5)
    c = tzd.vorwaerts(mit, daten)
    event_anders = any(not torch.equal(b[0][k], c[0][k]) for k in b[0])
    zeit_gleich = all(torch.equal(b[0][k], c[0][k]) for k in b[0] if not k.startswith("concept:name")) and \
        all(torch.equal(b[1][k], c[1][k]) for k in b[1] if not k.startswith("concept:name"))
    enc = mit.encoder.__dict__
    s_alt, l_alt = enc["kept_static"], enc["kept_last_event"]
    j = next(i for i in range(1, len(s_alt)) if not torch.equal(s_alt[i], s_alt[0]))  # zweiter Fall mit anderer Statik
    s = s_alt[[0, j]].clone()
    s2 = s.clone()
    s2[:, :] = s[[1, 0]]  # Statik der beiden Zeilen getauscht
    tok = torch.tensor([int(l_alt[0]), int(l_alt[0])])
    tok2 = torch.tensor([int((l_alt[0] + 1) % mit.encoder.count_size)] * 2)
    x = torch.zeros(1, 2, proj.projection.in_features)

    def f(st, lt):
        enc["kept_static"], enc["kept_last_event"] = st, lt
        with torch.no_grad():
            return proj(x)[0]
    d1 = f(s, tok) - f(s, tok2)  # Wirkung des Events bei Statik der Zeilen 0/1
    d2 = f(s2, tok) - f(s2, tok2)  # dieselbe Wirkung bei getauschter Statik
    enc["kept_static"], enc["kept_last_event"] = s_alt, l_alt
    wechsel = float((d1[0] - d2[1]).abs().max()) < 1e-5 and float((d1[0] - d1[1]).abs().max()) > 1e-4
    pruefe("I2 Ausgang ≠ 0: Event-Ausgaben anders, Zeit bitgenau; Wirkung des Events hängt von der Statik ab", event_anders and zeit_gleich and wechsel,
           f"Unterschied der Event-Wirkung zwischen zwei Fällen {float((d1[0] - d1[1]).abs().max()):.4f}")

    # I3
    n = bauen(basis, shared=False)
    with torch.no_grad():
        n.decoder.input_proj.interaction_out.weight.normal_(0, 0.1)
    for p in n.parameters():
        p.requires_grad_(True)
    preds, _, _, (cat_index, num_index) = n(prefixes=daten["prefixes"], static_inputs=daten["static_inputs"], suffixes=daten["suffixes"],
                                            teacher_forcing_ratio=1.0, prefix_mask=daten["prefix_mask"])
    cat, num = tzd.verluste(daten, preds, cat_index, num_index)
    w = [p for k, p in n.decoder.input_proj.named_parameters() if k.startswith("interaction_")]
    g_cat = torch.autograd.grad(cat, w, retain_graph=True, allow_unused=True)
    g_num = torch.autograd.grad(num, w, allow_unused=True)
    alle = all(g is not None and float(g.abs().sum()) > 0 for g in g_cat)
    pruefe("I3 Event-Verlust erreicht alle Interaktions-Gewichte, Zeitverlust keines", alle and tzd.null(g_num), f"{inter_namen(n)}")

    # I4
    ckpt = Path(scratch)/"interaktion_last.pt"
    mit.save(str(ckpt))
    geladen = tzd.PSPModel._load_net(str(ckpt))
    gleich_w = list(mit.state_dict()) == list(geladen.state_dict()) and \
        all(torch.equal(x_, y_) for x_, y_ in zip(mit.state_dict().values(), geladen.state_dict().values()))
    geladen.time_masks_shared = True
    pruefe("I4 Checkpoint: Interaktion wieder aufgebaut, Gewichte und Ausgaben gleich",
           type(geladen).__name__ == "TwoDecoderNet" and geladen.decoder.input_proj.interaction_hidden.out_features == BREITE
           and gleich_w and tzd.gleich(tzd.vorwaerts(geladen.train(), daten), c))
    ckpt.unlink()

    # I5
    spec2 = importlib.util.spec_from_file_location("tan", HERE/"test_anschluesse.py")
    tan = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(tan)
    from interventions import option_token
    modell = tzd.PSPModel.load(str(tzd.ZZ))
    modell.set_threads(4)
    modell.net = mit.eval()
    gesehen = set()
    spion = modell.net.encoder.register_forward_hook(lambda m, i, o: gesehen.update(m.__dict__["kept_last_event"].tolist()))
    erste = tan.ziehen(modell, n=10)
    spion.remove()
    ref = modell.reference
    names = [entry[0] for entry in ref.all_categories[0]]
    ids = ref.all_categories[0][names.index(pm.ACTIVITY)][2]
    optionen = {option_token(o) for name, _, _ in erste for o in modell.points[name].options}
    erwartet = {ids[t] for t in optionen if t in ids}
    pfad = Path(scratch)/"interaktion.pkl"
    modell.save(str(pfad))
    zurueck = tzd.PSPModel.load(str(pfad))
    sauber = "kept_last_event" not in zurueck.net.encoder.__dict__  # save legt den Stand des letzten Batches nicht mit ab
    zurueck.set_threads(4)
    zweite = tan.ziehen(zurueck, n=10)
    pruefe("I5 Speichern / Laden gleich; Option als letztes Event gesehen", erste == zweite and erwartet and erwartet <= gesehen and sauber,
           f"{len(erste)} Zustände, Options-Token {len(erwartet)} von {len(optionen)} im Vokabular, alle gesehen: {erwartet <= gesehen}, "
           f"Ziehungen gleich: {erste == zweite}, ohne Batch-Stand gespeichert: {sauber}")
    pfad.unlink()

    # I6
    from trainer.trainer import Trainer
    n = bauen(basis, shared=False)
    vorher = {k: v.detach().clone() for k, v in n.state_dict().items()}
    groups, (event, zeit) = zd.two_decoder_groups(n, 1e-2, "static_map")
    erlaubt = {"decoder.input_proj.static_projection.weight"} | {f"decoder.input_proj.{k}" for k in inter_namen(n)}
    tr = object.__new__(zd.two_decoder_trainer(Trainer, event, zeit))
    tr.model, tr.teacher_forcing_ratio, tr.loss_obj = n, 1.0, tzd.Loss(beta_nll=0.0)
    tr.gn_weights = torch.ones(3)
    tr.regularization_term, tr.device = float(psp.params["regularization_term"]), torch.device("cpu")
    tr.optimizer = torch.optim.AdamW(params=groups, lr=1e-2, weight_decay=0)
    for _ in range(2):  # zwei Schritte: im ersten lernt nur der Ausgang (mit 0 begonnen), im zweiten auch Zwischenschicht und Einbettung
        _, total = tr.train_epoch_gradnorm(daten["prefixes"], daten["suffixes"], eos_paddings=daten["eos"], prefix_mask=daten["prefix_mask"],
                                           static_inputs=daten["static_inputs"])
    nachher = n.state_dict()
    geaendert = {k for k in vorher if not torch.equal(vorher[k], nachher[k])}
    pruefe("I6 static_map: nur Statik-Abbildung und Interaktion ändern sich", len(event) == 1 + len(inter_namen(n)) and not zeit
           and geaendert == erlaubt and bool(torch.isfinite(total)), f"geändert: {sorted(geaendert)}")
    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
