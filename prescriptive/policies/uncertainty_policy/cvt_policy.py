"""Reine Zeit-Policy (Nutzerwunsch 2026-12-09 vormittags: Revision 04 „immer nach Durchlaufzeit“ entscheiden lassen). Gegenstück
zur reinen Conformance-Policy (cvd_policy.py). Neue Datei; cv2_policy.py, cv4_policy.py und cvd_policy.py bleiben unverändert (ihre
Läufe sind per Prüfsumme daran gebunden).

Unverändert aus Revision 04 (cv4_policy, cv2_policy): Ziehungen (olsv-Netz je Option, K = 10 × J = 30 = 300 Suffixe, keyed
noise), Kennzahlen je Option und Ziel, epistemische Sicherheit je Option (S_T ≤ τ_T), aleatorische Bewertung je Option
V_T(a) = ERM(T_a), wenn P90(T_a) > q_T,hist(p), sonst E[T_a] (γ 0,2; s_T aus dem Training), Besuchsregel first_only (Nachlegen),
Audit, kein Bankmodell.
Entscheidung:  can_T (alle Optionen bei T sicher) → Option mit dem kleinsten V_T;  sonst Enthaltung (NO_OVERRIDE, die gezogene
Bankwahl bleibt). Gleichstand in V_T → Bank (kein Conformance-Kriterium). Das entspricht Revision 04 ohne Nebenbedingung
(q_constraint = ∞) und ohne den Zweig „nur can_D → Conformance“. Die Abweichungen werden nur fürs Audit mitbewertet (best_D zeigt
die konformste Option, entscheidet nie); can_D spielt keine Rolle. Die gezogene Simulatorwahl liest die Policy erst nach ihrer
Entscheidung (CVTPolicy.choose).
"""
from .cv2_policy import NO_OVERRIDE, OVERRIDE, summarize_option, unique_argmin
from .cv4_policy import CV4Config, CV4Policy, option_sampler_class, rates
from .sampler import SamplingFailure

__all__ = ['CVTPolicy', 'CV4Config', 'choose_t', 'decide_t', 'rates', 'option_sampler_class', 'NO_OVERRIDE', 'OVERRIDE']


def choose_t(V_T, can_T, V_D=None):
    """Reine Zeit-Entscheidung auf den Bewertungswerten V_T (je Option Mittel oder ERM). V_D nur fürs Audit (best_D)."""
    out = {'policy_mode': 'abstain', 'active_objective': None, 'best_T': None, 'best_D': unique_argmin(V_D) if V_D else None,
           'constraint_ok': None, 'selected': None, 'reason': 'epistemic_abstention'}
    if not can_T:return out
    best = unique_argmin(V_T)
    out.update(policy_mode='T_only', best_T=best)
    if best is None:out['reason'] = 'tie'
    else:out.update(active_objective='T', selected=best, reason='time_only')
    return out


def decide_t(point, draws, options, config):
    """Wie decide_r4 (gleiche Kennzahlen und Sicherheit je Ziel), aber nur V_T entscheidet."""
    if set(options)-set(draws):raise ValueError('Ziehungen fehlen für zulässige Optionen')
    summaries = {o: summarize_option(point, draws[o], config) for o in options}
    can_T = all(summaries[o]['secure_T'] for o in options)
    can_D = all(summaries[o]['secure_D'] for o in options)
    V_T = {o: summaries[o]['T']['V'] for o in options}
    V_D = {o: summaries[o]['D']['V'] for o in options}
    logic = choose_t(V_T, can_T, V_D)
    return {'point': point, 'options': list(options), 'summaries': summaries, 'can_T': can_T, 'can_D': can_D,
            'unsafe': {o: [n for n, f in (('T', s['secure_T']), ('D', s['secure_D'])) if not f]
                       for o, s in summaries.items() if not (s['secure_T'] and s['secure_D'])},
            'V_T': V_T, 'V_D': V_D, 'q_constraint': None, **logic,
            'decision': OVERRIDE if logic['selected'] is not None else NO_OVERRIDE}


class CVTPolicy(CV4Policy):
    """Reine Zeit-Policy: wie CV4Policy (Besuchsregel, Audit, Zähler, Simulatorwahl erst danach), aber decide_t statt decide_r4.
    choose ist aus CVDPolicy.choose übernommen (dort steht decide_d, in CV4Policy decide_r4 fest; beide Dateien bleiben unverändert)."""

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
            record = decide_t(point.name, draws, list(options), self.config)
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
