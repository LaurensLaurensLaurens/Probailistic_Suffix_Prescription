"""Reine Conformance-Policy (Nutzerwunsch 2026-12-09 nachts): maximales Conformance-Potenzial des PSP, unabhängig von der
Durchlaufzeit. Neue Datei; cv2_policy.py und cv4_policy.py bleiben unverändert (ihre Läufe sind per Prüfsumme daran gebunden).

Unverändert aus Revision 04 (cv4_policy, cv2_policy): Ziehungen (olsv-Netz je Option, K = 10 × J = 30 = 300 Suffixe, keyed
noise), Kennzahlen je Option und Ziel, epistemische Sicherheit je Option (S_D ≤ τ_D), aleatorische Bewertung je Option
V_D(a) = ERM(D_a), wenn P90(D_a) > q_D,hist(p), sonst E[D_a] (γ 0,2), Besuchsregel first_only (Nachlegen), Audit.
Entscheidung:  can_D (alle Optionen bei D sicher) → Option mit dem kleinsten V_D;  sonst Enthaltung (NO_OVERRIDE, die gezogene
Bankwahl bleibt). Gleichstand in V_D → Bank (kein Zeitkriterium). Die Zeit wird nur fürs Audit mitbewertet (best_T zeigt die
zeitbeste Option, entscheidet nie); can_T spielt keine Rolle. Die gezogene Simulatorwahl liest die Policy erst nach ihrer
Entscheidung (CVDPolicy.choose).
"""
from .cv2_policy import NO_OVERRIDE, OVERRIDE, summarize_option, unique_argmin
from .cv4_policy import CV4Config, CV4Policy, option_sampler_class, rates
from .sampler import SamplingFailure

__all__ = ['CVDPolicy', 'CV4Config', 'choose_d', 'decide_d', 'rates', 'option_sampler_class', 'NO_OVERRIDE', 'OVERRIDE']


def choose_d(V_D, can_D, V_T=None):
    """Reine Conformance-Entscheidung auf den Bewertungswerten V_D (je Option Mittel oder ERM). V_T nur fürs Audit (best_T)."""
    out = {'policy_mode': 'abstain', 'active_objective': None, 'best_T': unique_argmin(V_T) if V_T else None, 'best_D': None,
           'constraint_ok': None, 'selected': None, 'reason': 'epistemic_abstention'}
    if not can_D:return out
    best = unique_argmin(V_D)
    out.update(policy_mode='D_only', best_D=best)
    if best is None:out['reason'] = 'tie'
    else:out.update(active_objective='D', selected=best, reason='conformance_only')
    return out


def decide_d(point, draws, options, config):
    """Wie decide_r4 (gleiche Kennzahlen und Sicherheit je Ziel), aber nur V_D entscheidet."""
    if set(options)-set(draws):raise ValueError('Ziehungen fehlen für zulässige Optionen')
    summaries = {o: summarize_option(point, draws[o], config) for o in options}
    can_T = all(summaries[o]['secure_T'] for o in options)
    can_D = all(summaries[o]['secure_D'] for o in options)
    V_T = {o: summaries[o]['T']['V'] for o in options}
    V_D = {o: summaries[o]['D']['V'] for o in options}
    logic = choose_d(V_D, can_D, V_T)
    return {'point': point, 'options': list(options), 'summaries': summaries, 'can_T': can_T, 'can_D': can_D,
            'unsafe': {o: [n for n, f in (('T', s['secure_T']), ('D', s['secure_D'])) if not f]
                       for o, s in summaries.items() if not (s['secure_T'] and s['secure_D'])},
            'V_T': V_T, 'V_D': V_D, 'q_constraint': None, **logic,
            'decision': OVERRIDE if logic['selected'] is not None else NO_OVERRIDE}


class CVDPolicy(CV4Policy):
    """Reine Conformance-Policy: wie CV4Policy (Besuchsregel, Audit, Zähler, Simulatorwahl erst danach), aber decide_d statt
    decide_r4. choose ist aus CV4Policy.choose übernommen, weil dort decide_r4 fest aufgerufen wird (cv4_policy.py bleibt unverändert)."""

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
            record = decide_d(point.name, draws, list(options), self.config)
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
