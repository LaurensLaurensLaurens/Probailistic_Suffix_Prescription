"""Prüfung V3 gegen V0 (2026-12-08): Jede Spur, deren Abweichungen steigen, muss ein Muster der neuen Regeln enthalten –
R1: unversendete Variante (O_Created direkt gefolgt von O_Create Offer); C2: Fast Track (A_Accepted ohne vorheriges W_Complete application)
mit späterer Nachforderung (A_Incomplete). Echter Log + Bank-Arm. Ausgabe pruefen.md"""
import importlib.util, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('bewerten', HERE/'bewerten.py'); bw = importlib.util.module_from_spec(spec); sys.modules['bewerten'] = bw; spec.loader.exec_module(bw)
sp = bw.sp

def r1(t):return any(a == 'O_Created' and b == 'O_Create Offer' for a, b in zip(t, t[1:]))
def c2(t):
    if 'A_Accepted' not in t:return False
    i = t.index('A_Accepted')
    return 'W_Complete application' not in t[:i] and 'A_Incomplete' in t[i:]

def main():
    os.environ['PSP_CATALOG'] = str(sp.CATALOG)
    sys.path[:0] = [str(bw.ROOT), str(bw.ROOT/'process-simulation-engine')]
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    real = bw.real_traces()
    arms = sp.arm_events()
    bank = [t for (a, s), v in arms.items() if a == 'Bank' for t in v.values()]
    unique = sorted(set(real.values()) | set(bank))
    costs = {}
    for v in ('V0', 'V1', 'V2', 'V3'):
        with Pool(16, initializer=bw._init, initargs=(str(HERE/f'varianten/{v}.bpmn'),)) as pool:
            costs[v] = dict(zip(unique, pool.map(bw.cost, unique, chunksize=20)))
    lines = ['# Prüfung der Modellvarianten gegen V0', '']
    for name, traces in (('echter Log', list(real.values())), ('Bank-Arm', bank)):
        lines += [f'## {name} ({len(traces)} Fälle)', '']
        for v, muster in (('V1', [r1]), ('V2', [c2]), ('V3', [r1, c2])):
            up = [t for t in traces if costs[v][t] > costs['V0'][t]]
            down = [t for t in traces if costs[v][t] < costs['V0'][t]]
            unexpl = [t for t in up if not any(m(t) for m in muster)]
            match_no_up = [t for t in traces if any(m(t) for m in muster) and costs[v][t] == costs['V0'][t]]
            lines.append(f'- {v}: Abweichungen gestiegen in {len(up)} Fällen ({100*len(up)/len(traces):.1f} %), gesunken in {len(down)}; '
                         f'ohne Regelmuster {len(unexpl)}; Muster ohne Anstieg {len(match_no_up)}; '
                         f'konform → unkonform {sum(costs["V0"][t] == 0 and costs[v][t] > 0 for t in traces)}')
            for t in unexpl[:3]:lines.append(f'  - unerklärt: {" → ".join(t)} (V0 {costs["V0"][t]}, {v} {costs[v][t]})')
        r1n = sum(r1(t) for t in traces); c2n = sum(c2(t) for t in traces)
        fast = sum(('A_Accepted' in t and 'W_Complete application' not in t[:t.index('A_Accepted')]) for t in traces)
        lines += ['', f'Muster: unversendete Variante {100*r1n/len(traces):.1f} % der Fälle, Fast Track {100*fast/len(traces):.1f} %, '
                  f'davon mit späterer Nachforderung {100*c2n/max(fast, 1):.0f} %', '']
    (HERE/'pruefen.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines))

if __name__ == '__main__':main()
