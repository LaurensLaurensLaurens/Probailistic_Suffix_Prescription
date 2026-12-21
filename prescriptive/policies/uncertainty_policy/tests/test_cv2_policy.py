"""Abnahmetests Revision 02 (Spezifikation S. 6, Abschnitt 11) mit synthetischen 10×30-Ziehungen."""
from types import SimpleNamespace

import numpy as np
import pytest

from prescriptive.policies.uncertainty_policy.cv2_policy import (CV2Config, CV2Policy, NO_OVERRIDE, OVERRIDE, decide_r2, p90)
from prescriptive.policies.uncertainty_policy.cv_sampler import OutcomeDraws

P = 'p'
K, J = 10, 30


def matrix(values, shift=0.):
    """K Zeilen = Permutationen derselben 30 Werte (gleiche Maskenmittel → U_epi,corr = 0), optional je Maske verschoben."""
    rng = np.random.default_rng(0)
    v = np.asarray(values, dtype=float)
    return np.vstack([rng.permutation(v)+shift*k for k in range(K)])


def draws(T, D):
    T, D = np.asarray(T, float), np.asarray(D, float)
    return OutcomeDraws(T=T, D=D, T_raw=T.copy(), truncated=np.zeros(T.shape, bool), capped=np.zeros(T.shape, int),
                        length=np.ones(T.shape, int))


T_FAST, T_SLOW = np.linspace(10, 30, J), np.linspace(14, 34, J)   # P90 = v[26]: 27,9 bzw. 31,9
D_LOW = [0]*20+[1]*10                                               # Mittel 0,33, P90 1
CFG = CV2Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: 40.}, q_D={P: 4.})


def safe(T=T_FAST, D=D_LOW):return draws(matrix(T), matrix(D))
def unsafe(T=T_FAST, D=D_LOW):return draws(matrix(T, shift=10.), matrix(D))


def test_p90_nearest_rank():
    assert p90(matrix(T_FAST)) == pytest.approx(T_FAST[26])
    assert p90(np.arange(1, 11)) == 9


@pytest.mark.parametrize('bank', ['A', 'B'])
def test_one_option_unsafe_no_intervention(bank):
    for good, bad in (('A', 'B'), ('B', 'A')):
        r = decide_r2(P, {good: safe(T_FAST), bad: unsafe(T_SLOW)}, ['A', 'B'], bank, CFG)
        assert r['decision'] == NO_OVERRIDE and r['reason'] == 'epistemic_abstention' and r['psp_preference'] is None
        assert r['unsafe'] == {bad: ['T']}


def test_both_safe_intervene_against_bank():
    r = decide_r2(P, {'A': safe(T_SLOW), 'B': safe(T_FAST)}, ['A', 'B'], 'A', CFG)
    assert r['decision'] == OVERRIDE and r['selected'] == 'B' and r['mode'] == 'T'
    r = decide_r2(P, {'A': safe(T_FAST), 'B': safe(T_SLOW)}, ['A', 'B'], 'B', CFG)
    assert r['decision'] == OVERRIDE and r['selected'] == 'A'


def test_preference_equals_bank_no_change():
    r = decide_r2(P, {'A': safe(T_FAST), 'B': safe(T_SLOW)}, ['A', 'B'], 'A', CFG)
    assert r['decision'] == NO_OVERRIDE and r['reason'] == 'no_change' and r['psp_preference'] == 'A'


def test_only_one_time_p90_exceeds():
    high = np.linspace(10, 50, J)                                   # P90 45,9 > 40
    r = decide_r2(P, {'A': safe(high), 'B': safe(T_SLOW)}, ['A', 'B'], 'A', CFG)
    s = r['summaries']
    assert s['A']['T']['method'] == 'erm' and s['A']['T']['V'] == s['A']['T']['ERM']
    assert [s['A']['D']['method'], s['B']['T']['method'], s['B']['D']['method']] == ['mean']*3


def test_d_p90_exceeded_but_means_low_stays_time_mode():
    d_tail = [0]*26+[6]*4                                           # Mittel 0,8 ≤ 4, P90 6 > 4
    r = decide_r2(P, {'A': safe(T_FAST, d_tail), 'B': safe(T_SLOW)}, ['A', 'B'], 'B', CFG)
    s = r['summaries']
    assert s['A']['D']['method'] == 'erm' and s['B']['D']['method'] == 'mean' and r['mode'] == 'T'
    assert r['selected'] == 'A'


def test_one_d_mean_above_q_switches_to_conformance():
    r = decide_r2(P, {'A': safe(T_FAST, [5]*J), 'B': safe(T_SLOW)}, ['A', 'B'], 'A', CFG)
    assert r['mode'] == 'D' and r['selected'] == 'B'               # B schneller? nein, aber weniger Abweichungen


def test_equality_no_switch_and_tie_no_intervention():
    cfg = CV2Config(time_scale_days=21.9, tau_T=.05, tau_D=.1, q_T={P: float(T_FAST[26])}, q_D={P: 1.})
    r = decide_r2(P, {'A': safe(T_FAST, [1]*J), 'B': safe(T_FAST, [1]*J)}, ['A', 'B'], 'A', cfg)
    s = r['summaries']['A']
    assert s['T']['method'] == 'mean' and s['D']['method'] == 'mean'   # P90 = q: keine ERM-Umschaltung
    assert s['D']['mean'] == 1. and r['mode'] == 'T'                    # μ_D = q_D: kein Conformance-Modus
    assert r['decision'] == NO_OVERRIDE and r['reason'] == 'tie' and r['psp_preference'] is None


def test_policy_compares_with_predicted_bank_and_keeps_drawn_choice():
    """Prognose A, Simulator hat B gezogen, PSP will A → NO_OVERRIDE; ausgeführt wird B (gewollter Prognosefehler)."""
    class Sampler:
        last_sampling = {'seed': 1}
        def knows(self, point):return True
        def sample(self, point, events, options, time):return {'A': safe(T_FAST), 'B': safe(T_SLOW)}
        def close(self):pass

    class Bank:
        def predict(self, point, events, admissible):return 'A', {'A': .8, 'B': .2}

    point = SimpleNamespace(name=P, kind='control_flow')
    case = SimpleNamespace(case_id='c1', prefix=[])
    engine = SimpleNamespace(bank_decision_context={'drawn_bank_option': 'B', 'logits': None})
    policy = CV2Policy(Sampler(), CFG, Bank(), first_only=())
    assert policy.choose(point, case, ['A', 'B'], 0., engine) is None
    row = policy.audit[-1]
    assert (row['bank_predicted'], row['bank_drawn'], row['psp_preference'], row['decision'], row['executed']) == \
           ('A', 'B', 'A', NO_OVERRIDE, 'B')
    # Prognose B, gezogen B, PSP will A → OVERRIDE A, ändert die Simulatorwahl
    policy.bank_model = SimpleNamespace(predict=lambda *a: ('B', {'A': .3, 'B': .7}))
    case2 = SimpleNamespace(case_id='c2', prefix=[])
    assert policy.choose(point, case2, ['A', 'B'], 0., engine) == 'A'
    assert policy.audit[-1]['executed'] == 'A' and policy.audit[-1]['changed_simulator_choice']
