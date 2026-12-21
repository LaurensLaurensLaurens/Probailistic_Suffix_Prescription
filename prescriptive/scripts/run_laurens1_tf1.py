"""Laurens-1TF1: v5-RCT60k, vollständiger Resume, konstantes Teacher Forcing.

Der ursprüngliche Stand von Epoche 10 wurde nicht archiviert. Deshalb werden
zunächst 7–10 aus dem gesicherten CPU-Stand 6 auf der GPU rekonstruiert, danach
11–30 mit TF 1 trainiert. Keine Behauptung identischer ursprünglicher Gewichte:
CUDA-Zufallszahlen und die Reihenfolge der Cacheblöcke unterscheiden sich.
"""
import argparse
import contextlib
from datetime import datetime
import gc
import hashlib
import io
import json
import math
import os
from pathlib import Path
import pickle
import shutil
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203'
SOURCE = BASE / 'tf10_step005/diagnose_ep6_20261204/checkpoint'
CACHE_RUN = ROOT / 'prescriptive/scripts/results_100k/laurens_1_getrennte_decoder_20261205'
CACHE = CACHE_RUN / 'tensor_cache'
OUT = ROOT / 'prescriptive/scripts/results_100k/laurens_1tf1_20261206'
TAG = 'laurens_1tf1_20261206'
TRAINING = ROOT / ('prescriptive/models/psp_training_' + TAG)
FINAL = ROOT / ('prescriptive/models/psp_model_durchlaufzeit_' + TAG + '.pkl')
REGISTRY = ROOT / 'prescriptive/scripts/results_100k/laurens_1tf1.json'
SOURCE_EPOCH, BRANCH_EPOCH, TARGET_EPOCH = 6, 10, 30
SOURCE_RESUME_SHA = 'a21c9a8d0f9114c4f0feb551c75d417ce6c90da2fb037e5a6203961ea8985738'


def now():
    return datetime.now(ZoneInfo('Europe/Vienna')).isoformat(timespec='seconds')


def write(path, value):
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str))
    os.replace(tmp, path)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def setup():
    os.environ.setdefault('MPLBACKEND', 'Agg')
    os.environ['MPLCONFIGDIR'] = str(OUT / 'matplotlib')
    sys.path.insert(0, str(ROOT))
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    sys.path.insert(0, str(ROOT / 'probabilistic_suffix_prediction_U-ED-LSTM/src'))


