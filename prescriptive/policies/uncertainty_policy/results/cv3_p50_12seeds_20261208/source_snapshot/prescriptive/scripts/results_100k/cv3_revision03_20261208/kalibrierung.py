"""Revision 03 (2026-12-08 abends): Kalibrierung mit dem Bank-Soll-Modell BPIC17_ToBe_bank.bpmn.

1. Epistemische Schwellen τ_T, τ_D: Verfahren unverändert aus cv2_revision02_20261208/kalibrierung.py (dieselben 200
   Entscheidungen, Rollen, Saaten, Referenz K_ref 50 × J_ref 100 gekoppelt, Split-Half, Abdeckung ±10 % bzw. ±0,25, Ziel 0,75),
   nur D gegen das neue Modell. T muss mit Revision 02 übereinstimmen (gleiche Netze, Masken, Saaten) → Prüfung in der Analyse.
2. Schwelle der kritischen Entscheidungen (Nutzerspezifikation Revision 03): je historischer, ungesehener Entscheidung
   R_i = max über die sicheren Optionen (τ aus Schritt 1) von μ_D (produktive 10 × 30 Ziehungen, wie im Lauf);
   q_crit(p) = nearest-rank-Perzentil von R über die Entscheidungen des Punkts mit mindestens zwei sicheren Optionen (nur dort
   fragt der Lauf den Modus ab). Entscheidungen: die 200 aus Schritt 1 und 1.000 weitere (kritisch_faelle.csv, nur produktiv
   gezogen) → 300 je Punkt. Perzentile 50, 70, 80, 90 (Hauptlauf), 95 (Sensitivität).
Aufruf: process-simulation-engine/.venv/bin/python .../cv3_revision03_20261208/kalibrierung.py [--analyse-only] [--limit N]
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import math
import multiprocessing
import os
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PREP2 = ROOT/'prescriptive/scripts/results_100k/cv2_revision02_20261208'
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
HULL = str(RUN/'checkpoint/olsv_schlank.pkl')
CATALOG = str(RUN/'catalog.yaml')
PROCESS_MODEL = str(ROOT/'process_models/BPIC17_ToBe_bank.bpmn')
K, J, K_REF, J_REF, HORIZON = 10, 30, 50, 100, 100
GROUPS_REF = K+K_REF
SPLITS, REF_BLOCK, WORKERS = 7, 500, 28
TOL_T, TOL_D, TARGET = .10, .25, .75
NOISE_OFFSET = 10**6
PERCENTILES = (50, 70, 80, 90, 95)
OUT = HERE/'kalibrierung'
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


def _init(caps, default_cap):
    from prescriptive.policies.uncertainty_policy import cv_option_learner as cvol
    cvol._initialize(HULL, CATALOG, K, HORIZON, PROCESS_MODEL, caps, default_cap)
    _patch()


def _job(job):
    global COMMON
    from prescriptive.policies.uncertainty_policy import cv_option_learner as cvol
    groups, common, inner = job[-2], job[-1], job[:-2]
    net = cvol.net_for(cvol.HULL, inner[0]['name'], inner[2])
    net.params['fixed_dropout_masks'] = {'groups': groups, 'decoder_masks': 'shared'}
    COMMON = common
    HASHES.clear()
    try:
        out = cvol._evaluate(inner)
        out['mask_hashes'] = sorted(set(HASHES))
        return out
    finally:
        COMMON = False
        net.params['fixed_dropout_masks'] = {'groups': K, 'decoder_masks': 'shared'}


def prefix(events):
    return [{k: v for k, v in e.items() if k != 'outcome' and not (isinstance(v, float) and np.isnan(v))} for e in events]


def jobs_for(d, spec):
    out = []
    for option in d['options']:
        for x in np.array_split(np.arange(K*J), SPLITS):
            out.append(('prod', option, (spec, d['prefix'], option, d['time'], d['seed'], K*J, int(x[0]), int(x[-1])+1, K, False)))
        if not d['reference']:continue
        for b in range(K*J_REF, GROUPS_REF*J_REF, REF_BLOCK):
            out.append(('ref', option, (spec, d['prefix'], option, d['time'], d['seed'], GROUPS_REF*J_REF, b, b+REF_BLOCK, GROUPS_REF, True)))
    return out


def decision_list(limit=0):
    """Kalibrierentscheidungen (Schlüssel und Saat wie Revision 02) und die weiteren Entscheidungen für R (eigene Saat)."""
    calibration = pd.read_csv(HERE/'kalibrier_faelle.csv')
    extra = pd.read_csv(HERE/'kritisch_faelle.csv')
    if limit:
        calibration, extra = calibration.groupby('point').head(limit), extra.groupby('point').head(limit)
    out = []
    for table, reference, key, seed in ((calibration, True, '{i:03d}_{p}', 20261208), (extra, False, 'k{i:04d}_{p}', 20261209)):
        for r in table.itertuples():
            out.append({'key': key.format(i=r.Index, p=r.point), 'case': str(r.case), 'point': r.point, 'role': r.role,
                        'label': r.label, 'T_hist': r.T_hist, 'D_hist': int(r.D_hist), 'time': float(r.time), 'index': int(r.index),
                        'reference': reference, 'seed': int(np.random.default_rng([seed, r.Index]).integers(2**31-1))})
    return out


def sample(args):
    os.environ['PSP_CATALOG'] = CATALOG
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    import interventions
    from preprocessing import preprocess
    ref = json.loads((HERE/'referenz.json').read_text())
    caps = {str(k): float(v) for k, v in ref['gap_caps_days'].items()}
    specs = {p.name: {'name': p.name, 'kind': p.kind, 'activity': p.activity, 'lifecycle': p.lifecycle, 'options': tuple(p.options)}
             for p in interventions.choice_points('bpic17') if p.kind == 'control_flow'}
    decisions = decision_list(args.limit)
    raw, _, _ = load_dataset('bpic17')
    log = preprocess('bpic17', raw, verbose=False)
    del raw
    log['case:concept:name'] = log['case:concept:name'].astype(str)
    log = log[log['case:concept:name'].isin({d['case'] for d in decisions})].sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    by_case = {c: part.to_dict('records') for c, part in log.groupby('case:concept:name', sort=False)}
    for d in decisions:
        events = by_case[d['case']][:d['index']+1]
        exact = pd.Timestamp(events[-1]['time:timestamp']).value/1e9
        if abs(exact-d['time']) > 1e-3:raise ValueError(f"{d['case']}: Zeit passt nicht")
        d.update(time=float(exact), prefix=prefix(events), options=list(specs[d['point']]['options']))
    (OUT/'ziehungen').mkdir(parents=True, exist_ok=True)
    todo = [d for d in decisions if not (OUT/'ziehungen'/f"{d['key']}.npz").exists()]
    todo.sort(key=lambda d: not d['reference'])   # zuerst die Kalibrierung (τ), dann die weiteren Entscheidungen
    started = time.perf_counter()
    ctx = multiprocessing.get_context('spawn')
    with ProcessPoolExecutor(max_workers=WORKERS, mp_context=ctx, initializer=_init,
                             initargs=(caps, float(ref['default_gap_cap_days']))) as pool:
        for start in range(0, len(todo), 12):
            batch = todo[start:start+12]
            plan = [(d['key'], *j) for d in batch for j in jobs_for(d, specs[d['point']])]
            rows = list(pool.map(_job, [p[3] for p in plan], chunksize=1))
            control = json.loads((OUT/'kontrolle.json').read_text()) if (OUT/'kontrolle.json').exists() else []
            for d in batch:
                arrays = {}
                for option in d['options']:
                    hashes = {}
                    for kind, shape in (('prod', (K, J)), ('ref', (K_REF, J_REF))):
                        sel = [r for p, r in zip(plan, rows) if p[0] == d['key'] and p[1] == kind and p[2] == option]
                        if not sel:continue
                        hashes[kind] = sorted(set(h for r in sel for h in r['mask_hashes']))
                        for f in ('T', 'D', 'T_raw', 'truncated', 'capped', 'length'):
                            arrays[f'{kind}|{option}|{f}'] = np.concatenate([np.asarray(r[f]) for r in sel]).reshape(shape)
                    if d['reference']:
                        control.append({'key': d['key'], 'point': d['point'], 'option': option, 'decoder_layers': len(hashes['prod']),
                                        'decoder_mask_identical': bool(hashes['prod'] and hashes['prod'] == hashes['ref'])})
                        if not control[-1]['decoder_mask_identical']:raise RuntimeError(f"Decoder-Maske weicht ab: {d['key']} {option}")
                np.savez_compressed(OUT/'ziehungen'/f"{d['key']}.npz", **arrays)
                meta = {k: v for k, v in d.items() if k != 'prefix'}
                (OUT/'ziehungen'/f"{d['key']}.json").write_text(json.dumps(meta, ensure_ascii=False))
            if control:(OUT/'kontrolle.json').write_text(json.dumps(control, indent=1, ensure_ascii=False))
            done = start+len(batch)
            elapsed = time.perf_counter()-started
            (OUT/'fortschritt.json').write_text(json.dumps({'done': done, 'todo': len(todo), 'seconds': elapsed,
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


def nearest_rank(values, percentile):
    y = np.sort(np.asarray(values, dtype=float))
    return float(y[int(math.ceil(percentile/100*len(y)))-1])


def analyse():
    sys.path[:0] = [str(ROOT)]
    from prescriptive.policies.uncertainty_policy.cv2_policy import CV2Config, components, summarize_option, unique_argmin
    from prescriptive.policies.uncertainty_policy.cv_sampler import OutcomeDraws
    ref = json.loads((HERE/'referenz.json').read_text())
    rows, same_T = [], []
    for meta_path in sorted((OUT/'ziehungen').glob('*.json')):
        d = json.loads(meta_path.read_text())
        z = np.load(meta_path.with_suffix('.npz'))
        old = PREP2/'kalibrierung/ziehungen'/meta_path.with_suffix('.npz').name
        if d['reference'] and old.exists():
            zo = np.load(old)
            same_T += [float(np.max(np.abs(zo[f'prod|{o}|T']-z[f'prod|{o}|T']))) for o in d['options']]
        for option in d['options']:
            pt, pd_ = components(z[f'prod|{option}|T']), components(z[f'prod|{option}|D'])
            row = {'key': d['key'], 'case': d['case'], 'point': d['point'], 'role': d['role'], 'option': option,
                   'taken': option == d['label'], 'T_hist': d['T_hist'], 'D_hist': d['D_hist'],
                   'S_T': np.sqrt(pt['U_epi_corr'])/abs(pt['mean']) if pt['mean'] else 0., 'S_D': np.sqrt(pd_['U_epi_corr']),
                   'mu_T': pt['mean'], 'P90_T': pt['P90'], 'mu_D': pd_['mean'], 'P90_D': pd_['P90']}
            if d['reference']:
                ct, cd = coverage(z[f'ref|{option}|T'], TOL_T, True), coverage(z[f'ref|{option}|D'], TOL_D, False)
                row.update({'ref_mu_T': ct['ref_mean'], 'ref_mu_D': cd['ref_mean'],
                            **{f'{k}_T': v for k, v in ct.items()}, **{f'{k}_D': v for k, v in cd.items()}})
            rows.append(row)
    t = pd.DataFrame(rows)
    t.to_csv(HERE/'kalibrierung_optionen.csv', index=False)
    cal, val = t[t.role == 'kalibrierung'], t[t.role == 'validierung']
    result = {'created': pd.Timestamp.now(tz='Europe/Vienna').isoformat(), 'process_model': PROCESS_MODEL,
              'decisions': int(t.key.nunique()), 'decisions_reference': int(t[t.role != 'kritisch'].key.nunique()),
              'K_ref': K_REF, 'J_ref': J_REF, 'tolerance_T_relative': TOL_T, 'tolerance_D_absolute': TOL_D, 'target': TARGET,
              'T_identical_to_revision02': {'options_compared': len(same_T), 'max_abs_diff_days': max(same_T) if same_T else None}}
    for y in ('T', 'D'):
        tau = choose_tau(cal[f'S_{y}'], cal[f'C_{y}'])
        result[f'tau_{y}'] = tau
        result[f'calibration_{y}'] = check_tau(cal[f'S_{y}'], cal[f'C_{y}'], tau)
        result[f'validation_{y}'] = check_tau(val[f'S_{y}'], val[f'C_{y}'], tau)
        ref_rows = t[t.role != 'kritisch']
        result[f'noise_{y}'] = {'median_residual_sd': float(np.sqrt(ref_rows[f'residual_noise_var_{y}']).median()),
            'median_half_width': float(ref_rows[f'half_width_{y}'].median()),
            'mean_epi_var_split': float(ref_rows[f'epi_var_split_{y}'].mean())}
        result[f'by_point_{y}'] = {p: {'mean_C': float(g[f'C_{y}'].mean()), 'min_C': float(g[f'C_{y}'].min()),
            'share_C_below_target': float((g[f'C_{y}'] < TARGET).mean()), 'mean_S': float(g[f'S_{y}'].mean())}
            for p, g in ref_rows.groupby('point')}
    if result['tau_T'] is None or result['tau_D'] is None:
        (HERE/'kalibrierung.json').write_text(json.dumps(result, indent=1, ensure_ascii=False))
        raise SystemExit('Keine kalibrierte Schwelle τ: keine Freigabe, keine q_crit')

    # R je Entscheidung (sichere Optionen) und q_crit je Punkt
    config = CV2Config(time_scale_days=ref['time_scale_days'], tau_T=result['tau_T'], tau_D=result['tau_D'],
                       q_T={p: v['q_T'] for p, v in ref['historical'].items()}, q_D={p: v['q_D'] for p, v in ref['historical'].items()})
    decisions = []
    for meta_path in sorted((OUT/'ziehungen').glob('*.json')):
        d = json.loads(meta_path.read_text())
        z = np.load(meta_path.with_suffix('.npz'))
        s = {o: summarize_option(d['point'], OutcomeDraws(**{f: z[f'prod|{o}|{f}'] for f in ('T', 'D', 'T_raw', 'truncated', 'capped', 'length')}),
                                 config) for o in d['options']}
        safe = [o for o in d['options'] if s[o]['secure']]
        row = {'key': d['key'], 'point': d['point'], 'role': d['role'], 'label': d['label'], 'D_hist': d['D_hist'],
               'n_safe': len(safe), 'R': max(s[o]['D']['mean'] for o in safe) if safe else None,
               'best_T': unique_argmin({o: s[o]['T']['V'] for o in safe}) if len(safe) >= 2 else None,
               'best_D': unique_argmin({o: s[o]['D']['V'] for o in safe}) if len(safe) >= 2 else None}
        for o in d['options']:row[f'mu_D|{o}'] = s[o]['D']['mean'];row[f'mu_T|{o}'] = s[o]['T']['mean']
        decisions.append(row)
    dec = pd.DataFrame(decisions)
    dec.to_csv(HERE/'kalibrierung_entscheidungen.csv', index=False)
    usable = dec[dec.n_safe >= 2]
    q_crit, shares, by_point = {}, {}, {}
    for perc in PERCENTILES:
        q_crit[str(perc)] = {p: nearest_rank(g.R, perc) for p, g in usable.groupby('point')}
        shares[str(perc)] = {p: float((g.R > q_crit[str(perc)][p]).mean()) for p, g in usable.groupby('point')}
    for p, g in dec.groupby('point'):
        u = g[g.n_safe >= 2]
        options = [c.split('|', 1)[1] for c in g.columns if c.startswith('mu_D|') and g[c].notna().all()]
        by_point[p] = {'decisions': int(len(g)), 'with_two_safe': int(len(u)), 'R_mean': float(u.R.mean()) if len(u) else None,
            'R_quantiles': {str(q): float(np.quantile(u.R, q/100)) for q in (10, 25, 50, 75, 90, 95, 99)} if len(u) else {},
            'distinct_R_values': int(u.R.nunique()),
            'mu_D_by_option': {o: float(g[f'mu_D|{o}'].mean()) for o in options},
            'mu_T_by_option': {o: float(g[f'mu_T|{o}'].mean()) for o in options},
            'share_best_D_differs_from_best_T': float((u.best_D != u.best_T).mean()) if len(u) else None,
            'best_T_shares': {str(k): float(v) for k, v in u.best_T.value_counts(normalize=True, dropna=False).items()},
            'best_D_shares': {str(k): float(v) for k, v in u.best_D.value_counts(normalize=True, dropna=False).items()},
            'mean_D_hist': float(g.D_hist.mean())}
        for perc in PERCENTILES:
            if p not in q_crit[str(perc)]:by_point[p][f'P{perc}_critical_share_best_D_differs'] = None;continue
            crit = u[u.R > q_crit[str(perc)][p]]
            by_point[p][f'P{perc}_critical_share_best_D_differs'] = float((crit.best_D != crit.best_T).mean()) if len(crit) else None
    result.update(q_crit=q_crit, share_above_q_crit=shares, by_point_R=by_point, percentiles=list(PERCENTILES),
                  q_crit_definition='nearest rank over R = max over safe options of mu_D (production 10x30 draws), decisions with '
                                    '>= 2 safe options; critical if R > q_crit (strict)')
    # PSP gegen Historie (gewählte Option, Referenzziehungen, neues Modell)
    taken = t[t.taken & (t.role != 'kritisch')]
    result['psp_vs_history'] = {p: {'n': int(len(g)), 'mu_D_minus_D_hist': float((g.ref_mu_D-g.D_hist).mean()),
        'se_D': float((g.ref_mu_D-g.D_hist).std(ddof=1)/np.sqrt(len(g))), 'mean_D_hist': float(g.D_hist.mean()),
        'mu_T_minus_T_hist': float((g.ref_mu_T-g.T_hist).mean())} for p, g in taken.groupby('point')}
    (HERE/'kalibrierung.json').write_text(json.dumps(result, indent=1, ensure_ascii=False))

    lines = ['# Revision 03 · Kalibrierung (Bank-Soll-Modell)', '',
             f"{result['decisions']} Entscheidungen, davon {result['decisions_reference']} mit Referenzziehungen (τ). "
             f"T gleich Revision 02: {result['T_identical_to_revision02']['options_compared']} Optionen verglichen, "
             f"größte Abweichung {result['T_identical_to_revision02']['max_abs_diff_days']} d.", '']
    for y, tol in (('T', '±10 % von μ_T'), ('D', '±0,25')):
        c, v = result[f'calibration_{y}'], result[f'validation_{y}']
        lines += [f"## τ_{y} ({tol})", '', f"τ_{y} = {result[f'tau_{y}']}; Kalibrierung akzeptiert {c['acceptance_rate']:.1%}, "
                  f"mittlere Abdeckung {c['mean_coverage_accepted']}; Validierung akzeptiert {v['acceptance_rate']:.1%}, "
                  f"mittlere Abdeckung {v['mean_coverage_accepted']}", '']
    lines += ['## Schwelle der kritischen Entscheidungen q_crit (Perzentil von R = max sicher μ_D)', '',
              '| Punkt | n (≥ 2 sicher) | ' + ' | '.join(f'q P{p} (Anteil > q)' for p in PERCENTILES) + ' |',
              '|---|---|' + '---|'*len(PERCENTILES)]
    for p in by_point:
        lines.append(f"| {p} | {by_point[p]['with_two_safe']} | " + ' | '.join(
            f"{q_crit[str(x)][p]:.3f} ({shares[str(x)][p]:.1%})" if p in q_crit[str(x)] else '–' for x in PERCENTILES) + ' |')
    lines += ['', '## Optionen je Punkt (Mittel über die Entscheidungen, produktive Ziehungen)', '',
              '| Punkt | μ_D je Option | μ_T je Option (d) | Wahl D ≠ Wahl T | davon unter den kritischen (P90) | mittl. D_hist |',
              '|---|---|---|---|---|---|']
    for p, b in by_point.items():
        lines.append(f"| {p} | " + ', '.join(f'{o}: {v:.2f}' for o, v in b['mu_D_by_option'].items()) + ' | ' +
                     ', '.join(f'{o}: {v:.1f}' for o, v in b['mu_T_by_option'].items()) +
                     f" | {b['share_best_D_differs_from_best_T']} | {b['P90_critical_share_best_D_differs']} | {b['mean_D_hist']:.2f} |")
    lines += ['', '## PSP gegen Historie (gewählte Option, Referenzziehungen, neues Modell)', '',
              '| Punkt | n | μ_D − D_hist | mittl. D_hist | μ_T − T_hist (d) |', '|---|---|---|---|---|']
    lines += [f"| {p} | {b['n']} | {b['mu_D_minus_D_hist']:+.2f} ± {b['se_D']:.2f} | {b['mean_D_hist']:.2f} | {b['mu_T_minus_T_hist']:+.2f} |"
              for p, b in result['psp_vs_history'].items()]
    (HERE/'kalibrierung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--analyse-only', action='store_true')
    p.add_argument('--limit', type=int, default=0, help='nur die ersten N Entscheidungen je Punkt und Tabelle (Test)')
    args = p.parse_args()
    if not args.analyse_only:sample(args)
    analyse()


if __name__ == '__main__':main()
