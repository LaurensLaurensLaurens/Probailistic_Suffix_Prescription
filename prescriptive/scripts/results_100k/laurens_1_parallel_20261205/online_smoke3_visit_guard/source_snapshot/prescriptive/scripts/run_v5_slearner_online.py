"""Ein Online-Vergleich: eingefrorenes v5-PSP als S-Learner, 300 CRN-Ziehungen.

Eigene Prozesse und Kopien der Konfigurationen; keine Änderung am Training oder
an den Checkpointgewichten. Bank und Policy sehen dieselben Ankünfte/Fallattribute.
Standard: Aufbau F, 700 Einlauf-, 200 bewertete und 1.300 Auslauffälle, Seed 0.
Die Aktionen werden standardmäßig mit drei persistenten CPU-Prozessen bewertet;
--workers 1 verwendet die serielle Referenz. Die Simulatorwelt bleibt gemeinsam.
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
ENGINE=ROOT/'process-simulation-engine'
BASE=ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203'
DEFAULT_CHECKPOINT=BASE/'tf10_step005/diagnose_ep12_20261205/checkpoint'
DEFAULT_OUT=BASE/'tf10_step005/online_ep12_slearner_crn300_parallel3_20261205'


class ProcessVisitCounter:
    """Besuche aus Policy-Aufrufen zählen; künstliche Logänderungen ändern die Zählung nicht."""
    def __init__(self,first_only):
        self.first_only=set(first_only)
        self.counts={}

    def enter(self,point,case_id):
        key=(str(case_id),point.name)
        count=self.counts[key]=self.counts.get(key,0)+1
        restricted=bool(set(point.name.split('+')) & self.first_only)
        return count,restricted and count>1


def now():return datetime.now(ZoneInfo('Europe/Vienna')).isoformat(timespec='seconds')


def write(path,value):
    temporary=path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str))
    os.replace(temporary,path)


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def environment(out):
    return {**os.environ,'CUDA_VISIBLE_DEVICES':'','PSP_CATALOG':str(out/'catalog.yaml'),
            'MPLCONFIGDIR':str(out/'matplotlib'),'TF_CPP_MIN_LOG_LEVEL':'3','PYTHONUNBUFFERED':'1',
            **{k:'1' for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS',
                               'TF_NUM_INTRAOP_THREADS','TF_NUM_INTEROP_THREADS')}}


def setup(out):
    os.environ.update(environment(out))
    sys.path[:0]=[str(ROOT),str(ENGINE)]
    from prescriptive.helpers.datasets import add_paths
    add_paths()


def live_page(out,progress=None):
    manifest=json.loads((out/'manifest.json').read_text())
    status=json.loads((out/'status.json').read_text())
    bank_path=out/'bank/result.json'
    bank=json.loads(bank_path.read_text()) if bank_path.exists() else None
    label=html.escape(manifest.get('label','v5 Epoche 12'))
    lines=['<!doctype html><html lang="de"><meta charset="utf-8"><meta http-equiv="refresh" content="30"><title>'+label+': Online-Lauf</title>',
           '<style>body{font:16px system-ui;margin:32px;max-width:1100px}p{line-height:1.55}a{color:#175b91}</style>',
           '<h1>'+label+': Durchlaufzeit-Policy mit CRN-Ziehungen</h1>',
           '<p>Status: <b>'+html.escape(status['status'])+'</b>; Stand '+html.escape(now())+'.</p>',
           f"<p>{manifest['cases']} bewertete Fälle, Seed {manifest['seed']}; {manifest['warmup']} Einlauf- und {manifest['cooldown']} Auslauffälle. "
           f"Ein gemeinsames S-Learner-Modell, je {manifest['samples_per_action']} Ziehungen/Aktion, keyed_noise/CRN. "
           f"{manifest.get('workers',1)} CPU-Prozesse für die Aktionsbewertung. Nachlegen nur beim ersten Besuch.</p>"]
    if bank:lines+=['<p>Bank-Vergleich fertig: mittlere Durchlaufzeit <b>'+f"{bank['mean_cycle_days']:.3f} Tage</b>, vollständig konform {bank['conformant_pct']:.1f} %.</p>"]
    if progress:
        lines+=['<p>Policy: '+str(progress['policy_decisions'])+' bewertete Entscheidungen; '+str(progress['distinct_cases_seen'])+
                ' verschiedene Fälle bisher an mindestens einem Entscheidungspunkt gesehen. Das ist keine Zahl abgeschlossener Fälle.</p>']
    if status.get('error'):lines+=['<p>'+html.escape(status['error'])+'</p>']
    progress_link=' · <a href="slearner/progress.json">Policy-Fortschritt</a>' if (out/'slearner/progress.json').exists() else ''
    lines+=['<p>Nach Abschluss erscheinen hier automatisch der gepaarte Vergleich, Durchlaufzeit und Conformance sowie die Entscheidungen je Kontextgruppe.</p>',
            '<p><a href="status.json">Status</a>'+progress_link+' · <a href="manifest.json">Versuchsaufbau</a></p></html>']
    temp=out/'auswertung.html.tmp';temp.write_text('\n'.join(lines));os.replace(temp,out/'auswertung.html')


def prepare(args):
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'matplotlib').mkdir()
    meta=json.loads((args.checkpoint/'snapshot.json').read_text())
    assert int(meta['epoch'])>=1,meta
    for name,value in meta['sha256'].items():assert sha(args.checkpoint/name)==value,name
    for name in ('catalog.yaml','effekte_v5.yaml'):shutil.copyfile(BASE/name,args.out/name)
    sources=[Path(__file__),ROOT/'prescriptive/estimators/psp_model.py',
             ROOT/'prescriptive/estimators/grouped_dropout.py',
             ROOT/'prescriptive/policies/ev_policy/psp_policy.py',ENGINE/'kuenstliche_effekte/__init__.py',
             ENGINE/'simulation/case_engine_lifecycle_aware.py',ENGINE/'simulation/dataset_simulator.py']
    if args.workers>1:sources.append(ROOT/'prescriptive/scripts/parallel_psp_sampling.py')
    manifest={'created':now(),'status':'prepared','epoch':int(meta['epoch']),'label':args.label,'checkpoint':str(args.checkpoint),
              'checkpoint_snapshot':meta,'cases':args.cases,'warmup':args.warmup,'cooldown':args.cooldown,
              'seed':args.seed,'samples_per_action':args.draws,'model_family':'S-Learner: ein gemeinsames PSP für alle Aktionen',
              'objective':'negative_cycle_days','selection':'argmax des erwarteten Outcomes, entsprechend kürzeste erwartete Durchlaufzeit',
              'value_source':'suffix','option_as':'encoder','keyed_noise':True,
              'first_only':['angebot_nachlegen'],'employee_interventions':False,
              'first_only_enforcement':'Tatsächliche Policy-Aufrufe je Fall und Punkt; unabhängig vom Eventlog',
              'extra_transition_masks':False,'adaptive_sampling':False,'new_training':False,
              'sampling_device':'cpu','arms':['bank','slearner'],
              'workers':args.workers,'draw_splits':args.draw_splits,
              'parallelism':'Aktionen und Ziehungsblöcke derselben Entscheidung; eine gemeinsame Simulatorwelt',
              'reference_run':str(args.reference_run.resolve()) if args.reference_run else None,
              'config_sha256':{n:sha(args.out/n) for n in ('catalog.yaml','effekte_v5.yaml')},
              'sampling_design':meta.get('sampling_design'),
              'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in sources},
              'interpretation':'Explorativer einzelner Simulatorseed. Ein greedy Policy-Schritt mit gelernten RCT-Fortsetzungen; keine iterative Neuschätzung.'}
    write(args.out/'manifest.json',manifest)
    for path in sources:
        target=args.out/'source_snapshot'/path.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
    write(args.out/'status.json',{'updated':now(),'status':'prepared','completed_arms':[]})
    live_page(args.out)
    return manifest


def policy(checkpoint,seed,draws,out,workers=3,draw_splits=1):
    import numpy as np
    import pandas as pd
    import torch
    from prescriptive.estimators.psp_model import PSPModel
    from prescriptive.policies.ev_policy.psp_policy import PSPPolicy
    from prescriptive.scripts.evaluate_v5_checkpoint import context

    class AuditedPolicy(PSPPolicy):
        def __init__(self):
            self.model=PSPModel.load_checkpoint(str(checkpoint))
            assert type(self.model) is PSPModel,'Erwartet ein gemeinsames PSP, keine Arm-Hülle'
            self.model.set_threads(1)
            self.model.params['keyed_noise']=True
            self.model.params['option_as']='encoder'
            self.model.samples_per_option=draws
            self.model.value_from='suffix'
            assert self.model._outcome_kind()=='negative_cycle_days'
            assert not self.model.params.get('sampling_control')
            assert not getattr(self.model,'transition_rules',None)
            assert not getattr(self.model,'work_state_constraints',False)
            assert not getattr(self.model,'option_gap_distributions',None)
            assert len(self.model.points)==5 and all(p.kind=='control_flow' for p in self.model.points.values())
            self.first_only={'angebot_nachlegen'}
            self.visit_counter=ProcessVisitCounter(self.first_only)
            self.rng=np.random.default_rng(seed)
            torch.manual_seed(seed)
            self.audit=[];self.sample_audit=[];self._scores=None;self.calls=0
            self.parallel_sampler=None
            if workers>1:
                from prescriptive.scripts.parallel_psp_sampling import ParallelOutcomeSampler
                self.parallel_sampler=ParallelOutcomeSampler(checkpoint,out.parent/'catalog.yaml',workers=workers,draw_splits=draw_splits)
                def original(point,events,options,at,n=None):
                    return self.parallel_sampler(point,events,options,at,n or self.model.samples_per_option)
            else:original=self.model.outcome_samples
            def sample(*a,**kw):
                self._scores=original(*a,**kw)
                assert self._scores.shape[1]==draws
                assert np.isfinite(self._scores).all()
                return self._scores
            self.model.outcome_samples=sample

        def close(self):
            if self.parallel_sampler is not None:self.parallel_sampler.close()

        def choose(self,point,case,options,time_value,engine):
            self._scores=None
            visit,repeated=self.visit_counter.enter(point,case.case_id)
            if repeated:return None
            start=time.monotonic()
            chosen=super().choose(point,case,options,time_value,engine)
            if self._scores is not None:
                scores=self._scores
                values=scores.mean(axis=1)
                assert chosen in options and np.isclose(values[options.index(chosen)],values.max())
                age=(time_value-pd.Timestamp(case.prefix[0]['time:timestamp']).timestamp())/86400
                best=np.argsort(values)[-2:]
                diff=scores[best[-1]]-scores[best[-2]]
                row={'case':case.case_id,'point':point.name,'visit':visit,'time':time_value,'age_days':age,
                     'context':context(point.name,case.prefix[0],age),
                     'options':list(options),'choice':chosen,'samples_per_action':draws,'keyed_noise':True,
                     'predicted_total_days':(-values).tolist(),
                     'best_minus_second_gain_days':float(values[best[-1]]-values[best[-2]]),
                     'paired_mc_se_days':float(diff.std(ddof=1)/np.sqrt(draws)),
                     'workers':workers,'elapsed_seconds':time.monotonic()-start}
                if self.model.params.get('fixed_dropout_masks'):
                    from prescriptive.estimators.grouped_dropout import mask_groups, statistics_json
                    groups=mask_groups(self.model)
                    action_stats=statistics_json(-scores,groups)
                    contrast_stats=statistics_json(diff,groups)
                    row.update(mask_groups=groups,draws_per_mask=draws//groups,
                        uncertainty_by_action=action_stats,uncertainty_best_vs_second=contrast_stats,
                        paired_mc_se_days=contrast_stats['mc_se_mean'],
                        conditional_process_mc_se_days=contrast_stats['conditional_process_mc_se'],
                        sample_array_key=f'decision_{len(self.sample_audit):06d}')
                    self.sample_audit.append(-scores.copy())
                self.audit.append(row);self.calls+=1
                if self.calls%10==0:
                    pd.DataFrame(self.audit).to_pickle(out/'decisions_partial.pkl')
                    progress={'updated':now(),'policy_decisions':self.calls,
                         'distinct_cases_seen':len({r['case'] for r in self.audit}),
                         'last_point':point.name,'last_case':case.case_id,'last_decision_seconds':row['elapsed_seconds']}
                    write(out/'progress.json',progress)
                    live_page(out.parent,progress)
                    print(f'POLICY {self.calls} Entscheidungen, {len({r["case"] for r in self.audit})} Fälle gesehen, letzte {row["elapsed_seconds"]:.2f}s',flush=True)
            return chosen

        def _repeated(self,point,prefix):
            # Die besuchsbasierte Schranke in choose ersetzt das Zählen manipulierbarer Logeinträge.
            return False
    return AuditedPolicy()


def run_arm(args):
    setup(args.out)
    import numpy as np
    import pandas as pd
    import torch
    torch.set_num_threads(1)
    from prescriptive.helpers.datasets import load_dataset
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator,is_trained,model_folder
    import kuenstliche_effekte as ke
    from prescriptive.policies.konformanz_policy import abweichungen,projektion_events
    from interventions.work_state import WorkState
    assert is_trained(model_folder('bpic17')),'Vortrainierter Simulator fehlt'
    manifest=json.loads((args.out/'manifest.json').read_text())
    folder=args.out/args.arm;folder.mkdir(exist_ok=False)
    started=time.monotonic()
    raw,_,_=load_dataset('bpic17')
    sim=Simulator('bpic17',preprocess('bpic17',raw,verbose=False));del raw
    assert len(sim.points)==5 and all(p.kind=='control_flow' for p in sim.points)
    ke.aktivieren(ke.laden(args.out/'effekte_v5.yaml'))
    chosen_policy=policy(args.checkpoint,args.seed,args.draws,folder,args.workers,args.draw_splits) if args.arm=='slearner' else None
    print(f'START {args.arm}: {args.cases} bewertete Fälle, {args.draws} Ziehungen/Aktion, Seed {args.seed}; {sim}',flush=True)
    def observe(timestamp,engine):
        write(folder/'simulation_progress.json',{'updated':now(),'events':len(engine.events),'active_cases':len(engine.cases),
              'elapsed_seconds':time.monotonic()-started,'simulated_time':timestamp})
        print(f'SIM {args.arm}: {len(engine.events)} Events, {len(engine.cases)} aktive Fälle, {time.monotonic()-started:.1f}s',flush=True)
    total=args.warmup+args.cases+args.cooldown
    try:
        events,choices=sim.run(total,policy=chosen_policy,window=(args.warmup,args.warmup+args.cases),seed=args.seed,
                               observer=observe,observe_hours=24*7)
    finally:
        if chosen_policy is not None:chosen_policy.close()
    numbers=events['case:concept:name'].astype(str).str.rsplit('_',n=1).str[-1].astype(int)
    scored=events[numbers.ge(args.warmup)&numbers.lt(args.warmup+args.cases)].copy()
    assert scored['case:concept:name'].nunique()==args.cases
    truncated=set(str(c) for c in ke.LETZTE_ENGINE.truncated_cases)
    rows=[]
    for case,part in scored.groupby('case:concept:name',sort=True):
        records=part.to_dict('records');first,last=part['time:timestamp'].min(),part['time:timestamp'].max()
        costs=abweichungen(projektion_events(records))
        rows.append({'case':case,'start':first,'end':last,'cycle_days':(last-first).total_seconds()/86400,
                     'events':len(part),'conformance_deviations':costs,'conformant':costs==0,
                     'business_end':WorkState.from_events(records).business_end,'truncated':str(case) in truncated,
                     **{k:records[0].get(k) for k in ('case:RequestedAmount','case:LoanGoal','case:ApplicationType')}})
    cases=pd.DataFrame(rows)
    cases.to_csv(folder/'cases.csv',index=False)
    scored.to_pickle(folder/'events.pkl');choices.to_pickle(folder/'choices.pkl')
    pd.DataFrame(ke.LETZTE_ENGINE.effect_log).to_pickle(folder/'effects.pkl')
    if chosen_policy is not None:
        audit=pd.DataFrame(chosen_policy.audit);audit.to_pickle(folder/'decisions.pkl');audit.to_json(folder/'decisions.json',orient='records',force_ascii=False)
        if chosen_policy.sample_audit:
            np.savez_compressed(folder/'outcome_samples.npz',
                **{f'decision_{i:06d}':values for i,values in enumerate(chosen_policy.sample_audit)})
        assert not audit.empty and set(audit.samples_per_action)=={args.draws}
        assert all('Mitarbeiter' not in p for p in audit.point)
        repeats=audit[audit.point=='channel+angebot_nachlegen'].groupby('case').size()
        assert (repeats<=1).all(),'Nachlegen wurde wiederholt gesteuert'
    result={'arm':args.arm,'completed':now(),'cases':len(cases),'seed':args.seed,
            'mean_cycle_days':float(cases.cycle_days.mean()),'median_cycle_days':float(cases.cycle_days.median()),
            'p90_cycle_days':float(cases.cycle_days.quantile(.9)),'mean_events':float(cases.events.mean()),
            'mean_conformance_deviations':float(cases.conformance_deviations.mean()),
            'conformant_pct':float(100*cases.conformant.mean()),'business_end_pct':float(100*cases.business_end.mean()),
            'scored_truncated_cases':int(cases.truncated.sum()),'all_truncated_cases':len(truncated),
            'policy_decisions':len(chosen_policy.audit) if chosen_policy else 0,
            'sampling_fallbacks':int(getattr(chosen_policy,'sampling_fallbacks',0)) if chosen_policy else 0,
            'workers':args.workers if chosen_policy else 0,
            'elapsed_seconds':time.monotonic()-started}
    for name,digest in manifest['config_sha256'].items():assert sha(args.out/name)==digest
    for name,digest in manifest['checkpoint_snapshot']['sha256'].items():assert sha(args.checkpoint/name)==digest
    write(folder/'result.json',result)
    print('COMPLETE',json.dumps(result,ensure_ascii=False),flush=True)


def compare_serial_reference(out,reference):
    import pandas as pd
    old=json.loads((reference/'manifest.json').read_text())
    new=json.loads((out/'manifest.json').read_text())
    for key in ('epoch','cases','warmup','cooldown','seed','samples_per_action','keyed_noise','first_only','config_sha256'):
        assert old[key]==new[key],f'Abweichender Versuchsaufbau: {key}'
    assert old['checkpoint_snapshot']['sha256']==new['checkpoint_snapshot']['sha256']
    comparisons=[]
    for arm in ('bank','slearner'):
        for name in ('events.pkl','choices.pkl'):
            pd.testing.assert_frame_equal(pd.read_pickle(reference/arm/name),pd.read_pickle(out/arm/name),check_exact=True)
            comparisons.append(f'{arm}/{name}')
        pd.testing.assert_frame_equal(pd.read_csv(reference/arm/'cases.csv'),pd.read_csv(out/arm/'cases.csv'),check_exact=True)
        comparisons.append(f'{arm}/cases.csv')
    a=pd.read_pickle(reference/'slearner/decisions.pkl')
    b=pd.read_pickle(out/'slearner/decisions.pkl')
    fields=[c for c in a if c not in ('elapsed_seconds','workers')]
    pd.testing.assert_frame_equal(a[fields],b[fields],check_exact=True)
    comparisons.append('slearner/decisions.pkl (alle Prognosen, Standardfehler, Optionen und Wahlen; Laufzeiten ausgenommen)')
    before=json.loads((reference/'slearner/result.json').read_text())['elapsed_seconds']
    after=json.loads((out/'slearner/result.json').read_text())['elapsed_seconds']
    result={'reference_run':str(reference),'verified':now(),'case_events_choices_and_audit_identical':True,
            'compared':comparisons,'serial_seconds':before,'parallel_seconds':after,'wall_time_speedup':before/after,
            'scope':'Vollständiger Online-Vergleich dieser Fallgruppe; Rohsamples wurden separat im Prefix-Benchmark auf Gleichheit geprüft.'}
    write(out/'serial_reference_comparison.json',result)
    return result


def report(out):
    import numpy as np
    import pandas as pd
    manifest=json.loads((out/'manifest.json').read_text())
    results={a:json.loads((out/a/'result.json').read_text()) for a in ('bank','slearner')}
    bank=pd.read_csv(out/'bank/cases.csv');model=pd.read_csv(out/'slearner/cases.csv')
    paired=bank.merge(model,on='case',suffixes=('_bank','_slearner'),validate='1:1')
    assert len(paired)==manifest['cases']
    for col in ('start','case:RequestedAmount','case:LoanGoal','case:ApplicationType'):
        assert paired[col+'_bank'].fillna('').equals(paired[col+'_slearner'].fillna('')),col
    paired['gain_days']=paired.cycle_days_bank-paired.cycle_days_slearner
    paired.to_csv(out/'paired_cases.csv',index=False)
    metrics=[]
    for label,key in [('Durchlaufzeit Mittel (Tage)','mean_cycle_days'),('Durchlaufzeit Median (Tage)','median_cycle_days'),
                      ('Durchlaufzeit P90 (Tage)','p90_cycle_days'),('Events je Fall','mean_events'),
                      ('Alignment-Abweichungen je Fall','mean_conformance_deviations'),('Vollständig konform (%)','conformant_pct'),
                      ('Fachlich abgeschlossen (%)','business_end_pct'),('Abgeschnittene bewertete Fälle','scored_truncated_cases')]:
        x,y=results['bank'][key],results['slearner'][key]
        metrics.append({'Kennzahl':label,'Bank':x,manifest.get('label','S-Learner Epoche 12'):y,'Delta Policy − Bank':y-x})
    frame=pd.DataFrame(metrics);frame.to_csv(out/'comparison.csv',index=False,encoding='utf-8-sig')
    gain=float(paired.gain_days.mean())
    result={'completed':now(),'epoch':manifest['epoch'],'label':manifest.get('label','v5 Epoche 12'),'cases':len(paired),'seed':manifest['seed'],'samples_per_action':manifest['samples_per_action'],
            'workers':manifest.get('workers',1),
            'keyed_noise':True,'gain_days_bank_minus_policy':gain,
            'descriptive_paired_case_se_days':float(paired.gain_days.std(ddof=1)/np.sqrt(len(paired))),
            'relative_mean_cycle_reduction_pct':float(100*gain/results['bank']['mean_cycle_days']),
            'paired_case_attributes_and_arrivals_verified':True,'results':results,'metrics':metrics,
            'limitation':'Ein Simulatorseed; Fälle teilen Ressourcen, daher keine unabhängigen Wiederholungen und kein Seed-Konfidenzintervall. Kein Vergleich CRN an/aus.'}
    if results['slearner'].get('protocol_issues'):
        result['protocol_valid']=False
        result['protocol_issues']=results['slearner']['protocol_issues']
        result['limitation']+=' Protokollabweichung: '+ '; '.join(result['protocol_issues'])+' Dieser Durchlauf ist diagnostisch; der vorgesehene Vergleich benötigt eine Wiederholung.'
    if manifest.get('reference_run'):
        result['serial_reference_comparison']=compare_serial_reference(out,Path(manifest['reference_run']))
    write(out/'summary.json',result)
    audit=pd.read_pickle(out/'slearner/decisions.pkl')
    point_rows=audit.groupby(['point','context','choice']).size().rename('Entscheidungen').reset_index()
    point_rows.to_csv(out/'choices_by_context.csv',index=False,encoding='utf-8-sig')
    page=['<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(manifest.get('label','v5 Epoche 12'))+': Durchlaufzeit-Policy</title>',
          '<style>body{font:15px system-ui;margin:30px;color:#192c40;max-width:1450px}p{line-height:1.55;max-width:1100px}table{border-collapse:collapse;font-size:13px}th,td{border:1px solid #d5dee8;padding:9px;text-align:left}th{background:#e8eef5}.note{background:#fff3dc;padding:14px}</style>',
          '<h1>'+html.escape(manifest.get('label','v5 Epoche 12'))+': S-Learner-Policy für Durchlaufzeit</h1>',
          '<p>'+html.escape(result['completed'])+f" · {len(paired)} bewertete Fälle, Seed {manifest['seed']}, je {manifest['samples_per_action']} Ziehungen/Aktion, keyed_noise/CRN. "
          f"{manifest['warmup']} Einlauf- und {manifest['cooldown']} Auslauffälle. Gemeinsames PSP-Modell; kürzeste erwartete Durchlaufzeit gewinnt. Nachlegen nur beim ersten Besuch, übrige Prozesspunkte auch bei Wiederholung. Mitarbeiterwahl gemäß Bank.</p>",
          f"<p>Aktionsbewertung mit {manifest.get('workers',1)} CPU-Prozessen; eine gemeinsame Simulatorwelt.</p>",
          '<p><b>Mittlerer Zeitgewinn gegenüber Bank: '+f'{gain:+.3f} Tage ({result["relative_mean_cycle_reduction_pct"]:+.1f} % kürzere mittlere Durchlaufzeit).</b></p>',
          '<p class="note">'+html.escape(result['limitation'])+' Ein positiver Zeitgewinn bedeutet kürzere Fälle unter der Policy. Abgeschnittene Fälle können die Durchlaufzeit verzerren; siehe separate Zeile. Keine nachträglichen Übergangsmasken, Kalibrierung oder neues Training. Die gelernten Fortsetzungen stammen aus dem RCT-Datensatz und werden nicht iterativ mit der neuen Policy nachtrainiert.</p>',
          frame.round(4).to_html(index=False),'<h2>Wahlen je Kontextgruppe</h2>',point_rows.to_html(index=False),
          '<p><a href="summary.json">Zusammenfassung</a> · <a href="comparison.csv">Kennzahlen CSV</a> · <a href="paired_cases.csv">Gepaarte Fälle</a> · <a href="choices_by_context.csv">Wahlen nach Kontext</a> · <a href="slearner/decisions.json">Einzelentscheidungen mit Prognosen</a> · <a href="manifest.json">Versuchsaufbau und Quellen</a></p></html>']
    if manifest.get('sampling_design'):
        page.insert(-1,'<p><b>Gruppierte Dropout-Ziehungen:</b> '+html.escape(json.dumps(manifest['sampling_design'],ensure_ascii=False))+
            '. Die Aktionskontrast-MC-Standardfehler beruhen auf den unabhängigen Maskengruppen. '
            'Aleatorische und MC-Dropout-epistemische Varianzschätzungen je Aktion sowie die Rohwerte '
            'stehen in den Entscheidungsdateien und <a href="slearner/outcome_samples.npz">outcome_samples.npz</a>. '
            'Negative, um inneres MC-Rauschen bereinigte epistemische Schätzungen werden roh ausgewiesen; für Standardabweichungen auf null begrenzt. '
            'Diese Größen sind nicht als kalibrierte Konfidenzintervalle für wahre Prozesseffekte zu lesen.</p>')
    if result.get('serial_reference_comparison'):
        c=result['serial_reference_comparison']
        page.insert(-1,'<p><b>Serieller Referenzlauf vollständig reproduziert:</b> Fallereignisse, Wahlen, Fallkennzahlen und Prognosen einschließlich Standardfehler stimmen exakt überein. '
                    f"Laufzeit {c['serial_seconds']/60:.2f} → {c['parallel_seconds']/60:.2f} Minuten, Faktor {c['wall_time_speedup']:.2f}. "
                    '<a href="serial_reference_comparison.json">Vergleichsprotokoll</a></p>')
    (out/'auswertung.html').write_text('\n'.join(page))
    write(out/'status.json',{'updated':now(),'status':'completed','completed_arms':['bank','slearner'],'summary':'summary.json'})
    print('REPORT',json.dumps(result,ensure_ascii=False),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('all','arm','report'),default='all')
    p.add_argument('--arm',choices=('bank','slearner'))
    p.add_argument('--checkpoint',type=Path,default=DEFAULT_CHECKPOINT)
    p.add_argument('--label',default='v5 Epoche 12',help='Name des gespeicherten Modells bzw. Vergleichslaufs')
    p.add_argument('--out',type=Path,default=DEFAULT_OUT)
    p.add_argument('--cases',type=int,default=200)
    p.add_argument('--warmup',type=int,default=700)
    p.add_argument('--cooldown',type=int,default=1300)
    p.add_argument('--draws',type=int,default=300)
    p.add_argument('--seed',type=int,default=0)
    p.add_argument('--workers',type=int,default=3,
                   help='Persistente CPU-Prozesse für die parallele Bewertung der Aktionen; 1 = serielle Referenz')
    p.add_argument('--draw-splits',type=int,default=1,
                   help='Ziehungsblöcke je Aktion für feste gruppierte Dropout-Masken; globale Masken-/CRN-Indizes bleiben erhalten')
    p.add_argument('--reference-run',type=Path,
                   help='Nach Abschluss alle Ereignisse, Wahlen und Prognosen exakt mit diesem seriellen Lauf vergleichen')
    a=p.parse_args();a.out=a.out.resolve();a.checkpoint=a.checkpoint.resolve()
    if a.cases<1 or a.warmup<0 or a.cooldown<0 or a.draws<2 or a.workers<1 or a.draw_splits<1:p.error('Ungültige Fall-/Ziehungs-/Prozesszahlen')
    if a.mode=='arm':run_arm(a);return
    if a.mode=='report':report(a.out);return
    prepare(a)
    completed=[]
    try:
        for arm in ('bank','slearner'):
            write(a.out/'status.json',{'updated':now(),'status':'running','current_arm':arm,'completed_arms':completed,'pid':os.getpid()})
            live_page(a.out)
            command=[sys.executable,'-u',str(Path(__file__).resolve()),'--mode','arm','--arm',arm,'--checkpoint',str(a.checkpoint),
                     '--out',str(a.out),'--cases',str(a.cases),'--warmup',str(a.warmup),'--cooldown',str(a.cooldown),
                     '--draws',str(a.draws),'--seed',str(a.seed),'--workers',str(a.workers),'--draw-splits',str(a.draw_splits)]
            with (a.out/f'{arm}.log').open('w') as log:
                subprocess.run(command,cwd=ENGINE,env=environment(a.out),stdout=log,stderr=subprocess.STDOUT,check=True)
            completed.append(arm)
        report(a.out)
    except BaseException as e:
        write(a.out/'status.json',{'updated':now(),'status':'failed','completed_arms':completed,'error':str(e)})
        live_page(a.out)
        raise


if __name__=='__main__':main()
