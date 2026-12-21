"""Startdatei für einen Warmstart mit Zeitklassen-Kopf auf anderen Daten (2026-12-02): head.edges_scaled aus edges_seconds mit dem Skalierer
des Ziel-Laufs neu rechnen (die Ziele im Training werden mit dessen Skalierer kodiert; die Grenze 0 s / 1 min ist kodiert nur 0,0004 breit,
schon 1 % Unterschied im Skalierer verschiebt kurze Abstände in falsche Klassen). Gezogen wird mit edges_seconds, davon unberührt.
Aufruf: <venv-python> <dieses Skript> QUELLE.pkl ZIEL.pkl SKALIERER_MODELL.pkl   (Skalierer = continuous_encoders['event_elapsed_time'] dieses Modells)"""
import sys
import warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription")
from prescriptive.helpers.datasets import add_paths  # noqa: E402
add_paths()
import torch  # noqa: E402
from prescriptive.estimators.psp_model import PSPModel  # noqa: E402
quelle, ziel, skal = PSPModel.load(sys.argv[1]), sys.argv[2], PSPModel.load(sys.argv[3])
s = skal.encoder_decoder.continuous_encoders["event_elapsed_time"]
head = quelle.net.time_decoder.gap_class_head
alt = head.edges_scaled.clone()
neu = (head.edges_seconds - float(s.mean_[0])) / float(s.scale_[0])
head.edges_scaled.copy_(neu.to(head.edges_scaled.dtype))
quelle.save(ziel)
print(f"edges_scaled neu (Skalierer mean {s.mean_[0]:.1f}, scale {s.scale_[0]:.1f}): max |Δ| {float((neu - alt).abs().max()):.5f}; gespeichert {ziel}")
