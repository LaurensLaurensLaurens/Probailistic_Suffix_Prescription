"""Tests reine Conformance-Policy (cvd_policy.py): nur V_D entscheidet, epistemischer Filter nur bei D, Mittel/ERM je Option."""
from types import SimpleNamespace

import numpy as np
import pytest

from prescriptive.policies.uncertainty_policy.cvd_policy import CV4Config, CVDPolicy, NO_OVERRIDE, OVERRIDE, choose_d, decide_d, rates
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
D_LOW = [0]*20+[1]*10                                               # Mittel 0,33, P90 1
D_HIGH = [2]*6+[3]*24                                               # Mittel 2,8, P90 3
CFG = CV4Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: 40.}, q_D={P: 2.}, q_constraint={P: 2.})


def option(T=T_FAST, D=D_LOW, unsafe_T=False, unsafe_D=False):
    return draws(matrix(T, shift=10. if unsafe_T else 0.), matrix(D, shift=1. if unsafe_D else 0.))


def test_lower_conformance_value_wins_regardless_of_time():
    r = choose_d({'A': 1.5, 'B': .4}, True, {'A': 15., 'B': 22.})
    assert (r['policy_mode'], r['selected'], r['reason'], r['active_objective'], r['best_T']) == ('D_only', 'B', 'conformance_only', 'D', 'A')


def test_even_within_any_constraint_conformance_wins():
    # Revision 04 hätte A genommen (V_D 1,5 ≤ q 2); die reine Conformance-Policy nimmt B
    assert choose_d({'A': 1.5, 'B': 1.4}, True)['selected'] == 'B'


def test_not_safe_at_D_abstains():
    r = choose_d({'A': 1.5, 'B': .4}, False, {'A': 15., 'B': 22.})
    assert r['selected'] is None and r['policy_mode'] == 'abstain' and r['reason'] == 'epistemic_abstention'


def test_tie_bank_decides_no_time_tiebreak():
    r = choose_d({'A': .5, 'B': .5}, True, {'A': 15., 'B': 22.})
    assert r['selected'] is None and r['reason'] == 'tie' and r['policy_mode'] == 'D_only'


def test_draws_unsafe_at_T_does_not_matter():
    r = decide_d(P, {'A': option(T_FAST, D_HIGH, unsafe_T=True), 'B': option(T_SLOW, D_LOW)}, ['A', 'B'], CFG)
    assert (r['can_T'], r['can_D'], r['policy_mode'], r['selected'], r['decision']) == (False, True, 'D_only', 'B', OVERRIDE)


def test_draws_unsafe_at_D_abstains():
    r = decide_d(P, {'A': option(T_FAST, D_HIGH), 'B': option(T_SLOW, D_LOW, unsafe_D=True)}, ['A', 'B'], CFG)
    assert (r['can_D'], r['policy_mode'], r['selected'], r['decision']) == (False, 'abstain', None, NO_OVERRIDE)


def test_draws_erm_switch_per_option():
    tail = [0]*24+[9]*6                                             # Mittel 1,8, aber P90 9 > 2 → ERM ≈ 3,5
    flat = [2]*30                                                   # Mittel 2,0, P90 2 ≤ 2 → Mittel
    r = decide_d(P, {'A': option(T_FAST, tail), 'B': option(T_SLOW, flat)}, ['A', 'B'], CFG)
    a, b = r['summaries']['A']['D'], r['summaries']['B']['D']
    assert a['method'] == 'erm' and b['method'] == 'mean' and a['mean'] == pytest.approx(1.8) and a['V'] > 2.
    assert r['selected'] == 'B'                                     # nach Mittelwerten wäre es A


def test_policy_reads_simulator_choice_only_after_deciding():
    order = []

    class Sampler:
        last_sampling = {'seed': 1}
        def knows(self, point):return True
        def sample(self, point, events, options, time):
            order.append('sample')
            return {'A': option(T_FAST, D_HIGH), 'B': option(T_SLOW, D_LOW)}
        def close(self):pass

    class Engine:
        @property
        def bank_decision_context(self):
            order.append('bank')
            return {'drawn_bank_option': 'A', 'logits': None}

    point = SimpleNamespace(name=P, kind='control_flow')
    policy = CVDPolicy(Sampler(), CFG, first_only=())
    assert policy.choose(point, SimpleNamespace(case_id='c1', prefix=[]), ['A', 'B'], 0., Engine()) == 'B'
    assert order == ['sample', 'bank']
    row = policy.audit[-1]
    assert (row['bank_drawn'], row['selected'], row['executed'], row['changed_simulator_choice']) == ('A', 'B', 'B', True)
    c = policy.counters
    assert (c['overrides'], c['policy_mode_D_only'], c['active_D'], c['constraint_checked']) == (1, 1, 1, 0)
    r = rates(c)
    assert r['override_rate'] == 1. and r['mode_D_only_rate'] == 1. and r['constraint_violation_rate'] is None


def test_policy_first_only_and_abstention_keep_simulator_choice():
    class Sampler:
        last_sampling = {'seed': 1}
        def knows(self, point):return True
        def sample(self, point, events, options, time):return {'A': option(D=D_HIGH), 'B': option(T_SLOW, unsafe_D=True)}
        def close(self):pass

    point = SimpleNamespace(name=P, kind='control_flow')
    engine = SimpleNamespace(bank_decision_context={'drawn_bank_option': 'A'})
    policy = CVDPolicy(Sampler(), CFG, first_only=(P,))
    case = SimpleNamespace(case_id='c1', prefix=[])
    assert policy.choose(point, case, ['A', 'B'], 0., engine) is None
    row = policy.audit[-1]
    assert row['executed'] == 'A' and not row['changed_simulator_choice'] and row['policy_mode'] == 'abstain'
    assert policy.choose(point, case, ['A', 'B'], 1., engine) is None and len(policy.audit) == 1   # zweiter Besuch: Bank
    assert rates(policy.counters)['abstention_rate'] == 1.
