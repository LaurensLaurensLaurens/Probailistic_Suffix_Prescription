"""CV/ERM-Policy mit dem Option-Learner olsv (8 Netze, je Wahlpunkt und Option eins; echter BPIC17-Log) (2026-12-08).

Nutzer 08.12.: dieselbe Policy wie cv_zztf1 (cv_policy.CVPolicy, Schwellen, Bewertung, Masken, Horizont, Deckel, s_T),
nur mit den 8 Netzen von olsv/olsvcf (T-Learner je (Wahlpunkt, Option), warm vom ZZ-TF1, Suffix-Verlust, keyed_noise;
Hülle prescriptive/models/psp_model_durchlaufzeit_option_learner_sv_crn.pkl, siehe ev_policy/option_learner_policy.py).
Der Causal Forest von olsvcf ist NICHT Teil davon; Rückfall bleibt die Bank wie bei cv_zztf1.

Ziehung je Option wie cv_encoder._sample (option_as 'encoder': erst der Abstand des Options-Events, dann der Rest),
nur aus dem Netz dieser Option. Gleiche Saat je Entscheidung für alle Optionen: dieselben Encoder-Maskensätze und
dieselbe eine Decoder-Maske (Maskensaat aus dem Torch-Strom nach manual_seed; alle Netze haben dieselbe Architektur
und dieselben Schichtnamen), dieselben Prozess-Zufallszahlen (keyed_noise).

Speicher: jedes Netz trägt den kodierten Log mit (encoder_decoder.event_log); die Hülle belegt ~3,9 GB je Prozess.
slim_hull() leert den Log (nur beim Training gelesen, siehe results_100k/kuenstliche_effekte_20261120/huelle_schlank.py)
und teilt byte-gleiche Teile (encoder_decoder, reference) zwischen den Netzen; check_slim() prüft gleiche Ziehungen.
"""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import pickle
import sys

import numpy as np

from .cv_encoder import _sample, _with_horizon
from .cv_sampler import FIELDS, OutcomeDraws, mix_bank_outcomes
from .sampler import SamplingFailure, _sha
from .statistics import BASELINE

ROOT = Path(__file__).resolve().parents[3]
OLSV_HULL = ROOT/'prescriptive/models/psp_model_durchlaufzeit_option_learner_sv_crn.pkl'


def _digest(value):
    return hashlib.sha256(pickle.dumps(value, protocol=pickle.HIGHEST_PROTOCOL)).hexdigest()


def slim_hull(source, target):
    """Schlanke Kopie der Hülle: event_log leer, byte-gleiche encoder_decoder/reference zwischen den Netzen geteilt."""
    import pandas as pd
    from prescriptive.estimators.psp_model import PSPModel
    hull = PSPModel.load(str(source))
    nets = list(dict.fromkeys(hull.netze.values()))
    if len(nets) != 8:raise ValueError(f'Option-Learner mit 8 Netzen erwartet, gefunden {len(nets)}')
    for model in [hull]+nets:
        ed = model.encoder_decoder
        if isinstance(getattr(ed, 'event_log', None), pd.DataFrame):
            ed.event_log = ed.event_log.head(0).copy()
    shared = {}
    for name in ('encoder_decoder', 'reference'):
        digests = [_digest(getattr(net, name)) for net in nets]
        same = len(set(digests)) == 1
        if same:
            for net in nets[1:]:setattr(net, name, getattr(nets[0], name))
            if getattr(hull, name) is not getattr(nets[0], name) and _digest(getattr(hull, name)) == digests[0]:
                setattr(hull, name, getattr(nets[0], name))
        shared[name] = {'shared': same, 'distinct_digests': len(set(digests))}
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    hull.save(str(target))
    return {'source': str(source), 'source_sha256': _sha(source), 'target': str(target), 'target_sha256': _sha(target),
            'source_mb': Path(source).stat().st_size/1e6, 'target_mb': target.stat().st_size/1e6, 'shared': shared,
            'nets': {f'{p}|{t}': getattr(hull, 'option_learner', {}).get(f'{p}|{t}') for p, t in hull.netze}}


