"""CV/ERM-Policy (2026-12-08): Zerlegung, ERM, Entscheidungslogik, Bank als Kandidat, Zählwerke, Bankmischung."""
import json
import math
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np

from prescriptive.estimators.grouped_dropout import grouped_statistics
from prescriptive.policies.uncertainty_policy.cv_policy import (CVConfig, CVPolicy, decide_cv, entropic_risk, rates,
    uncertainty)
from prescriptive.policies.uncertainty_policy.cv_sampler import OutcomeDraws, mix_bank_outcomes
from prescriptive.policies.uncertainty_policy.statistics import BASELINE

CONFIG = CVConfig(time_scale_days=20.)


def outcome(T, D, *, capped=0, truncated=False):
    T = np.asarray(T,dtype=float);D = np.asarray(D,dtype=float)*np.ones_like(T)
    return OutcomeDraws(T=T,D=D,T_raw=T+capped,truncated=np.full(T.shape,truncated),
        capped=np.full(T.shape,int(capped>0)),length=np.full(T.shape,10))


def steady(mean, spread=.5, K=10, J=30, seed=0):
    """Kleine aleatorische Streuung, keine Maskenunterschiede."""
    rng = np.random.default_rng(seed)
    base = mean+spread*rng.standard_normal(J)
    return np.tile(base,(K,1))


class UncertaintyTests(unittest.TestCase):
    def test_decomposition_matches_spec_and_corrected_epi(self):
        y = np.random.default_rng(1).gamma(2.,5.,size=(10,30))+np.arange(10)[:,None]
        u = uncertainty(y)
        self.assertAlmostEqual(u['alea_var']+u['epi_var_raw'],u['total_var'],places=9)
        g = grouped_statistics(y.reshape(-1),10)
        self.assertAlmostEqual(u['epi_var_corrected'],float(g['epistemic_variance']))
        self.assertAlmostEqual(u['alea_cv'],math.sqrt(u['alea_var'])/y.mean())
        self.assertAlmostEqual(u['epi_cv_raw'],math.sqrt(y.mean(axis=1).var())/y.mean())

    def test_deviation_denominator_stabilized_and_zero_mean(self):
        d = np.zeros((10,30));d[0,0] = 3.
        u = uncertainty(d,1.)
        self.assertEqual(u['denominator'],1.)
        self.assertEqual(uncertainty(np.zeros((10,30)))['epi_cv_raw'],0.)

    def test_noise_only_epi_is_corrected_towards_zero(self):
        y = np.random.default_rng(3).exponential(20.,size=(10,30))
        u = uncertainty(y)
        self.assertGreater(u['epi_cv_raw'],.1)
        self.assertLess(u['epi_cv_corrected'],u['epi_cv_raw'])


class ERMTests(unittest.TestCase):
    def test_erm_at_least_mean_scale_only_via_ratio_and_small_gamma_is_mean(self):
        y = np.random.default_rng(2).exponential(20.,size=(10,30))
        self.assertGreaterEqual(entropic_risk(y,20.,.2),y.mean())
        self.assertAlmostEqual(entropic_risk(y,20.,.2),entropic_risk(y,40.,.4),places=9)
        self.assertAlmostEqual(entropic_risk(y,20.,1e-6),y.mean(),places=3)

    def test_erm_over_all_300_not_per_mask(self):
        y = np.zeros((10,30));y[0] = 30.
        expected = 20./.2*(math.log(np.mean(np.exp(.2*y.reshape(-1)/20.))))
        self.assertAlmostEqual(entropic_risk(y,20.,.2),expected)


class DecisionTests(unittest.TestCase):
    def test_epistemic_filter_and_abstention(self):
        noisy = steady(20.)+np.arange(10)[:,None]*8.
        draws = {'A':outcome(noisy,0.),'B':outcome(steady(25.),0.),BASELINE:outcome(steady(30.),0.)}
        record = decide_cv('p',draws,['A','B'],CONFIG)
        self.assertEqual(record['excluded'],{'A':['epistemic_time']})
        self.assertEqual(record['selected'],'B')
        all_noisy = {'A':outcome(noisy,0.),'B':outcome(noisy+5,0.),BASELINE:outcome(steady(30.),0.)}
        record = decide_cv('p',all_noisy,['A','B'],CONFIG)
        self.assertEqual(record['reason'],'abstention')
        self.assertIsNone(record['selected'])

    def test_time_case_with_bank_tie_and_bank_best(self):
        draws = {'A':outcome(steady(20.),1.),'B':outcome(steady(18.),3.),BASELINE:outcome(steady(19.),1.)}
        record = decide_cv('p',draws,['A','B'],CONFIG)
        self.assertEqual(record['optimization'],'time')
        self.assertEqual(record['conformance_feasible'],['A',BASELINE])
        self.assertEqual(record['reason'],'bank_best')
        self.assertIsNone(record['selected'])
        tie = {'A':outcome(steady(20.),1.),'B':outcome(steady(25.),1.),BASELINE:outcome(steady(20.),1.)}
        self.assertEqual(decide_cv('p',tie,['A','B'],CONFIG)['reason'],'bank_best')

    def test_conformance_case_when_nothing_meets_limit(self):
        draws = {'A':outcome(steady(10.),4.),'B':outcome(steady(30.),3.),BASELINE:outcome(steady(20.),3.5)}
        record = decide_cv('p',draws,['A','B'],CONFIG)
        self.assertEqual(record['optimization'],'conformance')
        self.assertEqual(record['selected'],'B')
        self.assertAlmostEqual(record['gain_V_D'],.5)

    def test_mean_or_erm_by_aleatoric_cv(self):
        wide = np.random.default_rng(4).exponential(20.,size=(1,300)).reshape(10,30)
        draws = {'A':outcome(steady(20.,.5),0.),'B':outcome(wide,0.),BASELINE:outcome(steady(30.),0.)}
        record = decide_cv('p',draws,['A','B'],CVConfig(time_scale_days=20.,epi_threshold=10.))
        self.assertEqual(record['summaries']['A']['V_T_method'],'mean')
        self.assertEqual(record['summaries']['B']['V_T_method'],'erm')
        self.assertAlmostEqual(record['summaries']['B']['V_T'],entropic_risk(wide,20.,.2))


