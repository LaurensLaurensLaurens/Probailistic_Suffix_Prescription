"""Revision 04 in v5 (2026-12-09): epistemische Schwellen τ_T, τ_D für die 11 Optionsnetze von Laurens-1TF1 ep15.

Verfahren unverändert aus cv2_revision02_20261208/kalibrierung.py bzw. cv3_revision03_20261208/kalibrierung.py (Schritt 1):
je Entscheidung und Option produktive Ziehungen K 10 × J 30 (gemeinsame Decoder-Maske, wie im Lauf) und gekoppelte
Referenzziehungen K_ref 50 × J_ref 100 (Maskensätze 10–59, dieselbe Decoder-Maske, gemeinsame Zufallszahlen);
Abdeckung C = Anteil der Referenz-Maskenmittel innerhalb ±10 % von μ_T bzw. ±0,25 von μ_D; τ = größte beobachtete
Schwelle mit mittlerer Abdeckung der akzeptierten ≥ 0,75 (Kalibrierrolle), geprüft auf der Validierungsrolle.
Anders als im echten Log: v5-Netze über cv_option_sampler (NetworkRouter, erzwungene erste Decoder-Option wie im
CV/ERM-Lauf der 11 Netze), v5-RCT60k-Log, Prozessmodell BPIC17_ToBe_angepasst.bpmn, 5 Punkte (250 Entscheidungen).
Keine q_crit (Revision 04 braucht keine).
Aufruf: process-simulation-engine/.venv/bin/python .../cv4_v5_20261209/kalibrierung.py [--analyse-only] [--limit N] [--workers N]
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OL11 = ROOT/'prescriptive/scripts/results_100k/laurens_1tf1_ep15_ol11_20261208_105536'
BUNDLE = OL11/'checkpoint_bundle'
CATALOG = str(OL11/'policy/catalog.yaml')
LOG = ROOT/'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/log_raw.pkl'
PROCESS_MODEL = str(ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
K, J, K_REF, J_REF, HORIZON = 10, 30, 50, 100, 100
GROUPS_REF = K+K_REF
SPLITS, REF_BLOCK = 7, 500
TOL_T, TOL_D, TARGET = .10, .25, .75
NOISE_OFFSET = 10**6
SEED = 20261209
COMMON = False
HASHES = []


def _patch():
    """Wie Revision 02: gemeinsame Decoder-Maske immer in der produktiven Form (10 Sätze), gekoppelte Zufallszahlen der Referenz."""
    import hashlib
    from prescriptive.estimators import grouped_dropout as gd
    original = gd.FixedMaskSession.__init__
    if getattr(original, '_cv2_common', False):return
    generate = gd.FixedMaskSession._generate

    def _generate(self, key, original_sampler, device, shared=False):
        if not shared:return generate(self, key, original_sampler, device, shared)
        groups = self.groups
        self.groups = K
        try:
            out = generate(self, key, original_sampler, device, shared)
        finally:
            self.groups = groups
        digest = hashlib.sha1(b''.join(t[:, :1].detach().cpu().numpy().tobytes() for t in out)).hexdigest()
        HASHES.append(f"{key.split(':', 1)[1]}:{digest[:16]}")
        return out
    gd.FixedMaskSession._generate = _generate

    def init(self, *args, **kwargs):
        original(self, *args, **kwargs)
        if COMMON:
            self.row_indices = (NOISE_OFFSET+np.arange(self.cases)[:, None]*self.inner+(self.indices % self.inner)[None, :]).reshape(-1)
    init._cv2_common = True
    gd.FixedMaskSession.__init__ = init


def _init(routes, caps, default_cap):
    from prescriptive.policies.uncertainty_policy import cv_option_sampler as cvos
    cvos._initialize(routes, CATALOG, K, PROCESS_MODEL, caps, default_cap)
    _patch()


def _job(job):
    """job = (Punkt, Prefix, Option, Saat, Gesamtzahl, Beginn, Ende, Horizont, Maskensätze, gemeinsame Zufallszahlen)."""
    global COMMON
    from prescriptive.policies.uncertainty_policy import cv_option_sampler as cvos
    from prescriptive.policies.uncertainty_policy.cv_sampler import _sample
    point, events, option, seed, total, begin, end, horizon, groups, common = job
    net = cvos.ROUTER.get(point, option)
    net.params['fixed_dropout_masks'] = {'groups': groups, 'decoder_masks': 'shared'}
    COMMON = common
    HASHES.clear()
    try:
        out = _sample(net, cvos.PROCESS_MODEL, cvos.CAPS, cvos.DEFAULT_CAP, (events, option, seed, total, begin, end, horizon))
        out['mask_hashes'] = sorted(set(HASHES))
        return out
    finally:
        COMMON = False
        net.params['fixed_dropout_masks'] = {'groups': K, 'decoder_masks': 'shared'}


def prefix(events):
    return [{k: v for k, v in e.items() if k != 'outcome' and not (isinstance(v, float) and np.isnan(v))} for e in events]


def jobs_for(d):
    out = []
    for option in d['options']:
        for x in np.array_split(np.arange(K*J), SPLITS):
            out.append(('prod', option, (d['point'], d['prefix'], option, d['seed'], K*J, int(x[0]), int(x[-1])+1, HORIZON, K, False)))
        for b in range(K*J_REF, GROUPS_REF*J_REF, REF_BLOCK):
            out.append(('ref', option, (d['point'], d['prefix'], option, d['seed'], GROUPS_REF*J_REF, b, b+REF_BLOCK, HORIZON, GROUPS_REF, True)))
    return out


def decision_list(limit=0):
    calibration = pd.read_csv(HERE/'kalibrier_faelle.csv')
    if limit:calibration = calibration.groupby('point').head(limit)
    return [{'key': f'{r.Index:03d}_{r.point}', 'case': str(r.case), 'point': r.point, 'role': r.role, 'label': r.label,
             'T_hist': r.T_hist, 'D_hist': int(r.D_hist), 'time': float(r.time), 'index': int(r.index),
             'seed': int(np.random.default_rng([SEED, r.Index]).integers(2**31-1))} for r in calibration.itertuples()]


def sample(args, out):
    os.environ['PSP_CATALOG'] = CATALOG
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import interventions
    from preprocessing import preprocess
    from prescriptive.policies.uncertainty_policy.cv_option_sampler import load_routes
    ref = json.loads((HERE/'referenz.json').read_text())
    caps = {str(k): float(v) for k, v in ref['gap_caps_days'].items()}
    specs = {p.name: tuple(p.options) for p in interventions.choice_points('bpic17') if p.kind == 'control_flow'}
    routes = load_routes(BUNDLE)
    decisions = decision_list(args.limit)
    log = preprocess('bpic17', pd.read_pickle(LOG), verbose=False)
    log['case:concept:name'] = log['case:concept:name'].astype(str)
    log = log[log['case:concept:name'].isin({d['case'] for d in decisions})].sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    by_case = {c: part.to_dict('records') for c, part in log.groupby('case:concept:name', sort=False)}
    for d in decisions:
        events = by_case[d['case']][:d['index']+1]
        exact = pd.Timestamp(events[-1]['time:timestamp']).value/1e9
        if abs(exact-d['time']) > 1e-3:raise ValueError(f"{d['case']}: Zeit passt nicht")
        d.update(time=float(exact), prefix=prefix(events), options=list(specs[d['point']]))
    (out/'ziehungen').mkdir(parents=True, exist_ok=True)
    todo = [d for d in decisions if not (out/'ziehungen'/f"{d['key']}.npz").exists()]
    started = time.perf_counter()
    ctx = multiprocessing.get_context('spawn')
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=ctx, initializer=_init,
                             initargs=(routes, caps, float(ref['default_gap_cap_days']))) as pool:
        for start in range(0, len(todo), 10):
            batch = todo[start:start+10]
            plan = [(d['key'], *j) for d in batch for j in jobs_for(d)]
            rows = list(pool.map(_job, [p[3] for p in plan], chunksize=1))
            control = json.loads((out/'kontrolle.json').read_text()) if (out/'kontrolle.json').exists() else []
            for d in batch:
                arrays = {}
                for option in d['options']:
                    hashes = {}
                    for kind, shape in (('prod', (K, J)), ('ref', (K_REF, J_REF))):
                        sel = [r for p, r in zip(plan, rows) if p[0] == d['key'] and p[1] == kind and p[2] == option]
                        hashes[kind] = sorted(set(h for r in sel for h in r['mask_hashes']))
                        for f in ('T', 'D', 'T_raw', 'truncated', 'capped', 'length'):
                            arrays[f'{kind}|{option}|{f}'] = np.concatenate([np.asarray(r[f]) for r in sel]).reshape(shape)
                    control.append({'key': d['key'], 'point': d['point'], 'option': option, 'decoder_layers': len(hashes['prod']),
                                    'decoder_mask_identical': bool(hashes['prod'] and hashes['prod'] == hashes['ref'])})
                    if not control[-1]['decoder_mask_identical']:raise RuntimeError(f"Decoder-Maske weicht ab: {d['key']} {option}")
                np.savez_compressed(out/'ziehungen'/f"{d['key']}.npz", **arrays)
                meta = {k: v for k, v in d.items() if k != 'prefix'}
                (out/'ziehungen'/f"{d['key']}.json").write_text(json.dumps(meta, ensure_ascii=False))
            (out/'kontrolle.json').write_text(json.dumps(control, indent=1, ensure_ascii=False))
            done = start+len(batch)
            elapsed = time.perf_counter()-started
            (out/'fortschritt.json').write_text(json.dumps({'done': done, 'todo': len(todo), 'seconds': elapsed,
                'eta_minutes': elapsed/done*(len(todo)-done)/60, 'updated': pd.Timestamp.now(tz='Europe/Vienna').isoformat()}))
            print(f'{done}/{len(todo)} Entscheidungen, {elapsed/60:.1f} min', flush=True)


def coverage(Y, tol, relative):
    m = Y.mean(axis=1)
    M = float(m.mean())
    half = tol*abs(M) if relative else tol
    a, b = Y[:, :Y.shape[1]//2].mean(axis=1), Y[:, Y.shape[1]//2:].mean(axis=1)
    da, db = a-a.mean(), b-b.mean()
    return {'C': float(np.mean(np.abs(m-M) <= half)), 'half_width': half, 'ref_mean': M,
            'var_mask_means': float(m.var(ddof=1)), 'epi_var_split': float(np.cov(da, db, ddof=1)[0, 1]),
            'residual_noise_var': float(np.var(da-db, ddof=1)/4),
            'independent_noise_var': float(Y.var(axis=1, ddof=1).mean()/Y.shape[1])}


def choose_tau(S, C):
    """Größte beobachtete Schwelle mit mittlerer Abdeckung der akzeptierten ≥ TARGET; None, wenn keine (wie Revision 02)."""
    S, C = np.asarray(S), np.asarray(C)
    best = None
    for tau in np.unique(S):
        accepted = S <= tau
        if accepted.any() and C[accepted].mean() >= TARGET:best = float(tau)
    return best


def check_tau(S, C, tau):
    S, C = np.asarray(S), np.asarray(C)
    accepted = S <= tau if tau is not None else np.zeros(len(S), bool)
    return {'tau': tau, 'n': int(len(S)), 'acceptance_rate': float(accepted.mean()),
            'mean_coverage_accepted': float(C[accepted].mean()) if accepted.any() else None,
            'share_accepted_individually_ok': float((C[accepted] >= TARGET).mean()) if accepted.any() else None,
            'mean_coverage_all': float(C.mean()), 'share_S0': float((S == 0).mean())}


def analyse(out):
    sys.path[:0] = [str(ROOT)]
    from prescriptive.policies.uncertainty_policy.cv2_policy import components
    rows = []
    for meta_path in sorted((out/'ziehungen').glob('*.json')):
        d = json.loads(meta_path.read_text())
        z = np.load(meta_path.with_suffix('.npz'))
        for option in d['options']:
            pt, pd_ = components(z[f'prod|{option}|T']), components(z[f'prod|{option}|D'])
            ct, cd = coverage(z[f'ref|{option}|T'], TOL_T, True), coverage(z[f'ref|{option}|D'], TOL_D, False)
            rows.append({'key': d['key'], 'case': d['case'], 'point': d['point'], 'role': d['role'], 'option': option,
                         'taken': option == d['label'], 'T_hist': d['T_hist'], 'D_hist': d['D_hist'],
                         'S_T': np.sqrt(pt['U_epi_corr'])/abs(pt['mean']) if pt['mean'] else 0., 'S_D': np.sqrt(pd_['U_epi_corr']),
                         'mu_T': pt['mean'], 'P90_T': pt['P90'], 'mu_D': pd_['mean'], 'P90_D': pd_['P90'],
                         'ref_mu_T': ct['ref_mean'], 'ref_mu_D': cd['ref_mean'],
                         **{f'{k}_T': v for k, v in ct.items()}, **{f'{k}_D': v for k, v in cd.items()}})
    t = pd.DataFrame(rows)
    t.to_csv(out/'kalibrierung_optionen.csv', index=False)
    cal, val = t[t.role == 'kalibrierung'], t[t.role == 'validierung']
    result = {'created': pd.Timestamp.now(tz='Europe/Vienna').isoformat(), 'process_model': PROCESS_MODEL, 'bundle': str(BUNDLE),
              'decisions': int(t.key.nunique()), 'options': int(len(t)), 'K_ref': K_REF, 'J_ref': J_REF,
              'tolerance_T_relative': TOL_T, 'tolerance_D_absolute': TOL_D, 'target': TARGET}
    for y in ('T', 'D'):
        tau = choose_tau(cal[f'S_{y}'], cal[f'C_{y}'])
        result[f'tau_{y}'] = tau
        result[f'calibration_{y}'] = check_tau(cal[f'S_{y}'], cal[f'C_{y}'], tau)
        result[f'validation_{y}'] = check_tau(val[f'S_{y}'], val[f'C_{y}'], tau)
        result[f'noise_{y}'] = {'median_residual_sd': float(np.sqrt(t[f'residual_noise_var_{y}']).median()),
            'median_half_width': float(t[f'half_width_{y}'].median()), 'mean_epi_var_split': float(t[f'epi_var_split_{y}'].mean())}
        result[f'by_point_{y}'] = {p: {'mean_C': float(g[f'C_{y}'].mean()), 'min_C': float(g[f'C_{y}'].min()),
            'share_C_below_target': float((g[f'C_{y}'] < TARGET).mean()), 'mean_S': float(g[f'S_{y}'].mean())}
            for p, g in t.groupby('point')}
    taken = t[t.taken]
    result['psp_vs_history'] = {p: {'n': int(len(g)), 'mu_D_minus_D_hist': float((g.ref_mu_D-g.D_hist).mean()),
        'se_D': float((g.ref_mu_D-g.D_hist).std(ddof=1)/np.sqrt(len(g))), 'mean_D_hist': float(g.D_hist.mean()),
        'mu_T_minus_T_hist': float((g.ref_mu_T-g.T_hist).mean())} for p, g in taken.groupby('point')}
    result['mu_by_point_option'] = {p: {o: {'mu_T': float(h.mu_T.mean()), 'mu_D': float(h.mu_D.mean())} for o, h in g.groupby('option')}
                                    for p, g in t.groupby('point')}
    (out/'kalibrierung.json').write_text(json.dumps(result, indent=1, ensure_ascii=False))
    lines = ['# Revision 04 in v5 · Kalibrierung τ (11 Optionsnetze, BPIC17_ToBe_angepasst)', '',
             f"{result['decisions']} Entscheidungen, {result['options']} Optionen", '']
    for y, tol in (('T', '±10 % von μ_T'), ('D', '±0,25')):
        c, v = result[f'calibration_{y}'], result[f'validation_{y}']
        lines += [f"## τ_{y} ({tol})", '', f"τ_{y} = {result[f'tau_{y}']}; Kalibrierung akzeptiert {c['acceptance_rate']:.1%}, "
                  f"mittlere Abdeckung {c['mean_coverage_accepted']}; Validierung akzeptiert {v['acceptance_rate']:.1%}, "
                  f"mittlere Abdeckung {v['mean_coverage_accepted']}", '',
                  '| Punkt | mittl. C | min C | Anteil C < 0,75 | mittl. S |', '|---|---|---|---|---|'] + [
                  f"| {p} | {b['mean_C']:.3f} | {b['min_C']:.3f} | {b['share_C_below_target']:.2f} | {b['mean_S']:.3f} |"
                  for p, b in result[f'by_point_{y}'].items()] + ['']
    lines += ['## PSP gegen Historie (gewählte Option, Referenzziehungen)', '',
              '| Punkt | n | μ_D − D_hist | mittl. D_hist | μ_T − T_hist (d) |', '|---|---|---|---|---|']
    lines += [f"| {p} | {b['n']} | {b['mu_D_minus_D_hist']:+.2f} ± {b['se_D']:.2f} | {b['mean_D_hist']:.2f} | {b['mu_T_minus_T_hist']:+.2f} |"
              for p, b in result['psp_vs_history'].items()]
    lines += ['', '## Mittel je Punkt und Option (produktive Ziehungen)', '', '| Punkt | Option | μ_T (d) | μ_D |', '|---|---|---|---|']
    lines += [f'| {p} | {o} | {v["mu_T"]:.2f} | {v["mu_D"]:.2f} |' for p, g in result['mu_by_point_option'].items() for o, v in g.items()]
    (out/'kalibrierung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))
    if result['tau_T'] is None or result['tau_D'] is None:raise SystemExit('Keine kalibrierte Schwelle τ: keine Freigabe')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--analyse-only', action='store_true')
    p.add_argument('--limit', type=int, default=0, help='nur die ersten N Entscheidungen je Punkt (Test, schreibt nach test_kalibrierung/)')
    p.add_argument('--workers', type=int, default=14)
    args = p.parse_args()
    out = HERE/('test_kalibrierung' if args.limit else 'kalibrierung')
    if not args.analyse_only:sample(args, out)
    analyse(out)
    if not args.limit:
        for name in ('kalibrierung.json', 'kalibrierung.md', 'kalibrierung_optionen.csv'):
            (HERE/name).write_bytes((out/name).read_bytes())


if __name__ == '__main__':main()