def prepare():
    setup()
    import numpy as np
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    assert not any(p.exists() for p in (OUT, TRAINING, FINAL, REGISTRY)), 'Lauf existiert bereits'
    assert sha(SOURCE / 'resume.pt') == SOURCE_RESUME_SHA
    state = torch.load(SOURCE / 'resume.pt', map_location='cpu', weights_only=False)
    assert state['epoch'] == SOURCE_EPOCH and state['teacher_forcing'] == 1.0
    assert state['tf_step'] == 0.05 and state['tf_hold_epochs'] == 10
    with contextlib.redirect_stdout(io.StringIO()):
        model = PSPModel.load_checkpoint(str(SOURCE))
        cache_model = PSPModel.load(str(CACHE_RUN / 'init_laurens1_ep12.pkl'))
    for candidate in (model, cache_model):
        candidate.encoder_decoder.event_log = None
    encoding = hashlib.sha256(pickle.dumps(model.encoder_decoder)).hexdigest()
    assert encoding == hashlib.sha256(pickle.dumps(cache_model.encoder_decoder)).hexdigest()
    assert model.reference.all_categories == cache_model.reference.all_categories
    assert model.reference.all_static_categories == cache_model.reference.all_static_categories
    assert getattr(model.net, 'time_decoder', None) is None
    assert not model.params.get('two_decoders') and not model.params.get('gap_class_head')
    assert all(torch.equal(value, state['model'][key]) for key, value in model.net.state_dict().items())
    del cache_model
    split_cases, cache_specs = {}, {}
    for kind, count, weight in (('train', 39001, 3), ('val', 8999, 1)):
        spec = json.loads((CACHE / kind / 'metadata.json').read_text())
        cases = json.loads((CACHE / kind / 'cases.json').read_text())
        assert spec['cases'] == len(set(cases)) == count
        assert spec['weight'] == weight and spec['share'] == 1.0
        assert spec['chunk_boundary_rows_verified']
        split_cases[kind] = set(cases)
        cache_specs[kind] = spec
        for name, item in spec['tensors'].items():
            shape = (spec['samples'], *item['tail_shape'])
            path = CACHE / kind / (name + '.bin')
            assert path.stat().st_size == math.prod(shape) * np.dtype(item['dtype']).itemsize
            if kind == 'train':
                mapped = np.memmap(path, dtype=item['dtype'], mode='r', shape=shape)
                if name.startswith('cat_'):
                    expected = model.reference.categorical_tensors[int(name[4:])]
                elif name.startswith('num_'):
                    expected = model.reference.continuous_tensors[int(name[4:])]
                else:
                    expected = getattr(model.reference, {'eos':'eos_padding', 'zero':'zero_padding',
                        'static_cat':'static_categorical_tensor', 'static_num':'static_continuous_tensor'}[name])
                assert np.array_equal(mapped[:len(expected)], expected.numpy(), equal_nan=True), name
                del mapped
    assert not split_cases['train'] & split_cases['val']
    OUT.mkdir()
    TRAINING.mkdir()
    (OUT / 'matplotlib').mkdir()
    (OUT / 'checkpoints').mkdir()
    for name in ('catalog.yaml', 'effekte_v5.yaml'):
        shutil.copyfile(BASE / name, OUT / name)
    # Ausschließlich der TF-Plan wird im neuen Resume geändert; voller Lernzustand bleibt erhalten.
    state['tf_step'] = 0.0
    torch.save(state, OUT / 'initial_resume.pt')
    model.params = {**model.params, 'epochs':TARGET_EPOCH-SOURCE_EPOCH,
        'teacher_forcing':1.0, 'tf_step':0.0, 'tf_hold_epochs':10,
        'device':'cuda', 'threads':2, 'checkpoints':str(TRAINING),
        'resume_from':str(OUT / 'initial_resume.pt'), 'option_as':'encoder'}
    net, model.net = model.net, None
    model.save(str(TRAINING / 'model.pkl'))
    model.net = net
    manifest = {'name':'Laurens-1TF1', 'created':now(), 'status':'prepared',
        'requested_branch_epoch':BRANCH_EPOCH, 'original_epoch10_checkpoint_available':False,
        'source_epoch':SOURCE_EPOCH, 'source_checkpoint':str(SOURCE),
        'source_resume_sha256':SOURCE_RESUME_SHA, 'initial_resume_sha256':sha(OUT / 'initial_resume.pt'),
        'reconstruction_epochs':[7,8,9,10], 'continuation_epochs':list(range(11,TARGET_EPOCH+1)),
        'target_epoch':TARGET_EPOCH, 'teacher_forcing':1.0, 'tf_step':0.0,
        'learning_rate':model.params['learning_rate'], 'batch_size':model.params['batch_size'],
        'regularization_term':model.params['regularization_term'], 'beta_nll':model.params.get('beta_nll',0.0),
        'optimizer':'AdamW, vollständiger Zustand aus Epoche 6',
        'scheduler':'ReduceLROnPlateau, bisherige konstante Lernrate',
        'gradnorm':'volle Gewichte, Optimierer und l0 aus Epoche 6',
        'architecture':'Laurens-1, gemeinsamer Event-/Zeitdecoder, unverändert',
        'data':str(ROOT / 'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/log_raw.pkl'),
        'dataset_cases':60000, 'split_cases':{'train':39001,'validation':8999,'test':12000},
        'cache':str(CACHE), 'cache_samples':{k:v['samples'] for k,v in cache_specs.items()},
        'cache_metadata_sha256':{k:sha(CACHE/k/'metadata.json') for k in cache_specs},
        'cache_split_sha256':{k:sha(CACHE/k/'cases.json') for k in cache_specs},
        'encoder_sha256_without_event_log':encoding, 'cache_reference_rows_verified':len(model.reference),
        'point_weight':3, 'all_prefixes':True, 'suffix_size':60,
        'device':'cuda', 'cuda_seed_for_cpu_checkpoint':42, 'threads':2,
        'training_folder':str(TRAINING), 'final_model':str(FINAL),
        'checkpoint_epochs':'jede abgeschlossene Epoche 7–30, inklusive rekonstruiertem Stand 10',
        'provenance_note':'7–10 werden aus Epoche 6 auf GPU rekonstruiert. Keine bitweise Wiederherstellung '
            'des ursprünglichen CPU-Standes 10: CUDA-RNG und Cacheblock-Reihenfolge unterscheiden sich. '
            'Identische Fälle, Kodierung, Probengewichte, Architektur und Hyperparameter; ab 11 TF konstant 1. '
            'Keine Änderung des ursprünglichen Trainings oder der Modellimplementierung.',
        'code_sha256':sha(__file__)}
    write(OUT / 'manifest.json', manifest)
    write(OUT / 'status.json', {'status':'prepared', 'updated':now()})
    write(REGISTRY, {'name':'Laurens-1TF1','run':str(OUT),'manifest':str(OUT/'manifest.json'),
        'training_folder':str(TRAINING),'status':str(OUT/'status.json')})
    print(json.dumps(manifest, ensure_ascii=False, indent=2), flush=True)


