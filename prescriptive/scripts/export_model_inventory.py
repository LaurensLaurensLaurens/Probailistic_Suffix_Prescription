"""Ergänzt die Modellinventur und exportiert HTML, Excel, CSV und vollständiges JSON."""
import ast
from collections import Counter, defaultdict
from datetime import datetime
import html
import json
import math
import os
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from prescriptive.scripts.build_model_inventory import OUT, rel, json_file, classify, describe_data, parse_training_log
from prescriptive.scripts.model_measure_evidence import build_measure_evidence, effect_metric_rows
import pandas as pd


def dump(value):
    return json.dumps(value,ensure_ascii=False,default=str)


def family_features(p):
    names={'counters':'Aktivitäts-/Lifecycle-Zähler','clocks':'Uhren je Token','time_on_event':'Zeit bedingt auf aktuelles Event',
           'log_gaps':'logarithmische Abstände','gap_classes':'zusätzliche Zeitklasse im Decoder',
           'gap_condition_on_event':'Zeitklasse bedingt auf aktuelles Event','gap_tokens':'Event+Zeitklasse als Token',
           'gap_class_head':'Zeitklassen im separaten Zeitdecoder','remaining_head':'Restzeit-Hilfskopf',
           'static_in_decoder':'Statik direkt im Eventdecoder','time_static':'Statik direkt im Zeitdecoder',
           'static_only':'nur Statik-Abbildung trainiert','route_gradients':'getrennte Gradienten',
           'head_only':'nur Zeitköpfe trainiert','only_points':'nur Wahlpunkt-Trainingsproben',
           'only_points_validation':'Validierung nur an Wahlpunkten','decoder_context':'Encoder-Kontext im Decoder'}
    result=[name for flag,name in names.items() if p.get(flag)]
    for key,label in [('two_decoders','Zwei Decoder / Encodermodus'),('beta_nll','β-NLL'),('input_dropout','Eingabe-Dropout Event'),
                      ('time_input_dropout','Eingabe-Dropout Zeit'),('static_interaction','Statik-Interaktion'),
                      ('time_static_interaction','Zeit-Statik-Interaktion'),('sequence_loss','Suffix-Verlust'),
                      ('time_event_head','Zeitkopf je Event'),('task_weights','feste Aufgabengewichte'),('step_weights','Schrittgewichte')]:
        value=p.get(key)
        if value is not None and value is not False:result.append(f'{label}: {dump(value)}')
    return '; '.join(result) or 'Basis; Details in den gespeicherten Parametern'


def tf_description(p):
    if p.get('tf_step') is not None:
        return f"Ep. 1–{p.get('tf_hold_epochs',1)}: 1; danach −{p['tf_step']} je Epoche bis 0"
    if p.get('teacher_forcing')==1:return 'konstant 1'
    if p.get('teacher_forcing') is not None:return f"TF-Untergrenze {p['teacher_forcing']}; beobachtete Quoten siehe Verlustkurve"
    return 'historischer Standardplan; beobachtete Quoten siehe Verlustkurve' if p.get('epochs') else 'nicht protokolliert'


def outcome_source(m):
    t=m.get('trained_on') or {}
    if t.get('log'):return rel(t['log'])
    if t.get('echter Log')=='bpic17':return 'eventlog/eventlog.xes.gz (echter BPIC17)'
    if t.get('rct'):
        folder=t['rct'];name=Path(m['path']).stem
        if folder=='rct_bpic17_channel_delta50':
            if 'PSP_lr1e4' in name or 'PSP_w3' in name:return f'prescriptive/data/{folder}_AllePunkte/log.pkl'
            for suffix in ['AllePunkte','Last05','W_Call_after_offers_resume','W_Call_incomplete_resume','W_Complete_resume','W_Validate_resume','W_Call_incomplete','W_Complete','W_Handle_leads','W_Validate','30k']:
                if name.endswith('_'+suffix):return f'prescriptive/data/{folder}_{suffix}/log.pkl'
            if t.get('cases')==100000:return f'prescriptive/data/{folder}_AllePunkte/log.pkl'
            if t.get('cases')==30000:return f'prescriptive/data/{folder}_30k/log.pkl'
        return f'prescriptive/data/{folder}/log.pkl'
    return None


