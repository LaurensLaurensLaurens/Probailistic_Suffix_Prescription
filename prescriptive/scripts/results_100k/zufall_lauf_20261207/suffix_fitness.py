"""Fitness gezogener Suffixe (Laurens-1 Ep. 12, Diagnose-Ziehungen) vs echte Fälle derselben Präfixe (v5 RCT, gehaltene Testfälle)."""
import sys,os,json
ROOT='/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription'
sys.path[:0]=[ROOT,ROOT+'/process-simulation-engine']
from prescriptive.helpers.datasets import add_paths; add_paths()
import numpy as np,pandas as pd
from prescriptive.policies.konformanz_policy import abweichungen,projektion_tokens,projektion_events
D=ROOT+'/prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep12_20261205/'
MODEL_MIN=3  # kürzester Modellweg (Modellzüge für leere Spur)
pre=pd.read_pickle(D+'prefixes.pkl')
pre_by={(r.case,r.point):r for r in pre.itertuples()}
draws=[x for i in range(3) for x in pd.read_pickle(D+f'suffixes_chunk{i}.pkl')]
tok=lambda e:f"{e['concept:name']}|{e['lifecycle:transition']}"
def fit(spur):
    d=abweichungen(spur); return d,1-d/(len(spur)+MODEL_MIN)
rows=[]
for x in draws:
    if x['option']!=x['observed']: continue
    r=pre_by[(x['case'],x['point'])]
    ptoks=[tok(e) for e in r.prefix]
    res=[fit(projektion_tokens(ptoks+[t[0] for t in s])) for s in x['suffixes']]
    pdev=abweichungen(projektion_events(r.prefix)) if False else None
    rows.append({'case':x['case'],'point':x['point'],'draws':len(res),
                 'pred_dev':np.mean([a for a,_ in res]),'pred_fit':np.mean([b for _,b in res]),
                 'pred_conf':np.mean([a==0 for a,_ in res]),'pred_fit_all':[b for _,b in res],
                 'pred_len':np.mean([len(projektion_tokens(ptoks+[t[0] for t in s])) for s in x['suffixes']])})
df=pd.DataFrame(rows)
raw=pd.read_pickle(ROOT+'/prescriptive/data/rct_bpic17_sim_v5_kontext_60k/log_raw.pkl')
raw=raw[raw['case:concept:name'].astype(str).isin(set(df.case))].sort_values(['case:concept:name','time:timestamp'],kind='stable')
real={}
for c,g in raw.groupby('case:concept:name'):
    spur=projektion_tokens([tok(e) for e in g.to_dict('records')]); d,f=fit(spur); real[str(c)]=(d,f,len(spur))
df['real_dev']=df.case.map(lambda c:real[c][0]); df['real_fit']=df.case.map(lambda c:real[c][1]); df['real_len']=df.case.map(lambda c:real[c][2])
allpred=np.concatenate(df.pred_fit_all.values)
out={'prefix_rows':len(df),'cases':df.case.nunique(),'draws_per_row':int(df.draws.iloc[0]),
 'real':{'mean_fit':df.real_fit.mean(),'q25_fit':float(np.quantile(df.real_fit,.25)),'median_fit':float(df.real_fit.median()),
         'conformant':float((df.real_dev==0).mean()),'mean_dev':df.real_dev.mean(),'mean_len':df.real_len.mean()},
 'drawn':{'mean_fit':float(allpred.mean()),'q25_fit':float(np.quantile(allpred,.25)),'median_fit':float(np.median(allpred)),
          'conformant':float(df.pred_conf.mean()),'mean_dev':df.pred_dev.mean(),'mean_len':df.pred_len.mean()},
 'share_rows_pred_mean_fit_below_real_q25':float((df.pred_fit<np.quantile(df.real_fit,.25)).mean()),
 'spearman_pred_vs_real_fit':float(df[['pred_fit','real_fit']].corr('spearman').iloc[0,1]),
 'spearman_pred_vs_real_dev':float(df[['pred_dev','real_dev']].corr('spearman').iloc[0,1])}
by=df.groupby('point').agg(n=('case','size'),real_fit=('real_fit','mean'),pred_fit=('pred_fit','mean'),real_dev=('real_dev','mean'),pred_dev=('pred_dev','mean'),
    real_conf=('real_dev',lambda x:(x==0).mean()),pred_conf=('pred_conf','mean'))
print(json.dumps(out,indent=1)); print(by.round(3).to_string())
df.drop(columns='pred_fit_all').to_csv(sys.argv[1],index=False)
