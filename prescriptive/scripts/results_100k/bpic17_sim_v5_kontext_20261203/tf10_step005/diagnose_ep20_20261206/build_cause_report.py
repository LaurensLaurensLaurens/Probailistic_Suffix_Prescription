"""Bestätigte Befunde und verbleibende Kausalitätsgrenzen der Ursachenprüfung."""
import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd

OUT=Path(__file__).resolve().parent
load=lambda name:json.loads((OUT/name).read_text())
validation=load('validation_components/summary.json')
ablation=load('noise_ablation.json')
fast=load('noise_ablation_fast.json')
floor=load('training_feedback_floor_reproduction.json')
keys=['epoch','mode','suffixes_with_unknown_transition_pct','missing_business_end_pct','open_work_pct','remaining_days']
a=pd.DataFrame(ablation['summary'])[keys].sort_values(['epoch','mode']).reset_index(drop=True)
b=pd.DataFrame(fast['summary'])[keys].sort_values(['epoch','mode']).reset_index(drop=True)
pd.testing.assert_frame_equal(a,b,check_exact=True)
result={'completed':datetime.now(ZoneInfo('Europe/Vienna')).isoformat(),
    'confirmed_training_feedback_bug':floor,
    'mechanism':'Training predicted-history branch floors every numeric feedback feature at the previous true target. This incorrectly imposes monotonicity on event_elapsed_time and introduces target information; validation and free sampling do not apply this floor.',
    'teacher_forcing_predicted_feedback_rate':{'epoch12':.1,'epoch20':.5},
    'validation_probe_cases':256,'rollout_ablation_prefixes':26,'ablation_suffixes_per_epoch_mode':1160,
    'full_noise_control_reproduced_exactly':ablation['full_noise_control_reproduced_exactly'],
    'fast_and_alignment_probe_generation_metrics_identical':True,
    'causal_limit':'The bug is reproduced. Its contribution to the epoch-12-to-20 regression is not isolated; this requires a controlled training comparison. Teacher forcing and epoch count changed together.',
    'project_training_code_or_weights_changed':False}
