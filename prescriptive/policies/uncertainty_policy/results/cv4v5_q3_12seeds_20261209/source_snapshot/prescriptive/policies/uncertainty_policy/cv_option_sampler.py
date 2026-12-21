"""CV/ERM sampling with one independently trained network per point and option.

Outcome scoring, common random numbers, dropout groups and the bank mixture use
the preceding Laurens-1TF1 CV run's implementation. Only network routing changes.
Missing networks fail the run rather than silently falling back to the bank.
"""
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
from pathlib import Path

import numpy as np

from .cv_sampler import CVSampler as BaseCVSampler
from .cv_sampler import FIELDS, OutcomeDraws, _sample, mix_bank_outcomes
from .sampler import SamplingFailure, _load, _sha
from .statistics import BASELINE


def load_routes(checkpoint):
    checkpoint = Path(checkpoint).resolve()
    entries = json.loads((checkpoint / 'option_networks.json').read_text())['networks']
    routes = {}
    for entry in entries:
        key = (entry['point'], entry['token'])
        if key in routes:
            raise ValueError(f'Duplicate option network: {key}')
        folder = (checkpoint / entry['checkpoint']).resolve()
        if not folder.is_relative_to(checkpoint):
            raise ValueError('Option checkpoint must be inside the bundle')
        for name, digest in entry['sha256'].items():
            if _sha(folder / name) != digest:
                raise ValueError(f'Option checkpoint fingerprint changed: {folder / name}')
        routes[key] = {**entry, 'folder': str(folder)}
    if not routes:
        raise ValueError('No option networks')
    return routes


class NetworkRouter:
    def __init__(self, routes, catalog, K):
        self.routes, self.catalog, self.K = routes, catalog, K
        self.models = {}

    def get(self, point, option):
        from interventions import option_token
        key = (point, option_token(option))
        if key not in self.routes:
            raise ValueError(f'Missing trained network for {key}')
        if key not in self.models:
            self.models[key] = _load(self.routes[key]['folder'], self.catalog, self.K, 'shared')
        return self.models[key]


def _initialize(routes, catalog, K, process_model, caps, default_cap):
    global ROUTER, PROCESS_MODEL, CAPS, DEFAULT_CAP
    ROUTER = NetworkRouter(routes, catalog, K)
    PROCESS_MODEL, CAPS, DEFAULT_CAP = process_model, caps, default_cap


def _evaluate(job):
    point, *sample_job = job
    return _sample(ROUTER.get(point, sample_job[1]), PROCESS_MODEL, CAPS, DEFAULT_CAP, sample_job)


class OptionCVSampler(BaseCVSampler):
    def __init__(self, checkpoint, process_model, reference, *, catalog=None, K=10,
                 J=30, workers=15, draw_splits=5, horizon=100, seed=42):
        if workers < 1:
            raise ValueError('Positive worker count required')
        checkpoint = Path(checkpoint).resolve()
        self.routes = load_routes(checkpoint)
        super().__init__(checkpoint, process_model, reference, catalog=catalog, K=K, J=J,
                         workers=1, draw_splits=draw_splits, horizon=horizon, seed=seed)
        catalog = Path(catalog).resolve()
        from interventions import option_token
        expected = {(p.name, option_token(o)) for p in self.model.points.values() for o in p.options}
        if set(self.routes) != expected:
            raise ValueError(f'Option coverage differs: missing={expected-set(self.routes)}, extra={set(self.routes)-expected}')
        self.router = NetworkRouter(self.routes, str(catalog), K)
        self.workers = workers
        self.design.update(model='Laurens-1TF1 ep15, option T-learner',
                           network_count=len(self.routes),
                           network_routing='one independent network per (point, option token)',
                           option_networks_sha256=_sha(checkpoint / 'option_networks.json'),
                           option_networks=[{k: v for k, v in entry.items() if k != 'folder'}
                                            for entry in self.routes.values()],
                           option_sampling_source_sha256=_sha(__file__))
        self.pool = (ProcessPoolExecutor(max_workers=workers,
                     mp_context=multiprocessing.get_context('spawn'), initializer=_initialize,
                     initargs=(self.routes, str(catalog), K, self.process_model, self.caps, self.default_cap))
                     if workers > 1 else None)

    def sample(self, point, events, options, time, weights):
        if not options or not self.knows(point):
            raise SamplingFailure('Unknown point or no available options')
        from interventions import option_token
        selected_routes = {o: self.routes[(point.name, option_token(o))]['id'] for o in options}
        seed = int(self.rng.integers(2**31 - 1))
        n = self.K * self.J
        blocks = [(int(x[0]), int(x[-1])+1)
                  for x in np.array_split(np.arange(n), min(n, self.draw_splits)) if len(x)]
        jobs = [(point.name, events, option, seed, n, begin, end, self.horizon)
                for option in options for begin, end in blocks]
        rows = (list(self.pool.map(_evaluate, jobs)) if self.pool else
                [_sample(self.router.get(point.name, job[2]), self.process_model,
                         self.caps, self.default_cap, job[1:]) for job in jobs])
        draws = {}
        for i, option in enumerate(options):
            selected = rows[i*len(blocks):(i+1)*len(blocks)]
            draws[option] = OutcomeDraws(**{
                name: np.concatenate([r[name] for r in selected]).reshape(self.K, self.J)
                for name in FIELDS})
        baseline, indices = mix_bank_outcomes(draws, weights, np.random.default_rng([seed, 27183]))
        draws[BASELINE] = baseline
        self.last_sampling = {'seed': seed, 'bank_weights': dict(weights),
                              'bank_action_indices': indices.tolist(), 'option_networks': selected_routes,
                              'actual_network_suffixes': len(options)*n, 'baseline_mixture_suffixes': n,
                              'truncated_suffixes': int(sum(np.sum(draws[o].truncated) for o in options)),
                              'capped_gaps': int(sum(np.sum(draws[o].capped) for o in options))}
        return draws
