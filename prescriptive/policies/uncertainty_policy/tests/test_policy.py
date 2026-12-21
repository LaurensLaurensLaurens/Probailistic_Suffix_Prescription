import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from prescriptive.policies.uncertainty_policy import (BASELINE,VariantDraws,binary_entropy,
    CalibrationReference,CalibrationCollector,DecisionConfig,UncertaintyPolicy,decide,split_calibration_validation)
from prescriptive.policies.uncertainty_policy.baseline import bank_weights
from prescriptive.policies.uncertainty_policy.statistics import mix_bank,paired_metric_mc_se
from prescriptive.policies.uncertainty_policy.validation import validate_observed,observed_rows


DESIGN={'K':10,'J':30,'weights':'test-only'}


def draws(mean=5.,p=1.,spread=0.):
    C=np.zeros((10,30));C[:,:int(30*p)]=1
    T=np.full((10,30),mean)+np.tile(np.linspace(-spread,spread,30),(10,1))
    return VariantDraws(C,T)


def reference(epi=.5,ale=100.,floor=.2,labels=('A','B',BASELINE)):
    values={'point':{label:{'epi_C':[epi]*20,'epi_T':[100.]*20,'ale_T':[ale]*20,'ale_C':[1.]*20}
        for label in labels}}
    return CalibrationReference(DESIGN,values,{'point':[floor]*60},{'calibration_cases':['cal']})


class StatisticsTests(unittest.TestCase):
    def test_entropy_boundaries_and_time_components(self):
        np.testing.assert_array_equal(binary_entropy([0,.5,1]),[0.,1.,0.])
        C=np.tile([0,1],(10,15));T=np.tile(np.arange(30,dtype=float),(10,1))
        result=VariantDraws(C,T).summary()
        self.assertAlmostEqual(result['ale_C'],1.)
        self.assertEqual(result['epi_C'],0.)
        self.assertTrue(result['epi_T_clipped'])
        self.assertLess(result['epi_T_raw'],0)
        self.assertEqual(result['epi_T'],0.)
        self.assertEqual(result['mean_T'],14.5)

    def test_mask_disagreement_and_finite_j_noise(self):
        C=np.zeros((10,30));C[5:]=1
        stats=VariantDraws(C,np.ones((10,30))).summary()
        self.assertEqual(stats['ale_C'],0.)
        self.assertEqual(stats['epi_C'],1.)
        # Bei identischer wahrer Wahrscheinlichkeit kann Binomialrauschen allein
        # bereits eine positive Plug-in-Entropiedifferenz erzeugen.
        C=np.random.default_rng(42).binomial(1,.5,(10,30))
        self.assertGreater(VariantDraws(C,np.ones((10,30))).summary()['epi_C'],0.)

    def test_bank_mixture_and_paired_contrast(self):
        variants={'A':draws(2.),'B':draws(20.)}
        mixed,indices=mix_bank(variants,{'A':.9,'B':.1},np.random.default_rng(41))
        np.testing.assert_array_equal(mixed.T,np.where(indices==0,2.,20.))
        # Quantile aus der Mischung, keine gemittelten Aktionsquantile.
        expected=np.quantile(mixed.T,.9)
        self.assertEqual(mixed.summary()['q90_T'],expected)
        original=VariantDraws(np.ones((10,30)),np.arange(300).reshape(10,30))
        shifted=VariantDraws(original.C,original.T+2)
        self.assertEqual(paired_metric_mc_se(original,shifted,'mean_T'),0.)
        self.assertLess(paired_metric_mc_se(original,shifted,'q90_T'),1e-12)

    def test_invalid_draws_rejected(self):
        with self.assertRaises(ValueError):VariantDraws(np.ones((10,30)),np.full((10,30),np.nan))
        with self.assertRaises(ValueError):VariantDraws(np.full((10,30),.5),np.ones((10,30)))


