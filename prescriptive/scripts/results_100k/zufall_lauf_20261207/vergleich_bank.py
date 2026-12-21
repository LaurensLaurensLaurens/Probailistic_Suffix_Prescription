"""Zufallslauf gegen Bank (gleiche Seeds/Fälle): Durchlaufzeit, Konformität, Fitness; gepaart je Fall, Mittel über Seeds."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
from prescriptive.helpers.datasets import add_paths; add_paths()
import numpy as np, pandas as pd
from prescriptive.policies.konformanz_policy import projektion_events
HERE = Path(__file__).parent
R = ROOT/'prescriptive/policies/uncertainty_policy/results'
BANK = {2026120521: R/'online_200_ep22_q80_20261207_1144/bank'} | {s: R/f'online_joint_5x200_ep12_20261206/seed_{s}/bank' for s in (2026120621, 2026120622, 2026120623, 2026120624)}
def load(folder, fitness=None):
    c = pd.read_csv(folder/'cases.csv'); c['nr'] = c.case.str.rsplit('_', n=1).str[-1].astype(int)
    if 'fitness' not in c:
        ev = pd.read_pickle(folder/'events.pkl')
        L = {str(k): len(projektion_events(g.to_dict('records'))) for k, g in ev.groupby('case:concept:name')}
        c['fitness'] = 1 - c.conformance_deviations/(c.case.map(L)+3)
    return c.set_index('nr')
rows = []
for seed, bank in BANK.items():
    b, z = load(bank), load(HERE/f'seed_{seed}')
    assert (b.index == z.index).all() and np.allclose(b['case:RequestedAmount'], z['case:RequestedAmount'])
    d = z.cycle_days - b.cycle_days
    rows.append({'seed': seed, 'bank_days': b.cycle_days.mean(), 'random_days': z.cycle_days.mean(),
                 'random_minus_bank_days': d.mean(), 'paired_se_days': d.std(ddof=1)/np.sqrt(len(d)),
                 'bank_conf_pct': 100*b.conformant.mean(), 'random_conf_pct': 100*z.conformant.mean(),
                 'bank_dev': b.conformance_deviations.mean(), 'random_dev': z.conformance_deviations.mean(),
                 'bank_fitness': b.fitness.mean(), 'random_fitness': z.fitness.mean()})
t = pd.DataFrame(rows); m = t.drop(columns='seed').mean(); se = t.drop(columns='seed').std(ddof=1)/np.sqrt(len(t))
print(t.round(3).to_string(index=False)); print('MEAN', m.round(4).to_dict()); print('SE between seeds', se.round(4).to_dict())
t.to_csv(HERE/'vergleich_bank.csv', index=False)
(HERE/'vergleich_bank.json').write_text(json.dumps({'per_seed': rows, 'mean': m.to_dict(), 'se_between_seeds': se.to_dict()}, indent=2))
