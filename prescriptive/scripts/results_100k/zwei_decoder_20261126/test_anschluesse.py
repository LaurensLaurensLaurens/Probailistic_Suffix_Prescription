"""Prüfungen der Anschlüsse in psp_model (nach anschluesse.py anwenden, 2026-11-26).

ZZ-TF1 (time_on_event, Option im Encoder), 8 Entscheidungszustände wie rollout_cf_20261123/test_rollout.py (je Punkt 2), je Option
20 Ziehungen über option_suffixes → draw_cases, feste Saat je Zustand:
1  ZZ-TF1 mit angelegtem Zeit-Decoder (Kopie, gleiche Masken) zieht bitgenau wie ZZ-TF1 (Weg über _time_heads / time_prediction)
2  dasselbe mit keyed_noise (_keyed_draw)
3  eigene Masken: Events und Zeiten gezogen, Zahl der Suffixe gleich, Werte anders
4  PSPModel.save / load und _load_net (Checkpoint mit time_decoder.*) liefern dieselben Ziehungen bzw. Gewichte
Dazu getrennt: rollout_cf_20261123/test_rollout.py vergleich (Ziehungen der Hülle k3x4ol unverändert).
Aufruf im Ordner process-simulation-engine: .venv/bin/python <dieses Skript> <scratch-Ordner>
"""
import copy
import importlib.util
import os
from pathlib import Path
import sys
import warnings

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ZZ = ROOT/"prescriptive/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl"
spec = importlib.util.spec_from_file_location("test_rollout", ROOT/"prescriptive/scripts/results_100k/rollout_cf_20261123/test_rollout.py")
rollout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rollout)  # setzt PSP_CATALOG, CUDA_VISIBLE_DEVICES, Pfade
warnings.filterwarnings("ignore")
import torch  # noqa: E402
from prescriptive.estimators.psp_model import PSPModel  # noqa: E402
from prescriptive.estimators import zwei_decoder as zd  # noqa: E402

ergebnisse = []


def pruefe(name, ok, detail=""):
    ergebnisse.append(bool(ok))
    print(f"{'OK  ' if ok else 'FEHL'} {name}{(': ' + detail) if detail else ''}", flush=True)


def ziehen(model, n=20):
    erg = []
    for j, (p, prefix, options, jetzt) in enumerate(rollout.zustaende()):
        if p.name not in model.points:
            continue
        torch.manual_seed(123 + j)
        drawn, elapsed = model.option_suffixes(model.points[p.name], prefix, options, jetzt, n)
        erg.append((p.name, drawn, elapsed))
    return erg


def laden(shared=None, keyed=False):
    m = PSPModel.load(str(ZZ))
    m.set_threads(4)
    if keyed:
        m.params = {**(m.params or {}), "keyed_noise": True}
    if shared is not None:
        m.net = zd.attach_time_decoder(m.net, shared_masks=shared)
        m.net.eval()
    return m


def main(scratch):
    a = ziehen(laden())
    b_model = laden(shared=True)
    b = ziehen(b_model)
    anzahl = sum(len(s) for _, d, _ in a for o in d for s in o)
    pruefe("1 Zeit-Decoder (Kopie, gleiche Masken) zieht bitgenau wie ZZ-TF1", a == b, f"{len(a)} Zustände, {anzahl} Suffixe")
    pruefe("2 dasselbe mit keyed_noise", ziehen(laden(keyed=True)) == ziehen(laden(shared=True, keyed=True)))
    c = ziehen(laden(shared=False))
    gleiche_form = [(n, [len(o) for o in d]) for n, d, _ in a] == [(n, [len(o) for o in d]) for n, d, _ in c]
    pruefe("3 eigene Masken: gleiche Zahl Suffixe, Werte anders", gleiche_form and a != c)
    pfad = Path(scratch)/"zwei_decoder_psp.pkl"
    b_model.save(str(pfad))
    zurueck = PSPModel.load(str(pfad))
    zurueck.set_threads(4)
    pruefe("4a PSPModel.save / load: Klasse TwoDecoderNet, Ziehungen gleich",
           type(zurueck.net).__name__ == "TwoDecoderNet" and ziehen(zurueck) == b)
    ckpt = Path(scratch)/"zwei_decoder_last.pt"
    b_model.net.save(str(ckpt))
    netz = PSPModel._load_net(str(ckpt))
    pruefe("4b _load_net: Checkpoint mit time_decoder.* → TwoDecoderNet, Gewichte gleich",
           type(netz).__name__ == "TwoDecoderNet"
           and all(torch.equal(x, y) for x, y in zip(b_model.net.state_dict().values(), netz.state_dict().values())))
    pfad.unlink()
    ckpt.unlink()
    print(f"\n{sum(ergebnisse)} von {len(ergebnisse)} Prüfungen bestanden", flush=True)
    return all(ergebnisse)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
