"""CV/ERM-Policy, Revision 04 (Nutzerspezifikation 2026-12-08 spätabends, ersetzt Revision 03).

Epistemisch abgesicherte Durchlaufzeitoptimierung mit dynamischer Conformance-Nebenbedingung. Neue Datei; cv2_policy.py und
cv3_policy.py bleiben unverändert (ihre Läufe sind per Prüfsumme daran gebunden). Unverändert aus Revision 02 importiert:
Ziehungen (olsv-Netz je Option, K = 10 × J = 30 = 300 Suffixe, keyed noise), Kennzahlen je Option und Ziel (μ, U_alea,
U_epi,corr, S_T = √U_epi,corr,T / |μ_T|, S_D = √U_epi,corr,D, P90 nearest rank), epistemische Sicherheit je Option und Ziel
(S_T ≤ τ_T, S_D ≤ τ_D; τ aus der Kalibrierung), aleatorische Bewertung je Option und Ziel
V_Y(a) = ERM(Y_a), wenn P90(Y_a) > q_Y,hist(p), sonst E[Y_a] (γ 0,2; s_T aus dem Training, s_D 1).

Kein Bankmodell, keine vorgelagerte globale Zielpriorisierung. Entscheidungsberechtigung je Zielgröße:
  can_T = alle Optionen sicher bei T, can_D = alle Optionen sicher bei D (eine Option unsicher → keine Berechtigung für das Ziel).
Modi:  can_T und can_D → Zeitoptimierung mit Conformance-Nebenbedingung; nur can_T → nur Zeit; nur can_D → nur Conformance;
       keins → Enthaltung (NO_OVERRIDE, im Simulator bleibt die gezogene Bankwahl).
Nebenbedingung: die zeitbeste Option a_T ist ausreichend konform, wenn V_D(a_T) ≤ q_constraint(p) (historisches P90 der
Abweichungen vollständiger Fälle des Trainingslogs am Punkt p, gleich q_D,hist); sonst die Option mit dem kleinsten V_D.
Gleichstand (Präzisierung der Spezifikation): Gleichstand in V_T → V_D als sekundäres Kriterium, sofern can_D; Gleichstand in
V_D nach verletzter Nebenbedingung → V_T als sekundäres Kriterium (can_T gilt dort); bleibt ein Gleichstand oder darf das
sekundäre Ziel nicht entscheiden → NO_OVERRIDE (Bank entscheidet).
Die gezogene Simulatorwahl liest die Policy erst nach ihrer Entscheidung, nur für Audit und Auswertung.
"""
from collections import Counter
from dataclasses import dataclass, field
import json
import math
from pathlib import Path

from .cv2_policy import CV2Config, CV2Policy, NO_OVERRIDE, OVERRIDE, option_sampler_class, summarize_option, unique_argmin
from .sampler import SamplingFailure

__all__ = ['CV4Config', 'CV4Policy', 'choose_r4', 'decide_r4', 'rates', 'option_sampler_class', 'NO_OVERRIDE', 'OVERRIDE',
           'MODES', 'nearest_rank_from_distribution']
MODES = ('T_with_D_constraint', 'T_only', 'D_only', 'abstain')


@dataclass(frozen=True)
class CV4Config(CV2Config):
    q_constraint: dict = field(default_factory=dict)
    constraint_percentile: float = 90.

    def __post_init__(self):
        super().__post_init__()
        if set(self.q_constraint) != set(self.q_D):raise ValueError('q_constraint je Wahlpunkt erwartet (wie q_D)')
        for point, value in self.q_constraint.items():
            if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f'q_constraint[{point}] muss endlich und nichtnegativ sein')
        if not 0 < self.constraint_percentile < 100:raise ValueError('constraint_percentile in (0, 100)')


def nearest_rank_from_distribution(counts, percentile):
    """Nearest-rank-Perzentil aus einer Häufigkeitstabelle {Wert: Anzahl} (wie p90 in cv2_policy: Rang ceil(p/100·n))."""
    items = sorted((float(k), int(v)) for k, v in counts.items())
    n = sum(v for _, v in items)
    if n <= 0:raise ValueError('Leere Verteilung')
    rank, seen = int(math.ceil(percentile/100*n)), 0
    for value, count in items:
        seen += count
        if seen >= rank:return value
    return items[-1][0]


