"""Zufallslauf: an allen fünf Prozesspunkten bei jedem Besuch gleichverteilt unter den zulässigen Optionen wählen.

Gleicher Aufbau wie der Bank-Lauf der uncertainty_policy (Simulator v5-Effekte, Einlauf 700, Auslauf 1300, 200 bewertete
Fälle, gleicher Seed) → gleiche Ankünfte/Fallattribute wie Bank und Policy. Eigener Zufallsstrom der Policy.
Ausgabe je Seed: events.pkl, cases.csv (Durchlaufzeit, Abweichungen, Fitness), result.json.
"""
import argparse, json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/online_200_ep22_q80_20261207_1144'
MODEL_MIN = 3  # kürzester Modellweg (Modellzüge für die leere Spur)


class RandomPolicy:
    def __init__(self, seed):
        import numpy as np
        self.rng = np.random.default_rng(seed); self.counts = {}
    def choose(self, point, case, options, time, engine):
        if point.kind != 'control_flow' or len(options) < 2:
            return None
        choice = options[int(self.rng.integers(len(options)))]
        key = f'{point.name}:{choice}'; self.counts[key] = self.counts.get(key, 0) + 1
        return choice


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed', type=int, required=True); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--n-cases', type=int, default=200); p.add_argument('--warmup', type=int, default=700)
    p.add_argument('--cooldown', type=int, default=1300)
    a = p.parse_args(); a.out = a.out.resolve(); a.out.mkdir(parents=True, exist_ok=False)  # Simulator wechselt das Arbeitsverzeichnis
    os.environ.update(PSP_CATALOG=str(RUN/'catalog.yaml'), CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='1',
                      MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', TF_CPP_MIN_LOG_LEVEL='3', MPLCONFIGDIR=str(a.out/'matplotlib'))
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    import pandas as pd
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator
    import kuenstliche_effekte as ke
    from prescriptive.policies.uncertainty_policy.evaluation import case_metrics, summarize_cases
    from prescriptive.policies.konformanz_policy import projektion_events
    started = time.perf_counter()
    raw, _, _ = load_dataset('bpic17'); simulator = Simulator('bpic17', preprocess('bpic17', raw, verbose=False)); del raw
    assert len(simulator.points) == 5 and all(pt.kind == 'control_flow' for pt in simulator.points)
    ke.aktivieren(ke.laden(RUN/'effekte_v5.yaml'))
    policy = RandomPolicy(a.seed + 777)
    events, choices = simulator.run(a.warmup+a.n_cases+a.cooldown, policy=policy,
                                    window=(a.warmup, a.warmup+a.n_cases), seed=a.seed)
    num = events['case:concept:name'].astype(str).str.rsplit('_', n=1).str[-1].astype(int)
    events = events[num.ge(a.warmup) & num.lt(a.warmup+a.n_cases)].copy()
    assert events['case:concept:name'].nunique() == a.n_cases
    truncated = set(map(str, ke.LETZTE_ENGINE.truncated_cases))
    model = ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn'
    cases = case_metrics(events, truncated, model)
    lengths = {str(c): len(projektion_events(g.to_dict('records'))) for c, g in events.groupby('case:concept:name')}
    cases['projected_length'] = cases.case.map(lengths)
    cases['fitness'] = 1 - cases.conformance_deviations/(cases.projected_length+MODEL_MIN)
    events.to_pickle(a.out/'events.pkl'); cases.to_csv(a.out/'cases.csv', index=False)
    result = {**summarize_cases(cases), 'mean_fitness': float(cases.fitness.mean()),
              'q25_fitness': float(cases.fitness.quantile(.25)), 'seed': a.seed, 'policy': 'uniform random, every visit',
              'random_choices': policy.counts, 'elapsed_seconds': time.perf_counter()-started}
    (a.out/'result.json').write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print('RESULT', json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
