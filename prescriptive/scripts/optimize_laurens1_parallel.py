"""Laurens-1: parallele Aktionen und globale Ziehungsblöcke messen und ausführen."""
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
SOURCE=ROOT/'prescriptive/scripts/results_100k/laurens_1_feste_masken_20261205'
OUT=ROOT/'prescriptive/scripts/results_100k/laurens_1_parallel_20261205'
BASE=ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005'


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
    (OUT/'matplotlib').mkdir()
    target=OUT/'checkpoint_inference';target.mkdir()
    for name in ('catalog.yaml','effekte_v5.yaml'):shutil.copyfile(SOURCE/name,OUT/name)
    setup()
    from prescriptive.estimators.psp_model import PSPModel
    model=PSPModel.load(str(SOURCE/'checkpoint/model.pkl'))
    assert model.net is None and model.params['fixed_dropout_masks']['groups']==10
    seen=set();removed=[]
    for encoder in (model.encoder_decoder,model.reference.encoder_decoder):
        if id(encoder) in seen:continue
        seen.add(id(encoder))
        if hasattr(encoder,'event_log'):
            removed.append({'field':'TensorEncoderDecoder.event_log','shape':list(encoder.event_log.shape)})
            encoder.event_log=encoder.event_log.iloc[:0].copy()
    model.inference_only=True
    model.save(str(target/'model.pkl'))
    old=json.loads((SOURCE/'checkpoint/snapshot.json').read_text())
    for name in ('last.pt','resume.pt'):
        shutil.copyfile(SOURCE/'checkpoint'/name,target/name)
        assert sha(target/name)==old['sha256'][name]
    meta={**old,'created':now(),'source':str(SOURCE/'checkpoint'),'inference_only':True,
        'omitted_training_frames':removed,'sha256':{name:sha(target/name) for name in ('model.pkl','last.pt','resume.pt')}}
    write(target/'snapshot.json',meta)
    write(OUT/'preparation.json',{'created':now(),'original_metadata_bytes':(SOURCE/'checkpoint/model.pkl').stat().st_size,
        'inference_metadata_bytes':(target/'model.pkl').stat().st_size,'removed':removed,'weights_byte_identical':True})
    print('PREPARED',json.dumps(json.loads((OUT/'preparation.json').read_text())),flush=True)


