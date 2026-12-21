"""Probe 2026-12-08 (Nutzer: „wieso nicht einfach im T-Learner eine Maske wieder pro k?“ → „ja“ zur Probe).

Frage: Wie groß ist die epistemische Streuung der olsv-Netze, wenn jeder Maskensatz k ein vollständiges Teilnetz ist
(Encoder- UND Decoder-Maske je k, decoder_masks 'per_suffix'), statt wie im Lauf cv_olsv_12seeds_20261208 nur die
Encoder-Maske je k und EINE Decoder-Maske je Entscheidung ('shared')? Zusätzlich 'per_position' (Decoder-Maske je k und
Suffix-Position).

Vorgehen: 48 echte Entscheidungen aus dem Lauf (Seeds 0 und 1, je Wahlpunkt 12, feste Auswahl). Prefix aus events.pkl des
Policy-Arms (Fallereignisse bis einschließlich Entscheidungs-Event zur gespeicherten Zeit), dieselbe Saat wie im Lauf,
dieselben Netze (schlanke Hülle), K 10 × J 30, Horizont 100, Bewertung wie im Lauf (cv_encoder._sample).
1. Gültigkeit: Modus 'shared' muss die gespeicherten Ziehungen (draws.npz: T, D, T_raw) exakt reproduzieren.
2. Je Modus: U_epi (korrigiert/roh), U_alea, CV_epi,T/D, Mittel; CV/ERM-Entscheidung neu (decide_cv, gleiche Bankmischung).
Keine bestehende Datei wird verändert; der Modus wird nur in den geladenen Netzen der Probe gesetzt.
Aufruf im Projektordner: process-simulation-engine/.venv/bin/python prescriptive/scripts/results_100k/masken_probe_olsv_20261208/probe.py
"""
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
from pathlib import Path
import re
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
RUN_INFO = json.loads((RUN/'seed0/online/run.json').read_text())
HULL, CATALOG = RUN_INFO['checkpoint'], RUN_INFO['catalog']
PROCESS_MODEL, REFERENCE = RUN_INFO['process_model'], RUN_INFO['cv_reference']
K, J, HORIZON, SPLITS, WORKERS = 10, 30, 100, 7, 14
MODES = ('shared', 'per_suffix', 'per_position')
SEEDS, PER_POINT = (0, 1), 12
POINTS = ['handle_leads', 'annehmen_bei_konzept', 'annehmen_nach_vervollstaendigung', 'angebot_nachlegen']


def _init(mode, caps, default_cap):
    from prescriptive.policies.uncertainty_policy import cv_option_learner as cvol
    cvol._initialize(HULL, CATALOG, K, HORIZON, PROCESS_MODEL, caps, default_cap)
    for net in dict.fromkeys(cvol.HULL.netze.values()):
        net.params['fixed_dropout_masks'] = {'groups': K, 'decoder_masks': mode}


def _job(job):
    from prescriptive.policies.uncertainty_policy import cv_option_learner as cvol
    return cvol._evaluate(job)


def select():
    rng = np.random.default_rng(20261208)
    chosen = []
    for seed in SEEDS:
        records = json.loads((RUN/f'seed{seed}/online/audit/decisions.json').read_text())
        for r in records:r['seed_run'] = seed
        chosen.extend(records)
    frame = pd.DataFrame({'i': range(len(chosen)), 'point': [r['point'] for r in chosen]})
    picks = []
    for p in POINTS:
        idx = frame[frame.point == p].i.to_numpy()
        picks.extend(sorted(rng.choice(idx, size=PER_POINT, replace=False).tolist()))
    return [chosen[i] for i in picks]


def prefix_of(record, events_by_seed):
    events = events_by_seed[record['seed_run']]
    case = events[events['case:concept:name'] == record['case']]
    stamps = case['time:timestamp'].map(lambda t: pd.Timestamp(t).timestamp()).to_numpy()
    hits = np.flatnonzero(np.abs(stamps-record['time']) < 1e-3)
    if len(hits) != 1:raise ValueError(f'{record["case"]}: {len(hits)} Events zur Entscheidungszeit')
    rows = case.iloc[:hits[0]+1].copy()
    rows['case:concept:name'] = rows['case:concept:name'].str.rsplit('/', n=1).str[-1]
    return [{k: v for k, v in r.items() if not (isinstance(v, float) and np.isnan(v))} for r in rows.to_dict('records')]