class BaselineTests(unittest.TestCase):
    def context(self,p,options,minimum=0.):
        labels=['A','B','C'];ids={label:i for i,label in enumerate(labels)}
        return {'case':'c','point':'point','time':100.,'logits':np.log(np.asarray([p])),
            'option_token_ids':ids,'feasible_options':options,'min_probability':minimum}

    def test_bank_normalizes_over_real_actions_not_the_complement(self):
        context=self.context([.2,.3,.4,.1],['A','B','C'])
        result=bank_weights(context,point='point',case_id='c',options=['A','B','C'],time=100.)
        np.testing.assert_allclose(list(result.values()),np.array([.2,.3,.4])/.9)

    def test_feasibility_redirection_respects_probability_cutoff(self):
        context=self.context([.1,.3,.5,.1],['A','B'],.2)
        result=bank_weights(context,point='point',case_id='c',options=['A','B'],time=100.)
        np.testing.assert_allclose([result['A'],result['B']],[.15625,.84375])

    def test_stale_context_rejected(self):
        context=self.context([.2,.3,.4,.1],['A','B'])
        with self.assertRaises(ValueError):bank_weights(context,point='point',case_id='other',options=['A','B'],time=100.)


class CalibrationAndDecisionTests(unittest.TestCase):
    def test_eighty_percentile_rejects_candidate_and_retains_cutoff_ties(self):
        ref=reference()
        ref.pooled_conformance['point']=[.25]*40+[.5]*60
        variants={'A':draws(2.,p=.3),'B':draws(3.,p=.5),BASELINE:draws(5.)}
        old=decide('point',variants,ref,DecisionConfig(conformance_quantile=.3))
        self.assertEqual(old['selected'],'A')
        new=decide('point',variants,ref)
        self.assertEqual(DecisionConfig().conformance_quantile,.8)
        self.assertEqual(ref.lower_conformance('point'),.5)
        self.assertEqual(new['conformance_cutoff'],.5)
        self.assertIn('low_relative_conformance',new['rejected']['A'])
        self.assertEqual(new['selected'],'B')
        self.assertNotIn(BASELINE,new['rejected'])

    def test_case_partition_and_fingerprint(self):
        records=[{'case':'c','point':'point','variant':label,**draws().summary()} for label in ('A','B',BASELINE)]
        fitted=CalibrationReference.fit(records,design=DESIGN,calibration_cases=['c'],training_cases=['train'],
            test_cases=['test'],validation_cases=['valid'])
        fitted.assert_design(DESIGN)
        with self.assertRaises(ValueError):fitted.assert_design({**DESIGN,'J':31})
        with self.assertRaises(ValueError):CalibrationReference.fit(records,design=DESIGN,
            calibration_cases=['c'],training_cases=['c'],test_cases=['test'])
        a,b=split_calibration_validation(['a','b','c','d'])
        self.assertFalse(a&b);self.assertEqual(a|b,{'a','b','c','d'})
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'ref.json';fitted.save(path)
            self.assertEqual(CalibrationReference.load(path).design,DESIGN)

    def test_zero_ties_do_not_reject_lowest_uncertainty(self):
        ref=reference(epi=0.)
        ref.by_variant['point']['A']['epi_T']=[0.]*20
        result=decide('point',{'A':draws(2.),'B':draws(3.),BASELINE:draws(5.)},ref)
        self.assertEqual(result['selected'],'A')
        self.assertNotIn('A',result['rejected'])

    def test_epistemic_then_conformance_filter(self):
        C=np.zeros((10,30));C[5:]=1
        uncertain=VariantDraws(C,np.full((10,30),2.))
        result=decide('point',{'A':uncertain,'B':draws(3.,p=.1),BASELINE:draws(6.)},reference())
        self.assertEqual(result['reason'],'no_candidate')
        self.assertEqual(result['rejected']['A'],['epistemic_conformance'])
        self.assertEqual(result['rejected']['B'],['low_relative_conformance'])

    def test_q90_is_used_for_all_variants_and_baseline(self):
        # A besitzt eine kurze Mitte, aber langen oberen Rand.
        T=np.full((10,30),2.);T[:,24:]=20.
        A=VariantDraws(np.ones_like(T),T)
        result=decide('point',{'A':A,'B':draws(4.),BASELINE:draws(8.)},reference(ale=1.))
        self.assertEqual(result['metric'],'q90_T')
        self.assertEqual(result['selected'],'B')
        self.assertEqual(result['gain_days'],4.)

    def test_baseline_not_filtered_and_delta_is_strict(self):
        result=decide('point',{'A':draws(4.),'B':draws(8.),BASELINE:draws(5.,p=0.)},reference(),DecisionConfig(delta_days=1.))
        self.assertIsNone(result['selected'])
        self.assertEqual(result['reason'],'insufficient_gain')
        self.assertNotIn(BASELINE,result['rejected'])

    def test_relative_floor_is_not_absolute_guarantee(self):
        result=decide('point',{'A':draws(2.,p=0.),'B':draws(3.,p=0.),BASELINE:draws(5.,p=0.)},reference(floor=0.))
        self.assertEqual(result['selected'],'A')
        self.assertIn('relative_conformance_cutoff_is_zero',result['flags'])
        absolute=decide('point',{'A':draws(2.,p=0.),'B':draws(3.,p=0.),BASELINE:draws(5.,p=0.)},
            reference(floor=0.),DecisionConfig(min_p_conform=.5))
        self.assertIsNone(absolute['selected'])

    def test_optional_conformance_comparison_with_bank(self):
        variants={'A':draws(2.,p=.5),'B':draws(3.,p=.8),BASELINE:draws(5.,p=1.)}
        original=decide('point',variants,reference())
        self.assertEqual(original['selected'],'A')
        protected=decide('point',variants,reference(),DecisionConfig(max_p_conform_drop=0.))
        self.assertIsNone(protected['selected'])
        self.assertIn('worse_conformance_than_bank',protected['rejected']['A'])

    def test_validation_requires_observed_action_and_disjoint_cases(self):
        ref=reference();values=draws(5.)
        row={'case':'valid','point':'point','variant':'A','observed_variant':'A',
            'C':values.C,'T':values.T,'actual_C':1,'actual_T':5}
        result=validate_observed([row],ref,validation_cases=['valid'])
        self.assertEqual(result['brier'],0.)
        self.assertEqual(result['coverage']['0.9'],1.)
        with self.assertRaises(ValueError):validate_observed([{**row,'observed_variant':'B'}],ref,validation_cases=['valid'])
        with self.assertRaises(ValueError):validate_observed([row],ref,validation_cases=['cal','valid'])


