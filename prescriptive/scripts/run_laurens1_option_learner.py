"""Train eleven v5 option networks from Laurens-1TF1 ep15, then run CV/ERM.

Recipe from bpic17_psp_option_learner.sh (the networks used by OLSVCF):
LR 3e-5, TF 1, only examples of this point/option; stage A 40/20 epochs,
stage B 10/5 epochs with suffix CRPS and no extra calibration. Sequential GPU
workers keep peak memory bounded. The decision policy remains CV/ERM.
"""
import argparse
import contextlib
from datetime import datetime
import hashlib
import io
import json
import math
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'prescriptive/scripts/results_100k/laurens_1tf1_ep15_20261208/checkpoint_inference'
TRAIN_SOURCE = ROOT / 'prescriptive/scripts/results_100k/laurens_1tf1_20261206/checkpoints/ep015'
DATA = ROOT / 'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/log_raw.pkl'
CACHE = ROOT / 'prescriptive/scripts/results_100k/laurens_1_getrennte_decoder_20261205/tensor_cache'
RECIPE = ROOT / 'prescriptive/data/bpic17_psp_option_learner.sh'
TRAIN = ROOT / 'prescriptive/scripts/train_psp_real.py'
ACTION_TOKENS = {'A_Accepted|complete', 'O_Create Offer|complete', 'W_Handle leads|start'}


