"""Conformance-Ursachen aus exakten Simulator-Replays und gespeicherten Ziehungen."""
from collections import Counter,defaultdict
from functools import lru_cache
import html
import json
import os
from pathlib import Path
import sys

ROOT=Path('/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription')
OUT=Path(__file__).resolve().parent
BASE=OUT.parent
os.environ.update(CUDA_VISIBLE_DEVICES='',MPLCONFIGDIR=str(OUT/'matplotlib'),
    OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
sys.path.insert(0,str(ROOT))


def load(path):return json.loads(Path(path).read_text())
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str,allow_nan=False))


class PrefixLanguage:
    """Exakte Petri-Netz-Ausführung mit Abschluss unter stillen Übergängen."""
    def __init__(self):
        from prescriptive.helpers.datasets import add_paths
        add_paths()
        from prescriptive.policies.konformanz_policy import _netz
        from pm4py.objects.petri_net import semantics
        self.net,self.im,self.fm=_netz(str(ROOT/'process_models/BPIC17_ToBe_angepasst.bpmn'))
        self.semantics=semantics
        self.by_label=defaultdict(list)
        for transition in self.net.transitions:self.by_label[transition.label].append(transition)
        self.states=self.closure(frozenset([self.im]))

    @lru_cache(maxsize=30000)
    def closure(self, markings):
        found=set(markings)
        todo=list(markings)
        while todo:
            marking=todo.pop()
            for transition in self.by_label[None]:
                if self.semantics.is_enabled(transition,self.net,marking):
                    following=self.semantics.execute(transition,self.net,marking)
                    if following not in found:
                        found.add(following);todo.append(following)
                        if len(found)>10000:raise RuntimeError('Stiller Abschluss zu groß')
        return frozenset(found)

    @lru_cache(maxsize=60000)
    def after(self, trace):
        if not trace:return self.states
        previous=self.after(trace[:-1])
        if not previous:return frozenset()
        following=set()
        for marking in previous:
            for transition in self.by_label[trace[-1]]:
                if self.semantics.is_enabled(transition,self.net,marking):
                    following.add(self.semantics.execute(transition,self.net,marking))
        return self.closure(frozenset(following))

    def possible(self,trace):return bool(self.after(tuple(trace)))
    def accepts(self,trace):return self.fm in self.after(tuple(trace))


