"""Quellengebundene Modellinventur ohne Laden großer PSP-Gewichte.

Verknüpft Metadaten aus Pickle-Köpfen, tatsächlich protokollierte Trainingsläufe,
vorhandenes Ergebnisregister und Simulator-Konfigurationen. Pickle-Köpfe werden
nur als Opcodes interpretiert; keine Konstruktoren oder REDUCE-Funktionen laufen.
Unbekannte Angaben bleiben unbekannt. Bestehende Register werden nicht geändert.
"""
import ast
from collections import Counter
from datetime import datetime
import html
import json
import os
from pathlib import Path
import pickletools
import re
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "prescriptive/scripts/results_100k/modellinventur_20261204"
OUT.mkdir(exist_ok=True)
MARK = object()


class Node:
    def __init__(self, kind, args=()):
        self.kind, self.args, self.state = str(kind), args, {}


def plain(value, depth=0):
    if depth > 7:
        return "…"
    if isinstance(value, Node):
        return {"class": value.kind, **{str(k): plain(v, depth+1) for k, v in value.state.items()}}
    if isinstance(value, dict):
        return {str(k): plain(v, depth+1) for k, v in value.items()}
    if isinstance(value, (tuple, list, set, frozenset)):
        return [plain(v, depth+1) for v in list(value)[:1000]]
    if isinstance(value, float) and not __import__('math').isfinite(value):
        return str(value)
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def pickle_head(path):
    """PSP: params/points liegen vor net. Für andere Modelle begrenzter Kopf.

    Liefert auch teilweise fertiggestellte Zustandsdicts; dadurch sind Parameter
    vor den großen Tensor-/Booster-Bytes verfügbar.
    """
    data = path.open("rb").read(131072)
    stack, memo, nodes = [], {}, []
    root = None
    def marked():
        ix = len(stack)-1-stack[::-1].index(MARK)
        values = stack[ix+1:]
        del stack[ix:]
        return values
    try:
        for op, arg, pos in pickletools.genops(data):
            name = op.name
            if name in ("PROTO", "FRAME"):
                continue
            if name == "MEMOIZE":
                memo[len(memo)] = stack[-1]
            elif name in ("BINPUT", "LONG_BINPUT", "PUT"):
                memo[int(arg)] = stack[-1]
            elif name in ("BINGET", "LONG_BINGET", "GET"):
                stack.append(memo[int(arg)])
            elif name == "MARK":
                stack.append(MARK)
            elif name == "NONE":
                stack.append(None)
            elif name in ("NEWTRUE", "NEWFALSE"):
                stack.append(name == "NEWTRUE")
            elif name in ("INT", "BININT", "BININT1", "BININT2", "LONG", "LONG1", "LONG4", "FLOAT", "BINFLOAT", "STRING", "UNICODE", "BINUNICODE", "SHORT_BINUNICODE", "BINUNICODE8", "BINSTRING", "SHORT_BINSTRING"):
                if arg == "net" and root is not None and root.kind.endswith(("PSPModel", "OptionLearnerPSP", "TLearnerPSP", "PointLearnerPSP")):
                    break
                stack.append(arg)
            elif name in ("BINBYTES", "SHORT_BINBYTES", "BINBYTES8", "BYTEARRAY8"):
                stack.append(f"<binary {len(arg)} bytes>")
            elif name == "EMPTY_TUPLE":
                stack.append(())
            elif name in ("TUPLE1", "TUPLE2", "TUPLE3"):
                count = int(name[-1]); v = tuple(stack[-count:]); del stack[-count:]; stack.append(v)
            elif name == "TUPLE":
                stack.append(tuple(marked()))
            elif name == "EMPTY_LIST":
                stack.append([])
            elif name == "LIST":
                stack.append(list(marked()))
            elif name == "APPEND":
                value = stack.pop(); stack[-1].append(value)
            elif name == "APPENDS":
                values = marked(); stack[-1].extend(values)
            elif name == "EMPTY_DICT":
                d = {}
                if stack and isinstance(stack[-1], Node):
                    stack[-1].state = d
                stack.append(d)
            elif name == "DICT":
                values = marked(); stack.append(dict(zip(values[::2], values[1::2])))
            elif name == "SETITEM":
                value, key = stack.pop(), stack.pop(); stack[-1][key] = value
            elif name == "SETITEMS":
                values = marked(); stack[-1].update(zip(values[::2], values[1::2]))
            elif name == "EMPTY_SET":
                stack.append(set())
            elif name == "ADDITEMS":
                values = marked(); stack[-1].update(values)
            elif name == "FROZENSET":
                stack.append(frozenset(marked()))
            elif name == "GLOBAL":
                stack.append(Node(arg.replace(" ", ".")))
            elif name == "STACK_GLOBAL":
                cls, module = stack.pop(), stack.pop(); stack.append(Node(str(module)+"."+str(cls)))
            elif name in ("NEWOBJ", "REDUCE"):
                args, cls = stack.pop(), stack.pop()
                kind = cls.kind if isinstance(cls, Node) else str(cls)
                node = {} if kind == "collections.OrderedDict" else Node(kind, args)
                stack.append(node)
                if isinstance(node, Node):
                    nodes.append(node)
                    if root is None:
                        root = node
            elif name == "NEWOBJ_EX":
                kw, args, cls = stack.pop(), stack.pop(), stack.pop()
                node = Node(cls.kind, (args, kw)); stack.append(node); nodes.append(node)
                if root is None: root = node
            elif name == "BUILD":
                state = stack.pop()
                if isinstance(stack[-1], Node):
                    if isinstance(state, dict): stack[-1].state = state
                    elif isinstance(state, tuple):
                        for item in state:
                            if isinstance(item, dict): stack[-1].state.update(item)
            elif name == "POP":
                stack.pop()
            elif name == "POP_MARK":
                marked()
            elif name == "DUP":
                stack.append(stack[-1])
            elif name == "STOP":
                break
            else:
                break
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        pass
    # Ausstehende SETITEMS im begrenzten Kopf vervollständigen.
    for i, value in enumerate(stack[:-1]):
        if isinstance(value, dict) and stack[i+1] is MARK:
            end = i+2
            while end < len(stack) and stack[end] is not MARK:
                end += 1
            pairs = stack[i+2:end]
            for key, val in zip(pairs[::2], pairs[1::2]):
                if isinstance(key, (str, int, float)):
                    value[key] = val
    result = plain(root) if root else {}
    result["_head_classes"] = list(dict.fromkeys(n.kind for n in nodes))[:30]
    return result


