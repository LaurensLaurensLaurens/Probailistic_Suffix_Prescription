"""Revision 04 in v5 (Nutzerwunsch 2026-12-09 vormittags): Vorbereitung aus dem v5-RCT60k-Log für die 11 Optionsnetze
von Laurens-1TF1 ep15 (laurens_1tf1_ep15_ol11_20261208_105536).

Wie cv2_revision02_20261208/vorbereitung.py (echter Log), aber:
- Log: prescriptive/data/rct_bpic17_sim_v5_kontext_60k/log_raw.pkl (Trainingslog der Netze), preprocess wie train_psp_real.
- Testfälle: helpers.training.test_cases (dieselben 12.000 wie beim Training); historisch = die übrigen 48.000 Fälle.
- Katalog v5 (5 Kontrollflusspunkte, channel+angebot_nachlegen mit 3 Optionen), Prozessmodell BPIC17_ToBe_angepasst.bpmn
  (wie alle bisherigen v5-Läufe; Nutzerentscheidung 2026-12-09).
- Kein Bankmodell (Revision 04 braucht keins).
- s_T und Lückendeckel unverändert aus dem CV/ERM-Lauf der 11 Netze (policy/cv_reference.json).
Besuch = Entscheidungs-Event, direkt danach eine Option des Punkts, mindestens zwei Optionen zulässig (WorkState); bei Punkten mit
angebot_nachlegen nur der erste Besuch je Fall. T_hist = Restzeit bis Fallende (Tage), D_hist = Abweichungen des ganzen Falls.
q_T/q_D = nearest-rank P90 je Punkt über die historischen Besuche (ERM-Schalter), D_distribution für die Nebenbedingung.
Hinweis: Im RCT-Log sind die Wahlen an den Punkten zufällig; die historische Verteilung ist die des Trainingslogs der Netze.
Kalibrierung: aus den Testfällen je Punkt 50 Fälle (30 Kalibrierung, 20 Validierung), je Fall höchstens eine Entscheidung.
Aufruf: process-simulation-engine/.venv/bin/python prescriptive/scripts/results_100k/cv4_v5_20261209/vorbereitung.py [--workers N]
"""
import argparse
import json
from multiprocessing import Pool
import os
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OL11 = ROOT/'prescriptive/scripts/results_100k/laurens_1tf1_ep15_ol11_20261208_105536'
CATALOG = OL11/'policy/catalog.yaml'
CV_REFERENCE = OL11/'policy/cv_reference.json'
LOG = ROOT/'prescriptive/data/rct_bpic17_sim_v5_kontext_60k/log_raw.pkl'
PROCESS_MODEL = str(ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
PER_POINT, CALIBRATION = 50, 30
SEED = 20261209


def _align(trace):
    from prescriptive.policies.konformanz_policy import AlignmentZeitlimit, abweichungen
    try:
        return abweichungen(trace, PROCESS_MODEL)
    except AlignmentZeitlimit:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=12)
    parser.add_argument('--limit-cases', type=int, default=0, help='nur die ersten N Fälle (Test, schreibt nach test_vorbereitung/)')
    args = parser.parse_args()
    out = HERE/'test_vorbereitung' if args.limit_cases else HERE
    out.mkdir(exist_ok=True)
    started = time.perf_counter()
    os.environ['PSP_CATALOG'] = str(CATALOG)
    sys.path[:0] = [str(ROOT), str(ROOT/'prescriptive'), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import interventions
    from interventions.work_state import WorkState
    from preprocessing import preprocess
    from prescriptive.helpers.training import test_cases
    from prescriptive.policies.konformanz_policy import projektion_events
    from prescriptive.policies.uncertainty_policy.cv2_policy import event_token, p90
    if Path(interventions.CANDIDATES_FILE).resolve() != CATALOG.resolve():raise ValueError('Katalog nicht aktiv')
    points = [p for p in interventions.choice_points('bpic17') if p.kind == 'control_flow']
    if len(points) != 5:raise ValueError(f'5 Kontrollflusspunkte erwartet: {[p.name for p in points]}')
    log = preprocess('bpic17', pd.read_pickle(LOG), verbose=False)
    test = set(map(str, test_cases(log)))
    if len(test) != 12000:raise ValueError(f'12.000 Testfälle erwartet, {len(test)}')
    log['case:concept:name'] = log['case:concept:name'].astype(str)
    log = log.sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    if args.limit_cases:
        keep = sorted(log['case:concept:name'].unique())[:args.limit_cases]
        log = log[log['case:concept:name'].isin(set(keep))]
    print(f"{log['case:concept:name'].nunique()} Fälle geladen, {time.perf_counter()-started:.0f} s", flush=True)
    decision = {p.name: f'{p.activity}|{p.lifecycle}' for p in points}
    option_tokens = {p.name: {interventions.option_token(o): o for o in p.options} for p in points}
    first_only = {p.name for p in points if 'angebot_nachlegen' in p.name.split('+')}
    columns = ['concept:name', 'lifecycle:transition', 'time:timestamp']
    rows, traces = [], {}
    for case, part in log.groupby('case:concept:name', sort=False):
        events = part[columns].to_dict('records')
        tokens = [event_token(e) for e in events]
        times = part['time:timestamp'].map(lambda t: pd.Timestamp(t).value/1e9).to_numpy()
        traces[case] = projektion_events(events)
        state, seen = WorkState(), {}
        for i, token in enumerate(tokens[:-1]):
            state.push(token)
            for p in points:
                if token != decision[p.name] or tokens[i+1] not in option_tokens[p.name]:continue
                seen[p.name] = seen.get(p.name, 0)+1
                if p.name in first_only and seen[p.name] > 1:continue
                admissible = [o for o in p.options if state.permits(interventions.option_token(o))]
                if len(admissible) < 2:continue
                label = option_tokens[p.name][tokens[i+1]]
                rows.append({'case': case, 'point': p.name, 'visit': seen[p.name], 'index': i, 'time': float(times[i]),
                             'label': label, 'y': int(p.options.index(label)), 'n_admissible': len(admissible),
                             'T_hist': float((times[-1]-times[i])/86400), 'test': case in test})
    visits = pd.DataFrame(rows)
    del log
    print(f'{len(visits)} relevante Besuche, {visits.case.nunique()} Fälle, {time.perf_counter()-started:.0f} s', flush=True)
    unique = sorted({traces[c] for c in visits.case.unique()})
    print(f'{len(unique)} verschiedene Spuren ausrichten ({args.workers} Prozesse) …', flush=True)
    t0 = time.perf_counter()
    with Pool(args.workers) as pool:
        deviations = {}
        for k, value in enumerate(pool.imap(_align, unique, chunksize=20)):
            deviations[unique[k]] = value
            if (k+1) % 2000 == 0:
                rate = (k+1)/(time.perf_counter()-t0)
                print(f'  {k+1}/{len(unique)} Spuren, noch ≈ {(len(unique)-k-1)/rate/60:.1f} min', flush=True)
    timeouts = sum(v is None for v in deviations.values())
    visits['D_hist'] = visits.case.map(lambda c: deviations[traces[c]])
    dropped = int(visits.D_hist.isna().sum())
    visits = visits.dropna(subset=['D_hist']).astype({'D_hist': int})
    print(f'ausgerichtet in {time.perf_counter()-t0:.0f} s; Zeitlimit {timeouts} Spuren ({dropped} Besuche verworfen)', flush=True)

    # Kalibrier-/Validierungsfälle aus den Testfällen (fallweise, je Fall höchstens eine Entscheidung)
    rng = np.random.default_rng(SEED)
    used, chosen = set(), []
    for p in points:
        candidates = visits[visits.test & (visits.point == p.name) & ~visits.case.isin(used)]
        size = min(PER_POINT, candidates.case.nunique())
        cases = rng.choice(sorted(candidates.case.unique()), size=size, replace=False)
        roles = rng.permutation(['kalibrierung']*round(size*CALIBRATION/PER_POINT)+['validierung']*(size-round(size*CALIBRATION/PER_POINT)))
        for case, role in zip(cases, roles):
            options = candidates[candidates.case == case]
            pick = options.iloc[int(rng.integers(len(options)))]
            chosen.append({**pick.to_dict(), 'role': role})
            used.add(case)
    chosen = pd.DataFrame(chosen)
    chosen.to_csv(out/'kalibrier_faelle.csv', index=False)

    # historische Referenz je Punkt (Nicht-Testfälle)
    train = visits[~visits.test]
    q = {}
    for p in points:
        part = train[train.point == p.name]
        q[p.name] = {'n': int(len(part)), 'cases': int(part.case.nunique()), 'q_T': p90(part.T_hist), 'q_D': p90(part.D_hist),
                     'mean_T': float(part.T_hist.mean()), 'mean_D': float(part.D_hist.mean()),
                     'share_D_equal_q': float((part.D_hist == p90(part.D_hist)).mean()),
                     'D_distribution': {str(int(k)): int(v) for k, v in part.D_hist.value_counts().sort_index().items()},
                     'label_shares': {str(k): float(v) for k, v in part.label.value_counts(normalize=True).items()},
                     'mean_D_by_label': {str(k): float(v) for k, v in part.groupby('label').D_hist.mean().items()},
                     'mean_T_by_label': {str(k): float(v) for k, v in part.groupby('label').T_hist.mean().items()}}
    cv_reference = json.loads(CV_REFERENCE.read_text())
    reference = {'created': pd.Timestamp.now(tz='Europe/Vienna').isoformat(), 'time_scale_days': cv_reference['time_scale_days'],
                 'gap_caps_days': cv_reference['gap_caps_days'], 'default_gap_cap_days': cv_reference['default_gap_cap_days'],
                 'historical': q, 'quantile': 'nearest rank, value with rank ceil(0.9 n)',
                 'visits_total': int(len(visits)), 'visits_historical': int((~visits.test).sum()), 'distinct_traces': len(unique),
                 'alignment_timeouts': timeouts, 'visits_dropped_timeout': dropped, 'test_cases': len(test),
                 'calibration_cases': len(used), 'catalog': str(CATALOG), 'process_model': PROCESS_MODEL, 'log': str(LOG),
                 'cv_reference': str(CV_REFERENCE), 'limit_cases': args.limit_cases, 'seconds': time.perf_counter()-started,
                 'note': 'v5 RCT60k: historical = non-test cases of the networks\' training log (randomized choices at the points)'}
    (out/'referenz.json').write_text(json.dumps(reference, indent=1, ensure_ascii=False))
    visits.to_pickle(out/'besuche.pkl')
    (out/'testfaelle_rest.json').write_text(json.dumps({'cases': sorted(test-used), 'removed_for_calibration': sorted(used)}, indent=1))
    lines = ['# Revision 04 in v5 · Vorbereitung (v5-RCT60k, BPIC17_ToBe_angepasst)', '',
             f"{len(visits)} relevante Besuche ({reference['visits_historical']} historisch), {len(unique)} Spuren ausgerichtet "
             f"(Zeitlimit {timeouts}), {reference['seconds']:.0f} s", '',
             '| Punkt | n hist. | q_T (d) | mittl. T | q_D | mittl. D | Anteil D = q_D | D-Verteilung | mittl. D je Option |',
             '|---|---|---|---|---|---|---|---|---|']
    for p in points:
        a = q[p.name]
        lines.append(f"| {p.name} | {a['n']} | {a['q_T']:.2f} | {a['mean_T']:.2f} | {a['q_D']:.0f} | {a['mean_D']:.2f} | "
                     f"{a['share_D_equal_q']:.2f} | " + ', '.join(f'{k}: {v}' for k, v in a['D_distribution'].items()) + ' | ' +
                     ', '.join(f'{k}: {v:.2f}' for k, v in a['mean_D_by_label'].items()) + ' |')
    lines += ['', '## Kalibrier-/Validierungsentscheidungen', '', '| Punkt | Kalibrierung | Validierung |', '|---|---|---|']
    for p in points:
        lines.append(f"| {p.name} | {int(((chosen.point == p.name) & (chosen.role == 'kalibrierung')).sum())} | "
                     f"{int(((chosen.point == p.name) & (chosen.role == 'validierung')).sum())} |")
    (out/'vorbereitung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines), flush=True)


if __name__ == '__main__':main()
