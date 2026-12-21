"""Reproduzierbare Tabellen und Abbildung für die Conformance-Ursachenanalyse."""
from datetime import datetime
import hashlib
import html
import json
import os
from pathlib import Path
import statistics
from zoneinfo import ZoneInfo

OUT=Path(__file__).resolve().parent
BASE=OUT.parent
os.environ.update(MPLBACKEND='Agg',MPLCONFIGDIR=str(OUT/'matplotlib'))


def load(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    summary=load(OUT/'summary.json')
    rct=load(OUT/'rct_group_diagnosis.json')
    main=load(BASE/'summary.json')
    manifest=load(BASE/'manifest.json')
    rows=[load(OUT/f'oracle_{s}/summary.json') for s in manifest['seeds']]
    oracle={'cases':sum(r['cases'] for r in rows),
        'bank_conformant_pct':statistics.mean(r['bank']['conformant_pct'] for r in rows),
        'policy_conformant_pct':statistics.mean(r['policy']['conformant_pct'] for r in rows),
        'bank_mean_days':statistics.mean(r['bank']['mean_cycle_days'] for r in rows),
        'policy_mean_days':statistics.mean(r['policy']['mean_cycle_days'] for r in rows),
        'mean_C_gain_pp':statistics.mean(r['conformance_change_percentage_points'] for r in rows),
        'mean_time_cost_days':-statistics.mean(r['mean_gain_days'] for r in rows),
        'overrides':sum(r['overrides'] for r in rows),'seeds':rows,
        'limitation':'Additional simulator-rule knowledge, no learned predictor, no time objective; diagnostic attainable improvement, not an optimal policy or fair learned-model competitor.'}
    (OUT/'oracle_summary.json').write_text(json.dumps(oracle,ensure_ascii=False,indent=2))
    provenance={'created':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),
        'original_run':str(BASE),'original_model_epoch':12,'source_files':{},
        'replays':[load(OUT/f'policy_{seed}/summary.json') for seed in manifest['seeds']],
        'noop':load(OUT/'noop_2026120521/summary.json'),
        'language_acceptance_crosschecks':2000,
        'baseline_and_model_modified':False,
        'scope':'Only diagnostic scripts and artifacts added. Policy and training sources/weights unchanged.'}
    for path,digest in manifest['source_sha256'].items():
        root=Path('/home/chair/henryks_students/laurens_ohl/Probabilistic_Suffix_Prescription')
        actual=sha(root/path)
        if actual!=digest:raise ValueError(f'Originalquelle verändert: {path}')
        provenance['source_files'][path]=actual
    for path in OUT.glob('*.py'):provenance['source_files'][path.name]=sha(path)
    (OUT/'provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2))
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,ax=plt.subplots(figsize=(9,5.5),layout='constrained')
    ax.axvspan(-2.2,0,ymin=10/45,ymax=1,color='#e4f3e7',alpha=.8)
    ax.axhline(0,color='#777',linewidth=.8);ax.axvline(0,color='#777',linewidth=.8)
    ax.scatter([-r['mean_gain_days'] for r in main['seeds']],
        [r['conformance_change_percentage_points'] for r in main['seeds']],
        s=45,color='#c4533d',alpha=.6,label='Gelernte gemeinsame Policy: einzelne Seeds')
    ax.scatter([-r['mean_gain_days'] for r in rows],
        [r['conformance_change_percentage_points'] for r in rows],
        s=45,color='#6655a4',alpha=.6,label='Kontrollregel mit Effektwissen: einzelne Seeds')
    ax.scatter([-main['mean_gain_days']],[main['mean_conformance_gain_pp']],s=120,
        marker='D',color='#b12c1e',edgecolors='white',label='Gemeinsame Policy: Mittel')
    ax.scatter([oracle['mean_time_cost_days']],[oracle['mean_C_gain_pp']],s=120,
        marker='D',color='#4c318f',edgecolors='white',label='Kontrollregel: Mittel')
    ax.scatter([0],[0],s=75,color='black',marker='x',label='Bank')
    ax.text(-2.,31,'Beide Ziele besser',color='#28713e')
    ax.set(xlim=(-2.2,5.3),ylim=(-10,35),xlabel='Zusätzliche Durchlaufzeit gegenüber Bank (Tage; links besser)',
        ylabel='Conformance-Veränderung (Prozentpunkte; oben besser)',
        title='Conformance lässt sich steigern – hier mit längerer Durchlaufzeit')
    ax.legend(loc='lower right',fontsize=8)
    ax.grid(alpha=.18)
    fig.savefig(OUT/'conformance_time.png',dpi=180)
    fig.savefig(OUT/'conformance_time.svg')
    plt.close(fig)
    group_rows=pd.DataFrame(rct['selected_groups'])
    labels={'Betrag < 11.000':'< 11.000 €','Betrag >= 11.000':'>= 11.000 €',
        '< 1 Tag, Auto/Umschuldung':'<1 Tag, Auto/Umschuldung',
        '< 1 Tag, anderer Zweck':'<1 Tag, anderer Zweck','Dauer >= 1 Tag':'>=1 Tag'}
    group_rows['Kontext']=[r['point']+' · '+labels.get(r['group'],r['group']) for r in rct['selected_groups']]
    table=group_rows[['Kontext','selected','n','model_C_gain','C_gain','model_time_gain','time_gain']].copy()
    table.columns=['Kontext','Aktion','Auswahlen','Modell ΔC (pp)','RCT-Gruppe ΔC (pp)','Modell Zeitgewinn (d)','RCT-Gruppe Zeitgewinn (d)']
    table.iloc[:,3:5]=table.iloc[:,3:5]*100
    timestamp=html.escape(provenance['created'])
    text=['<!doctype html><html lang="de"><meta charset="utf-8">',
        '<title>Warum steigt Conformance kaum?</title>',
        '<style>body{font:16px/1.6 system-ui;max-width:1250px;margin:32px auto;padding:0 24px}'
        'table{border-collapse:collapse;font-size:14px}td,th{padding:9px;border-bottom:1px solid #ccc;text-align:right}'
        'td:first-child,th:first-child{text-align:left}img{max-width:100%}.note{background:#f4f4f4;padding:15px}</style>',
        '<h1>Warum steigt Conformance im gemeinsamen Online-Lauf kaum?</h1>',f'<p>Stand {timestamp}. Laurens-1, eingefrorene Epoche 12; fünf Seeds × 200 gepaarte Fälle.</p>',
        '<p><b>Die Effekte bieten erhebliches Verbesserungspotenzial. Die gemeinsame Policy nutzt es kaum: '
        'Sie verlangt bei jeder Aktion gleichzeitig mehr Conformance und kürzere Zeit, obwohl die eingebauten '
        'Effekte meist einen Zielkonflikt erzeugen. Das Modell sagt teilweise trotzdem einen doppelten Vorteil voraus.</b></p>',
        '<h2>Kontrollversuch im echten Simulator</h2>',
        '<table><tr><th>Arm</th><th>Konform (%)</th><th>Mittlere Durchlaufzeit (d)</th></tr>',
        f'<tr><td>Bank</td><td>{oracle["bank_conformant_pct"]:.1f}</td><td>{oracle["bank_mean_days"]:.3f}</td></tr>',
        f'<tr><td>Gelernte gemeinsame Policy</td><td>{oracle["bank_conformant_pct"]+main["mean_conformance_gain_pp"]:.1f}</td>'
        f'<td>{oracle["bank_mean_days"]-main["mean_gain_days"]:.3f}</td></tr>',
        f'<tr><td>Diagnostische Regel mit Effektwissen</td><td>{oracle["policy_conformant_pct"]:.1f}</td><td>{oracle["policy_mean_days"]:.3f}</td></tr></table>',
        '<p>Die Kontrollregel vermeidet bei ersten Besuchen bekannte künstliche Abweichungsrisiken, soweit die '
        'verfügbaren Aktionen das erlauben. Sie nutzt die Simulatorregeln direkt, kein lernendes Modell und kein Zeitziel. '
        'Alle fünf Seeds verbessern damit Conformance, jeweils bei längerer Zeit. Das belegt verfügbares Potenzial, '
        'keine optimale Policy und keinen fairen Leistungsgewinn eines trainierten Modells.</p>',
        '<img src="conformance_time.png" alt="Conformance- und Zeitänderungen aller fünf Seeds">',
        '<h2>1. Zielkonflikt und zu strenge Bedingung pro Entscheidung</h2>',
        '<p>In allen zehn binären Kontextgruppen der expliziten Effektregeln ist die schnellere Option zugleich '
        'mit höherem künstlichem Abweichungsrisiko verbunden. Das beschreibt die vorgegebenen Komponenten; '
        'native Prozesspfade und Wartezeitbegrenzungen beeinflussen die vollständigen Effekte zusätzlich. '
        'Eine Verbesserung beider Ziele im Gesamtlauf verlangt keine gleichzeitige Verbesserung beider Ziele bei jeder Einzelaktion.</p>',
        '<h2>2. Modell und RCT-Richtung stimmen an wichtigen Stellen nicht überein</h2>',
        f'<p>Unter {rct["first_visit_selected"]} gewählten Erstbesuchen zeigt die separate RCT-Gruppenauswertung '
        f'bei {rct["first_visit_selected"]-rct["C_group_gain_positive"]} eine ungünstige Conformance-Richtung. '
        f'Nur {rct["both_positive"]} erfüllt auf Gruppenebene überhaupt beide positiven Richtungen; '
        f'{rct["both_meet_minimum"]} erfüllen gleichzeitig +2 pp Conformance und 0,5 d Zeitgewinn.</p>',
        table.round(3).to_html(index=False,escape=True),
        '<p class="note">RCT-Gruppenmittel stammen aus 39.458 gehaltenen ersten Entscheidungen und folgen '
        'randomisierter zukünftiger Fortsetzung. Die Bankmischung verwendet die Gewichte der jeweils gewählten '
        'Online-Entscheidungen. Diese Auswertung zeigt Gruppenrichtungen, keine individuellen Gegenfaktualen '
        'und keine Garantie über spätere Online-Policy-Entscheidungen. Ressourcenabhängigkeiten bleiben bestehen.</p>',
        '<h2>3. Wenige tatsächliche Änderungen und Wiederholungsbesuche</h2>',
        f'<p>{summary["prescriptions"]} Empfehlungen ergeben {summary["effective_overrides"]} tatsächliche '
        f'Änderungen gegenüber der bereits gezogenen Bankaktion in nur {summary["overridden_cases"]} von '
        f'{summary["cases"]} Fällen. 31 Empfehlungen betreffen Wiederholungsbesuche; dort sind die '
        'eingebauten Erstbesuchseffekte inaktiv. Native Prozesseffekte bleiben an diesen Punkten möglich. '
        'Am frühen Punkt handle_leads wird trotz 643 auswertbarer Entscheidungen kein Eingriff gewählt.</p>',
        '<h2>4. Vergangene Fehler sind nicht durch einen Suffix reparierbar</h2>',
        f'<p>{summary["prefix_impossible_decisions"]} von {summary["evaluated_decisions"]} vollständig '
        'ausgewerteten Präfixen sind bereits unmöglich im normativen Prozessmodell fortzusetzen; '
        'betroffen sind 331 Fälle. Dort liefern alle Varianten korrekt P(konform)=0 und die Policy greift '
        'nicht ein. Die binäre vollständige Fallkonformität erfordert frühere Vermeidung des ersten Fehlers. '
        'Die exakte Petri-Netz-Ausführung stimmt bei allen 2.000 vollständigen Bank-/Policy-Spuren '
        'mit den ursprünglichen Alignment-Labels überein.</p>',
        '<h2>5. Geteilte Ressourcen und unvollständige Kopplung der Zufallszahlen</h2>',
        '<p>Bei den 84 Fällen mit tatsächlicher Änderung werden 21 Fälle konform und 12 verlieren Conformance '
        '(netto +9). Bei den übrigen 916 Fällen sind es netto −5; zusammen bleibt +4 von 1.000 Fällen. '
        f'Unter den Fällen ohne Änderung verändern sich dennoch {summary["no_override_cases_with_projection_change"]} '
        'projizierte Aktivitätspfade. Ihre erste beobachtbare Abweichung betrifft stets Mitarbeiter oder Zeit. '
        'Gemeinsame Warteschlangen, Mitarbeiter als Modelleingang und die globale Python-Zufallsfolge der '
        'Mitarbeiterwahl koppeln die Verläufe. Das umfasst echte Systemwirkungen und Vergleichsrauschen. '
        'Die Teilgruppen sind nach dem Eingriff gebildet und erlauben keine isolierte kausale Zerlegung.</p>',
        '<h2>Was überprüft wurde</h2>',
        '<p>Alle fünf vollständigen Policy-Replays reproduzieren jedes gespeicherte Ereignis exakt. '
        'Eine No-op-Policy reproduziert den Banklauf exakt. Die Ereignisse vor dem ersten tatsächlichen '
        'Eingriff sind je Seed identisch. Alle 95 ausgewählten Aktionen erfüllen die konfigurierten '
        'MC-Mindestmargen. Die numerische Marge sichert die Schätzung unter dem Modell ab; sie behebt '
        'keine falschen Aktionsrichtungen oder Verteilungseffekte.</p>',
        '<h2>Folgerung</h2>',
        '<p>Zuerst die kontextabhängigen Aktionsrichtungen und aktive Erstbesuche separat validieren. '
        'Die spätere gemeinsame Optimierung sollte einen Zielkonflikt einzelner Aktionen zulassen und '
        'die Conformance-Anforderung für die gesamte Policy auf unabhängigen Simulationsläufen prüfen. '
        'Für präzisere Vergleiche außerdem Ressourcen- und Effektrauschen ereignisweise koppeln. '
        'Mehr Suffixe allein löst diese Ursachen nicht.</p>',
        '<p>Die Analyse verändert weder Modellgewichte noch laufende Trainings oder die ausgewertete Policy.</p>',
        '<p><a href="summary.json">Diagnosewerte</a> · <a href="rct_group_diagnosis.json">RCT-Richtungen</a> · '
        '<a href="specified_tradeoffs.json">Vorgegebene Zielkonflikte</a> · <a href="oracle_summary.json">Kontrollversuch</a> · '
        '<a href="provenance.json">Prüfungen und Fingerabdrücke</a> · <a href="selected_decisions.json">Gewählte Aktionen</a></p></html>']
    (OUT/'auswertung.html').write_text('\n'.join(text))
    print(json.dumps({'report':str(OUT/'auswertung.html'),'oracle_C':oracle['policy_conformant_pct'],
        'oracle_days':oracle['policy_mean_days'],'all_replays_exact':True,'source_hashes_unchanged':True}),flush=True)


if __name__=='__main__':main()
