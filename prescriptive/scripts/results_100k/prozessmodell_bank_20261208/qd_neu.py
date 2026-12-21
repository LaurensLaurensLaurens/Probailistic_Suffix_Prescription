"""Historisches P90 der Abweichungen q_D je Wahlpunkt mit dem Bank-Soll-Modell (2026-12-08): gleiche Besuche wie
cv2_revision02_20261208/vorbereitung.py (besuche.pkl, nur Trainingsfälle), D_hist neu gegen BPIC17_ToBe_bank.bpmn. Ausgabe qd_neu.md"""
import importlib.util, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('bewerten', HERE/'bewerten.py'); bw = importlib.util.module_from_spec(spec); sys.modules['bewerten'] = bw; spec.loader.exec_module(bw)
PREP = bw.ROOT/'prescriptive/scripts/results_100k/cv2_revision02_20261208'

def main():
    os.environ['PSP_CATALOG'] = str(bw.sp.CATALOG)
    sys.path[:0] = [str(bw.ROOT), str(bw.ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from prescriptive.policies.uncertainty_policy.cv2_policy import p90
    visits = pd.read_pickle(PREP/'besuche.pkl')
    train = visits[~visits.test]
    real = bw.real_traces()
    unique = sorted({real[c] for c in train.case.unique()})
    out = {}
    for name, path in (('alt', bw.ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn'), ('neu', bw.ROOT/'process_models/BPIC17_ToBe_bank.bpmn')):
        with Pool(16, initializer=bw._init, initargs=(str(path),)) as pool:
            costs = dict(zip(unique, pool.map(bw.cost, unique, chunksize=20)))
        d = train.case.map(lambda c: costs[real[c]])
        out[name] = {p: (p90(d[train.point == p].to_numpy()), float(d[train.point == p].mean())) for p in sorted(train.point.unique())}
    lines = ['# q_D je Punkt (historisches P90, nächster Rang; Trainingsfälle), altes gegen neues Modell', '',
             '| Punkt | q_D alt | Mittel D alt | q_D neu | Mittel D neu |', '|---|---|---|---|---|']
    lines += [f"| {p} | {out['alt'][p][0]:.0f} | {out['alt'][p][1]:.2f} | {out['neu'][p][0]:.0f} | {out['neu'][p][1]:.2f} |" for p in out['alt']]
    (HERE/'qd_neu.md').write_text('\n'.join(lines)+'\n'); print('\n'.join(lines))

if __name__ == '__main__':main()
