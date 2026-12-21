"""Vergleicht abgeschlossene v5-Diagnosen auf bytegleichen Prüfgruppen."""
import argparse
from datetime import datetime
import hashlib
import html
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(paths, out):
    paths = [p.resolve() for p in paths]
    summaries = [json.loads((p/'summary.json').read_text()) for p in paths]
    order = np.argsort([s['checkpoint']['epoch'] for s in summaries])
    paths = [paths[i] for i in order]
    summaries = [summaries[i] for i in order]
    epochs = [s['checkpoint']['epoch'] for s in summaries]
    assert len(set(epochs)) == len(epochs) and len(epochs) >= 2
    checks = {}
    for name in ('prefixes.pkl','truth.pkl','transitions.pkl','design.json'):
        hashes = [sha(p/name) for p in paths]
        assert len(set(hashes)) == 1, (name, hashes)
        checks[name] = hashes[0]
    assert len({s['script_sha256'] for s in summaries}) == 1, 'Geänderter Prüfcode'
    assert all(s['option_as']=='encoder' and not s['additional_sampling_constraints'] for s in summaries)
    design = summaries[0]['design']
    cols = [f'Epoche {e}' for e in epochs]
    base = len(epochs)-2
    delta_col = f'Δ Epoche {epochs[-1]} − {epochs[base]}'

    def row(label, unit, values, truth=None):
        r = {'Kennzahl':label, 'Einheit':unit, **dict(zip(cols,values))}
        r[delta_col] = values[-1]-values[base]
        if truth is not None:r['RCT-Referenz']=truth
        return r

    validity_rows=[]
    for label,key,unit in [
        ('Unbekannte direkte Übergänge','bad_between_per100_events','je 100 Events'),
        ('Unbekannte Lifecycle-Wechsel','bad_within_per100_events','je 100 Events'),
        ('Suffixe mit mindestens einem Übergangsfehler','suffixes_with_bad_pct','%'),
        ('Suffixe ohne fachlichen Abschluss','missing_business_end_pct','%'),
        ('Offene Arbeit am Suffixende','open_work_pct','%')]:
        validity_rows.append(row(label,unit,[s['validity'][2][key] for s in summaries]))
    validity = pd.DataFrame(validity_rows)
    calibration = pd.DataFrame([
        row('Mittlere Restzeit bei beobachteter Aktion','Tage',[s['validity'][0]['remaining_days'] for s in summaries],summaries[0]['validity'][1]['remaining_days']),
        row('Mittlere Alignment-Abweichungen bei beobachteter Aktion','Abweichungen',[s['validity'][0]['conformance_deviations'] for s in summaries],summaries[0]['validity'][1]['conformance_deviations']),
        row('Mittlere Suffixlänge bei beobachteter Aktion','Events',[s['validity'][0]['events'] for s in summaries],summaries[0]['validity'][1]['events'])])
    effect_rows=[]
    for key,label,unit in [('rest_tage','Durchlaufzeit','Tage'),('abweichungen','Conformance','Alignment-Abweichungen')]:
        all_effects = [s['effects'][key] for s in summaries]
        total=all_effects[0]['contrasts'];clear=all_effects[0]['rct_clear'];contexts=all_effects[0]['clear_context_interactions']
        assert all((e['contrasts'],e['rct_clear'],e['clear_context_interactions'])==(total,clear,contexts) for e in all_effects)
        effect_rows.append({'Ziel':label,**row('MAE der Aktionskontraste',unit,[e['mae'] for e in all_effects])})
        for field,title,n in [
            ('same_direction','Aktionskontraste: richtige Richtung',total),
            ('both_clear_same_direction','Unter klaren RCT-Effekten: beide klar, gleiche Richtung',clear),
            ('context_same_direction','Klare Kontextinteraktionen: richtige Richtung',contexts),
            ('context_both_clear_same_direction','Klare Kontextinteraktionen: beide klar, gleiche Richtung',contexts)]:
            effect_rows.append({'Ziel':label,**row(title,f'von {n}',[e[field] for e in all_effects])})
    effects = pd.DataFrame(effect_rows)

    keys=['point','group','left','right','metric']
    details=None
    point_rows=[]
    for p,s,c in zip(paths,summaries,cols):
        f=pd.read_csv(p/'effektkontraste.csv')
        fields=keys+['rct_right_minus_left','rct_se','model_right_minus_left','model_se_prefix','same_direction','model_clear']
        part=f[fields].rename(columns={'model_right_minus_left':c,'model_se_prefix':c+' SE','same_direction':c+' Richtung richtig','model_clear':c+' klar'})
        if details is None:details=part
        else:
            merged=details.merge(part,on=keys,validate='1:1',suffixes=('','_neu'))
            assert len(merged)==len(details)==len(part)
            for name in ('rct_right_minus_left','rct_se'):
                assert np.allclose(merged[name],merged[name+'_neu'])
                merged.drop(columns=name+'_neu',inplace=True)
            details=merged
        for (point,metric),g in f[f.metric.isin(['rest_tage','abweichungen'])].groupby(['point','metric']):
            point_rows.append({'Epoche':s['checkpoint']['epoch'],'TF':s['checkpoint']['teacher_forcing'],
                               'Punkt':point,'Ziel':metric,'Kontraste':len(g),'Richtung_richtig':int(g.same_direction.sum()),
                               'Beide_klar_richtig':int((g.rct_clear & g.model_clear & g.same_direction).sum()),
                               'Effekt_MAE':float(g.difference.abs().mean())})
    details[delta_col]=details[cols[-1]]-details[cols[base]]
    details['Änderung_Betragsfehler']=abs(details[cols[-1]]-details.rct_right_minus_left)-abs(details[cols[base]]-details.rct_right_minus_left)
    points = pd.DataFrame(point_rows)
    context_keys=['point','left','right','metric','group_a','group_b']
    contexts=None
    for p,c in zip(paths,cols):
        f=pd.read_csv(p/'kontext_interaktionen.csv')
        names=context_keys+['rct_interaction','rct_se','rct_clear','rct_reversal','model_interaction','model_se_prefix','same_direction','model_clear','model_reversal']
        part=f[names].rename(columns={k:c+' '+k for k in ['model_interaction','model_se_prefix','same_direction','model_clear','model_reversal']})
        common=context_keys+['rct_interaction','rct_se','rct_clear','rct_reversal']
        contexts=part if contexts is None else contexts.merge(part,on=common,validate='1:1')
        assert len(contexts)==len(part)

    out.mkdir(parents=True,exist_ok=True)
    stem='vergleich_'+ '_'.join(f'ep{e}' for e in epochs)
    for name,frame in [('kennzahlen',validity),('kalibrierung',calibration),('effekte',effects),
                       ('alle_effekte',details),('je_punkt',points),('kontextinteraktionen',contexts)]:
        frame.to_csv(out/f'{stem}_{name}.csv',index=False,encoding='utf-8-sig')
    report={'created':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),'epochs':epochs,
            'sources':[str(p) for p in paths],'identical_evaluation_inputs_sha256':checks,
            'evaluation_script_sha256':summaries[0]['script_sha256'],
            'design':design,'validity':validity.to_dict('records'),'calibration':calibration.to_dict('records'),
            'effects':effects.to_dict('records'),'per_point':point_rows}
    (out/f'{stem}.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
    esc=html.escape
    page=['<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
          '<title>v5: Vergleich der Modellstände</title><style>body{font:15px system-ui;margin:28px;color:#192c40}main{max-width:1600px;margin:auto}p{line-height:1.55;max-width:1150px}table{border-collapse:collapse;font-size:13px;width:100%}td,th{padding:9px;border:1px solid #d5dee8;text-align:left}th{background:#e8eef5;white-space:nowrap}.scroll{overflow:auto}h2{margin-top:32px}.note{background:#fff5df;padding:14px}a{color:#175b91}</style><main>',
          '<h1>v5: Vergleich '+', '.join(cols)+'</h1>',
          '<p>Stand '+esc(report['created'])+'. '+str(design['selected_prefixes'])+' identische Test-Prefixe aus 13 Kontextgruppen; '+str(design['draws_per_option'])+' Ziehungen je Aktion. Gleiche Zufallszahlen und bytegleiche Vergleichsdaten, gleicher Prüfcode. Das Training wurde nicht verändert.</p>',
          '<p>Teacher Forcing: '+', '.join(f"Epoche {s['checkpoint']['epoch']}: {s['checkpoint']['teacher_forcing']:.2f}" for s in summaries)+'.</p>',
          '<p class="note">Die Differenzspalte vergleicht den neuesten mit dem unmittelbar vorherigen hier aufgeführten Modellstand. Weniger Fehler ist besser. „Klar“ bedeutet |Effekt| &gt; 1,96 × SE, ohne Mehrfachtestkorrektur. SE erfasst Prefix-/Ziehungsrauschen, nicht Unterschiede zwischen Trainingsseeds. Eine richtige Richtung allein belegt noch keinen gelernten Effekt.</p>']
    a,b=summaries[base],summaries[-1]
    page+=['<h2>Einordnung des neuesten Modellstands</h2><ul>']
    for key,label,unit in [('rest_tage','Zeit-Effektfehler','Tage'),('abweichungen','Conformance-Effektfehler','Alignment-Abweichungen')]:
        x,y=a['effects'][key],b['effects'][key]
        change=100*(y['mae']/x['mae']-1)
        page+=['<li>'+label+f": {x['mae']:.3f} → {y['mae']:.3f} {unit} ({change:+.1f} %). "
               f"Richtige Aktionsrichtungen: {x['same_direction']} → {y['same_direction']} von 19; "
               f"beidseits klare, richtig gerichtete Effekte: {x['both_clear_same_direction']} → {y['both_clear_same_direction']} von {y['rct_clear']}. "
               f"Beidseits klare, richtig gerichtete Kontextinteraktionen: {x['context_both_clear_same_direction']} → {y['context_both_clear_same_direction']} von {y['clear_context_interactions']}.</li>"]
    page+=['<li>Suffixe mit unbekanntem Übergang: '+f"{a['validity'][2]['suffixes_with_bad_pct']:.2f} → {b['validity'][2]['suffixes_with_bad_pct']:.2f} %. "
           'Ohne fachlichen Abschluss: '+f"{a['validity'][2]['missing_business_end_pct']:.2f} → {b['validity'][2]['missing_business_end_pct']:.2f} %.</li>",
           '</ul><p>Mehr Epochen und ein veränderter TF-Wert sind in diesem Vergleich gemeinsam enthalten. Daraus lässt sich keine isolierte Wirkung des TF-Plans ableiten. Es wurde kein Online-Gewinn einer optimierten Policy gemessen.</p>']
    for title,frame,intro in [
        ('Übergangsgültigkeit – alle Aktionen',validity,'Unbekannte Übergänge gegenüber dem tatsächlichen Trainingsteil. Direkte Übergänge und Lifecycle-Wechsel können sich überlappen; Alignment-Conformance wird separat bewertet. Keine zusätzlichen Ziehmasken.'),
        ('Werden die Effekte gelernt?',effects,'Aktionskontraste und Unterschiede dieser Kontraste zwischen Kontexten. Gleiche Gewichtung je Effektzelle; keine Häufigkeitsgewichtung nach dem gesamten Prozess.'),
        ('Zeit- und Conformance-Niveau – beobachtete Aktionen',calibration,'RCT-Referenz und Modell beziehen sich hier auf dieselben Prefixe und dieselben tatsächlich beobachteten Aktionen.'),
        ('Ergebnis je Entscheidungspunkt',points,'MAE der Effektkontraste in Tagen beziehungsweise Alignment-Abweichungen.')]:
        page+=['<h2>'+title+'</h2><p>'+intro+'</p><div class="scroll">'+frame.round(4).to_html(index=False,na_rep='—')+'</div>']
    for key,title in [('rest_tage','Zeitkontraste je Kontext'),('abweichungen','Conformance-Kontraste je Kontext')]:
        f=details[details.metric==key].drop(columns='metric')
        page+=['<h2>'+title+'</h2><p>Kontrast = rechte minus linke Aktion; weniger Restzeit/Abweichungen ist besser. Negative Änderung des Betragsfehlers bedeutet Verbesserung.</p><div class="scroll">'+f.round(4).to_html(index=False)+'</div>']
    page+=['<h2>Quellen und Downloads</h2>']
    import os
    for p,e in zip(paths,epochs):
        page+=['<p><a href="'+esc(os.path.relpath(p/'auswertung.html',out),quote=True)+'">Vollständige Einzelmessung Epoche '+str(e)+'</a></p>']
    for p in sorted(out.glob(stem+'*.csv')):
        page+=['<p><a href="'+esc(p.name)+'">'+esc(p.name)+'</a></p>']
    page+=['<p><a href="../../../modellinventur_20261204/modelluebersicht.html">Modellinventur</a></p></main></html>']
    (out/f'{stem}.html').write_text('\n'.join(page))
    print(json.dumps({'report':str(out/f'{stem}.html'),'epochs':epochs,'metrics':len(effects),'identical_inputs':True},ensure_ascii=False))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dirs',nargs='+',type=Path,required=True)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    compare(a.dirs,a.out or a.dirs[-1])