def metadata_updates(inventory):
    runs={r['id']:r for r in inventory['runs']};artifacts=inventory['artifacts']
    amap={a['path']:a for a in artifacts}
    # Gesicherte vollständige Metadaten kleiner Modelle und historischer PSPs.
    for m in json_file(OUT/'outcome_models.json',[]):
        a=amap.get(m['path'])
        if not a:continue
        if not a.get('run_id'):
            parent=Path(a['path']).parent
            a['run_id']=('event_costs/'+(parent.parent.name if parent.name=='models' else parent.name)+'/' if 'ev_policy_event_costs/' in a['path'] else '')+Path(a['path']).stem
        tag=a['run_id']
        if tag not in runs:
            runs[tag]={'id':tag,'family':classify(tag,m.get('params'),m.get('class','')),
                       'model_type':m.get('class','').split('.')[-1],'params_training':{},'sources':[m['path']],
                       'status':'Gespeichertes trainiertes Modell','loss_curve':[],'artifact_paths':[m['path']]}
        r=runs[tag];r['full_model_metadata']=m;r['dataset']=m.get('dataset',r.get('dataset'));r['seed']=m.get('seed',r.get('seed'))
        r['trained_on']=m.get('trained_on');r['point_names']=m.get('point_names',r.get('point_names',[]))
        r['test_cases']=m.get('test_cases',r.get('test_cases'))
        r['outcome']=(m.get('trained_on') or {}).get('outcome')
        if m.get('objective'):r['outcome']=m['objective']
        r['learner']=m.get('learner');r['gamma']=m.get('gamma') or (m.get('trained_on') or {}).get('gamma')
        if m.get('params'):r['params_saved']=m['params']
        source=outcome_source(m)
        if source:r['dataset_path']=source
        meta=m.get('trained_on') or {}
        if 'echter Log' in meta:
            r['train_pool_cases']=meta.get('cases');r['data_total_cases']=31509 if r['dataset']=='bpic17' else None
        elif 'rct' in meta:
            r['data_total_cases']=meta.get('cases')
            if meta.get('cases') is not None:r['train_pool_cases']=meta['cases']-(r.get('test_cases') or 0)
        s=m.get('summary') or {}
        r['fit_summary']=s
        if 'alle Prefixe' in s:
            summary=s['alle Prefixe']
            r.update(train_cases=summary.get('Trainingsfälle'),validation_cases=summary.get('Validierungsfälle'),
                     case_counts_evidence='Vollständig geladene historische Modellmetadaten',
                     done_epochs=summary.get('Epochen'),val_best=summary.get('bester Validierungsverlust'),
                     val_last=summary.get('Validierungsverlust letzte Epoche'))
            r['status']='Trainierter Modellstand mit gespeicherter Zusammenfassung'
        arch=m.get('neural_architecture') or {}
        if arch:r.update(hidden=arch.get('hidden_size'),layers=arch.get('num_layers'),dropout=arch.get('dropout'))
    # Manifeste und explizite Abbruch-/Laufstatus haben Vorrang vor Vermutungen.
    for pattern in ['*manifest*.json','lauf.json','status.json']:
        for path in (ROOT/'prescriptive/scripts/results_100k').rglob(pattern):
            if path.stat().st_size>500000:continue
            data=json_file(path)
            if not isinstance(data,dict):continue
            r=None
            model_path=data.get('model') or data.get('final_model')
            if isinstance(model_path,str):
                a=amap.get(rel(model_path));r=runs.get(a.get('run_id')) if a else None
                if r is None:
                    tag=Path(model_path).stem.removeprefix('psp_model_durchlaufzeit_').removeprefix('psp_model_')
                    r=runs.get(tag)
            for check in [data.get('checkpoints'),data.get('checkpoint'),(data.get('params_before_fit') or {}).get('checkpoints')]:
                if r or not isinstance(check,str):continue
                check=Path(check);tag=(check.parent if check.suffix else check).name.removeprefix('psp_training_')
                r=runs.get(tag)
            if not r:continue
            r.setdefault('manifest_sources',[]).append(rel(path))
            if isinstance(data.get('params_before_fit'),dict):r.setdefault('params_saved',data['params_before_fit'])
            for field,keys in [('train_cases',['training_cases','expected_training_cases']),('validation_cases',['validation_cases','expected_validation_cases']),
                               ('test_cases',['held_out_cases','expected_test_cases']),('planned_epochs',['epochs'])]:
                for key in keys:
                    if data.get(key) is not None:
                        r[field]=data[key];break
            if data.get('epochs_completed') is not None:r['done_epochs']=data['epochs_completed']
            if data.get('epochs_logged') is not None and r.get('done_epochs') is None:r['done_epochs']=data['epochs_logged']
            if data.get('status') in ('interrupted','stopped','stopped_for_v5','stopped_for_tf_schedule_change','failed','aborted'):
                r['status']='Abgebrochen / gestoppt laut Statusdatei';r['stop_reason']=data.get('stop_reason') or data.get('error')
            if data.get('started') or data.get('started_at'):r['started']=data.get('started') or data.get('started_at')
            if data.get('data'):r['dataset_path']=rel(data['data'])
            if data.get('dataset') and data.get('cases'):r['data_total_cases']=data['cases']
            r.setdefault('manifest_details',[]).append({'source':rel(path),**{k:v for k,v in data.items() if k not in ('source_sha256',)}})
    # Spezieller historischer RCT-D-Lauf: vollständige Datenerzeugungsprüfung.
    tag='rct_s60_klassen_tf1_option_encoder_20261114'
    if tag in runs:
        p=ROOT/'prescriptive/scripts/results_100k/d_rct_tf1_training_20261114/data_validation.json';v=json_file(p,{})
        runs[tag].update(dataset_path=rel(v.get('selected_log','')),data_total_cases=v.get('selected_cases'),test_cases=v.get('test_cases'),
                         train_pool_cases=v.get('training_validation_pool'),data_description='BPIC17 Simulator-RCT historisch: 31.509 ausgewählt; δ=0,5 Bank/Zufall auf Fallebene')
        runs[tag].setdefault('sources',[]).append(rel(p))
    # Frühere Läufe aus dem generischen CLI: genaue Modell-Zieldatei im Log.
    for path in (ROOT/'prescriptive/data').glob('*.log'):
        if path.stat().st_size>30_000_000:continue
        text=path.read_text(errors='replace')
        if 'psp: gespeichert in ' not in text:continue
        options={}
        for line in text.splitlines():
            if line.startswith('Optionen: {'):
                try:options=ast.literal_eval(line[len('Optionen: '):])
                except (ValueError,SyntaxError):pass
                break
        for saved in re.findall(r'psp: gespeichert in ([^\n]+\.pkl)',text):
            a=amap.get(rel(saved));r=runs.get(a.get('run_id')) if a else None
            if not r:continue
            p=r.get('params_saved') or {}
            if options and (options.get('psp_epochs')!=p.get('epochs') or options.get('psp_point_weight',1)!=p.get('point_weight',1)):continue
            r.setdefault('sources',[]).append(rel(path));r['legacy_cli_options']=options
            if options.get('delta') is not None:r['rct_delta']=options['delta']
            if r.get('dataset_path') is None and r.get('dataset'):
                r['dataset_path']=f"Simulator-RCT {r['dataset']}; Quelle {rel(path)}"
            if r.get('hidden') is None:
                for field,pat,cast in [('hidden',r'LSTM cells and FC hidden size:\s*(\d+)',int),('layers',r'Number of LSTM layer:\s*(\d+)',int),('dropout',r'Dropout rate:\s*([\d.]+)',float)]:
                    m=re.search(pat,text)
                    if m:r[field]=cast(m.group(1))
    # Quellen vom Warmstart nur für fehlende Rauchtest-Daten, ausdrücklich als Herleitung.
    for r in runs.values():
        p=r.get('params_saved') or r.get('params_training') or {}
        if not r.get('dataset_path') and p.get('init_from'):
            a=amap.get(rel(p['init_from']));base=runs.get(a.get('run_id')) if a else None
            if base and base.get('dataset_path'):
                r['dataset_path']=base['dataset_path'];r['dataset_source_note']='Aus dem Basislauf hergeleitet; Rauchtest-Log nennt keine eigene Datenquelle'
        if not r.get('data_description') or r.get('data_description') in ('bpic17','repair','bpic19','Nicht eindeutig belegt'):
            r['data_description']=describe_data(r.get('dataset_path'),r.get('dataset'))
        if r.get('dataset_path') and ('rueckwaerts_cf_' in r['dataset_path']):r['data_description']='BPIC17 Simulator v3, Rückwärtsinduktion mit Causal Forests, stufenspezifische Daten'
        p={**(r.get('params_saved') or {}),**(r.get('params_training') or {})}
        r['effective_params']=p;r['family']=classify(r['id'],p,r.get('model_type',''))
        if r.get('planned_epochs') is None:r['planned_epochs']=p.get('epochs')
        r['features']=family_features(p) if r.get('model_type')=='PSP' else ('CATE: '+str(r.get('learner')) if r.get('learner') else r.get('model_type',''))
        r['tf_schedule']=tf_description(p)
        r['training_kind']='Rauchtest' if re.search('rauch|smoke',r['id'],re.I) else ('Nachtraining / Warmstart' if p.get('init_from') or p.get('resume_from') else 'Training')
        r['gradnorm_effective']=('keine adaptive GradNorm-Anpassung; feste / getrennte Gewichte' if p.get('two_decoders') or p.get('route_gradients') or p.get('static_only') or p.get('head_only') or p.get('task_weights') else r.get('gradnorm'))
        r['sources']=list(dict.fromkeys(r.get('sources',[])))
        log=ROOT/r['log'] if r.get('log') else None
        if log and log.exists() and p.get('gap_class_head'):
            r['time_class_specification']=re.findall(r'^PSP Zeitklassen[^\n]*',log.read_text(errors='replace'),re.M)[:4]
        if r.get('data_total_cases')==96000 and 'log_effekte_v3_x3' in str(r.get('dataset_path')):r['data_description']=describe_data(r['dataset_path'],r.get('dataset'))
    # Zwei frühe Sonderläufe haben nur generische CLI-/Trainingsskripte.
    for tag,path,source in [
        ('bpic19_risk','Echter BPIC2019-Log, Fälle bis 30 Events, 20.000 Trainingspool-Fälle; Testsplit nach Purchasing Document','prescriptive/scripts/psp_risk_bpic19.py'),
        ('PSP_w5','prescriptive/data/rct_bpic17_channel_delta50_AllePunkte/log.pkl','prescriptive/data/bpic17_psp_w5.sh')]:
        if tag in runs and not runs[tag].get('dataset_path'):
            runs[tag].update(dataset_path=path,data_description=describe_data(path,runs[tag].get('dataset')),
                             dataset_source_note='Aus dem dokumentierten Start-/Trainingsskript; ursprünglicher Logbestand kann später ersetzt worden sein')
            runs[tag]['sources'].append(source)
    for r in runs.values():
        if r['id'].startswith('historisch_') or r['id'].startswith('pilot_l'):
            p='prescriptive/data/psp_varianten/psp_pilot.py' if r['id'].startswith('pilot_l') else 'prescriptive/data/psp_varianten/psp_variant.py'
            r.setdefault('sources',[]).append(p)
            r['dataset_path']='prescriptive/data/rct_bpic17_channel_delta50_AllePunkte/log.pkl' if r['id'].startswith('pilot_l') else 'prescriptive/data/rct_bpic17_channel_delta50_30k/log.pkl'
            r['data_description']='BPIC17 historischer Simulator-RCT; Decoderlängen-/Zeitdarstellungs-Pilot'
        if r['id']=='bpic19_risk':
            r['data_description']='Echter BPIC2019-Log; maximal 30 Events, 20.000 Trainingspool-Fälle, nach Bestellungen getrennter Testsplit'
        if r['id']=='PSP_w5' and r.get('hidden') is None:
            r.setdefault('architecture_note','Netzparameter vorliegender gleicher Grundarchitektur, im Trainingslog nicht einzeln protokolliert')
    active=json_file(OUT/'active_trainings.json',[])
    for p in active:
        m=re.search(r'--tag\s+(\S+)',p.get('args',''))
        if m and m.group(1) in runs:
            run=runs[m.group(1)]
            log=ROOT/run['log'] if run.get('log') else None
            fresh=parse_training_log(log) if log and log.exists() else None
            if fresh and fresh['id']==run['id']:
                for key in ('done_epochs','overall_epoch','loss_curve','val_last','val_best','tf_last',
                            'learning_rate_last','completed_message','errors'):
                    run[key]=fresh.get(key)
            run.update(status='Läuft: Prozess geprüft',active_process=p)
    for r in runs.values():
        if r.get('model_type')=='PSP' and r.get('hidden') is None:
            for name in r.get('artifact_paths',[]):
                path=ROOT/name
                if path.name!='model.pkl' or not (path.parent/'last.pt').exists():continue
                import torch
                data=torch.load(path.parent/'last.pt',map_location='cpu',weights_only=False)
                kw=data.get('kwargs') or {}
                for field,key in [('hidden','hidden_size'),('layers','num_layers'),('dropout','dropout')]:
                    if kw.get(key) is not None:r[field]=kw[key]
                r.setdefault('sources',[]).append(rel(path.parent/'last.pt'))
                del data
                break
    return list(runs.values()),artifacts


