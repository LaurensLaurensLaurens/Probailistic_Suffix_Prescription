"""Disposable GPU timing probe; all weight updates are discarded."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
os.environ.update(PSP_CATALOG=str(OUT/'catalog.yaml'), OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
sys.path.insert(0,str(ROOT))
from prescriptive.helpers.datasets import add_paths
add_paths()
import numpy as np
import torch
from prescriptive.estimators.psp_model import PSPModel, _SilentWriter, _sequence_trainer, SEQUENCE
from loss.losses import Loss
from trainer.trainer import Trainer

torch.set_num_threads(2)
cache=ROOT/'prescriptive/scripts/results_100k/laurens_1_getrennte_decoder_20261205/tensor_cache/train'
meta=json.loads((cache/'metadata.json').read_text())
with contextlib.redirect_stdout(io.StringIO()):
    base=PSPModel.load(str(OUT/'base_model.pkl'))
ids=next(c[2] for c in base.reference.all_categories[0] if c[0]=='concept:name')
last=base.encoder_decoder.window_size-base.encoder_decoder.min_suffix_size-1
spec=meta['tensors']['cat_0']
activities=np.memmap(cache/'cat_0.bin',dtype=spec['dtype'],mode='r',shape=(meta['samples'],*spec['tail_shape']))
first=activities[:400000,last-1:last+1]
selected=np.flatnonzero((first[:,0]==ids['O_Created|complete'])&(first[:,1]==ids['O_Sent (mail and online)|complete']))[:256]
assert len(selected)==256
values={}
for name,spec in meta['tensors'].items():
    array=np.memmap(cache/(name+'.bin'),dtype=spec['dtype'],mode='r',shape=(meta['samples'],*spec['tail_shape']))
    values[name]=torch.from_numpy(np.array(array[selected],copy=True)).to('cuda')
result={}
for stage in ('A','B'):
    with contextlib.redirect_stdout(io.StringIO()):
        model=PSPModel.load(str(OUT/'base_model.pkl'))
    net=model.net.to('cuda')
    opt=torch.optim.AdamW(net.parameters(),lr=3e-5,weight_decay=0)
    scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(opt)
    scaler=base.encoder_decoder.continuous_encoders['event_elapsed_time']
    settings={**SEQUENCE,'eos_id':ids['EOS'],'window':base.encoder_decoder.window_size,
              'suffix':60,'gap_mean':float(scaler.mean_[0]),'gap_scale':float(scaler.scale_[0])}
    cls=Trainer if stage=='A' else _sequence_trainer(Trainer,settings)
    with contextlib.redirect_stdout(io.StringIO()):
        trainer=cls(torch.device('cuda'),net,base.reference,base.reference,Loss(),[],
            {'regularization_term':1e-4,'optimizer':opt,'scheduler':scheduler,'epochs':1,
             'mini_batches':256,'shuffle':True,'min_teacher_forcing_value':1.,'max_teacher_forcing_value':1.},
            60,_SilentWriter(),{'use_gradnorm':True,'number_tasks':3,'gn_alpha':1.5,'gn_learning_rate':1e-4})
    trainer.teacher_forcing_ratio=1.
    cats=[values[f'cat_{j}'] for j in range(3)]
    nums=[values[f'num_{j}'] for j in range(4)]
    if stage=='B':
        # A target is needed by CRPS; this probe measures cost, not model quality.
        nums.append(torch.full_like(nums[0],20.))
    prefixes=[[v[:,:-60] for v in cats],[v[:,:-60] for v in nums]]
    suffixes=[[v[:,-60:] for v in cats],[v[:,-60:] for v in nums]]
    static=trainer._prepare_static_inputs(values['static_cat'],values['static_num'])
    durations=[]
    for _ in range(4):
        torch.cuda.synchronize()
        started=time.monotonic()
        _,loss=trainer.train_epoch_gradnorm(prefixes,suffixes,eos_paddings=values['eos'][:,-60:],
                     prefix_mask=values['zero'][:,:-60],static_inputs=static)
        torch.cuda.synchronize()
        assert torch.isfinite(loss).all()
        durations.append(time.monotonic()-started)
    result[stage]={'seconds_per_batch':durations,'median_warm_seconds':float(np.median(durations[1:])),
                   'gpu_peak_mib':torch.cuda.max_memory_allocated()/2**20}
    del trainer,net,model,opt,scheduler,loss
    torch.cuda.empty_cache()
result.update(disposable=True,quality_measurement=False,batch_size=256)
(OUT/'benchmark_result.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
