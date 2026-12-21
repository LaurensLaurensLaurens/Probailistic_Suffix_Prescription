"""Prüfungen für Eingabe-Dropout (psp_model input_dropout, 2026-11-25).

1. Gleichheit: Netz von ZZ-TF1 (Checkpoint last.pt) mit dem alten Code (sicherung/*.bak) und mit dem neuen Code, gleiche Gewichte,
   gleicher Batch (64 Referenzproben), Trainingsmodus, Teacher Forcing 1, gleiche Saat → alle Ausgaben bitgenau gleich.
2. Maske: neuer Code mit input_dropout 0.25 → Anteil maskierter Zeilen ≈ 0.25, kein Maskieren im ersten Schritt, maskierte Zeilen
   bekommen den Masken-Vektor als Eingabe, alle anderen das echte Event; Zähler maskierter Zeilen = Stand vor dem Event.
3. Gradient erreicht den Masken-Vektor; Validierungsmodus maskiert nie.
4. PSPModel._load_net lädt einen Checkpoint mit Masken-Vektor.
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python <dieses Skript> <scratch-Ordner>
"""
import importlib
import os
from pathlib import Path
import shutil
import sys
import warnings

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = ROOT/"probabilistic_suffix_prediction_U-ED-LSTM/src/model/dropout_uncertainty_enc_dec_LSTM"
ZZ = ROOT/"prescriptive/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
ZZ_CKPT = ROOT/"prescriptive/models/psp_training_real_alle_s60_normal_zaehler_zeit_tf1/last.pt"
sys.path.insert(0, str(ROOT))
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import torch  # noqa: E402
from prescriptive.estimators.psp_model import PSPModel  # noqa: E402 (setzt auch den Pfad der U-ED-LSTM-Quellen)
from model.dropout_uncertainty_enc_dec_LSTM.dropout_uncertainty_model import DropoutUncertaintyEncoderDecoderLSTM as Neu  # noqa: E402

ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(ok)
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def alter_code(scratch):
    """Paket mit dem alten Modell und Decoder (Sicherung), Encoder und LSTM-Zelle unverändert."""
    paket = Path(scratch)/"alt_code"/"alt_lstm"
    if paket.exists():
        shutil.rmtree(paket)
    paket.mkdir(parents=True)
    (paket/"__init__.py").write_text("")
    shutil.copy(HERE/"sicherung/dropout_uncertainty_model.py.bak", paket/"dropout_uncertainty_model.py")
    shutil.copy(HERE/"sicherung/dropout_uncertainty_decoder.py.bak", paket/"dropout_uncertainty_decoder.py")
    shutil.copy(SRC/"dropout_uncertainty_encoder.py", paket/"dropout_uncertainty_encoder.py")
    shutil.copy(SRC/"dropout_uncertainty_LSTM_cell.py", paket/"dropout_uncertainty_LSTM_cell.py")
    sys.path.insert(0, str(paket.parent))
    return importlib.import_module("alt_lstm.dropout_uncertainty_model").DropoutUncertaintyEncoderDecoderLSTM


def netz(klasse, checkpoint):
    kwargs = dict(checkpoint["kwargs"])
    kwargs.setdefault("static_data_set_categories", None)
    kwargs.setdefault("static_enc_feat", None)
    kwargs.pop("static_input_size_enc", None)
    n = klasse(**kwargs)
    n.load_state_dict(checkpoint["model_state_dict"])
    return n


def batch(psp, split):
    loader = torch.utils.data.DataLoader(dataset=psp.reference, batch_size=64, shuffle=False)
    _, cats, nums, _, zero_paddings, cats_static, nums_static, _ = next(iter(loader))
    statics = (cats_static if cats_static is not None and cats_static.numel() else None,
               nums_static if nums_static is not None and nums_static.numel() else None)
    return {"prefixes": [[c[:, :-split] for c in cats], [x[:, :-split] for x in nums]],
            "suffixes": [[c[:, -split:] for c in cats], [x[:, -split:] for x in nums]],
            "static_inputs": None if statics == (None, None) else statics,
            "prefix_mask": zero_paddings[:, :-split]}


def vorwaerts(n, daten, saat=7, tf=1.0):
    torch.manual_seed(saat)
    return n(prefixes=daten["prefixes"], static_inputs=daten["static_inputs"], suffixes=daten["suffixes"],
             teacher_forcing_ratio=tf, prefix_mask=daten["prefix_mask"])[0]


def gleich(a, b):
    return all(torch.equal(a[i][k], b[i][k]) for i in (0, 1) for k in a[i])


