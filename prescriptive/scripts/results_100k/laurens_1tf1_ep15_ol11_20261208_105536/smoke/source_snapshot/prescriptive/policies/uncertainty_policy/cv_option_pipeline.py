"""Bank comparison for an already trained bundle of v5 option networks."""
import argparse
import json
from pathlib import Path
import shutil

from . import cv_pipeline as shared
from .pipeline import load, sha
from .run import write


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--checkpoint-source', type=Path, required=True)
    p.add_argument('--online-cases', type=int, default=200)
    p.add_argument('--warmup', type=int, default=700)
    p.add_argument('--cooldown', type=int, default=1300)
    p.add_argument('--online-seed', type=int, default=2026120521)
    p.add_argument('--K', type=int, default=10)
    p.add_argument('--J', type=int, default=30)
    p.add_argument('--workers', type=int, default=15)
    p.add_argument('--draw-splits', type=int, default=5)
    p.add_argument('--horizon', type=int, default=100)
    args = p.parse_args()
    args.out, args.checkpoint_source = args.out.resolve(), args.checkpoint_source.resolve()
    args.epoch, args.prepare_only, args.prepared = 15, False, False
    for key in shared.OVERRIDES:
        setattr(args, key, None)
    from .cv_option_sampler import load_routes
    routes = load_routes(args.checkpoint_source)
    original_page, original_command = shared.page, shared.command

    def page(out, state):
        original_page(out, state)
        path = out / 'auswertung.html'
        path.write_text(path.read_text().replace('Laurens-1 ep15:',
                        'Laurens-1TF1 ep15 → 11 Optionsnetze:'))

    def command(out, manifest, mode):
        cmd = original_command(out, manifest, mode)
        if mode == 'online':
            cmd[3] = 'prescriptive.policies.uncertainty_policy.cv_option_run'
        return cmd

    shared.page, shared.command = page, command
    manifest = shared.prepare(args)
    checkpoint = args.out / 'checkpoint'
    shutil.copytree(args.checkpoint_source / 'networks', checkpoint / 'networks')
    shutil.copyfile(args.checkpoint_source / 'option_networks.json', checkpoint / 'option_networks.json')
    manifest.update(model_variant='option_t_learner', network_count=len(routes),
                    parent_epoch=15, new_training=False,
                    user_spec='2026-12-08: restart Laurens-1TF1 ep15 with eleven option networks, all v5 options')
    write(args.out / 'manifest.json', manifest)
    try:
        shared.run(args.out, manifest)
        result = load(args.out / 'summary.json')
        result.update(model_variant='option_t_learner', network_count=len(routes), parent_epoch=15)
        write(args.out / 'summary.json', result)
        if result['counters'].get('sampling_fallbacks', 0):
            raise RuntimeError('Sampling failures occurred; do not accept this comparison')
        for entry in routes.values():
            for name, digest in entry['sha256'].items():
                if sha(Path(entry['folder']) / name) != digest:
                    raise ValueError('Trained network changed during evaluation')
    except BaseException as error:
        shared.status(args.out, 'evaluation', state='failed', error=repr(error))
        raise


if __name__ == '__main__':
    main()
