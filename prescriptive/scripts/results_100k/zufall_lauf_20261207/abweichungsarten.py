"""Welche Alignment-Abweichungen (Log-/Modellzüge) treten auf: Bank, Zufall, echte RCT-Fälle, Laurens-1-Ziehungen (Ep. 12)."""
import sys, json, collections
from functools import lru_cache
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
from prescriptive.helpers.datasets import add_paths; add_paths()
import pandas as pd
from prescriptive.policies.konformanz_policy import _netz, MODELL, projektion_events, projektion_tokens
from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
from pm4py.objects.log.obj import Event, Trace
HERE = Path(__file__).parent
net, im, fm = _netz(MODELL)
P = alignments.Parameters

@lru_cache(maxsize=None)
def moves(spur):
    ali = alignments.apply_trace(Trace([Event({'concept:name': a}) for a in spur]), net, im, fm,
                                 parameters={P.ENABLE_BEST_WORST_COST: False})['alignment']
    out = []
    for log, mod in ali:
        if log == '>>' and mod is not None: out.append(f'fehlt: {mod}')          # Modellzug
        elif mod == '>>': out.append(f'zu viel: {log}')                          # Logzug
    return tuple(out)

def table(traces, name):
    per_case, total = collections.Counter(), collections.Counter()
    for spur in traces:
        m = moves(spur); total.update(m); per_case.update(set(m))
    n = len(traces)
    return pd.DataFrame([{'abweichung': k, f'{name}_faelle_pct': 100*per_case[k]/n, f'{name}_je_fall': total[k]/n} for k in total]).set_index('abweichung'), n

tok = lambda e: f"{e['concept:name']}|{e['lifecycle:transition']}"
R = ROOT/'prescriptive/policies/uncertainty_policy/results'
def sim_traces(folder):
    ev = pd.read_pickle(folder/'events.pkl').sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    return [projektion_events(g.to_dict('records')) for _, g in ev.groupby('case:concept:name')]
sources = {}
banks = [R/'online_200_ep22_q80_20261207_1144/bank'] + [R/f'online_joint_5x200_ep12_20261206/seed_{s}/bank' for s in (2026120621, 2026120622, 2026120623, 2026120624)]
sources['bank'] = [t for b in banks for t in sim_traces(b)]
sources['zufall'] = [t for s in (2026120521, 2026120621, 2026120622, 2026120623, 2026120624) for t in sim_traces(HERE/f'seed_{s}')]
D = ROOT/'prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005/diagnose_ep12_20261205/'
pre = pd.read_pickle(D/'prefixes.pkl'); pre_by = {(r.case, r.point): r for r in pre.itertuples()}
draws = [x for i in range(3) for x in pd.read_pickle(D/f'suffixes_chunk{i}.pkl') if x['option'] == x['observed']]
sources['modell_ep12'] = [projektion_tokens([tok(e) for e in pre_by[(x['case'], x['point'])].prefix] + [t[0] for t in s]) for x in draws for s in x['suffixes']]
raw = pd.read_pickle(ROOT/'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/log_raw.pkl')
raw = raw[raw['case:concept:name'].astype(str).isin({x['case'] for x in draws})].sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
sources['rct_echt'] = [projektion_tokens([tok(e) for e in g.to_dict('records')]) for _, g in raw.groupby('case:concept:name')]
tabs, ns = [], {}
for name, traces in sources.items():
    t, ns[name] = table(traces, name); tabs.append(t)
res = pd.concat(tabs, axis=1).fillna(0)
res = res.sort_values('bank_faelle_pct', ascending=False)
res.round(2).to_csv(HERE/'abweichungsarten.csv')
print('Fälle/Spuren:', ns)
cols = [c for c in res.columns if c.endswith('_faelle_pct')]
print(res[cols].round(1).head(25).to_string())
