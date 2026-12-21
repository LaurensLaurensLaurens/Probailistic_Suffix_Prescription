"""Gemeinsame Ziele, Paarung und Auswahl erst nach Prüfung aller Optionen."""
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np

from prescriptive.policies.uncertainty_policy import BASELINE,DecisionConfig,UncertaintyPolicy,VariantDraws,decide
from prescriptive.policies.uncertainty_policy.contrast import paired_joint_contrast
from .test_policy import draws,reference


class PairedJointContrastTests(unittest.TestCase):
    def test_paired_noise_cancels_for_time_and_conformance(self):
        rng=np.random.default_rng(42)
        C=rng.binomial(1,.5,(10,30))
        T=20+rng.uniform(0,20,(10,30))
        baseline=VariantDraws(C,T)
        candidate=VariantDraws(C,T-2)
        result=paired_joint_contrast(candidate,baseline)
        self.assertAlmostEqual(result['gain_days'],2.)
        self.assertLess(result['contrast_mc_se_days'],1e-14)
        self.assertEqual(result['contrast_mc_se_conformance'],0.)
        self.assertEqual(result['gain_conformance'],0.)

    def test_mask_groups_remain_the_sampling_units_when_j_repeated(self):
        C=np.zeros((10,30));C[5:]=1
        candidate=VariantDraws(C,np.full_like(C,2.))
        baseline=VariantDraws(np.zeros_like(C),np.full_like(C,5.))
        original=paired_joint_contrast(candidate,baseline)
        repeated=paired_joint_contrast(
            VariantDraws(np.tile(C,(1,5)),np.full((10,150),2.)),
            VariantDraws(np.zeros((10,150)),np.full((10,150),5.)))
        self.assertAlmostEqual(original['contrast_mc_se_conformance'],1/6)
        self.assertEqual(original['contrast_mc_se_conformance'],repeated['contrast_mc_se_conformance'])

    def test_uncertainty_can_remove_apparent_conformance_advantage(self):
        C=np.zeros((10,30));C[9]=1
        contrast=paired_joint_contrast(VariantDraws(C,np.full_like(C,2.)),draws(5.,p=0.),2.)
        self.assertGreater(contrast['gain_conformance'],0)
        self.assertLess(contrast['lower_mc_gain_conformance'],0)

    def test_mismatched_mask_shapes_rejected(self):
        with self.assertRaises(ValueError):
            paired_joint_contrast(draws(),VariantDraws(np.ones((10,31)),np.ones((10,31))))


