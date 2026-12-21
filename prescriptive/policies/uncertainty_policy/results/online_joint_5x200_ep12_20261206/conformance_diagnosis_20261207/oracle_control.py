"""Diagnostischer Kontrollarm: vermeidet bekannte künstliche Abweichungsrisiken.

Verwendet die Effektregeln des Simulators als Zusatzwissen. Kein lernender
Prädiktor, keine veröffentlichungsfähige Modell-Policy und keine Zeitoptimierung.
Prüft, ob die Eingriffspunkte grundsätzlich Conformance-Verbesserung erlauben.
"""
import argparse
from collections import Counter
import json
import time

from replay_simulator import ROOT,BASE,OUT,write


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,required=True)
    args=parser.parse_args()
    folder=OUT/f'oracle_{args.seed}'
    folder.mkdir(exist_ok=True)
    if (folder/'summary.json').exists():raise FileExistsError('Kontrollarm ist bereits abgeschlossen')
    from prescriptive.helpers.datasets import add_paths,load_dataset
    add_paths()
    import pandas as pd
    from preprocessing import preprocess
    from simulation.dataset_simulator import Simulator
    from prescriptive.policies.uncertainty_policy.evaluation import case_metrics,compare
    from interventions import option_token
    import kuenstliche_effekte as ke
    effects=ke.laden(BASE/'effekte_v5.yaml')

    class ComponentOracle:
        requires_bank_baseline=True
        def __init__(self):self.decisions=[]
        def choose(self,point,case,options,timestamp,engine):
            visit=getattr(case,'effekt_besuche',{}).get(point.name,0)+1
            if visit!=1:return None
            elapsed=(timestamp-case.prefix[0]['time:timestamp'].timestamp())/86400
            values={}
            for option in options:
                rules=[rule for rule in ke.regeln_fuer(effects,point.name,option_token(option))
                    if ke.trifft_zu(rule,case.attributes,elapsed,visit)]
                values[option]=(sum(float(rule['abweichung'].get('anteil',1.)) for rule in rules if rule.get('abweichung')),
                    sum(float(rule.get('tage',0.)) for rule in rules))
            bank=engine.bank_decision_context['drawn_bank_option']
            best=min(options,key=lambda option:(values[option][0],values[option][1],option))
            chosen=best if values[best][0]<values[bank][0]-1e-12 else None
            self.decisions.append({'case':case.case_id,'point':point.name,'time':timestamp,'visit':visit,
                'bank_action':bank,'choice':chosen,'bank_exposure':values[bank][0],
                'chosen_exposure':values[chosen][0] if chosen is not None else values[bank][0]})
            return chosen

    started=time.monotonic()
    raw,_,_=load_dataset('bpic17')
    simulator=Simulator('bpic17',preprocess('bpic17',raw,verbose=False))
    ke.aktivieren(effects)
    policy=ComponentOracle()
    events,_=simulator.run(2200,policy=policy,window=(700,900),seed=args.seed)
    numbers=events['case:concept:name'].str.rsplit('_',n=1).str[-1].astype(int)
    events=events[numbers.ge(700)&numbers.lt(900)].copy()
    truncated=set(ke.LETZTE_ENGINE.truncated_cases)
    cases=case_metrics(events,truncated,ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn')
    bank=pd.read_csv(BASE/f'seed_{args.seed}/bank/cases.csv')
    events.to_pickle(folder/'events.pkl');cases.to_csv(folder/'cases.csv',index=False)
    # Gespeicherte CSV enthält Strings, neue Fallmetriken Timestamp-Objekte.
    for frame in (bank,cases):
        for column in ('start','end'):frame[column]=pd.to_datetime(frame[column],utc=True)
    result,paired=compare(bank,cases)
    result.update(seed=args.seed,seconds=time.monotonic()-started,
        overrides=sum(row['choice'] is not None for row in policy.decisions),
        note='Diagnostic component oracle with simulator-rule knowledge; current-action risk exposure only, first visits, no learned model and no time objective.')
    write(folder/'summary.json',result)
    write(folder/'decisions.json',policy.decisions)
    write(folder/'effects.json',[row for row in ke.LETZTE_ENGINE.effect_log if 700<=int(row['case'].rsplit('_',1)[-1])<900])
    paired.to_csv(folder/'paired_cases.csv',index=False)
    print(json.dumps(result),flush=True)


if __name__=='__main__':main()