def rel(path):
    if str(path).startswith('../prescriptive/'):
        return str(path)[3:]
    # Logische Pfade erhalten: Symlink-Kopien sind eigene Artefaktverweise.
    try: return str(Path(os.path.abspath(path)).relative_to(ROOT))
    except ValueError: return str(path)


def json_file(path, default=None):
    try: return json.loads(path.read_text())
    except (ValueError, OSError): return default


def classify(tag, params=None, cls=""):
    p = params or {}
    if "XGB" in cls or tag.startswith("xgb_"): return "XGBoost / Outcome-S-Learner"
    if "CATE" in cls or tag.startswith("cate_"): return "CATE / S-, X-Learner, Causal Forest"
    if "LSTMModel" in cls or tag.startswith("lstm_"): return "LSTM / direkter Outcome"
    if "bpic17_sim_v5" in tag: return "PSP v5 / kontextabhängiges RCT"
    if "bpic17_sim_v4" in tag: return "PSP v4 / kontextabhängiges RCT"
    if p.get("gap_class_head") or "v3zk" in tag: return "PSP / zwei Decoder mit Zeitklassen"
    if p.get("two_decoders") or re.search(r"v3z[dsi]|v3zts|zdsv|zd50|zdms",tag): return "PSP / zwei Decoder"
    if p.get("route_gradients") or p.get("static_only") or p.get("static_in_decoder"): return "PSP / Statik und getrennte Gradienten"
    if "option_learner" in tag or "OptionLearner" in cls or re.match(r"(?:k3x4|simv3)?ol|k3x4(?:sw|sd|sn|hb|rw)",tag): return "PSP / Netz je Punkt und Option"
    if "point_learner" in tag or tag.startswith("pl_"): return "PSP / Netz je Wahlpunkt"
    if "t_learner" in tag or re.search(r"_t_(aktion|referenz)",tag): return "PSP / T-Learner und Arm-Nachtraining"
    if p.get("sequence_loss"): return "PSP / Suffix-Verlust und Kalibrierung"
    if p.get("head_only") or p.get("time_event_head"): return "PSP / Zeitkopf-Nachtraining"
    if "pilot" in tag: return "PSP / Piloten Zeitdarstellung und TF"
    if "tfstufen" in tag or "weiter" in tag: return "PSP / TF-Stufen und Fortsetzungen"
    if p.get("only_points"): return "PSP / nur Wahlpunkt-Proben"
    if p.get("input_dropout") is not None or re.search(r"_ed\d",tag): return "PSP / Eingabe-Dropout und Kontrollen"
    if p.get("clocks"): return "PSP / Zähler und Uhren (ZZU)"
    if p.get("counters"): return "PSP / Zähler und Zeit je Event (ZZ)"
    if p.get("beta_nll"): return "PSP / β-NLL"
    if p.get("log_gaps"): return "PSP / logarithmische Zeitabstände"
    if p.get("gap_tokens"): return "PSP / Event-Zeitklassen-Token (OE)"
    if p.get("gap_condition_on_event"): return "PSP / eventbedingte Zeitklasse (e)"
    if p.get("gap_classes"): return "PSP / zusätzlicher Zeitklassenkopf (d)"
    return "PSP / Basis und kontinuierliche Zeiten"


