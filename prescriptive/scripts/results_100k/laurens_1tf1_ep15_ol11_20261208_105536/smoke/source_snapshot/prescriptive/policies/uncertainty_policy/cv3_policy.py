"""CV/ERM-Policy, Revision 03 (Nutzerentscheidung 2026-12-08 abends, nach Revision 02).

Neue Datei; cv2_policy.py bleibt unverändert (der Lauf cv2_olsv_12seeds_20261208 ist per Prüfsumme daran gebunden). Alles, was
nicht unten steht, ist Revision 02 und wird von dort importiert: Ziehungen (olsv-Netz je Option, K×J, keyed noise),
Kennzahlen je Option (μ, U_alea, U_epi,corr, S_T, S_D, P90), epistemischer Filter sicher(a) = S_T ≤ τ_T und S_D ≤ τ_D,
ERM-Schalter je Option und Ziel (V_Y = ERM, wenn P90_Y > q_Y(p), sonst μ_Y; q_T/q_D = historisches P90 der realisierten Werte),
ERM-Formel, Bankmodell (Prognose der Bankwahl). Die gezogene Bankwahl des Simulators geht nie in die Entscheidung ein.

Geändert gegenüber Revision 02:
1. Kritische Entscheidung: R = max über die sicheren Optionen von μ_D (erwartete Abweichungen des ganzen Falls).
   Modus D (Conformance minimieren), wenn R > q_crit(p), sonst Modus T (Durchlaufzeit minimieren). q_crit(p) ist ein
   nearest-rank-Perzentil (Standard P90) von R über historische, ungesehene Entscheidungen (Kalibrierung in
   scripts/results_100k/cv3_revision03_20261208/kalibrierung.py), nicht mehr das P90 der realisierten Abweichungen.
2. Durchsetzen: Sind mindestens zwei Optionen sicher und ist best = argmin V im Modus eindeutig, gilt OVERRIDE(best), auch
   wenn best der prognostizierten Bankwahl entspricht. Weniger als zwei sichere Optionen oder Gleichstand → NO_OVERRIDE (Bank
   entscheidet; im Simulator bleibt die gezogene Bankwahl). Das Bankmodell dient nur noch Audit und Auswertung.
Abweichungen D werden im Lauf gegen process_models/BPIC17_ToBe_bank.bpmn gezählt (Argument des Laufs).
"""
from collections import Counter
from dataclasses import dataclass, field
import json
import math
from pathlib import Path

from .cv2_policy import (CV2Config, CV2Policy, NO_OVERRIDE, OVERRIDE, BankModel, option_sampler_class, rates as rates_r2,
                         summarize_option, unique_argmin)
from .sampler import SamplingFailure

__all__ = ['CV3Config', 'CV3Policy', 'decide_r3', 'rates', 'BankModel', 'option_sampler_class', 'NO_OVERRIDE', 'OVERRIDE']


@dataclass(frozen=True)
class CV3Config(CV2Config):
    q_crit: dict = field(default_factory=dict)
    percentile: float = 90.

    def __post_init__(self):
        super().__post_init__()
        if set(self.q_crit) != set(self.q_D):raise ValueError('q_crit je Wahlpunkt erwartet (wie q_D)')
        for point, value in self.q_crit.items():
            if not isinstance(value, (int, float)) or not math.isfinite(value):raise ValueError(f'q_crit[{point}] muss endlich sein')
        if not 0 < self.percentile < 100:raise ValueError('percentile in (0, 100)')


def decide_r3(point, draws, options, bank, config):
    """Revision 03. draws: Option → OutcomeDraws; bank: prognostizierte Bankwahl (nur fürs Audit, nicht entscheidungsrelevant)."""
    if set(options)-set(draws):raise ValueError('Ziehungen fehlen für zulässige Optionen')
    summaries = {o: summarize_option(point, draws[o], config) for o in options}
    safe = [o for o in options if summaries[o]['secure']]
    record = {'point': point, 'options': list(options), 'summaries': summaries, 'safe': safe,
              'unsafe': {o: [n for n, f in (('T', summaries[o]['secure_T']), ('D', summaries[o]['secure_D'])) if not f]
                         for o in options if o not in safe},
              'bank_predicted': bank, 'q_crit': config.q_crit[point], 'risk_R': None, 'mode': None, 'psp_preference': None,
              'decision': NO_OVERRIDE, 'selected': None}
    if len(safe) < 2:
        record['reason'] = 'epistemic_abstention'
        return record
    risk = max(summaries[o]['D']['mean'] for o in safe)
    mode = 'D' if risk > config.q_crit[point] else 'T'
    best = unique_argmin({o: summaries[o][mode]['V'] for o in safe})
    record.update(risk_R=risk, mode=mode, psp_preference=best)
    if best is None:
        record['reason'] = 'tie'
    else:
        record.update(decision=OVERRIDE, selected=best, reason='enforce_agree' if best == bank else 'intervention')
    return record


class CV3Policy(CV2Policy):
    """Revision 03. Wie CV2Policy (Besuchsregel first_only, Audit, gezogene Bankwahl erst nach der Entscheidung), aber decide_r3."""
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
            record = decide_r3(point.name, draws, list(options), bank, self.config)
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
        c['changed_simulator_choice'] += int(record['changed_simulator_choice'])
        if 'summaries' not in record:return
        c['options_evaluated'] += len(record['options'])
        c['options_unsafe'] += len(record['options'])-len(record['safe'])
        c['options_unsafe_T'] += sum(not s['secure_T'] for s in record['summaries'].values())
        c['options_unsafe_D'] += sum(not s['secure_D'] for s in record['summaries'].values())
        c['options_erm_T'] += sum(s['T']['method'] == 'erm' for s in record['summaries'].values())
        c['options_erm_D'] += sum(s['D']['method'] == 'erm' for s in record['summaries'].values())
        if record['mode']:c[f"mode_{record['mode']}"] += 1
        override = record['decision'] == OVERRIDE
        c['overrides'] += int(override)
        c['interventions'] += int(override and record['selected'] != record['bank_predicted'])
        c['enforced_agree'] += int(override and record['selected'] == record['bank_predicted'])
        c['bank_prediction_wrong'] += int(record['bank_drawn'] is not None and record['bank_drawn'] != record['bank_predicted'])
        c['suffixes'] += sum(s['T']['K']*s['T']['J'] for s in record['summaries'].values())
        c['truncated_suffixes'] += sum(s['truncated_suffixes'] for s in record['summaries'].values())

    def save_audit(self, directory):
        """Wie Revision 02 (decisions.json, draws.npz, draw_index.json), counters.json mit den Kennzahlen von Revision 03."""
        super().save_audit(directory)
        (Path(directory)/'counters.json').write_text(json.dumps({'counters': dict(self.counters), 'rates': rates(self.counters)}, indent=2))


def rates(counters):
    """Kennzahlen wie Revision 02; interventions = OVERRIDE gegen die Bankprognose (vergleichbar mit Revision 02),
    overrides = alle OVERRIDE, enforced_agree = OVERRIDE gleich der Bankprognose."""
    c = Counter(counters)
    share = lambda a, b: c[a]/c[b] if c[b] else None
    out = rates_r2(counters)
    out.update(override_rate=share('overrides', 'evaluated_decisions'), enforce_agree_rate=share('reason_enforce_agree', 'evaluated_decisions'),
               no_change_rate=None)
    return out