(OUT/'cause_diagnostics.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
loss=pd.DataFrame(validation['loss_components'])[['epoch','feedback','standard_loss','event_ce','event_error','case_elapsed_time_mse','event_elapsed_time_mse']]
loss['event_error']*=100
loss=loss.rename(columns={'epoch':'Epoche','feedback':'Vorgänger','standard_loss':'Standardverlust',
    'event_ce':'Event-Kreuzentropie','event_error':'Eventfehler (%)',
    'case_elapsed_time_mse':'MSE Fallzeit (standardisiert)','event_elapsed_time_mse':'MSE Eventabstand (standardisiert)'})
probe=pd.DataFrame(ablation['summary']).rename(columns={'epoch':'Epoche','mode':'Modus',
    'suffixes_with_unknown_transition_pct':'Suffixe mit unbekanntem Übergang (%)',
    'missing_business_end_pct':'Ohne fachliches Ende (%)','mean_conformance_deviations':'Alignment-Abweichungen'})
probe=probe[['Epoche','Modus','Suffixe mit unbekanntem Übergang (%)','Ohne fachliches Ende (%)','Alignment-Abweichungen']]
body=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Epoche 20: Ursachenprüfung</title>',
    '<style>body{font:16px/1.6 system-ui;max-width:1250px;margin:32px auto;padding:0 24px}table{border-collapse:collapse;font-size:14px}td,th{padding:9px;border:1px solid #ddd;text-align:left}th{background:#edf1f8}pre{background:#edf1f8;padding:16px}</style>',
    '<h1>Epoche 20: Ursachenprüfung</h1>',
    '<p>Geprüfte Checkpoints und identische Eingaben; kein Training und keine Änderung am Projekt-Trainingscode oder an Modellgewichten.</p>',
    '<h2>Bestätigter Fehler in der Zeit-Rückführung beim Training</h2>',
    '<p>Bei selbst vorhergesagten Trainingsvorgängern wird jeder numerische Vorhersagewert auf mindestens den vorherigen wahren Zielwert angehoben. Die Regel gilt auch für event_elapsed_time. Zeitabstände müssen nicht monoton wachsen. Validierung und Sampling verwenden diese Untergrenze nicht. Zusätzlich gelangt damit beim Training weiterhin wahre Zielinformation in die Rückführung.</p>',
    '<pre>Vorhergesagter Eventabstand: 1\nVorheriger wahrer Eventabstand: 5\nRückführung im Trainingszweig: max(1, 5) = 5\nRückführung im Validierungszweig: 1</pre>',
    '<p>Mit TF=0,90 kommt selbst vorhergesagte Rückführung erwartungsgemäß bei 10 % der Folgeschritte zum Einsatz; mit TF=0,50 bei 50 %. Das macht den fehlerhaften Zweig häufiger, beweist aber noch nicht, welchen Anteil er an der gesamten Verschlechterung verursacht. Epochendauer und TF-Änderung sind im bisherigen Lauf nicht isoliert.</p>',
    '<p><a href="reproduce_feedback_floor.py">Minimalreproduktion</a> · <a href="training_feedback_floor_reproduction.json">Reproduktionsergebnis</a></p>',
    '<h2>Was am Validierungsverlust tatsächlich besser wird</h2>',
    '<p>256 identische Validierungsfälle, je ein zufälliger Präfix. EOS und Padding ausgeschlossen; pro Fall gemittelt. Dies rekonstruiert nicht den vollständigen protokollierten Validierungsverlust. predicted_previous bedeutet autoregressive Argmax-Rückführung; true_previous verwendet wahre Vorgänger. Dropout-Untermodi bleiben gleich.</p>',
    loss.round(4).to_html(index=False),
    '<p>Auf eigenen Argmax-Vorgängern sinkt die Event-Kreuzentropie, während Event-Fehlerrate und beide Zeit-MSE zunehmen. Eine niedrigere Kreuzentropie ist somit kein Nachweis höherer Trefferquote oder strukturell gültiger Suffixe. Auf wahren Vorgängern verschlechtert sich in dieser Stichprobe auch der gesamte Standardverlust.</p>',
    '<h2>Gezielte Ablation des Samplings</h2>',
    '<p>26 identische Präfixe, zwei je Kontextgruppe, 20 Suffixe je Aktion: 1160 Suffixe je Epoche und Modus. Dropout bleibt aktiv. Nur in Diagnose-Unterprozessen werden Logit-/Zeit-Rauschen, Softmax-Sampling und Maskenführung variiert. Der Vollrausch-Modus reproduziert die Originalmessung exakt. Die wiederholte Fassung ohne Alignments liefert exakt dieselben Generierungskennzahlen.</p>',
    probe.round(3).to_html(index=False),
    '<p>Das Weglassen des Logit-Rauschens hebt den Rückschritt nicht auf. Auch ohne Zeitrauschen sowie unter Argmax, Zeitmittelwerten und festen Masken bleiben die Übergangsprobleme von Epoche 20 sichtbar. Argmax erzeugt in dieser Stichprobe häufig nicht abgeschlossene Fortsetzungen. Ein bloßer Austausch des Samplers erklärt oder behebt den Befund daher nicht vollständig.</p>',
    '<h2>Grenze der Aussage</h2>',
    '<p>Belegt sind der Feedbackfehler, die Unterschiede der Verlustanteile und die Ablationsergebnisse. Der ursächliche Anteil des Feedbackfehlers, der TF-Absenkung und weiterer Trainingsänderungen ist noch nicht durch ein kontrolliertes Nachtraining bestimmt. Die kleinen Ablationen ersetzen keinen Online-Vergleich.</p>',
    '<p><a href="cause_diagnostics.json">Prüfstatus</a> · <a href="validation_components/summary.json">Validierungsprobe</a> · <a href="noise_ablation.json">Ablation</a> · <a href="vergleich_ep12_ep15_ep20.html">Hauptauswertung</a></p></html>']
(OUT/'ursachenanalyse.html').write_text('\n'.join(body))
print(json.dumps(result,ensure_ascii=False))