def parse_training_log(path, text=None):
    text = path.read_text(errors="replace") if text is None else text
    if "######## Training: {" not in text: return None
    lines = text.splitlines()
    entries = []
    for line in lines:
        if "######## Training: {" in line:
            try: entries.append(ast.literal_eval(line[line.index("{"):line.rindex("}")+1]))
            except (ValueError, SyntaxError): pass
    if not entries: return None
    params = entries[-1]
    checkpoint = params.get("checkpoints")
    tag = Path(checkpoint).name.removeprefix("psp_training_") if checkpoint else path.stem.removeprefix("PSP_")
    info = {"id": tag, "family": classify(tag, params), "model_type": "PSP", "params_training": params,
            "sources": [rel(path)], "log": rel(path), "checkpoint_dir": rel(checkpoint) if checkpoint else None,
            "dataset": None, "dataset_path": None, "data_total_cases": None, "test_cases": None,
            "train_pool_cases": None, "train_cases": None, "validation_cases": None,
            "case_counts_evidence": None, "planned_epochs": params.get("epochs"), "done_epochs": None,
            "hidden": None, "layers": None, "dropout": None, "seed": None, "catalog": None,
            "point_names": [], "status": "Training protokolliert", "training_attempts_in_log": len(entries)}
    found = re.findall(r"######## Echter Log ([^:]+):",text)
    if found: info["dataset"] = found[-1]
    source = re.findall(r"(?:Simulator-Log statt echtem Log|Logdatei): (.+)",text)
    if source: info["dataset_path"] = rel(source[-1].strip())
    elif info["dataset"] == "bpic17": info["dataset_path"] = "eventlog/eventlog.xes.gz (echter BPIC17)"
    for field, regex, conv in [("hidden",r"LSTM cells and FC hidden size:\s*(\d+)",int),
                                ("layers",r"Number of LSTM layer:\s*(\d+)",int),
                                ("dropout",r"Dropout rate:\s*([\d.]+)",float),
                                ("batch",r"Mini baches:\s*(\d+)",int),
                                ("optimizer",r"Optimizer:\s*(\w+)",str),
                                ("gradnorm",r"Use GradNorm:\s*(True|False)",lambda s:s=="True")]:
        found = re.findall(regex,text)
        if found: info[field] = conv(found[-1])
    found = re.findall(r"Echter Log:\s*([\d,]+) Fälle, davon ([\d,]+) Testfälle; Training zieht (\d+) aus ([\d,]+) Fällen",text)
    if found:
        n,t,_,pool=map(lambda x:int(x.replace(",","")),found[-1])
        info.update(data_total_cases=n,test_cases=t,train_pool_cases=pool)
    found = re.findall(r"Katalog: (.+)",text)
    if found: info["catalog"] = rel(found[-1])
    found = re.findall(r"Wahlpunkte \(\d+\): (.+)",text)
    if found: info["point_names"] = found[-1].split(", ")
    metric_text = text[text.rfind('######## Training: {'):]
    epochs = re.findall(r"Epoch \[(\d+)/(\d+)\], Learning Rate: ([\deE.+-]+), Teacher forcing ratio: ([\deE.+-]+)",metric_text)
    val = list(map(float,re.findall(r"Validation: Avg Standard Validation Loss: ([\deE.+-]+)",metric_text)))
    train = list(map(float,re.findall(r"Training: Avg Attenuated Training Loss: ([\deE.+-]+)",metric_text)))
    info["loss_curve"] = [{"epoch_local":int(e[0]),"learning_rate":float(e[2]),"teacher_forcing":float(e[3]),
                           "train_attenuated":train[i] if i<len(train) else None,
                           "validation_standard":val[i] if i<len(val) else None}
                          for i,e in enumerate(epochs)]
    info["done_epochs"] = min(len(epochs),len(val))
    overall = re.findall(r"Gesamtepoche: (\d+)",text)
    info["overall_epoch"] = int(overall[-1]) if overall else None
    info["val_last"] = val[-1] if val else None
    info["val_best"] = min(val) if val else None
    info["tf_last"] = float(epochs[-1][3]) if epochs else None
    info["learning_rate_last"] = float(epochs[-1][2]) if epochs else None
    info["completed_message"] = bool(re.search(r"Model saved to path|PSP fertig|Gespeichert:.*psp_model|Modell gespeichert:",text,re.I))
    info["errors"] = [s for s in lines if re.search(r"^(?:\w*Error|\w*Exception):|Traceback|Abbruch|abgebrochen|KeyboardInterrupt",s)][-5:]
    if info["errors"]: info["status"] = "Abbruch/Fehler im Log"
    if info["completed_message"]: info["status"] = "Abgeschlossen laut Log"
    elif info["done_epochs"] >= (info["planned_epochs"] or float("inf")): info["status"] = "Geplante Epochen protokolliert"
    elif info["done_epochs"]: info["status"] = "Teilstand; Abschluss nicht belegt"
    else: info["status"] = "Gestartet; keine abgeschlossene Epoche protokolliert"
    info["data_description"] = describe_data(info["dataset_path"],info["dataset"])
    return info


