"""Laurens-1: eingefrorene Eventseite aus Epoche 12, eigener Zeitdecoder.

Vier Epochen Zeit-Nachtraining mit Zeitklassen, anschließend derselbe Online-
Vergleich (200 Fälle, Seed 0, 300 CRN-Suffixe/Aktion). Vollständiger v5-RCT-
Datensatz und ursprüngliche Fallaufteilung. Diskbasierte Tensoren vermeiden eine
zweite vollständige RAM-Kopie neben dem weiterlaufenden ursprünglichen Training.
"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005'
REFERENCE = BASE / 'online_ep12_slearner_crn300_20261205'
OUT = ROOT / 'prescriptive/scripts/results_100k/laurens_1_getrennte_decoder_20261205'
TAG = 'laurens_1_ep12_zeitklassen_timeonly4'
TRAINING = ROOT / ('prescriptive/models/psp_training_' + TAG)
FINAL = ROOT / ('prescriptive/models/psp_model_durchlaufzeit_' + TAG + '.pkl')
DATA = ROOT / 'prescriptive/data/rct_bpic17_sim_v5_kontext_60k'
EPOCHS = 4


def now():
    return datetime.now(ZoneInfo('Europe/Vienna')).isoformat(timespec='seconds')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''):
            h.update(b)
    return h.hexdigest()


def write(path, value):
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str))
    os.replace(temp, path)


def environment():
    return {**os.environ, 'CUDA_VISIBLE_DEVICES':'', 'PSP_CATALOG':str(OUT/'catalog.yaml'),
        'MPLCONFIGDIR':str(OUT/'matplotlib'), 'PYTHONUNBUFFERED':'1', 'TF_CPP_MIN_LOG_LEVEL':'3',
        **{k:'1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS',
                            'TF_NUM_INTRAOP_THREADS','TF_NUM_INTEROP_THREADS')}}


def setup():
    os.environ.update(environment())
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()


def prepare():
    if OUT.exists() or TRAINING.exists() or FINAL.exists():
        raise FileExistsError('Ausgabe oder Modell existiert bereits; kein Überschreiben')
    OUT.mkdir()
    (OUT/'matplotlib').mkdir()
    old = json.loads((REFERENCE/'manifest.json').read_text())
    assert json.loads((REFERENCE/'status.json').read_text())['status'] == 'completed'
    assert old['epoch'] == 12
    for name in ('catalog.yaml', 'effekte_v5.yaml'):
        assert sha(REFERENCE/name) == old['config_sha256'][name]
        shutil.copyfile(REFERENCE/name, OUT/name)
    setup()
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    torch.set_num_threads(1)
    checkpoint = Path(old['checkpoint'])
    for name, digest in old['checkpoint_snapshot']['sha256'].items():
        assert sha(checkpoint/name) == digest
    model = PSPModel.load_checkpoint(str(checkpoint))
    assert getattr(model.net, 'time_decoder', None) is None
    assert model.time_on_event() and model.counters()
    model.save(str(OUT/'init_laurens1_ep12.pkl'))
    manifest = {'name':'Laurens-1 – getrennte Decoder', 'parent_name':'Laurens-1', 'created':now(),
        'parent_run':str(REFERENCE), 'parent_checkpoint':str(checkpoint), 'parent_epoch':12,
        'parent_checkpoint_sha256':old['checkpoint_snapshot']['sha256'],
        'training_data':str(DATA/'log_raw.pkl'), 'dataset_cases':60000,
        'split_cases':{'train':39001, 'validation':8999, 'test':12000},
        'training_epochs':EPOCHS, 'learning_rate':1e-4, 'teacher_forcing':1.0, 'beta_nll':1.0,
        'encoder':'eingefroren aus Laurens-1 Epoche 12',
        'event_decoder':'eingefroren aus Laurens-1 Epoche 12',
        'time_decoder':'Kopie des ursprünglichen Decoders, separat trainiert, eigener Zeitklassenkopf',
        'point_weight':3, 'all_prefixes':True, 'threads':8, 'device':'cpu',
        'gap_classes':'0 | 1 min | 1 h | 1 d; darüber Zeitmasse, oberes Quantil 0.999; nur Trainingsfälle',
        'online':{'cases':200,'warmup':700,'cooldown':1300,'seed':0,'draws_per_action':300,'workers':3,
            'keyed_noise':True,'objective':'negative_cycle_days','employee_interventions':False},
        'training_folder':str(TRAINING),'final_model':str(FINAL),
        'init_sha256':sha(OUT/'init_laurens1_ep12.pkl'),
        'interpretation':'Gewichte der Eventseite bleiben erhalten; neue Zeiten können bei freien Suffixen über die Rückführung auch spätere Events beeinflussen.',
        'validation_note':'Standard-Validierungsverlust des vorhandenen Trainers nutzt für den Abstand den alten stetigen Kopf. Zusätzlich separate TF-Zeitklassen-Diagnose; für Online wird die letzte Epoche verwendet.'}
    write(OUT/'manifest.json',manifest)
    write(OUT/'status.json',{'status':'prepared','updated':now()})
    # Dauerhafte Zuordnung des vom Nutzer vergebenen Namens, ohne Versuchsdaten umzubenennen.
    registry = ROOT/'prescriptive/scripts/results_100k/laurens_1.json'
    write(registry, {'name':'Laurens-1','assigned':now(),'run':str(REFERENCE),'checkpoint':str(checkpoint),
        'epoch':12,'dataset':'v5 RCT60k','derived_runs':[str(OUT)]})
    page = REFERENCE/'auswertung.html'
    content = page.read_text()
    if 'id="laurens-name"' not in content:
        page.write_text(content.replace('</html>','<p id="laurens-name"><b>Name dieses Laufs: Laurens-1.</b></p></html>'))
    print(json.dumps(manifest,ensure_ascii=False,indent=2),flush=True)


def install_disk_loader(PSPModel):
    """Gleiche Proben/Indizes wie _chunked_share; Tensorblöcke direkt auf Platte."""
    import numpy as np
    import pandas as pd
    import torch
    import prescriptive.estimators.zwei_decoder as zd
    from event_log_loader.new_event_log_loader_v2 import EventLogDataset
    original_edges, original_attach = zd.gap_class_edges, zd.attach_gap_class_head
    training_gaps = {}

    def edges(_seconds, **kwargs):
        return original_edges(training_gaps['seconds'], **kwargs)

    def attach(net, boundaries, scaler, class_log_freq=None):
        y = np.clip(training_gaps['seconds'],0,boundaries[-1])
        counts = np.bincount(np.searchsorted(boundaries[1:-1],y,side='left'),minlength=len(boundaries)-1)
        frequencies = np.log((counts+1.)/(counts.sum()+len(counts)))
        return original_attach(net,boundaries,scaler,class_log_freq=frequencies)

    zd.gap_class_edges, zd.attach_gap_class_head = edges, attach

    def load(self, loader, kind, chunks, share, keep, weight=1):
        assert share == 1.0 and keep is None
        folder = OUT/'tensor_cache'/kind
        folder.mkdir(parents=True,exist_ok=False)
        df = loader.get_encoded_dataframe(kind)
        case_col = loader.encoder_decoder.case_name
        ids = df[case_col].drop_duplicates().to_numpy()
        write(folder/'cases.json',[str(v) for v in ids])
        if kind == 'train':
            real = df[df['concept:name']!='EOS'].sort_values([case_col,'time:timestamp'],kind='stable')
            values = pd.to_datetime(real['time:timestamp']).groupby(real[case_col].to_numpy()).diff().dt.total_seconds().to_numpy()
            training_gaps['seconds'] = values[np.isfinite(values)&(values>=0)]
        handles, specs, expected, case_ids = {}, {}, {}, []
        cats = statics = None
        total = 0
        for i, part in enumerate(np.array_split(ids,chunks)):
            bundle, categories, static_categories = loader.encoder_decoder.encode_df(df[df[case_col].isin(set(part.tolist()))])
            ds = EventLogDataset(bundle,categories,static_categories,loader.encoder_decoder)
            del bundle
            hit = self._point_hits(ds,keep).numpy()
            indices = list(range(len(ds))) + np.flatnonzero(hit).tolist()*(max(int(weight),1)-1)
            selected = ds.subset(indices)
            del ds
            if cats is None:
                cats, statics = categories, static_categories
            assert cats == categories and statics == static_categories
            values = {**{f'cat_{j}':v for j,v in enumerate(selected.categorical_tensors)},
                **{f'num_{j}':v for j,v in enumerate(selected.continuous_tensors)},
                'eos':selected.eos_padding,'zero':selected.zero_padding,
                'static_cat':selected.static_categorical_tensor,'static_num':selected.static_continuous_tensor}
            for name, tensor in values.items():
                array = tensor.numpy()
                if name not in handles:
                    handles[name] = (folder/(name+'.bin')).open('wb')
                    specs[name] = {'dtype':str(array.dtype),'tail_shape':list(array.shape[1:])}
                    expected[name] = []
                expected[name].append((total,array[0].copy()))
                array.tofile(handles[name])
            case_ids.extend(selected.case_ids)
            total += len(selected)
            print(f'DISK {kind}: Stück {i+1}/{chunks}, {len(selected):,} Proben, gesamt {total:,}',flush=True)
            write(OUT/'data_progress.json',{'updated':now(),'split':kind,'chunk':i+1,'chunks':chunks,'samples':total})
            del values,selected
        for f in handles.values():
            f.close()
        tensors = {}
        for name, spec in specs.items():
            mapped = np.memmap(folder/(name+'.bin'),dtype=spec['dtype'],mode='c',shape=(total,*spec['tail_shape']))
            for index, value in expected[name]:
                assert np.array_equal(mapped[index],value,equal_nan=True), (kind,name,index)
            tensors[name] = torch.from_numpy(mapped)
        write(folder/'metadata.json',{'samples':total,'cases':len(ids),'weight':weight,'share':share,
            'tensors':specs,'chunk_boundary_rows_verified':True})
        bundle = {'categorical':[tensors[f'cat_{j}'] for j in range(len(cats[0]))],
            'continuous':[tensors[f'num_{j}'] for j in range(len(cats[1]))],
            'eos_padding':tensors['eos'],'zero_padding':tensors['zero'],'case_ids':case_ids,
            'static_categorical':tensors['static_cat'],'static_continuous':tensors['static_num']}
        return EventLogDataset(bundle,cats,statics,loader.encoder_decoder)
    PSPModel._chunked_share = load


def install_progress():
    import numpy as np
    import torch
    import prescriptive.estimators.zwei_decoder as zd
    from trainer.trainer import Trainer
    original_factory = zd.two_decoder_trainer

    def factory(base,*a,**kw):
        parent = original_factory(base,*a,**kw)
        class MonitoredTrainer(parent):
            def train_model(self,*args,**kwargs):
                # Die bestehende Referenz ist bereits ausgewertet; keine zusätzliche
                # vollständige Vorabvalidierung des untrainierten Klassenkopfs.
                self._batches_seen = 0
                self._training_started = time.monotonic()
                self._batch_seconds = []
                return Trainer.train_model(self,*args,**kwargs)

            def train_epoch_gradnorm(self,*args,**kwargs):
                start = time.monotonic()
                result = super().train_epoch_gradnorm(*args,**kwargs)
                self._batch_seconds.append(time.monotonic()-start)
                self._batches_seen += 1
                if self._batches_seen in (1,10,50) or self._batches_seen%100==0:
                    per_epoch = int(np.ceil(len(self.data_train)/self.mini_batches))
                    median = float(np.median(self._batch_seconds[-100:]))
                    progress = {'updated':now(),'batches_seen':self._batches_seen,'batches_per_epoch':per_epoch,
                        'epoch':(self._batches_seen-1)//per_epoch+1,'epochs':EPOCHS,
                        'median_seconds_per_batch_recent':median,
                        'remaining_training_hours_excluding_validation':max(0,EPOCHS*per_epoch-self._batches_seen)*median/3600,
                        'training_elapsed_seconds':time.monotonic()-self._training_started}
                    write(OUT/'training_progress.json',progress)
                    print('PROGRESS',json.dumps(progress),flush=True)
                return result

            def validation_epoch(self,*args,**kwargs):
                start = time.monotonic()
                result = super().validation_epoch(*args,**kwargs)
                epoch = int(np.ceil(self._batches_seen/max(1,np.ceil(len(self.data_train)/self.mini_batches))))
                # Der alte Abstand-MSE ist kein Klassenkopf-Gütemaß. Zusätzlich
                # denselben kleinen Validierungssatz unter echten Folgeevents prüfen.
                indices = np.random.default_rng(42).choice(len(self.data_val),min(512,len(self.data_val)),replace=False)
                probe = self.data_val.subset(indices)
                diagnostics = []
                was_training = self.model.training
                with torch.random.fork_rng(devices=[]), torch.no_grad():
                    torch.manual_seed(1934)
                    self.model.train()
                    for batch in torch.utils.data.DataLoader(probe,batch_size=128,shuffle=False):
                        _, cats, nums, eos, zero, sc, sn, _ = batch
                        cut = self.suffix_data_split_value
                        prefixes = [[v[:,:-cut].to(self.device) for v in cats],[v[:,:-cut].to(self.device) for v in nums]]
                        suffixes = [[v[:,-cut:].to(self.device) for v in cats],[v[:,-cut:].to(self.device) for v in nums]]
                        self.model(prefixes=prefixes,suffixes=suffixes,static_inputs=self._prepare_static_inputs(sc,sn),
                            prefix_mask=zero[:,:-cut].to(self.device),teacher_forcing_ratio=1.0)
                        position = self.model.output_feature_indeces[1]['event_elapsed_time']
                        loss, stats = zd.gap_class_loss(self.model._gap_class_outputs,suffixes[1][position],
                            (eos[:,-cut:]*zero[:,-cut:]).to(self.device),self.model.time_decoder.gap_class_head.edges_scaled,self.loss_obj)
                        diagnostics.append({**stats,'loss':float(loss)})
                self.model.train(was_training)
                write(OUT/f'timeclass_validation_ep{epoch:03d}.json',{'epoch':epoch,'updated':now(),
                    'validation_prefixes':len(probe),'teacher_forcing':1.0,'seed':1934,
                    'mean_batch_metrics':{k:float(np.mean([d[k] for d in diagnostics])) for k in diagnostics[0]}})
                print(f'VALIDATION epoch={epoch} seconds={time.monotonic()-start:.3f}',flush=True)
                return result
        return MonitoredTrainer
    zd.two_decoder_trainer = factory


def train():
    setup()
    import prescriptive.estimators.psp_model as psp
    psp.TRAIN['threads'] = 8
    install_disk_loader(psp.PSPModel)
    install_progress()
    from prescriptive.scripts import train_psp_real
    sys.argv = ['train_psp_real.py','--tag',TAG,'--cases','0','--epochs',str(EPOCHS),
        '--learning-rate','1e-4','--constant-lr','--point-weight','3','--catalog-points',
        '--suffix-size','60','--statics-without-future','--time-from','gaps','--counters','--time-on-event',
        '--teacher-forcing','1.0','--option-in-encoder-after-training','--seed','42',
        '--log-pickle',str(DATA/'log_raw.pkl'),'--load-chunks','32','--load-share','1.0',
        '--init-from',str(OUT/'init_laurens1_ep12.pkl'),'--vocab-from',str(OUT/'init_laurens1_ep12.pkl'),
        '--two-decoders','time_only','--gap-class-head','--beta-nll','1.0']
    train_psp_real.main()
    import torch
    torch.set_num_threads(1)
    old = psp.PSPModel.load(str(OUT/'init_laurens1_ep12.pkl'))
    new = psp.PSPModel.load(str(FINAL))
    before, after = old.net.state_dict(), new.net.state_dict()
    checked = []
    for name, tensor in before.items():
        assert torch.equal(tensor,after[name]), name
        checked.append(name)
    assert new.net.time_decoder.gap_class_head is not None
    assert all(torch.isfinite(v).all() for v in after.values() if v.is_floating_point())
    write(OUT/'frozen_event_verification.json',{'verified':now(),'unchanged_original_tensors':len(checked),
        'encoder_and_event_decoder_identical':True,'time_classes':new.net.time_decoder.gap_class_head.n_classes,
        'summary':new.summary,'final_model_sha256':sha(FINAL)})


def smoke():
    """Exakte Tensorvergleichsprüfung und einige echte Updates für Laufzeitmessung."""
    setup()
    import contextlib
    import tempfile
    import numpy as np
    import pandas as pd
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    import prescriptive.estimators.zwei_decoder as zd
    from event_log_loader.new_event_log_loader_v2 import EventLogLoader
    from trainer.trainer import Trainer
    from loss.losses import Loss
    from prescriptive.scripts import run_laurens1_separate as this_module
    torch.set_num_threads(8)
    with (OUT/'smoke.log').open('w') as log, contextlib.redirect_stdout(log):
        model = PSPModel.load(str(OUT/'init_laurens1_ep12.pkl'))
        raw = pd.read_pickle(REFERENCE/'slearner/events.pkl')
        raw = raw[raw['case:concept:name'].isin(sorted(raw['case:concept:name'].unique())[:30])]
        np.random.seed(42)
        loader = EventLogLoader(event_log_location=model.view(raw),event_log_properties=model.properties())
        original_loader = PSPModel._chunked_share
        expected = original_loader(model,loader,'train',3,1.0,None,3)
        # install_disk_loader nutzt globale OUT dieses geladenen Moduls.
        with tempfile.TemporaryDirectory(prefix='laurens1_tensor_test-',dir=OUT) as td:
            previous = this_module.OUT
            this_module.OUT = Path(td)
            this_module.install_disk_loader(PSPModel)
            actual = model._chunked_share(loader,'train',3,1.0,None,3)
            for name in ('categorical_tensors','continuous_tensors'):
                assert all(torch.equal(a,b) for a,b in zip(getattr(expected,name),getattr(actual,name))),name
            for name in ('eos_padding','zero_padding','static_categorical_tensor','static_continuous_tensor'):
                assert torch.equal(getattr(expected,name),getattr(actual,name)),name
            assert expected.case_ids == actual.case_ids
            verified_rows = len(actual)
            this_module.OUT = previous
        before = {k:v.clone() for k,v in model.net.state_dict().items()}
        zd.attach_time_decoder(model.net)
        edges = zd.gap_class_edges(np.array([1.,60.,3600.,86400.,864000.,2592000.]))
        zd.attach_gap_class_head(model.net,edges,model.encoder_decoder.continuous_encoders['event_elapsed_time'])
        groups, params = zd.two_decoder_groups(model.net,1e-4,'time_only')
        cls = zd.two_decoder_trainer(Trainer,*params,gap_classes={'feature':'event_elapsed_time'})
        optimizer = torch.optim.AdamW(groups,lr=1e-4,weight_decay=0)
        trainer = cls(device=torch.device('cpu'),model=model.net,data_train=model.reference,data_val=model.reference,
            loss_obj=Loss(beta_nll=1.0),log_normal_loss_num_feature=[],
            optimize_values={'regularization_term':1e-4,'optimizer':optimizer,'scheduler':None,'epochs':1,
                'mini_batches':256,'shuffle':True,'min_teacher_forcing_value':1.0,'max_teacher_forcing_value':1.0},
            suffix_data_split_value=60,writer=None,gradnorm_values={'use_gradnorm':True,'number_tasks':3,
                'gn_alpha':1.5,'gn_learning_rate':1e-4},save_model_n_th_epoch=1,saving_path=str(OUT/'unused_smoke.pt'))
        trainer.teacher_forcing_ratio = 1.0
        data = model.reference.subset(np.tile(np.arange(len(model.reference)),4))
        batch = next(iter(torch.utils.data.DataLoader(data,batch_size=256)))
        _,cats,nums,eos,zero,sc,sn,_ = batch
        prefixes = [[v[:,:-60] for v in cats],[v[:,:-60] for v in nums]]
        suffixes = [[v[:,-60:] for v in cats],[v[:,-60:] for v in nums]]
        static = trainer._prepare_static_inputs(sc,sn)
        timings = []
        for i in range(6):
            start = time.monotonic()
            losses, value = trainer.train_epoch_gradnorm(prefixes,suffixes,eos_paddings=eos[:,-60:],
                prefix_mask=zero[:,:-60],static_inputs=static)
            assert np.isfinite(float(value))
            timings.append(time.monotonic()-start)
        after = model.net.state_dict()
        assert all(torch.equal(v,after[k]) for k,v in before.items())
        assert any(p.grad is not None and torch.isfinite(p.grad).all() and p.grad.abs().sum()>0
            for p in model.net.time_decoder.gap_class_head.parameters())
        result = {'verified':now(),'disk_tensor_rows_equal':verified_rows,'original_encoder_event_tensors_equal':len(before),
            'time_class_head_has_finite_nonzero_gradients':True,'batch_size':256,'decoder_steps':60,'threads':8,
            'seconds_per_batch':timings,'median_after_warmup_seconds':float(np.median(timings[1:])),
            'limitation':'Wiederholte 64 Referenzpräfixe; echte Datenvorbereitung, Validierung und Speicherzugriffe kommen hinzu.'}
        write(OUT/'smoke_result.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)


def pipeline():
    setup()
    if json.loads((OUT/'status.json').read_text())['status'] != 'prepared':
        raise RuntimeError('Pipeline wurde bereits gestartet')
    status = {'status':'training','started':now(),'updated':now(),'pid':os.getpid()}
    write(OUT/'status.json',status)
    archive = None
    try:
        with (OUT/'training.log').open('w') as log:
            child = subprocess.Popen([sys.executable,'-u',str(Path(__file__).resolve()),'--stage','train'],
                cwd=ROOT/'process-simulation-engine',env=environment(),stdout=log,stderr=subprocess.STDOUT)
            status['trainer_pid'] = child.pid
            write(OUT/'status.json',status)
            while child.poll() is None:
                if archive is None and (TRAINING/'resume.pt').exists() and (TRAINING/'last.pt').exists():
                    archive = subprocess.Popen([sys.executable,'-u',str(ROOT/'prescriptive/scripts/archive_training_checkpoints.py'),
                        '--source',str(TRAINING),'--archive',str(OUT/'checkpoints'),'--first-epoch','1',
                        '--last-epoch',str(EPOCHS),'--poll','3','--trainer-pid',str(child.pid)],
                        cwd=ROOT,env=environment(),stdout=(OUT/'archive.log').open('w'),stderr=subprocess.STDOUT)
                time.sleep(3)
            if child.returncode:
                raise RuntimeError(f'Training fehlgeschlagen: {child.returncode}; siehe training.log')
        if archive is not None:
            archive.wait(timeout=45)
            if archive.returncode:
                raise RuntimeError('Checkpointarchiv fehlgeschlagen; siehe archive.log')
        else:
            raise RuntimeError('Keine Epochen archiviert')
        checkpoint = OUT/'checkpoints'/f'ep{EPOCHS:03d}'
        assert (checkpoint/'snapshot.json').exists()
        status.update(status='online',updated=now(),training_completed=now())
        write(OUT/'status.json',status)
        command = [sys.executable,'-u',str(ROOT/'prescriptive/scripts/run_v5_slearner_online.py'),
            '--checkpoint',str(checkpoint),'--out',str(OUT/'online'),
            '--label','Laurens-1 – getrennte Decoder (Zeit-Nachtraining, Epoche 4)',
            '--cases','200','--warmup','700','--cooldown','1300','--draws','300','--seed','0','--workers','3']
        with (OUT/'online.log').open('w') as log:
            subprocess.run(command,cwd=ROOT,env=environment(),stdout=log,stderr=subprocess.STDOUT,check=True)
        old = json.loads((REFERENCE/'summary.json').read_text())
        new = json.loads((OUT/'online/summary.json').read_text())
        write(OUT/'vergleich_laurens1.json',{'parent':'Laurens-1','candidate':'Laurens-1 – getrennte Decoder',
            'completed':now(),'parent_summary':old,'candidate_summary':new,
            'note':'Gleicher Online-Versuchsaufbau und Seed; neue Zeitarchitektur einschließlich Zeitklassen, beta-NLL und TF1-Nachtraining. Kein isolierter Test allein der Decodertrennung.'})
        status.update(status='completed',updated=now(),completed=now(),report=str(OUT/'online/auswertung.html'))
        write(OUT/'status.json',status)
    except BaseException as error:
        status.update(status='failed',updated=now(),error=str(error))
        write(OUT/'status.json',status)
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',choices=('prepare','pipeline','train','smoke'),required=True)
    stage = p.parse_args().stage
    {'prepare':prepare,'pipeline':pipeline,'train':train,'smoke':smoke}[stage]()