def simulator_inventory():
    base=ROOT/'process-simulation-engine/models/next_event';rows=[]
    for path in sorted(base.rglob('config.json')):
        config=json_file(path,{})
        name=str(path.parent.relative_to(base));tag=path.parent.name
        ds=config.get('dataset')
        if not ds:ds='bpic19' if tag.startswith('bpic19') else ('bpic13' if tag.startswith('bpic13') else ('repair' if tag=='repair' else 'bpic17'))
        weights=list(path.parent.glob('*.h5'))
        log=base/f'train_{tag}.log';text=log.read_text(errors='replace') if log.exists() else ''
        eps=re.findall(r'Epoch (\d+)/(\d+)',text)
        val=re.findall(r'val_loss: ([\deE.+-]+)',text)
        lrs=re.findall(r'learning_rate: ([\deE.+-]+)',text)
        small={k:v for k,v in config.items() if k not in ('tokens','categories','resources','allowed','offer_mean','offer_std')}
        rows.append({'id':'simulator/'+name,'family':'Simulator / Next-Event-LSTM','dataset':ds,'dataset_source':'Echter Log laut Datensatzkonfiguration',
                     'width':config.get('width'),'depth':config.get('depth'),'max_length':config.get('max_length'),
                     'planned_epochs':int(eps[-1][1]) if eps else None,'epochs_logged':int(eps[-1][0]) if eps else None,
                     'learning_rate_first':float(lrs[0]) if lrs else None,'learning_rate_last':float(lrs[-1]) if lrs else None,
                     'val_loss_last':float(val[-1]) if val else None,'status':'Gewichte vorhanden' if weights else 'Nur Konfiguration vorhanden',
                     'params':small,'tokens':len(config.get('tokens',[])),'resource_categories':len(config.get('resources',[])),
                     'weights':[rel(w) for w in weights],'sources':[rel(path)]+([rel(log)] if log.exists() else []),
                     'result':json_file(base/f'result_{tag}.json')})
    for tag in ['lstm','transformer','ngram_8']:
        path=base/f'result_{tag}.json';result=json_file(path)
        weights=base/f'{tag}.weights.h5'
        if not result and not weights.exists():continue
        log=base/f'train_{tag}.log';text=log.read_text(errors='replace') if log.exists() else ''
        eps=re.findall(r'Epoch (\d+)/(\d+)',text)
        rows.append({'id':'simulator/'+tag,'family':'Simulator / '+('Transformer' if tag=='transformer' else ('n-Gramm' if tag.startswith('ngram') else 'LSTM nur Events')),
                     'dataset':'bpic17','dataset_source':'Echter BPIC2017-Log; siehe Simulatorvergleich','params':{'n':8} if tag=='ngram_8' else {},
                     'planned_epochs':int(eps[-1][1]) if eps else None,'epochs_logged':int(eps[-1][0]) if eps else None,
                     'result':result,'status':'Ergebnisdatei vorhanden','weights':[rel(weights)] if weights.exists() else [],
                     'sources':[rel(path)]+([rel(log)] if log.exists() else [])})
    return rows


