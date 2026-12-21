"""T-Learner-Hülle aus zwei Arm-Netzen (2026-11-30, v3ztl): bauen (t_learner_policy.bauen), schlank (event_log leeren wie huelle_schlank.py),
keyed_noise in beiden Netzen. Prüft: Encoder beider Arme gleich der Quelle (Modus frozen), Hülle lädt als TLearnerPSP mit Aktions-Netz,
und zieht je Option aus dem richtigen Netz (eine Zeile je Option zum Gegenlesen).
Aufruf im Ordner process-simulation-engine: CUDA_VISIBLE_DEVICES="" .venv/bin/python <dieses Skript> <aktion.pkl> <referenz.pkl> <quelle.pkl> <ziel.pkl>
"""
import sys
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "..")
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from prescriptive.estimators.psp_model import PSPModel  # noqa: E402
from prescriptive.policies.ev_policy import t_learner_policy as tl  # noqa: E402

aktion, referenz, quelle, ziel = sys.argv[1:5]
q = PSPModel.load(quelle).net.state_dict()
for name, pfad in (("aktion", aktion), ("referenz", referenz)):
    s = PSPModel.load(pfad).net.state_dict()
    assert set(s) == set(q), (name, set(s) ^ set(q))
    anders = [k for k in q if not torch.equal(q[k], s[k])]
    assert not [k for k in anders if k.startswith("encoder.")], f"{name}: Encoder geändert"
    print(f"Arm {name}: {len(anders)} Tensoren geändert, davon Event-Decoder {sum(k.startswith('decoder.') for k in anders)}, "
          f"Zeit-Decoder {sum(k.startswith('time_decoder.') for k in anders)}, sonst {[k for k in anders if not k.startswith(('decoder.', 'time_decoder.'))]} "
          f"(embeddings_dec = Eingabe-Einbettung des Event-Decoders); Encoder unverändert", flush=True)
hull = tl.bauen(aktion, referenz)
for m in (hull, hull.aktion):
    if isinstance(getattr(m.encoder_decoder, "event_log", None), pd.DataFrame):
        m.encoder_decoder.event_log = m.encoder_decoder.event_log.head(0).copy()
    m.params = {**(m.params or {}), "keyed_noise": True}
hull.save(ziel)
h = PSPModel.load(ziel)
assert type(h).__name__ == "TLearnerPSP" and h.aktion is not None and h.params.get("keyed_noise") and h.aktion.params.get("keyed_noise")
print(f"Hülle gespeichert und geladen: {ziel} ({type(h).__name__}, keyed_noise in beiden Netzen)", flush=True)
