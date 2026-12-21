"""Vollständig gespeicherten Online-Lauf mit Erstbesuchsabweichung diagnostisch sichern.

Keine Simulation und keine neuen Modellziehungen. Originalfehler bleibt archiviert.
Der Bericht kennzeichnet den Lauf ausdrücklich als Protokollabweichung.
"""
import json
from pathlib import Path
import re

from prescriptive.scripts.run_v5_slearner_online import now, report, write


def main():
    import numpy as np
    import pandas as pd
    from prescriptive.estimators.grouped_dropout import grouped_statistics
    root=Path(__file__).resolve().parents[2]
    out=root/'prescriptive/scripts/results_100k/laurens_1_parallel_20261205/online_200'
    folder=out/'slearner'
    assert not (folder/'result.json').exists(),'Bereits nachausgewertet'
    status=json.loads((out/'status.json').read_text())
    assert status['status']=='failed'
    write(out/'original_failure.json',status)
    cases=pd.read_csv(folder/'cases.csv')
    audit=pd.read_pickle(folder/'decisions.pkl')
    events=pd.read_pickle(folder/'events.pkl')
    assert len(cases)==200 and cases.case.is_unique and set(events['case:concept:name'])==set(cases.case)
    assert len(audit)>=810
    counts=audit[audit.point=='channel+angebot_nachlegen'].groupby('case').size()
    repeated={str(k):int(v) for k,v in counts[counts>1].items()}
    assert repeated=={'Application_768':2,'Application_774':2},repeated
    with np.load(folder/'outcome_samples.npz') as raw:
        assert len(raw.files)==len(audit)
        for row in audit.itertuples():
            samples=raw[row.sample_array_key]
            assert samples.shape==(len(row.options),300) and np.isfinite(samples).all()
            np.testing.assert_array_equal(samples.mean(axis=1),row.predicted_total_days)
            order=np.argsort(samples.mean(axis=1))[:2]
            stats=grouped_statistics(samples[order[1]]-samples[order[0]],10)
            assert np.isclose(stats['mc_se_mean'],row.paired_mc_se_days)
    text=(out/'slearner.log').read_text()
    elapsed=float(re.findall(r'SIM slearner:.*?([0-9.]+)s',text)[-1])
    issue='Versandpunkt bei zwei Fällen zweimal statt ausschließlich beim Erstbesuch modellgesteuert (Application_768, Application_774)'
    result={'arm':'slearner','completed':status['updated'],'cases':len(cases),'seed':0,
        'mean_cycle_days':float(cases.cycle_days.mean()),'median_cycle_days':float(cases.cycle_days.median()),
        'p90_cycle_days':float(cases.cycle_days.quantile(.9)),'mean_events':float(cases.events.mean()),
        'mean_conformance_deviations':float(cases.conformance_deviations.mean()),
        'conformant_pct':float(100*cases.conformant.mean()),'business_end_pct':float(100*cases.business_end.mean()),
        'scored_truncated_cases':int(cases.truncated.sum()),'all_truncated_cases':None,
        'policy_decisions':len(audit),'sampling_fallbacks':None,'workers':15,'elapsed_seconds':elapsed,
        'elapsed_seconds_note':'Gerundete letzte Simulator-Laufzeit aus dem Log; Nachauswertung nicht enthalten',
        'recovered':now(),'recovery_source':'Vollständige gespeicherte Fälle, Events, Entscheidungen und Rohziehungen',
        'unsaved_fields_note':'Globale Trunkierungen außerhalb der 200 Fälle und Fallbackzähler nach Prozessende nicht rekonstruierbar',
        'protocol_issues':[issue],'repeated_control_cases':repeated}
    write(folder/'result.json',result)
    report(out)
    page=out/'auswertung.html'
    page.write_text(page.read_text().replace('</h1>','</h1><p style="background:#fff1d9;padding:16px"><b>Diagnostischer Durchlauf mit Protokollabweichung bei zwei Fällen. Der Vergleich mit strikter Erstbesuchsregel wird separat wiederholt.</b></p>',1))
    write(out/'status.json',{'status':'completed_with_protocol_deviation','updated':now(),
        'completed_arms':['bank','slearner'],'protocol_valid':False,'protocol_issues':[issue],
        'original_failure':'original_failure.json','summary':'summary.json'})
    write(out/'recovery_verification.json',{'verified':now(),'cases':len(cases),'decisions':len(audit),
        'raw_samples_and_grouped_uncertainty_verified':True,'repeated_control_cases':repeated,
        'new_simulation':False,'new_model_draws':False})
    print('RECOVERED DIAGNOSTIC',out/'auswertung.html')


if __name__=='__main__':main()