GLOSSARY=[
 ('PSP','Probabilistisches Encoder-Decoder-LSTM; erzeugt Event-/Lifecycle-Folgen und Zeiten. Ziele wie Durchlaufzeit und Conformance werden aus Suffixen bewertet.'),
 ('(a)/(b)/(c)','(a): logarithmische Abstände; (b): zusätzlich Restzeitkopf; (c): kontinuierliche normale Abstände, Summe der Abstände für Durchlaufzeit.'),
 ('(d)/D','Zusätzlicher Zeitklassenkopf im ursprünglichen Decoder. D: dieselben Gewichte mit Option im Encoder. Die spätere Zeitklassenvariante im separaten Zeitdecoder ist eine andere Architektur.'),
 ('OE','Event, Lifecycle und Zeitklasse als gemeinsames Token. option_as=encoder ist eine Einstellung der Optionsbewertung und nicht automatisch ein neues Training.'),
 ('(e)','Vorhersage der Zeitklasse bedingt auf das Event desselben Schritts.'),
 ('ZZ / ZZU','ZZ: Aktivitäts-/Lifecycle-Zähler und Zeitköpfe bedingt auf aktuelles Event. ZZU: zusätzlich Zeit seit letztem Auftreten je Token.'),
 ('WP / WP150','Training nur auf Wahlpunkt-Proben; WP150 bezeichnet 150 Epochen, nicht ein Wahlpunktgewicht von 150.'),
 ('T-Learner','Getrennte PSPs für Aktion und Referenz; Hüllen verteilen Optionen auf die beiden Netze. Arm-Epochen und Warmstarts unterscheiden sich.'),
 ('Option-/Punkt-Learner','Ein Netz je (Wahlpunkt, Option), meist 8 Netze für 4 binäre Punkte; Punkt-Learner teilen ein Netz zwischen Optionen desselben Punkts.'),
 ('CRN / keyed_noise / Gumbel','Kopplung von Zufallszahlen zwischen Optionsbewertungen; ein Wechsel der Ziehmethode ist kein neues Training.'),
 ('Beschränktes Ziehen / ue / stateful','Übergangs-/Lifecycle- oder Work-State-Masken beim Ziehen. Nicht mit einem durch Training gültiger gewordenen Modell gleichsetzen.'),
 ('Suffix-Verlust / sv','Zusätzliches Lernziel auf frei gezogenen Restzeiten, hier CRPS; Kalibrierungsvarianten ergänzen gruppenbezogene Dauerziele. Damit werden die Modelle zielspezifischer.'),
 ('β-NLL','Ändert die Gewichtung des Zeit-NLL über eine abgetrennte Funktion der vorhergesagten Varianz; β und Lernraten stehen pro Lauf in den Details.'),
 ('sw0 / Statik','Nur die zusätzliche Statik-Abbildung wird über den Event-Verlust gelernt; übrige Teile eingefroren. Weitere Varianten trainieren andere Teile oder verwenden andere Aufgabengewichte.'),
 ('route_gradients / Hebel b','Event- und Zeitverluste erreichen getrennte Parametergruppen; die genaue Gruppierung hängt vom Modell ab.'),
 ('two_decoders','Eigener Event- und Zeitdecoder. frozen: Encoder fix, beide Decoder lernen; event: Encoder lernt über Event-Verlust; time_only: nur Zeitdecoder; static_map: nur Statik-Projektion im Eventdecoder.'),
 ('gap_class_head','Zeitklassen im separaten Zeitdecoder: Klasse plus innerhalb der Klasse beschnittene Normalverteilung. Klassen werden aus Trainingsabständen gebildet. Bei dieser historischen Implementierung zeigt die Standardvalidierung für den Abstand noch den alten kontinuierlichen Kopf.'),
 ('input_dropout','Maskiert einen Anteil echter Vorgängerevents in Teacher-Forcing-Schritten. Modell-Dropout (typisch 0,1) ist eine andere Einstellung.'),
 ('TF','Teacher Forcing: Anteil echter Vorgängerevents im Training. Historische Standardvalidierung führt eigene argmax-Vorhersagen zurück, auch bei TF 1.'),
 ('RCT vs Bankdaten','v3-Effektlogs sind überwiegend unter Bank-Policy erzeugt. RCTs mit δ=0,5 verwenden historische Bank-/Zufallsmischung; v4/v5-RCT wählen an verfügbaren Prozesspunkten vollständig zufällig.'),
 ('train_cases=0','Alle verfügbaren Fälle des Trainingspools, nicht null Trainingsfälle. Train-/Validierungszahlen können durch Rundung um einen Fall vom nominellen Wunsch abweichen.'),
 ('Hülle / schlank / Hybrid','Hülle bündelt bereits trainierte Netze; schlanke Kopie spart Metadaten; Hybrid kombiniert Event-/Zeitteile verschiedener Netze. Kein eigenständiger neuer Trainingslauf ohne zusätzlichen Logbeleg.'),
 ('XGB / CATE / Outcome-LSTM','Schätzen direkt Outcome oder kausalen Effekt, nicht vollständige Suffixverteilungen. Ein auf Durchlaufzeit trainierter Schätzer ist nicht automatisch ein Conformance-Modell.'),
 ('Validierungsverluste','Nur bei übereinstimmenden Aufgaben, Daten, Masken und Skalen vergleichen. Unterschiedliche Zeitdarstellungen und alte Zeitköpfe machen eine globale Rangliste nach Val-Loss ungeeignet.')]


def dataset_inventory(runs):
    grouped=defaultdict(list)
    for r in runs:grouped[r.get('dataset_path') or ('nicht zugeordnet: '+str(r.get('dataset')))].append(r)
    rows=[]
    for path,group in sorted(grouped.items()):
        metadata={};sources=[]
        target=ROOT/path
        if target.parent.exists():
            for name in ['info.json','rct.json','summary.json']:
                p=target.parent/name
                if p.exists():metadata[name]=json_file(p);sources.append(rel(p))
        description=group[0].get('data_description') or describe_data(path,group[0].get('dataset'))
        if description in ('bpic17',None) and 'rct' in path:description='Simulator-RCT BPIC17; Randomisierung und Umfang laut Quellen'
        counts=sorted({r['data_total_cases'] for r in group if isinstance(r.get('data_total_cases'),(int,float))})
        rows.append({'Datensatz':description,'Pfad':path,'Protokollierte_Fallumfänge':counts,'Trainingsläufe':len(group),
                     'Lauf_IDs':[r['id'] for r in group],'Metadatenquellen':sources,'Erzeugungsmetadaten':metadata})
    return rows


def flat_run(r):
    p=r.get('effective_params') or {}
    out={'Lauf':r['id'],'Familie':r['family'],'Typ':r.get('model_type'),'Art':r.get('training_kind'),
         'Datensatz':r.get('data_description'),'Datenpfad':r.get('dataset_path'),'Daten_Fälle':r.get('data_total_cases'),
         'Trainingspool_Fälle':r.get('train_pool_cases'),'Train_Fälle':r.get('train_cases'),'Val_Fälle':r.get('validation_cases'),
         'Test_Fälle':r.get('test_cases'),'Fallzahlbeleg':r.get('case_counts_evidence'),
         'Epochen_geplant':r.get('planned_epochs'),'Epochen_abgeschlossen':r.get('done_epochs'),'Gesamtepoche':r.get('overall_epoch'),
         'Lernrate':p.get('learning_rate'),'Letzte_Lernrate':r.get('learning_rate_last'),'Batch':p.get('batch_size',r.get('batch')),
         'Hidden':r.get('hidden'),'LSTM_Schichten':r.get('layers'),'Modell_Dropout':r.get('dropout'),'Decoderlänge':p.get('suffix_size'),
         'Seed':r.get('seed'),'TF_Plan':r.get('tf_schedule'),'TF_zuletzt':r.get('tf_last'),'Wahlpunktgewicht':p.get('point_weight'),
         'Zeitklassenspezifikation':r.get('time_class_specification'),
         'Regularisierung':p.get('regularization_term'),'GradNorm_effektiv':r.get('gradnorm_effective'),'Merkmale':r.get('features'),
         'Warmstart':p.get('init_from') or p.get('resume_from'),'Outcome':r.get('outcome'),'Status':r.get('status'),
         'Val_zuletzt':r.get('val_last'),'Val_bester':r.get('val_best'),'Wahlpunkte':r.get('point_names'),
         'Quellen':r.get('sources'),'Modelldateien':r.get('artifact_paths'),'Vollständige_Parameter':p}
    out['Maßnahmenvergleiche']=r.get('measure_evidence_ids')
    out['Maßnahmenwirkung']=r.get('measure_evidence_summary')
    out['Teilmodell_Parameter']=r.get('full_model_metadata',{}).get('estimators')
    out['Kostenkonfiguration']=r.get('full_model_metadata',{}).get('event_costs')
    # Jede tatsächlich gespeicherte/protokollierte Einstellung bekommt eine eigene Spalte.
    out.update({'param.'+k:v for k,v in p.items()})
    return out


def csv_frame(rows):
    f=pd.DataFrame(rows)
    for c in f:
        f[c]=f[c].map(lambda v:dump(v) if isinstance(v,(dict,list,tuple)) else v)
    return f


def anchor(path,label=None):
    if not path:return ''
    target=ROOT/path
    if not target.exists():return html.escape(label or path)
    return '<a href="'+html.escape(os.path.relpath(target,OUT),quote=True)+'">'+html.escape(label or path)+'</a>'


