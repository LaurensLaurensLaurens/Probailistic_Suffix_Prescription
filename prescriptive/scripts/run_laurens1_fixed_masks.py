"""Laurens-1, gemeinsamer Decoder: 10 feste Maskensätze × 30 Prozessziehungen.

Keine Gewichtsänderung und kein neues Training. Historischen Online-Lauf und
ursprünglichen Checkpoint erhalten; eine eindeutig bezeichnete Samplingvariante
anlegen, prüfen und optional online ausführen.
"""
import argparse
from datetime import datetime
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005'
SOURCE=BASE/'diagnose_ep12_20261205/checkpoint'
OUT=ROOT/'prescriptive/scripts/results_100k/laurens_1_feste_masken_20261205'
CHECKPOINT=OUT/'checkpoint'


def now():return datetime.now(ZoneInfo('Europe/Vienna')).isoformat(timespec='seconds')


def write(path,value):
    temporary=path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False))
    os.replace(temporary,path)


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def setup():
    os.environ.update(CUDA_VISIBLE_DEVICES='',MPLCONFIGDIR=str(OUT/'matplotlib'),
        PSP_CATALOG=str(OUT/'catalog.yaml'),OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    sys.path[:0]=[str(ROOT),str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()


def prepare():
    OUT.mkdir(exist_ok=False)
    CHECKPOINT.mkdir()
    (OUT/'matplotlib').mkdir()
    for name in ('catalog.yaml','effekte_v5.yaml'):
        shutil.copyfile(BASE/'online_ep12_slearner_crn300_20261205'/name,OUT/name)
    setup()
    from prescriptive.estimators.psp_model import PSPModel
    original=json.loads((SOURCE/'snapshot.json').read_text())
    assert original['epoch']==12
    for name,digest in original['sha256'].items():assert sha(SOURCE/name)==digest,name
    model=PSPModel.load(str(SOURCE/'model.pkl'))
    assert model.net is None
    assert not model.params.get('two_decoders')
    model.params.update(keyed_noise=True,option_as='encoder',fixed_dropout_masks={'groups':10})
    model.samples_per_option=300
    model.value_from='suffix'
    model.model_name='Laurens-1'
    model.save(str(CHECKPOINT/'model.pkl'))
    for name in ('last.pt','resume.pt'):
        shutil.copyfile(SOURCE/name,CHECKPOINT/name)
    sampling={'fixed_dropout_masks':True,'groups':10,'draws_per_group':30,'samples_per_action':300,
        'layout':'case, mask, process_draw','mask_scope':'encoder + shared event/time decoder, entire suffix',
        'same_masks_across_actions':True,'includes_option_gap':True,'separate_mask_rng':True,
        'epistemic_estimator':'MC-dropout group-mean variance minus mean within-group variance / inner draws',
        'contrast_mc_se':'standard deviation of paired mask-group means / sqrt(number of masks)',
        'epistemic_interpretation':'Approximation through MC dropout; uncalibrated, finite-mask estimate; negative raw estimates retained'}
    snapshot={**original,'created':now(),'source':str(SOURCE),'weights_changed':False,
        'original_sha256':original['sha256'],'sampling_design':sampling,
        'sha256':{name:sha(CHECKPOINT/name) for name in ('model.pkl','last.pt','resume.pt')}}
    write(CHECKPOINT/'snapshot.json',snapshot)
    sources=[Path(__file__),ROOT/'prescriptive/estimators/grouped_dropout.py',
        ROOT/'prescriptive/estimators/psp_model.py',ROOT/'prescriptive/scripts/run_v5_slearner_online.py',
        ROOT/'prescriptive/scripts/parallel_psp_sampling.py',
        ROOT/'probabilistic_suffix_prediction_U-ED-LSTM/src/model/dropout_uncertainty_enc_dec_LSTM/dropout_uncertainty_LSTM_cell.py']
    hashes={}
    for source in sources:
        rel=source.relative_to(ROOT);target=OUT/'source_snapshot'/rel
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
        hashes[str(rel)]=sha(target)
    write(OUT/'manifest.json',{'name':'Laurens-1 – feste Masken','created':now(),'parent_epoch':12,
        'original_checkpoint':str(SOURCE),'checkpoint':str(CHECKPOINT),'sampling_design':sampling,
        'new_training':False,'separate_decoders':False,'source_sha256':hashes})
    write(OUT/'status.json',{'status':'prepared','updated':now()})
    print('PREPARED',str(CHECKPOINT),flush=True)


def validate():
    setup()
    import contextlib
    import io
    import numpy as np
    import pandas as pd
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    from prescriptive.estimators.grouped_dropout import statistics_json
    from prescriptive.scripts.parallel_psp_sampling import ParallelOutcomeSampler
    torch.set_num_threads(1)
    with contextlib.redirect_stdout(io.StringIO()):
        model=PSPModel.load_checkpoint(str(CHECKPOINT))
        original=PSPModel.load_checkpoint(str(SOURCE))
    assert getattr(model.net,'time_decoder',None) is None
    assert all(torch.equal(value,model.net.state_dict()[name]) for name,value in original.net.state_dict().items())
    n_tensors=len(original.net.state_dict())
    del original
    model.set_threads(1)
    prefixes=pd.read_pickle(BASE/'diagnose_ep12_20261205/prefixes.pkl')
    records=[]; arrays={}; action_rows=[]
    sampler=ParallelOutcomeSampler(CHECKPOINT,OUT/'catalog.yaml',workers=3)
    try:
        for i,point in enumerate(('handle_leads','channel+angebot_nachlegen')):
            row=prefixes[prefixes.point==point].iloc[0]
            torch.manual_seed(17020+i)
            start=time.monotonic()
            serial=model.outcome_samples(model.points[point],row.prefix,row.options,row['now'],n=300)
            elapsed=time.monotonic()-start
            rng_after=torch.get_rng_state().clone()
            audit=model.last_dropout_audit
            assert audit['groups']==10 and audit['draws_per_group']==30
            assert len(audit['layers'])==8
            assert all(v['mask_generation_calls']==1 and v['requests']>1 for v in audit['layers'].values())
            torch.manual_seed(17020+i)
            start=time.monotonic()
            parallel=sampler(model.points[point],row.prefix,row.options,row['now'],300)
            parallel_time=time.monotonic()-start
            np.testing.assert_array_equal(serial,parallel)
            assert torch.equal(rng_after,torch.get_rng_state())
            values=-serial
            stats=statistics_json(values,10)
            assert any(np.var(values[0,k:k+30])>0 for k in range(0,300,30))
            arrays[point]=values
            records.append({'point':point,'options':len(row.options),'samples_per_action':300,
                'serial_seconds':elapsed,'parallel_seconds':parallel_time,
                'all_sample_values_identical':True,'final_rng_identical':True,'mask_audit':audit,
                'uncertainty_by_action':stats})
            for j,option in enumerate(row.options):
                action_rows.append({'point':point,'option':option,'predicted_total_days':stats['mean'][j],
                    **{key:stats[key][j] for key in ('aleatoric_std','epistemic_std','mc_se_mean','epistemic_clipped')}})
        # Mehrere Fälle in demselben Batch: Gruppierung wird je Fall neu begonnen.
        rows=prefixes[prefixes.point=='handle_leads'].iloc[:2]
        torch.manual_seed(17200)
        multi,_=model.option_suffixes_many(model.points['handle_leads'],list(rows.prefix),rows.iloc[0].options,
            rows.iloc[0]['now'],20)
        assert all(len(action)==2 and all(len(group)==20 for group in action) for action in multi)
        assert model.last_dropout_audit['cases']==2
    finally:
        sampler.close()
    np.savez_compressed(OUT/'validation_samples.npz',**arrays)
    pd.DataFrame(action_rows).to_csv(OUT/'validation_actions.csv',index=False,encoding='utf-8-sig')
    result={'verified':now(),'unchanged_weight_tensors':n_tensors,'weights_byte_identical':sha(CHECKPOINT/'last.pt')==sha(SOURCE/'last.pt'),
        'shared_decoder':True,'cases_batch_layout_verified':True,'prefix_checks':records,
        'scope':'Zwei reale Präfixe mit 300 Ziehungen/Aktion, kein vollständiger Online-Policyvergleich.'}
    write(OUT/'validation.json',result)
    registry_path=ROOT/'prescriptive/scripts/results_100k/laurens_1.json'
    registry=json.loads(registry_path.read_text())
    registry.setdefault('original_checkpoint',registry['checkpoint'])
    registry.update(checkpoint=str(CHECKPOINT),sampling_design=json.loads((CHECKPOINT/'snapshot.json').read_text())['sampling_design'],
        sampling_updated=now(),historical_run_sampling='Neue Masken je Decoder-Schritt; ursprünglicher Lauf unverändert archiviert')
    if str(OUT) not in registry['derived_runs']:registry['derived_runs'].append(str(OUT))
    write(registry_path,registry)
    write(OUT/'status.json',{'status':'validated','updated':now(),'checkpoint':str(CHECKPOINT)})
    print(json.dumps({'verified':now(),'unchanged_weight_tensors':n_tensors,'prefixes':len(records),
        'parallel_exact':True,'model_registry_updated':True},ensure_ascii=False),flush=True)
    page()


def online(smoke=False):
    setup()
    optimized=ROOT/'prescriptive/scripts/results_100k/laurens_1_parallel_20261205'
    if not smoke and (optimized/'selected.json').exists():
        subprocess.run([sys.executable,'-u',str(ROOT/'prescriptive/scripts/optimize_laurens1_parallel.py'),
            '--mode','online'],cwd=ROOT,env=os.environ.copy(),check=True)
        return
    target=OUT/('online_smoke3' if smoke else 'online_200')
    command=[sys.executable,'-u',str(ROOT/'prescriptive/scripts/run_v5_slearner_online.py'),
        '--checkpoint',str(CHECKPOINT),'--out',str(target),'--label','Laurens-1 – feste Masken (10 × 30)',
        '--cases','3' if smoke else '200','--warmup','0' if smoke else '700',
        '--cooldown','0' if smoke else '1300','--draws','300','--seed','987' if smoke else '0','--workers','3']
    with (OUT/('online_smoke3.log' if smoke else 'online_200.log')).open('w') as log:
        subprocess.run(command,cwd=ROOT,env=os.environ.copy(),stdout=log,stderr=subprocess.STDOUT,check=True)
    if smoke:
        import numpy as np
        import pandas as pd
        from prescriptive.estimators.grouped_dropout import grouped_statistics
        decisions=pd.read_pickle(target/'slearner/decisions.pkl')
        with np.load(target/'slearner/outcome_samples.npz') as raw:
            for row in decisions.itertuples():
                values=raw[row.sample_array_key]
                stats=grouped_statistics(values,10)
                np.testing.assert_array_equal(stats['mean'],row.predicted_total_days)
                order=np.argsort(np.mean(values,axis=1))[:2]
                contrast=grouped_statistics(values[order[1]]-values[order[0]],10)
                assert np.isclose(contrast['mc_se_mean'],row.paired_mc_se_days)
                assert row.mask_groups==10 and row.draws_per_mask==30
        write(OUT/'online_smoke_verification.json',{'verified':now(),'cases':3,'decisions':len(decisions),
            'all_action_means_and_grouped_contrast_se_reproduced_from_raw_samples':True})
        page()
    print('ONLINE COMPLETE',str(target/'auswertung.html'),flush=True)


def page():
    manifest=json.loads((OUT/'manifest.json').read_text())
    text=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Laurens-1 – feste Masken</title>',
        '<style>body{font:16px system-ui;line-height:1.55;max-width:1100px;margin:32px}a{color:#087d82}</style>',
        '<h1>Laurens-1: feste Maskensätze und Unsicherheitszerlegung</h1>',
        '<p>Gemeinsamer Event-/Zeitdecoder aus Epoche 12. Alle Gewichte unverändert; Anpassung ausschließlich am Sampler. '
        'Je Aktion 10 Maskensätze mit jeweils 30 stochastischen Prozessfortsetzungen. Masken der Encoder- und Decoderschichten '
        'gelten über das vollständige Suffix einschließlich Optionsabstand und werden zwischen Aktionen geteilt. '
        'Aktivitäten und Zeiten werden weiterhin gesampelt.</p>',
        '<p>Varianz innerhalb der Maskengruppen: aleatorische Streuung. Varianz ihrer Mittelwerte, bereinigt um innere '
        'Monte-Carlo-Streuung: MC-Dropout-Näherung an epistemische Unsicherheit. Negative Rohschätzungen bleiben sichtbar; '
        'für Standardabweichungen werden sie auf null begrenzt. Der Standardfehler des Aktionskontrasts wird über die '
        'unabhängigen Maskengruppen berechnet. Zehn Masken liefern eine vorläufige, nicht kalibrierte Schätzung.</p>',
        '<p>Für zukünftige Online-Läufe: <code>process-simulation-engine/.venv/bin/python prescriptive/scripts/run_laurens1_fixed_masks.py --mode online</code>.</p>',
        '<p>Historischer 200-Fälle-Lauf bleibt die ursprüngliche Messung mit Maskenwechsel je Schritt. Ein aktualisiertes '
        'Sampling ändert die erzeugte Vorhersageverteilung; seine Policy-Ergebnisse müssen neu gemessen werden.</p><ul>']
    for path,title in [('manifest.json','Versuchsaufbau'),('validation.json','Prüfung an echten Präfixen'),
        ('validation_actions.csv','Beispielwerte der Unsicherheitskomponenten'),('validation_samples.npz','Rohziehungen'),
        ('checkpoint/snapshot.json','Unveränderte Gewichte und neue Samplingkonfiguration'),
        ('online_smoke_verification.json','Online-Integrationstest: Rohwerte geprüft'),('online_smoke3/auswertung.html','Online-Integrationstest mit drei Fällen')]:
        if (OUT/path).exists():text.append(f'<li><a href="{path}">{html.escape(title)}</a></li>')
    text+=['</ul></html>']
    (OUT/'auswertung.html').write_text('\n'.join(text))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('prepare','validate','smoke','online'),required=True)
    mode=p.parse_args().mode
    {'prepare':prepare,'validate':validate,'smoke':lambda:online(True),'online':online}[mode]()