class PolicyTests(unittest.TestCase):
    def test_collector_saves_raw_draws_and_joins_only_observed_outcome(self):
        import pandas as pd
        from prescriptive.helpers.datasets import add_paths
        add_paths()
        class FakeSampler:
            design=DESIGN
            def knows(self,point):return True
            def sample(self,*args):return {'A':draws(2.),'B':draws(3.),BASELINE:draws(5.)}
            def close(self):pass
        point=SimpleNamespace(name='point',kind='control_flow')
        case=SimpleNamespace(case_id='c',prefix=[])
        engine=SimpleNamespace(truncated_cases=set(),bank_decision_context={'case':'c','point':'point','time':100.,
            'logits':np.log(np.array([[.4,.6]])),'option_token_ids':{'A':0,'B':1},
            'drawn_bank_option':'B','feasible_options':['A','B'],'min_probability':0.})
        collector=CalibrationCollector(FakeSampler())
        self.assertIsNone(collector.choose(point,case,['A','B'],100.,engine))
        events=pd.DataFrame([{'case:concept:name':'c','concept:name':'A_Pending',
            'lifecycle:transition':'complete','time:timestamp':pd.Timestamp(100+86400,unit='s',tz='UTC')}])
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'collector.json';collector.save(path)
            source=json.loads(path.read_text())
            self.assertEqual(source['truncated_cases'],[])
            with np.load(path.with_suffix('.draws.npz')) as arrays,patch(
                    'prescriptive.policies.konformanz_policy.abweichungen',return_value=0):
                rows=observed_rows(source,arrays,events,cases=['c'])
                self.assertEqual(len(rows),1)
                self.assertEqual(rows[0]['observed_variant'],'B')
                self.assertEqual(rows[0]['actual_T'],1.)
                self.assertEqual(rows[0]['actual_C'],1)
                baseline=observed_rows(source,arrays,events,cases=['c'],target='bank')
                self.assertEqual(baseline[0]['variant'],BASELINE)
                with self.assertRaises(ValueError):
                    observed_rows({**source,'truncated_cases':['c']},arrays,events,cases=['c'])

    def test_policy_returns_none_for_bank_and_counts_actual_visits(self):
        class FakeSampler:
            design=DESIGN
            last_sampling={'seed':42}
            def knows(self,point):return True
            def sample(self,*args):return {'A':draws(2.),'B':draws(3.),BASELINE:draws(5.)}
            def close(self):pass
        ref=reference()
        ref.by_variant['channel+angebot_nachlegen']=ref.by_variant.pop('point')
        ref.pooled_conformance['channel+angebot_nachlegen']=ref.pooled_conformance.pop('point')
        policy=UncertaintyPolicy(FakeSampler(),ref)
        point=SimpleNamespace(name='channel+angebot_nachlegen',kind='control_flow')
        case=SimpleNamespace(case_id='c',prefix=[])
        engine=SimpleNamespace(bank_decision_context={'case':'c','point':point.name,'time':100.,
            'logits':np.log(np.array([[.4,.6]])),'option_token_ids':{'A':0,'B':1},
            'feasible_options':['A','B'],'min_probability':0.})
        self.assertEqual(policy.choose(point,case,['A','B'],100.,engine),'A')
        self.assertIsNone(policy.choose(point,case,['A','B'],100.,engine))
        self.assertEqual(policy.counters['interventions'],1)
        self.assertEqual(policy.counters['repeated_point_fallback'],1)
        with tempfile.TemporaryDirectory() as td:
            policy.save_audit(td)
            self.assertEqual(json.loads((Path(td)/'counters.json').read_text())['interventions'],1)
            self.assertEqual(len(np.load(Path(td)/'draws.npz').files),6)