def main():
    import numpy as np
    import pandas as pd
    from prescriptive.helpers.datasets import add_paths
    add_paths()
    from prescriptive.policies.konformanz_policy import projektion_events
    from interventions import option_token
    language=PrefixLanguage()
    manifest=load(BASE/'manifest.json')
    decisions=[];cases=[];changes=[];checks=[];effect_totals=[]
    for seed in manifest['seeds']:
        folder=BASE/f'seed_{seed}'
        contexts=load(OUT/f'policy_{seed}/decisions.json')
        effects=load(OUT/f'policy_{seed}/effects.json')
        audit=load(folder/'online/audit/decisions.json')
        context_by_key={(r['case'],r['point'],r['visit']):r for r in contexts}
        prescribed={r['case'] for r in contexts if r['choice'] is not None}
        overridden={r['case'] for r in contexts if r['effective_override']}
        selected_times=[r['time'] for r in contexts if r['effective_override']]
        first_override=min(selected_times)
        paired=pd.read_csv(folder/'paired_cases.csv')
        for row in paired.to_dict('records'):
            row.update(seed=seed,prescribed=row['case_number'] in prescribed,
                overridden=row['case_number'] in overridden)
            cases.append(row)
        event_frames={}
        for arm in ('bank','online'):
            events=pd.read_pickle(folder/arm/'events.pkl')
            events['case:concept:name']=events['case:concept:name'].str.rsplit('/',n=1).str[-1]
            event_frames[arm]=events
            data={case:part.to_dict('records') for case,part in events.groupby('case:concept:name',sort=False)}
            if arm=='bank':bank=data
            else:online=data
            expected=pd.read_csv(folder/arm/'cases.csv').set_index('case').conformant
            mismatches=[]
            for case,part in data.items():
                accepted=language.accepts(projektion_events(part))
                original_case=next(c for c in expected.index if c.rsplit('/',1)[-1]==case)
                if accepted!=bool(expected[original_case]):mismatches.append(case)
            assert not mismatches, (seed,arm,mismatches)
            checks.append({'seed':seed,'arm':arm,'language_matches_original_alignment_labels':len(data)})
        def prefix_table(frame):
            return frame[frame['time:timestamp'].map(lambda x:x.timestamp())<first_override-1e-6]
        before_bank=prefix_table(event_frames['bank'])
        before_policy=prefix_table(event_frames['online'])
        check_cols=['case:concept:name','concept:name','lifecycle:transition','org:resource','time:timestamp']
        pd.testing.assert_frame_equal(before_bank[check_cols].reset_index(drop=True),
            before_policy[check_cols].reset_index(drop=True),check_exact=True)
        for case,left in bank.items():
            right=online[case]
            projection_changed=projektion_events(left)!=projektion_events(right)
            first=None
            for a,b in zip(left,right):
                difference=[key for key in ('concept:name','lifecycle:transition','org:resource','time:timestamp')
                    if str(a.get(key))!=str(b.get(key))]
                if difference:
                    first={'first_difference_fields':difference,
                        'first_difference_time':min(a['time:timestamp'],b['time:timestamp']).timestamp()}
                    break
            if first is None and len(left)!=len(right):first={'first_difference_fields':['length']}
            changes.append({'seed':seed,'case':case,'prescribed':case in prescribed,'overridden':case in overridden,
                'projection_changed':projection_changed,'any_change':first is not None,**(first or {})})
        for row in audit:
            if 'summaries' not in row:continue
            case=row['case'].rsplit('/',1)[-1]
            context=context_by_key[(case,row['point'],row['visit'])]
            possible=language.possible(context['projected_prefix'])
            stats=row['summaries'];base=stats['__bank__']
            selected=row.get('selected')
            value={'seed':seed,'case':case,'point':row['point'],'visit':row['visit'],
                'prefix_possible':possible,'selected':selected,'bank_choice':context['bank_choice'],
                'effective_override':context['effective_override'],
                'elapsed_days':context['elapsed_days'],'effect_visit':context['effect_visit'],
                'previous_applied_injected_deviations':context['previous_applied_injected_deviations'],
                'p_bank':base['p_conform'],'all_zero_conformance':all(r['p_conform']==0 for r in stats.values()),
                'best_p_conform_gain':max(r['p_conform']-base['p_conform'] for k,r in stats.items() if k!='__bank__'),
                'rejected':row.get('rejected',{}),'reason':row['reason']}
            if not possible:assert all(s['p_conform']==0 for s in stats.values())
            if selected is not None:
                assert possible
                rules=context['option_rules']
                bank_exposure=sum(context['bank_weights'][k]*v['injected_deviation_exposure'] for k,v in rules.items())
                selected_exposure=rules[selected]['injected_deviation_exposure']
                executed_exposure=rules[context['bank_choice']]['injected_deviation_exposure']
                actual_effects=[r for r in effects if r['case']==case and r['point']==row['point']
                    and abs(r['kontext_time']-row['time'])<1e-5 and r['option']==option_token(selected)]
                value.update(predicted_gain_C=row['gain_conformance'],predicted_gain_days=row['gain_days'],
                    lower_mc_gain_C=row['lower_mc_gain_conformance'],lower_mc_gain_days=row['lower_mc_gain_days'],
                    selected_rules=rules[selected]['rules'],
                    selected_exposure=selected_exposure,bank_exposure=bank_exposure,
                    exposure_reduction=bank_exposure-selected_exposure,
                    drawn_bank_exposure_reduction=executed_exposure-selected_exposure,
                    selected_specified_delay_days=rules[selected]['specified_delay_days'],
                    bank_specified_delay_days=sum(context['bank_weights'][k]*v['specified_delay_days'] for k,v in rules.items()),
                    linked_effects=actual_effects)
            decisions.append(value)
        effect_totals.append({'seed':seed,'scored_effects':len(effects),
            'applied_effect_records':sum(r['abweichung_angewandt']>0 for r in effects),
            'before_first_override_events_identical':True})
    f=pd.DataFrame(cases);d=pd.DataFrame(decisions);changed=pd.DataFrame(changes)
    selected=[r for r in decisions if r['selected'] is not None]
    groups=[]
    for flag in ('prescribed','overridden'):
        for value,part in f.groupby(flag):
            cb,cp=part.conformant_bank.astype(bool),part.conformant_policy.astype(bool)
            groups.append({'group':flag,'value':bool(value),'cases':len(part),
                'bank_conformant':int(cb.sum()),'policy_conformant':int(cp.sum()),
                'gained':int((~cb&cp).sum()),'lost':int((cb&~cp).sum()),
                'mean_gain_days':float(part.gain_days.mean())})
    by_point=[]
    for point,part in d.groupby('point'):
        sub=[r for r in selected if r['point']==point]
        by_point.append({'point':point,'evaluated':len(part),'prefix_impossible':int((~part.prefix_possible).sum()),
            'all_zero':int(part.all_zero_conformance.sum()),'selected':len(sub),
            'overrides':sum(r['effective_override'] for r in sub),
            'safer_injected_exposure':sum(r['exposure_reduction']>1e-12 for r in sub),
            'riskier_injected_exposure':sum(r['exposure_reduction']<-1e-12 for r in sub),
            'unchanged_injected_exposure':sum(abs(r['exposure_reduction'])<=1e-12 for r in sub),
            'mean_model_C_gain_pp':100*np.mean([r['predicted_gain_C'] for r in sub]) if sub else None,
            'mean_exposure_reduction_pp':100*np.mean([r['exposure_reduction'] for r in sub]) if sub else None})
    uninvolved=changed[~changed.overridden]
    reasons=Counter(reason for row in decisions for values in row['rejected'].values() for reason in values)
    summary={'cases':len(f),'evaluated_decisions':len(d),'prescriptions':len(selected),
        'effective_overrides':sum(r['effective_override'] for r in selected),
        'prescribed_cases':int(f.prescribed.sum()),'overridden_cases':int(f.overridden.sum()),
        'prefix_impossible_decisions':int((~d.prefix_possible).sum()),
        'all_zero_conformance_decisions':int(d.all_zero_conformance.sum()),
        'impossible_prefix_selected':sum(not r['prefix_possible'] for r in selected),
        'no_override_cases_with_any_change':int(uninvolved.any_change.sum()),
        'no_override_cases_with_projection_change':int(uninvolved.projection_changed.sum()),
        'no_override_first_difference_counts':dict(Counter(','.join(r.get('first_difference_fields',[]))
            for r in uninvolved.to_dict('records') if r['any_change'])),
        'by_point':by_point,'case_partitions':groups,'rejection_counts':dict(reasons),
        'checks':checks,'effect_replays':effect_totals,
        'limits':'Case partitions are post-treatment descriptive groups, not isolated causal effects. Injected-risk exposure is not full-trace conformance probability. Language feasibility is necessary; an impossible prefix cannot be repaired by any suffix.'}
    f.to_csv(OUT/'case_partitions.csv',index=False)
    d.to_csv(OUT/'decision_diagnostics.csv',index=False)
    changed.to_csv(OUT/'trace_changes.csv',index=False)
    write(OUT/'selected_decisions.json',selected)
    write(OUT/'summary.json',summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
