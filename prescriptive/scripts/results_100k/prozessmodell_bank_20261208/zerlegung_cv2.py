"""Woher kommen Zeitgewinn und Conformance-Verlust von cv2 (Revision 02)? (2026-12-08)
Fälle des Policy-Arms nach ausgeführten Eingriffen gruppiert (Konzept-Fast-Track / nur nach Vervollständigung / sonst), gepaart mit
demselben Fall im Bank-Arm (Fallnummer): Δ Durchlaufzeit, Δ konform unter altem (V0) und neuem Modell (V3). Ausgabe zerlegung_cv2.md"""
import importlib.util, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('bewerten', HERE/'bewerten.py'); bw = importlib.util.module_from_spec(spec); sys.modules['bewerten'] = bw; spec.loader.exec_module(bw)
sp = bw.sp
RUN = sp.RES/'cv2_olsv_12seeds_20261208'

def main():
    os.environ['PSP_CATALOG'] = str(sp.CATALOG)
    sys.path[:0] = [str(bw.ROOT), str(bw.ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    arms = sp.arm_events()
    rows = []
    for s in sp.SEEDS:
        b = pd.read_csv(RUN/f'seed{s}/bank/cases.csv'); o = pd.read_csv(RUN/f'seed{s}/online/cases.csv')
        b['n'] = b.case.map(sp.number); o['n'] = o.case.map(sp.number)
        m = b.merge(o, on='n', suffixes=('_b', '_o'))
        dec = pd.DataFrame(json.loads((RUN/f'seed{s}/online/audit/decisions.json').read_text()))
        dec['n'] = dec.case.map(sp.number)
        k = set(dec[(dec.point == 'annehmen_bei_konzept') & (dec.reason == 'intervention')].n)
        v = set(dec[(dec.point == 'annehmen_nach_vervollstaendigung') & (dec.reason == 'intervention')].n)
        for r in m.itertuples():
            rows.append({'seed': s, 'n': r.n, 'gruppe': 'Konzept-Fast-Track' if r.n in k else ('nur nach Vervollst.' if r.n in v else 'sonst'),
                         'dT': r.cycle_days_b-r.cycle_days_o, 'tb': arms['Bank', s][r.n], 'to': arms['cv2 (Revision 02)', s][r.n]})
    f = pd.DataFrame(rows)
    unique = sorted(set(f.tb) | set(f.to))
    for v in ('V0', 'V3'):
        with Pool(16, initializer=bw._init, initargs=(str(HERE/f'varianten/{v}.bpmn'),)) as pool:
            c = dict(zip(unique, pool.map(bw.cost, unique, chunksize=20)))
        f[f'dk_{v}'] = 100*(np.array([c[t] == 0 for t in f.to], int)-np.array([c[t] == 0 for t in f.tb], int))
    g = f.groupby('gruppe').agg(Anteil=('n', lambda x: len(x)/len(f)), dT=('dT', 'mean'), dk_V0=('dk_V0', 'mean'), dk_V3=('dk_V3', 'mean'))
    g['Beitrag_dT_je_Fall'] = g.Anteil*g.dT; g['Beitrag_dk_V0'] = g.Anteil*g.dk_V0; g['Beitrag_dk_V3'] = g.Anteil*g.dk_V3
    lines = ['# Zerlegung cv2 gegen Bank nach Eingriffsart (gepaart je Fall, 12 Seeds × 200)', '',
             '| Gruppe | Anteil | Δ Zeit (d, + = schneller) | Δ konform V0 (pp) | Δ konform V3 (pp) | Beitrag Zeit | Beitrag konform V0 | Beitrag konform V3 |',
             '|---|---|---|---|---|---|---|---|']
    lines += [f'| {i} | {r.Anteil:.3f} | {r.dT:+.2f} | {r.dk_V0:+.1f} | {r.dk_V3:+.1f} | {r.Beitrag_dT_je_Fall:+.2f} | {r.Beitrag_dk_V0:+.1f} | {r.Beitrag_dk_V3:+.1f} |'
              for i, r in g.iterrows()]
    lines += ['', f'Summe: Zeit {g.Beitrag_dT_je_Fall.sum():+.2f} d, konform V0 {g.Beitrag_dk_V0.sum():+.1f} pp, V3 {g.Beitrag_dk_V3.sum():+.1f} pp']
    (HERE/'zerlegung_cv2.md').write_text('\n'.join(lines)+'\n'); print('\n'.join(lines))

if __name__ == '__main__':main()
