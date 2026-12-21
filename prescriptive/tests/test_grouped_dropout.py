"""Feste Modellziehungen: Masken über Zeit/Aktionen halten, Prozessrauschen trennen."""
import contextlib
import io
from types import SimpleNamespace
import unittest

import numpy as np
from sklearn.preprocessing import StandardScaler
import torch

from prescriptive.helpers.datasets import add_paths
add_paths()
from prescriptive.estimators.psp_model import ACTIVITY, TIME_COLUMNS, PSPModel
from prescriptive.estimators import grouped_dropout
from prescriptive.estimators.grouped_dropout import fixed_mask_context, grouped_statistics
from evaluation_v2.probabilistic_evaluation import ProbabilisticEvaluation
from model.dropout_uncertainty_enc_dec_LSTM.dropout_uncertainty_model import DropoutUncertaintyEncoderDecoderLSTM


def small_model(groups=3):
    labels={'A|complete':1,'B|complete':2,'Decision|complete':3,'EOS':4}
    with contextlib.redirect_stdout(io.StringIO()):
        net=DropoutUncertaintyEncoderDecoderLSTM(
            data_set_categories=[[(ACTIVITY,5,labels)],[(name,1,{}) for name in TIME_COLUMNS]],
            enc_feat=[[ACTIVITY],TIME_COLUMNS],dec_feat=[[ACTIVITY],TIME_COLUMNS[:2]],
            seq_len_pred=5,hidden_size=8,num_layers=2,dropout=.2,numeric_conditioning=ACTIVITY)
    with torch.no_grad():
        event=net.decoder.output_layers[ACTIVITY+'_mean']
        event.bias[0]=-100;event.bias[3:]=-100
        for name in TIME_COLUMNS[:2]:
            for suffix,bias in [('mean',.5),('var',-2.)]:
                layer=net.decoder.output_layers[name+'_'+suffix]
                layer.weight.zero_();layer.bias.fill_(bias)
    net.eval()
    model=PSPModel.__new__(PSPModel)
    model.net=net
    model.params={'time_on_event':True,'keyed_noise':True,'fixed_dropout_masks':{'groups':groups}}
    scaler=StandardScaler().fit(np.array([[-1.],[1.]]))
    model.encoder_decoder=SimpleNamespace(window_size=16,min_suffix_size=5,
        continuous_encoders={name:scaler for name in TIME_COLUMNS})
    ev=ProbabilisticEvaluation.__new__(ProbabilisticEvaluation)
    ev.inverted_suffix_categories=[{number:name for name,number in labels.items()}]
    ev.all_cat_attributes,ev.all_num_attributes=[ACTIVITY],TIME_COLUMNS[:2]
    ev.prefix_cat_attributes,ev.prefix_num_attributes=[ACTIVITY],TIME_COLUMNS
    ev.use_variance_cat,ev.sample_argmax,ev.eos_id=True,False,4
    model._cached_evaluator=ev
    encoded=[([[torch.full((1,3),3,dtype=torch.long)],[torch.zeros(1,3) for _ in TIME_COLUMNS]],
        (None,None),torch.ones(1,3),3)]
    return model,encoded


class FixedDropoutTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)
        torch.manual_seed(38)

    def test_masks_held_across_steps_and_repeated_rollouts_but_noise_changes(self):
        model,encoded=small_model()
        before={k:v.clone() for k,v in model.net.state_dict().items()}
        with fixed_mask_context(model,1,12) as session:
            first=model.draw_cases(encoded,12,max_steps=4)[0]
            stored={name:tuple(v.clone() for v in masks) for name,masks in session.cache.items()}
            self.assertEqual(len(stored),4)
            for masks in stored.values():
                for tensor in masks:
                    grouped=tensor.reshape(4,3,4,-1)
                    self.assertTrue(torch.equal(grouped[:,:,0],grouped[:,:,1]))
                    self.assertFalse(torch.equal(grouped[:,0,0],grouped[:,1,0]))
            torch.manual_seed(681)
            second=model.draw_cases(encoded,12,max_steps=4)[0]
            for name,masks in session.cache.items():
                self.assertTrue(all(torch.equal(a,b) for a,b in zip(masks,stored[name])))
            self.assertNotEqual(first,second)
            # Auch unter einer festen Maskengruppe unterscheiden sich Prozessziehungen.
            self.assertGreater(len({str(s) for s in first[:4]}),1)
            self.assertTrue(all(session.calls[name]>1 for name in stored if name.startswith('decoder')))
        self.assertFalse(hasattr(model.net,'_fixed_mask_session'))
        for _,layer in model.net.named_modules():
            self.assertNotIn('_mc_dropout_sample_mask',layer.__dict__)
        self.assertTrue(all(torch.equal(v,model.net.state_dict()[k]) for k,v in before.items()))

    def test_dedicated_mask_rng_does_not_consume_process_draws(self):
        model,_=small_model()
        with fixed_mask_context(model,1,12):
            state=torch.get_rng_state().clone()
            model.net.decoder.first_layer._mc_dropout_sample_mask(12,torch.device('cpu'))
            self.assertTrue(torch.equal(state,torch.get_rng_state()))

    def test_new_context_gets_new_masks_and_exception_restores_methods(self):
        model,encoded=small_model()
        with fixed_mask_context(model,1,12) as first:
            model.draw_cases(encoded,12,max_steps=2)
            masks=first.cache['decoder.first_layer'][0].clone()
        with self.assertRaisesRegex(RuntimeError,'probe'):
            with fixed_mask_context(model,1,12) as second:
                model.draw_cases(encoded,12,max_steps=2)
                self.assertFalse(torch.equal(masks,second.cache['decoder.first_layer'][0]))
                raise RuntimeError('probe')
        self.assertFalse(hasattr(model.net,'_fixed_mask_session'))
        self.assertNotIn('_mc_dropout_sample_mask',model.net.decoder.first_layer.__dict__)

    def test_legacy_sampler_does_not_change_without_opt_in(self):
        model,encoded=small_model()
        del model.params['fixed_dropout_masks']
        torch.manual_seed(731)
        expected=model._draw_cases(encoded,12,max_steps=4)
        state=torch.get_rng_state().clone()
        torch.manual_seed(731)
        actual=model.draw_cases(encoded,12,max_steps=4)
        self.assertEqual(expected,actual)
        self.assertTrue(torch.equal(state,torch.get_rng_state()))

    def test_invalid_budget_and_argmax_rejected(self):
        model,encoded=small_model()
        with self.assertRaisesRegex(ValueError,'teilbar'):
            model.draw_cases(encoded,10)
        model._evaluator().sample_argmax=True
        with self.assertRaisesRegex(ValueError,'Sampling'):
            model.draw_cases(encoded,12)

    def test_variance_decomposition_corrects_inner_mc_noise(self):
        values=np.array([[-1.,0.,1.],[1.,2.,3.],[3.,4.,5.]]).ravel()
        result=grouped_statistics(values,3)
        self.assertAlmostEqual(result['aleatoric_variance'],1.)
        self.assertAlmostEqual(result['epistemic_variance'],4.-1./3)
        self.assertAlmostEqual(result['mc_se_mean'],np.sqrt(4./3))
        self.assertAlmostEqual(result['conditional_process_mc_se'],1./3)
        # Bei gleichen Gruppenmitteln bleibt die negative Rohschätzung sichtbar.
        zero=grouped_statistics(np.tile([-1.,0.,1.],3),3)
        self.assertTrue(zero['epistemic_clipped'])
        self.assertLess(zero['epistemic_variance_unclipped'],0)
        self.assertEqual(zero['epistemic_std'],0.)
        both=grouped_statistics(np.stack([values,values+10]),3)
        np.testing.assert_array_equal(both['aleatoric_variance'],[1.,1.])

    def test_sliced_draws_reuse_global_masks_and_process_noise(self):
        model,encoded=small_model()
        torch.manual_seed(512)
        full=model.draw_cases(encoded,12,max_steps=4)[0]
        masks=[]
        for indices in ([0,1,2,3],[4,5,6,7],[8,9,10,11]):
            model._dropout_draw_slice={'total_draws':12,'indices':indices}
            torch.manual_seed(512)
            block=model.draw_cases(encoded,len(indices),max_steps=4)[0]
            for actual,expected in zip(block,[full[i] for i in indices]):
                self.assertEqual([x[0] for x in actual],[x[0] for x in expected])
                np.testing.assert_allclose([x[1:] for x in actual],[x[1:] for x in expected],rtol=1e-6,atol=1e-6)
            masks.append(model.last_dropout_audit['seed'])
        self.assertEqual(len(set(masks)),1)
        del model._dropout_draw_slice