class FakeSampler:
    design = {'policy':'cv_erm'}
    last_sampling = {'seed':1}

    def __init__(self, draws):self.draws = draws
    def knows(self, point):return True
    def sample(self, point, prefix, options, time, weights):
        self.weights = weights
        return {label:self.draws[label] for label in [*options,BASELINE]}
    def close(self):pass


def engine(point, options):
    return SimpleNamespace(bank_decision_context={'case':'c','point':point,'time':100.,
        'logits':np.log(np.full((1,len(options)),1/len(options))),'option_token_ids':{o:i for i,o in enumerate(options)},
        'feasible_options':list(options),'min_probability':0.})


class PolicyTests(unittest.TestCase):
    def test_choose_counts_and_audit(self):
        draws = {'A':outcome(steady(15.),0.,capped=2.),'B':outcome(steady(25.),0.,truncated=True),BASELINE:outcome(steady(20.),0.)}
        policy = CVPolicy(FakeSampler(draws),CONFIG)
        point = SimpleNamespace(name='channel+angebot_nachlegen',kind='control_flow')
        case = SimpleNamespace(case_id='c',prefix=[])
        self.assertEqual(policy.choose(point,case,['A','B'],100.,engine(point.name,['A','B'])),'A')
        self.assertIsNone(policy.choose(point,case,['A','B'],100.,engine(point.name,['A','B'])))
        self.assertEqual(policy.counters['repeated_point_fallback'],1)
        self.assertEqual(policy.counters['interventions'],1)
        self.assertEqual(policy.counters['suffixes'],600)
        self.assertEqual(policy.counters['truncated_suffixes'],300)
        self.assertEqual(policy.counters['capped_suffixes'],300)
        r = rates(policy.counters)
        self.assertEqual(r['decision_points'],1)
        self.assertEqual(r['abstention_rate'],0.)
        self.assertEqual(r['time_optimization_rate'],1.)
        self.assertEqual(r['truncated_suffix_rate'],.5)
        self.assertEqual(r['capped_over_1d_suffix_rate'],.5)
        self.assertAlmostEqual(r['mean_capped_days_per_suffix'],1.)
        with tempfile.TemporaryDirectory() as td:
            policy.save_audit(td)
            saved = json.loads((Path(td)/'counters.json').read_text())
            self.assertEqual(saved['counters']['interventions'],1)
            self.assertEqual(len(np.load(Path(td)/'draws.npz').files),18)
            decision = json.loads((Path(td)/'decisions.json').read_text())[0]
            self.assertIn('epi_cv_corrected',decision['summaries']['A']['T'])
            self.assertIn('epi_cv_raw',decision['summaries']['A']['T'])

    def test_abstention_and_single_option_leave_bank(self):
        noisy = steady(20.)+np.arange(10)[:,None]*8.
        draws = {'A':outcome(noisy,0.),'B':outcome(noisy+1,0.),BASELINE:outcome(steady(20.),0.)}
        policy = CVPolicy(FakeSampler(draws),CONFIG)
        point = SimpleNamespace(name='handle_leads',kind='control_flow')
        case = SimpleNamespace(case_id='c',prefix=[])
        self.assertIsNone(policy.choose(point,case,['A','B'],100.,engine(point.name,['A','B'])))
        self.assertEqual(policy.counters['abstentions'],1)
        self.assertIsNone(policy.choose(point,SimpleNamespace(case_id='d',prefix=[]),['A'],100.,engine(point.name,['A'])))
        self.assertEqual(policy.counters['single_option_fallback'],1)


class BankMixtureTests(unittest.TestCase):
    def test_slots_taken_together_from_one_option(self):
        a = outcome(np.full((10,30),1.),0.);b = outcome(np.full((10,30),2.),5.,capped=1.)
        mixed,indices = mix_bank_outcomes({'A':a,'B':b},{'A':.5,'B':.5},np.random.default_rng(0))
        np.testing.assert_array_equal(mixed.T,np.where(indices==0,1.,2.))
        np.testing.assert_array_equal(mixed.D,np.where(indices==0,0.,5.))
        np.testing.assert_array_equal(mixed.T_raw,np.where(indices==0,1.,3.))


if __name__=='__main__':
    unittest.main()
