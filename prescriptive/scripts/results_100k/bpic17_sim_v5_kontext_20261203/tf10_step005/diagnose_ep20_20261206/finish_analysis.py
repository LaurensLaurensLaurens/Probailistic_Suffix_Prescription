"""Kontrollierten Epochenvergleich, Kontext-Rangwechsel und Übersicht erzeugen."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

OUT=Path(__file__).resolve().parent
BASE=OUT.parent
ROOT=Path(__file__).resolve().parents[6]
sys.path.insert(0,str(ROOT))
os.environ['MPLCONFIGDIR']=str(OUT/'matplotlib')

import pandas as pd
from prescriptive.scripts.compare_v5_checkpoints import compare


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    paths=[BASE/'diagnose_ep12_20261205',BASE/'diagnose_ep15_20261205',OUT]
    compare(paths,OUT)
    switches,details,summaries={},{},{}
    for path in paths:
        summary=json.loads((path/'summary.json').read_text())
        epoch=summary['checkpoint']['epoch'];summaries[epoch]=summary
        for name,digest in summary['checkpoint']['sha256'].items():
            assert sha(path/'checkpoint'/name)==digest,(epoch,name)
        effects=pd.read_csv(path/'effektkontraste.csv')
        interactions=pd.read_csv(path/'kontext_interaktionen.csv')
        counts={}
        for metric in ('rest_tage','abweichungen'):
            rows=[]
            for row in interactions[interactions.metric.eq(metric)].to_dict('records'):
                part=effects
                for key in ('point','left','right','metric'):part=part[part[key].eq(row[key])]
                a=part[part.group.eq(row['group_a'])].iloc[0]
                b=part[part.group.eq(row['group_b'])].iloc[0]
                if row['rct_reversal'] and a.rct_clear and b.rct_clear:
                    rows.append({'epoch':epoch,'metric':metric,'point':row['point'],
                        'group_a':row['group_a'],'group_b':row['group_b'],
                        'left':row['left'],'right':row['right'],
                        'rct_effect_a':float(a.rct_right_minus_left),'rct_effect_b':float(b.rct_right_minus_left),
                        'model_effect_a':float(a.model_right_minus_left),'model_effect_b':float(b.model_right_minus_left),
                        'correct_both_contexts':bool(a.same_direction and b.same_direction),
                        'model_clear_both':bool(a.model_clear and b.model_clear)})
            details[f'{epoch}_{metric}']=rows
            counts[metric]={'clear_rct_rank_switches':len(rows),
                'correct_switches':sum(r['correct_both_contexts'] for r in rows),
                'correct_and_model_clear_both':sum(r['correct_both_contexts'] and r['model_clear_both'] for r in rows)}
        switches[str(epoch)]=counts
    rank={'definition':'Both RCT context effects have opposite signs and abs(effect)>1.96*SE. Correct model switch requires both signs to agree. Descriptive; overlapping pairs, no multiple-testing correction.',
        'counts':switches,'details':details}
    (OUT/'context_rank_switches_ep12_ep15_ep20.json').write_text(json.dumps(rank,ensure_ascii=False,indent=2))
    pd.DataFrame([row for rows in details.values() for row in rows]).to_csv(OUT/'context_rank_switches_ep12_ep15_ep20.csv',index=False)
    losses={}
    epoch=None
    for line in (BASE/'training.log').read_text().splitlines():
        match=re.search(r'Epoch \[(\d+)/',line)
        if match:epoch=int(match.group(1));losses[epoch]={}
        for label,key in [('Validation: Avg Standard Validation Loss:','standard_validation_loss'),
                          ('Validation: Avg Attenuated Validation Loss:','attenuated_validation_loss')]:
            if epoch is not None and line.startswith(label):losses[epoch][key]=float(line.rsplit(':',1)[1])
    headline=[]
    for epoch,summary in summaries.items():
        time,conformance=summary['effects']['rest_tage'],summary['effects']['abweichungen']
        validity=summary['validity'][2]
        headline.append({'epoch':epoch,**losses[epoch],
            'time_effect_mae_days':time['mae'],'time_correct_directions':time['same_direction'],
            'conformance_effect_mae':conformance['mae'],'conformance_correct_directions':conformance['same_direction'],
            'suffixes_with_unknown_transition_pct':validity['suffixes_with_bad_pct'],
            'missing_business_end_pct':validity['missing_business_end_pct'],
            'open_work_pct':validity['open_work_pct']})
    frame=pd.DataFrame(headline);frame.to_csv(OUT/'headline_metrics.csv',index=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(10,6.2),layout='constrained')
    for ax,(key,label) in zip(axes.flat,[('standard_validation_loss','Standard-Validierungsverlust\n(Trainingslog)'),
        ('suffixes_with_unknown_transition_pct','Suffixe mit unbekanntem Übergang (%)'),
        ('time_effect_mae_days','Fehler der Zeitwirkungen (Tage)'),
        ('conformance_effect_mae','Fehler der Conformance-Wirkungen')]):
        ax.plot(frame.epoch,frame[key],marker='o',color='#245b9b',linewidth=2)
        ax.set_title(label,fontsize=11);ax.set_xlabel('Epoche');ax.set_xticks(frame.epoch)
        ax.grid(alpha=.22)
    fig.suptitle('Validierungsverlust und freie Suffixdiagnose: weniger ist besser',fontsize=12)
    fig.savefig(OUT/'ep12_ep15_ep20.png',dpi=170)
    fig.savefig(OUT/'ep12_ep15_ep20.svg')
    plt.close(fig)
    section=['<h2>Übersicht und kontextabhängige Aktionswechsel</h2>',
        '<p>Die Punkte zeigen gemessene Checkpointstände. Der Validierungsverlust stammt aus dem Trainingsprotokoll auf den Validierungsdaten; die drei Diagnosekennzahlen beruhen auf identischen 520 Testpräfixen. Die bisherige historische Samplinglogik wird unverändert verwendet; dies ist keine Evaluation der neuen Policy mit festen Masken über den gesamten Suffix.</p>',
        '<img src="ep12_ep15_ep20.png" alt="Validierungsverlust, Übergangsfehler und Effektfehler für Epochen 12, 15 und 20" style="width:100%;max-width:1100px">',
        '<p>Rangwechsel: In zwei Kontexten sind jeweils die RCT-Aktionseffekte deskriptiv klar (Betrag &gt; 1,96 × SE) und haben entgegengesetzte Vorzeichen. Das Modell muss beide Aktionsrichtungen treffen. Überlappende Kontextpaare; keine Korrektur für Mehrfachvergleiche.</p>',
        '<table><tr><th>Ziel</th><th>RCT-Rangwechsel</th><th>Epoche 12 richtig</th><th>Epoche 15 richtig</th><th>Epoche 20 richtig</th></tr>']
    for metric,label in [('rest_tage','Durchlaufzeit'),('abweichungen','Conformance')]:
        values=[switches[str(e)][metric] for e in (12,15,20)]
        section.append('<tr><td>'+label+'</td><td>'+str(values[0]['clear_rct_rank_switches'])+'</td>'+''.join('<td>'+str(v['correct_switches'])+'</td>' for v in values)+'</tr>')
    section+=['</table>','<p><a href="context_rank_switches_ep12_ep15_ep20.csv">Rangwechsel je Kontextpaar</a> · <a href="context_rank_switches_ep12_ep15_ep20.json">Definition und Werte</a> · <a href="headline_metrics.csv">Übersichtskennzahlen</a></p>']
    probe_path=OUT/'mask_scope_probe.json'
    if probe_path.exists():
        probe=json.loads(probe_path.read_text())
        columns=['epoch','mode','suffixes_with_unknown_transition_pct','missing_business_end_pct','open_work_pct','mean_conformance_deviations']
        table=pd.DataFrame(probe['summary'])[columns].rename(columns={
            'epoch':'Epoche','mode':'Sampler','suffixes_with_unknown_transition_pct':'Unbekannte Übergänge: Suffixe (%)',
            'missing_business_end_pct':'Ohne fachliches Ende (%)','open_work_pct':'Offene Arbeit (%)',
            'mean_conformance_deviations':'Alignment-Abweichungen'})
        section+=['<h2>Kleine Zusatzprüfung mit festen Masken</h2>',
            '<p>26 identische Präfixe, zwei je Kontextgruppe, 20 Suffixe/Aktion. Feste Masken: K=10, J=2. Intervention weiterhin im Encoder. Die Varianten mit gekoppeltem Prozessrauschen vergleichen schrittweise neue mit festen Masken. Die ursprüngliche Diagnose ist als dritte Referenz enthalten. Andere Zufallszahlenzuordnung und wenige Präfixe: deskriptiver Befund, keine isolierte kausale Attribution, keine Kalibrierung oder Online-Policy-Evaluation.</p>',
            table.round(3).to_html(index=False),
            '<p>In dieser Zusatzprobe bleibt die Verschlechterung von Epoche 12 zu 20 auch mit festen Masken sichtbar. Das beweist keinen einzelnen Mechanismus als Ursache.</p>',
            '<p><a href="mask_scope_probe.json">Zusatzprüfung als JSON</a> · <a href="mask_scope_probe.py">Prüfcode</a></p>']
    page=OUT/'vergleich_ep12_ep15_ep20.html'
    page.write_text(page.read_text().replace('</main></html>','\n'.join(section)+'</main></html>'))
    status={'status':'complete','completed':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),
        'epoch':20,'comparison_epochs':[12,15],'prefixes':520,'context_groups':13,'draws_per_action':20,
        'sampled_suffixes':23200,'checkpoint_hashes_verified':True,'report':page.name,'training_unchanged':True}
    (OUT/'status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2))
    print('HEADLINE',json.dumps(headline,ensure_ascii=False))
    print('RANK_SWITCHES',json.dumps(switches,ensure_ascii=False))


if __name__=='__main__':main()
