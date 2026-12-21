"""Kleiner echter BPIC17-Lauf mit v4, einschließlich Conformance-Alignments.

Aus dem Projektordner:
  process-simulation-engine/.venv/bin/python process-simulation-engine/kuenstliche_effekte/probe_v4.py --cases 120
  ... --output prescriptive/data/effekte_v4_probe
  ... --policy variierend  # Diagnose: beim ersten Besuch verschiedene zulässige Aktionen ausführen

Das eigene v4-Profil registriert alle Prozesspunkte. Standard: Bankverhalten.
Ohne und mit Effekten: gleiche Saat, gleiche Zuteilung.
Dies prüft die technische Anwendung und das Gesamtniveau; es schätzt keine kausalen Effekte einzelner Aktionen.
Ein optionaler neuer Ausgabeordner enthält Roh-Logs, Effektprotokoll und die Zusammenfassung. Kein Training.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import zlib


PROJECT = Path(__file__).resolve().parents[2]
ENGINE = PROJECT / "process-simulation-engine"
CATALOG = PROJECT / "prescriptive/data/catalog_effekte_v4.yaml"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=int, default=120)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--policy", choices=("bank", "variierend"), default="bank")
    parser.add_argument("--output", type=Path, help="Neuer Ordner für Logs und summary.json")
    args = parser.parse_args()
    if args.cases < 1:
        parser.error("--cases muss positiv sein")
    output = args.output.resolve() if args.output else None
    if output and output.exists():
        parser.error(f"Ausgabeordner existiert schon: {output}")
    # Matplotlib wird von den Simulator-Abhängigkeiten importiert; sein Cache bleibt im temporären Verzeichnis.
    import tempfile
    cache = tempfile.TemporaryDirectory(prefix="effekte-v4-matplotlib-")
    os.environ.setdefault("MPLCONFIGDIR", cache.name)

    os.environ["PSP_CATALOG"] = str(CATALOG)
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "TF_NUM_INTRAOP_THREADS", "TF_NUM_INTEROP_THREADS"):
        os.environ[key] = "1"
    sys.path[:0] = [str(ENGINE), str(PROJECT)]
    from prescriptive.helpers.datasets import add_paths, load_raw_log
    add_paths()
    import pandas as pd
    import interventions
    import kuenstliche_effekte as ke
    from preprocessing import preprocess
    from prescriptive.policies.konformanz_policy import abweichungen, projektion_events
    from simulation.dataset_simulator import Simulator, is_trained, model_folder

    if not is_trained(model_folder("bpic17")):
        parser.error("Vortrainiertes BPIC17-Simulatormodell fehlt")
    raw = load_raw_log("bpic17", interventions.catalog()["bpic17"]["event_log"])
    simulator = Simulator("bpic17", preprocess("bpic17", raw, verbose=False))
    print(simulator, flush=True)

    class ProbePolicy:
        def __init__(self):
            self.besucht = set()

        def choose(self, point, case, options, time, engine):
            schluessel = (point.name, case.case_id)
            erster_besuch = schluessel not in self.besucht
            self.besucht.add(schluessel)
            if args.policy == "variierend" and erster_besuch and len(options) > 1:
                # Eigene deterministische Zuteilung je Punkt: die Wahl an früheren Punkten selektiert nicht dieselbe
                # Fall-ID-Parität für alle späteren Punkte. Kein Eingriff in die Zufallsströme des Simulators.
                index = zlib.crc32(f"{point.name}:{case.case_id}".encode()) % len(options)
                return options[index]
            return None  # Bankverhalten; die Engine protokolliert die verfügbaren Optionen trotzdem.

    try:
        ke.deaktivieren()
        ohne, _ = simulator.run(args.cases, policy=ProbePolicy(), seed=args.seed)
        print(f"Ohne Effekte: {len(ohne)} Events; starte v4 ...", flush=True)
        effekte = ke.laden(ke.HERE / "effekte_v4.yaml")
        ke.aktivieren(effekte)
        mit, choices = simulator.run(args.cases, policy=ProbePolicy(), seed=args.seed)
        protokoll = pd.DataFrame(ke.LETZTE_ENGINE.effect_log)
    finally:
        ke.deaktivieren()

    def kennzahlen(events):
        zeiten = events.groupby("case:concept:name")["time:timestamp"].agg(["min", "max"])
        dlz = (zeiten["max"] - zeiten["min"]).dt.total_seconds() / ke.DAY
        abw = [abweichungen(projektion_events(fall.to_dict("records")))
               for _, fall in events.groupby("case:concept:name", sort=False)]
        return {"faelle": int(len(zeiten)), "events": int(len(events)), "dlz_tage_mittel": float(dlz.mean()),
                "abweichungen_je_fall": float(sum(abw) / len(abw)), "anteil_konform": float(sum(a == 0 for a in abw) / len(abw))}

    punkte = []
    if not protokoll.empty:
        for (punkt, option), teil in protokoll.groupby(["point", "option"]):
            punkte.append({"punkt": punkt, "option": option, "besuche": len(teil),
                           "mit_regel": int(teil.regeln.map(bool).sum()),
                           "tage_vorgegeben": float(teil.tage.sum()), "tage_angewandt": float(teil.angewandt_tage.sum()),
                           "protokoll_manipulationen": int(teil.abweichung_angewandt.sum()),
                           "regeln": sorted({name for regeln in teil.regeln for name in regeln})})
    wahlpunkte = [{"punkt": punkt, "besuche": len(teil), "mit_mindestens_zwei_optionen": int((teil.options >= 2).sum())}
                 for punkt, teil in choices.groupby("point")]
    summary = {"seed": args.seed, "cases": args.cases, "policy": args.policy, "catalog": str(CATALOG),
               "effekte": str(ke.HERE / "effekte_v4.yaml"), "wahlpunkte": wahlpunkte,
               "ohne": kennzahlen(ohne), "v4": kennzahlen(mit), "punkte": punkte,
               "hinweis": "Technische Probe; keine Effektschätzung je Aktion oder Pareto-Auswertung."}
    if output:
        output.mkdir(parents=True, exist_ok=False)
        ohne.to_pickle(output / "ohne_raw.pkl")
        mit.to_pickle(output / "v4_raw.pkl")
        protokoll.to_csv(output / "effekte.csv", index=False)
        (output / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2, ensure_ascii=False), flush=True)
    cache.cleanup()


if __name__ == "__main__":
    main()
