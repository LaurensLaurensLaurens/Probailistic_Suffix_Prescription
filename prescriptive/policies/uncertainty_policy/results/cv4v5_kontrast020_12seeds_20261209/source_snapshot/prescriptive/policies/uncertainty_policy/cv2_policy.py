"""CV/ERM-Policy, Revision 02 (Nutzerspezifikation 2026-12-08, „online_lauf_cv_olsv_ueberarbeitet.pdf“, S. 1–6).

Neue Datei; cv_policy.py / cv_option_learner.py bleiben unverändert (die Läufe cv_zztf1 und cv_olsv sind per Prüfsumme an sie
gebunden). Ziehungen wie in cv_olsv: je Option ihr olsv-Netz, K = 10 Encoder-Masken × J = 30 Suffixe, eine Decoder-Maske je
Entscheidung, keyed_noise, Horizont 100; T gedeckelte Restzeit (T_roh im Audit), D Abweichungen des ganzen Falls.

Bank: getrenntes Klassifikationsmodell je Wahlpunkt (BankModel, XGBoost auf dem echten Trainingslog); liefert die
prognostizierte Bankwahl. Keine Bank-Mischung, keine Bank-Suffixe, keine Simulator-Logits. Die tatsächlich gezogene
Simulatorwahl geht nie in die Entscheidung ein; sie wird erst nach der Entscheidung ins Audit geschrieben.

Je Option a und Ziel Y ∈ {T, D} (K×J):
  μ_k = Mittel je Maske, μ = Mittel; U_alea = mean_k Var_j (ddof 1); U_epi,obs = Var_k(μ_k) (ddof 1);
  U_epi,corr = max(0, U_epi,obs − U_alea/J). S_T = √U_epi,corr,T / |μ_T| (μ_T = 0 → 0); S_D = √U_epi,corr,D.
  sicher(a) = S_T ≤ τ_T und S_D ≤ τ_D (τ aus der Kalibrierung, eingefroren).
  P90 = nearest rank (sortierter Wert mit Rang ceil(0,9·n)); V_Y = ERM, wenn P90_Y > q_Y(p), sonst μ_Y.
  ERM = s/γ · ln(1/n Σ exp(γ·Y/s)), γ 0,2, s_T aus dem Training, s_D 1.
Weniger als zwei sichere Optionen → NO_OVERRIDE (epistemic_abstention). Modus D, wenn ein sicheres μ_D > q_D(p), sonst T.
best = eindeutiges argmin von V im Modus; Gleichstand oder best = prognostizierte Bankwahl → NO_OVERRIDE (no_change);
sonst OVERRIDE(best). NO_OVERRIDE: im Simulator bleibt die gezogene Bankwahl.
"""
from collections import Counter
from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
import pickle

import numpy as np
import pandas as pd
from scipy.special import logsumexp

from .policy import _VisitGuard
from .sampler import SamplingFailure

QUANTILE = .9
NO_OVERRIDE, OVERRIDE = 'NO_OVERRIDE', 'OVERRIDE'


# ---------------------------------------------------------------- Bankmodell

def event_token(event):
    lifecycle = event.get('lifecycle:transition')
    if lifecycle is None or (isinstance(lifecycle, float) and math.isnan(lifecycle)):lifecycle = 'complete'
    return f"{event['concept:name']}|{lifecycle}"


def seconds(value):
    return pd.Timestamp(value).value/1e9


@dataclass
class FeatureSpec:
    """Allgemeine Prefix-Merkmale (keine datensatzspezifische Auswahl): Fallattribute, Zeiten, Zähler je Event-Typ."""
    vocab: list
    goals: list
    types: list

    def names(self):
        return (['n_events', 'elapsed_days', 'last_gap_days', 'hour', 'weekday', 'visit', 'requested_amount'] +
                [f'goal={g}' for g in self.goals] + [f'type={t}' for t in self.types] + [f'count={v}' for v in self.vocab])

    def row(self, tokens, times, attributes, decision_token):
        counts = Counter(tokens)
        last = pd.Timestamp(times[-1], unit='s')
        goal, kind = attributes.get('case:LoanGoal'), attributes.get('case:ApplicationType')
        amount = attributes.get('case:RequestedAmount')
        amount = float(amount) if amount is not None and not (isinstance(amount, float) and math.isnan(amount)) else np.nan
        return np.asarray([len(tokens), (times[-1]-times[0])/86400, (times[-1]-times[-2])/86400 if len(times) > 1 else 0.,
                           last.hour+last.minute/60, last.weekday(), counts[decision_token], amount] +
                          [float(goal == g) for g in self.goals] + [float(kind == t) for t in self.types] +
                          [float(counts[v]) for v in self.vocab], dtype=float)


