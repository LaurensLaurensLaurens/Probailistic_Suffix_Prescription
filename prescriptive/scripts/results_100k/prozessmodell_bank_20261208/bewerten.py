"""Bewertung der Bank-Soll-Modellvarianten (varianten/V*.bpmn, modell_bank.py), 2026-12-08.

Je Variante, Projektion wie bisher (A_/O_ complete, W_ start):
1. echter BPIC17-Log (alle Fälle): Anteil konform, Abweichungen je Fall – Realismus („Bank nicht komplett unkonform“);
2. Arme Aufbau F, 12 Seeds × 200 (Bank, Regel, olsv, olsvcf, tlsvk, cv_zztf1, cv_olsv, cv2): gepaart gegen die Bank;
3. Simulator-RCT (Optionen 50/50): Effekt Regeloption − andere auf Abweichungen/konform je Punkt; Zielgruppenwahl (T-Learner, IPW);
4. grobe Obergrenze der konformsten festen Policy gegen die Bank (Bank-Wahlanteile × RCT-Effekt, alle echten Besuche).
Ausgabe bewertung.md, bewertung_*.csv
"""
from functools import lru_cache
from multiprocessing import Pool
import importlib.util
import os
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
_spec = importlib.util.spec_from_file_location('spielraum', ROOT/'prescriptive/scripts/results_100k/konformanz_spielraum_20261208/spielraum.py')
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)
VARIANTEN = {'V0': 'bisher (angepasst)', 'V1': 'R1 erst senden', 'V2': 'C2 Fast Track nur ohne Nachforderung',
             'V3': 'R1 + C2', 'V4': 'R1 + R2 (Vervollständigung immer vor Annahme)', 'V5': 'R1 + C2 + L (kein Lead-Anruf)'}
WORKERS = 16
_MODEL = {}


def _init(path):
    _MODEL['path'] = path


@lru_cache(maxsize=1)
def _net(path):
    import pm4py
    return pm4py.convert_to_petri_net(pm4py.read_bpmn(path))


