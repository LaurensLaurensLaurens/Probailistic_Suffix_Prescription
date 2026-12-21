"""Kontrollierte Validierungsstichprobe: Verlustanteile und erste Kopfverteilungen."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent/'validation_components'
OUT.mkdir(exist_ok=True)
ROOT=Path(__file__).resolve().parents[6]
sys.path.insert(0,str(ROOT))


def main():
    import prescriptive.scripts.probe_validation_feedback as probe
    probe.OUT=OUT;probe.N=256
    os.environ['MPLCONFIGDIR']=str(OUT/'matplotlib')
    import pandas as pd
    import torch
    from prescriptive.estimators.psp_model import PSPModel,ACTIVITY,TIME_COLUMNS
    torch.set_num_threads(1)
    with contextlib.redirect_stdout(io.StringIO()):model=PSPModel.load_checkpoint(str(OUT.parent.parent/'diagnose_ep12_20261205/checkpoint'))
    model.set_threads(1)
    encoded,targets,metadata=probe.prepare(model)
    rows=[];profiles=[]
    for epoch,path in ((12,OUT.parent.parent/'diagnose_ep12_20261205'),(20,OUT.parent)):
        if epoch==20:
            with contextlib.redirect_stdout(io.StringIO()):model.net=PSPModel._load_net(str(path/'checkpoint/last.pt'))
            model.net.eval()
        rows.extend(probe.evaluate(model,encoded,targets,metadata,epoch))
        for start in range(0,len(encoded),64):
            entries=encoded[start:start+64]
            cats,nums,static,mask=model._batch(entries,1)
            torch.manual_seed(19297+start)
            with torch.no_grad():
                prediction,hidden,_=model.net.inference(prefix=[cats,nums],static_inputs=static,mask=mask)
                logits=prediction[0][0][ACTIVITY+'_mean'].clone()
                logits[:,0]=-torch.inf
                logvar=prediction[1][0][ACTIVITY+'_var'].clamp(-6,6)
                std=(.5*logvar).exp()
                prob=logits.softmax(-1)
                noisy=torch.stack([(logits+std*torch.randn_like(logits)).softmax(-1) for _ in range(30)]).mean(0)
                truth=torch.cat([r[0][model.net.data_indices_dec[0][0]][:,:1] for r in targets[start:start+len(entries)]]).long().reshape(-1)
                _,time_logvars=model.net.decoder.numeric_prediction(hidden[0],truth)
                time_std=(.5*time_logvars[TIME_COLUMNS[1]+'_var']).exp().reshape(-1)
                top=logits.argmax(-1)
                for i in range(len(entries)):
                    profiles.append({'epoch':epoch,
                        'logit_std_mean':float(std[i,1:].mean()),
                        'logit_std_top':float(std[i,top[i]]),
                        'logit_std_true':float(std[i,truth[i]]),
                        'prob_top_mean_logits':float(prob[i].max()),
                        'entropy_mean_logits':float(torch.special.entr(prob[i]).sum()),
                        'entropy_noisy_logits':float(torch.special.entr(noisy[i]).sum()),
                        'gap_std_encoded':float(time_std[i])})
    frame=pd.DataFrame(rows);frame.to_csv(OUT/'per_case.csv',index=False)
    cols=['standard_loss','event_ce','event_error','case_elapsed_time_mse','event_elapsed_time_mse',
        'event_ce_first','event_error_first','case_elapsed_time_mse_first','event_elapsed_time_mse_first']
    summary=frame.groupby(['epoch','feedback'])[cols].mean().reset_index()
    profile=pd.DataFrame(profiles).groupby('epoch').mean().reset_index()
    result={'cases':len(metadata),'scope':'256 matched validation cases, one random prefix each; per-case means, EOS excluded. Not a reconstruction of the full logged validation loss. No training.',
        'loss_components':summary.to_dict('records'),'first_step_profiles':profile.to_dict('records')}
    (OUT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