def per_position_model(groups=3):
    model,encoded=small_model(groups)
    model.params['fixed_dropout_masks']={'groups':groups,'decoder_masks':'per_position'}
    return model,encoded


class _MaskRecorder:
    """Erzeugte Masken je Schlüssel (Schicht[:Position]) mitschreiben, nur für Tests."""
    def __init__(self):
        self.seen,self._orig={},grouped_dropout.FixedMaskSession._generate
        recorder=self
        def generate(session,key,original,device):
            out=recorder._orig(session,key,original,device)
            recorder.seen.setdefault(key.split(':',1)[1],[]).append(tuple(v.clone() for v in out))
            return out
        grouped_dropout.FixedMaskSession._generate=generate

    def close(self):
        grouped_dropout.FixedMaskSession._generate=self._orig


class DecoderMaskPerPositionTests(unittest.TestCase):
    """decoder_masks='per_position' (2026-12-07): Encoder-Maske je Satz, Decoder-Maske je Suffix-Position und Satz.

    Das Spielmodell reagiert kaum auf Decoder-Masken; die Wirkung auf Ziehungen wurde am echten Laurens-1 geprüft
    (results_100k/decoder_masken_je_position_20261207). Hier: Erzeugung, Gleichheit innerhalb/Verschiedenheit zwischen
    Sätzen, Wiederholbarkeit, Zufallsstrom, Teilblöcke.
"""
    def setUp(self):
        torch.set_num_threads(1)
        torch.manual_seed(38)

    def test_decoder_mask_changes_per_position_and_is_fixed_within_set(self):
        model,encoded=per_position_model()
        recorder=_MaskRecorder()
        try:
            with fixed_mask_context(model,1,12) as session:
                model.draw_cases(encoded,12,max_steps=4)
                positions=dict(session.max_positions)
        finally:
            recorder.close()
        decoder=[k for k in recorder.seen if k.startswith('decoder.first_layer:')]
        self.assertGreaterEqual(len(decoder),4)
        self.assertTrue(all(':' not in k for k in recorder.seen if k.startswith('encoder')))
        for key in decoder:
            for mask in recorder.seen[key][0]:
                grouped=mask.reshape(mask.shape[0],3,4,-1)
                self.assertTrue(all(torch.equal(grouped[:,:,0],grouped[:,:,j]) for j in range(1,4)))
                self.assertFalse(torch.equal(grouped[:,0,0],grouped[:,1,0]))
        self.assertFalse(torch.equal(recorder.seen['decoder.first_layer:0'][0][0],recorder.seen['decoder.first_layer:1'][0][0]))
        self.assertEqual(positions['decoder.first_layer'],len(decoder))

    def test_repeated_rollout_reuses_position_masks(self):
        model,encoded=per_position_model()
        recorder=_MaskRecorder()
        try:
            with fixed_mask_context(model,1,12):
                model.draw_cases(encoded,12,max_steps=3)
                torch.manual_seed(5)
                model.draw_cases(encoded,12,max_steps=3)
        finally:
            recorder.close()
        for key,masks in recorder.seen.items():
            if key.startswith('decoder'):
                self.assertEqual(len(masks),2,key)
                self.assertTrue(all(torch.equal(a,b) for a,b in zip(masks[0],masks[1])),key)

    def test_process_rng_untouched_and_sliced_draws_equal_full(self):
        model,encoded=per_position_model()
        with fixed_mask_context(model,1,12):
            state=torch.get_rng_state().clone()
            model.net.decoder.first_layer._mc_dropout_sample_mask(12,torch.device('cpu'))
            self.assertTrue(torch.equal(state,torch.get_rng_state()))
        torch.manual_seed(512)
        full=model.draw_cases(encoded,12,max_steps=4)[0]
        for indices in ([0,1,2,3],[4,5,6,7],[8,9,10,11]):
            model._dropout_draw_slice={'total_draws':12,'indices':indices}
            torch.manual_seed(512)
            block=model.draw_cases(encoded,len(indices),max_steps=4)[0]
            for actual,expected in zip(block,[full[i] for i in indices]):
                self.assertEqual([x[0] for x in actual],[x[0] for x in expected])
                np.testing.assert_allclose([x[1:] for x in actual],[x[1:] for x in expected],rtol=1e-6,atol=1e-6)
            self.assertEqual(model.last_dropout_audit['decoder_masks'],'per_position')
        del model._dropout_draw_slice

    def test_unknown_mode_rejected(self):
        model,encoded=small_model()
        model.params['fixed_dropout_masks']['decoder_masks']='je_schritt'
        with self.assertRaisesRegex(ValueError,'decoder_masks'):
            model.draw_cases(encoded,12,max_steps=2)



