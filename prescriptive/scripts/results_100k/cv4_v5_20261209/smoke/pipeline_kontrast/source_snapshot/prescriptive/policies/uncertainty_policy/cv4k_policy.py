"""Revision 04 mit Kontrast-Nebenbedingung (2026-12-09, Nutzer-OK nach der Offline-Auswertung cv4_v5_20261209/offline_varianten.md).

Einziger Unterschied zu cv4_policy (bleibt unverändert): die zeitbeste Option a_T ist ausreichend konform, wenn sie höchstens
contrast_delta Abweichungen mehr erwarten lässt als die konformste Option a_D, also V_D(a_T) − V_D(a_D) ≤ δ, statt des Niveaus
V_D(a_T) ≤ q_constraint(p). Die Niveau-Nebenbedingung misst die Abweichungen des ganzen Falls (~1,8, meist natürliche), nicht den
Beitrag der Entscheidung. Entscheidungsberechtigung (can_T/can_D), V = Mittel/ERM, Gleichstände, Audit wie Revision 04.
q_constraint bleibt in der Konfiguration (Validierung von CV4Config), wird aber nicht benutzt.
"""
from dataclasses import dataclass
import math

from .cv2_policy import NO_OVERRIDE, OVERRIDE, summarize_option
from .cv4_policy import CV4Config, CV4Policy, _lexicographic, choose_r4
from .sampler import SamplingFailure


@dataclass(frozen=True)
class CV4KConfig(CV4Config):
    contrast_delta: float = None

    def __post_init__(self):
        super().__post_init__()
        if self.contrast_delta is None or not math.isfinite(self.contrast_delta) or self.contrast_delta < 0:
            raise ValueError('contrast_delta muss endlich und nichtnegativ sein')


def choose_r4k(V_T, V_D, can_T, can_D, delta):
    """Wie choose_r4; im Modus „Zeit mit Nebenbedingung“ gilt constraint_ok = V_D(a_T) − V_D(a_D) ≤ δ."""
    if not (can_T and can_D):return choose_r4(V_T, V_D, can_T, can_D, math.inf)   # Nur-Zeit/Nur-Conformance/Enthaltung unverändert
    out = {'policy_mode': 'T_with_D_constraint', 'active_objective': None, 'best_T': None, 'best_D': None, 'constraint_ok': None,
           'selected': None, 'reason': 'tie', 'D_contrast': None}
    best_T, time_tie = _lexicographic(V_T, V_D)
    best_D, conf_tie = _lexicographic(V_D, V_T)
    out.update(best_T=best_T, best_D=best_D)
    if best_T is None:return out                                     # Gleichstand in Zeit und Conformance
    reference = min(V_D.values())                                    # V_D der konformsten Option (auch bei Gleichstand in D)
    out['D_contrast'] = float(V_D[best_T]-reference)
    out['constraint_ok'] = bool(out['D_contrast'] <= delta)
    if out['constraint_ok']:
        out.update(active_objective='D' if time_tie else 'T', selected=best_T,
                   reason='time_tie_conformance' if time_tie else 'time_constraint_ok')
    elif best_D is not None:
        out.update(active_objective='T' if conf_tie else 'D', selected=best_D,
                   reason='constraint_violated_time_tiebreak' if conf_tie else 'constraint_violated')
    return out


def decide_r4k(point, draws, options, config):
    """Wie cv4_policy.decide_r4, mit Kontrast-Nebenbedingung."""
    if set(options)-set(draws):raise ValueError('Ziehungen fehlen für zulässige Optionen')
    summaries = {o: summarize_option(point, draws[o], config) for o in options}
    can_T = all(summaries[o]['secure_T'] for o in options)
    can_D = all(summaries[o]['secure_D'] for o in options)
    V_T = {o: summaries[o]['T']['V'] for o in options}
    V_D = {o: summaries[o]['D']['V'] for o in options}
    logic = choose_r4k(V_T, V_D, can_T, can_D, config.contrast_delta)
    return {'point': point, 'options': list(options), 'summaries': summaries, 'can_T': can_T, 'can_D': can_D,
            'unsafe': {o: [n for n, f in (('T', s['secure_T']), ('D', s['secure_D'])) if not f]
                       for o, s in summaries.items() if not (s['secure_T'] and s['secure_D'])},
            'V_T': V_T, 'V_D': V_D, 'contrast_delta': config.contrast_delta, **logic,
            'decision': OVERRIDE if logic['selected'] is not None else NO_OVERRIDE}


class CV4KPolicy(CV4Policy):
    """CV4Policy mit decide_r4k; Besuchsregel, Audit, Zähler unverändert."""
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
            record = decide_r4k(point.name, draws, list(options), self.config)
            record.update(context, sampling=self.sampler.last_sampling, raw_index=len(self.raw_draws))
            self.raw_draws.append(draws)
        except SamplingFailure as error:
            record = {**context, 'decision': NO_OVERRIDE, 'selected': None, 'reason': 'sampling_failed', 'detail': str(error)}
            self.counters['sampling_fallbacks'] += 1
        drawn = (getattr(engine, 'bank_decision_context', None) or {}).get('drawn_bank_option')
        record['bank_drawn'] = drawn
        record['returned'] = record.get('selected')
        record['executed'] = record['returned'] if record['returned'] is not None else drawn
        record['changed_simulator_choice'] = record['returned'] is not None and record['returned'] != drawn
        self._count(record)
        self.audit.append(record)
        return record['returned']
