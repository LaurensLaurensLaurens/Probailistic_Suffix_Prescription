"""Die Hülle k3x4sw0sv (sw0-Netze + Suffix-Verlust, auf dem Simulator-Log v3 ×4 trainiert; bestes PSP bei der Konformität,
konformanz_sw0sv 76,8 %) in der Durchlaufzeit-Aufgabe im BPIC17-Simulator ohne Effekte, Aufbau F wie modellvergleich_20261116/f_zwoelf_seeds.py
(12 Seeds × 200 Fälle, 300 Ziehungen fest, first_only nachlegen, PSPPolicy). 2026-11-27, Nutzer: „und dieses Netz nun, bei der
Durchlaufzeit an diesen 4 Punkten? Also dort, wo +2,6 Tage das Optimum war“.
f_zwoelf_seeds.py bleibt unverändert (lief beim Start in einer anderen Sitzung): dieses Skript trägt nur den Arm olsw0sv_fest300 in
MODELS/COST ein und ruft dessen main() auf; Ergebnisse wie alle Arme in modellvergleich_20261116/f_zwoelf_seeds/olsw0sv_fest300_seed<s>/.
Die Zeilen auf Modulebene laufen bei spawn auch in jedem Arbeitsprozess (als __mp_main__), so kennt auch job() den Arm.
Aufruf im Ordner process-simulation-engine: .venv/bin/python -u <dieses Skript> --arms olsw0sv_fest300 --seeds 0-11 --workers 8
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT/"prescriptive/scripts/results_100k/modellvergleich_20261116"))
import f_zwoelf_seeds as f  # noqa: E402

f.MODELS["olsw0sv"] = ROOT/"prescriptive/models/psp_model_durchlaufzeit_option_learner_k3x4sw0sv_schlank_crn.pkl"
f.COST["olsw0sv_fest300"] = 45

if __name__ == "__main__":
    f.main()
