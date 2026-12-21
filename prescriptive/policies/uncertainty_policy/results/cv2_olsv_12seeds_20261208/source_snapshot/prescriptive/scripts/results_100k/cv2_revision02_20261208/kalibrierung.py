"""Revision 02 (2026-12-08): Kalibrierung der epistemischen Schwellen τ_T, τ_D (Spezifikation S. 3) auf echten Testfällen.

Je Entscheidung (kalibrier_faelle.csv: 30 + 20 je Punkt, je Fall eine, nicht im olsv-Training) und Option:
- produktiv: 10 × 30 wie im Lauf (olsv-Netz der Option, eine Decoder-Maske, unabhängige Zufallszahlen je Platz) → S_T, S_D.
- Referenz: K_ref 50 neue Encoder-Masken × J_ref 100 Suffixe (Test mit 300: Restrauschen 0,09 d bei ±2,15 d Toleranz),
  Sätze 10..59 einer 60-Satz-Sitzung, dieselbe Saat. Die gemeinsame Decoder-Maske wird per Patch immer in der produktiven
  Form (10 Sätze) erzeugt, also identisch zur produktiven; Prüfsummen je Job in kontrolle.json. Gekoppelt: Platz j bekommt in
  allen Masken dieselben Zufallszahlen (Schlüssel 10^6 + j statt globaler Ziehungsnummer; nur in diesem Skript per Patch von
  FixedMaskSession.row_indices, psp_model/grouped_dropout unverändert). Zwei unabhängige Hälften j < 50 und j ≥ 50.
  Die alte Rauschkorrektur U_alea/J gilt hier nicht; stattdessen Split-Half: δ_k^A, δ_k^B = Maskenmittel je Hälfte minus
  Hälftenmittel; epistemische Varianz = Cov_k(δ^A, δ^B), Restrauschen je Maskenmittel = Var_k(δ^A − δ^B)/4.
- Abdeckung C = Anteil der 50 Referenz-Maskenmittel in Gesamtmittel ± 0,10·|Gesamtmittel| (T) bzw. ± 0,25 (D).
τ = größte beobachtete Schwelle, bei der die mittlere Abdeckung der akzeptierten Kalibrieroptionen ≥ 0,75 ist; Prüfung auf
der Validierung. Dazu der Abgleich PSP gegen Historie für die tatsächlich gewählte Option (Frage 5).
Aufruf: process-simulation-engine/.venv/bin/python .../kalibrierung.py [--analyse-only] [--limit N]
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
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
HULL = str(RUN/'checkpoint/olsv_schlank.pkl')
CATALOG = str(RUN/'catalog.yaml')
PROCESS_MODEL = str(ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
K, J, K_REF, J_REF, HORIZON = 10, 30, 50, 100, 100
GROUPS_REF = K+K_REF
SPLITS, REF_BLOCK, WORKERS = 7, 500, 28
TOL_T, TOL_D, TARGET = .10, .25, .75
NOISE_OFFSET = 10**6
OUT = HERE/'kalibrierung'
COMMON = False
HASHES = []


def _patch():
    import hashlib
    from prescriptive.estimators import grouped_dropout as gd
    original = gd.FixedMaskSession.__init__
    if getattr(original, '_cv2_common', False):return
    generate = gd.FixedMaskSession._generate

    def _generate(self, key, original_sampler, device, shared=False):
        if not shared:return generate(self, key, original_sampler, device, shared)
        groups = self.groups
        self.groups = K  # gemeinsame Decoder-Maske immer wie produktiv (10 Sätze) erzeugen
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
        if COMMON:  # gleiche Zufallszahlen für Platz j in allen Masken (eigener Schlüsselbereich)
            self.row_indices = (NOISE_OFFSET+np.arange(self.cases)[:, None]*self.inner+(self.indices % self.inner)[None, :]).reshape(-1)
    init._cv2_common = True
    gd.FixedMaskSession.__init__ = init


def _init(caps, default_cap):
    from prescriptive.policies.uncertainty_policy import cv_option_learner as cvol
    cvol._initialize(HULL, CATALOG, K, HORIZON, PROCESS_MODEL, caps, default_cap)
    _patch()


def _job(job):
    global COMMON, HASHES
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


def jobs_for(d, spec, check):
    out = []
    for option in d['options']:
        for x in np.array_split(np.arange(K*J), SPLITS):
            out.append(('prod', option, (spec, d['prefix'], option, d['time'], d['seed'], K*J, int(x[0]), int(x[-1])+1, K, False)))
        for b in range(K*J_REF, GROUPS_REF*J_REF, REF_BLOCK):
            out.append(('ref', option, (spec, d['prefix'], option, d['time'], d['seed'], GROUPS_REF*J_REF, b, b+REF_BLOCK, GROUPS_REF, True)))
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
    chosen = pd.read_csv(HERE/'kalibrier_faelle.csv')
    if args.limit:chosen = chosen.groupby('point').head(args.limit)
    raw, _, _ = load_dataset('bpic17')
    log = preprocess('bpic17', raw, verbose=False)
    del raw
    log['case:concept:name'] = log['case:concept:name'].astype(str)
    log = log[log['case:concept:name'].isin(set(chosen.case))].sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    by_case = {c: part.to_dict('records') for c, part in log.groupby('case:concept:name', sort=False)}
    decisions = []
    for r in chosen.itertuples():
        i = r.Index
        events = by_case[r.case][:r.index+1]
        exact = pd.Timestamp(events[-1]['time:timestamp']).value/1e9
        if abs(exact-r.time) > 1e-3:raise ValueError(f'{r.case}: Zeit passt nicht')
        decisions.append({'key': f'{i:03d}_{r.point}', 'case': r.case, 'point': r.point, 'role': r.role, 'label': r.label,
                          'T_hist': r.T_hist, 'D_hist': r.D_hist, 'time': float(exact), 'prefix': prefix(events),
                          'options': list(specs[r.point]['options']), 'seed': int(np.random.default_rng([20261208, i]).integers(2**31-1))})
    (OUT/'ziehungen').mkdir(parents=True, exist_ok=True)
    todo = [d for d in decisions if not (OUT/'ziehungen'/f"{d['key']}.npz").exists()]
    checked = {p: (OUT/'kontrolle.json').exists() for p in specs}
    started = time.perf_counter()
    ctx = multiprocessing.get_context('spawn')
    with ProcessPoolExecutor(max_workers=WORKERS, mp_context=ctx, initializer=_init,
                             initargs=(caps, float(ref['default_gap_cap_days']))) as pool:
        for start in range(0, len(todo), 12):
            batch = todo[start:start+12]
            plan = []
            for d in batch:
                check = not checked[d['point']]
                checked[d['point']] = True
                plan += [(d['key'], *j) for j in jobs_for(d, specs[d['point']], check)]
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
            'independent_noise_var': float(Y.var(axis=1, ddof=1).mean()/Y.shape[1]),
            'C_by_K': {str(k): float(np.mean(np.abs(m[:k]-m[:k].mean()) <= (tol*abs(m[:k].mean()) if relative else tol)))
                       for k in (10, 20, 30, 40, 50)}}


def choose_tau(S, C):
    """Größte beobachtete Schwelle mit mittlerer Abdeckung der akzeptierten ≥ TARGET; None, wenn keine."""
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
            'mean_coverage_all': float(C.mean()), 'mean_coverage_S0': float(C[S == 0].mean()) if (S == 0).any() else None,
            'share_S0': float((S == 0).mean())}


def analyse():
    sys.path[:0] = [str(ROOT)]
    from prescriptive.policies.uncertainty_policy.cv2_policy import components
    ref = json.loads((HERE/'referenz.json').read_text())
    rows = []
    for meta_path in sorted((OUT/'ziehungen').glob('*.json')):
        d = json.loads(meta_path.read_text())
        z = np.load(meta_path.with_suffix('.npz'))
        for option in d['options']:
            pt, pd_ = components(z[f'prod|{option}|T']), components(z[f'prod|{option}|D'])
            ct, cd = coverage(z[f'ref|{option}|T'], TOL_T, True), coverage(z[f'ref|{option}|D'], TOL_D, False)
            rows.append({'key': d['key'], 'case': d['case'], 'point': d['point'], 'role': d['role'], 'option': option,
                'taken': option == d['label'], 'T_hist': d['T_hist'], 'D_hist': d['D_hist'],
                'S_T': np.sqrt(pt['U_epi_corr'])/abs(pt['mean']) if pt['mean'] else 0., 'S_D': np.sqrt(pd_['U_epi_corr']),
                'mu_T': pt['mean'], 'P90_T': pt['P90'], 'mu_D': pd_['mean'], 'P90_D': pd_['P90'],
                'U_epi_corr_unclipped_T': pt['U_epi_corr_unclipped'], 'U_epi_corr_unclipped_D': pd_['U_epi_corr_unclipped'],
                'ref_mu_T': ct['ref_mean'], 'ref_mu_D': cd['ref_mean'],
                'ref_P90_T': float(np.sort(z[f'ref|{option}|T'].reshape(-1))[int(np.ceil(.9*z[f'ref|{option}|T'].size))-1]),
                'ref_P90_D': float(np.sort(z[f'ref|{option}|D'].reshape(-1))[int(np.ceil(.9*z[f'ref|{option}|D'].size))-1]),
                **{f'{k}_T': v for k, v in ct.items() if k != 'C_by_K'}, **{f'{k}_D': v for k, v in cd.items() if k != 'C_by_K'},
                **{f'C_T_K{k}': v for k, v in ct['C_by_K'].items()}, **{f'C_D_K{k}': v for k, v in cd['C_by_K'].items()}})
    t = pd.DataFrame(rows)
    t.to_csv(HERE/'kalibrierung_optionen.csv', index=False)
    cal, val = t[t.role == 'kalibrierung'], t[t.role == 'validierung']
    result = {'created': pd.Timestamp.now(tz='Europe/Vienna').isoformat(), 'decisions': int(t.key.nunique()), 'options': len(t),
              'K_ref': K_REF, 'J_ref': J_REF, 'tolerance_T_relative': TOL_T, 'tolerance_D_absolute': TOL_D, 'target': TARGET}
    for y in ('T', 'D'):
        tau = choose_tau(cal[f'S_{y}'], cal[f'C_{y}'])
        result[f'tau_{y}'] = tau
        result[f'calibration_{y}'] = check_tau(cal[f'S_{y}'], cal[f'C_{y}'], tau)
        result[f'validation_{y}'] = check_tau(val[f'S_{y}'], val[f'C_{y}'], tau)
        result[f'noise_{y}'] = {'median_residual_sd': float(np.sqrt(t[f'residual_noise_var_{y}']).median()),
            'median_independent_noise_sd': float(np.sqrt(t[f'independent_noise_var_{y}']).median()),
            'median_half_width': float(t[f'half_width_{y}'].median()),
            'mean_epi_var_split': float(t[f'epi_var_split_{y}'].mean()),
            'mean_epi_var_split_se': float(t[f'epi_var_split_{y}'].std(ddof=1)/np.sqrt(len(t))),
            'mean_var_mask_means': float(t[f'var_mask_means_{y}'].mean()),
            'mean_residual_noise_var': float(t[f'residual_noise_var_{y}'].mean())}
        result[f'coverage_by_K_{y}'] = {k: float(t[f'C_{y}_K{k}'].mean()) for k in (10, 20, 30, 40, 50)}
        result[f'by_point_{y}'] = {p: {'mean_C': float(g[f'C_{y}'].mean()), 'min_C': float(g[f'C_{y}'].min()),
            'share_C_below_target': float((g[f'C_{y}'] < TARGET).mean()), 'mean_S': float(g[f'S_{y}'].mean()),
            'share_S0': float((g[f'S_{y}'] == 0).mean()), 'mean_epi_var_split': float(g[f'epi_var_split_{y}'].mean())}
            for p, g in t.groupby('point')}
    taken = t[t.taken]
    bias = {}
    for p, g in taken.groupby('point'):
        h = ref['historical'][p]
        bias[p] = {'n': int(len(g)),
            'mu_T_minus_T_hist': float((g.ref_mu_T-g.T_hist).mean()), 'se_T': float((g.ref_mu_T-g.T_hist).std(ddof=1)/np.sqrt(len(g))),
            'share_T_hist_le_P90_T': float((g.T_hist <= g.ref_P90_T).mean()),
            'mu_D_minus_D_hist': float((g.ref_mu_D-g.D_hist).mean()), 'se_D': float((g.ref_mu_D-g.D_hist).std(ddof=1)/np.sqrt(len(g))),
            'share_D_hist_le_P90_D': float((g.D_hist <= g.ref_P90_D).mean()),
            'mean_T_hist': float(g.T_hist.mean()), 'mean_D_hist': float(g.D_hist.mean()),
            'q_T': h['q_T'], 'q_D': h['q_D'],
            'share_options_P90_T_above_q': float((t[t.point == p].P90_T > h['q_T']).mean()),
            'share_options_P90_D_above_q': float((t[t.point == p].P90_D > h['q_D']).mean()),
            'share_decisions_mu_D_above_q': float(t[t.point == p].groupby('key').mu_D.max().gt(h['q_D']).mean())}
    result['psp_vs_history'] = bias
    (HERE/'kalibrierung.json').write_text(json.dumps(result, indent=1, ensure_ascii=False))
    lines = ['# Revision 02 · Kalibrierung der epistemischen Schwellen', '',
             f"{result['decisions']} Entscheidungen, {result['options']} Optionen; Referenz K_ref {K_REF} × J_ref {J_REF} (gekoppelt, zwei Hälften).", '']
    for y, tol in (('T', '±10 % von μ_T'), ('D', '±0,25')):
        c, v, n = result[f'calibration_{y}'], result[f'validation_{y}'], result[f'noise_{y}']
        lines += [f"## {y} ({tol})", '',
                  f"τ_{y} = {result[f'tau_{y}']}; Kalibrierung: akzeptiert {c['acceptance_rate']:.1%}, mittlere Abdeckung akzeptiert "
                  f"{c['mean_coverage_accepted']}, alle {c['mean_coverage_all']:.3f}, S=0-Gruppe {c['mean_coverage_S0']} (Anteil {c['share_S0']:.1%})",
                  f"Validierung: akzeptiert {v['acceptance_rate']:.1%}, mittlere Abdeckung akzeptiert {v['mean_coverage_accepted']}, "
                  f"einzeln ≥ 0,75: {v['share_accepted_individually_ok']}",
                  f"Rauschen je Referenz-Maskenmittel: gekoppelt (Split-Half) Median SD {n['median_residual_sd']:.3f}, unabhängig wäre "
                  f"{n['median_independent_noise_sd']:.3f}; halbe Intervallbreite Median {n['median_half_width']:.3f}",
                  f"Epistemische Varianz (Split-Half, Mittel) {n['mean_epi_var_split']:.4f} ± {n['mean_epi_var_split_se']:.4f}; "
                  f"Varianz der Maskenmittel {n['mean_var_mask_means']:.4f}, davon Restrauschen {n['mean_residual_noise_var']:.4f}",
                  f"Abdeckung nach K_ref: " + ', '.join(f'{k}: {v:.3f}' for k, v in result[f'coverage_by_K_{y}'].items()), '']
        lines += ['| Punkt | mittl. C | min C | Anteil C < 0,75 | mittl. S | Anteil S = 0 | epi. Var. |', '|---|---|---|---|---|---|---|']
        lines += [f"| {p} | {b['mean_C']:.3f} | {b['min_C']:.2f} | {b['share_C_below_target']:.2f} | {b['mean_S']:.3f} | "
                  f"{b['share_S0']:.2f} | {b['mean_epi_var_split']:.4f} |" for p, b in result[f'by_point_{y}'].items()]
        lines.append('')
    lines += ['## PSP gegen Historie (tatsächlich gewählte Option, Referenzziehungen)', '',
              '| Punkt | n | μ_T − T_hist | Anteil T_hist ≤ P90_T | μ_D − D_hist | Anteil D_hist ≤ P90_D | q_T | q_D | Optionen P90_T > q_T | P90_D > q_D | Entsch. max μ_D > q_D |',
              '|---|---|---|---|---|---|---|---|---|---|---|']
    lines += [f"| {p} | {b['n']} | {b['mu_T_minus_T_hist']:+.2f} ± {b['se_T']:.2f} | {b['share_T_hist_le_P90_T']:.2f} | "
              f"{b['mu_D_minus_D_hist']:+.2f} ± {b['se_D']:.2f} | {b['share_D_hist_le_P90_D']:.2f} | {b['q_T']:.1f} | {b['q_D']:.0f} | "
              f"{b['share_options_P90_T_above_q']:.2f} | {b['share_options_P90_D_above_q']:.2f} | {b['share_decisions_mu_D_above_q']:.2f} |"
              for p, b in bias.items()]
    (HERE/'kalibrierung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--analyse-only', action='store_true')
    p.add_argument('--limit', type=int, default=0, help='nur die ersten N Entscheidungen je Punkt (Test)')
    args = p.parse_args()
    if not args.analyse_only:sample(args)
    analyse()


if __name__ == '__main__':main()