class JointDecisionTests(unittest.TestCase):
    def test_fast_conformance_loser_rejected_and_slower_joint_winner_selected(self):
        values={'A':draws(1.,p=.3),'B':draws(4.,p=.8),BASELINE:draws(8.,p=.5)}
        result=decide('point',values,reference(),DecisionConfig.joint())
        self.assertEqual(result['selected'],'B')
        self.assertIn('worse_conformance_than_bank',result['rejected']['A'])
        self.assertEqual(result['metric'],'mean_T')
        self.assertAlmostEqual(result['gain_conformance'],.3)

    def test_time_only_and_conformance_only_improvements_both_fall_back_to_bank(self):
        values={'A':draws(1.,p=.5),'B':draws(9.,p=.8),BASELINE:draws(8.,p=.5)}
        result=decide('point',values,reference(),DecisionConfig.joint())
        self.assertIsNone(result['selected'])
        self.assertEqual(result['reason'],'no_joint_candidate')
        self.assertIn('insufficient_conformance_gain',result['rejected']['A'])
        self.assertIn('insufficient_time_gain',result['rejected']['B'])
        self.assertNotIn(BASELINE,result['rejected'])

    def test_test_all_time_margins_before_picking_fastest(self):
        # A ist im Mittel schneller, aber der Unterschied schwankt nach Maske.
        bank_t=np.full((10,30),10.)
        fast_t=np.tile(np.array([0.]*5+[18.]*5)[:,None],(1,30))
        values={'A':VariantDraws(draws(p=.8).C,fast_t),'B':draws(9.2,p=.8),
            BASELINE:VariantDraws(draws(p=.5).C,bank_t)}
        result=decide('point',values,reference(),DecisionConfig.joint())
        self.assertEqual(result['selected'],'B')
        self.assertIn('insufficient_time_gain',result['rejected']['A'])
        self.assertLess(result['contrasts']['A']['lower_mc_gain_days'],.5)

    def test_joint_mode_keeps_mean_even_when_aleatoric_time_is_high(self):
        T=np.full((10,30),2.);T[:,24:]=20.
        values={'A':VariantDraws(draws(p=.8).C,T),'B':draws(7.,p=.8),BASELINE:draws(10.,p=.5)}
        result=decide('point',values,reference(ale=1.),DecisionConfig.joint())
        self.assertEqual(result['metric'],'mean_T')
        self.assertEqual(result['selected'],'A')

    def test_close_times_prefer_higher_conformance(self):
        values={'A':draws(4.,p=.7),'B':draws(4.04,p=.8),BASELINE:draws(8.,p=.5)}
        result=decide('point',values,reference(),DecisionConfig.joint())
        self.assertEqual(result['selected'],'B')
        separated=decide('point',{**values,'B':draws(4.06,p=.8)},reference(),DecisionConfig.joint())
        self.assertEqual(separated['selected'],'A')

    def test_threshold_ties_are_inclusive_without_float_rounding_rejection(self):
        values={'A':draws(4.5,p=.7),'B':draws(8.,p=.8),BASELINE:draws(5.,p=.5)}
        result=decide('point',values,reference(),DecisionConfig.joint(min_conformance_gain=.2))
        self.assertEqual(result['selected'],'A')
        self.assertAlmostEqual(result['lower_mc_gain_conformance'],.2)

    def test_unchanged_legacy_default_can_reproduce_previous_policy(self):
        values={'A':draws(1.,p=.3),'B':draws(4.,p=.8),BASELINE:draws(8.,p=.5)}
        self.assertEqual(decide('point',values,reference())['selected'],'A')

    def test_config_and_example_agree(self):
        with self.assertRaises(ValueError):DecisionConfig(objective='unknown')
        with self.assertRaises(ValueError):DecisionConfig.joint(min_conformance_gain=float('nan'))
        with self.assertRaises(ValueError):DecisionConfig.joint(time_tie_days=-1)
        with self.assertRaises(ValueError):DecisionConfig(min_conformance_gain=.02)
        path=Path(__file__).parents[1]/'example_config.json'
        self.assertEqual(DecisionConfig(**json.loads(path.read_text())['decision']),DecisionConfig.joint())

    def test_policy_bank_fallback_and_joint_audit_counters(self):
        ref=reference()
        class FakeSampler:
            design=ref.design
            last_sampling={'seed':42}
            def knows(self,point):return True
            def sample(self,*args):
                return {'A':draws(1.,p=.5),'B':draws(9.,p=.8),BASELINE:draws(8.,p=.5)}
        policy=UncertaintyPolicy(FakeSampler(),ref,config=DecisionConfig.joint())
        point=SimpleNamespace(name='point',kind='control_flow')
        case=SimpleNamespace(case_id='c',prefix=[])
        engine=SimpleNamespace(bank_decision_context={'case':'c','point':'point','time':100.,
            'logits':np.log(np.array([[.4,.6]])),'option_token_ids':{'A':0,'B':1},
            'feasible_options':['A','B'],'min_probability':0.})
        self.assertIsNone(policy.choose(point,case,['A','B'],100.,engine))
        self.assertEqual(policy.counters['joint_conformance_filter_options'],1)
        self.assertEqual(policy.counters['joint_time_filter_options'],1)
        self.assertEqual(policy.counters['no_candidate_fallbacks'],1)
        self.assertEqual(policy.counters['interventions'],0)
        self.assertEqual(policy.audit[0]['objective'],'joint')


if __name__=='__main__':unittest.main()
