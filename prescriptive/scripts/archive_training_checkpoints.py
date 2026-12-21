"""Archiviert die atomaren resume.pt-Stände eines bereits laufenden Trainings.

Das Trainingsverzeichnis wird ausschließlich gelesen. Jeder Epochenordner enthält
den vollständigen Resume-Zustand und einen damit gewichtsgleichen last.pt für
PSPModel.load_checkpoint. model.pkl wird einmal kopiert und je Epoche verlinkt.
Der Begleiter braucht keinen Eingriff in den bereits gestarteten Python-Prozess.
"""
import argparse
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
from zoneinfo import ZoneInfo

os.environ['CUDA_VISIBLE_DEVICES']=''
for name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[name]='1'
import torch
torch.set_num_threads(1)


def now():
    return datetime.now(ZoneInfo('Europe/Vienna')).isoformat()


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def write_json(path,value):
    temp=path.with_name(path.name+'.tmp')
    temp.write_text(json.dumps(value,ensure_ascii=False,indent=2))
    os.replace(temp,path)


def same_weights(a,b):
    assert a.keys()==b.keys(),'Unterschiedliche Netzparameter'
    for key in a:
        torch.testing.assert_close(a[key],b[key],rtol=0,atol=0,equal_nan=True)


class Archive:
    def __init__(self,source,target,first,last):
        self.source=source.resolve();self.target=target.resolve()
        self.first,self.last=first,last
        assert self.source!=self.target
        self.target.mkdir(parents=True,exist_ok=True)
        self.lock=(self.target/'.archive.lock').open('a')
        fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        self.last_seen=None
        self.last_signature=None
        self.error=None
        self.initialize()

    def note(self,message):
        print(now(),message,flush=True)

    def initialize(self):
        spec_path=self.target/'archive.json'
        if spec_path.exists():
            spec=json.loads(spec_path.read_text())
            assert spec['source']==str(self.source)
            assert (spec['first_epoch'],spec['last_epoch'])==(self.first,self.last)
            assert sha(self.target/'model.pkl')==spec['metadata_sha256']
            assert sha(self.target/'net_template.pt')==spec['template_sha256']
        else:
            # last.pt wird nicht atomar geschrieben: nur für diese einmalige
            # Konfigurationserfassung mit den atomaren Resume-Gewichten abgleichen.
            with tempfile.TemporaryDirectory(prefix='.initialize-',dir=self.target) as td:
                temp=Path(td)
                for attempt in range(10):
                    try:
                        shutil.copyfile(self.source/'resume.pt',temp/'resume.pt')
                        state=torch.load(temp/'resume.pt',map_location='cpu',weights_only=False)
                        net=torch.load(self.source/'last.pt',map_location='cpu',weights_only=False)
                        same_weights(state['model'],net['model_state_dict'])
                        break
                    except (EOFError,RuntimeError,AssertionError):
                        if attempt==9:raise
                        time.sleep(2)
                template={k:v for k,v in net.items() if k!='model_state_dict'}
                torch.save({'checkpoint_fields':template,
                            'shapes':{k:tuple(v.shape) for k,v in state['model'].items()}},temp/'net_template.pt')
                shutil.copyfile(self.source/'model.pkl',temp/'model.pkl')
                spec={'created':now(),'source':str(self.source),'first_epoch':self.first,'last_epoch':self.last,
                      'initial_reference_epoch':int(state['epoch']),'metadata_sha256':sha(temp/'model.pkl'),
                      'template_sha256':sha(temp/'net_template.pt'),
                      'contents':'resume.pt unverändert kopiert; last.pt mit identischen Gewichten aus resume.pt:model; gemeinsame unveränderte model.pkl',
                      'training_source_access':'read-only'}
                for name in ('model.pkl','net_template.pt'):os.replace(temp/name,self.target/name)
                write_json(spec_path,spec)
        data=torch.load(self.target/'net_template.pt',map_location='cpu',weights_only=False)
        self.template,self.shapes=data['checkpoint_fields'],data['shapes']
        self.note(f'Archiv bereit: Epochen {self.first}–{self.last}; Quelle {self.source}')

    def epochs(self):
        return sorted(int(p.name[2:]) for p in self.target.glob('ep[0-9][0-9][0-9]')
                      if (p/'snapshot.json').exists())

    def status(self,state='watching'):
        epochs=self.epochs()
        missing=[e for e in range(self.first,min(self.last,self.last_seen or self.first-1)+1) if e not in epochs]
        value={'updated':now(),'status':state,'pid':os.getpid(),'source':str(self.source),
               'first_epoch':self.first,'last_epoch':self.last,'last_seen_epoch':self.last_seen,
               'archived_epochs':epochs,'missing_completed_epochs':missing,'last_error':self.error,
               'poll_seconds':getattr(self,'poll',None)}
        write_json(self.target/'status.json',value)
        return value

    def capture(self):
        source=self.source/'resume.pt'
        stat=source.stat()
        signature=(stat.st_ino,stat.st_size,stat.st_mtime_ns)
        if signature==self.last_signature:return None
        # rename des Trainers garantiert: dieser offene Datei-Inhalt ist ein
        # vollständiger Stand, auch wenn währenddessen die nächste Epoche endet.
        with tempfile.TemporaryDirectory(prefix='.capture-',dir=self.target) as td:
            temp=Path(td)
            shutil.copyfile(source,temp/'resume.pt')
            state=torch.load(temp/'resume.pt',map_location='cpu',weights_only=False)
            epoch=int(state['epoch'])
            self.last_seen=epoch
            if self.first<=epoch<=self.last:
                target=self.target/f'ep{epoch:03d}'
                digest=sha(temp/'resume.pt')
                if target.exists():
                    old=json.loads((target/'snapshot.json').read_text())
                    assert old['sha256']['resume.pt']==digest,f'Epoche {epoch} bereits mit anderen Gewichten archiviert'
                else:
                    assert set(state['model'])==set(self.shapes)
                    assert all(tuple(v.shape)==self.shapes[k] for k,v in state['model'].items())
                    checkpoint={**self.template,'model_state_dict':state['model']}
                    torch.save(checkpoint,temp/'last.pt')
                    saved=torch.load(temp/'last.pt',map_location='cpu',weights_only=False)
                    same_weights(state['model'],saved['model_state_dict'])
                    (temp/'model.pkl').symlink_to('../model.pkl')
                    meta={'epoch':epoch,'teacher_forcing':state['teacher_forcing'],'created':now(),
                          'source':str(self.source),'resume_byte_preserved':True,
                          'last_weights_identical_to_resume':True,
                          'last_serialization':'Aus exakt diesen Resume-Gewichten und unveränderter Netzkonfiguration erzeugt',
                          'tf_step':state.get('tf_step'),'tf_hold_epochs':state.get('tf_hold_epochs'),
                          'sha256':{'resume.pt':digest,'last.pt':sha(temp/'last.pt'),'model.pkl':sha(self.target/'model.pkl')}}
                    write_json(temp/'snapshot.json',meta)
                    os.rename(temp,target)
                    self.note(f'Gesichert: Epoche {epoch}, TF {state["teacher_forcing"]:.2f} → {target.name}')
            self.last_signature=signature
            self.error=None
            return epoch

    def run(self,poll,trainer_pid=None,once=False):
        self.poll=poll
        self.note(f'Begleiter aktiv, PID {os.getpid()}, Prüfung alle {poll:g} Sekunden')
        while True:
            try:
                self.capture()
            except Exception as error:
                self.error=f'{type(error).__name__}: {error}'
                self.note(self.error)
            status=self.status('error_retrying' if self.error else 'watching')
            if set(range(self.first,self.last+1))<=set(status['archived_epochs']):
                self.status('complete');self.note('Alle angeforderten Epochen archiviert');return
            if once:
                self.status('one_shot_complete')
                return
            if trainer_pid:
                try:os.kill(trainer_pid,0)
                except ProcessLookupError:
                    self.status('trainer_stopped_incomplete')
                    self.note('Trainer beendet; fehlende Epochen siehe status.json');return
            time.sleep(poll)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--first-epoch',type=int,required=True)
    p.add_argument('--last-epoch',type=int,required=True)
    p.add_argument('--poll',type=float,default=5)
    p.add_argument('--trainer-pid',type=int)
    p.add_argument('--once',action='store_true')
    a=p.parse_args()
    if not 1<=a.first_epoch<=a.last_epoch or a.poll<=0:p.error('Ungültiger Epochenbereich oder Prüfintervall')
    Archive(a.source,a.archive,a.first_epoch,a.last_epoch).run(a.poll,a.trainer_pid,a.once)