class BankModel:
    """Je Wahlpunkt ein Klassifikator: Wahrscheinlichkeit der Optionen (Katalogreihenfolge) aus dem Prefix."""
    def __init__(self, spec, models, options, metadata=None):
        self.spec, self.models, self.options, self.metadata = spec, models, options, metadata or {}

    @staticmethod
    def arrays(events):
        tokens = [event_token(e) for e in events]
        times = [seconds(e['time:timestamp']) for e in events]
        first = events[0]
        attributes = {k: first.get(k) for k in ('case:LoanGoal', 'case:ApplicationType', 'case:RequestedAmount')}
        return tokens, times, attributes

    def features(self, point, events):
        tokens, times, attributes = self.arrays(events)
        decision = f'{point.activity}|{point.lifecycle}'
        if tokens[-1] != decision:raise ValueError(f'Prefix endet nicht am Entscheidungs-Event {decision}')
        return self.spec.row(tokens, times, attributes, decision)

    def predict(self, point, events, admissible):
        options = self.options[point.name]
        if set(admissible)-set(options):raise ValueError('Unbekannte Option für das Bankmodell')
        x = self.features(point, events)[None, :]
        p_second = float(self.models[point.name].predict_proba(x)[0, 1])
        raw = {options[0]: 1-p_second, options[1]: p_second}
        total = sum(raw[o] for o in admissible)
        probabilities = {o: raw[o]/total for o in admissible}
        order = {o: i for i, o in enumerate(options)}
        # deterministische Gleichstandsregel: höhere Wahrscheinlichkeit, bei Gleichheit die erste Option im Katalog
        choice = min(admissible, key=lambda o: (-probabilities[o], order[o]))
        return choice, probabilities

    def save(self, path):
        Path(path).write_bytes(pickle.dumps(self))

    @staticmethod
    def load(path):
        model = pickle.loads(Path(path).read_bytes())
        if not isinstance(model, BankModel):raise TypeError('Kein BankModel')
        return model


# ---------------------------------------------------------------- Entscheidungsregel

@dataclass(frozen=True)
class CV2Config:
    time_scale_days: float
    tau_T: float
    tau_D: float
    q_T: dict = field(default_factory=dict)
    q_D: dict = field(default_factory=dict)
    gamma: float = .2
    deviation_scale: float = 1.

    def __post_init__(self):
        for name in ('time_scale_days', 'gamma', 'deviation_scale'):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:raise ValueError(f'{name} muss endlich und positiv sein')
        for name in ('tau_T', 'tau_D'):
            value = getattr(self, name)
            if math.isnan(value) or value < 0:raise ValueError(f'{name} muss nichtnegativ sein (inf = alle sicher)')
        if set(self.q_T) != set(self.q_D) or not self.q_T:raise ValueError('q_T und q_D je Wahlpunkt erwartet')


def p90(values):
    """Empirisches Invers-CDF-Quantil (nearest rank): sortierter Wert mit Rang ceil(0,9·n)."""
    y = np.sort(np.asarray(values, dtype=float).reshape(-1))
    return float(y[int(math.ceil(QUANTILE*len(y)))-1])


def entropic_risk(values, scale, gamma):
    y = np.asarray(values, dtype=float).reshape(-1)
    return float(scale/gamma*(logsumexp(gamma*y/scale)-math.log(len(y))))


def components(values):
    """Spezifikation S. 3: μ, U_alea, U_epi,obs, U_epi,corr (ungekappt und gekappt) einer K×J-Matrix."""
    y = np.asarray(values, dtype=float)
    if y.ndim != 2 or min(y.shape) < 2 or not np.isfinite(y).all():raise ValueError('Endliche K×J-Matrix mit K,J >= 2 erwartet')
    k, j = y.shape
    means = y.mean(axis=1)
    alea = float(y.var(axis=1, ddof=1).mean())
    obs = float(means.var(ddof=1))
    unclipped = obs-alea/j
    return {'K': k, 'J': j, 'mean': float(y.mean()), 'U_alea': alea, 'U_epi_obs': obs, 'U_epi_corr_unclipped': unclipped,
            'U_epi_corr': max(0., unclipped), 'P90': p90(y)}