def main(scratch):
    torch.set_num_threads(4)
    checkpoint = torch.load(ZZ_CKPT, weights_only=False, map_location="cpu")
    psp = PSPModel.load(str(ZZ))
    split = int(psp.reference.min_suffix_size)
    daten = batch(psp, split)
    print(f"Batch: {daten['prefixes'][0][0].shape[0]} Proben, Decoder-Schritte {split}", flush=True)

    # 1. Gleichheit alter / neuer Code ohne Eingabe-Dropout
    Alt = alter_code(scratch)
    alt, neu = netz(Alt, checkpoint), netz(Neu, checkpoint)
    alt.train(), neu.train()
    with torch.no_grad():
        pa, pn = vorwaerts(alt, daten), vorwaerts(neu, daten)
    pruefe("alter = neuer Code (TF 1, ohne Eingabe-Dropout), alle Ausgaben bitgenau", gleich(pa, pn))
    with torch.no_grad():
        pa, pn = vorwaerts(alt, daten, tf=0.5), vorwaerts(neu, daten, tf=0.5)
    pruefe("alter = neuer Code (TF 0,5, gemischt), bitgenau", gleich(pa, pn))
    neu.decoder.add_input_dropout()  # Vektor da, aber input_dropout 0 → weiterhin gleich
    with torch.no_grad():
        pn = vorwaerts(neu, daten)
        pa = vorwaerts(alt, daten)
    pruefe("mit Masken-Vektor, input_dropout 0 → weiterhin bitgenau", gleich(pa, pn))

    # 2. Maske, Eingaben und Zähler
    neu.input_dropout = 0.25
    with torch.no_grad():
        neu.decoder.input_mask_vector.fill_(0.123)
    aufrufe, eingaben = [], []
    original = neu.decoder.forward

    def mitschnitt(*args, **kwargs):
        aufrufe.append({"mask": kwargs.get("input_mask"), "counts": kwargs.get("counts")})
        return original(*args, **kwargs)

    neu.decoder.forward = mitschnitt
    haken = neu.decoder.input_proj.register_forward_pre_hook(lambda m, a: eingaben.append(a[0].detach().clone()))
    with torch.no_grad():
        pm = vorwaerts(neu, daten)
    haken.remove()
    neu.decoder.forward = original
    pruefe("Ausgaben mit input_dropout 0.25 verschieden", not gleich(pa, pm))
    pruefe("erster Schritt ohne Maske", aufrufe[0]["mask"] is None)
    masken = torch.stack([a["mask"] for a in aufrufe[1:]])
    anteil = float(masken.float().mean())
    pruefe("Anteil maskierter Zeilen ≈ 0,25", abs(anteil - 0.25) < 0.03, f"{anteil:.3f} ({int(masken.sum())} von {masken.numel()})")
    vektor = neu.decoder.input_mask_vector.detach()
    ok_ein, ok_aus = True, True
    for schritt, a in enumerate(aufrufe[1:], start=1):
        e = eingaben[schritt][0]  # Batch x Merkmale
        m = a["mask"]
        ok_ein &= bool(torch.all(e[m] == vektor))
        ok_aus &= bool(not torch.any(torch.all(e[~m] == vektor, dim=1)))
    pruefe("maskierte Zeilen bekommen den Masken-Vektor", ok_ein)
    pruefe("übrige Zeilen bekommen das echte Event", ok_aus)
    # Zähler: Stand nach Prefix + echten Suffix-Events 0..k-1
    cat_p, num_p = daten["prefixes"]
    stand = neu._state_of_prefix(cat_p, num_p)
    staende = [stand]
    for k in range(split):
        stand = neu._advance(stand, daten["suffixes"][0][neu.count_index][:, k:k + 1])
        staende.append(stand)
    ok_z = True
    for t, a in enumerate(aufrufe[1:], start=1):
        erwartet = torch.where(a["mask"].unsqueeze(1), neu._count_kwargs(staende[t - 1])["counts"], neu._count_kwargs(staende[t])["counts"])
        ok_z &= bool(torch.equal(a["counts"], erwartet))
    pruefe("Zähler: maskiert Stand vor dem Event, sonst danach", ok_z)
    ohne_maske = int((~masken).sum())
    pruefe("Kontrolle: ungleiche Zählerstände kommen vor", any(not torch.equal(neu._count_kwargs(staende[t - 1])["counts"],
                                                                              neu._count_kwargs(staende[t])["counts"])
                                                               for t in range(1, split)), f"{ohne_maske} unmaskierte Zeilen")

    # 3. Gradient und Validierungsmodus
    neu.zero_grad()
    pg = vorwaerts(neu, daten)
    sum(v.float().sum() for v in pg[0].values()).backward()
    g = neu.decoder.input_mask_vector.grad
    pruefe("Gradient am Masken-Vektor", g is not None and float(g.abs().sum()) > 0, f"|g| {float(g.abs().sum()) if g is not None else 0:.4g}")
    neu.eval()
    aufrufe.clear()
    neu.decoder.forward = mitschnitt
    with torch.no_grad():
        vorwaerts(neu, daten)
    neu.decoder.forward = original
    pruefe("Validierung (eval) maskiert nie", all(a["mask"] is None for a in aufrufe))

    # 4. Laden aus einem Checkpoint mit Masken-Vektor
    pfad = Path(scratch)/"ckpt_maske.pt"
    torch.save({"model_state_dict": neu.state_dict(), "kwargs": checkpoint["kwargs"]}, pfad)
    geladen = PSPModel._load_net(str(pfad))
    pruefe("_load_net mit Masken-Vektor", torch.equal(geladen.decoder.input_mask_vector, neu.decoder.input_mask_vector))
    pfad.unlink()

    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
