"""Revision 02 (2026-12-08), Vorbereitung aus dem echten BPIC17-Log: Wahlpunkt-Besuche, Bankmodell je Punkt, historische P90
q_T(p)/q_D(p), Auswahl der Kalibrier- und Validierungsfälle.

Besuch = Entscheidungs-Event, direkt danach eine Option des Punkts (wie der Simulator die Policy fragt); relevant, wenn nach
dem Prefix (WorkState wie engine.control_options, ohne Live-Sitzungen) mindestens zwei Optionen zulässig sind; beim Nachlegen
nur der erste Besuch je Fall. Training = echte Fälle ohne die 6.301 Testfälle von ZZ-TF1/olsv.
T_hist = Restzeit vom Entscheidungs-Event bis Fallende (Tage); D_hist = Alignment-Abweichungen des ganzen Falls.
q = nearest-rank P90 über alle relevanten Trainingsbesuche je Punkt (Optionen zusammen).
Bankmodell: XGBoost je Punkt, Label = historisch gewählte Option, Merkmale cv2_policy.FeatureSpec (nur Prefix).
Kalibrierung: aus den Testfällen je Punkt 50 Fälle (30 Kalibrierung, 20 Validierung), je Fall höchstens eine Entscheidung;
diese 200 Fälle fallen aus der Testliste (testfaelle_rest.json). Die Bankgüte wird auf den übrigen Testfällen gemessen.
Aufruf: process-simulation-engine/.venv/bin/python prescriptive/scripts/results_100k/cv2_revision02_20261208/vorbereitung.py
"""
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
RUN = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
CATALOG = RUN/'catalog.yaml'
CV_REFERENCE = RUN/'cv_reference.json'
TEST_MODEL = ROOT/'prescriptive/models/psp_model_durchlaufzeit_real_alle_s60_normal_zaehler_zeit_tf1.pkl'
PROCESS_MODEL = str(ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
PER_POINT, CALIBRATION = 50, 30
SEED = 20261208


def _align(trace):
    from prescriptive.policies.konformanz_policy import abweichungen
    return abweichungen(trace, PROCESS_MODEL)


def main():
    started = time.perf_counter()
    os.environ['PSP_CATALOG'] = str(CATALOG)
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths, load_dataset
    add_paths()
    import interventions
    from interventions.work_state import WorkState
    from preprocessing import preprocess
    from prescriptive.estimators.psp_model import PSPModel
    from prescriptive.policies.konformanz_policy import projektion_events
    from prescriptive.policies.uncertainty_policy.cv2_policy import BankModel, FeatureSpec, event_token, p90
    if Path(interventions.CANDIDATES_FILE).resolve() != CATALOG.resolve():raise ValueError('Katalog nicht aktiv')
    points = [p for p in interventions.choice_points('bpic17') if p.kind == 'control_flow']
    raw, _, _ = load_dataset('bpic17')
    log = preprocess('bpic17', raw, verbose=False)
    del raw
    test = set(map(str, PSPModel.load(str(TEST_MODEL)).test_cases))
    log['case:concept:name'] = log['case:concept:name'].astype(str)
    log = log.sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    columns = ['concept:name', 'lifecycle:transition', 'time:timestamp', 'case:LoanGoal', 'case:ApplicationType',
               'case:RequestedAmount']
    train_tokens = log.loc[~log['case:concept:name'].isin(test)]
    spec = FeatureSpec(vocab=sorted((train_tokens['concept:name'].astype(str)+'|'+train_tokens['lifecycle:transition'].astype(str)).unique()),
                       goals=sorted(train_tokens['case:LoanGoal'].dropna().astype(str).unique()),
                       types=sorted(train_tokens['case:ApplicationType'].dropna().astype(str).unique()))
    del train_tokens
    helper = BankModel(spec, {}, {p.name: tuple(p.options) for p in points})
    decision = {p.name: f'{p.activity}|{p.lifecycle}' for p in points}
    option_tokens = {p.name: {interventions.option_token(o): o for o in p.options} for p in points}
    rows, features, traces = [], [], {}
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
                if p.name == 'angebot_nachlegen' and seen[p.name] > 1:continue
                admissible = [o for o in p.options if state.permits(interventions.option_token(o))]
                if len(admissible) < 2:continue
                rows.append({'case': case, 'point': p.name, 'visit': seen[p.name], 'index': i, 'time': float(times[i]),
                             'label': option_tokens[p.name][tokens[i+1]], 'y': int(p.options.index(option_tokens[p.name][tokens[i+1]])),
                             'T_hist': float((times[-1]-times[i])/86400), 'test': case in test})
                features.append(helper.features(p, events[:i+1]))
    visits = pd.DataFrame(rows)
    X = np.vstack(features)
    print(f'{len(visits)} relevante Besuche, {visits.case.nunique()} Fälle, {time.perf_counter()-started:.0f} s', flush=True)
    unique = sorted(set(traces[c] for c in visits.case.unique()))
    with Pool(28) as pool:
        deviations = dict(zip(unique, pool.map(_align, unique, chunksize=50)))
    visits['D_hist'] = visits.case.map(lambda c: deviations[traces[c]])
    print(f'{len(unique)} verschiedene Spuren ausgerichtet, {time.perf_counter()-started:.0f} s', flush=True)

    # Kalibrier-/Validierungsfälle aus den Testfällen (fallweise, je Fall höchstens eine Entscheidung)
    rng = np.random.default_rng(SEED)
    used, chosen = set(), []
    for p in points:
        candidates = visits[visits.test & (visits.point == p.name) & ~visits.case.isin(used)]
        cases = rng.choice(sorted(candidates.case.unique()), size=PER_POINT, replace=False)
        roles = rng.permutation(['kalibrierung']*CALIBRATION+['validierung']*(PER_POINT-CALIBRATION))
        for case, role in zip(cases, roles):
            options = candidates[candidates.case == case]
            pick = options.iloc[int(rng.integers(len(options)))]
            chosen.append({**pick.to_dict(), 'role': role})
            used.add(case)
    chosen = pd.DataFrame(chosen)
    chosen.to_csv(HERE/'kalibrier_faelle.csv', index=False)
    rest = sorted(test-used)
    (HERE/'testfaelle_rest.json').write_text(json.dumps({'cases': rest, 'removed_for_calibration': sorted(used),
        'note': '6.301 Testfälle von ZZ-TF1/olsv ohne die 200 Kalibrier-/Validierungsfälle (Revision 02); spätere '
                'Prognose-Auswertungen nur auf dieser Liste, nicht direkt vergleichbar mit Zahlen auf allen 6.301.'}, indent=1))

    # historische P90 je Punkt (nur Training)
    train = visits[~visits.test]
    reference = json.loads(CV_REFERENCE.read_text())
    q = {}
    for p in points:
        part = train[train.point == p.name]
        q[p.name] = {'n': int(len(part)), 'cases': int(part.case.nunique()), 'q_T': p90(part.T_hist), 'q_D': p90(part.D_hist),
                     'mean_T': float(part.T_hist.mean()), 'mean_D': float(part.D_hist.mean()),
                     'share_D_equal_q': float((part.D_hist == p90(part.D_hist)).mean()),
                     'D_distribution': {str(int(k)): int(v) for k, v in part.D_hist.value_counts().sort_index().items()},
                     'label_shares': {str(k): float(v) for k, v in part.label.value_counts(normalize=True).items()}}

    # Bankmodell je Punkt
    import xgboost as xgb
    from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
    models, quality = {}, {}
    evaluation = visits.test & ~visits.case.isin(used)
    for p in points:
        mask = (visits.point == p.name).to_numpy()
        tr = np.flatnonzero(mask & ~visits.test.to_numpy())
        cases = visits.case.to_numpy()[tr]
        stop_cases = set(np.random.default_rng(SEED+1).choice(sorted(set(cases)), size=max(1, len(set(cases))//10), replace=False))
        stop = np.isin(cases, list(stop_cases))
        y = visits.y.to_numpy()
        model = xgb.XGBClassifier(n_estimators=1000, max_depth=4, learning_rate=.05, subsample=.8, colsample_bytree=.8,
                                  min_child_weight=5, tree_method='hist', n_jobs=16, early_stopping_rounds=50,
                                  eval_metric='logloss', random_state=SEED)
        model.fit(X[tr[~stop]], y[tr[~stop]], eval_set=[(X[tr[stop]], y[tr[stop]])], verbose=False)
        models[p.name] = model
        te = np.flatnonzero(mask & evaluation.to_numpy())
        prob = model.predict_proba(X[te])[:, 1]
        truth = y[te]
        majority = int(np.mean(y[tr]) >= .5)
        bins = pd.qcut(prob, 10, duplicates='drop')
        reliability = pd.DataFrame({'p': prob, 'y': truth}).groupby(bins, observed=True).agg(predicted=('p', 'mean'), observed=('y', 'mean'), n=('y', 'size'))
        quality[p.name] = {'train_visits': int(len(tr)), 'test_visits': int(len(te)), 'best_iteration': int(model.best_iteration),
            'share_second_option_test': float(truth.mean()),
            'auc': float(roc_auc_score(truth, prob)) if 0 < truth.mean() < 1 else None,
            'log_loss': float(log_loss(truth, prob, labels=[0, 1])), 'brier': float(brier_score_loss(truth, prob)),
            'brier_prior': float(brier_score_loss(truth, np.full(len(truth), y[tr].mean()))),
            'accuracy': float(np.mean((prob >= .5) == truth)), 'accuracy_majority': float(np.mean(truth == majority)),
            'mean_predicted': float(prob.mean()),
            'reliability': [{'predicted': float(r.predicted), 'observed': float(r.observed), 'n': int(r.n)} for r in reliability.itertuples()]}
    bank = BankModel(spec, models, {p.name: tuple(p.options) for p in points},
                     {'created': pd.Timestamp.now(tz='Europe/Vienna').isoformat(), 'features': spec.names(), 'quality': quality,
                      'training': 'real BPIC17 cases without the 6,301 ZZ-TF1/olsv test cases; relevant visits as in vorbereitung.py'})
    bank.save(HERE/'bank_modell.pkl')
    out = {'created': pd.Timestamp.now(tz='Europe/Vienna').isoformat(), 'time_scale_days': reference['time_scale_days'],
           'gap_caps_days': reference['gap_caps_days'], 'default_gap_cap_days': reference['default_gap_cap_days'],
           'historical': q, 'quantile': 'nearest rank, value with rank ceil(0.9 n)', 'bank_quality': quality,
           'visits_total': int(len(visits)), 'visits_train': int((~visits.test).sum()), 'distinct_traces': len(unique),
           'test_cases': len(test), 'calibration_cases': len(used), 'catalog': str(CATALOG), 'process_model': PROCESS_MODEL,
           'source': 'load_dataset(bpic17) + preprocess', 'seconds': time.perf_counter()-started}
    (HERE/'referenz.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
    visits.to_pickle(HERE/'besuche.pkl')
    np.save(HERE/'bank_merkmale.npy', X)
    lines = ['# Revision 02 · Vorbereitung', '', f"{len(visits)} relevante Besuche ({out['visits_train']} Training), "
             f"{len(unique)} Spuren ausgerichtet, {out['seconds']:.0f} s", '', '| Punkt | n Training | q_T (d) | mittl. T | q_D | mittl. D | '
             'Anteil D = q_D | AUC | Brier (Prior) | Treffer (Mehrheit) |', '|---|---|---|---|---|---|---|---|---|---|']
    for p in points:
        a, b = q[p.name], quality[p.name]
        lines.append(f"| {p.name} | {a['n']} | {a['q_T']:.2f} | {a['mean_T']:.2f} | {a['q_D']:.0f} | {a['mean_D']:.2f} | "
                     f"{a['share_D_equal_q']:.2f} | {b['auc'] if b['auc'] is None else round(b['auc'], 3)} | {b['brier']:.4f} ({b['brier_prior']:.4f}) | "
                     f"{b['accuracy']:.3f} ({b['accuracy_majority']:.3f}) |")
    (HERE/'vorbereitung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines), flush=True)


if __name__ == '__main__':main()