def now():
    return datetime.now(ZoneInfo('Europe/Vienna')).isoformat(timespec='seconds')


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str, allow_nan=False))
    os.replace(temporary, path)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def setup(out, *, cpu=False):
    os.environ.update(PSP_CATALOG=str(out / 'catalog.yaml'), MPLBACKEND='Agg',
                      MPLCONFIGDIR=str(out / 'matplotlib'), TF_CPP_MIN_LOG_LEVEL='3',
                      OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    if cpu:
        os.environ['CUDA_VISIBLE_DEVICES'] = ''
    sys.path.insert(0, str(ROOT))
    from prescriptive.helpers.datasets import add_paths
    add_paths()


def stage_paths(out, entry, stage):
    tag = f"{read(out/'manifest.json')['tag']}_{entry['id']}_{stage.lower()}"
    return (ROOT / f'prescriptive/models/psp_model_durchlaufzeit_{tag}.pkl',
            ROOT / f'prescriptive/models/psp_training_{tag}',
            out / 'networks' / entry['id'] / stage, tag)


def training_arguments(out, entry, stage):
    _, _, _, tag = stage_paths(out, entry, stage)
    initial = out / 'base_model.pkl' if stage == 'A' else out / 'networks' / entry['id'] / 'A/model_full.pkl'
    args = ['--tag', tag, '--cases', '0', '--epochs', str(entry['epochs'][stage]),
            '--learning-rate', '3e-5', '--point-weight', '3', '--catalog-points',
            '--suffix-size', '60', '--statics-without-future', '--time-from', 'gaps',
            '--counters', '--time-on-event', '--teacher-forcing', '1.0',
            '--option-in-encoder-after-training', '--only-points', '--only-points-validation',
            '--load-chunks', '16', '--log-pickle', str(DATA), '--seed', '42',
            '--vocab-from', str(out / 'base_model.pkl'), '--init-from', str(initial),
            '--point', entry['point'], '--option', entry['token']]
    if stage == 'B':
        args += ['--sequence-loss']
    return args


def prepare(out):
    out.mkdir(parents=True, exist_ok=False)
    for folder in ('logs', 'networks', 'matplotlib', 'source_snapshot'):
        (out / folder).mkdir()
    for name in ('catalog.yaml', 'effekte_v5.yaml'):
        shutil.copyfile(SOURCE.parent / name, out / name)
    setup(out, cpu=True)
    import torch
    from interventions import choice_points, option_token
    from prescriptive.estimators.psp_model import PSPModel
    snapshot = read(SOURCE / 'snapshot.json')
    assert snapshot['epoch'] == 15 and snapshot['teacher_forcing'] == 1.0
    for name, digest in snapshot['sha256'].items():
        assert sha(SOURCE / name) == digest, name
    assert sha(TRAIN_SOURCE / 'last.pt') == snapshot['sha256']['last.pt']
    with contextlib.redirect_stdout(io.StringIO()):
        base = PSPModel.load_checkpoint(str(TRAIN_SOURCE))
    base.encoder_decoder.event_log = None
    for key in ('fixed_dropout_masks', 'track_completion', 'keyed_noise'):
        base.params.pop(key, None)
    base.save(str(out / 'base_model.pkl'))
    points = choice_points('bpic17')
    entries = []
    for point in points:
        assert point.kind == 'control_flow'
        for option in point.options:
            token = option_token(option)
            action = token in ACTION_TOKENS
            entries.append({'id': f'n{len(entries)+1:02d}', 'point': point.name,
                            'option': option, 'token': token,
                            'epochs': {'A': 40 if action else 20, 'B': 10 if action else 5}})
    assert len(points) == 5 and len(entries) == 11
    assert set(base.points) == {p.name for p in points}
    sources = [Path(__file__), TRAIN, RECIPE,
               ROOT / 'prescriptive/estimators/psp_model.py',
               ROOT / 'probabilistic_suffix_prediction_U-ED-LSTM/src/trainer/trainer.py']
    sources += list((ROOT / 'prescriptive/policies/uncertainty_policy').glob('*.py'))
    for source in sources:
        target = out / 'source_snapshot' / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    manifest = {'name': 'Laurens-1TF1 ep15, eleven option networks + CV/ERM', 'created': now(),
                'tag': 'l1tf1e15_ol11_' + out.name.rsplit('_', 1)[-1],
                'parent_checkpoint': str(TRAIN_SOURCE), 'parent_epoch': 15,
                'parent_weight_sha256': snapshot['sha256']['last.pt'],
                'base_model_sha256': sha(out / 'base_model.pkl'), 'data': str(DATA),
                'split_cases': {'train': 39001, 'validation': 8999, 'test': 12000},
                'recipe': str(RECIPE), 'recipe_sha256': sha(RECIPE),
                'learning_rate': 3e-5, 'teacher_forcing': 1.0, 'batch_size': base.params['batch_size'],
                'training': 'warm weights; fresh AdamW/GradNorm per stage, as in OLSVCF',
                'only_points': True, 'only_points_validation': True, 'sequence_calibration': 0,
                'networks': entries, 'network_count': len(entries), 'sequential_gpu': True,
                'policy': {'name': 'cv_erm', 'online_cases': 200, 'warmup': 700, 'cooldown': 1300,
                           'seed': 2026120521, 'K': 10, 'J': 30, 'horizon': 100,
                           'epi_threshold': .3, 'alea_threshold': .3, 'conformance_limit': 2., 'gamma': .2,
                           'forest_fallback': False},
                'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in sources}}
    write(out / 'manifest.json', manifest)
    write(out / 'status.json', {'status': 'prepared', 'updated': now()})
    print(json.dumps({'prepared': str(out), 'networks': len(entries)}, ensure_ascii=False), flush=True)


def train_stage(out, network, stage):
    setup(out)
    import numpy as np
    import pandas as pd
    import torch
    import prescriptive.estimators.psp_model as psp
    from trainer.trainer import Trainer
    assert torch.cuda.is_available(), 'CUDA required; no silent CPU fallback'
    torch.set_num_threads(2)
    psp.TRAIN['threads'] = 2
    manifest = read(out / 'manifest.json')
    assert sha(out / 'base_model.pkl') == manifest['base_model_sha256']
    entry = next(e for e in manifest['networks'] if e['id'] == network)
    model_path, checkpoint, artifact, _ = stage_paths(out, entry, stage)
    artifact.mkdir(parents=True, exist_ok=False)
    initial_path = out / 'base_model.pkl' if stage == 'A' else out / 'networks' / network / 'A/model_full.pkl'
    with contextlib.redirect_stdout(io.StringIO()):
        initial = psp.PSPModel.load(str(initial_path))
        base = psp.PSPModel.load(str(out / 'base_model.pkl'))
    from prescriptive.policies.uncertainty_policy.option_training_cache import install
    install(psp.PSPModel, base, CACHE)
    split = {kind: set(map(str, read(CACHE / kind / 'cases.json'))) for kind in ('train', 'val')}
    assert not split['train'] & split['val']
    original_init = Trainer.__init__

    def monitored_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        assert str(self.device).startswith('cuda')
        assert all(torch.equal(value.cpu(), initial.net.state_dict()[key].cpu())
                   for key, value in self.model.state_dict().items()), 'Warm-start weights differ'
        for actual, expected in ((self.data_train, split['train']), (self.data_val, split['val'])):
            assert len(actual) > 0
            assert set(map(str, actual.case_ids)) <= expected, 'Original case split changed'
            encoder = actual.encoder_decoder
            assert encoder.window_size == base.encoder_decoder.window_size
            for name, enc in encoder.categorical_encoders.items():
                # Object arrays contain float NaN categories, whose equality
                # differs across NumPy versions; compare missing entries explicitly.
                actual_categories = [None if pd.isna(v) else v for v in enc.categories_[0]]
                expected_categories = [None if pd.isna(v) else v for v in base.encoder_decoder.categorical_encoders[name].categories_[0]]
                assert actual_categories == expected_categories, f'Categorical encoding changed: {name}'
            for name, enc in encoder.continuous_encoders.items():
                for attr in ('mean_', 'scale_'):
                    if hasattr(enc, attr):
                        np.testing.assert_allclose(getattr(enc, attr), getattr(base.encoder_decoder.continuous_encoders[name], attr),
                                                   rtol=1e-10, atol=1e-10)
        progress = {'network': network, 'point': entry['point'], 'token': entry['token'], 'stage': stage,
                    'epochs': self.epochs, 'train_samples': len(self.data_train), 'val_samples': len(self.data_val),
                    'batches_per_epoch': math.ceil(len(self.data_train)/self.mini_batches),
                    'steps': 0, 'epoch_complete': 0, 'device': str(self.device), 'warm_start_verified': True,
                    'original_split_and_scalers_verified': True, 'started': now()}
        durations = []
        original_step, original_validation = self.train_epoch_gradnorm, self.validation_epoch

        def step(*a, **kw):
            start = time.monotonic()
            result = original_step(*a, **kw)
            assert torch.isfinite(result[1]).all(), 'Non-finite training loss'
            durations.append(time.monotonic()-start)
            progress['steps'] += 1
            if progress['steps'] == 1 or progress['steps'] % 20 == 0:
                progress.update(updated=now(), loss=float(result[1].detach()),
                                seconds_per_batch=float(np.median(durations[-20:])),
                                epoch=(progress['steps']-1)//progress['batches_per_epoch']+1,
                                gpu_peak_mib=torch.cuda.max_memory_allocated()/2**20)
                write(artifact / 'progress.json', progress)
                print('OPTION_PROGRESS', json.dumps(progress), flush=True)
            return result

        def validation(*a, **kw):
            start = time.monotonic()
            result = original_validation(*a, **kw)
            progress.update(updated=now(), epoch_complete=progress['epoch_complete']+1,
                            validation_seconds=time.monotonic()-start, validation_loss=float(result[-2]))
            write(artifact / 'progress.json', progress)
            return result

        self.train_epoch_gradnorm, self.validation_epoch = step, validation
        write(artifact / 'progress.json', progress)
        print('PREFLIGHT_VERIFIED', json.dumps(progress), flush=True)

    Trainer.__init__ = monitored_init
    sys.argv = [str(TRAIN), *training_arguments(out, entry, stage)]
    runpy.run_path(str(TRAIN), run_name='__main__')
    with contextlib.redirect_stdout(io.StringIO()):
        model = psp.PSPModel.load(str(model_path))
        saved = psp.PSPModel._load_net(str(checkpoint / 'last.pt'))
    assert all(torch.equal(value.cpu(), saved.state_dict()[key].cpu()) for key, value in model.net.state_dict().items())
    model.encoder_decoder.event_log = None
    model.save(str(artifact / 'model_full.pkl'))
    net, model.net = model.net, None
    model.save(str(artifact / 'model.pkl'))
    model.net = net
    for name in ('last.pt', 'resume.pt'):
        shutil.copy2(checkpoint / name, artifact / name)
    write(artifact / 'completed.json', {'completed': now(), 'network': network, 'stage': stage,
                                      'epochs': entry['epochs'][stage], 'summary': model.summary,
                                      'sha256': {name: sha(artifact/name) for name in ('model.pkl', 'last.pt', 'resume.pt')}})


def build_bundle(out):
    manifest = read(out / 'manifest.json')
    bundle = out / 'checkpoint_bundle'
    bundle.mkdir()
    for name in ('model.pkl', 'last.pt', 'resume.pt', 'snapshot.json'):
        shutil.copy2(SOURCE / name, bundle / name)
    entries = []
    for entry in manifest['networks']:
        source = out / 'networks' / entry['id'] / 'B'
        completed = read(source / 'completed.json')
        target = bundle / 'networks' / entry['id']
        target.mkdir(parents=True)
        for name in ('model.pkl', 'last.pt'):
            assert sha(source/name) == completed['sha256'][name]
            shutil.copyfile(source/name, target/name)
        entries.append({**entry, 'checkpoint': str(target.relative_to(bundle)),
                        'sha256': {name: sha(target/name) for name in ('model.pkl', 'last.pt')}})
    assert len({e['sha256']['last.pt'] for e in entries}) == 11, 'Expected eleven distinct trained networks'
    write(bundle / 'option_networks.json', {'parent_epoch': 15, 'network_count': 11, 'networks': entries})
    return bundle


def pipeline(out):
    manifest = read(out / 'manifest.json')
    assert read(out / 'status.json')['status'] == 'prepared', 'Run already started'
    status = {'status': 'running', 'started': now(), 'updated': now(), 'pid': os.getpid(),
              'phase': 'training', 'completed_stages': 0, 'total_stages': 22}
    write(out / 'status.json', status)
    try:
        for stage in ('A', 'B'):
            for entry in manifest['networks']:
                cmd = [sys.executable, '-u', str(Path(__file__).resolve()), '--out', str(out),
                       '--mode', 'train-stage', '--network', entry['id'], '--stage', stage]
                status.update(updated=now(), network=entry['id'], point=entry['point'], token=entry['token'], stage=stage)
                with (out / 'logs' / f"{entry['id']}_{stage}.log").open('w') as log:
                    child = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                    status.update(worker_pid=child.pid)
                    write(out / 'status.json', status)
                    while child.poll() is None:
                        time.sleep(10)
                        progress = out / 'networks' / entry['id'] / stage / 'progress.json'
                        if progress.exists():
                            status['progress'] = read(progress)
                        status['updated'] = now()
                        write(out / 'status.json', status)
                    if child.returncode:
                        raise subprocess.CalledProcessError(child.returncode, cmd)
                status['completed_stages'] += 1
        bundle = build_bundle(out)
        for phase, cases, warmup, cooldown, workers in [('smoke', 3, 20, 20, 2), ('policy', 200, 700, 1300, 15)]:
            status.update(phase=phase, updated=now())
            write(out / 'status.json', status)
            cmd = [sys.executable, '-u', '-m', 'prescriptive.policies.uncertainty_policy.cv_option_pipeline',
                   '--out', str(out / phase), '--checkpoint-source', str(bundle), '--online-cases', str(cases),
                   '--warmup', str(warmup), '--cooldown', str(cooldown), '--workers', str(workers)]
            with (out / 'logs' / f'{phase}.log').open('w') as log:
                subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
        diagnose = ROOT / 'prescriptive/scripts/results_100k/cv_auto_20261208/diagnose.py'
        with (out / 'logs/diagnose.log').open('w') as log:
            subprocess.run([sys.executable, str(diagnose), '--run', str(out/'policy'), '--out', str(out/'diagnose')],
                           cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
        for path, digest in manifest['source_sha256'].items():
            assert sha(ROOT / path) == digest, f'Source changed: {path}'
        status.update(status='complete', phase='complete', updated=now())
        write(out / 'status.json', status)
    except BaseException as error:
        status.update(status='failed', updated=now(), error=repr(error))
        write(out / 'status.json', status)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--mode', choices=('prepare', 'pipeline', 'train-stage'), required=True)
    parser.add_argument('--network')
    parser.add_argument('--stage', choices=('A', 'B'))
    args = parser.parse_args()
    out = args.out.resolve()
    if args.mode == 'prepare':
        prepare(out)
    elif args.mode == 'train-stage':
        if args.network is None or args.stage is None:
            parser.error('train-stage requires --network and --stage')
        train_stage(out, args.network, args.stage)
    else:
        pipeline(out)


if __name__ == '__main__':
    main()
