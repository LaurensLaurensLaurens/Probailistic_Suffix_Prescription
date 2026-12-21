"""Tests Revision 03 (kritische Entscheidungen über q_crit, Durchsetzen auch bei gleicher Bankprognose) mit synthetischen 10×30-Ziehungen."""
from types import SimpleNamespace

import numpy as np
import pytest

from prescriptive.policies.uncertainty_policy.cv3_policy import CV3Config, CV3Policy, NO_OVERRIDE, OVERRIDE, decide_r3, rates
from prescriptive.policies.uncertainty_policy.cv_sampler import OutcomeDraws

P = 'p'
K, J = 10, 30


def matrix(values, shift=0.):
    rng = np.random.default_rng(0)
    v = np.asarray(values, dtype=float)
    return np.vstack([rng.permutation(v)+shift*k for k in range(K)])


def draws(T, D):
    T, D = np.asarray(T, float), np.asarray(D, float)
    return OutcomeDraws(T=T, D=D, T_raw=T.copy(), truncated=np.zeros(T.shape, bool), capped=np.zeros(T.shape, int),
                        length=np.ones(T.shape, int))


T_FAST, T_SLOW = np.linspace(10, 30, J), np.linspace(14, 34, J)
D_LOW = [0]*20+[1]*10                                               # Mittel 0,33
D_MID = [0]*10+[1]*20                                               # Mittel 0,67
CFG = CV3Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: 40.}, q_D={P: 4.}, q_crit={P: .5})


def safe(T=T_FAST, D=D_LOW):return draws(matrix(T), matrix(D))
def unsafe(T=T_FAST, D=D_LOW):return draws(matrix(T, shift=10.), matrix(D))


def test_config_needs_q_crit_per_point():
    with pytest.raises(ValueError):CV3Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: 40.}, q_D={P: 4.})
    with pytest.raises(ValueError):CV3Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: 40.}, q_D={P: 4.}, q_crit={P: float('nan')})


@pytest.mark.parametrize('bank', ['A', 'B'])
def test_enforced_whatever_the_bank_prediction(bank):
    r = decide_r3(P, {'A': safe(T_FAST), 'B': safe(T_SLOW)}, ['A', 'B'], bank, CFG)
    assert r['mode'] == 'T' and r['decision'] == OVERRIDE and r['selected'] == 'A'
    assert r['reason'] == ('enforce_agree' if bank == 'A' else 'intervention')


def test_one_option_unsafe_bank_decides():
    r = decide_r3(P, {'A': safe(T_FAST), 'B': unsafe(T_SLOW)}, ['A', 'B'], 'A', CFG)
    assert r['decision'] == NO_OVERRIDE and r['reason'] == 'epistemic_abstention' and r['selected'] is None
    assert r['risk_R'] is None and r['mode'] is None


def test_tie_bank_decides():
    r = decide_r3(P, {'A': safe(T_FAST), 'B': safe(T_FAST)}, ['A', 'B'], 'A', CFG)
    assert r['decision'] == NO_OVERRIDE and r['reason'] == 'tie' and r['psp_preference'] is None


def test_critical_switches_to_conformance():
    # A schneller, aber mehr Abweichungen; R = 0,67 > q_crit 0,5 → Modus D → B
    r = decide_r3(P, {'A': safe(T_FAST, D_MID), 'B': safe(T_SLOW, D_LOW)}, ['A', 'B'], 'A', CFG)
    assert r['risk_R'] == pytest.approx(20/30) and r['mode'] == 'D' and r['selected'] == 'B' and r['decision'] == OVERRIDE


def test_not_critical_stays_time_mode_and_threshold_is_strict():
    cfg = CV3Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: 40.}, q_D={P: 4.}, q_crit={P: 20/30})
    r = decide_r3(P, {'A': safe(T_FAST, D_MID), 'B': safe(T_SLOW, D_LOW)}, ['A', 'B'], 'B', cfg)
    assert r['risk_R'] == pytest.approx(cfg.q_crit[P]) and r['mode'] == 'T' and r['selected'] == 'A'


def test_risk_only_over_safe_options():
    # C unsicher mit vielen Abweichungen: zählt nicht für R, A/B bleiben im Zeitmodus
    r = decide_r3(P, {'A': safe(T_FAST), 'B': safe(T_SLOW), 'C': unsafe(T_SLOW, [5]*J)}, ['A', 'B', 'C'], 'B', CFG)
    assert r['safe'] == ['A', 'B'] and r['risk_R'] == pytest.approx(10/30) and r['mode'] == 'T' and r['selected'] == 'A'


def test_erm_switch_still_uses_historical_q():
    d_tail = [0]*26+[6]*4                                           # P90 6 > q_D 4 → ERM; Mittel 0,8 > q_crit → Modus D
    r = decide_r3(P, {'A': safe(T_FAST, d_tail), 'B': safe(T_SLOW)}, ['A', 'B'], 'B', CFG)
    s = r['summaries']
    assert s['A']['D']['method'] == 'erm' and s['B']['D']['method'] == 'mean' and s['A']['T']['method'] == 'mean'
    assert r['mode'] == 'D' and r['selected'] == 'B'


def test_policy_enforces_agreeing_choice_against_drawn_bank():
    """Prognose A, Simulator hat B gezogen, PSP will A → OVERRIDE A (Revision 02: NO_OVERRIDE, ausgeführt B)."""
    class Sampler:
        last_sampling = {'seed': 1}
        def knows(self, point):return True
        def sample(self, point, events, options, time):return {'A': safe(T_FAST), 'B': safe(T_SLOW)}
        def close(self):pass

    class Bank:
        def predict(self, point, events, admissible):return 'A', {'A': .8, 'B': .2}

    point = SimpleNamespace(name=P, kind='control_flow')
    engine = SimpleNamespace(bank_decision_context={'drawn_bank_option': 'B', 'logits': None})
    policy = CV3Policy(Sampler(), CFG, Bank(), first_only=())
    assert policy.choose(point, SimpleNamespace(case_id='c1', prefix=[]), ['A', 'B'], 0., engine) == 'A'
    row = policy.audit[-1]
    assert (row['bank_predicted'], row['bank_drawn'], row['psp_preference'], row['decision'], row['executed'], row['reason']) == \
           ('A', 'B', 'A', OVERRIDE, 'A', 'enforce_agree')
    assert row['changed_simulator_choice']
    c = policy.counters
    assert (c['overrides'], c['enforced_agree'], c['interventions'], c['changed_simulator_choice']) == (1, 1, 0, 1)
    r = rates(c)
    assert r['override_rate'] == 1. and r['enforce_agree_rate'] == 1. and r['intervention_rate'] == 0.