class DecoderMaskSharedTests(unittest.TestCase):
    """decoder_masks='shared' (2026-12-08, CV/ERM-Policy): eine Decoder-Maske für alle Sätze und Positionen, Encoder je Satz."""
    def setUp(self):
        torch.set_num_threads(1)
        torch.manual_seed(38)

    def _model(self,groups=3):
        model,encoded=small_model(groups)
        model.params['fixed_dropout_masks']={'groups':groups,'decoder_masks':'shared'}
        return model,encoded

    def test_decoder_shared_across_sets_encoder_per_set(self):
        model,encoded=self._model()
        seen={}
        original=grouped_dropout.FixedMaskSession._generate
        def generate(session,key,orig,device,**kw):
            out=original(session,key,orig,device,**kw)
            seen.setdefault(key.split(':',1)[1],[]).append(tuple(v.clone() for v in out))
            return out
        grouped_dropout.FixedMaskSession._generate=generate
        try:
            with fixed_mask_context(model,1,12):
                model.draw_cases(encoded,12,max_steps=4)
                torch.manual_seed(9)
                model.draw_cases(encoded,12,max_steps=4)
        finally:
            grouped_dropout.FixedMaskSession._generate=original
        decoder=[k for k in seen if k.startswith('decoder')]
        encoder=[k for k in seen if k.startswith('encoder')]
        self.assertTrue(decoder and encoder)
        for key in decoder:
            self.assertTrue(key.endswith(':shared'))
            self.assertEqual(len(seen[key]),1,key)
            for mask in seen[key][0]:
                rows=mask.reshape(mask.shape[0],12,-1)
                self.assertTrue(all(torch.equal(rows[:,0],rows[:,j]) for j in range(1,12)))
        for key in encoder:
            for mask in seen[key][0]:
                grouped=mask.reshape(mask.shape[0],3,4,-1)
                self.assertTrue(all(torch.equal(grouped[:,:,0],grouped[:,:,j]) for j in range(1,4)))
                self.assertFalse(torch.equal(grouped[:,0,0],grouped[:,1,0]))
        self.assertEqual(model.last_dropout_audit['decoder_masks'],'shared')

    def test_process_rng_untouched_and_sliced_draws_equal_full(self):
        model,encoded=self._model()
        torch.manual_seed(512)
        full=model.draw_cases(encoded,12,max_steps=4)[0]
        for indices in ([0,1,2,3],[4,5,6,7],[8,9,10,11]):
            model._dropout_draw_slice={'total_draws':12,'indices':indices}
            torch.manual_seed(512)
            block=model.draw_cases(encoded,len(indices),max_steps=4)[0]
            for actual,expected in zip(block,[full[i] for i in indices]):
                self.assertEqual([x[0] for x in actual],[x[0] for x in expected])
                np.testing.assert_allclose([x[1:] for x in actual],[x[1:] for x in expected],rtol=1e-6,atol=1e-6)
        del model._dropout_draw_slice


if __name__=='__main__':
    unittest.main()