def render_html(runs,artifacts,simulators,datasets,families,created,evidence):
    esc=lambda x:html.escape(str(x) if x is not None else 'nicht belegt')
    evidence_by_id={e['ID']:e for e in evidence}
    def number(x):
        if x is None:return 'nicht belegt'
        return f'{x:,.3f}'.rstrip('0').rstrip('.').replace(',','_').replace('.',',').replace('_','.') if isinstance(x,(int,float)) else esc(x)
    def measure_link(e):
        return '<a href="#measure-'+e['ID']+'" data-measure-link="'+e['ID']+'">'+esc(e['ID']+' · '+e['Maßnahme'])+'</a>'
    def metric_html(m):
        line='<b>'+esc(m['Kennzahl'])+':</b> '+number(m['Vorher'])+' → '+number(m['Nachher'])+' '+esc(m['Einheit'])
        delta=m.get('Differenz_nachher_minus_vorher')
        if delta is not None:
            delta_unit='Prozentpunkte' if m['Einheit']=='%' else m['Einheit']
            line+=' <span class="small">(Δ '+('+' if delta>0 else '')+number(delta)+' '+esc(delta_unit)+')</span>'
        if m.get('Referenzwert') is not None:line+='<br><span class="small">Wahrheit/Ziel: '+number(m['Referenzwert'])+' '+esc(m['Einheit'])+'</span>'
        if m.get('Gepaarter_Vorteil_Maßnahme') is not None:
            unit='Prozentpunkte' if m['Einheit']=='%' else m['Einheit']
            line+='<br><span class="small">Gepaarter Vorteil der Maßnahme: '+number(m['Gepaarter_Vorteil_Maßnahme'])
            if m.get('Standardfehler_gepaarter_Vorteil') is not None:line+=' ± '+number(m['Standardfehler_gepaarter_Vorteil'])+' (SE)'
            line+=' '+esc(unit)+'</span>'
        if m.get('Hinweis'):line+='<br><span class="small">'+esc(m['Hinweis'])+'</span>'
        return '<div class="metric">'+line+'</div>'
    parts=['<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Modellinventur – '+esc(created[:10])+'</title>',
    '''<style>:root{color-scheme:light}body{font-family:system-ui;margin:0;color:#172131;background:#f5f7fa}header{padding:32px 4vw;background:#142b45;color:white}main{padding:24px 4vw}h1{margin-top:0}h2{margin-top:28px}p{line-height:1.55;max-width:1150px}.cards{display:flex;gap:14px;flex-wrap:wrap}.card{background:white;border:1px solid #dce3ed;border-radius:10px;padding:14px 20px;min-width:150px}.card strong{display:block;font-size:26px}nav{display:flex;gap:8px;flex-wrap:wrap;position:sticky;top:0;background:#f5f7fa;padding:14px 0;z-index:2}button,input,select{font:inherit;padding:8px 12px;border:1px solid #aebccd;border-radius:6px}button{cursor:pointer;background:white}button.active{background:#1d527f;color:white}.controls{display:flex;gap:8px;flex-wrap:wrap;margin:15px 0}.scroll{overflow:auto;background:white;border-radius:8px;border:1px solid #dce3ed}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:10px;vertical-align:top;border-bottom:1px solid #e4e9ef}th{background:#e8eef5;white-space:nowrap}td:first-child{min-width:250px}details summary{cursor:pointer;font-weight:600;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px;max-width:1000px}a{color:#175b91}header a{color:#a7d6ff}.tab{display:none}.tab.active{display:block}.note{border-left:4px solid #b07a22;background:#fff8e9;padding:12px 18px}.small{font-size:12px;color:#516278}.rowdetail{min-width:650px;max-width:1000px}dl{display:grid;grid-template-columns:170px 1fr;gap:8px}dt{font-weight:bold}dd{margin:0;overflow-wrap:anywhere}.badge{display:inline-block;background:#e6edf7;padding:3px 7px;border-radius:5px}.empty{color:#7d8793}</style>''',
    '<style>.metric{margin-bottom:13px;min-width:320px}.evidence-summary{min-width:270px;max-width:430px}.evidence-summary p{margin:8px 0}.verdict{font-weight:650}#measureTable td{min-width:200px}#measureTable tr:target{background:#fff5d5}.measure-detail{padding:10px 0;border-top:1px solid #dce3ed}.muted{color:#516278}</style>',
    f'<header><h1>Alle bisher gefundenen Modellversuche</h1><p>Stand {esc(created)} · Trainingsläufe, Datenquellen, vollständige Hyperparameter, Modellstände und Quellen im lokalen Workspace.</p><p><a href="modelluebersicht.xlsx">Excel herunterladen</a> · <a href="trainingslaeufe.csv">Trainingsläufe als CSV</a> · <a href="massnahmenwirkung.csv">Wirkungskennzahlen als CSV</a> · <a href="modelle_vollstaendig.json">Vollständiges JSON</a></p></header><main>',
    f'<div class="cards"><div class="card"><strong>{len(runs)}</strong>Trainingskonfigurationen inkl. Rauchtests</div><div class="card"><strong>{len(artifacts)}</strong>Modell-/Checkpointdateien</div><div class="card"><strong>{len(simulators)}</strong>Simulator-Konfigurationen/-Baselines</div><div class="card"><strong>{len(datasets)}</strong>Datenquellen/-Teilmengen</div></div>',
    '<p class="note">Gezählt werden nachvollziehbare Trainingskonfigurationen einschließlich Fehlstarts, Rauchtests und abgebrochener Versuche. Ein Lauf kann viele Checkpoints oder Kopien haben. Hüllen bündeln trainierte Netze; geänderte Ziehmethoden sind eigene Auswertungsvarianten. Nicht belegte Angaben bleiben offen. Außerhalb dieses Workspace gelöschte oder nie protokollierte Versuche können nicht rekonstruiert werden.</p>',
    '<nav>'+''.join(f'<button data-tab="{k}" class="'+('active' if k=='runs' else '')+'">'+v+'</button>' for k,v in [('runs','Trainingsläufe'),('measures','Maßnahmen & Wirkung'),('families','Modellfamilien'),('datasets','Datensätze'),('artifacts','Dateien & Varianten'),('simulators','Simulatoren'),('findings','Befunde'),('glossary','Begriffe & Grenzen')])+'</nav>',
    '<section class="tab active" id="runs"><h2>Trainingsläufe und ihre Einstellungen</h2><p>Auf einen Laufnamen klicken: vollständige Parameter, Daten-/Fallzahlbelege, Warmstart und Quellen. Train/Val beziehen sich bei PSP auf die fallweise Aufteilung vor einer eventuellen Wahlpunkt-/Armfilterung. Bei Outcome-Modellen kann die interne Validierung punktweise erfolgen.</p>',
    '<div class="controls"><input id="search" size="42" placeholder="Suchen: Modell, Datensatz, Parameter …"><select id="family"><option value="">Alle Familien</option>'+''.join('<option>'+esc(f)+'</option>' for f in sorted({r['family'] for r in runs}))+'</select><select id="kind"><option value="">Alle Trainingsarten</option><option>Training</option><option>Nachtraining / Warmstart</option><option>Rauchtest</option></select><span id="count"></span></div>',
    '<div class="scroll"><table id="runTable"><thead><tr>'+''.join('<th>'+v+'</th>' for v in ['Modell/Lauf – Details','Familie / Eigenschaften','Datensatz','Train / Val / Test','Epochen Ist / Plan','LR / Batch / TF','Status','Maßnahmen & Wirkung'])+'</tr></thead><tbody>']
    for r in sorted(runs,key=lambda r:(r.get('training_kind')=='Rauchtest',r['family'],r['id'])):
        p=r.get('effective_params') or {};search=dump(r).lower()
        sources=r.get('sources',[])+r.get('manifest_sources',[])
        detail='<dl>'+''.join('<dt>'+label+'</dt><dd>'+val+'</dd>' for label,val in [
          ('Datenquelle',anchor(r.get('dataset_path'))),('Fallzahlenbeleg',esc(r.get('case_counts_evidence'))),
          ('Warmstart',anchor(rel(p['init_from'])) if p.get('init_from') else 'kein protokollierter Warmstart'),
          ('Wahlpunkte',esc(', '.join(r.get('point_names') or []))),('Encoder/Decoder',esc(r.get('features'))),
          ('TF-Plan',esc(r.get('tf_schedule'))),('GradNorm effektiv',esc(r.get('gradnorm_effective'))),
          ('Zeitklassen aus Log',esc(' · '.join(r.get('time_class_specification') or []))),
          ('Quellen','<br>'.join(anchor(s) for s in dict.fromkeys(sources))),
          ('Modellstände','<br>'.join(anchor(s) for s in r.get('artifact_paths',[])))])+'</dl>'
        detail+='<h4>Gespeicherte Einstellungen + explizite Trainingsparameter</h4><pre>'+esc(json.dumps(p,ensure_ascii=False,indent=2))+'</pre>'
        if r.get('fit_summary'):detail+='<h4>Gespeicherte Trainingsergebnisse je Punkt</h4><pre>'+esc(json.dumps(r['fit_summary'],ensure_ascii=False,indent=2))+'</pre>'
        if r.get('full_model_metadata',{}).get('estimators'):detail+='<h4>Hyperparameter der Basis-/Hilfsmodelle, gewählte Baumzahlen</h4><pre>'+esc(json.dumps(r['full_model_metadata']['estimators'],ensure_ascii=False,indent=2))+'</pre>'
        if r.get('loss_curve'):detail+='<h4>Protokollierte Epochen</h4>'+pd.DataFrame(r['loss_curve']).to_html(index=False)
        if r.get('stop_reason'):detail+='<h4>Abbruchgrund</h4><p>'+esc(r['stop_reason'])+'</p>'
        effects=[evidence_by_id[k] for k in r.get('measure_evidence_ids',[])]
        if effects:
            detail+='<h4>Belegte Maßnahmenvergleiche</h4><p>Der Lauf kann Basis oder Variante eines Vergleichs sein. Die Bewertung gilt für den angegebenen Vergleich und Prüfstand.</p>'
            for e in effects:
                detail+='<div class="measure-detail">'+measure_link(e)+'<p><b>'+esc(e['Basis'])+' → '+esc(e['Variante'])+'</b><br>'+esc(e['Bewertung']+': '+e['Fazit'])+'</p>'+''.join(metric_html(m) for m in e['Kennzahlen'])+'</div>'
            effect_summary=''.join('<p>'+measure_link(e)+'<br><span class="small">'+esc(e['Bewertung'])+' · '+esc(e['Ziel'])+'</span></p>' for e in effects)
        else:
            effect_summary='<span class="empty">Kein belastbarer Maßnahmenvergleich zugeordnet. Das ist kein Misserfolgsnachweis.</span>'
        parts.append('<tr data-search="'+html.escape(search,quote=True)+'" data-family="'+esc(r['family'])+'" data-kind="'+esc(r.get('training_kind'))+'"><td><details><summary>'+esc(r['id'])+'</summary><div class="rowdetail">'+detail+'</div></details></td>'+
          '<td>'+esc(r['family'])+'<p class="small">'+esc(r.get('features'))+'</p></td><td>'+esc(r.get('data_description'))+'<p class="small">'+esc(r.get('dataset_path'))+'</p></td>'+
          '<td>'+esc(r.get('train_cases'))+' / '+esc(r.get('validation_cases'))+' / '+esc(r.get('test_cases'))+'</td><td>'+esc(r.get('done_epochs'))+' / '+esc(r.get('planned_epochs'))+'</td>'+
          '<td>'+esc(p.get('learning_rate'))+' / '+esc(p.get('batch_size',r.get('batch')))+'<p class="small">'+esc(r.get('tf_schedule'))+'</p></td><td>'+esc(r.get('status'))+'</td><td class="evidence-summary">'+effect_summary+'</td></tr>')
    parts.append('</tbody></table></div></section>')
    parts.append('<section class="tab" id="measures"><h2>Welche Maßnahmen halfen – wie stark und wo?</h2>'
      '<p>'+str(len(evidence))+' dokumentierte Maßnahmenvergleiche. Jeder Vergleich nennt Basis, Variante, Datensatz, Ziel, Entscheidungspunkt, Zahlen und Quellen. Ein positives Ergebnis an einem Einzelpunkt ist kein Nachweis eines besseren gesamten Prozesses.</p>'
      '<p class="note">Δ = Nachher minus Vorher; bei Fehlerraten und Durchlaufzeit sind kleinere Werte besser. Ein <b>gepaarter Vorteil</b> ist dagegen so orientiert, dass positive Werte der Maßnahme helfen. ± bezeichnet einen <b>Standardfehler</b>, kein 95-%-Intervall. Einzelne Modellstände ohne mehrere Trainingsseeds erlauben keine allgemeine Rangfolge. Bei Maßnahmenpaketen ist die Wirkung einzelner Bestandteile nicht isoliert.</p>'
      '<p>Beispiele: Zeitklassen senken den Zeitfehler auf echten Folgepfaden um rund 34 %, verbessern aber die freie Restzeit-MAE nicht. sw0 steigert die Online-Conformance um 3,1 ± 1,1 Prozentpunkte gegenüber ol300. Im v5-Lauf verbessert Epoche 3 → 6 die Zeit-Effekt-MAE um 4,5 %, während die Conformance-Effekt-MAE um 20,6 % steigt.</p>'
      '<div class="controls"><input id="measureSearch" size="42" placeholder="Maßnahme, Punkt, Modell, Datensatz …"><select id="measureGoal"><option value="">Alle Ziele</option>'+''.join('<option>'+esc(g)+'</option>' for g in ['Durchlaufzeit','Conformance','Zeit','Effekte','Sequenzgüte','Datenabdeckung'])+'</select><select id="measureStatus"><option value="">Alle Bewertungen</option>'+''.join('<option>'+esc(s)+'</option>' for s in ['Geholfen','Teilweise geholfen','Nicht geholfen','Verschlechtert','Nicht belegt'])+'</select><span id="measureCount"></span></div>'
      '<div class="scroll"><table id="measureTable"><thead><tr>'+''.join('<th>'+v+'</th>' for v in ['Maßnahme / Bewertung','Basis → Variante','Wo / Datensatz / Prüfung','Messbare Änderung','Fazit / Belastbarkeit / Quellen'])+'</tr></thead><tbody>')
    for e in evidence:
        parts.append('<tr id="measure-'+e['ID']+'" data-search="'+esc(dump(e).lower())+'" data-goal="'+esc(e['Ziel'].lower())+'" data-status="'+esc(e['Bewertung'])+'">'
          '<td><b>'+esc(e['ID']+' · '+e['Maßnahme'])+'</b><p class="verdict">'+esc(e['Bewertung'])+'</p><p>'+esc(e['Ziel'])+'</p></td>'
          '<td>'+esc(e['Basis'])+'<p>→ '+esc(e['Variante'])+'</p><details><summary>Zugeordnete Modellläufe</summary><pre>'+esc('\n'.join(e['Lauf_IDs']))+'</pre></details></td>'
          '<td><b>'+esc(e['Wo'])+'</b><p>'+esc(e['Datensatz_und_Prüfung'])+'</p><p class="small">'+esc(e['Vergleichsart'])+'</p></td>'
          '<td>'+(''.join(metric_html(m) for m in e['Kennzahlen']) or '<span class="empty">Kein belastbarer quantitativer Vergleich zugeordnet.</span>')+'</td>'
          '<td><b>'+esc(e['Fazit'])+'</b><p>'+esc(e['Grenzen'])+'</p><p class="small">Fundstelle: '+esc(e['Fundstelle'])+'</p>'+''.join('<p>'+anchor(s)+'</p>' for s in e['Quellen'])+'</td></tr>')
    parts.append('</tbody></table></div><p>Alle nicht zugeordneten Läufe bleiben als „kein belastbarer Maßnahmenvergleich zugeordnet“ markiert. Fehlende Evidenz wird nicht als fehlende Wirkung gewertet. CSV: '+anchor(rel(OUT/'massnahmenwirkung.csv'),'Wirkungskennzahlen')+'; Excel: Blätter Maßnahmen, Wirkungskennzahlen und Modell–Maßnahme.</p></section>')
    def frame_section(key,title,frame,intro=''):
        return '<section class="tab" id="'+key+'"><h2>'+title+'</h2><p>'+intro+'</p><div class="scroll">'+frame.to_html(index=False,escape=True)+'</div></section>'
    parts.append(frame_section('families','Modellfamilien',pd.DataFrame(families),'Die Zuordnung fasst Versuche zusammen; einzelne Modelle können mehrere der beschriebenen Erweiterungen gleichzeitig enthalten.'))
    parts.append(frame_section('datasets','Trainingsdatensätze',csv_frame([{k:v for k,v in d.items() if k not in ('Lauf_IDs','Erzeugungsmetadaten')} for d in datasets]),'Bei v3 Bank-Policy, bei historischen RCTs δ=0,5-Mischung und bei v4/v5 vollständige Randomisierung unterscheiden. Rohumfang, ausgewählte Fälle und Trainingsfälle sind verschiedene Größen.'))
    artrows=[{'Datei':a['path'],'Typ':a.get('class'),'Rolle':a.get('role'),'Basislauf':a.get('run_id'),'Größe_MB':round(a['size_bytes']/1e6,2),'Stand':a['modified'],'Gespeicherte_Parameter':dump(a.get('params_saved'))} for a in artifacts]
    parts.append(frame_section('artifacts','Modellstände und Auswertungsvarianten',pd.DataFrame(artrows),'Alle gefundenen Haupt-/Checkpoint- und Modellbündeldateien. Hüllenparameter im Dateikopf können vom ersten enthaltenen Arm stammen; die vollständigen Armkonfigurationen stehen bei den Trainingsläufen.'))
    simrows=[{k:s.get(k) for k in ['id','family','dataset','width','depth','max_length','planned_epochs','epochs_logged','learning_rate_first','val_loss_last','status','params','sources']} for s in simulators]
    parts.append(frame_section('simulators','Modelle des Simulators',csv_frame(simrows),'Diese Modelle erzeugen die Prozessdaten; sie sind von den PSP-/Outcome-Modellen der Policy zu unterscheiden. Vollständige Konfigurationen und vorhandene Simulator-KPIs stehen zusätzlich in Excel/JSON.'))
    parts.append('<section class="tab" id="findings"><h2>Einordnung der Ergebnisse</h2><p>Die Messungen stammen aus unterschiedlichen Datenständen und Simulatorversionen. Sie erlauben keine gemeinsame Rangliste ohne einheitlichen Prüfstand.</p><ul><li>Ein ursprüngliches BPIC17-Register enthält 74 Ergebniszeilen mit gemeinsamer Evaluationsmethodik; darunter Referenz- und Checkpointzeilen. Es ist als eigenes Excel-Blatt und als historische CSV unverändert beigefügt.</li><li>Die älteren Dauergewinne aus restzeitspezifischer Kalibrierung sind von Modellen zu unterscheiden, die für mehrere Outcomes dieselbe Suffixverteilung verwenden sollen.</li><li>Conformance-Ergebnisse auf künstlichen v3-Effekten sind kein Nachweis für gelernte Kontextwechsel in v4/v5.</li><li>Bei Zeitklassen im separaten Zeitdecoder bewertet die historische Standardvalidierung für den Abstand noch den alten kontinuierlichen Kopf. Diesen Val-Loss nicht zur Rangfolge der Klassenmodelle verwenden.</li></ul>')
    for p,label in [('prescriptive/scripts/results_100k/psp_register/register.md','Historisches Ergebnisregister'),('prescriptive/scripts/results_100k/psp_register/befunde.md','Historische Befunde mit Datum und Versuchsaufbau'),('prescriptive/scripts/results_100k/pruefstand_v3_20261130/pruefstand_v3_vier_modelle.md','v3-Prüfstand'),('prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep6_20261204/vergleich_ep3_ep6.html','v5: Vergleich Epoche 3 und 6'),('prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/val_loss_probe_20261204/auswertung.html','v5: getrennte Validierungsprobe mit echtem/eigenem Feedback')]:parts.append('<p>'+anchor(p,label)+'</p>')
    latest='prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep12_20261205/vergleich_ep3_ep6_ep12.html'
    if (ROOT/latest).exists():parts.append('<p>'+anchor(latest,'Neue Messung vom 5. Dezember: v5, Epoche 3 / 6 / 12')+'</p>')
    parts.append('</section>'+frame_section('glossary','Begriffe und Grenzen',pd.DataFrame(GLOSSARY,columns=['Begriff','Bedeutung']),'Geplante Einstellungen werden von beobachteten Epochen und gespeicherten Parametern getrennt. Eine fehlende Zahl bedeutet fehlenden Beleg, nicht den Wert null.'))
    parts.append('''<script>const rows=[...document.querySelectorAll('#runTable tbody tr')];function filter(){let q=document.querySelector('#search').value.toLowerCase(),f=document.querySelector('#family').value,k=document.querySelector('#kind').value,n=0;rows.forEach(r=>{let ok=(!q||r.dataset.search.includes(q))&&(!f||r.dataset.family===f)&&(!k||r.dataset.kind===k);r.hidden=!ok;n+=ok});document.querySelector('#count').textContent=n+' von '+rows.length+' Läufen'}['search','family','kind'].forEach(id=>document.getElementById(id).addEventListener('input',filter));
    const measureRows=[...document.querySelectorAll('#measureTable tbody tr')];function filterMeasures(){let q=document.getElementById('measureSearch').value.toLowerCase(),g=document.getElementById('measureGoal').value.toLowerCase(),s=document.getElementById('measureStatus').value,n=0;measureRows.forEach(r=>{let ok=(!q||r.dataset.search.includes(q))&&(!g||r.dataset.goal.includes(g))&&(!s||r.dataset.status===s);r.hidden=!ok;n+=ok});document.getElementById('measureCount').textContent=n+' von '+measureRows.length+' Vergleichen'}['measureSearch','measureGoal','measureStatus'].forEach(id=>document.getElementById(id).addEventListener('input',filterMeasures));
    function showTab(id){document.querySelectorAll('nav button,.tab').forEach(e=>e.classList.remove('active'));document.querySelector('nav button[data-tab="'+id+'"]').classList.add('active');document.getElementById(id).classList.add('active')}
    document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>showTab(b.dataset.tab));
    function openMeasureHash(){if(location.hash.startsWith('#measure-')){showTab('measures');['measureSearch','measureGoal','measureStatus'].forEach(id=>document.getElementById(id).value='');filterMeasures();let target=document.getElementById(location.hash.slice(1));if(target)setTimeout(()=>target.scrollIntoView({block:'center'}),0)}}
    document.querySelectorAll('[data-measure-link]').forEach(a=>a.addEventListener('click',()=>{showTab('measures');['measureSearch','measureGoal','measureStatus'].forEach(id=>document.getElementById(id).value='');filterMeasures();setTimeout(()=>document.getElementById('measure-'+a.dataset.measureLink).scrollIntoView({block:'center'}),0)}));window.addEventListener('hashchange',openMeasureHash);filter();filterMeasures();openMeasureHash();</script></main></html>''')
    (OUT/'modelluebersicht.html').write_text('\n'.join(parts))