def benchmark():
    setup()
    import contextlib
    import io
    import numpy as np
    import pandas as pd
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    from prescriptive.scripts.parallel_psp_sampling import ParallelOutcomeSampler
    torch.set_num_threads(1)
    with contextlib.redirect_stdout(io.StringIO()):
        model=PSPModel.load_checkpoint(str(OUT/'checkpoint_inference'))
    assert getattr(model.net,'time_decoder',None) is None
    frames=pd.read_pickle(BASE/'diagnose_ep12_20261205/prefixes.pkl')
    parts=[frames[frames.point==p].iloc[0] for p in ('handle_leads','channel+angebot_nachlegen')]
    reference=[]
    with np.load(SOURCE/'validation_samples.npz') as historical:
        for i,row in enumerate(parts):
            torch.manual_seed(17020+i)
            start=time.monotonic()
            values=model.outcome_samples(model.points[row.point],row.prefix,row.options,row['now'],n=300)
            elapsed=time.monotonic()-start
            np.testing.assert_array_equal(-values,historical[row.point])
            reference.append((values,torch.get_rng_state().clone(),elapsed))
    # Zunächst genau einen global indizierten Block prüfen, bevor viele Prozesse starten.
    for i,row in enumerate(parts):
        model._dropout_draw_slice={'total_draws':300,'indices':list(range(120,150))}
        torch.manual_seed(17020+i)
        small=model.outcome_samples(model.points[row.point],row.prefix,row.options,row['now'],n=30)
        model.__dict__.pop('_dropout_draw_slice',None)
        np.testing.assert_allclose(small,reference[i][0][:,120:150],rtol=1e-6,atol=1e-5)
    candidates=[(3,1),(6,3),(10,5),(15,5),(20,10),(30,10),(30,20)]
    records=[]
    for workers,splits in candidates:
        sampler=ParallelOutcomeSampler(OUT/'checkpoint_inference',OUT/'catalog.yaml',workers=workers,draw_splits=splits)
        try:
            # Startkosten separat; nicht aus dem Durchsatz verstecken.
            row=parts[1];torch.manual_seed(80)
            start=time.monotonic()
            sampler(model.points[row.point],row.prefix,row.options,row['now'],300)
            startup=time.monotonic()-start
            for repetition in range(2):
                for i,row in enumerate(parts):
                    torch.manual_seed(17020+i)
                    start=time.monotonic()
                    result=sampler(model.points[row.point],row.prefix,row.options,row['now'],300)
                    elapsed=time.monotonic()-start
                    np.testing.assert_allclose(result,reference[i][0],rtol=1e-6,atol=1e-5)
                    assert torch.equal(torch.get_rng_state(),reference[i][1])
                    record={'workers':workers,'draw_splits':splits,'repetition':repetition,
                        'point':row.point,'options':len(row.options),'seconds':elapsed,
                        'startup_first_decision_seconds':startup,'serial_reference_seconds':reference[i][2],
                        'max_abs_sample_difference_days':float(np.max(np.abs(result-reference[i][0]))),
                        'all_samples_bit_identical':bool(np.array_equal(result,reference[i][0])),
                        'final_rng_identical':True}
                    records.append(record)
                    write(OUT/'benchmark_progress.json',{'updated':now(),'records':records})
                    print('BENCHMARK',json.dumps(record),flush=True)
        finally:
            sampler.close()
    data=pd.DataFrame(records)
    data.to_csv(OUT/'benchmark.csv',index=False,encoding='utf-8-sig')
    # Gewichte wie im historischen Lauf: 613 Entscheidungen mit 2, 197 mit 3 Optionen.
    means=data.groupby(['workers','draw_splits','options']).seconds.mean().unstack('options')
    means['weighted_seconds']=(613*means[2]+197*means[3])/810
    means=means.sort_values('weighted_seconds')
    selected=means.index[0]
    baseline=means.loc[(3,1),'weighted_seconds']
    config={'workers':int(selected[0]),'draw_splits':int(selected[1])}
    report={'completed':now(),'selected':config,'weighted_seconds_per_decision':float(means.iloc[0].weighted_seconds),
        'baseline_three_worker_seconds':float(baseline),'speedup_vs_three_workers':float(baseline/means.iloc[0].weighted_seconds),
        'candidate_summary':means.reset_index().to_dict('records'),'records':records,
        'estimated_810_decision_minutes':float(means.iloc[0].weighted_seconds*810/60),
        'scope':'Zwei reale Präfixe, zwei gemessene Wiederholungen pro Konfiguration, andere Fälle können abweichen. Zwei Trainings laufen parallel.'}
    # Integer-Spaltennamen in JSON als Zeichenketten speichern.
    write(OUT/'benchmark.json',report)
    write(OUT/'selected.json',config)
    print('SELECTED',json.dumps({k:v for k,v in report.items() if k not in ('candidate_summary','records')}),flush=True)
    page()


def run_online(smoke=False,run_name='online_200_first_visit_fixed'):
    setup()
    config=json.loads((OUT/'selected.json').read_text())
    target=OUT/(run_name if not smoke else 'online_smoke3')
    if target.exists():
        raise FileExistsError(f'Online-Ausgabe existiert bereits: {target}; laufende/historische Ergebnisse werden nicht überschrieben')
    command=[sys.executable,'-u',str(ROOT/'prescriptive/scripts/run_v5_slearner_online.py'),
        '--checkpoint',str(OUT/'checkpoint_inference'),'--out',str(target),
        '--label','Laurens-1 – feste Masken, parallele Ziehungen',
        '--cases','3' if smoke else '200','--warmup','0' if smoke else '700',
        '--cooldown','0' if smoke else '1300','--draws','300','--seed','987' if smoke else '0',
        '--workers',str(config['workers']),'--draw-splits',str(config['draw_splits'])]
    status={'status':'running_smoke' if smoke else 'running_online_200','updated':now(),'configuration':config,'command':command}
    write(OUT/'status.json',status)
    try:
        with (OUT/('online_smoke3.log' if smoke else 'online_200.log')).open('w') as log:
            subprocess.run(command,cwd=ROOT,env=os.environ.copy(),stdout=log,stderr=subprocess.STDOUT,check=True)
        if smoke:verify_smoke()
        status.update(status='smoke_verified' if smoke else 'completed',updated=now())
        write(OUT/'status.json',status)
        page()
    except BaseException as error:
        status.update(status='failed',updated=now(),error=str(error));write(OUT/'status.json',status)
        raise
    print('COMPLETE',str(target/'auswertung.html'),flush=True)


