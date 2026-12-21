"""Verbesserungspotenzial der Conformance mit festen Regeln (Nutzerwunsch 2026-12-09 nachts: „erstmal gucken, was wirklich das
Verbesserungspotenzial ist“). Aufbau F wie die feste Regel (+2,63 d, 52,6 % konform): je Seed 200 bewertete Fälle (700 Warmup,
1.300 Cooldown), Katalog d_oe_zustand_20261115 (zufällige Zuteilung), policies/rule_policy.py an jedem Besuch, gleiche Seeds 0–11.

Arme (Option je Wahlpunkt; fehlt ein Punkt, entscheidet dort die Bank):
  regel_ohne_ft        feste Regel, aber am Konzept nie Fast Track (Nutzerreferenz „Feste Regel ohne Fast Track“)
  senden_ohne_ft       nur die beiden Conformance-Hebel des Bank-Soll-Modells: immer erst senden (R1), nie Fast Track (C2); sonst Bank
  ohne_ft_leads_start  wie regel_ohne_ft, aber Leads bearbeiten (W_Handle leads|start; laut Simulator-RCT 7,2 pp konformer je Wahl)
Nicht dabei: nach Vervollständigung immer „resume“ (RCT-Effekt n.s., −1,5 pp; als feste Regel eine Endlosschleife der Vervollständigung).
Nachtrag 02:40 (Befund leads_abweichungen.md): Der Simulator bietet am Punkt nach Vervollständigung „A_Accepted“ auch an, wenn der Fall
schon angenommen ist; eine feste Regel nimmt dann ein zweites Mal an (echter Log: 0 von 31.509 Fällen), das Normmodell zählt das als
Abweichung. Arme mit „_g“: dieselbe Regel mit Sperre (GuardedRulePolicy: nie ein zweites A_Accepted, stattdessen die andere Option).
  regel_g                feste Regel mit Sperre
  regel_ohne_ft_g        Regel ohne Fast Track mit Sperre
  ohne_ft_leads_start_g  Regel ohne Fast Track, Leads bearbeiten, mit Sperre

Bewertung wie die Läufe von Revision 04: Abweichungen mit dem Bank-Soll-Modell (BPIC17_ToBe_bank.bpmn) über
konformanz_policy.abweichungen (pm4py dijkstra_no_heuristics), gepaart je Seed und Fallnummer gegen dieselbe Bank (Bankspalten aus
results/cv4_c90_12seeds_20261208/seed*/paired_cases.csv). Mit dabei zur Probe: die feste Regel (Aufbau F, regel_seed*).
Ausgaben: <arm>_seed<s>/ (case_costs.csv, choices.csv, events.pkl, result.json), regeln.md, regeln.csv, regeln_seeds.csv.
Aufruf (im Ordner Probabilistic_Suffix_Prescription): process-simulation-engine/.venv/bin/python -u <dieses Skript> --workers 4
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
F12 = ROOT/'prescriptive/scripts/results_100k/modellvergleich_20261116'
sys.path[:0] = [str(F12), str(ROOT), str(ROOT/'process-simulation-engine')]
import f_zwoelf_seeds as fz  # noqa: E402  (setzt Threads = 1, kein CUDA, PSP_CATALOG Aufbau F, add_paths)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SEND, CREATE = 'O_Sent (mail and online)', 'O_Create Offer'
ARMS = {
    'regel_ohne_ft': {'annehmen_bei_konzept': 'W_Complete application|start', 'annehmen_nach_vervollstaendigung': 'A_Accepted',
                      'angebot_nachlegen': SEND, 'handle_leads': 'W_Handle leads|withdraw'},
    'senden_ohne_ft': {'annehmen_bei_konzept': 'W_Complete application|start', 'angebot_nachlegen': SEND},
    'ohne_ft_leads_start': {'annehmen_bei_konzept': 'W_Complete application|start', 'annehmen_nach_vervollstaendigung': 'A_Accepted',
                            'angebot_nachlegen': SEND, 'handle_leads': 'W_Handle leads|start'},
}
RULE = {'annehmen_bei_konzept': 'A_Accepted', 'annehmen_nach_vervollstaendigung': 'A_Accepted', 'angebot_nachlegen': SEND,
        'handle_leads': 'W_Handle leads|withdraw'}                  # = rule_policy.RULES (feste Regel)
ARMS.update(regel_g=RULE, regel_ohne_ft_g=ARMS['regel_ohne_ft'], ohne_ft_leads_start_g=ARMS['ohne_ft_leads_start'])
GUARDED = {'regel_g', 'regel_ohne_ft_g', 'ohne_ft_leads_start_g'}
NAMES = {'feste Regel': 'feste Regel (Aufbau F, Probe)', 'regel_ohne_ft': 'Regel ohne Fast Track',
         'senden_ohne_ft': 'immer senden + nie Fast Track, sonst Bank', 'ohne_ft_leads_start': 'Regel ohne Fast Track, Leads bearbeiten',
         'regel_g': 'feste Regel, mit Sperre', 'regel_ohne_ft_g': 'Regel ohne Fast Track, mit Sperre',
         'ohne_ft_leads_start_g': 'Regel ohne Fast Track, Leads bearbeiten, mit Sperre'}


class GuardedRulePolicy:
    """RulePolicy, aber nie ein zweites A_Accepted: Ist der Fall schon angenommen, nimmt sie die andere Option (am Punkt nach
    Vervollständigung: Vervollständigung fortsetzen), bei mehr als einer anderen Option entscheidet die Bank."""
    def __init__(self, rules):
        from prescriptive.policies.rule_policy import RulePolicy
        self.inner, self.blocked = RulePolicy(rules=rules), 0

    def choose(self, point, case, options, time, engine):
        choice = self.inner.choose(point, case, options, time, engine)
        if choice == 'A_Accepted' and any(e.get('concept:name') == 'A_Accepted' for e in case.prefix):
            self.blocked += 1
            others = [o for o in options if o != 'A_Accepted']
            return others[0] if len(others) == 1 else None
        return choice
SEEDS = range(12)
MODEL = str(ROOT/'process_models/BPIC17_ToBe_bank.bpmn')
REV4 = ROOT/'prescriptive/policies/uncertainty_policy/results/cv4_c90_12seeds_20261208'


def job(task):
    arm, seed = task
    from prescriptive.policies.rule_policy import RulePolicy
    folder = HERE/f'{arm}_seed{seed}'
    folder.mkdir(exist_ok=False)
    started = time.time()
    policy = GuardedRulePolicy(ARMS[arm]) if arm in GUARDED else RulePolicy(rules=ARMS[arm])
    events, choices = fz.simulator().run(700+fz.SCORED+1300, policy=policy, window=(700, 700+fz.SCORED), seed=seed)
    events, bills = fz.score(events)
    bills.to_csv(folder/'case_costs.csv')
    choices.to_csv(folder/'choices.csv', index=False)
    events.to_pickle(folder/'events.pkl')
    result = {'arm': arm, 'seed': seed, 'rules': ARMS[arm], 'cases': len(bills), 'cycle_days': float(bills.cycle_days.mean()),
              'seconds': time.time()-started, 'completed': fz.now(), 'guarded': arm in GUARDED,
              'blocked_second_acceptance': getattr(policy, 'blocked', None)}
    fz.write(folder/'result.json', result)
    print('COMPLETE', json.dumps(result, ensure_ascii=False), flush=True)
    return result


def number(case):
    return int(str(case).rsplit('_', 1)[-1])


def _cost(trace):
    from prescriptive.policies.konformanz_policy import abweichungen
    return abweichungen(trace, MODEL)


def traces(path):
    from prescriptive.policies.konformanz_policy import projektion_events
    events = pd.read_pickle(path)
    return {number(c): projektion_events(p.to_dict('records')) for c, p in events.groupby('case:concept:name', sort=False)
            if 700 <= number(c) < 900}


def evaluate(workers):
    from f_zwoelf_auswerten import folder as f12_folder
    arm_dirs = {'feste Regel': lambda s: f12_folder('regel', s), **{a: (lambda s, a=a: HERE/f'{a}_seed{s}') for a in ARMS}}
    bank = {}
    for s in SEEDS:
        pc = pd.read_csv(REV4/f'seed{s}/paired_cases.csv')
        bank[s] = {number(r.case_number): (r.cycle_days_bank, r.conformance_deviations_bank) for r in pc.itertuples()}
    rows, all_traces = [], {}
    for arm, where in arm_dirs.items():
        for s in SEEDS:
            d = where(s)
            cases = pd.read_csv(d/'case_costs.csv', index_col=0)
            t = traces(d/'events.pkl')
            if len(t) != 200 or len(cases) != 200:raise ValueError(f'{arm} Seed {s}: {len(t)} Spuren, {len(cases)} Fälle')
            choices = pd.read_csv(d/'choices.csv')
            for c, cyc in cases.cycle_days.items():
                n = number(c)
                rows.append({'arm': arm, 'seed': s, 'n': n, 'zeit': cyc, 'zeit_bank': bank[s][n][0], 'D_bank': bank[s][n][1]})
                all_traces[arm, s, n] = t[n]
    unique = sorted(set(all_traces.values()))
    print(f'{len(unique)} verschiedene Spuren ausrichten …', flush=True)
    with multiprocessing.get_context('spawn').Pool(workers) as pool:
        cost = dict(zip(unique, pool.map(_cost, unique, chunksize=8)))
    f = pd.DataFrame(rows)
    f['D'] = [cost[all_traces[a, s, n]] for a, s, n in zip(f.arm, f.seed, f.n)]
    f['gain'] = f.zeit_bank-f.zeit
    f['dK'] = 100*((f.D == 0).astype(float)-(f.D_bank == 0).astype(float))
    f['dD'] = f.D-f.D_bank
    f.to_csv(HERE/'regeln_faelle.csv', index=False)
    per_seed = f.groupby(['arm', 'seed']).agg(gain=('gain', 'mean'), dK=('dK', 'mean'), dD=('dD', 'mean'),
                                              konform=('D', lambda x: 100*(x == 0).mean()), konform_bank=('D_bank', lambda x: 100*(x == 0).mean()),
                                              zeit=('zeit', 'mean'), zeit_bank=('zeit_bank', 'mean')).reset_index()
    per_seed.to_csv(HERE/'regeln_seeds.csv', index=False)
    se = lambda x: float(np.std(x, ddof=1)/np.sqrt(len(x)))
    table = []
    for arm in arm_dirs:
        g = per_seed[per_seed.arm == arm]
        table.append({'arm': arm, 'name': NAMES[arm], 'seeds': len(g), 'gain': g.gain.mean(), 'gain_se': se(g.gain),
                      'conformant': g.konform.mean(), 'd_conf': g.dK.mean(), 'd_conf_se': se(g.dK), 'd_dev': g.dD.mean(), 'd_dev_se': se(g.dD),
                      'zeit': g.zeit.mean(), 'bank_conformant': g.konform_bank.mean(), 'zeit_bank': g.zeit_bank.mean()})
    table = pd.DataFrame(table)
    table.to_csv(HERE/'regeln.csv', index=False)
    lines = ['# Verbesserungspotenzial der Conformance mit festen Regeln (Aufbau F, 12 Seeds × 200 Fälle, gepaart gegen die Bank)', '',
             f"Bank: {table.zeit_bank.iloc[0]:.2f} d, {table.bank_conformant.iloc[0]:.1f} % konform (Bank-Soll-Modell).", '',
             '| Arm | Regeln | Zeitvorteil (d) | konform | Δ konform (pp) | Δ Abweichungen je Fall |', '|---|---|---|---|---|---|']
    for r in table.itertuples():
        rules = 'Regel' if r.arm == 'feste Regel' else ', '.join(f'{p}: {o}' for p, o in ARMS[r.arm].items())
        lines.append(f'| {r.name} | {rules} | {r.gain:+.2f} ± {r.gain_se:.2f} | {r.conformant:.1f} % | {r.d_conf:+.1f} ± {r.d_conf_se:.1f} | '
                     f'{r.d_dev:+.3f} ± {r.d_dev_se:.3f} |')
    lines += ['', '± = SE zwischen Seeds. Zeitvorteil + = schneller als die Bank. Die feste Regel ist die Probe (Referenz +2,63 d, 52,6 %).']
    (HERE/'regeln.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--only-evaluate', action='store_true')
    args = p.parse_args()
    if not args.only_evaluate:
        check = fz.bank_check(0)
        print('BANK CHECK', json.dumps(check), flush=True)
        fz.write(HERE/'manifest.json', {'prepared_at': fz.now(), 'arms': ARMS, 'seeds': list(SEEDS), 'bank_check': check,
                                       'catalog': str(fz.SOURCE/'catalog.yaml'), 'process_model': MODEL,
                                       'source_sha256': {str(x): fz.sha(x) for x in (Path(__file__), ROOT/'prescriptive/policies/rule_policy.py',
                                                                                     ROOT/'prescriptive/policies/konformanz_policy.py', F12/'f_zwoelf_seeds.py')}})
        if not check['reproduced']:raise RuntimeError('Bankreferenz vom 15.11. nicht reproduziert: kein gepaarter Vergleich')
        tasks = [(a, s) for a in ARMS for s in SEEDS if not (HERE/f'{a}_seed{s}'/'result.json').exists()]
        with ProcessPoolExecutor(max_workers=args.workers, mp_context=multiprocessing.get_context('spawn')) as pool:
            for future in as_completed([pool.submit(job, t) for t in tasks]):
                future.result()
    evaluate(args.workers)
    print('ALLES FERTIG', fz.now(), flush=True)


if __name__ == '__main__':main()