def main():
    inventory=json_file(OUT/'inventory.json');runs,artifacts=metadata_updates(inventory)
    evidence=build_measure_evidence(ROOT,runs)
    simulators=simulator_inventory();datasets=dataset_inventory(runs)
    families=[]
    for family,group in __import__('itertools').groupby(sorted(runs,key=lambda r:r['family']),key=lambda r:r['family']):
        group=list(group);families.append({'Familie':family,'Konfigurationen':len(group),'Datenquellen':'; '.join(sorted({r.get('data_description') or str(r.get('dataset')) for r in group})),
                                        'Beispiele':', '.join(r['id'] for r in group[:6])})
    created=datetime.now(ZoneInfo('Europe/Vienna')).isoformat()
    complete={'created':created,'coverage':{'training_configurations':len(runs),'artifacts':len(artifacts),'simulator_models':len(simulators),'data_sources':len(datasets)},
              'runs':runs,'artifacts':artifacts,'simulator_models':simulators,'datasets':datasets,'families':families,'glossary':GLOSSARY,
              'measure_evidence':evidence}
    complete['coverage']['measure_comparisons']=len(evidence)
    complete['coverage']['quantified_measure_metrics']=sum(len(e['Kennzahlen']) for e in evidence)
    complete['coverage']['runs_with_measure_comparisons']=sum(bool(r['measure_evidence_ids']) for r in runs)
    (OUT/'modelle_vollstaendig.json').write_text(json.dumps(complete,ensure_ascii=False,indent=2,default=str))
    parameter_rows=[{'Lauf':r['id'],'Teilmodell':'PSP / Gesamtmodell','Parameter':k,'Wert':dump(v),'Beleg':'Gespeicherte Modellparameter und explizite Trainingsparameter'} for r in runs for k,v in (r.get('effective_params') or {}).items()]
    def collect_parameters(value,path,run):
        if not isinstance(value,dict):return
        if isinstance(value.get('params'),dict):
            parameter_rows.extend({'Lauf':run,'Teilmodell':path,'Parameter':k,'Wert':dump(v),'Beleg':'Gespeicherter Estimator, get_params(deep=True)'} for k,v in value['params'].items())
        for key,child in value.items():
            if key!='params' and isinstance(child,dict):collect_parameters(child,path+'.'+str(key),run)
    for r in runs:collect_parameters(r.get('full_model_metadata',{}).get('estimators',{}),'Wahlpunkt/Arm',r['id'])
    frames={'Trainingsläufe':csv_frame([flat_run(r) for r in runs]),'Modellfamilien':csv_frame(families),
            'Datensätze':csv_frame(datasets),'Modellstände':csv_frame([{k:v for k,v in a.items() if k not in ('head_metadata','registry_evidence')} for a in artifacts]),
            'Simulatoren':csv_frame(simulators),'Begriffe':pd.DataFrame(GLOSSARY,columns=['Begriff','Bedeutung']),
            'Kennzahlen historisch':pd.read_csv(OUT/'historisches_ergebnisregister.csv'),
            'Verlustkurven':pd.DataFrame([{'Lauf':r['id'],**v} for r in runs for v in r.get('loss_curve',[])]),
            'Hyperparameter':pd.DataFrame(parameter_rows),
            'Maßnahmen':csv_frame([{k:v for k,v in e.items() if k!='Kennzahlen'} for e in evidence]),
            'Wirkungskennzahlen':csv_frame(effect_metric_rows(evidence)),
            'Modell–Maßnahme':csv_frame([{'Lauf':run,'Vergleich':e['ID'],'Maßnahme':e['Maßnahme'],'Bewertung_des_Vergleichs':e['Bewertung'],
                'Rollenhinweis':'Lauf ist Basis, Variante oder Bestandteil; siehe Basis → Variante.','Basis':e['Basis'],'Variante':e['Variante']} for e in evidence for run in e['Lauf_IDs']])}
    frames['Trainingsläufe'].to_csv(OUT/'trainingslaeufe.csv',index=False,encoding='utf-8-sig')
    frames['Modellstände'].to_csv(OUT/'modellstaende.csv',index=False,encoding='utf-8-sig')
    frames['Datensätze'].to_csv(OUT/'datensaetze.csv',index=False,encoding='utf-8-sig')
    frames['Simulatoren'].to_csv(OUT/'simulatoren.csv',index=False,encoding='utf-8-sig')
    frames['Wirkungskennzahlen'].to_csv(OUT/'massnahmenwirkung.csv',index=False,encoding='utf-8-sig')
    frames['Maßnahmen'].to_csv(OUT/'massnahmen.csv',index=False,encoding='utf-8-sig')
    from openpyxl.styles import Font, PatternFill, Alignment
    with pd.ExcelWriter(OUT/'modelluebersicht.xlsx',engine='openpyxl') as writer:
        for name,f in frames.items():
            # Excel-Zellgrenze; vollständige verschachtelte Daten bleiben im JSON.
            f=f.map(lambda x:x[:32000]+' … (vollständig im JSON)' if isinstance(x,str) and len(x)>32000 else x)
            f.to_excel(writer,sheet_name=name,index=False)
            ws=writer.book[name];ws.freeze_panes='B2';ws.auto_filter.ref=ws.dimensions
            for cell in ws[1]:cell.font=Font(color='FFFFFF',bold=True);cell.fill=PatternFill('solid',fgColor='183C60')
            for col in ws.columns:
                letter=col[0].column_letter
                ws.column_dimensions[letter].width=min(60,max(14,min(55,max(len(str(c.value or '')) for c in list(col)[:30]))))
            ws.row_dimensions[1].height=28
            if name in ('Maßnahmen','Wirkungskennzahlen','Modell–Maßnahme'):
                for row in ws.iter_rows(min_row=2):
                    ws.row_dimensions[row[0].row].height=90 if name=='Maßnahmen' else 60
                for col in ws.columns:
                    if col[0].value in ('ID','Vergleich'):ws.column_dimensions[col[0].column_letter].width=10
            for row in ws.iter_rows(min_row=2):
                for cell in row:cell.alignment=Alignment(vertical='top',wrap_text=name in ('Maßnahmen','Wirkungskennzahlen','Modell–Maßnahme'))
    render_html(runs,artifacts,simulators,datasets,families,created,evidence)
    print(json.dumps(complete['coverage'],indent=2),flush=True)
    print('Fehlende Datenquellen:',[r['id'] for r in runs if not r.get('dataset_path')],flush=True)
    print('Abgeschlossen:',OUT/'modelluebersicht.html',flush=True)


if __name__=='__main__':main()