class RandomBaselineTests(unittest.TestCase):
    """Zufall statt Bank (2026-12-07): Vergleichsarm, Rückfall und Kalibrierungsfortsetzung."""
    point=SimpleNamespace(name='channel+angebot_nachlegen',kind='control_flow')

    def sampler(self,variants=None):
        class FakeSampler:
            design=DESIGN
            last_sampling={'seed':42}
            def knows(self,point):return True
            def sample(self,point,events,options,time,weights):
                self.weights=weights
                return variants or {'A':draws(2.),'B':draws(3.),BASELINE:draws(5.)}
            def close(self):pass
        return FakeSampler()

    def test_uniform_weights_and_keyed_choice_independent_of_call_order(self):
        from prescriptive.policies.uncertainty_policy.baseline import RandomBaseline,uniform_weights
        self.assertEqual(uniform_weights(['A','B','C']),{'A':1/3,'B':1/3,'C':1/3})
        cases=[SimpleNamespace(case_id=f'Application_{i}') for i in range(40)]
        first,second=RandomBaseline(7),RandomBaseline(7)
        forward={c.case_id:[first.choose(self.point,c,['A','B']) for _ in range(3)] for c in cases}
        backward={c.case_id:[second.choose(self.point,c,['A','B']) for _ in range(3)] for c in reversed(cases)}
        self.assertEqual(forward,backward)
        chosen=[x for values in forward.values() for x in values]
        self.assertTrue(20<chosen.count('A')<100)
        self.assertNotEqual(forward,{c.case_id:[RandomBaseline(8).choose(self.point,c,['A','B'])] for c in cases})
        employee=SimpleNamespace(name='point',kind='employee')
        self.assertIsNone(first.choose(employee,cases[0],['A','B']))
        # Einzeloption zählt den Besuch, wählt aber nicht.
        third=RandomBaseline(7)
        self.assertIsNone(third.choose(self.point,cases[0],['A']))
        self.assertEqual(third.visits[(cases[0].case_id,self.point.name)],1)

    def test_policy_falls_back_to_random_arm_choice_and_uses_uniform_weights(self):
        from prescriptive.policies.uncertainty_policy.policy import RandomPolicy
        ref=reference(floor=1.)  # Conformance-Untergrenze verwirft alle Optionen
        ref.by_variant[self.point.name]=ref.by_variant.pop('point')
        ref.pooled_conformance[self.point.name]=ref.pooled_conformance.pop('point')
        sampler=self.sampler({'A':draws(2.,p=.5),'B':draws(3.,p=.5),BASELINE:draws(5.,p=.5)})
        policy=UncertaintyPolicy(sampler,ref,baseline='random',random_seed=11)
        arm=RandomPolicy(11)
        self.assertFalse(policy.requires_bank_baseline)
        engine=SimpleNamespace()  # kein Bankkontext nötig
        for i in range(30):
            case=SimpleNamespace(case_id=f'Application_{i}',prefix=[])
            for _ in range(2):  # zweiter Besuch: angebot_nachlegen nur beim ersten Besuch bewertet
                self.assertEqual(policy.choose(self.point,case,['A','B'],100.,engine),
                    arm.choose(self.point,case,['A','B'],100.,engine))
        self.assertEqual(sampler.weights,{'A':.5,'B':.5})
        self.assertEqual(policy.counters['interventions'],0)
        self.assertEqual(policy.counters['repeated_point_fallback'],30)
        self.assertTrue(all(row['applied']==row['fallback_choice'] for row in policy.audit))

    def test_intervention_overrides_random_fallback(self):
        ref=reference()
        ref.by_variant[self.point.name]=ref.by_variant.pop('point')
        ref.pooled_conformance[self.point.name]=ref.pooled_conformance.pop('point')
        policy=UncertaintyPolicy(self.sampler(),ref,baseline='random',random_seed=11)
        case=SimpleNamespace(case_id='Application_3',prefix=[])
        self.assertEqual(policy.choose(self.point,case,['A','B'],100.,SimpleNamespace()),'A')
        self.assertEqual(policy.audit[-1]['applied'],'A')
        self.assertEqual(policy.audit[-1]['baseline'],'random')
        with self.assertRaises(ValueError):UncertaintyPolicy(self.sampler(),ref,baseline='random')
        with self.assertRaises(ValueError):UncertaintyPolicy(self.sampler(),ref,baseline='zufall',random_seed=1)

    def test_collector_continues_random_and_records_it_as_observed(self):
        from prescriptive.policies.uncertainty_policy.policy import RandomPolicy
        sampler=self.sampler()
        collector=CalibrationCollector(sampler,baseline='random',random_seed=5)
        arm=RandomPolicy(5)
        for i in range(10):
            case=SimpleNamespace(case_id=f'Application_{i}',prefix=[])
            choice=collector.choose(self.point,case,['A','B'],100.,SimpleNamespace())
            self.assertEqual(choice,arm.choose(self.point,case,['A','B'],100.,None))
            self.assertTrue(all(r['observed_action']==choice for r in collector.records if r['case']==case.case_id))
        self.assertEqual(sampler.weights,{'A':.5,'B':.5})

    def test_compare_labels_random_arm(self):
        import pandas as pd
        from prescriptive.policies.uncertainty_policy.evaluation import compare
        row={'start':'s','case:RequestedAmount':1,'case:LoanGoal':'g','case:ApplicationType':'t',
            'events':10,'conformance_deviations':0,'conformant':True,'business_end':True,'truncated':False}
        random_arm=pd.DataFrame([{**row,'case':'r/Application_1','cycle_days':10.},{**row,'case':'r/Application_2','cycle_days':20.}])
        policy=pd.DataFrame([{**row,'case':'p/Application_1','cycle_days':8.},{**row,'case':'p/Application_2','cycle_days':19.}])
        result,paired=compare(random_arm,policy,label='random')
        self.assertEqual(result['mean_gain_days'],1.5)
        self.assertEqual(result['baseline_arm'],'random')
        self.assertIn('random',result);self.assertNotIn('bank',result)
        self.assertIn('cycle_days_random',paired)


