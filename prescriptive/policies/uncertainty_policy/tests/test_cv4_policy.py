"""Tests Revision 04 (Entscheidungsberechtigung je Zielgröße, Zeit mit Conformance-Nebenbedingung, ohne Bankmodell)."""
from types import SimpleNamespace

import numpy as np
import pytest

from prescriptive.policies.uncertainty_policy.cv4_policy import (CV4Config, CV4Policy, NO_OVERRIDE, OVERRIDE, choose_r4, decide_r4,
                                                                 nearest_rank_from_distribution, rates)
from prescriptive.policies.uncertainty_policy.cv_sampler import OutcomeDraws

P = 'p'
K, J = 10, 30
ALL = dict(can_T=True, can_D=True)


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
    """Masken-Verschiebung je Ziel macht genau dieses Ziel epistemisch unsicher."""
    return draws(matrix(T, shift=10. if unsafe_T else 0.), matrix(D, shift=1. if unsafe_D else 0.))


# ---------------------------------------------------------------- reine Logik (Bewertungswerte direkt)

def test_spec_example_constraint_violated_conformance_wins():
    """Spezifikation Abschnitt 5: A 15 d / 2,8, B 22 d / 1,4, P90 hist 2, alles sicher → Conformance aktiv, B."""
    r = choose_r4({'A': 15., 'B': 22.}, {'A': 2.8, 'B': 1.4}, q=2., **ALL)
    assert (r['policy_mode'], r['best_T'], r['constraint_ok'], r['active_objective'], r['selected'], r['reason']) == \
           ('T_with_D_constraint', 'A', False, 'D', 'B', 'constraint_violated')


@pytest.mark.parametrize('can_T,can_D,mode,selected', [(True, True, 'T_with_D_constraint', 'A'), (True, False, 'T_only', 'A'),
                                                      (False, True, 'D_only', 'B'), (False, False, 'abstain', None)])
def test_four_modes(can_T, can_D, mode, selected):
    # A schneller, B konformer; A erfüllt die Nebenbedingung (1,5 ≤ 2)
    r = choose_r4({'A': 15., 'B': 22.}, {'A': 1.5, 'B': .4}, can_T, can_D, 2.)
    assert r['policy_mode'] == mode and r['selected'] == selected
    assert r['reason'] == {'T_with_D_constraint': 'time_constraint_ok', 'T_only': 'time_only', 'D_only': 'conformance_only',
                           'abstain': 'epistemic_abstention'}[mode]


def test_time_only_ignores_conformance_even_if_bad():
    r = choose_r4({'A': 15., 'B': 22.}, {'A': 9., 'B': .1}, True, False, 2.)
    assert r['selected'] == 'A' and r['constraint_ok'] is None


def test_constraint_boundary_inclusive():
    r = choose_r4({'A': 15., 'B': 22.}, {'A': 2., 'B': .1}, q=2., **ALL)
    assert r['constraint_ok'] and r['selected'] == 'A' and r['active_objective'] == 'T'


def test_both_violate_lower_conformance_value_wins():
    r = choose_r4({'A': 15., 'B': 22.}, {'A': 3., 'B': 4.}, q=2., **ALL)
    assert not r['constraint_ok'] and r['selected'] == 'A' and r['reason'] == 'constraint_violated' and r['active_objective'] == 'D'
    r = choose_r4({'A': 15., 'B': 22.}, {'A': 4., 'B': 3.}, q=2., **ALL)
    assert r['selected'] == 'B'


def test_time_tie_conformance_secondary():
    r = choose_r4({'A': 15., 'B': 15.}, {'A': 1., 'B': .5}, q=2., **ALL)
    assert r['selected'] == 'B' and r['reason'] == 'time_tie_conformance' and r['active_objective'] == 'D'


@pytest.mark.parametrize('V_D,can_D', [({'A': .5, 'B': .5}, True), ({'A': 1., 'B': .5}, False)])
def test_time_tie_bank_decides(V_D, can_D):
    r = choose_r4({'A': 15., 'B': 15.}, V_D, True, can_D, 2.)
    assert r['selected'] is None and r['reason'] == 'tie'


def test_conformance_only_tie_bank_decides():
    r = choose_r4({'A': 15., 'B': 22.}, {'A': .5, 'B': .5}, False, True, 2.)
    assert r['selected'] is None and r['reason'] == 'tie' and r['policy_mode'] == 'D_only'


def test_violated_with_conformance_tie_time_secondary():
    r = choose_r4({'A': 15., 'B': 22.}, {'A': 3., 'B': 3.}, q=2., **ALL)
    assert r['selected'] == 'A' and r['reason'] == 'constraint_violated_time_tiebreak' and r['active_objective'] == 'T'


