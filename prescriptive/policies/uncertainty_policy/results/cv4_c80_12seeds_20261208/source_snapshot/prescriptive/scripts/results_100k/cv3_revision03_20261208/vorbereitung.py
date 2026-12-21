"""Revision 03 (Nutzerentscheidung 2026-12-08 abends): Vorbereitung mit dem Bank-Soll-Modell process_models/BPIC17_ToBe_bank.bpmn.

Übernommen aus cv2_revision02_20261208 (dort unverändert): Wahlpunkt-Besuche (besuche.pkl), Bankmodell (bank_modell.pkl, kopiert),
die 200 Kalibrier-/Validierungsentscheidungen (gleiche Rollen und Saaten), s_T, Lückendeckel, q_T.
Neu:
- D_hist aller Besuche gegen das neue Modell; q_D(p) = nearest-rank-P90 über die Trainingsbesuche → referenz.json. q_D dient nur
  dem ERM-Schalter (Nutzer: historische P90-Referenz für die ERM-Aktivierung unverändert beibehalten).
- kritisch_faelle.csv: weitere historische, ungesehene Entscheidungen für die Verteilung von R = max_sicher μ_D (Schwelle der
  kritischen Entscheidungen): aus testfaelle_rest.json je Punkt 250 Fälle, je Fall höchstens eine Entscheidung (gezogen wie die
  Kalibrierfälle), Saat 20261209. Mit den 50 Kalibrierentscheidungen 300 je Punkt.
- bank_v3/seed{s}_cases.csv: Bank-Arm aus cv_olsv_12seeds_20261208 (Ereignisse unverändert) mit dem neuen Modell neu bewertet.
Aufruf: process-simulation-engine/.venv/bin/python prescriptive/scripts/results_100k/cv3_revision03_20261208/vorbereitung.py
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PREP = ROOT/'prescriptive/scripts/results_100k/cv2_revision02_20261208'
OLD = ROOT/'prescriptive/policies/uncertainty_policy/results/cv_olsv_12seeds_20261208'
CATALOG = OLD/'catalog.yaml'
PROCESS_MODEL = str(ROOT/'process_models/BPIC17_ToBe_bank.bpmn')
EXTRA_PER_POINT, SEED_EXTRA = 250, 20261209
SEEDS = range(12)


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
    from preprocessing import preprocess
    from prescriptive.policies.konformanz_policy import projektion_events
    from prescriptive.policies.uncertainty_policy.cv2_policy import p90
    from prescriptive.policies.uncertainty_policy.evaluation import case_metrics
    if Path(interventions.CANDIDATES_FILE).resolve() != CATALOG.resolve():raise ValueError('Katalog nicht aktiv')
    points = [p.name for p in interventions.choice_points('bpic17') if p.kind == 'control_flow']
    visits = pd.read_pickle(PREP/'besuche.pkl').rename(columns={'D_hist': 'D_hist_alt'})
    raw, _, _ = load_dataset('bpic17')
    log = preprocess('bpic17', raw, verbose=False)
    del raw
    log['case:concept:name'] = log['case:concept:name'].astype(str)
    log = log.sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    traces = {c: projektion_events(p[['concept:name', 'lifecycle:transition']].to_dict('records'))
              for c, p in log.groupby('case:concept:name', sort=False)}
    del log
    unique = sorted({traces[c] for c in visits.case.unique()})
    with Pool(28) as pool:
        deviations = dict(zip(unique, pool.map(_align, unique, chunksize=50)))
    visits['D_hist'] = visits.case.map(lambda c: deviations[traces[c]])
    print(f'{len(unique)} Spuren gegen das neue Modell ausgerichtet, {time.perf_counter()-started:.0f} s', flush=True)

    # historische Referenz je Punkt (Training), q_T unverändert, q_D neu
    old = json.loads((PREP/'referenz.json').read_text())
    train = visits[~visits.test]
    historical = {}
    for p in points:
        part = train[train.point == p]
        q_T = p90(part.T_hist)
        if abs(q_T-old['historical'][p]['q_T']) > 1e-9:raise ValueError(f'q_T weicht ab: {p}')
        historical[p] = {**old['historical'][p], 'q_D': p90(part.D_hist), 'mean_D': float(part.D_hist.mean()),
                         'share_D_equal_q': float((part.D_hist == p90(part.D_hist)).mean()),
                         'D_distribution': {str(int(k)): int(v) for k, v in part.D_hist.value_counts().sort_index().items()},
                         'q_D_old_model': old['historical'][p]['q_D'], 'mean_D_old_model': old['historical'][p]['mean_D']}
    reference = {**old, 'created': pd.Timestamp.now(tz='Europe/Vienna').isoformat(), 'historical': historical,
                 'process_model': PROCESS_MODEL, 'distinct_traces': len(unique),
                 'note': 'Revision 03: wie cv2_revision02_20261208/referenz.json, D_hist/q_D gegen BPIC17_ToBe_bank.bpmn; q_T, s_T, '
                         'Deckel, Bankgüte unverändert übernommen.'}
    (HERE/'referenz.json').write_text(json.dumps(reference, indent=1, ensure_ascii=False))
    shutil.copyfile(PREP/'bank_modell.pkl', HERE/'bank_modell.pkl')

    # Kalibrierentscheidungen: dieselben 200, D_hist neu
    new_d = visits.set_index(['case', 'point', 'index']).D_hist
    calibration = pd.read_csv(PREP/'kalibrier_faelle.csv').rename(columns={'D_hist': 'D_hist_alt'})
    calibration['case'] = calibration.case.astype(str)
    calibration['D_hist'] = [int(new_d[(r.case, r.point, r.index)]) for r in calibration.itertuples()]
    calibration.to_csv(HERE/'kalibrier_faelle.csv', index=False)

    # weitere historische, ungesehene Entscheidungen für die Verteilung von R
    rest = set(json.loads((PREP/'testfaelle_rest.json').read_text())['cases'])
    if rest & set(calibration.case):raise ValueError('Kalibrierfälle in der Restliste')
    rng = np.random.default_rng(SEED_EXTRA)
    used, chosen = set(), []
    for p in points:
        candidates = visits[visits.test & visits.case.isin(rest) & (visits.point == p) & ~visits.case.isin(used)]
        cases = rng.choice(sorted(candidates.case.unique()), size=EXTRA_PER_POINT, replace=False)
        for case in cases:
            options = candidates[candidates.case == case]
            pick = options.iloc[int(rng.integers(len(options)))]
            chosen.append({**pick.to_dict(), 'role': 'kritisch'})
            used.add(case)
    extra = pd.DataFrame(chosen)
    extra.to_csv(HERE/'kritisch_faelle.csv', index=False)
    (HERE/'testfaelle_rest.json').write_text(json.dumps({'cases': sorted(rest-used), 'removed_for_r_distribution': sorted(used),
        'note': 'Revision 03: Restliste aus Revision 02 ohne die 1.000 Fälle von kritisch_faelle.csv.'}, indent=1))

    # Bank-Arm mit dem neuen Modell bewerten (Ereignisse aus cv_olsv, gleiche Saat; Zeiten unverändert)
    (HERE/'bank_v3').mkdir(exist_ok=True)
    bank_rows = []
    for s in SEEDS:
        events = pd.read_pickle(OLD/f'seed{s}/bank/events.pkl')
        before = pd.read_csv(OLD/f'seed{s}/bank/cases.csv')
        cases = case_metrics(events, set(before.case[before.truncated]), PROCESS_MODEL)
        if sorted(cases.case) != sorted(before.case) or len(cases) != 200:raise ValueError(f'Bank Seed {s}: Fälle passen nicht')
        merged = before.set_index('case').cycle_days.reindex(cases.case).to_numpy()
        if not np.allclose(merged, cases.cycle_days.to_numpy()):raise ValueError(f'Bank Seed {s}: Durchlaufzeiten passen nicht')
        cases.to_csv(HERE/'bank_v3'/f'seed{s}_cases.csv', index=False)
        bank_rows.append({'seed': s, 'conformant_old': float(100*before.conformant.mean()), 'conformant_new': float(100*cases.conformant.mean()),
                          'deviations_old': float(before.conformance_deviations.mean()), 'deviations_new': float(cases.conformance_deviations.mean()),
                          'cycle_days': float(cases.cycle_days.mean())})
    bank = pd.DataFrame(bank_rows)

    lines = ['# Revision 03 · Vorbereitung (Bank-Soll-Modell BPIC17_ToBe_bank.bpmn)', '',
             f"{len(visits)} Besuche, {len(unique)} Spuren neu ausgerichtet, {time.perf_counter()-started:.0f} s", '',
             '## Historische Referenz (Trainingsbesuche; q_D nur für den ERM-Schalter)', '',
             '| Punkt | n | q_T (d) | q_D alt | q_D neu | mittl. D alt | mittl. D neu | Anteil D = q_D neu |', '|---|---|---|---|---|---|---|---|']
    lines += [f"| {p} | {h['n']} | {h['q_T']:.2f} | {h['q_D_old_model']:.0f} | {h['q_D']:.0f} | {h['mean_D_old_model']:.2f} | "
              f"{h['mean_D']:.2f} | {h['share_D_equal_q']:.3f} |" for p, h in historical.items()]
    lines += ['', '## Entscheidungen für Kalibrierung und Verteilung von R', '',
              '| Punkt | Kalibrierung | Validierung | weitere (kritisch_faelle) | mittl. D_hist neu (alle) |', '|---|---|---|---|---|']
    both = pd.concat([calibration, extra])
    for p in points:
        lines.append(f"| {p} | {int(((calibration.point == p) & (calibration.role == 'kalibrierung')).sum())} | "
                     f"{int(((calibration.point == p) & (calibration.role == 'validierung')).sum())} | {int((extra.point == p).sum())} | "
                     f"{both[both.point == p].D_hist.mean():.2f} |")
    lines += ['', '## Bank-Arm (cv_olsv_12seeds_20261208, 12 Seeds × 200) mit beiden Modellen', '',
              f"konform alt {bank.conformant_old.mean():.1f} %, neu {bank.conformant_new.mean():.1f} %; Abweichungen je Fall alt "
              f"{bank.deviations_old.mean():.3f}, neu {bank.deviations_new.mean():.3f}; Durchlaufzeit {bank.cycle_days.mean():.2f} d"]
    (HERE/'vorbereitung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines), flush=True)


if __name__ == '__main__':main()
