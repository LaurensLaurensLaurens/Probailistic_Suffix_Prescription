"""BPIC17-Sim-v4-Kontext: RCT-Datensatz erzeugen, anschließend ein ZZ-Modell von Grund auf trainieren.

Standard: 60.000 Fälle in zwei unabhängigen Simulatorläufen zu je 30.000; an jedem verfügbaren Prozesspunkt
RCTPolicy(delta=0), gleichverteilt unter den zulässigen Aktionen, einschließlich wiederholter Entscheidungen.
Effekte und Laufkatalog werden vor Beginn kopiert. Kein Zugriff auf frühere Trainings- oder RCT-Ausgaben.
70 Epochen, TF 1 für Epoche 1–20, danach −0,02 bis TF 0 in Epoche 70; LR 1e-4 fest, Decoder 60.
Test/Validierung nach dem bisherigen Schema (20 % Test, 15 % Validierung, 65 % Training nach Fällen).

Aus dem Projektordner:
  process-simulation-engine/.venv/bin/python -u prescriptive/scripts/train_sim_v4_rct.py
Die Ausgabeordner müssen neu sein. mode generate wird intern als eigener CPU-Prozess ausgeführt.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "process-simulation-engine"
DEFAULT_OUT = ROOT / "prescriptive/scripts/results_100k/bpic17_sim_v4_kontext_rct60k_20261203"
DEFAULT_DATA = ROOT / "prescriptive/data/rct_bpic17_sim_v4_kontext_60k"
DEFAULT_TAG = "bpic17_sim_v4_kontext_rct60k_zz_tf20_abfall_teil1"


def now():
    return datetime.now(ZoneInfo("Europe/Vienna")).isoformat(timespec="seconds")


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    temporary.replace(path)


def note(out, message):
    line = f"{now()} {message}"
    with (out / "fortschritt.log").open("a") as handle:
        handle.write(line + "\n")
    print(line, flush=True)


def cpu_environment(catalog):
    os.environ["PSP_CATALOG"] = str(catalog)
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "TF_NUM_INTRAOP_THREADS", "TF_NUM_INTEROP_THREADS"):
        os.environ[key] = "1"
    sys.path[:0] = [str(ENGINE), str(ROOT)]


def simulate_one(job):
    run, cases, seed, catalog, effects, folder, *extra = job
    case_prefix = extra[0] if extra else "V4R"
    cpu_environment(catalog)
    import pandas as pd
    import kuenstliche_effekte as ke
    from prescriptive.helpers.datasets import add_paths, load_raw_log
    add_paths()
    import interventions
    from preprocessing import preprocess
    from prescriptive.policies.rct_policy import RCTPolicy
    from simulation.dataset_simulator import Simulator, is_trained, model_folder

    if not is_trained(model_folder("bpic17")):
        raise RuntimeError("Vortrainiertes BPIC17-Simulatormodell fehlt")
    raw = load_raw_log("bpic17", interventions.catalog()["bpic17"]["event_log"])
    simulator = Simulator("bpic17", preprocess("bpic17", raw, verbose=False))
    del raw
    ke.aktivieren(ke.laden(effects))
    policy = RCTPolicy([seed, 1], delta=0.0)
    started = time.monotonic()
    print(f"RCT-Lauf {run}: {cases:,} Fälle, Seed {seed}; {simulator}", flush=True)

    def observe(timestamp, engine):
        print(f"RCT-Lauf {run}: {len(engine.events):,} Events, {len(engine.cases):,} aktive Fälle, "
              f"{time.monotonic() - started:.0f} s", flush=True)

    events, choices = simulator.run(cases, policy=policy, seed=seed, observer=observe, observe_hours=24 * 30)
    effects_log = pd.DataFrame(ke.LETZTE_ENGINE.effect_log)
    if events["case:concept:name"].nunique() != cases:
        raise RuntimeError(f"RCT-Lauf {run}: falsche Fallzahl")
    if choices.empty or choices.choice.isna().any():
        raise RuntimeError(f"RCT-Lauf {run}: fehlende randomisierte Entscheidungen")
    prefix = f"{case_prefix}{run}_"
    events["rct"] = events["case:concept:name"].isin(policy.randomized)
    events["case:concept:name"] = prefix + events["case:concept:name"].astype(str)
    choices["case"] = prefix + choices["case"].astype(str)
    effects_log["case"] = prefix + effects_log["case"].astype(str)
    folder = Path(folder)
    events.to_pickle(folder / f"run{run}_raw.pkl")
    choices.to_pickle(folder / f"run{run}_choices.pkl")
    effects_log.to_pickle(folder / f"run{run}_effekte.pkl")
    summary = {"run": run, "cases": cases, "events": len(events), "seed": seed,
               "cases_with_randomized_decision": len(policy.randomized), "decisions": len(choices),
               "truncated_cases": len(ke.LETZTE_ENGINE.truncated_cases), "elapsed_seconds": time.monotonic() - started,
               "points": [{"point": p, "option": o, "decisions": len(part),
                           "with_multiple_feasible_options": int((part.options >= 2).sum())}
                          for (p, o), part in choices.groupby(["point", "choice"])]}
    write_json(folder / f"run{run}_summary.json", summary)
    print(f"RCT-Lauf {run} fertig: {len(events):,} Events, {len(choices):,} Entscheidungen", flush=True)
    return summary


def generate(args):
    cpu_environment(args.catalog)
    import pandas as pd
    args.data.mkdir(parents=True, exist_ok=False)
    cases_per_run = args.cases // args.runs
    jobs = [(r, cases_per_run, args.seed + 1000 + r, str(args.catalog), str(args.effects), str(args.data), args.case_prefix)
            for r in range(args.runs)]
    with ProcessPoolExecutor(max_workers=min(args.workers, args.runs), mp_context=multiprocessing.get_context("spawn")) as pool:
        summaries = list(pool.map(simulate_one, jobs))
    events = pd.concat([pd.read_pickle(args.data / f"run{r}_raw.pkl") for r in range(args.runs)], ignore_index=True)
    if events["case:concept:name"].nunique() != args.cases:
        raise RuntimeError("Gesamtzahl der RCT-Fälle stimmt nicht")
    events.to_pickle(args.data / "log_raw.pkl.tmp")
    (args.data / "log_raw.pkl.tmp").replace(args.data / "log_raw.pkl")
    metadata = {"dataset": args.dataset_name, "design": "RCT, delta=0, alle verfügbaren Prozesspunkte bei jedem Besuch",
                "cases": args.cases, "events": len(events), "runs": summaries, "catalog": str(args.catalog),
                "effects": str(args.effects), "cases_without_decision": int(events.groupby("case:concept:name").rct.first().eq(False).sum()),
                "catalog_sha256": hashlib.sha256(args.catalog.read_bytes()).hexdigest(),
                "effects_sha256": hashlib.sha256(args.effects.read_bytes()).hexdigest(), "completed": now()}
    write_json(args.data / "rct.json", metadata)
    print(f"RCT-Datensatz gespeichert: {args.cases:,} Fälle, {len(events):,} Events; {args.data / 'log_raw.pkl'}", flush=True)


def training_command(args):
    return [sys.executable, "-u", str(ROOT / "prescriptive/scripts/train_psp_real.py"),
            "--tag", args.tag, "--cases", "0", "--epochs", str(args.epochs), "--learning-rate", "1e-4",
            "--point-weight", "3", "--catalog-points", "--suffix-size", "60", "--statics-without-future",
            "--time-from", "gaps", "--counters", "--time-on-event", "--option-in-encoder-after-training",
            "--tf-step", str(args.tf_step), "--tf-hold-epochs", str(args.tf_hold_epochs), "--constant-lr", "--seed", str(args.seed),
            "--log-pickle", str(args.data / "log_raw.pkl"), "--load-chunks", "16", "--load-share", "1.0"]


def train_existing(args):
    """Geprüften, bereits erzeugten RCT-Datensatz verwenden; Daten und Konfigurationskopien nur lesen."""
    metadata = json.loads((args.data / "rct.json").read_text())
    if metadata["cases"] != args.cases or metadata["dataset"] != args.dataset_name:
        raise ValueError("RCT-Datensatz passt nicht zur angeforderten Fallzahl/Version")
    args.catalog = Path(metadata["catalog"]).resolve()
    args.effects = Path(metadata["effects"]).resolve()
    for path, key in ((args.catalog, "catalog_sha256"), (args.effects, "effects_sha256")):
        if hashlib.sha256(path.read_bytes()).hexdigest() != metadata[key]:
            raise ValueError(f"Konfigurationskopie wurde seit RCT-Erzeugung verändert: {path}")
    folder = ROOT / f"prescriptive/models/psp_training_{args.tag}"
    final_model = ROOT / f"prescriptive/models/psp_model_durchlaufzeit_{args.tag}.pkl"
    for target in (folder, final_model, args.out / "lauf.json", args.out / "training.log"):
        if target.exists():
            raise FileExistsError(f"Trainingsausgabe existiert bereits: {target}")
    args.out.mkdir(parents=True, exist_ok=True)
    cache = args.out / "matplotlib"
    cache.mkdir(exist_ok=True)
    environment = {**os.environ, "PSP_CATALOG": str(args.catalog), "MPLCONFIGDIR": str(cache), "PYTHONUNBUFFERED": "1",
                   "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    command = training_command(args)
    manifest = {"dataset": args.dataset_name, "status": "training", "started": now(), "pipeline_pid": os.getpid(),
                "cases": args.cases, "events": metadata["events"], "tag": args.tag, "epochs": args.epochs,
                "tf_hold_epochs": args.tf_hold_epochs, "tf_step": args.tf_step, "learning_rate": 1e-4, "data": str(args.data),
                "catalog": str(args.catalog), "effects": str(args.effects), "train_command": command,
                "checkpoint": str(folder / "resume.pt"), "final_model": str(final_model),
                "tf_plan": [{"epoch": e, "tf": round(max(0, 1 - max(0, e - args.tf_hold_epochs) * args.tf_step), 8)}
                            for e in range(1, args.epochs + 1)]}
    write_json(args.out / "lauf.json", manifest)
    note(args.out, f"Training auf vorhandenem RCT-Datensatz startet: {args.dataset_name}, {args.cases:,} Fälle, {args.epochs} Epochen")
    try:
        with (args.out / "training.log").open("w") as handle:
            subprocess.run(command, cwd=ENGINE, env=environment, stdout=handle, stderr=subprocess.STDOUT, check=True)
        if not final_model.exists():
            raise RuntimeError("Training endete ohne fertiges Modell")
        manifest.update(status="completed", completed=now())
        note(args.out, f"Training abgeschlossen: {final_model}")
    except BaseException as error:
        manifest.update(status="failed", failed=now(), error=str(error))
        note(args.out, f"Lauf abgebrochen: {error}")
        raise
    finally:
        write_json(args.out / "lauf.json", manifest)


def pipeline(args):
    tag_folder = ROOT / f"prescriptive/models/psp_training_{args.tag}"
    final_model = ROOT / f"prescriptive/models/psp_model_durchlaufzeit_{args.tag}.pkl"
    for taken in (args.out, args.data, tag_folder, final_model):
        if taken.exists():
            raise FileExistsError(f"Ausgabe existiert bereits: {taken}")
    args.out.mkdir(parents=True, exist_ok=False)
    source_catalog = args.catalog or ROOT / "prescriptive/data/catalog_effekte_v4.yaml"
    source_effects = args.effects or ENGINE / "kuenstliche_effekte/effekte_v4.yaml"
    args.catalog = args.out / "catalog.yaml"
    args.effects = args.out / source_effects.name
    shutil.copy2(source_catalog, args.catalog)
    shutil.copy2(source_effects, args.effects)
    cache = args.out / "matplotlib"
    cache.mkdir()
    environment = {**os.environ, "PSP_CATALOG": str(args.catalog), "MPLCONFIGDIR": str(cache), "PYTHONUNBUFFERED": "1",
                   "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    train_command = training_command(args)
    manifest = {"dataset": args.dataset_name, "status": "generating_rct", "started": now(),
                "cases": args.cases, "runs": args.runs, "workers": args.workers, "seed": args.seed, "tag": args.tag,
                "epochs": args.epochs, "tf_hold_epochs": args.tf_hold_epochs, "tf_step": args.tf_step, "learning_rate": 1e-4,
                "pipeline_pid": os.getpid(),
                "tf_plan": [{"epoch": e, "tf": round(max(0, 1 - max(0, e - args.tf_hold_epochs) * args.tf_step), 8)}
                            for e in range(1, args.epochs + 1)],
                "catalog": str(args.catalog), "effects": str(args.effects), "data": str(args.data),
                "train_command": train_command, "checkpoint": str(tag_folder / "resume.pt"), "final_model": str(final_model)}
    write_json(args.out / "lauf.json", manifest)
    note(args.out, f"RCT-Erzeugung beginnt: {args.runs} × {args.cases // args.runs:,} Fälle; danach {args.epochs} Epochen ZZ")
    try:
        generation_command = [sys.executable, "-u", str(Path(__file__).resolve()), "--mode", "generate", "--cases", str(args.cases),
                              "--runs", str(args.runs), "--workers", str(args.workers), "--seed", str(args.seed),
                              "--catalog", str(args.catalog), "--effects", str(args.effects), "--data", str(args.data),
                              "--dataset-name", args.dataset_name, "--case-prefix", args.case_prefix]
        with (args.out / "rct_erzeugen.log").open("w") as handle:
            subprocess.run(generation_command, cwd=ENGINE, env=environment, stdout=handle, stderr=subprocess.STDOUT, check=True)
        metadata = json.loads((args.data / "rct.json").read_text())
        if metadata["cases"] != args.cases:
            raise RuntimeError("RCT-Datensatz hat eine unerwartete Fallzahl")
        manifest.update(status="training", generation_completed=now(), events=metadata["events"])
        write_json(args.out / "lauf.json", manifest)
        note(args.out, f"RCT gespeichert ({args.cases:,} Fälle, {metadata['events']:,} Events); ZZ-Training startet")
        with (args.out / "training.log").open("w") as handle:
            subprocess.run(train_command, cwd=ENGINE, env=environment, stdout=handle, stderr=subprocess.STDOUT, check=True)
        if not final_model.exists():
            raise RuntimeError("Training endete ohne fertiges Modell")
        manifest.update(status="completed", completed=now())
        write_json(args.out / "lauf.json", manifest)
        note(args.out, f"Training abgeschlossen: {final_model}")
    except BaseException as error:
        manifest.update(status="failed", failed=now(), error=str(error))
        write_json(args.out / "lauf.json", manifest)
        note(args.out, f"Lauf abgebrochen: {error}")
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=("pipeline", "generate", "train-existing"), default="pipeline")
    parser.add_argument("--cases", type=int, default=60000)
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--epochs", type=int, default=70)
    parser.add_argument("--tf-hold-epochs", type=int, default=20)
    parser.add_argument("--tf-step", type=float, default=0.02)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--tag", default=DEFAULT_TAG)
    parser.add_argument("--dataset-name", default="bpic17_sim_v4_kontext")
    parser.add_argument("--case-prefix", default="V4R")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--effects", type=Path)
    args = parser.parse_args()
    if min(args.cases, args.runs, args.workers, args.epochs, args.tf_hold_epochs) < 1 or args.cases % args.runs or args.tf_step < 0:
        parser.error("Positive Größen und durch --runs teilbare Fallzahl erforderlich")
    args.out, args.data = args.out.resolve(), args.data.resolve()
    if args.mode == "generate":
        if args.catalog is None or args.effects is None:
            parser.error("generate braucht --catalog und --effects")
        args.catalog, args.effects = args.catalog.resolve(), args.effects.resolve()
        generate(args)
    elif args.mode == "train-existing":
        train_existing(args)
    else:
        pipeline(args)


if __name__ == "__main__":
    main()