def check_slim(original, slim, catalog, events_file, K=10, J=3, horizon=100):
    """Gleiche Ziehungen aus Original- und schlanker Hülle: je Kontrollflusspunkt ein Prefix (bis zum Entscheidungs-Event)
    aus einem Simulatorlauf, je Option K·J Suffixe aus dem Netz dieser Option mit fester Saat, Masken wie im Lauf."""
    import pandas as pd
    import torch
    first = load_hull(str(original), catalog, K, horizon)
    second = load_hull(str(slim), catalog, K, horizon)
    import interventions
    from types import SimpleNamespace
    events = pd.read_pickle(events_file)
    events['token'] = events['concept:name'].astype(str)+'|'+events['lifecycle:transition'].astype(str)
    columns = [c for c in events.columns if c != 'token']
    report = []
    for point in [p for p in interventions.choice_points('bpic17') if p.kind == 'control_flow']:
        decision = f'{point.activity}|{point.lifecycle}'
        options = {interventions.option_token(o) for o in point.options}
        prefix = None
        for _, part in events.groupby('case:concept:name', sort=False):
            tokens = part['token'].tolist()
            hits = [i for i in range(len(tokens)-1) if tokens[i] == decision and tokens[i+1] in options]
            if hits:
                rows = part.iloc[:hits[0]+1]
                prefix = [{k: v for k, v in r.items() if not (isinstance(v, float) and np.isnan(v))}
                          for r in rows[columns].to_dict('records')]
                now = pd.Timestamp(rows['time:timestamp'].iloc[-1]).timestamp()
                break
        if prefix is None:raise ValueError(f'Kein Prefix für {point.name}')
        spec = SimpleNamespace(name=point.name, kind=point.kind, activity=point.activity, lifecycle=point.lifecycle,
                               options=tuple(point.options))
        for option in point.options:
            drawn = []
            for hull in (first, second):
                net = net_for(hull, point.name, option)
                torch.manual_seed(20261208)
                net._dropout_draw_slice = {'total_draws': K*J, 'indices': list(range(K*J))}
                try:
                    result, _ = net.option_suffixes_many(spec, [prefix], [option], now, K*J)
                finally:
                    net.__dict__.pop('_dropout_draw_slice', None)
                drawn.append(result[0][0])
            same = drawn[0] == drawn[1]
            report.append({'point': point.name, 'option': interventions.option_token(option), 'prefix_events': len(prefix),
                           'draws': K*J, 'identical': bool(same),
                           'mean_suffix_events': float(np.mean([len(s) for s in drawn[0]]))})
    return report


def _prepare_net(model, K, horizon):
    if getattr(model.net, 'time_decoder', None) is not None:raise ValueError('Gemeinsamer Decoder erwartet')
    if not model.time_on_event():raise ValueError('Zeitkopf muss auf das aktuelle Event bedingt sein')
    if any(getattr(model, name, None) for name in ('transition_rules', 'work_state_constraints', 'conditional_gaps')):
        raise ValueError('Unveränderter Sampler ohne Übergangsmasken/Kalibrierköpfe erwartet')
    if not model.option_in_encoder():raise ValueError('option_as encoder erwartet')
    if (model.params or {}).get('shared_option_gap') or getattr(model, 'rollout', None) is not None:
        raise ValueError('Unabhängige Options-Abstände und kein Rollout erwartet')
    # wie sampler._load mit decoder_masks 'shared' (cv_zztf1)
    model.params.update(keyed_noise=True, fixed_dropout_masks={'groups': K, 'decoder_masks': 'shared'}, track_completion=True)
    model.net.eval()
    model.set_threads(1)
    return _with_horizon(model, horizon)


def load_hull(path, catalog, K, horizon):
    import contextlib
    import io
    if catalog is not None:os.environ['PSP_CATALOG'] = str(catalog)
    os.environ['CUDA_VISIBLE_DEVICES'] = ''
    for key in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):os.environ[key] = '1'
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from interventions import CANDIDATES_FILE
    if Path(CANDIDATES_FILE).resolve() != Path(catalog).resolve():
        raise ValueError('PSP_CATALOG muss vor dem ersten Import der Simulator-Interventionen gesetzt werden')
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    with contextlib.redirect_stdout(io.StringIO()):
        hull = PSPModel.load(str(path))
    nets = list(dict.fromkeys(hull.netze.values()))
    if len(nets) != 8:raise ValueError(f'8 Netze erwartet, gefunden {len(nets)}')
    for net in nets:_prepare_net(net, K, horizon)
    return hull


def net_for(hull, point_name, option):
    from interventions import option_token
    key = (point_name, option_token(option))
    if key not in hull.netze:raise SamplingFailure(f'Kein Netz für {key}')
    return hull.netze[key]


def _initialize(path, catalog, K, horizon, process_model, caps, default_cap):
    global HULL, PROCESS_MODEL, CAPS, DEFAULT_CAP
    HULL = load_hull(path, catalog, K, horizon)
    PROCESS_MODEL, CAPS, DEFAULT_CAP = process_model, caps, default_cap


def _evaluate(job):
    return _sample(net_for(HULL, job[0]['name'], job[2]), PROCESS_MODEL, CAPS, DEFAULT_CAP, job)