def summarize_option(point, draws, config):
    t, d = components(draws.T), components(draws.D)
    t['S'] = math.sqrt(t['U_epi_corr'])/abs(t['mean']) if t['mean'] != 0 else 0.
    d['S'] = math.sqrt(d['U_epi_corr'])
    out = {'T': t, 'D': d}
    for name, stats, values, scale, q in (('T', t, draws.T, config.time_scale_days, config.q_T[point]),
                                          ('D', d, draws.D, config.deviation_scale, config.q_D[point])):
        stats['ERM'] = entropic_risk(values, scale, config.gamma)
        stats['q_hist'] = q
        stats['method'] = 'erm' if stats['P90'] > q else 'mean'
        stats['V'] = stats['ERM'] if stats['method'] == 'erm' else stats['mean']
    out['secure_T'] = t['S'] <= config.tau_T
    out['secure_D'] = d['S'] <= config.tau_D
    out['secure'] = out['secure_T'] and out['secure_D']
    out['T_raw_mean'] = float(np.mean(draws.T_raw))
    out['truncated_suffixes'] = int(np.sum(draws.truncated))
    out['capped_suffixes'] = int(np.sum(draws.capped > 0))
    out['capped_days'] = float(np.sum(draws.T_raw-draws.T))
    out['mean_length'] = float(np.mean(draws.length))
    return out


def unique_argmin(values):
    """Schlüssel mit dem kleinsten Wert; None bei Gleichstand am Minimum."""
    low = min(values.values())
    best = [k for k, v in values.items() if v == low]
    return best[0] if len(best) == 1 else None


def decide_r2(point, draws, options, bank, config):
    """Pseudocode S. 5. draws: Option → OutcomeDraws; bank: prognostizierte Bankwahl (nicht die gezogene)."""
    if set(options)-set(draws):raise ValueError('Ziehungen fehlen für zulässige Optionen')
    summaries = {o: summarize_option(point, draws[o], config) for o in options}
    safe = [o for o in options if summaries[o]['secure']]
    record = {'point': point, 'options': list(options), 'summaries': summaries, 'safe': safe,
              'unsafe': {o: [n for n, f in (('T', summaries[o]['secure_T']), ('D', summaries[o]['secure_D'])) if not f]
                         for o in options if o not in safe},
              'bank_predicted': bank, 'mode': None, 'psp_preference': None, 'decision': NO_OVERRIDE, 'selected': None}
    if len(safe) < 2:
        record['reason'] = 'epistemic_abstention'
        return record
    mode = 'D' if max(summaries[o]['D']['mean'] for o in safe) > config.q_D[point] else 'T'
    best = unique_argmin({o: summaries[o][mode]['V'] for o in safe})
    record.update(mode=mode, psp_preference=best)
    if best is None:
        record['reason'] = 'tie'
    elif best == bank:
        record['reason'] = 'no_change'
    else:
        record.update(decision=OVERRIDE, selected=best, reason='intervention')
    return record


# ---------------------------------------------------------------- Sampler ohne Bank-Mischung

def option_sampler_class():
    from .cv_option_learner import OptionLearnerCVSampler, _evaluate, _sample, net_for
    from .cv_sampler import FIELDS, OutcomeDraws

    class OptionLearnerCV2Sampler(OptionLearnerCVSampler):
        """Wie OptionLearnerCVSampler (gleiche Jobs, Saat, Masken, Bewertung), aber nur die Optionen, keine Bank-Mischung."""
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.design.update(baseline='predicted bank choice (separate classifier), no bank mixture', policy='cv_erm_r2')

        def sample(self, point, events, options, time):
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
                        [_sample(net_for(self.model, point.name, j[2]), self.process_model, self.caps, self.default_cap, j)
                         for j in jobs])
            except Exception as error:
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
            self.last_sampling = {'seed': seed, 'network_suffixes': len(options)*n,
                                  'truncated_suffixes': int(sum(np.sum(draws[o].truncated) for o in options)),
                                  'capped_gaps': int(sum(np.sum(draws[o].capped) for o in options))}
            return draws
    return OptionLearnerCV2Sampler


# ---------------------------------------------------------------- Policy