def _lexicographic(primary, secondary=None):
    """(Option, Sekundärkriterium benutzt): kleinster Primärwert; bei Gleichstand der kleinste Sekundärwert unter den
    Gleichstehenden, falls secondary gegeben ist (das zweite Ziel darf entscheiden); sonst bzw. bei erneutem Gleichstand None."""
    low = min(primary.values())
    tied = [o for o, v in primary.items() if v == low]
    if len(tied) == 1:return tied[0], False
    if secondary is None:return None, False
    return unique_argmin({o: secondary[o] for o in tied}), True


def choose_r4(V_T, V_D, can_T, can_D, q):
    """Entscheidungslogik Revision 04 auf den Bewertungswerten V (je Option und Ziel Mittel oder ERM).
    Rückgabe: policy_mode, active_objective, best_T, best_D, constraint_ok, selected (None = Bank entscheidet), reason."""
    out = {'policy_mode': 'abstain', 'active_objective': None, 'best_T': None, 'best_D': None, 'constraint_ok': None,
           'selected': None, 'reason': 'epistemic_abstention'}
    if not can_T and not can_D:return out
    if not can_D:                                                   # ausschließlich Zeitoptimierung
        best, _ = _lexicographic(V_T)
        out.update(policy_mode='T_only', best_T=best)
        if best is None:out['reason'] = 'tie'
        else:out.update(active_objective='T', selected=best, reason='time_only')
        return out
    if not can_T:                                                   # ausschließlich Conformance-Optimierung
        best, _ = _lexicographic(V_D)
        out.update(policy_mode='D_only', best_D=best)
        if best is None:out['reason'] = 'tie'
        else:out.update(active_objective='D', selected=best, reason='conformance_only')
        return out
    # beide Zielgrößen dürfen beurteilt werden: Zeit mit Conformance-Nebenbedingung
    best_T, time_tie = _lexicographic(V_T, V_D)
    best_D, conf_tie = _lexicographic(V_D, V_T)
    out.update(policy_mode='T_with_D_constraint', best_T=best_T, best_D=best_D)
    if best_T is None:                                              # Gleichstand in Zeit und Conformance
        out['reason'] = 'tie'
        return out
    out['constraint_ok'] = bool(V_D[best_T] <= q)
    if out['constraint_ok']:
        out.update(active_objective='D' if time_tie else 'T', selected=best_T,
                   reason='time_tie_conformance' if time_tie else 'time_constraint_ok')
    elif best_D is None:
        out['reason'] = 'tie'
    else:
        out.update(active_objective='T' if conf_tie else 'D', selected=best_D,
                   reason='constraint_violated_time_tiebreak' if conf_tie else 'constraint_violated')
    return out


def decide_r4(point, draws, options, config):
    """Revision 04. draws: Option → OutcomeDraws (K×J). Kein Bankmodell, keine gezogene Bankwahl."""
    if set(options)-set(draws):raise ValueError('Ziehungen fehlen für zulässige Optionen')
    summaries = {o: summarize_option(point, draws[o], config) for o in options}
    can_T = all(summaries[o]['secure_T'] for o in options)
    can_D = all(summaries[o]['secure_D'] for o in options)
    V_T = {o: summaries[o]['T']['V'] for o in options}
    V_D = {o: summaries[o]['D']['V'] for o in options}
    q = config.q_constraint[point]
    logic = choose_r4(V_T, V_D, can_T, can_D, q)
    return {'point': point, 'options': list(options), 'summaries': summaries, 'can_T': can_T, 'can_D': can_D,
            'unsafe': {o: [n for n, f in (('T', s['secure_T']), ('D', s['secure_D'])) if not f]
                       for o, s in summaries.items() if not (s['secure_T'] and s['secure_D'])},
            'V_T': V_T, 'V_D': V_D, 'q_constraint': q, **logic,
            'decision': OVERRIDE if logic['selected'] is not None else NO_OVERRIDE}


