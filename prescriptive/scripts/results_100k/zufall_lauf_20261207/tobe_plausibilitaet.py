"""Plausibilität von BPIC17_ToBe am echten BPIC17-Log (31.509 Fälle, Projektion A_/O_ complete, W_ start): Kernaussagen des Modells zählen."""
import sys, json, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
from prescriptive.helpers.datasets import add_paths, load_dataset; add_paths()
import pandas as pd
from prescriptive.policies.konformanz_policy import projektion_events
raw, _, _ = load_dataset('bpic17')
raw = raw.sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
T = [projektion_events(g.to_dict('records')) for _, g in raw.groupby('case:concept:name', sort=False)]
n = len(T)
def share(pred, base=None):
    base = [t for t in T if (base is None or base(t))]
    return round(100*sum(pred(t) for t in base)/max(len(base), 1), 1), len(base)
first = lambda t, a: t.index(a) if a in t else None
def before(a, b):
    return lambda t: a in t and b in t and t.index(a) < t.index(b)
checks = {
 'W_Complete application beginnt VOR A_Concept (Modell: danach)': share(before('W_Complete application', 'A_Concept'), lambda t: 'A_Concept' in t and 'W_Complete application' in t),
 'A_Concept kommt vor (Modell: jeder Fall)': share(lambda t: 'A_Concept' in t),
 'A_Concept genau einmal (unter Fällen mit A_Concept)': share(lambda t: t.count('A_Concept') == 1, lambda t: 'A_Concept' in t),
 'A_Complete genau einmal (unter Fällen mit A_Complete)': share(lambda t: t.count('A_Complete') == 1, lambda t: 'A_Complete' in t),
 'W_Call after offers beginnt vor A_Complete': share(before('W_Call after offers', 'A_Complete'), lambda t: 'A_Complete' in t),
 'mehr als ein Angebot (O_Create Offer >= 2)': share(lambda t: t.count('O_Create Offer') >= 2),
 'zweites Angebot erstellt, bevor das erste versendet': share(lambda t: (lambda c, s: len(c) >= 2 and (not s or c[1] < s[0]))([i for i, a in enumerate(t) if a == 'O_Create Offer'], [i for i, a in enumerate(t) if a.startswith('O_Sent')]), lambda t: t.count('O_Create Offer') >= 2),
 'neues Angebot nach A_Complete ohne vorheriges O_Cancelled': share(lambda t: any(a == 'O_Create Offer' and i > t.index('A_Complete') and 'O_Cancelled' not in t[t.index('A_Complete'):i] for i, a in enumerate(t)), lambda t: 'A_Complete' in t and any(a == 'O_Create Offer' and i > t.index('A_Complete') for i, a in enumerate(t))),
 'O_Returned VOR A_Validating (Modell: danach)': share(before('O_Returned', 'A_Validating'), lambda t: 'O_Returned' in t and 'A_Validating' in t),
 'W_Validate application beginnt vor A_Validating': share(before('W_Validate application', 'A_Validating'), lambda t: 'A_Validating' in t),
 'A_Incomplete vor W_Call incomplete files (Modell: danach)': share(before('A_Incomplete', 'W_Call incomplete files'), lambda t: 'A_Incomplete' in t and 'W_Call incomplete files' in t),
 'O_Accepted vor A_Pending': share(before('O_Accepted', 'A_Pending'), lambda t: 'A_Pending' in t and 'O_Accepted' in t),
 'O_Cancelled nach A_Pending (Modell: nur vorher)': share(lambda t: 'O_Cancelled' in t[t.index('A_Pending'):], lambda t: 'A_Pending' in t),
 'A_Cancelled vor allen O_Cancelled (Abbruch)': share(lambda t: all(i > t.index('A_Cancelled') for i, a in enumerate(t) if a == 'O_Cancelled'), lambda t: 'A_Cancelled' in t),
 'W_Handle leads nur nach A_Submitted': share(before('A_Submitted', 'W_Handle leads'), lambda t: 'W_Handle leads' in t),
}
dfg = collections.Counter((a, b) for t in T for a, b in zip(t, t[1:]))
out = {'cases': n, 'checks_pct_and_base': checks, 'top_directly_follows': [[f'{a} → {b}', c] for (a, b), c in dfg.most_common(30)]}
(Path(__file__).parent/'tobe_plausibilitaet.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
for k, v in checks.items(): print(f'{v[0]:6.1f} %  (von {v[1]:6d})  {k}')