def describe_data(path, dataset=None):
    p = str(path or "")
    if 'rueckwaerts_psp_' in p: return 'BPIC17 Simulator v3, Rückwärtsinduktions-Daten, 9.600 Fälle je Stufe'
    if 'sim_basis_' in p and 'log_x4_basisvokabular' in p: return 'BPIC17 Simulator v3 x4 mit Basisvokabular: 128.000 erzeugt, 127.987 nach Filter'
    if 'basis_x2_' in p and 'log_x2_basisvokabular' in p: return 'BPIC17 Simulator v3 x2 mit Basisvokabular: 64.000 erzeugt, 63.997 nach Filter'
    if "rct_bpic17_sim_v5" in p: return "BPIC17 Simulator v5, kontextabhängige Effekte, vollständig randomisiertes RCT, 60.000 Fälle"
    if "rct_bpic17_sim_v4" in p: return "BPIC17 Simulator v4, kontextabhängige Effekte, vollständig randomisiertes RCT, 60.000 Fälle"
    if "log_effekte_v3_x4" in p: return "BPIC17 Simulator mit künstlichen Effekten v3, Bank-Policy, 128.000 Fälle"
    if "log_effekte_v3_x2" in p: return "BPIC17 Simulator mit künstlichen Effekten v3, Bank-Policy, 64.000 Fälle"
    if "log_effekte_v3_x3" in p: return "BPIC17 Simulator mit künstlichen Effekten v3, Bank-Policy, 96.000 Fälle"
    if "log_effekte_v3" in p: return "BPIC17 Simulator mit künstlichen Effekten v3, Bank-Policy, 32.000 Fälle"
    if "log_effekte" in p: return "BPIC17 Simulator mit künstlichen Effekten (Version siehe Quelle)"
    if "rct_tlearner" in p: return "Korrigierter BPIC17-Simulator, RCT 8 × 4.000; Nachlegen nur beim ersten Besuch randomisiert"
    if "rct_" in p or "rct_log" in p: return f"Simulator-RCT ({dataset or 'Datensatz siehe Quelle'})"
    if "eventlog.xes" in p or "bpic17_raw" in p: return "Echter BPIC2017-Log: 31.509 Fälle, 1.202.267 Events"
    if dataset == "repair": return "Synthetischer Reparaturprozess; Trainingsquelle siehe Metadaten"
    if dataset == "bpic19": return "BPIC2019; echter Log oder daraus erzeugtes RCT laut Quelle"
    return dataset or "Nicht eindeutig belegt"