def load_dataset(kind):
    """Dieselben vorbereiteten Tensorzeilen; IDs werden für den Verlust nicht gebraucht."""
    import numpy as np
    import torch
    spec = json.loads((CACHE / kind / 'metadata.json').read_text())

    class CachedDataset(torch.utils.data.Dataset):
        def __init__(self):
            self.values = {}
            for name, item in spec['tensors'].items():
                mapped = np.memmap(CACHE/kind/(name+'.bin'), dtype=item['dtype'], mode='c',
                    shape=(spec['samples'], *item['tail_shape']))
                self.values[name] = torch.from_numpy(mapped)

        def __len__(self):
            return spec['samples']

        def __getitem__(self, index):
            values = self.values
            # Erste Spalte ist hier der Cache-Zeilenindex, kein vermeintlicher Fallname.
            return (index, tuple(values[f'cat_{j}'][index] for j in range(3)),
                tuple(values[f'num_{j}'][index] for j in range(4)), values['eos'][index],
                values['zero'][index], values['static_cat'][index], values['static_num'][index], 0)

        def __repr__(self):
            return f'v5-RCT60k {kind}: {len(self):,} diskbasierte Tensorzeilen'

    return CachedDataset()


def build_trainer(monitored):
    setup()
    import torch
    from loss.losses import Loss
    from trainer.trainer import Trainer
    from prescriptive.estimators.psp_model import PSPModel, _SilentWriter, _resume_trainer
    assert torch.cuda.is_available(), 'CUDA erforderlich; kein stiller CPU-Rückfall'
    torch.set_num_threads(2)
    torch.cuda.manual_seed_all(42)
    model = PSPModel.load(str(TRAINING / 'model.pkl'))
    with contextlib.redirect_stdout(io.StringIO()):
        model.net = PSPModel._load_net(str(SOURCE / 'last.pt'))
    net = model.net.to('cuda')
    optimizer = torch.optim.AdamW(net.parameters(), lr=model.params['learning_rate'], weight_decay=0)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=.1,
        min_lr=1e-8, patience=10**9)

    class MonitoredTrainer(Trainer):
        def train_epoch_gradnorm(self, *args, **kwargs):
            assert self.teacher_forcing_ratio == 1.0
            start = time.monotonic()
            result = super().train_epoch_gradnorm(*args, **kwargs)
            assert torch.isfinite(result[1]).all(), 'Nicht endlicher Trainingsverlust'
            self.batches_seen += 1
            self.batch_seconds.append(time.monotonic() - start)
            if self.batches_seen in (1,10,50) or self.batches_seen % 100 == 0:
                per_epoch = math.ceil(len(self.data_train) / self.mini_batches)
                epoch = SOURCE_EPOCH + (self.batches_seen-1)//per_epoch + 1
                recent = sorted(self.batch_seconds[-100:])[len(self.batch_seconds[-100:])//2]
                progress = {'updated':now(), 'phase':'reconstruction' if epoch<=10 else 'continuation',
                    'epoch':epoch, 'target_epoch':TARGET_EPOCH, 'teacher_forcing':self.teacher_forcing_ratio,
                    'batches_seen':self.batches_seen, 'batches_per_epoch':per_epoch,
                    'batch_in_epoch':(self.batches_seen-1)%per_epoch+1,
                    'recent_seconds_per_batch':recent,
                    'remaining_training_hours_excluding_validation':
                        (self.epochs*per_epoch-self.batches_seen)*recent/3600,
                    'device':str(next(self.model.parameters()).device),
                    'gpu_allocated_mib':torch.cuda.memory_allocated()/2**20,
                    'gpu_peak_allocated_mib':torch.cuda.max_memory_allocated()/2**20,
                    'loss':float(result[1].detach())}
                write(OUT/'training_progress.json', progress)
                print('PROGRESS', json.dumps(progress), flush=True)
            return result

        def validation_epoch(self, *args, **kwargs):
            per_epoch = math.ceil(len(self.data_train)/self.mini_batches)
            epoch = SOURCE_EPOCH + self.batches_seen//per_epoch
            print(f'VALIDATION_START global_epoch={epoch} teacher_forcing=1.0', flush=True)
            result = super().validation_epoch(*args, **kwargs)
            write(OUT/f'validation_ep{epoch:03d}.json', {'updated':now(), 'epoch':epoch,
                'standard_loss':float(result[-2]), 'attenuated_loss':float(result[-1])})
            return result

    cls = MonitoredTrainer if monitored else Trainer
    trainer = cls(device=torch.device('cuda'), model=net, data_train=load_dataset('train'),
        data_val=load_dataset('val'), loss_obj=Loss(beta_nll=model.params.get('beta_nll',0.0)),
        log_normal_loss_num_feature=[], optimize_values={'regularization_term':model.params['regularization_term'],
            'optimizer':optimizer,'scheduler':scheduler,'epochs':TARGET_EPOCH-SOURCE_EPOCH,
            'mini_batches':model.params['batch_size'],'shuffle':True,
            'min_teacher_forcing_value':1.0,'max_teacher_forcing_value':1.0},
        suffix_data_split_value=60, writer=_SilentWriter(),
        gradnorm_values={'use_gradnorm':True,'number_tasks':3,'gn_alpha':1.5,'gn_learning_rate':1e-4},
        save_model_n_th_epoch=1, saving_path=str(TRAINING/'last.pt'))
    trainer.tf_step, trainer.tf_hold_epochs = 0.0, 10
    trainer.resume_save_path = str(TRAINING/'resume.pt')
    _resume_trainer(trainer, net, str(OUT/'initial_resume.pt'))
    trainer.teacher_forcing_ratio = 1.0
    trainer.batches_seen, trainer.batch_seconds = 0, []
    # Adam/GradNorm laden ihre Parameterzustände auf das Gerät der Parameter.
    for opt in (trainer.optimizer, trainer.gn_optimizer):
        for parameter, values in opt.state.items():
            for name, value in values.items():
                if torch.is_tensor(value) and name != 'step':
                    assert value.device == parameter.device, (name, value.device, parameter.device)
    assert trainer.epoch_offset == SOURCE_EPOCH
    print(f'READY name=Laurens-1TF1 source_epoch=6 next_epoch=7 TF=1.0 device={next(net.parameters()).device}',flush=True)
    return model, trainer


def smoke():
    import numpy as np
    import torch
    model, trainer = build_trainer(False)
    trainer.model.train()
    indices = np.random.default_rng(42).integers(len(trainer.data_train), size=trainer.mini_batches)
    batch = torch.utils.data.default_collate([trainer.data_train[int(i)] for i in indices])
    _, cats, nums, eos, zero, sc, sn, _ = batch
    prefixes = [[v[:,:-60].to('cuda') for v in cats],[v[:,:-60].to('cuda') for v in nums]]
    suffixes = [[v[:,-60:].to('cuda') for v in cats],[v[:,-60:].to('cuda') for v in nums]]
    static = trainer._prepare_static_inputs(sc,sn)
    seconds, losses = [], []
    for _ in range(4):
        torch.cuda.synchronize()
        start = time.monotonic()
        _, loss = trainer.train_epoch_gradnorm(prefixes, suffixes, eos_paddings=eos[:,-60:].to('cuda'),
            prefix_mask=zero[:,:-60].to('cuda'), static_inputs=static)
        torch.cuda.synchronize()
        assert torch.isfinite(loss).all()
        assert all(torch.isfinite(p).all() for p in model.net.parameters())
        seconds.append(time.monotonic()-start)
        losses.append(float(loss))
    result = {'verified':now(),'device':torch.cuda.get_device_name(0), 'batch_size':trainer.mini_batches,
        'teacher_forcing':trainer.teacher_forcing_ratio,'seconds_per_batch':seconds,'losses':losses,
        'median_after_warmup_seconds':float(np.median(seconds[1:])),
        'gpu_peak_allocated_mib':torch.cuda.max_memory_allocated()/2**20,
        'note':'Vier Probeupdates; werden verworfen. Echtes Training lädt anschließend erneut den vollständigen Stand 6.'}
    write(OUT/'smoke_result.json', result)
    print(json.dumps(result), flush=True)


def train():
    model, trainer = build_trainer(True)
    _, validation_losses, _ = trainer.train_model(use_statics=True, use_zero_padd_masking=True,
        use_eos_padd_masking=True)
    model.net = trainer.model.cpu()
    model.net.eval()
    model.summary = {'Laurens-1TF1':{'source_epoch':6,'reconstructed_epoch':10,'last_epoch':30,
        'teacher_forcing':1.0,'validation_losses':[float(v) for v in validation_losses]}}
    model.save(str(FINAL))


def archive():
    import torch
    path = TRAINING/'resume.pt'
    if not path.exists():
        return None
    state = torch.load(path, map_location='cpu', weights_only=False)
    epoch = int(state['epoch'])
    folder = OUT/'checkpoints'/f'ep{epoch:03d}'
    if folder.exists():
        return epoch
    assert state['teacher_forcing'] == 1.0 and state['tf_step'] == 0.0
    temporary = folder.with_name(folder.name+'.tmp')
    temporary.mkdir()
    # last.pt wird aus demselben atomar gespeicherten Resume gebildet: keine Dateirennen.
    template = torch.load(SOURCE/'last.pt', map_location='cpu', weights_only=False)
    template['model_state_dict'] = state['model']
    torch.save(template, temporary/'last.pt')
    torch.save(state, temporary/'resume.pt')
    (temporary/'model.pkl').symlink_to(TRAINING/'model.pkl')
    write(temporary/'snapshot.json', {'epoch':epoch,'teacher_forcing':1.0,'archived':now(),
        'phase':'reconstruction' if epoch<=10 else 'continuation',
        'sha256':{name:sha(temporary/name) for name in ('last.pt','resume.pt','model.pkl')}})
    os.replace(temporary,folder)
    return epoch


def pipeline():
    setup()
    assert json.loads((OUT/'status.json').read_text())['status'] == 'prepared', 'Lauf wurde bereits gestartet'
    status = {'status':'gpu_preflight','started':now(),'updated':now(),'pid':os.getpid(),
        'requested_branch_epoch':10,'source_epoch':6,'target_epoch':30,'teacher_forcing':1.0}
    write(OUT/'status.json',status)
    try:
        with (OUT/'smoke.log').open('w') as log:
            subprocess.run([sys.executable,'-u',__file__,'--stage','smoke'],cwd=ROOT,
                stdout=log,stderr=subprocess.STDOUT,check=True)
        with (OUT/'training.log').open('w') as log:
            child = subprocess.Popen([sys.executable,'-u',__file__,'--stage','train'],cwd=ROOT,
                stdout=log,stderr=subprocess.STDOUT)
            status.update(status='reconstructing_7_to_10',trainer_pid=child.pid,updated=now())
            write(OUT/'status.json',status)
            previous = None
            while child.poll() is None:
                path = TRAINING/'resume.pt'
                stamp = path.stat().st_mtime_ns if path.exists() else None
                if stamp is not None and stamp != previous:
                    epoch = archive()
                    previous = stamp
                    status.update(last_completed_epoch=epoch,updated=now(),
                        status='training_tf1' if epoch>=10 else 'reconstructing_7_to_10')
                    write(OUT/'status.json',status)
                time.sleep(5)
            epoch = archive()
            if child.returncode:
                raise RuntimeError(f'Training exit={child.returncode}; siehe training.log')
            assert epoch == TARGET_EPOCH and FINAL.exists()
        status.update(status='completed',last_completed_epoch=epoch,finished=now(),updated=now())
        write(OUT/'status.json',status)
    except Exception as exc:
        status.update(status='failed',error=repr(exc),updated=now())
        write(OUT/'status.json',status)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=('prepare','smoke','train','pipeline'),required=True)
    arguments = parser.parse_args()
    globals()[arguments.stage]()