def draw_all(mode, decisions, specs, caps, default_cap):
    n = K*J
    blocks = [(int(x[0]), int(x[-1])+1) for x in np.array_split(np.arange(n), SPLITS)]
    jobs, keys = [], []
    for d in decisions:
        for option in d['options']:
            for b, e in blocks:
                jobs.append((specs[d['point']], d['prefix'], option, float(d['time']), d['seed_draw'], n, b, e))
                keys.append((d['key'], option))
    ctx = multiprocessing.get_context('spawn')
    with ProcessPoolExecutor(max_workers=WORKERS, mp_context=ctx, initializer=_init, initargs=(mode, caps, default_cap)) as pool:
        rows = list(pool.map(_job, jobs, chunksize=1))
    from prescriptive.policies.uncertainty_policy.cv_sampler import FIELDS, OutcomeDraws
    out = {}
    for key in dict.fromkeys(keys):
        selected = [r for k, r in zip(keys, rows) if k == key]
        out[key] = OutcomeDraws(**{f: np.concatenate([r[f] for r in selected]).reshape(K, J) for f in FIELDS})
    return out


def main():
    import os
    os.environ['PSP_CATALOG'] = CATALOG
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import interventions
    from prescriptive.policies.uncertainty_policy.cv_policy import CVConfig, decide_cv, uncertainty
    from prescriptive.policies.uncertainty_policy.cv_sampler import mix_bank_outcomes
    from prescriptive.policies.uncertainty_policy.statistics import BASELINE
    ref = json.loads(Path(REFERENCE).read_text())
    caps = {str(k): float(v) for k, v in ref['gap_caps_days'].items()}
    default_cap = float(ref['default_gap_cap_days'])
    specs = {p.name: {'name': p.name, 'kind': p.kind, 'activity': p.activity, 'lifecycle': p.lifecycle, 'options': tuple(p.options)}
             for p in interventions.choice_points('bpic17') if p.kind == 'control_flow'}

    decisions = select()
    events_by_seed = {s: pd.read_pickle(RUN/f'seed{s}/online/events.pkl') for s in SEEDS}
    stored = {s: np.load(RUN/f'seed{s}/online/audit/draws.npz') for s in SEEDS}
    index = {s: json.loads((RUN/f'seed{s}/online/audit/draw_index.json').read_text()) for s in SEEDS}
    for d in decisions:
        d['prefix'] = prefix_of(d, events_by_seed)
        smp = d['sampling']
        d['seed_draw'] = int(smp['seed'] if isinstance(smp, dict) else re.search(r"'seed': (\d+)", smp).group(1))
        d['key'] = f'{d["seed_run"]}:{d["raw_index"]}'
        d['stored'] = {e['variant']: e['array_prefix'] for e in index[d['seed_run']] if e['raw_index'] == d['raw_index']}

    results, timing, repro = [], {}, []
    draws_by_mode = {}
    for mode in MODES:
        started = time.perf_counter()
        draws_by_mode[mode] = draw_all(mode, decisions, specs, caps, default_cap)
        timing[mode] = time.perf_counter()-started
        print(f'{mode}: {timing[mode]:.0f} s', flush=True)

    for d in decisions:
        cfg = CVConfig(**d['config'])
        for option in d['options']:
            z, pre = stored[d['seed_run']], d['stored'][option]
            new = draws_by_mode['shared'][(d['key'], option)]
            repro.append({'key': d['key'], 'point': d['point'], 'option': option,
                          'T': bool(np.array_equal(new.T, z[pre+'_T'])), 'D': bool(np.array_equal(new.D, z[pre+'_D'])),
                          'T_raw': bool(np.array_equal(new.T_raw, z[pre+'_T_raw'])),
                          'max_abs_T': float(np.max(np.abs(new.T-z[pre+'_T'])))})
        for mode in MODES:
            draws = {o: draws_by_mode[mode][(d['key'], o)] for o in d['options']}
            baseline, _ = mix_bank_outcomes(draws, d['bank_weights'], np.random.default_rng([d['seed_draw'], 27183]))
            rec = decide_cv(d['point'], {**draws, BASELINE: baseline}, d['options'], cfg)
            for option in d['options']:
                s = rec['summaries'][option]
                t, dv = s['T'], s['D']
                results.append({'mode': mode, 'key': d['key'], 'seed': d['seed_run'], 'case': d['case'], 'point': d['point'],
                                'option': option, 'rule_option': option.startswith(('W_Handle leads|withdraw', 'A_Accepted', 'O_Sent')),
                                'mean_T': t['mean'], 'alea_var_T': t['alea_var'], 'noise_floor_T': t['alea_var']/J,
                                'epi_var_raw_T': t['epi_var_raw'], 'epi_var_T': t['epi_var_corrected'],
                                'epi_var_unclipped_T': t['epi_var_corrected_unclipped'], 'epi_cv_T': s['epi_cv_T'],
                                'alea_cv_T': t['alea_cv'], 'mean_D': dv['mean'], 'epi_var_D': dv['epi_var_corrected'],
                                'epi_cv_D': s['epi_cv_D'], 'V_T': s['V_T'], 'V_D': s['V_D'],
                                'excluded': option in rec['excluded'], 'reason': rec['reason'], 'best': rec['best'],
                                'stored_reason': d['reason'], 'stored_best': d['best']})
    res = pd.DataFrame(results)
    rep = pd.DataFrame(repro)
    res.to_csv(HERE/'ergebnisse.csv', index=False)
    rep.to_csv(HERE/'reproduktion.csv', index=False)
    (HERE/'lauf.json').write_text(json.dumps({'run': str(RUN), 'hull': HULL, 'K': K, 'J': J, 'horizon': HORIZON, 'modes': MODES,
        'seeds': SEEDS, 'per_point': PER_POINT, 'decisions': len(decisions), 'timing_s': timing,
        'decision_keys': [d['key'] for d in decisions]}, indent=1))
    summarize(res, rep, timing, len(decisions))