class SamplerTests(unittest.TestCase):
    def test_incomplete_suffixes_are_rejected_and_slice_is_cleared(self):
        from prescriptive.helpers.datasets import add_paths
        add_paths()
        from prescriptive.policies.uncertainty_policy.sampler import _sample
        class FakeModel:
            def _encode(self,events):return [None]*4
            def draw_cases(self,*args,**kwargs):
                self.last_draw_status={'ended':[[True,False]]}
                return [[[],[]]]
        model=FakeModel()
        self.assertEqual(_sample(model,'unused',([], 'A',42,2,0,2,1)),(None,None,1))
        self.assertFalse(hasattr(model,'_dropout_draw_slice'))

    def test_eos_telemetry_distinguishes_limit_from_real_termination(self):
        import torch
        from prescriptive.tests.test_grouped_dropout import small_model
        torch.set_num_threads(1);torch.manual_seed(38)
        model,encoded=small_model()
        model.params['track_completion']=True
        model.draw_cases(encoded,12,max_steps=2)
        self.assertFalse(np.asarray(model.last_draw_status['ended']).any())
        with torch.no_grad():
            layer=model.net.decoder.output_layers['concept:name_mean']
            layer.weight.zero_();layer.bias.fill_(-1000);layer.bias[4]=1000
        model.draw_cases(encoded,12,completion_steps=5)
        self.assertTrue(np.asarray(model.last_draw_status['ended']).all())


if __name__=='__main__':unittest.main()