class CV2Policy(_VisitGuard):
    """Revision 02. requires_bank_baseline (über baseline 'bank') lässt die Engine den Bankkontext bereitstellen; die Policy
    liest daraus NUR die gezogene Bankwahl, und erst nach ihrer Entscheidung, fürs Audit. Logits werden nicht gelesen."""
    def __init__(self, sampler, config, bank_model, *, first_only=('angebot_nachlegen',)):
        super().__init__(sampler, first_only, 'bank')
        self.config, self.bank_model = config, bank_model
        self.raw_draws = []

    def choose(self, point, case, options, time, engine):
        if not self._enter(point, case):return None
        if len(options) < 2:
            self.counters['single_option_fallback'] += 1
            return None
        self.counters['evaluated_decisions'] += 1
        context = {'case': str(case.case_id), 'point': point.name, 'time': float(time),
                   'visit': self.visits[(str(case.case_id), point.name)], 'admissible': list(options)}
        try:
            bank, probabilities = self.bank_model.predict(point, case.prefix, list(options))
            draws = self.sampler.sample(point, case.prefix, list(options), time)
            record = decide_r2(point.name, draws, list(options), bank, self.config)
            record.update(context, bank_probabilities=probabilities, sampling=self.sampler.last_sampling,
                          raw_index=len(self.raw_draws))
            self.raw_draws.append(draws)
        except SamplingFailure as error:
            record = {**context, 'decision': NO_OVERRIDE, 'selected': None, 'reason': 'sampling_failed', 'detail': str(error)}
            self.counters['sampling_fallbacks'] += 1
        # erst jetzt, nur fürs Audit: die tatsächlich gezogene Bankwahl des Simulators
        drawn = (getattr(engine, 'bank_decision_context', None) or {}).get('drawn_bank_option')
        record['bank_drawn'] = drawn
        record['returned'] = record.get('selected')
        record['executed'] = record['returned'] if record['returned'] is not None else drawn
        record['changed_simulator_choice'] = record['returned'] is not None and record['returned'] != drawn
        self._count(record)
        self.audit.append(record)
        return record['returned']

    def _count(self, record):
        c = self.counters
        c[f"reason_{record['reason']}"] += 1
        if 'summaries' not in record:return
        c['options_evaluated'] += len(record['options'])
        c['options_unsafe'] += len(record['options'])-len(record['safe'])
        c['options_unsafe_T'] += sum(not s['secure_T'] for s in record['summaries'].values())
        c['options_unsafe_D'] += sum(not s['secure_D'] for s in record['summaries'].values())
        c['options_erm_T'] += sum(s['T']['method'] == 'erm' for s in record['summaries'].values())
        c['options_erm_D'] += sum(s['D']['method'] == 'erm' for s in record['summaries'].values())
        if record['mode']:c[f"mode_{record['mode']}"] += 1
        c['interventions'] += int(record['decision'] == OVERRIDE)
        c['changed_simulator_choice'] += int(record['changed_simulator_choice'])
        c['bank_prediction_wrong'] += int(record['bank_drawn'] is not None and record['bank_drawn'] != record['bank_predicted'])
        c['suffixes'] += sum(s['T']['K']*s['T']['J'] for s in record['summaries'].values())
        c['truncated_suffixes'] += sum(s['truncated_suffixes'] for s in record['summaries'].values())

    def save_audit(self, directory):
        path = Path(directory);path.mkdir(parents=True, exist_ok=True)
        (path/'decisions.json').write_text(json.dumps(self.audit, ensure_ascii=False, indent=1, allow_nan=False))
        (path/'counters.json').write_text(json.dumps({'counters': dict(self.counters), 'rates': rates(self.counters)}, indent=2))
        arrays, index = {}, []
        for i, variants in enumerate(self.raw_draws):
            for j, (label, draws) in enumerate(variants.items()):
                key = f'decision_{i:06d}_variant_{j}'
                for name in ('T', 'D', 'T_raw', 'truncated', 'capped', 'length'):arrays[f'{key}_{name}'] = getattr(draws, name)
                index.append({'raw_index': i, 'variant': label, 'array_prefix': key})
        np.savez_compressed(path/'draws.npz', **arrays)
        (path/'draw_index.json').write_text(json.dumps(index, ensure_ascii=False, indent=1))


def rates(counters):
    c = Counter(counters)
    n = c['evaluated_decisions']
    share = lambda a, b: c[a]/c[b] if c[b] else None
    return {'decisions': n, 'intervention_rate': share('interventions', 'evaluated_decisions'),
            'abstention_rate': share('reason_epistemic_abstention', 'evaluated_decisions'),
            'no_change_rate': share('reason_no_change', 'evaluated_decisions'),
            'tie_rate': share('reason_tie', 'evaluated_decisions'),
            'sampling_failure_rate': share('reason_sampling_failed', 'evaluated_decisions'),
            'unsafe_option_rate': share('options_unsafe', 'options_evaluated'),
            'unsafe_T_rate': share('options_unsafe_T', 'options_evaluated'),
            'unsafe_D_rate': share('options_unsafe_D', 'options_evaluated'),
            'erm_rate_T': share('options_erm_T', 'options_evaluated'), 'erm_rate_D': share('options_erm_D', 'options_evaluated'),
            'mode_D_rate': (c['mode_D']/(c['mode_D']+c['mode_T'])) if c['mode_D']+c['mode_T'] else None,
            'changed_simulator_choice_rate': share('changed_simulator_choice', 'evaluated_decisions'),
            'bank_prediction_error_rate': share('bank_prediction_wrong', 'evaluated_decisions')}