class OptionLearnerCVSampler:
    """Wie cv_encoder.EncoderCVSampler (gleiche Schnittstelle, Jobs, Bewertung, Bankmischung), Netz je (Wahlpunkt, Option)."""
    def __init__(self, hull, process_model, reference, *, catalog=None, K=10, J=30, workers=14,
                 draw_splits=7, horizon=100, seed=42):
        if min(K, J) < 2 or min(workers, draw_splits) < 1 or horizon < 2:raise ValueError('K/J >= 2, Horizont >= 2 erwartet')
        self.K, self.J, self.workers, self.draw_splits, self.horizon = K, J, workers, draw_splits, horizon
        catalog = Path(catalog or os.environ.get('PSP_CATALOG')).resolve()
        reference = Path(reference)
        values = json.loads(reference.read_text())
        self.caps = {str(k): float(v) for k, v in values['gap_caps_days'].items()}
        self.default_cap = float(values['default_gap_cap_days'])
        self.hull_path, self.process_model = Path(hull).resolve(), str(Path(process_model).resolve())
        reference = reference.resolve()
        self.rng = np.random.default_rng(seed)
        self.failures_in_row = 0
        self.model = load_hull(str(self.hull_path), catalog, K, horizon)
        here = Path(__file__)
        self.design = {'policy': 'cv_erm', 'model': 'olsv option learner (8 nets, one per decision point and option; real BPIC17 '
            'log, warm from ZZ-TF1, suffix loss, keyed_noise)', 'K': K, 'J': J,
            'hull_sha256': _sha(self.hull_path), 'nets': getattr(self.model, 'option_learner', None),
            'catalog_sha256': _sha(catalog), 'process_model_sha256': _sha(self.process_model), 'cv_reference_sha256': _sha(reference),
            'decoder': 'shared', 'decoder_masks': 'shared',
            'mask_scope': 'encoder mask fixed per set (prefix and prefix with option event); one decoder mask per decision for all '
                          'sets, positions, draws and options (same mask seed for every option net)',
            'intervention': 'option as last encoder event; its gap drawn by the decoder of the option net',
            'option_nets': 'each option drawn from its own net (T-learner per decision point and option), same seed for all options',
            'causal_forest': False, 'baseline': 'bank mixture at current decision',
            'future_continuation': 'learned continuation of the real log, not a rollout of the future online policy',
            'completion_horizon': horizon, 'horizon_includes_option_event': True, 'require_eos': False,
            'truncated_scoring': 'suffixes without EOS after the horizon are scored as drawn',
            'time_unit': 'days', 'time_cap': 'per event type at the largest gap in the real training log; scoring only, not fed back',
            'conformance': 'alignment deviations of prefix + suffix against the reference model',
            'sampling_source_sha256': _sha(here), 'encoder_sampling_source_sha256': _sha(here.with_name('cv_encoder.py')),
            'policy_source_sha256': _sha(here.with_name('cv_policy.py')),
            'shared_sampling_source_sha256': _sha(here.with_name('cv_sampler.py')),
            'decoder_backend_sha256': _sha(ROOT/'prescriptive/estimators/psp_model.py'),
            'mask_backend_sha256': _sha(ROOT/'prescriptive/estimators/grouped_dropout.py')}
        self.pool = (ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context('spawn'),
            initializer=_initialize, initargs=(str(self.hull_path), str(catalog), K, horizon, self.process_model, self.caps,
                                               self.default_cap)) if workers > 1 else None)

    def knows(self, point):
        from interventions import option_token
        return self.model.knows(point) and all((point.name, option_token(o)) in self.model.netze for o in point.options) \
            if point.kind == 'control_flow' else self.model.knows(point)

    def sample(self, point, events, options, time, weights):
        if not options or not self.knows(point):raise SamplingFailure('Unbekannter Punkt oder keine verfügbaren Aktionen')
        if point.kind != 'control_flow':raise SamplingFailure('Nur Kontrollflusspunkte')
        seed = int(self.rng.integers(2**31-1))
        n = self.K*self.J
        blocks = [(int(x[0]), int(x[-1])+1) for x in np.array_split(np.arange(n), min(n, self.draw_splits)) if len(x)]
        spec = {'name': point.name, 'kind': point.kind, 'activity': point.activity, 'lifecycle': point.lifecycle,
                'options': tuple(point.options)}
        jobs = [(spec, events, option, float(time), seed, n, b, e) for option in options for b, e in blocks]
        try:
            rows = (list(self.pool.map(_evaluate, jobs)) if self.pool else
                    [_sample(net_for(self.model, point.name, j[2]), self.process_model, self.caps, self.default_cap, j) for j in jobs])
        except Exception as error:  # wie EncoderCVSampler: Ziehfehler → Bank; fünf in Folge = systematisch, Lauf abbrechen
            self.failures_in_row += 1
            if self.failures_in_row >= 5:raise RuntimeError(f'Fünf Ziehfehler in Folge, zuletzt {error!r}') from error
            if isinstance(error, SamplingFailure):raise
            raise SamplingFailure(f'{type(error).__name__}: {error}') from error
        self.failures_in_row = 0
        draws = {}
        for i, option in enumerate(options):
            selected = rows[i*len(blocks):(i+1)*len(blocks)]
            draws[option] = OutcomeDraws(**{name: np.concatenate([r[name] for r in selected]).reshape(self.K, self.J)
                for name in FIELDS})
        baseline, indices = mix_bank_outcomes(draws, weights, np.random.default_rng([seed, 27183]))
        draws[BASELINE] = baseline
        self.last_sampling = {'seed': seed, 'bank_weights': dict(weights), 'bank_action_indices': indices.tolist(),
            'actual_network_suffixes': len(options)*n, 'baseline_mixture_suffixes': n,
            'truncated_suffixes': int(sum(np.sum(draws[o].truncated) for o in options)),
            'capped_gaps': int(sum(np.sum(draws[o].capped) for o in options))}
        return draws

    def close(self):
        if self.pool:self.pool.shutdown(wait=True)

    def __enter__(self):return self
    def __exit__(self, *args):self.close()
