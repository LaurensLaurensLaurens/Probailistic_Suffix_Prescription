"""Spielraum für Conformance im BPIC17-Simulator, Aufbau F (2026-12-08, Nutzerfrage „ist an conformance überhaupt so viel zu
rütteln? Kann man da wesentlich besser werden als die Bank?“).

A. Arme auf denselben 12 Seeds × 200 bewerteten Fällen (Application_700–899): Abweichungen je Fall und Anteil konformer Fälle,
   gepaart gegen die Bank (Bank-Arm aus cv_olsv; Regel/olsv/olsvcf/tlsvk aus f_zwoelf, cv_olsv/cv_zztf1/cv2 online).
B. Zerlegung der Abweichungen im Bank-Arm (Alignment-Züge gegen BPIC17_ToBe_angepasst.bpmn): welche Log-/Modellzüge.
C. Simulator-RCT (rct_tlearner_20261118, 8 × 4.000 Fälle, Optionen 50/50 an den 4 Punkten, Nachlegen nur 1. Besuch):
   - kausaler Effekt je Punkt und Option auf die Abweichungen des ganzen Falls (andere Punkte zufällig);
   - Zielgruppen-Spielraum: T-Learner (LightGBM, 2-fach Cross-Fitting nach Fall) wählt je Fall die Option mit weniger vorhergesagten
     Abweichungen; Politikwert auf den zurückgehaltenen Fällen per IPW (p = 0,5 bekannt) gegen die beste feste Option.
D. Grobe Obergrenze gegen die Bank: Besuche je Fall × Anteil der Bank-Wahl der schlechteren Option × Effekt (+ Zielgruppengewinn).
Aufruf: process-simulation-engine/.venv/bin/python spielraum.py
"""
from functools import lru_cache
from multiprocessing import Pool
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RES = ROOT/'prescriptive/policies/uncertainty_policy/results'
F12 = ROOT/'prescriptive/scripts/results_100k/modellvergleich_20261116'
RCT = ROOT/'prescriptive/scripts/results_100k/rct_tlearner_20261118'
CATALOG = ROOT/'prescriptive/policies/ev_policy_event_costs/results/d_oe_zustand_20261115/catalog.yaml'
MODEL = str(ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
BANK_MODEL = ROOT/'prescriptive/scripts/results_100k/cv2_revision02_20261208/bank_modell.pkl'
RULE = {'handle_leads': 'W_Handle leads|withdraw', 'annehmen_bei_konzept': 'A_Accepted',
        'annehmen_nach_vervollstaendigung': 'A_Accepted', 'angebot_nachlegen': 'O_Sent (mail and online)'}
SEEDS = range(12)
WORKERS = 12
RCT_MAX_NUMBER = 3300          # spätere Fälle je RCT-Lauf können am Horizont abgeschnitten sein
FOLDS = 2


@lru_cache(maxsize=1)
def _net():
    import pm4py
    return pm4py.convert_to_petri_net(pm4py.read_bpmn(MODEL))


def align(trace):
    """(Abweichungen, Züge) einer projizierten Spur; Logzug '+A (nach B)', Modellzug '−A'."""
    from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
    from pm4py.objects.log.obj import Event, Trace
    net, im, fm = _net()
    result = alignments.apply_trace(Trace([Event({'concept:name': a}) for a in trace]), net, im, fm)
    moves, last = [], 'Start'
    for log, model in result['alignment']:
        if log != '>>' and model == '>>':moves.append(f'+{log} (nach {last})')
        elif log == '>>' and model is not None:moves.append(f'−{model}')
        if log != '>>':last = log
    return int(result['cost']//10000), tuple(moves)


def number(case):
    return int(str(case).rsplit('_', 1)[-1])


def traces_of(events, lo=700, hi=900):
    from prescriptive.policies.konformanz_policy import projektion_events
    out = {}
    for case, part in events.groupby('case:concept:name', sort=False):
        if lo <= number(case) < hi:out[number(case)] = projektion_events(part.to_dict('records'))
    return out


def arm_events():
    sys.path.insert(0, str(F12))
    from f_zwoelf_auswerten import folder
    arms = {'Bank': lambda s: RES/f'cv_olsv_12seeds_20261208/seed{s}/bank/events.pkl',
            'feste Regel': lambda s: folder('regel', s)/'events.pkl',
            'olsv (einfach)': lambda s: folder('olsv_fest300', s)/'events.pkl',
            'olsv + Causal Forest': lambda s: folder('olsvcf_fest300', s)/'events.pkl',
            'tlsvk': lambda s: folder('tlsvk_fest300', s)/'events.pkl',
            'cv_zztf1': lambda s: RES/f'cv_zztf1_ep25_12seeds_20261208/seed{s}/online/events.pkl',
            'cv_olsv': lambda s: RES/f'cv_olsv_12seeds_20261208/seed{s}/online/events.pkl',
            'cv2 (Revision 02)': lambda s: RES/f'cv2_olsv_12seeds_20261208/seed{s}/online/events.pkl'}
    out = {}
    for arm, path in arms.items():
        for s in SEEDS:
            t = traces_of(pd.read_pickle(path(s)))
            if len(t) != 200:raise ValueError(f'{arm} Seed {s}: {len(t)} Fälle')
            out[arm, s] = t
    return out


def rct_data(points, bank):
    import interventions
    from prescriptive.policies.uncertainty_policy.cv2_policy import event_token
    from prescriptive.policies.konformanz_policy import projektion_events
    log = pd.read_pickle(RCT/'rct_log_raw.pkl')
    log['case:concept:name'] = log['case:concept:name'].astype(str)
    log = log[log['case:concept:name'].map(number) < RCT_MAX_NUMBER]
    log = log.sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    choices = pd.read_csv(RCT/'choices.csv')
    choices = choices[(choices.kind == 'control_flow') & (choices.options == 2)]
    choices = choices[choices.case.astype(str).map(number) < RCT_MAX_NUMBER].drop_duplicates(['case', 'point'])
    by_point = {p.name: p for p in points}
    columns = ['concept:name', 'lifecycle:transition', 'time:timestamp', 'case:LoanGoal', 'case:ApplicationType', 'case:RequestedAmount']
    rows, features, traces, cycle = [], {p: [] for p in by_point}, {}, {}
    wanted = choices.groupby('case')
    for case, part in log.groupby('case:concept:name', sort=False):
        events = [{k: v for k, v in e.items() if not (isinstance(v, float) and np.isnan(v))} for e in part[columns].to_dict('records')]
        traces[case] = projektion_events(events)
        t = part['time:timestamp'].map(lambda x: pd.Timestamp(x).value/1e9).to_numpy()
        cycle[case] = (t[-1]-t[0])/86400
        if case not in wanted.groups:continue
        tokens = np.array([event_token(e) for e in events])
        for r in wanted.get_group(case).itertuples():
            p = by_point[r.point]
            hits = np.flatnonzero((np.abs(t-r.time) < 1e-3) & (tokens == f'{p.activity}|{p.lifecycle}'))
            if len(hits) != 1:raise ValueError(f'{case} {r.point}: {len(hits)} Treffer')
            features[r.point].append(bank.features(p, events[:hits[0]+1]))
            rows.append({'case': case, 'point': r.point, 'rule': int(r.choice == RULE[r.point]), 'elapsed_events': int(hits[0]+1)})
    return pd.DataFrame(rows), {p: np.vstack(v) for p, v in features.items()}, traces, cycle


def targeting(frame, X, rng):
    """T-Learner mit Cross-Fitting; IPW-Politikwerte (p = 0,5) auf den zurückgehaltenen Fällen. Kleiner = besser (Abweichungen)."""
    import lightgbm as lgb
    cases = frame.case.unique()
    fold_of = dict(zip(cases, rng.integers(0, FOLDS, len(cases))))
    fold = frame.case.map(fold_of).to_numpy()
    y, a = frame.D.to_numpy(float), frame.rule.to_numpy()
    tau = np.zeros(len(frame))
    for f in range(FOLDS):
        train, test = fold != f, fold == f
        pred = {}
        for arm in (0, 1):
            m = lgb.LGBMRegressor(n_estimators=200, learning_rate=.05, num_leaves=15, min_child_samples=100, subsample=.8,
                                  subsample_freq=1, colsample_bytree=.8, verbose=-1, random_state=f)
            m.fit(X[train & (a == arm)], y[train & (a == arm)])
            pred[arm] = m.predict(X[test])
        tau[test] = pred[1]-pred[0]                  # Regel − andere: < 0 → Regel weniger Abweichungen
    choose_rule = (tau < 0).astype(int)
    psi = lambda pol: y*(a == pol)/.5
    v_rule, v_other, v_pi = psi(np.ones_like(a)), psi(np.zeros_like(a)), psi(choose_rule)
    best = v_rule if v_rule.mean() <= v_other.mean() else v_other
    d = v_pi-best
    return {'V_regel': v_rule.mean(), 'V_andere': v_other.mean(), 'V_zielgruppe': v_pi.mean(),
            'gewinn_zielgruppe_gegen_beste_feste': -d.mean(), 'se': d.std(ddof=1)/np.sqrt(len(d)),
            'anteil_tau_andere_besser': float((tau > 0).mean()), 'tau_sd': float(tau.std())}


def main():
    started = time.perf_counter()
    os.environ['PSP_CATALOG'] = str(CATALOG)
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import interventions
    from prescriptive.policies.uncertainty_policy.cv2_policy import BankModel, event_token
    points = [p for p in interventions.choice_points('bpic17') if p.kind == 'control_flow']
    bank_model = BankModel.load(BANK_MODEL)
    arms = arm_events()
    rct, X, rct_traces, rct_cycle = rct_data(points, bank_model)
    print(f'Daten geladen {time.perf_counter()-started:.0f} s; RCT {len(rct_traces)} Fälle, {len(rct)} Entscheidungen', flush=True)
    unique = sorted({t for v in arms.values() for t in v.values()} | set(rct_traces.values()))
    with Pool(WORKERS) as pool:
        aligned = dict(zip(unique, pool.map(align, unique, chunksize=20)))
    print(f'{len(unique)} Spuren ausgerichtet, {time.perf_counter()-started:.0f} s', flush=True)
    # Kontrolle: Bank-Abweichungen = cases.csv
    for s in SEEDS:
        c = pd.read_csv(RES/f'cv_olsv_12seeds_20261208/seed{s}/bank/cases.csv')
        mine = c.case.map(lambda k: aligned[arms['Bank', s][number(k)]][0])
        if not mine.equals(c.conformance_deviations):raise ValueError(f'Bank Seed {s}: Abweichungen weichen von cases.csv ab')

    # A. Arme
    per_seed = pd.DataFrame([{'arm': arm, 'seed': s, 'D': np.mean([aligned[t][0] for t in v.values()]),
                              'konform': np.mean([aligned[t][0] == 0 for t in v.values()])} for (arm, s), v in arms.items()])
    bank = per_seed[per_seed.arm == 'Bank'].set_index('seed')
    rows = []
    for arm, g in per_seed.groupby('arm', sort=False):
        g = g.set_index('seed')
        dd, dk = g.D-bank.D, 100*(g.konform-bank.konform)
        rows.append({'Arm': arm, 'Abweichungen je Fall': round(g.D.mean(), 3), 'konform %': round(100*g.konform.mean(), 1),
                     'Δ Abw. gegen Bank': f'{dd.mean():+.3f} ± {dd.std(ddof=1)/np.sqrt(len(dd)):.3f}' if arm != 'Bank' else '',
                     'Δ konform pp': f'{dk.mean():+.1f} ± {dk.std(ddof=1)/np.sqrt(len(dk)):.1f}' if arm != 'Bank' else ''})
    table_a = pd.DataFrame(rows)

    # B. Züge im Bank-Arm und im Regel-Arm
    def move_table(arm):
        counts, n = {}, 0
        for s in SEEDS:
            for t in arms[arm, s].values():
                n += 1
                for m in aligned[t][1]:counts[m] = counts.get(m, 0)+1
        return pd.Series(counts)/n, n
    bank_moves, n_bank = move_table('Bank')
    rule_moves, _ = move_table('feste Regel')
    cv2_moves, _ = move_table('cv2 (Revision 02)')
    table_b = pd.DataFrame({'Bank': bank_moves, 'Regel': rule_moves, 'cv2': cv2_moves}).fillna(0).sort_values('Bank', ascending=False)
    table_b = table_b[(table_b.max(axis=1) >= .005)].round(3)

    # C. RCT-Effekte und Zielgruppen-Spielraum
    rct['D'] = rct.case.map(lambda c: aligned[rct_traces[c]][0])
    rct['dlz'] = rct.case.map(rct_cycle)
    rng = np.random.default_rng(20261208)
    rows = []
    for p in points:
        f = rct[rct.point == p.name].reset_index(drop=True)
        g = f.groupby('rule')
        m, v, n = g.D.mean(), g.D.var(ddof=1), g.size()
        ate = m[1]-m[0]
        se = np.sqrt(v[1]/n[1]+v[0]/n[0])
        t_ate = f[f.rule == 1].dlz.mean()-f[f.rule == 0].dlz.mean()
        k = f[f.rule == 1].D.eq(0).mean()-f[f.rule == 0].D.eq(0).mean()
        tg = targeting(f, X[p.name], rng)
        rows.append({'Punkt': p.name, 'n': len(f), 'D Regeloption': round(m[1], 3), 'D andere': round(m[0], 3),
                     'Effekt Regel − andere (D)': f'{ate:+.3f} ± {se:.3f}', 'Effekt konform pp': f'{100*k:+.1f}',
                     'Effekt Zeit (d)': f'{t_ate:+.2f}', 'Zielgruppe gegen beste feste (D)':
                     f"{tg['gewinn_zielgruppe_gegen_beste_feste']:+.3f} ± {tg['se']:.3f}",
                     'T-Learner weicht von bester fester Option ab': round(1-tg['anteil_tau_andere_besser'] if ate > 0 else
                                                                            tg['anteil_tau_andere_besser'], 2),
                     '_ate': ate, '_se': se, '_tg': tg['gewinn_zielgruppe_gegen_beste_feste'], '_tgse': tg['se']})
    table_c = pd.DataFrame(rows).set_index('Punkt')

    # D. Obergrenze gegen die Bank: Bank-Besuche je Fall und Wahlanteile aus den Bank-Ereignissen
    decision = {p.name: f'{p.activity}|{p.lifecycle}' for p in points}
    option_tokens = {p.name: {interventions.option_token(o): o for o in p.options} for p in points}
    from interventions.work_state import WorkState
    visits, later = {p.name: [] for p in points}, {p.name: 0 for p in points}
    for s in SEEDS:
        ev = pd.read_pickle(RES/f'cv_olsv_12seeds_20261208/seed{s}/bank/events.pkl')
        for case, part in ev.groupby('case:concept:name', sort=False):
            tokens = [event_token(e) for e in part[['concept:name', 'lifecycle:transition']].to_dict('records')]
            seen, state = set(), WorkState()
            for i in range(len(tokens)-1):
                state.push(tokens[i])
                for p in points:
                    if tokens[i] != decision[p.name] or tokens[i+1] not in option_tokens[p.name]:continue
                    if sum(state.permits(interventions.option_token(o)) for o in p.options) < 2:continue   # nur echte Wahl
                    if p.name in seen:later[p.name] += 1;continue
                    seen.add(p.name)
                    visits[p.name].append(option_tokens[p.name][tokens[i+1]] == RULE[p.name])
    rows = []
    for p in points:
        v = np.array(visits[p.name])
        per_case = len(v)/(len(SEEDS)*200)
        print(p.name, 'spätere echte Besuche je Fall', round(later[p.name]/(len(SEEDS)*200), 3), flush=True)
        ate, se = table_c.loc[p.name, '_ate'], table_c.loc[p.name, '_se']
        worse_share = (1-v.mean()) if ate < 0 else v.mean()   # Bank wählt die Option mit mehr Abweichungen
        gain = per_case*worse_share*abs(ate)
        rows.append({'Punkt': p.name, 'echte Bank-Wahlen je Fall (1. Besuch)': round(per_case, 3), 'Bank wählt Regeloption': round(v.mean(), 3),
                     'konformere Option (RCT)': 'Regeloption' if ate < 0 else 'andere', 'Bank wählt die schlechtere': round(worse_share, 3),
                     'Gewinn feste beste Option (D je Fall)': round(gain, 3), 'SE': round(per_case*worse_share*se, 3),
                     '+ Zielgruppe (D je Fall)': round(per_case*max(table_c.loc[p.name, '_tg'], 0), 3)})
    table_d = pd.DataFrame(rows).set_index('Punkt')
    total_fixed, total_target = table_d['Gewinn feste beste Option (D je Fall)'].sum(), table_d['+ Zielgruppe (D je Fall)'].sum()

    def md(frame, index=True):
        f = frame.reset_index() if index else frame
        return '\n'.join(['| '+' | '.join(map(str, f.columns))+' |', '|'+'---|'*len(f.columns)] +
                         ['| '+' | '.join(map(str, r))+' |' for r in f.to_numpy()])
    bank_d = per_seed[per_seed.arm == 'Bank'].D.mean()
    lines = ['# Spielraum für Conformance im BPIC17-Simulator (Aufbau F)', '',
             f'Modell BPIC17_ToBe_angepasst.bpmn; {len(unique)} verschiedene Spuren ausgerichtet; Bank-Abweichungen gegen cases.csv geprüft.', '',
             '## A. Arme auf denselben 12 Seeds × 200 Fällen', '', md(table_a, index=False), '',
             f'## B. Alignment-Züge je Fall ({n_bank} Bank-Fälle; + = Logzug mit vorheriger Aktivität, − = fehlende Modellaktivität; ≥ 0,005 je Fall)', '',
             md(table_b), '',
             '## C. Simulator-RCT: Effekt der Option auf die Abweichungen des ganzen Falls (andere Punkte zufällig)', '',
             md(table_c.drop(columns=['_ate', '_se', '_tg', '_tgse'])), '',
             'Zielgruppe: T-Learner (LightGBM, Merkmale des Bankmodells, 2-fach Cross-Fitting nach Fall) wählt je Fall die Option mit weniger '
             'vorhergesagten Abweichungen; Wert per IPW auf zurückgehaltenen Fällen; positiv = weniger Abweichungen als die beste feste Option.', '',
             '## D. Grobe Obergrenze gegen die Bank (je bewertetem Fall)', '', md(table_d), '',
             f'Bank {bank_d:.3f} Abweichungen je Fall. Feste beste Option an allen Punkten: −{total_fixed:.3f}; mit Zielgruppenwahl zusätzlich '
             f'−{total_target:.3f} → ≈ {bank_d-total_fixed-total_target:.3f}. Effekte stammen aus dem RCT (andere Punkte zufällig, nicht Bank); '
             'überlappende Punkteffekte sind nicht additiv (siehe kuenstliche_effekte, 11-23).']
    (HERE/'spielraum.md').write_text('\n'.join(lines)+'\n')
    per_seed.to_csv(HERE/'arme_je_seed.csv', index=False)
    table_b.to_csv(HERE/'zuege.csv')
    table_c.to_csv(HERE/'rct_effekte.csv')
    rct.to_csv(HERE/'rct_entscheidungen.csv', index=False)
    print('\n'.join(lines))
    print(f'fertig {time.perf_counter()-started:.0f} s')


if __name__ == '__main__':main()