class CV4Policy(CV2Policy):
    """Revision 04. Besuchsregel first_only, Audit und Rohziehungen wie CV2Policy; ohne Bankmodell. Die Engine stellt den
    Bankkontext bereit (baseline 'bank'); gelesen wird daraus nur die gezogene Simulatorwahl, erst nach der Entscheidung."""
    def __init__(self, sampler, config, *, first_only=('angebot_nachlegen',)):
        super().__init__(sampler, config, None, first_only=first_only)

    def choose(self, point, case, options, time, engine):
        if not self._enter(point, case):return None
        if len(options) < 2:
            self.counters['single_option_fallback'] += 1
            return None
        self.counters['evaluated_decisions'] += 1
        context = {'case': str(case.case_id), 'point': point.name, 'time': float(time),
                   'visit': self.visits[(str(case.case_id), point.name)], 'admissible': list(options)}
        try:
            draws = self.sampler.sample(point, case.prefix, list(options), time)
            record = decide_r4(point.name, draws, list(options), self.config)
            record.update(context, sampling=self.sampler.last_sampling, raw_index=len(self.raw_draws))
            self.raw_draws.append(draws)
        except SamplingFailure as error:
            record = {**context, 'decision': NO_OVERRIDE, 'selected': None, 'reason': 'sampling_failed', 'detail': str(error)}
            self.counters['sampling_fallbacks'] += 1
        # erst jetzt, nur für Audit und Auswertung: die gezogene Simulatorwahl (bleibt bei NO_OVERRIDE bestehen)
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
        c['changed_simulator_choice'] += int(record['changed_simulator_choice'])
        if 'summaries' not in record:return
        s = list(record['summaries'].values())
        c['options_evaluated'] += len(s)
        c['options_unsafe_T'] += sum(not x['secure_T'] for x in s)
        c['options_unsafe_D'] += sum(not x['secure_D'] for x in s)
        c['options_erm_T'] += sum(x['T']['method'] == 'erm' for x in s)
        c['options_erm_D'] += sum(x['D']['method'] == 'erm' for x in s)
        c[f"policy_mode_{record['policy_mode']}"] += 1
        c['can_T'] += int(record['can_T'])
        c['can_D'] += int(record['can_D'])
        if record['active_objective']:c[f"active_{record['active_objective']}"] += 1
        if record['constraint_ok'] is not None:
            c['constraint_checked'] += 1
            c['constraint_violated'] += int(not record['constraint_ok'])
        c['overrides'] += int(record['decision'] == OVERRIDE)
        c['suffixes'] += sum(x['T']['K']*x['T']['J'] for x in s)
        c['truncated_suffixes'] += sum(x['truncated_suffixes'] for x in s)

    def save_audit(self, directory):
        """Wie Revision 02 (decisions.json, draws.npz, draw_index.json), counters.json mit den Kennzahlen von Revision 04."""
        super().save_audit(directory)
        (Path(directory)/'counters.json').write_text(json.dumps({'counters': dict(self.counters), 'rates': rates(self.counters)}, indent=2))


def rates(counters):
    c = Counter(counters)
    share = lambda a, b: c[a]/c[b] if c[b] else None
    out = {'decisions': c['evaluated_decisions'], 'override_rate': share('overrides', 'evaluated_decisions'),
           'abstention_rate': share('reason_epistemic_abstention', 'evaluated_decisions'),
           'tie_rate': share('reason_tie', 'evaluated_decisions'),
           'sampling_failure_rate': share('reason_sampling_failed', 'evaluated_decisions'),
           'can_T_rate': share('can_T', 'evaluated_decisions'), 'can_D_rate': share('can_D', 'evaluated_decisions'),
           'active_T_rate': share('active_T', 'evaluated_decisions'), 'active_D_rate': share('active_D', 'evaluated_decisions'),
           'constraint_violation_rate': share('constraint_violated', 'constraint_checked'),
           'unsafe_T_rate': share('options_unsafe_T', 'options_evaluated'), 'unsafe_D_rate': share('options_unsafe_D', 'options_evaluated'),
           'erm_rate_T': share('options_erm_T', 'options_evaluated'), 'erm_rate_D': share('options_erm_D', 'options_evaluated'),
           'changed_simulator_choice_rate': share('changed_simulator_choice', 'evaluated_decisions')}
    out.update({f'mode_{m}_rate': share(f'policy_mode_{m}', 'evaluated_decisions') for m in MODES})
    return out