def test_nearest_rank_from_distribution():
    counts = {'0': 17819, '1': 3007, '2': 1565, '3': 623, '4': 814, '5': 284}
    assert nearest_rank_from_distribution(counts, 90) == 2. and nearest_rank_from_distribution(counts, 70) == 0.
    assert nearest_rank_from_distribution({'0': 9, '7': 1}, 90) == 0. and nearest_rank_from_distribution({'0': 9, '7': 1}, 91) == 7.


def test_config_needs_constraint_per_point():
    with pytest.raises(ValueError):CV4Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: 40.}, q_D={P: 2.})
    with pytest.raises(ValueError):CV4Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: 40.}, q_D={P: 2.}, q_constraint={P: -1.})


# ---------------------------------------------------------------- mit Ziehungen (Sicherheit je Ziel, Mittel/ERM je Option)

def test_draws_spec_example():
    r = decide_r4(P, {'A': option(T_FAST, D_HIGH), 'B': option(T_SLOW, D_LOW)}, ['A', 'B'], CFG)
    s = r['summaries']
    assert s['A']['D']['method'] == 'erm' and s['B']['D']['method'] == 'mean'   # P90 3 > 2 bzw. 1 ≤ 2
    assert r['can_T'] and r['can_D'] and r['best_T'] == 'A' and r['V_D']['A'] > 2.8
    assert r['decision'] == OVERRIDE and r['selected'] == 'B' and r['reason'] == 'constraint_violated'


def test_constraint_uses_erm_not_mean():
    tail = [0]*24+[9]*6                                             # Mittel 1,8 ≤ 2, aber P90 9 > 2 → ERM ≈ 3,5 > 2
    r = decide_r4(P, {'A': option(T_FAST, tail), 'B': option(T_SLOW, D_LOW)}, ['A', 'B'], CFG)
    a = r['summaries']['A']['D']
    assert a['mean'] == pytest.approx(1.8) and a['method'] == 'erm' and a['V'] > 2.
    assert r['constraint_ok'] is False and r['selected'] == 'B'


def test_one_option_unsafe_at_T_conformance_only():
    r = decide_r4(P, {'A': option(T_FAST, D_HIGH, unsafe_T=True), 'B': option(T_SLOW, D_LOW)}, ['A', 'B'], CFG)
    assert (r['can_T'], r['can_D'], r['policy_mode'], r['selected']) == (False, True, 'D_only', 'B')
    assert r['unsafe'] == {'A': ['T']}


def test_one_option_unsafe_at_D_time_only():
    # B ist bei D unsicher: Conformance darf nicht entscheiden, also A trotz V_D(A) > 2
    r = decide_r4(P, {'A': option(T_FAST, D_HIGH), 'B': option(T_SLOW, D_LOW, unsafe_D=True)}, ['A', 'B'], CFG)
    assert (r['can_T'], r['can_D'], r['policy_mode'], r['selected'], r['reason']) == (True, False, 'T_only', 'A', 'time_only')


def test_unsafe_everywhere_abstains():
    r = decide_r4(P, {'A': option(unsafe_T=True), 'B': option(T_SLOW, unsafe_D=True)}, ['A', 'B'], CFG)
    assert r['decision'] == NO_OVERRIDE and r['reason'] == 'epistemic_abstention' and r['selected'] is None


# ---------------------------------------------------------------- Policy (ohne Bankmodell, Simulatorwahl erst danach)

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
    policy = CV4Policy(Sampler(), CFG, first_only=())
    assert policy.bank_model is None
    assert policy.choose(point, SimpleNamespace(case_id='c1', prefix=[]), ['A', 'B'], 0., Engine()) == 'B'
    assert order == ['sample', 'bank']
    row = policy.audit[-1]
    assert (row['bank_drawn'], row['selected'], row['executed'], row['changed_simulator_choice']) == ('A', 'B', 'B', True)
    c = policy.counters
    assert (c['overrides'], c['policy_mode_T_with_D_constraint'], c['active_D'], c['constraint_violated'], c['constraint_checked']) == \
           (1, 1, 1, 1, 1)
    r = rates(c)
    assert r['override_rate'] == 1. and r['constraint_violation_rate'] == 1. and r['mode_T_with_D_constraint_rate'] == 1.


def test_policy_abstention_keeps_simulator_choice():
    class Sampler:
        last_sampling = {'seed': 1}
        def knows(self, point):return True
        def sample(self, point, events, options, time):return {'A': option(unsafe_T=True, unsafe_D=True), 'B': option(T_SLOW)}
        def close(self):pass

    point = SimpleNamespace(name=P, kind='control_flow')
    engine = SimpleNamespace(bank_decision_context={'drawn_bank_option': 'A'})
    policy = CV4Policy(Sampler(), CFG, first_only=())
    assert policy.choose(point, SimpleNamespace(case_id='c1', prefix=[]), ['A', 'B'], 0., engine) is None
    row = policy.audit[-1]
    assert row['executed'] == 'A' and not row['changed_simulator_choice'] and row['policy_mode'] == 'abstain'
    assert rates(policy.counters)['abstention_rate'] == 1.
