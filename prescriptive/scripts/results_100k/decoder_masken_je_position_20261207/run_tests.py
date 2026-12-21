"""Scratch-Fassung von grouped_dropout gegen bestehende + neue Tests prüfen, ohne Projektdateien zu ändern."""
import importlib.util, sys, unittest, os
ROOT='/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription'
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[ROOT]
import prescriptive.estimators as est
which=sys.argv[1] if len(sys.argv)>1 else 'new'
path=os.path.join(HERE,'grouped_dropout.py' if which=='new' else 'grouped_dropout.orig.py')
spec=importlib.util.spec_from_file_location('prescriptive.estimators.grouped_dropout',path)
mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod);est.grouped_dropout=mod
spec2=importlib.util.spec_from_file_location('tgd',os.path.join(ROOT,'prescriptive/tests/test_grouped_dropout.py'))
tgd=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(tgd)
import numpy as np, torch
small_model=tgd.small_model

def per_position(groups=3):
    model,encoded=small_model(groups)
    model.params['fixed_dropout_masks']={'groups':groups,'decoder_masks':'per_position'}
    return model,encoded

class Recorder:
    """Erzeugte Masken je Schlüssel mitschreiben (nur Test)."""
    def __init__(self):
        self.seen={};self._orig=mod.FixedMaskSession._generate
        rec=self
        def gen(session,key,original,device):
            out=rec._orig(session,key,original,device)
            name_pos=key.split(':',1)[1]
            rec.seen.setdefault(name_pos,[]).append(tuple(v.clone() for v in out));return out
        mod.FixedMaskSession._generate=gen
    def close(self):mod.FixedMaskSession._generate=self._orig

class PerPositionTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1);torch.manual_seed(38)

    def test_decoder_mask_changes_per_position_fixed_within_set(self):
        model,encoded=per_position()
        rec=Recorder()
        try:
            with mod.fixed_mask_context(model,1,12) as session:
                model.draw_cases(encoded,12,max_steps=4)
                audit_positions=dict(session.max_positions)
        finally:rec.close()
        dec=[k for k in rec.seen if k.startswith('decoder.first_layer:')]
        self.assertGreaterEqual(len(dec),4)  # je Position eine Maske
        enc=[k for k in rec.seen if k.startswith('encoder')]
        self.assertTrue(all(':' not in k.split('.',1)[1] for k in enc))  # Encoder ohne Position
        for k in dec:
            for t in rec.seen[k][0]:
                g=t.reshape(t.shape[0],3,4,-1)   # gates, Satz, innere Ziehung, Breite
                self.assertTrue(all(torch.equal(g[:,:,0],g[:,:,j]) for j in range(1,4)))  # gleich innerhalb Satz
                self.assertFalse(torch.equal(g[:,0,0],g[:,1,0]))  # verschieden zwischen Sätzen
        a=rec.seen['decoder.first_layer:0'][0][0];b=rec.seen['decoder.first_layer:1'][0][0]
        self.assertFalse(torch.equal(a,b))  # Wechsel je Position
        self.assertEqual(audit_positions['decoder.first_layer'],len(dec))

    def test_repeated_rollout_reuses_same_position_masks(self):
        model,encoded=per_position()
        rec=Recorder()
        try:
            with mod.fixed_mask_context(model,1,12):
                model.draw_cases(encoded,12,max_steps=3)
                torch.manual_seed(5)
                model.draw_cases(encoded,12,max_steps=3)
        finally:rec.close()
        for k,v in rec.seen.items():
            if k.startswith('decoder'):
                self.assertEqual(len(v),2,k)
                self.assertTrue(all(torch.equal(x,y) for x,y in zip(v[0],v[1])),k)

    def test_process_rng_untouched_and_sliced_draws_equal_full(self):
        model,encoded=per_position()
        with mod.fixed_mask_context(model,1,12):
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

    def test_modes_differ_and_bad_mode_rejected(self):
        model,encoded=small_model()
        torch.manual_seed(77);old=model.draw_cases(encoded,12,max_steps=6)
        model.params['fixed_dropout_masks']['decoder_masks']='per_position'
        torch.manual_seed(77);new=model.draw_cases(encoded,12,max_steps=6)
        self.assertNotEqual(old,new)
        model.params['fixed_dropout_masks']['decoder_masks']='je_schritt'
        with self.assertRaisesRegex(ValueError,'decoder_masks'):
            model.draw_cases(encoded,12,max_steps=2)

if __name__=='__main__':
    suite=unittest.TestSuite()
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(tgd.FixedDropoutTests))
    if which=='new':suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(PerPositionTests))
    r=unittest.TextTestRunner(verbosity=2).run(suite);sys.exit(0 if r.wasSuccessful() else 1)