def main():
    import pandas as pd
    paths = set((ROOT/"prescriptive/models").rglob("*.pkl"))
    paths.update((ROOT/'prescriptive/data/psp_varianten').rglob('*.pkl'))
    for base in (ROOT/"prescriptive/scripts/results_100k",ROOT/"prescriptive/policies"):
        paths.update(p for p in base.rglob("*.pkl") if p.name.startswith(("psp_","model")) or any(s in ("modelle","models","checkpoints") for s in p.parts))
    artifacts = []
    for path in sorted(paths):
        meta = pickle_head(path)
        params = meta.get("params") or {}
        if not isinstance(params,dict): params = {}
        cls = meta.get("class","")
        if "Model" not in cls and "PSP" not in cls and not path.name.startswith(("psp_","xgb_","lstm_","cate_","model")):
            continue
        checkpoint = params.get("checkpoints")
        run = Path(checkpoint).name.removeprefix("psp_training_") if checkpoint else None
        if run is None and params and path.parent==ROOT/'prescriptive/data/psp_varianten':
            run='historisch_'+path.stem
        if run in ('psp_training','bpic19','repair'):
            if run=='repair' and path.name.startswith('psp_model_repair_kosten'):
                run='repair'
            elif path.name=='model.pkl':
                run=path.parent.name.removeprefix('psp_training_')
                if run=='psp_training':run='legacy_psp_default'
            else:
                run=path.stem.removeprefix('psp_model_durchlaufzeit_').removeprefix('psp_model_')
                if run=='psp_model':run='legacy_psp_default'
        artifacts.append({"path":rel(path),"class":cls,"dataset":meta.get("dataset"),"seed":meta.get("seed"),
                          "resolved_path":str(path.resolve()),"is_symlink":path.is_symlink(),
                          "params_saved":params,"points":meta.get("points"),"run_id":run,"family":classify(path.stem,params,cls),
                          "size_bytes":path.stat().st_size,"modified":datetime.fromtimestamp(path.stat().st_mtime,ZoneInfo("Europe/Vienna")).isoformat(),
                          "inference_defaults":{"samples_per_option":meta.get('samples_per_option'),'option_as':params.get('option_as'),'keyed_noise':params.get('keyed_noise'),'sampling_control':params.get('sampling_control')},
                          "role":"Checkpoint-Metadaten" if path.name=="model.pkl" else ("Modellbündel/Hülle" if any(s in cls for s in ("LearnerPSP","TLearnerPSP")) else "Modellstand / Variante"),
                          "head_metadata":meta})
    (OUT/"artifacts_raw.json").write_text(json.dumps(artifacts,ensure_ascii=False,indent=2,default=str))
    print("Modellartefakte",len(artifacts),"mit params",sum(bool(a['params_saved']) for a in artifacts),flush=True)
    logs = set((ROOT/"prescriptive/data").glob("*.log"))
    logs.update((ROOT/"prescriptive/scripts/results_100k").rglob("*.log"))
    runs = {}
    for path in sorted(logs):
        if path.stat().st_size > 30_000_000: continue
        text=path.read_text(errors='replace')
        marks=list(re.finditer(r'######## Training: \{',text))
        for i,mark in enumerate(marks):
            end=marks[i+1].start() if i+1<len(marks) else len(text)
            next_header=text.rfind('######## Echter Log',mark.start(),end)
            if next_header>mark.start():end=next_header
            header=text.rfind('######## Echter Log',0,mark.start())
            chunk=(text[header:mark.start()] if header>=0 else '')+text[mark.start():end]
            record = parse_training_log(path,chunk)
            if not record: continue
            tag = record["id"]
            if tag in runs:
                existing = runs[tag]
                sources = list(dict.fromkeys(existing["sources"]+record["sources"]))
                if len(record["loss_curve"]) > len(existing["loss_curve"]): runs[tag] = record
                runs[tag]["sources"] = sources
            else: runs[tag] = record
    for a in artifacts:
        tag = a['run_id']
        if tag and tag not in runs:
            runs[tag] = {"id":tag,"family":classify(tag,a['params_saved'],a['class']),"model_type":"PSP",
                         "params_training":{},"params_saved":a['params_saved'],"sources":[a['path']],
                         "dataset":a['dataset'],"seed":a['seed'],"status":"Modell vorhanden; Trainingslog nicht zugeordnet",
                         "planned_epochs":a['params_saved'].get('epochs'),"done_epochs":None,
                         "dataset_path":None,"data_description":describe_data(None,a['dataset']),"loss_curve":[]}
        if tag:
            r = runs[tag]
            r.setdefault("artifact_paths",[]).append(a['path'])
            r.setdefault("params_saved",a['params_saved'])
            r["seed"] = a['seed'] if a['seed'] is not None else r.get('seed')
            r["family"] = classify(tag,r.get('params_training') or a['params_saved'],a['class'])
            if not r.get('dataset'): r['dataset'] = a['dataset']
            if a['path'].startswith('prescriptive/models/') and Path(a['path']).name!='model.pkl':
                r.setdefault('saved_model_paths',[]).append(a['path'])
    # Historische Metadaten ergänzen, nicht erneut aus riesigen Gewichten laden.
    registry = pd.read_csv(ROOT/"prescriptive/scripts/results_100k/psp_register/register.csv").fillna("")
    (OUT/"historisches_ergebnisregister.csv").write_bytes((ROOT/"prescriptive/scripts/results_100k/psp_register/register.csv").read_bytes())
    for record in registry.to_dict('records'):
        path = record.get('modelldatei')
        a = next((a for a in artifacts if a['path']==path),None)
        if not a: continue
        a['registry_label'] = record['label'];a['registry_evidence'] = record
        r = runs.get(a['run_id'])
        if r:
            r.setdefault('registry_labels',[]).append(record['label'])
            for dest,key in [('train_cases','faelle_training'),('validation_cases','faelle_validierung'),('hidden','hidden'),('layers','schichten'),('dropout','dropout')]:
                if record.get(key)!="": r[dest]=record[key]
            if record.get('faelle_training')!="":r['case_counts_evidence']='Historisches Modellregister'
    train_data = json_file(ROOT/'prescriptive/scripts/results_100k/psp_gesamtuebersicht_20261114/trainingsdaten.json',[])
    for record in train_data:
        a=next((a for a in artifacts if a['path']==record['Modell']),None)
        if not a or not a['run_id']:continue
        r=runs[a['run_id']]
        for s in (record.get('summary') or {}).values():
            r.update(train_cases=s.get('Trainingsfälle'),validation_cases=s.get('Validierungsfälle'),case_counts_evidence='Historische Trainingszusammenfassung')
    # Für nicht protokollierte Fallzahlen reine Split-Arithmetik gesondert markieren.
    for r in runs.values():
        p = r.get('params_training') or r.get('params_saved') or {}
        if r.get('train_pool_cases') is not None and r.get('train_cases') is None:
            n = r['train_pool_cases'];limit=p.get('train_cases',0)
            share=.15/.8
            used=min(n,int(__import__('math').ceil(limit/(1-share)))) if limit else n
            nv=int(used*share)
            r.update(train_cases=used-nv,validation_cases=nv,case_counts_evidence='Berechnet aus protokollierter Fallzahl und Splitformel; keine nachträgliche Zählung')
    result={'created':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),'runs':list(runs.values()),'artifacts':artifacts}
    (OUT/'inventory.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,default=str))
    print('Trainingsläufe',len(runs),'mit Datenquelle',sum(bool(r.get('dataset_path')) for r in runs.values()),flush=True)
    print('Unzugeordnete Hauptdateien',[a['path'] for a in artifacts if not a['run_id'] and a['path'].startswith('prescriptive/models/')],flush=True)


if __name__ == '__main__':
    main()