def summarize(res, rep, timing, n_dec):
    lines = ['# Probe: Maske je k (ganzes Teilnetz) gegen gemeinsame Decoder-Maske, olsv-Netze (2026-12-08)', '',
             f'{n_dec} Entscheidungen aus cv_olsv_12seeds_20261208 (Seeds 0/1, je Wahlpunkt {PER_POINT}), K {K} × J {J}, gleiche Saat wie im Lauf. '
             f'Laufzeit: ' + ', '.join(f'{m} {timing[m]:.0f} s' for m in MODES) + '.', '',
             f'**Reproduktion (shared = Lauf):** T exakt gleich {rep["T"].sum()}/{len(rep)}, D {rep["D"].sum()}/{len(rep)}, '
             f'T_roh {rep["T_raw"].sum()}/{len(rep)}; größte Abweichung T {rep["max_abs_T"].max():.3g} d.', '',
             '## Je Modus über alle Optionen', '',
             '| Modus | U_epi,T Median (d²) | U_epi,T Mittel | Anteil U_epi,T = 0 | Rauschboden U_alea/J Median | roh Var_k Median | '
             'CV_epi,T Median | CV_epi,T > 0,3 | CV_epi,D > 0,3 | ausgeschlossen | Mittel T |', '|' + '---|'*11]
    for m in MODES:
        x = res[res['mode'] == m]
        lines.append(f'| {m} | {x.epi_var_T.median():.2f} | {x.epi_var_T.mean():.2f} | {100*(x.epi_var_T == 0).mean():.0f} % | '
                     f'{x.noise_floor_T.median():.2f} | {x.epi_var_raw_T.median():.2f} | {x.epi_cv_T.median():.3f} | '
                     f'{100*(x.epi_cv_T > .3).mean():.1f} % | {100*(x.epi_cv_D > .3).mean():.1f} % | {100*x.excluded.mean():.1f} % | '
                     f'{x.mean_T.mean():.2f} |')
    lines += ['', '## U_epi,T (korrigiert, d²) je Wahlpunkt: Median / Mittel', '', '| Punkt | ' + ' | '.join(MODES) + ' |',
              '|' + '---|'*(len(MODES)+1)]
    for p in POINTS:
        cells = []
        for m in MODES:
            x = res[(res['mode'] == m) & (res.point == p)]
            cells.append(f'{x.epi_var_T.median():.2f} / {x.epi_var_T.mean():.2f}')
        lines.append(f'| {p} | ' + ' | '.join(cells) + ' |')
    lines += ['', '## CV/ERM-Entscheidung je Modus (Anzahl Entscheidungen)', '']
    dec = res.drop_duplicates(['mode', 'key'])
    tab = pd.crosstab(dec['mode'], dec['reason']).reindex(MODES)
    lines += ['| Modus | ' + ' | '.join(tab.columns) + ' |', '|' + '---|'*(len(tab.columns)+1)]
    lines += [f'| {m} | ' + ' | '.join(str(int(v)) for v in tab.loc[m]) + ' |' for m in MODES]
    same = {m: int((dec[dec['mode'] == m].set_index('key').best == dec[dec['mode'] == 'shared'].set_index('key').best).sum()) for m in MODES}
    lines += ['', 'Gleiche Wahl wie shared: ' + ', '.join(f'{m} {same[m]}/{n_dec}' for m in MODES), '']
    (HERE/'ergebnis.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