def cost(trace):
    from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments
    from pm4py.objects.log.obj import Event, Trace
    net, im, fm = _net(_MODEL['path'])
    return int(alignments.apply_trace(Trace([Event({'concept:name': a}) for a in trace]), net, im, fm)['cost']//10000)


def real_traces():
    from prescriptive.helpers.datasets import load_dataset
    from preprocessing import preprocess
    from prescriptive.policies.konformanz_policy import projektion_events
    raw, _, _ = load_dataset('bpic17')
    log = preprocess('bpic17', raw, verbose=False)
    log = log.sort_values(['case:concept:name', 'time:timestamp'], kind='stable')
    return {c: projektion_events(p[['concept:name', 'lifecycle:transition']].to_dict('records'))
            for c, p in log.groupby('case:concept:name', sort=False)}


def main():
    started = time.perf_counter()
    os.environ['PSP_CATALOG'] = str(sp.CATALOG)
    sys.path[:0] = [str(ROOT), str(ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    import interventions
    from interventions.work_state import WorkState
    from prescriptive.policies.uncertainty_policy.cv2_policy import BankModel, event_token
    points = [p for p in interventions.choice_points('bpic17') if p.kind == 'control_flow']
    arms = sp.arm_events()
    rct, X, rct_traces, rct_cycle = sp.rct_data(points, BankModel.load(sp.BANK_MODEL))
    real = real_traces()
    # Bank-Wahlen (alle echten Besuche) für die Obergrenze
    decision = {p.name: f'{p.activity}|{p.lifecycle}' for p in points}
    otok = {p.name: {interventions.option_token(o): o for o in p.options} for p in points}
    bank_choices = {p.name: [] for p in points}
    for s in sp.SEEDS:
        ev = pd.read_pickle(sp.RES/f'cv_olsv_12seeds_20261208/seed{s}/bank/events.pkl')
        for case, part in ev.groupby('case:concept:name', sort=False):
            tokens = [event_token(e) for e in part[['concept:name', 'lifecycle:transition']].to_dict('records')]
            state = WorkState()
            for i in range(len(tokens)-1):
                state.push(tokens[i])
                for p in points:
                    if tokens[i] != decision[p.name] or tokens[i+1] not in otok[p.name]:continue
                    if sum(state.permits(interventions.option_token(o)) for o in p.options) < 2:continue
                    bank_choices[p.name].append(otok[p.name][tokens[i+1]] == sp.RULE[p.name])
    unique = sorted({t for v in arms.values() for t in v.values()} | set(rct_traces.values()) | set(real.values()))
    print(f'Daten {time.perf_counter()-started:.0f} s; {len(unique)} verschiedene Spuren, echter Log {len(real)} Fälle', flush=True)
    rng = np.random.default_rng(20261208)
    summary, arm_rows, rct_rows, bound_rows = [], [], [], []
    for v, label in VARIANTEN.items():
        path = str(HERE/f'varianten/{v}.bpmn')
        t0 = time.perf_counter()
        with Pool(WORKERS, initializer=_init, initargs=(path,)) as pool:
            costs = dict(zip(unique, pool.map(cost, unique, chunksize=20)))
        print(f'{v}: ausgerichtet in {time.perf_counter()-t0:.0f} s', flush=True)
        real_d = np.array([costs[t] for t in real.values()])
        per_seed = pd.DataFrame([{'arm': arm, 'seed': s, 'D': np.mean([costs[t] for t in tr.values()]),
                                  'konform': np.mean([costs[t] == 0 for t in tr.values()])} for (arm, s), tr in arms.items()])
        bank = per_seed[per_seed.arm == 'Bank'].set_index('seed')
        for arm, g in per_seed.groupby('arm', sort=False):
            g = g.set_index('seed')
            dd, dk = g.D-bank.D, 100*(g.konform-bank.konform)
            arm_rows.append({'Variante': v, 'Arm': arm, 'D': g.D.mean(), 'konform': 100*g.konform.mean(),
                             'dD': dd.mean(), 'dD_se': dd.std(ddof=1)/np.sqrt(len(dd)), 'dk': dk.mean(), 'dk_se': dk.std(ddof=1)/np.sqrt(len(dk))})
        rct['D'] = rct.case.map(lambda c: costs[rct_traces[c]])
        best_gain, best_gain_se = 0., 0.
        for p in points:
            f = rct[rct.point == p.name].reset_index(drop=True)
            g = f.groupby('rule')
            m, var, n = g.D.mean(), g.D.var(ddof=1), g.size()
            ate, se = m[1]-m[0], np.sqrt(var[1]/n[1]+var[0]/n[0])
            k = 100*(f[f.rule == 1].D.eq(0).mean()-f[f.rule == 0].D.eq(0).mean())
            tg = sp.targeting(f, X[p.name], rng)
            c = np.array(bank_choices[p.name])
            per_case = len(c)/(len(sp.SEEDS)*200)
            worse = (1-c.mean()) if ate < 0 else c.mean()
            gain = per_case*worse*abs(ate)
            best_gain += gain
            best_gain_se = np.sqrt(best_gain_se**2+(per_case*worse*se)**2)
            rct_rows.append({'Variante': v, 'Punkt': p.name, 'ATE_D': ate, 'ATE_se': se, 'ATE_konform_pp': k,
                             'konformer': 'Regeloption' if ate < 0 else 'andere', 'Zielgruppe_gewinn': tg['gewinn_zielgruppe_gegen_beste_feste'],
                             'Zielgruppe_se': tg['se'], 'Bank_waehlt_Regel': c.mean(), 'Bank_Wahlen_je_Fall': per_case,
                             'Gewinn_feste_beste_D_je_Fall': gain})
        summary.append({'Variante': v, 'Regeln': label, 'echter Log konform %': 100*np.mean(real_d == 0), 'echter Log D': real_d.mean(),
                        'Bank konform %': 100*bank.konform.mean(), 'Bank D': bank.D.mean(),
                        'Regel konform %': 100*per_seed[per_seed.arm == 'feste Regel'].konform.mean(),
                        'cv2 konform %': 100*per_seed[per_seed.arm == 'cv2 (Revision 02)'].konform.mean(),
                        'Obergrenze feste beste Policy ΔD': -best_gain, 'ΔD se': best_gain_se})
    S, A, R = pd.DataFrame(summary).round(3), pd.DataFrame(arm_rows).round(3), pd.DataFrame(rct_rows).round(3)
    S.to_csv(HERE/'bewertung_uebersicht.csv', index=False);A.to_csv(HERE/'bewertung_arme.csv', index=False);R.to_csv(HERE/'bewertung_rct.csv', index=False)
    md = lambda f: '\n'.join(['| '+' | '.join(map(str, f.columns))+' |', '|'+'---|'*len(f.columns)] +
                             ['| '+' | '.join(map(str, r))+' |' for r in f.to_numpy()])
    A['Δ D'] = A.apply(lambda r: '' if r.Arm == 'Bank' else f'{r.dD:+.3f} ± {r.dD_se:.3f}', axis=1)
    A['Δ konform pp'] = A.apply(lambda r: '' if r.Arm == 'Bank' else f'{r.dk:+.1f} ± {r.dk_se:.1f}', axis=1)
    R['Effekt D'] = R.apply(lambda r: f'{r.ATE_D:+.3f} ± {r.ATE_se:.3f}', axis=1)
    R['Zielgruppe'] = R.apply(lambda r: f'{r.Zielgruppe_gewinn:+.3f} ± {r.Zielgruppe_se:.3f}', axis=1)
    lines = ['# Bank-Soll-Modell: Varianten im Vergleich', '', md(S), '', '## Arme je Variante (12 Seeds × 200, gepaart gegen Bank)', '',
             md(A[['Variante', 'Arm', 'D', 'konform', 'Δ D', 'Δ konform pp']]), '',
             '## Simulator-RCT je Punkt (Regeloption − andere; Zielgruppe = T-Learner gegen beste feste Option)', '',
             md(R[['Variante', 'Punkt', 'Effekt D', 'ATE_konform_pp', 'konformer', 'Zielgruppe', 'Bank_waehlt_Regel', 'Bank_Wahlen_je_Fall',
                   'Gewinn_feste_beste_D_je_Fall']])]
    (HERE/'bewertung.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))
    print(f'fertig {time.perf_counter()-started:.0f} s')


if __name__ == '__main__':main()