def verify_smoke():
    import numpy as np
    import pandas as pd
    reference=SOURCE/'online_smoke3';actual=OUT/'online_smoke3'
    for arm in ('bank','slearner'):
        for filename in ('events.pkl','choices.pkl'):
            pd.testing.assert_frame_equal(pd.read_pickle(reference/arm/filename),pd.read_pickle(actual/arm/filename),check_exact=True)
        pd.testing.assert_frame_equal(pd.read_csv(reference/arm/'cases.csv'),pd.read_csv(actual/arm/'cases.csv'),check_exact=True)
    before=pd.read_pickle(reference/'slearner/decisions.pkl');after=pd.read_pickle(actual/'slearner/decisions.pkl')
    for col in ('case','point','choice','options','mask_groups','draws_per_mask'):
        assert before[col].tolist()==after[col].tolist(),col
    max_difference=0.
    with np.load(reference/'slearner/outcome_samples.npz') as old,np.load(actual/'slearner/outcome_samples.npz') as new:
        for key in old.files:
            np.testing.assert_allclose(new[key],old[key],rtol=1e-6,atol=1e-5)
            max_difference=max(max_difference,float(np.max(np.abs(new[key]-old[key]))))
    for col in ('paired_mc_se_days','best_minus_second_gain_days'):
        np.testing.assert_allclose(after[col],before[col],rtol=1e-6,atol=1e-5)
    result={'verified':now(),'cases':3,'decisions':len(after),'all_events_choices_case_metrics_exactly_identical':True,
        'max_abs_sample_difference_days':max_difference,
        'uncertainty_and_samples_close':True,
        'baseline_seconds':json.loads((reference/'slearner/result.json').read_text())['elapsed_seconds'],
        'parallel_seconds':json.loads((actual/'slearner/result.json').read_text())['elapsed_seconds']}
    result['speedup']=result['baseline_seconds']/result['parallel_seconds']
    write(OUT/'smoke_verification.json',result)


def page():
    benchmark=json.loads((OUT/'benchmark.json').read_text())
    config=benchmark['selected']
    lines=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Laurens-1: Parallelisierung</title>',
        '<style>body{font:16px system-ui;line-height:1.55;max-width:1100px;margin:32px}a{color:#087d82}</style>',
        '<h1>Laurens-1: parallele Aktionen und Suffixziehungen</h1>',
        f'<p>Gewählte Konfiguration: {config["workers"]} CPU-Prozesse, {config["draw_splits"]} Ziehungsblöcke je Aktion. '
        'Unverändert 300 Suffixe je Aktion und 10 Maskensätze × 30 Prozessziehungen. Globale Ziehungsindizes erhalten die '
        'Maskenzuordnung und CRN-Kopplung. Die gemeinsame Simulatorwelt läuft chronologisch weiter.</p>',
        f'<p>Präfixbenchmark: Faktor {benchmark["speedup_vs_three_workers"]:.2f} gegenüber drei Prozessen nur für Aktionen. '
        f'Gewichtete mittlere Entscheidungszeit {benchmark["baseline_three_worker_seconds"]:.3f} → '
        f'{benchmark["weighted_seconds_per_decision"]:.3f} Sekunden. Zwei Präfixe, je zwei Wiederholungen pro Einstellung; '
        'der vollständige Online-Lauf kann abweichen.</p>',
        '<p>Die Inferenzkopie enthält Gewichte, Skalierer, Vokabulare und Referenztensoren. Das für die Vorhersage unbenutzte '
        'Trainings-DataFrame wurde entfernt; Originalcheckpoint und Trainingsdaten bleiben archiviert.</p><ul>']
    for path,title in [('preparation.json','Größe der Inferenzkopie'),('benchmark.json','Messungen'),('benchmark.csv','Messungen als CSV'),
        ('selected.json','Gewählte Einstellung'),('smoke_verification.json','Online-Gleichheitsprüfung'),
        ('online_smoke3/auswertung.html','Drei-Fälle-Prüfung'),
        ('online_200_first_visit_fixed/auswertung.html','Online-Lauf mit robuster Erstbesuchsregel'),
        ('online_200/auswertung.html','Erster Online-Lauf: Protokollabweichung bei zwei Fällen'),('status.json','Status')]:
        if (OUT/path).exists():lines.append(f'<li><a href="{path}">{html.escape(title)}</a></li>')
    lines+=['</ul></html>'];(OUT/'auswertung.html').write_text('\n'.join(lines))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('prepare','benchmark','smoke','online'),required=True)
    mode=p.parse_args().mode
    {'prepare':prepare,'benchmark':benchmark,'smoke':lambda:run_online(True),'online':run_online}[mode]()
