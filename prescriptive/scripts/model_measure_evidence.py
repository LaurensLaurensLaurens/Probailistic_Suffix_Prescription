"""Quellengebundene Maßnahmenvergleiche für die lokale Modellinventur.

Eine Zeile beschreibt einen Vergleich, nicht einen neuen Trainingslauf. Mehrere
Kennzahlen desselben Vergleichs bleiben zusammen. Beobachtete Differenzen sind
keine kausalen Effekte einzelner Hyperparameter, sofern nicht ausdrücklich so
kontrolliert. Quellen und Einschränkungen werden in allen Exporten mitgeführt.
"""
import json

R = 'prescriptive/scripts/results_100k/'
BF = R + 'psp_register/befunde.md'
V3 = 'simv3_zaehler_zeit_tf1_'
REAL = 'real_alle_s60_normal_zaehler_zeit_tf1'
V5 = 'bpic17_sim_v5_kontext_rct60k_zz_tf10_step005_teil1'


def metric(name, before, after, unit, direction='lower', truth=None,
           paired=None, se=None, note=''):
    out = {'Kennzahl': name, 'Vorher': before, 'Nachher': after, 'Einheit': unit,
           'Zielrichtung': direction, 'Referenzwert': truth, 'Hinweis': note}
    if isinstance(before, (int, float)) and isinstance(after, (int, float)):
        out['Differenz_nachher_minus_vorher'] = after - before
        if before > 0:
            out['Relative_Änderung_Prozent'] = 100 * (after - before) / before
        if direction == 'target' and truth is not None:
            out['Betragsfehler_vorher'] = abs(before - truth)
            out['Betragsfehler_nachher'] = abs(after - truth)
    if paired is not None:
        out['Gepaarter_Vorteil_Maßnahme'] = paired
        out['Standardfehler_gepaarter_Vorteil'] = se
    return out


def build_measure_evidence(root, runs):
    records = []
    known = {r['id'] for r in runs}

    def select(*ids, prefixes=()):
        chosen = set(ids)
        chosen.update(i for i in known if any(i.startswith(p) for p in prefixes))
        missing = chosen - known
        if missing:
            raise ValueError(f'Unbekannte Laufzuordnung: {sorted(missing)}')
        return sorted(chosen)

    def add(key, measure, outcome, where, baseline, variant, data, status,
            conclusion, metrics, ids=(), prefixes=(), sources=(), design='',
            limitation='', source_note=''):
        records.append({'ID': key, 'Maßnahme': measure, 'Ziel': outcome,
                        'Wo': where, 'Basis': baseline, 'Variante': variant,
                        'Datensatz_und_Prüfung': data, 'Bewertung': status,
                        'Fazit': conclusion, 'Kennzahlen': metrics,
                        'Lauf_IDs': select(*ids, prefixes=prefixes),
                        'Vergleichsart': design,
                        'Grenzen': limitation, 'Quellen': list(sources or [BF]),
                        'Fundstelle': source_note})

    f12 = 'Echter BPIC17 als Training; korrigierter Simulator, Aufbau F, 12 Seeds × 200 Fälle, 300 Ziehungen, Nachlegen nur beim ersten Besuch'
    v3 = 'Simulator-v3-Bank-Log als Training; gemeinsamer Prüfstand mit 10 Effektzellen und randomisierter Simulator-Wahrheit'
    single = 'Ein Trainingsstand je Rezept; kein Vergleich über mehrere Trainingsseeds. Keine Unsicherheit für die Differenz berichtet.'
    paired_se = '± bedeutet Standardfehler über gepaarte Simulatorseeds, kein 95-%-Konfidenzintervall. Simulator-Zuteilungsrauschen bleibt enthalten.'

    add('M01', 'Teacher Forcing konstant 1', 'Sequenzgüte / Zeit',
        'Freies Ziehen von BPIC17-Suffixen', '(c), abfallendes Teacher Forcing', '(c)-TF1',
        'Echter BPIC17; historisches Ergebnisregister, Suffixgüte und Enddiagnose', 'Teilweise geholfen',
        'Deutlich bessere Sequenzähnlichkeit und häufiger ein Ende; Restzeit-MAE etwas schlechter. Kein Nachweis besserer Fernwirkungen.',
        [metric('DLS (höher ist ähnlicher)', .2493576138921016, .4037986414013237, 'Score', 'higher'),
         metric('Ohne Ende in der historischen Zerlegungsprobe', 47.125, 1., '%'),
         metric('Restzeit-MAE', 8.125683918613346, 8.62463113662562, 'Tage')],
        ids=('real_alle_s60_normal', 'real_alle_s60_normal_tf1'),
        sources=(R+'psp_register/register.csv', BF), design='Historischer Vergleich zweier Trainingsrezepte',
        limitation='Registerkennzahlen stammen aus unterschiedlichen Teilproben; „ohne Ende“ ist nicht die neuere Diagnose „ohne fachlichen Abschluss“. '+single,
        source_note='Registerzeilen (c) und (c)-TF1; Befunde 17.11., 09:50 / 01:10')

    add('M02', 'Nachlegen nur beim ersten Besuch entscheiden (first_only)', 'Durchlaufzeit',
        'Angebot nachlegen / wiederholte Schleifen', '(c), fest 100, alle Besuche', '(c), fest 100, erster Besuch',
        'Echter BPIC17; korrigierter Simulator F, gleiche Seeds 0–2', 'Geholfen',
        'Verhindert wiederholtes Nachlegen und verkürzt die Fälle in diesem Aufbau deutlich.',
        [metric('Gewinn gegen Bank', .03, 1.73, 'Tage', 'higher', paired=1.70),
         metric('Angebote je Fall', 2.44, 1.53, 'Angebote'),
         metric('Fälle mit mindestens 4 Angeboten', 17., 2.7, '%')],
        ids=('real_alle_s60_normal',), design='Gleiche trainierte Gewichte; Änderung der Entscheidungsregel, gepaarte Seeds',
        limitation='Nur drei Simulatorseeds; kein gepaarter SE für den Maßnahmenvorteil berichtet. '+paired_se,
        source_note='17.11., 13:30; modellvergleich_20261116/c_first_only_auswertung.md')

    add('M03', 'Mehr Ziehungen: 100 → 300 (alter Simulator)', 'Durchlaufzeit',
        'Monte-Carlo-Bewertung der Optionen', '(c), 100 Ziehungen', '(c), 300 Ziehungen',
        'Echter BPIC17; älterer Simulator, exakt gemeinsame Seeds 0–4', 'Geholfen',
        'Weniger Ziehungsrauschen half dem damaligen (c)-Modell; der Effekt ist auf diesen Aufbau begrenzt.',
        [metric('Gewinn gegen Bank', 1.73, 2.45, 'Tage', 'higher', paired=.72, se=.26)],
        ids=('real_alle_s60_normal',), design='Gleiche Gewichte, gepaarte Auswertung auf fünf Seeds',
        limitation='300er-Werte im ursprünglichen Log auf 0,1 Tage gerundet; Lauf nach fünf Seeds abgebrochen. '+paired_se,
        source_note='Nachrechnung 17.11. im Abschnitt „Aktueller Stand“')

    add('M04', 'Mehr Ziehungen: 100 → 300 (korrigierter Simulator)', 'Durchlaufzeit',
        'Monte-Carlo-Bewertung der Optionen', '(c), fest 100 + first_only', '(c), fest 300 + first_only',
        'Echter BPIC17; korrigierter Simulator F, 12 Seeds × 200', 'Nicht belegt',
        'Der mittlere Gewinn steigt, der gepaarte Unterschied ist hier jedoch nicht klar von null getrennt.',
        [metric('Gewinn gegen Bank', 1.57, 1.97, 'Tage', 'higher', paired=.40, se=.41)],
        ids=('real_alle_s60_normal',), design='Gleiche Gewichte, gepaarte Auswertung; vollständigerer Aufbau als M03',
        limitation=paired_se, source_note='17.11., 19:45; Aufbau F auf 12 Seeds')

    add('M05', 'T-Learner: getrennte Netze je Option + Warmstart', 'Durchlaufzeit',
        'Insbesondere Nachlegen und Leads', 'Globales ZZ-TF1', 'T-Learner, 300 Ziehungen', f12,
        'Geholfen', 'Das Paket aus Warmstart, Wahlpunkt-Feintraining und getrennten Armnetzen verbessert Online-Entscheidungen.',
        [metric('Gewinn gegen Bank', -.07, 1.52, 'Tage', 'higher', paired=1.59, se=.24)],
        ids=(REAL, REAL+'_t_aktion', REAL+'_t_referenz'), design='Gepaarter Online-Vergleich eines Maßnahmenpakets',
        limitation='Optionstrennung und zusätzliches Feintraining sind nicht isoliert. '+paired_se,
        source_note='18.11., 08:30; T-Learner − ZZ-TF1 +1,59 ± 0,24')

    add('M06', 'Nur Wahlpunkt-Proben vom Grund auf trainieren', 'Sequenzgüte / Effekte',
        'Allgemeine Suffixgüte und Fernpunkte', 'ZZ-TF1 final', 'WP150, Epoche 45',
        'Echter BPIC17; historische gemeinsame Testproben', 'Verschlechtert',
        'Die Beschränkung allein half den Fernpunkten nicht und verschlechterte allgemeine Suffixgüte deutlich.',
        [metric('Nächstes Event richtig', 88., 40., '%', 'higher'),
         metric('DLS', .41, .26, 'Score', 'higher'),
         metric('Verstöße zwischen Events', .7, 3.1, 'je 100 Events'),
         metric('Leads: gegen Simulator richtige Richtung', 52., 27., '%', 'higher')],
        ids=(REAL, REAL+'_wp', REAL+'_wp150'), design='Historischer Rezeptvergleich; unterschiedliche Schrittzahlen pro Epoche',
        limitation='WP150 bezeichnet 150 geplante Epochen, kein Wahlpunktgewicht 150. Epochen sind wegen der Filterung nicht gleich viel Training.',
        source_note='18.11., 08:45; Bilanz „nur Wahlpunkte“')

    add('M07', 'Zufallszahlen nach Ereignis koppeln (keyed_noise / CRN)', 'Durchlaufzeit',
        'Monte-Carlo-Vergleich der Optionen', 'T-Learner ohne keyed_noise', 'Identischer T-Learner mit keyed_noise', f12,
        'Geholfen', 'Kopplung senkt Entscheidungsrauschen ohne neues Training; Nachlegen bleibt durch verzerrte Effektschätzung begrenzt.',
        [metric('Gewinn gegen Bank', 1.52, 2.29, 'Tage', 'higher', paired=.77, se=.32),
         metric('Nachlegen: Abweichung von der Regel', 39., 34., '%')],
        ids=(REAL+'_t_aktion', REAL+'_t_referenz'), design='Gleiche Gewichte, nur Ziehmethode geändert; gepaarte Seeds',
        limitation='Ein Teil des beobachteten Onlinegewinns ist Simulator-Paarungsrauschen; aus Fehlentscheidungen bereinigter Gewinn gegen Bank ungefähr 2,0 Tage. '+paired_se,
        source_note='19.11., 12:55; tlcrn_fest300')

    add('M08', 'Mehr Ziehungen: 300 → 500 beim T-Learner', 'Durchlaufzeit',
        'Optionsbewertung, besonders Nachlegen', 'T-Learner 300 Ziehungen', 'T-Learner 500 Ziehungen', f12,
        'Nicht geholfen', 'Regeltreuere Entscheidungen ergaben keinen besseren mittleren Zeitgewinn.',
        [metric('Gewinn gegen Bank', 1.52, 1.39, 'Tage', 'higher', paired=-.13, se=.28),
         metric('Wahl wie Regel', 76., 81., '%', 'higher')],
        ids=(REAL+'_t_aktion', REAL+'_t_referenz'), design='Gleiche Gewichte, gepaarte Simulatorseeds',
        limitation='Richtigere Regelwahl ist ein Zwischenziel; der Zeitgewinn unterscheidet sich nicht klar von null. '+paired_se,
        source_note='18.11., 11:55')

    add('M09', 'Suffix-Verlust auf T-Learner-Armen', 'Durchlaufzeit',
        'Nachlegen versus übrige Entscheidungspunkte', 'T-Learner mit CRN (tlcrn)', 'T-Learner + Suffix-Verlust (tlsv)', f12,
        'Teilweise geholfen', 'Nachlegen wird deutlich besser gewählt; der gesamte Online-Zeitgewinn steigt gegenüber tlcrn nicht.',
        [metric('Gewinn gegen Bank', 2.29, 2.23, 'Tage', 'higher'),
         metric('Nachlegen: Abweichung von der Regel', 34., 10., '%')],
        ids=(REAL+'_t_aktion', REAL+'_t_referenz', REAL+'_t_aktion_sv', REAL+'_t_referenz_sv'),
        design='Gleicher Online-Aufbau, zusätzliches Feintraining mit Suffix-Verlust',
        limitation='Suffix-Verlust verschiebt Arm-Mittel; an Konzept/nach V. entstehen neue Fehler. Kein SE für die direkte Gesamtdifferenz in dieser Zeile.',
        source_note='19.11., 20:10 / 20:45')

    add('M10', 'Gruppenmittel-Kalibrierung je Punkt × Option', 'Durchlaufzeit',
        'Zeitbewertung aller vier Entscheidungspunkte', 'tlsv', 'tlsvk', f12,
        'Teilweise geholfen', 'Gruppenmittel und Regelübereinstimmung verbessern sich; der zusätzliche Onlinegewinn ist mit dieser Stichprobe unsicher.',
        [metric('Gewinn gegen Bank', 2.23, 2.61, 'Tage', 'higher', paired=.37, se=.25),
         metric('Nachlegen: Abweichung von der Regel', 10., 1., '%')],
        ids=(REAL+'_t_aktion_sv', REAL+'_t_referenz_sv', REAL+'_t_aktion_svk', REAL+'_t_referenz_svk'),
        design='Gepaarter Vergleich, zusätzliches Kalibrierungs-Feintraining',
        limitation='Direkter gepaarter Vorteil +0,37 stammt aus ungerundeten Seedwerten (gerundete Mittel ergeben +0,38). Kalibrierung drückt Streuung zwischen Fällen; kein allgemeiner Nachweis besserer Kontextwirkungen. '+paired_se,
        source_note='20.11., 01:45')

    add('M11', 'Kalibrierung auf dieselben Prefixe (svp)', 'Durchlaufzeit',
        'Fallbezogene Kalibrierung statt globaler Gruppenmittel', 'tlsvk, globale Gruppenmittel', 'tlsvp, gepaarte Prefix-Kalibrierung', f12,
        'Verschlechtert', 'Die versuchte Korrektur des Schrumpfdrucks bewährte sich online nicht.',
        [metric('Gewinn gegen Bank', 2.61, -.48, 'Tage', 'higher', paired=-3.08, se=.50)],
        ids=(REAL+'_t_aktion_svk', REAL+'_t_referenz_svk', REAL+'_t_aktion_svp', REAL+'_t_referenz_svp'),
        design='Gepaarter Online-Vergleich verschiedener Kalibrierungsrezepte', limitation='Keine isolierte Architekturwirkung; gerundete Gesamtmittel weichen um 0,01 vom gepaarten Wert ab. '+paired_se,
        source_note='20.11., 09:20; „Gepaarte Kalibrierung gescheitert“')

    add('M12', 'Ein Netz je Punkt und Option (Option-Learner) + Suffix-Verlust', 'Durchlaufzeit',
        'Vier Entscheidungspunkte; acht Netze', 'Zwei Armnetze mit Suffix-Verlust (tlsv)', 'Acht Option-Netze (olsv)', f12,
        'Teilweise geholfen', 'Gruppenmittel stimmen ohne zusätzliche Kalibrierung; Online-Zeitgewinn gegenüber tlsv nicht eindeutig.',
        [metric('Gewinn gegen Bank', 2.23, 2.46, 'Tage', 'higher', paired=.23, se=.34),
         metric('Angebote je Fall', 1.41, 1.27, 'Angebote')],
        prefixes=('ol_',), ids=(REAL+'_t_aktion_sv', REAL+'_t_referenz_sv'),
        design='Gepaarter Online-Vergleich verschiedener Modellpakete',
        limitation='Acht statt zwei trainierte Netze; zusätzlicher Trainingsaufwand. Regel bleibt 0,17 ± 0,18 Tage schneller. '+paired_se,
        source_note='22.11., 17:40; frühere Aussage über verlorene Kopplung später ausdrücklich korrigiert')

    add('M13', 'Restzeit-Kopf als zusätzliches Hilfsziel', 'Zeit / Effekte',
        'Leads und Restzeit auf echtem BPIC17', 'ZZ-TF1 final', 'ZZ-TF1 + Restzeit-Hilfsziel, fünf Epochen',
        'Echter BPIC17, historische Simulator-/Suffixproben', 'Teilweise geholfen',
        'Leads-Signal und Restzeit-MAE verbessern sich leicht; Nachlegen und Stornofrist bleiben ungelöst.',
        [metric('Leads: richtige Richtung gegen Simulator', 52., 70., '%', 'higher'),
         metric('Leads: geschätzter Zeitvorteil', -.03, .62, 'Tage', 'target', truth=1.32),
         metric('Restzeit-MAE', 8.50, 8.32, 'Tage')],
        ids=(REAL, REAL+'_restzeit'), design='Warmstart mit zusätzlichem Hilfsziel und weiterem Training',
        limitation='Nicht online getestet; zusätzlicher Trainingsaufwand nicht durch Warmstart-Kontrolle isoliert. '+single,
        source_note='18.11., 19:35')

    add('M14', 'Zeit-Uhren je Token', 'Zeit / Effekte',
        '30-Tage-Stornofrist und Leads', 'ZZ-TF1', 'ZZU-TF1',
        'Echter BPIC17; 300 Testprefixe nach erstem O_Sent', 'Nicht geholfen',
        'Die zusätzliche Eingabe allein lernte die harte Frist nicht.',
        [metric('Storno 29–32 Tage nach Versand', 3., 3.7, '%', 'target', truth=77.,
                note='Frühe Uhren-Probe Epoche 6; ZZ-TF1-Referenz ungefähr 3 %; echter Log 77 %.'),
         metric('Median Storno nach Versand', None, 11.7, 'Tage', 'target', truth=30.7)],
        ids=(REAL, 'real_alle_s60_normal_zaehler_uhren_tf1'), design='Historische Diagnose; keine vollständige gepaarte Endstandsablation',
        limitation='Die Uhren-Probe aus Epoche 6 ist kein finaler Gesamtlauf. Kein Onlinegewinn belegt.',
        source_note='17.11., 18:40; spätere Uhren-Bilanz 18.11., 08:30')

    add('M15', 'Eingabe-Dropout im gemeinsamen Decoder', 'Zeit / Effekte',
        'Gedächtnis für zusätzliche Angebote', 'Warmstart ohne Dropout ED0, Epoche 1', 'ED50, Epoche 1',
        'Echter BPIC17; gleiche Warmstart-/Prüfmethodik', 'Teilweise geholfen',
        'Die kontrollierte erste Epoche zeigt stärkeres Angebotsgedächtnis; die mittlere Restzeit wird zu kurz.',
        [metric('Angebotsgedächtnis: Restzeitänderung', .03, .71, 'Tage', 'higher', note='Mehr Gedächtnis, kein vollständiger Zielwert angegeben.'),
         metric('Nachlegen: Zeitwirkung beim ersten Besuch', .07, .54, 'Tage', 'target', truth=2.11),
         metric('Restzeit-Bias', -.62, -1.74, 'Tage', 'target', truth=0)],
        ids=(REAL+'_ed0', REAL+'_ed25', REAL+'_ed50'), design='Warmstart-Kontrolle; Epoche 1 bei beiden Rezepten',
        limitation='Event- und Zeitseite teilen weiterhin einen Decoder. Bei ED50 final ist Nachlegen 0,82 statt wahr 2,11 Tage; Überschießen an anderen Punkten. '+single,
        source_note='26.11., 08:20')

    add('M16', 'Zwei Decoder, Dropout nur im Eventdecoder', 'Sequenzgüte / Zeit / Effekte',
        'Leads und freie Suffixe', 'ED50, Epoche 3', 'ZD50, Epoche 3',
        'Echter BPIC17; gemeinsamer historischer Prüfstand', 'Teilweise geholfen',
        'Gültigkeit und Leads verbessern sich; Nachlegen wird gegenüber ED50 schwächer.',
        [metric('Leads: geschätzter Zeitvorteil', -.20, 1.55, 'Tage', 'target', truth=1.32),
         metric('Nachlegen: Zeitvorteil erster Besuch', .60, .39, 'Tage', 'target', truth=2.11),
         metric('Verstöße zwischen Events', .74, .32, 'je 100 Events'),
         metric('Restzeit-Bias', -2.17, -.42, 'Tage', 'target', truth=0)],
        ids=(REAL+'_ed50', REAL+'_zd50'), design='Vergleich verschiedener Warmstart-Architekturen bei gleicher zusätzlicher Epochennummer',
        limitation='Paket aus getrennten Decodern, eingefrorenem Encoder und unterschiedlichem Zeit-Dropout. '+single,
        source_note='26.11., 11:50')

    add('M17', 'Suffix-Verlust + Dropout auch im Zeitdecoder', 'Durchlaufzeit',
        'Nachlegen im einzelnen Netz für beide Optionen', 'ZD50', 'ZDSVTD', f12,
        'Teilweise geholfen', 'Nachlegen wird seltener falsch gewählt; der gesamte zusätzliche Zeitgewinn ist noch unsicher.',
        [metric('Gewinn gegen Bank', 2.01, 2.31, 'Tage', 'higher', paired=.31, se=.34),
         metric('Nachlegen: Abweichung von Regel', 28., 14., '%')],
        ids=(REAL+'_zd50', REAL+'_zdsv', REAL+'_zdsvtd'), design='Gepaarter Online-Vergleich eines Pakets aus Zeit-Suffixverlust und Zeit-Eingabe-Dropout',
        limitation='Gerundete Gesamtmittel ergeben +0,30, der gepaarte Quellenwert ist +0,31. Zusatzmaßnahmen nicht einzeln isoliert. '+paired_se,
        source_note='27.11., 10:15')

    add('M18', 'Zusätzlicher Meilenstein-Verlust (echter BPIC17)', 'Zeit',
        'Zeitpunkte von Events und Leads', 'ZDSVTD', 'ZDMS',
        'Echter BPIC17; alle sieben Modelle auf demselben Prüfstand neu ausgewertet', 'Teilweise geholfen',
        'Die Lage der Ereigniszeiten wird besser; die entscheidungsrelevanten Restzeitwirkungen kaum.',
        [metric('Lage der Ereigniszeiten: mittlerer Betragsfehler', 1.70, 1.32, 'Tage'),
         metric('Restzeit-Wirkung: mittlerer Betragsfehler', 1.17, 1.15, 'Tage'),
         metric('Restzeit-Bias in Suffixprobe', .76, -.28, 'Tage', 'target', truth=0)],
        ids=(REAL+'_zdsvtd', REAL+'_zdms'), design='Zusätzliches Meilenstein-Feintraining; gemeinsamer Prüfstand',
        limitation='Kein Onlinevergleich; die Lage von Events und deren Wirkung auf eine Entscheidung sind verschiedene Ziele. '+single,
        source_note='27.11., 10:15; ZDMS-Pilot')

    add('M19', 'Statik-Abbildung nur über Event-Verlust trainieren (sw0)', 'Conformance',
        'Option-Netze, besonders fallattributabhängige Übergänge', 'Option-Learner ol300', 'Statik-Eventgradient sw0',
        'Simulator-v3-Bank-Log; online F, 12 × 200, 300 Ziehungen', 'Geholfen',
        'Beste klar belegte Verbesserung gegenüber dem damaligen Option-Learner bei der Conformance.',
        [metric('Vollständig konform', 72.8, 75.9, '%', 'higher', paired=3.1, se=1.1,
                note='Gepaarter Vorteil und SE in Prozentpunkten; Basis aus gerundeter Vergleichstabelle.')],
        prefixes=('k3x4ol_', 'k3x4sw0_'), design='Gepaarter Online-Vergleich verschiedener Trainingsrezepte',
        limitation='Nicht der kontinuierliche Zeitverlust allein abgetragen: sw0 trainiert eine besondere Statik-Abbildung. Gegen Forest rückwärts 0,5 ± 0,8 pp Rückstand. '+paired_se,
        source_note='24.11., 21:50')

    add('M20', 'Gradienten je Verlust trennen (Hebel b)', 'Conformance',
        'Option-Netze', 'sw0', 'Hebel b / route_gradients',
        'Simulator-v3-Bank-Log; online F, 12 × 200', 'Verschlechtert',
        'Die umfassendere Gradiententrennung verbesserte die Conformance gegenüber sw0 nicht.',
        [metric('Vollständig konform', 75.9, 74.3, '%', 'higher', paired=-1.5, se=.7,
                note='Gepaarter Quellenwert −1,5 pp; gerundete Gesamtmittel ergeben −1,6 pp.')],
        prefixes=('k3x4sw0_', 'k3x4hb_'), design='Gepaarter Vergleich verschiedener Gradientenkonfigurationen',
        limitation=paired_se, source_note='25.11., 20:25')

    add('M21', 'PSP mit Rückwärtsinduktion', 'Conformance',
        'Aufeinander abgestimmte Entscheidungen', 'sw0', 'PSP rückwärts',
        'Simulator-v3-Effekte; online F, 12 × 200', 'Nicht belegt',
        'Einige Wahlen liegen näher am Optimum; der gesamte Conformance-Anteil steigt nicht.',
        [metric('Vollständig konform', 75.9, 74.7, '%', 'higher', paired=-1.2, se=1.1),
         metric('Alignment-Abweichungen je Fall', .522, .520, 'Abweichungen')],
        prefixes=('k3x4sw0_', 'k3x4rw_'), design='Gepaarter Vergleich der Modell-/Trainingspakete',
        limitation='Nicht mit der anderen Modellfamilie Causal Forest rückwärts verwechseln. '+paired_se,
        source_note='25.11., 22:35')

    add('M22', 'Suffix-Verlust zusätzlich auf sw0-Option-Netzen', 'Conformance / Durchlaufzeit',
        'Dieselbe Modellhülle mit zwei Bewertungszielen', 'sw0', 'sw0sv',
        'Simulator-v3-Bank-Log; online F, 12 × 200, je Ziel eigene Policy', 'Teilweise geholfen',
        'Zeitbewertung verbessert sich; Conformance bleibt auf hohem Niveau, ohne klaren Zusatzgewinn.',
        [metric('Conformance-Policy: vollständig konform', 75.9, 76.8, '%', 'higher', paired=.9, se=.9),
         metric('DLZ-Policy: mittlere Durchlaufzeit', 21.85, 20.89, 'Tage', paired=.96, se=.41),
         metric('DLZ-Policy: vollständig konform', 38.1, 50.8, '%', 'higher')],
        prefixes=('k3x4sw0_', 'k3x4sw0sv_'), design='Gepaarte Onlinevergleiche; Trainingszusatz bei sonstigem sw0-Rezept',
        limitation='Zielabhängige Policys nicht zu einem einzigen Ergebnis zusammenziehen. DLZ-Policy gegen Bank −0,44 ± 0,59 Tage Gewinn (nicht klar). '+paired_se,
        source_note='27.11., 01:00')

    add('M23', 'Mehr Epochen bei konstant TF1', 'Zeit / Effekte',
        'Nachlegen: Extra-Angebot minus Senden', 'ZZ-TF1 Epoche 15', 'Warmstart bis Epoche 18',
        'Echter BPIC17; dieselben Testprefixe, freie Suffixe', 'Teilweise geholfen',
        'Mehr Schleifen und Angebote werden erinnert; die Restzeitwirkung bleibt mit falschem Vorzeichen.',
        [metric('Zusätzliche O_Sent', .54, .80, 'Events', 'target', truth=1.06),
         metric('Zusätzliche Phasenschritte', .16, .33, 'Events', 'target', truth=1.11),
         metric('Phasendauer-Effekt', .03, .27, 'Tage', 'target', truth=1.82),
         metric('Restzeit-Effekt', -.32, -.23, 'Tage', 'target', truth=3.30)],
        ids=(REAL, REAL+'_weiter18'), design='Vergleich entlang einer Trainingsfortsetzung',
        sources=(R+'batch_besetzung_20261202/freies_ziehen_weiter_auswertung.md', BF),
        limitation='AdamW-Momente und GradNorm-Gewichte beim Warmstart zurückgesetzt. Fortschritt lässt sich daher nicht allein den drei zusätzlichen Epochen zuschreiben.',
        source_note='03.12., 02:10; danach Epoche 18 → 21 kaum noch Fortschritt')

    add('M24', 'Kleinere Lernrate am Ende: 1e-4 → 1e-5', 'Zeit / Effekte',
        'Nachlegen bei Fortsetzung Epoche 18 → 21', 'A: bis Epoche 21, LR 1e-4', 'B: bis Epoche 21, LR 1e-5',
        'Echter BPIC17; gemeinsame Ausgangsgewichte und Testprefixe', 'Nicht geholfen',
        'Die kleinere Lernrate behebt die fehlende Restzeitwirkung nicht.',
        [metric('Restzeit-Effekt', -.20, -.16, 'Tage', 'target', truth=3.30),
         metric('Zusätzliche O_Sent', .83, .89, 'Events', 'target', truth=1.06)],
        ids=(REAL+'_weiter21_lr1e4', REAL+'_weiter21_lr1e5'), design='Zwei Fortsetzungen desselben Checkpoints; gleiche zusätzliche Trainingsdauer',
        sources=(R+'batch_besetzung_20261202/freies_ziehen_weiter_auswertung.md', BF),
        limitation='Ein Trainingsseed; Modell-Restzeitwirkung SE ungefähr 0,13 Tage, nicht SE der Differenz beider Netze.',
        source_note='03.12., 02:10')

    common_v3 = R+'zeitklassen_20261201/pruefstand_v3_mit_v3zsgk.md'
    add('M25', 'Zwei Decoder + Suffix-/Meilenstein-Verlust in v3', 'Zeit / Effekte',
        'Zehn v3-Effektzellen', 'simv3_basis, gemeinsames ZZ-TF1', 'v3zdms', v3,
        'Teilweise geholfen', 'Das Paket senkt den Fehler der Effektschätzung; Wirkungsgrößen bleiben stark unterschätzt.',
        [metric('Restzeit-Wirkung: mittlerer Betragsfehler', 2.077, 1.836, 'Tage'),
         metric('Vorzeichen richtig', 4, 5, 'von 10', 'higher'),
         metric('Verstöße zwischen Events (Suffixprobe)', .6060360066565987, .4178693021066586, 'je 100 Events')],
        ids=('simv3_s60_zaehler_zeit_tf1', V3+'v3zd', V3+'v3zdms'),
        sources=(R+'pruefstand_v3_20261130/pruefstand_v3_vier_modelle.md', R+'suffixguete_v3_20261130/gueltigkeit_v3.csv'),
        design='Gemeinsame Evaluation mehrerer Trainingspakete', limitation=single+' Mittlere absolute Wirkung v3zdms nur 0,75 statt wahr 2,14 Tage.')

    add('M26', 'Fallmerkmale direkt im Zeitdecoder (time_static)', 'Zeit / Effekte',
        'Zehn v3-Effektzellen', 'v3zdms', 'v3zts', v3, 'Nicht belegt',
        'Mehr direkte Statik verbessert die Richtungen etwas, die Fehlergröße der Wirkungen praktisch nicht.',
        [metric('Restzeit-Wirkung: mittlerer Betragsfehler', 1.836, 1.832, 'Tage'),
         metric('Vorzeichen richtig', 5, 7, 'von 10', 'higher'),
         metric('Lage Restzeit: Betragsfehler', 1.016, 1.280, 'Tage')],
        ids=(V3+'v3zdms', V3+'v3zts'), sources=(R+'zeit_statik_20261130/pruefstand_v3_mit_v3zts.md',),
        design='Gemeinsamer Prüfstand, zusätzliches Warmstart-Training der Statik', limitation=single)

    add('M27', 'T-Learner auf v3zdms', 'Zeit / Effekte',
        'Zehn v3-Effektzellen', 'v3zdms', 'v3ztl', v3, 'Teilweise geholfen',
        'Mehr richtige Richtungen, aber noch kleinere Wirkungsbeträge; mittlerer Fehler kaum besser.',
        [metric('Vorzeichen richtig', 5, 8, 'von 10', 'higher'),
         metric('Restzeit-Wirkung: mittlerer Betragsfehler', 1.836, 1.829, 'Tage'),
         metric('Mittlere absolute Wirkung', .75, .44, 'Tage', 'target', truth=2.14)],
        ids=(V3+'v3zdms', V3+'v3ztl_aktion', V3+'v3ztl_referenz'),
        sources=(R+'t_learner_v3_20261130/pruefstand_v3_mit_v3ztl.md',), design='Armweises Feintraining; gemeinsamer Prüfstand', limitation=single)

    add('M28', 'Höherer Eingabe-Dropout in v3: 0,5 → 0,75', 'Zeit / Effekte / Sequenzgüte',
        'Konzept, Vervollständigung und Nachlegen', 'v3zd, Dropout 0,5', 'v3ze75, Dropout 0,75', v3,
        'Nicht geholfen', 'Mehr Dropout verbessert die kontextabhängigen Effekte hier nicht.',
        [metric('Restzeit-Wirkung: mittlerer Betragsfehler', 2.055, 2.094, 'Tage'),
         metric('Vorzeichen richtig', 6, 5, 'von 10', 'higher'),
         metric('DLS', .389, .378, 'Score', 'higher')],
        ids=(V3+'v3zd', V3+'v3ze75'), sources=(R+'eingabe_dropout_v3_20261201/pruefstand_v3_mit_ed.md', BF),
        design='Gleiches v3zd-Rezept mit verändertem Dropout; ein Trainingsseed',
        limitation='Bei Dropout 0 sind attributabhängige Eventeffekte teilweise deutlicher (M29). Verbesserungen im echten BPIC17 übertragen sich nicht automatisch.',
        source_note='02.12., 08:35; v3-Kontrolle Eingabe-Dropout')

    add('M29', 'Eingabe-Dropout in v3 ausschalten', 'Zeit / Effekte',
        'Konzept ≥ 25k; Prüfung nach Annahme', 'v3zd, Dropout 0,5', 'v3ze0, Dropout 0', v3,
        'Teilweise geholfen', 'Einige attributabhängige Eventkontraste werden deutlicher; die Gesamtwirkung bleibt schwach.',
        [metric('P(Validate) nach Annahme ≥ 25k', .93, .76, 'Wahrscheinlichkeit',
                note='Soll durch den künstlichen Effekt gegenüber der Vergleichsgruppe etwa um 40 % sinken; kein exakter Zielwert dieser Teilgruppe angegeben.'),
         metric('Restzeit-Wirkung: mittlerer Betragsfehler', 2.055, 1.956, 'Tage'),
         metric('Vorzeichen richtig', 6, 5, 'von 10', 'higher')],
        ids=(V3+'v3zd', V3+'v3ze0'), sources=(R+'eingabe_dropout_v3_20261201/pruefstand_v3_mit_ed.md', BF),
        design='Gleiches Rezept mit ausgeschaltetem Dropout; gemeinsamer Prüfstand', limitation=single,
        source_note='02.12., 08:35')

    add('M30', 'Informationsabhängige Schrittgewichte (Hebel 2)', 'Zeit / Conformance / Effekte',
        'Konzept bei Betrag ≥ 11k und zehn Effektzellen', 'v3zdms', 'v3zsg', v3,
        'Teilweise geholfen', 'Kontextabhängige Richtungen und Konzept-Wahlen verbessern sich; online insgesamt kein klarer Conformancegewinn.',
        [metric('Restzeit-Wirkung: mittlerer Betragsfehler', 1.836, 1.789, 'Tage'),
         metric('Vorzeichen richtig', 5, 8, 'von 10', 'higher'),
         metric('Konzept ≥ 11k: Zieloption wählen', 8., 69., '%', 'higher'),
         metric('Online vollständig konform', 73.3, 73.6, '%', 'higher', paired=.3, se=1.1)],
        ids=(V3+'v3zdms', V3+'v3zsg'), sources=(common_v3, BF),
        design='Weiteres Training mit Schrittgewichten; gemeinsamer Prüfstand und gepaarte Online-Seeds',
        limitation='Gute Einzelpunkt-Wahlen können durch Folgeentscheidungen aufgehoben werden. Online sw0sv noch 3,2 ± 1,1 pp besser. '+paired_se,
        source_note='01.12., 19:40')

    add('M31', 'β-NLL = 1 im v3-Zeitdecoder', 'Zeit',
        'Echte Folgepfade und frei zurückgeführte Zeiten', 'v3zd', 'v3zdb1',
        'v3-Bank-Fälle: 1.500 Fälle für TF-Probe; 1.000 Zustände × 50 Ziehungen frei', 'Teilweise geholfen',
        'Die Mittelwerte je Event werden richtiger. Abschneiden negativer Normalziehungen bei null führt frei jedoch zu starkem Zeitüberschuss.',
        [metric('TF: Korrelation der Event-Zeitmittel', .763, .999, 'Korrelation', 'higher'),
         metric('TF: Fehler der gezogenen Pfadsumme', -1.056, 3.442, 'Tage', 'target', truth=0),
         metric('Frei: Restzeit-MAE', 11.045083112720846, 12.530904021266808, 'Tage'),
         metric('Frei: Restzeit-Bias', -.7258510361810607, 5.1785691854010025, 'Tage', 'target', truth=0)],
        ids=(V3+'v3zd', V3+'v3zdb1'),
        sources=(R+'bnll_v3_20261201/zeit_je_event.md', R+'suffixguete_v3_20261130/zeitklassen/suffixguete_v3.csv'),
        design='Gleicher eingefrorener Encoder/Eventdecoder; Zeitdecoder nachtrainiert',
        limitation='TF-Probe benutzt echte Historie und echte Events; ihre Güte ist kein Beleg für richtige freie Effekte. '+single)

    add('M32', 'Zeitklassen im separaten Zeitdecoder', 'Zeit / Sequenzgüte',
        'Zeit pro echtem Event und freie Suffixe', 'v3zd, kontinuierlicher Zeitkopf', 'v3zk, Zeitklassenkopf',
        'Gleiche v3-TF-Probe: 1.500 Bank-Fälle, 30.559 Schritte / 1.460 auswertbare Pfadsummen; frei 1.000 Zustände × 50',
        'Teilweise geholfen', 'Großer Gewinn auf echten Folgepfaden; die freie Restzeit-MAE verbessert sich gegenüber v3zd nicht.',
        [metric('TF: MAE der gezogenen Pfadsumme', 7.013, 4.596, 'Tage'),
         metric('TF: CRPS je Zeitschritt', .377, .242, 'Tage'),
         metric('TF: Abdeckung des 80-%-Intervalls', 97.5, 83.3, '%', 'target', truth=80.),
         metric('Frei: Restzeit-MAE', 11.045083112720846, 11.391468483879772, 'Tage'),
         metric('Frei: mittlere Suffixlänge', 32.72964, 34.25514, 'Events', 'target', truth=32.277)],
        ids=(V3+'v3zd', V3+'v3zdb1', V3+'v3zk'),
        sources=(R+'bnll_v3_20261201/zeit_je_event.md', R+'suffixguete_v3_20261130/zeitklassen/suffixguete_v3.csv'),
        design='Gemeinsame TF-/Freizieh-Proben, unterschiedliche Zeitkopf-Rezepte',
        limitation='Trainingszufallsstrom verändert auch den Eventdecoder; freie Suffixlänge deshalb nicht allein dem Zeitkopf zuschreiben. Keine Statistik über mehrere Trainingsseeds.')

    add('M33', 'Hybrid: v3zd-Eventdecoder mit v3zk-Zeitdecoder', 'Zeit / Sequenzgüte',
        'Frei gezogene v3-Suffixe', 'v3zk', 'Hybrid v3zd-Event / v3zk-Zeit',
        'Gleiche 1.000 Zustände × 50 Ziehungen', 'Geholfen',
        'Der Austausch des Eventdecoders senkt den Restzeit-Bias und korrigiert überlange Suffixe in dieser Probe.',
        [metric('Restzeit-Bias', 1.32, .29, 'Tage', 'target', truth=0),
         metric('Mittlere Suffixlänge', 34.3, 31.8, 'Events', 'target', truth=32.3),
         metric('Restzeit-CRPS', 7.40, 7.28, 'Tage'),
         metric('DLS', .381, .391, 'Score', 'higher')],
        ids=(V3+'v3zd', V3+'v3zk'), sources=(R+'suffixguete_v3_20261130/zeitklassen_hybrid/suffixguete_v3.csv', BF),
        design='Decoder-Austausch ohne neues Training; gleiche Encodergewichte',
        limitation='Ergebnis eines konkreten Decoderpaares; keine allgemeine Überlegenheit von nachträglich separatem Training. Kennzahlen hier aus gerundetem Befund.',
        source_note='02.12., 08:36')

    add('M34', 'Hybrid: v3zsg-Events mit v3zk-Zeitklassen (v3zsgk)', 'Zeit / Effekte',
        'Vor allem spätes Nachlegen und Vervollständigung', 'v3zsg', 'v3zsgk (kein neues Training)',
        v3+'; gleiche 1.000 Zustände × 50 Ziehungen für Suffixgüte', 'Teilweise geholfen',
        'Zeitkalibrierung verbessert sich. Beim Nachlegen wird der späte Effekt richtig, der junge Fallkontext dafür falsch.',
        [metric('Restzeit-Wirkung: mittlerer Betragsfehler', 1.789, 1.729, 'Tage'),
         metric('Lage der Ereigniszeiten: Betragsfehler', 1.442, .646, 'Tage'),
         metric('Nachlegen ≥ 0,84 Tage: geschätzte Zeitwirkung', .12, -1.06, 'Tage', 'target', truth=-1.35),
         metric('Nachlegen < 0,84 Tage: geschätzte Zeitwirkung', .11, -.80, 'Tage', 'target', truth=1.81),
         metric('Frei: Restzeit-MAE', 11.297815486393606, 11.157262749078178, 'Tage')],
        ids=(V3+'v3zsg', V3+'v3zk'),
        sources=(common_v3, R+'suffixguete_v3_20261130/v3zsgk/suffixguete_v3.csv', R+'zeitklassen_20261201/wahlen_dlz_v3zsgk.md', BF),
        design='Gleicher Encoder/Eventdecoder wie v3zsg; Zeitdecoder aus v3zk eingesetzt',
        limitation='Online-Anteil der Entscheidungen wie das DLZ-Ziel sinkt 63,1 → 55,7 %. Bessere Zeitkalibrierung bedeutet nicht automatisch bessere Kontextentscheidungen.',
        source_note='02.12., 08:55')

    # Versionswechsel betrifft die Datenabdeckung; noch kein kontrollierter Lerngeschwindigkeitsvergleich.
    dpath = R+'bpic17_sim_v5_kontext_20261203/'
    add('M35', 'Größere Effektgruppen: v4 → v5', 'Datenabdeckung',
        'Vervollständigung: alte/späte Fälle, Annahme oder Fortsetzen', 'v4, frühere Altersgrenze', 'v5, Gruppe ab einem Tag',
        'Je 60.000 vollständig randomisierte Simulatorfälle; Training 39.001 Fälle', 'Geholfen',
        'Die Trainingsabdeckung der seltenen Effektgruppe steigt stark; schnelleres Lernen ist damit noch nicht nachgewiesen.',
        [metric('Trainingsfälle: späte Gruppe, Annahme', 24, 4341, 'Fälle', 'higher'),
         metric('Trainingsfälle: späte Gruppe, Fortsetzen', 20, 4257, 'Fälle', 'higher'),
         metric('Datensatz: mittlere Durchlaufzeit', 23.406536816107366, 23.312786513704776, 'Tage', 'neutral'),
         metric('Datensatz: Events je Fall', 47.22951666666667, 47.03863333333334, 'Events', 'neutral'),
         metric('Datensatz: Alignment-Abweichungen', 1.4956, 1.5013, 'Abweichungen', 'neutral')],
        ids=('bpic17_sim_v4_kontext_rct60k_zz_tf20_abfall_teil1', 'bpic17_sim_v5_kontext_rct60k_zz_tf20_abfall_teil1', V5),
        sources=(dpath+'vergleich_gruppengroessen.csv', dpath+'vergleich_kennzahlen.csv'),
        design='Vergleich zweier erzeugter Datensätze; veränderte Definition der Effektgruppe',
        limitation='24 → 4.341 und 20 → 4.257 sind keine zusätzlichen IID-Daten zur gleichen unveränderten Gruppe: Gruppengrenze wurde verlegt. Kleine globale KPI-Änderungen sind keine kausale Trainingswirkung.')

    s3 = json.loads((root/(dpath+'tf10_step005/diagnose_ep3_20261204/summary.json')).read_text())
    s6 = json.loads((root/(dpath+'tf10_step005/diagnose_ep6_20261204/summary.json')).read_text())
    v5data = 'v5-RCT 60k; exakt gleiche 520 Prefixe (13 Gruppen × 40), 20 Ziehungen je Option, 19 Effektkontraste'
    v5src = (dpath+'tf10_step005/diagnose_ep3_20261204/summary.json', dpath+'tf10_step005/diagnose_ep6_20261204/summary.json')
    for key, outcome, effect_key, status, conclusion in [
        ('M36', 'Zeit / Kontexteffekte', 'rest_tage', 'Teilweise geholfen',
         'Weitere drei TF1-Epochen verbessern die Zeiteffekte etwas; mehrere Kontraste bleiben falsch oder unsicher.'),
        ('M37', 'Conformance / Kontexteffekte', 'abweichungen', 'Verschlechtert',
         'Weitere drei TF1-Epochen verschlechtern in derselben Probe die Conformance-Effektschätzung.')]:
        a,b = s3['effects'][effect_key],s6['effects'][effect_key]
        unit = 'Tage' if effect_key == 'rest_tage' else 'Alignment-Abweichungen'
        add(key, 'Mehr Epochen im aktuellen v5-Lauf: 3 → 6, TF weiterhin 1', outcome,
            'Aktionseffekte und Unterschiede zwischen Fallkontexten', 'Checkpoint Epoche 3', 'Checkpoint Epoche 6',
            v5data, status, conclusion,
            [metric('MAE der 19 Effektschätzungen', a['mae'], b['mae'], unit),
             metric('Effektvorzeichen richtig', a['same_direction'], b['same_direction'], 'von 19', 'higher'),
             metric('Richtung klarer Kontextinteraktionen richtig', a['context_same_direction'], b['context_same_direction'],
                    'von '+str(a['clear_context_interactions']), 'higher'),
             metric('Beidseits klar, Richtung richtig (unter klaren RCT-Effekten)', a['both_clear_same_direction'], b['both_clear_same_direction'], 'von '+str(a['rct_clear']), 'higher')],
            ids=(V5,), sources=v5src, design='Gleiche eingefrorene Prüfgruppe und Zufallszahlen; zwei Checkpoints einer Trainingskurve',
            limitation='Kein Vergleich verschiedener TF-Pläne: beide Checkpoints TF1. „Klar“ = |Effekt| > 1,96 × SE, ohne Mehrfachtestkorrektur. SE erfasst Prefix-/Ziehungsrauschen, nicht Trainingsseeds.')

    import csv
    with (root/(dpath+'tf10_step005/diagnose_ep6_20261204/vergleich_ep3_ep6_kennzahlen.csv')).open() as f:
        vals = list(csv.DictReader(f))
    add('M38', 'Mehr Epochen im aktuellen v5-Lauf: Gültigkeit', 'Sequenzgüte',
        'Alle geprüften Aktionen, insgesamt 23.200 Suffixe je Checkpoint', 'Epoche 3', 'Epoche 6',
        v5data, 'Teilweise geholfen',
        'Lifecycle-Wechsel werden seltener ungültig; direkte Übergangsfehler bleiben ungefähr gleich.',
        [metric(x['Kennzahl'], float(x['Epoche 3']), float(x['Epoche 6']),
                'je 100 Events' if i < 2 else '%') for i,x in enumerate(vals[:4])],
        ids=(V5,), sources=(dpath+'tf10_step005/diagnose_ep6_20261204/vergleich_ep3_ep6_kennzahlen.csv',),
        design='Dieselbe Prüfgruppe, zwei Checkpoints einer Trainingskurve',
        limitation='Seltene/nie beobachtete Übergänge gelten in dieser Diagnose als unbekannt. Das ist von Alignment-Conformance zu unterscheiden; kein Prozessnetz als harte Ziehmaske verwendet.')

    add('M39', 'Mehr Epochen im aktuellen v5-Lauf: Zeitkalibrierung', 'Zeit',
        'Nur beobachtete Aktionen, gleicher Wahrheitsbezug', 'Epoche 3', 'Epoche 6', v5data,
        'Verschlechtert', 'Trotz etwas besserer Kontexteffekte driftet das mittlere Restzeitniveau weiter nach oben.',
        [metric('Mittlere prognostizierte Restzeit', s3['validity'][0]['remaining_days'], s6['validity'][0]['remaining_days'],
                'Tage', 'target', truth=s6['validity'][1]['remaining_days'])],
        ids=(V5,), sources=v5src, design='Gleiche beobachtete Aktionen und Prefixe; deskriptive Checkpointdifferenz',
        limitation='Der Wahrheitsmittelwert gehört zu den beobachteten Aktionen. Die Mittelwerte über alle alternativen Aktionen haben eine andere Mischung.')

    # Nur dokumentierte Diagnosen / fehlende kontrollierte Nachweise aufführen.
    add('M40', 'TF-Plan 10 Epochen 1, danach −0,05', 'Zeit / Conformance',
        'Aktueller v5-Lauf', 'Früherer Plan: 20 Epochen 1, danach −0,02', 'Aktueller Plan: 10 Epochen 1, danach −0,05',
        'v5-RCT 60k; vorhandene Effektprüfung bisher Epoche 3 und 6', 'Nicht belegt',
        'Für die Wahl zwischen diesen beiden Plänen liegt noch kein vergleichbarer Effekt-/Online-Endstand vor.', [],
        ids=('bpic17_sim_v5_kontext_rct60k_zz_tf20_abfall_teil1', V5),
        sources=(dpath+'tf10_step005/diagnose_ep6_20261204/summary.json', 'prescriptive/data/bpic17_sim_v5_kontext_rct60k_tf10_005.sh'),
        design='Keine fertige, kontrollierte Planablation',
        limitation='Die bessere Zeit-Effektschätzung von Epoche 3 → 6 darf nicht dem späteren TF-Abfall zugeschrieben werden: TF ist in beiden Epochen 1.')

    add('M41', 'v3-Datenmenge vergleichen: x4 versus x2', 'Zeit / Conformance',
        'Datenmenge ohne neue Modellidee', 'v3-x4, ungefähr 128k Bank-Fälle', 'v3-x2, ungefähr 64k Bank-Fälle',
        'Zwei v3-Bank-Datensätze; Basisrezepte im Modellregister', 'Nicht belegt',
        'Die Datenmengen sind dokumentiert; ein belastbarer gleicher Endstandsvergleich zur isolierten Datenmengenwirkung ist nicht zugeordnet.', [],
        ids=('simv3_s60_zaehler_zeit_tf1', 'simv3x2_s60_zaehler_zeit_tf1'),
        sources=('prescriptive/data/bpic17_psp_v3_basis_x2.sh', BF),
        design='Trainingsversuche vorhanden, kein zugeordneter kontrollierter Wirkungsnachweis',
        limitation='x4/x2 bezeichnen erzeugte Bank-Log-Mengen; Fallzahl allein belegt weder bessere Effekte noch schnellere Konvergenz.')

    add('M42', 'L2-Regularisierung ausschalten', 'Zeit / Effekte',
        'ZZ-TF1-Fortsetzung ab Epoche 3', 'L2-Kontrolle', 'L2 null',
        'Echter BPIC17; zwei dokumentierte Warmstartversuche', 'Nicht belegt',
        'Kein belastbarer quantitativer Maßnahmenvergleich in den hier zugeordneten Ergebnisquellen.', [],
        ids=(REAL+'_ep3_l2kontrolle', REAL+'_ep3_l2null'),
        sources=(R+'l2_test_20261202/begleiter_l2.py',), design='Versuche dokumentiert; kein zugeordneter fertiger Wirkungsnachweis',
        limitation='Keine Verbesserung aus niedrigeren Trainingsverlusten oder allein aus der Existenz von Checkpoints ableiten.')

    add('M43', 'Ausgleich der Optionen / neue Schrittgewichte (Hebel 3)', 'Zeit / Conformance / Effekte',
        'Unterrepräsentierte Effektgruppen im v3-Training', 'v3zsg', 'v3zsgb und Kontrolle v3zsgc',
        'v3-Bank-Log; Warmstart-Konfigurationen im Register', 'Nicht belegt',
        'Die Versuche sind erfasst; ein direkt vergleichbarer Effekt-/Online-Nachweis ist hier nicht zugeordnet.', [],
        ids=(V3+'v3zsg', V3+'v3zsgb', V3+'v3zsgc'), sources=(BF,),
        design='Dokumentierte Maßnahmen, keine zugeordnete kontrollierte Ergebniszeile',
        limitation='Eine größere Trainingsgewichtung zählt nicht als mehr unabhängige Fälle.',
        source_note='02.12., 09:50 / 09:30')

    add('M44', 'Causal Forest mit Rückwärtsinduktion', 'Conformance',
        'Abgestimmte Folgeentscheidungen, besonders Leads und Konzept', 'Einfacher Causal Forest', 'Vier stufenweise trainierte Forests rückwärts',
        'Simulator v3; pro Stufe randomisierte Entscheidungen, spätere Punkte mit ihrem Forest; online F, 12 Seeds × 200',
        'Geholfen', 'Die Abstimmung der Folgeentscheidungen steigert die Online-Conformance deutlich gegenüber dem einfachen Forest.',
        [metric('Vollständig konform', 71.6, 76.4, '%', 'higher', paired=4.8, se=1.1),
         metric('Alignment-Abweichungen je Fall', .595, .536, 'Abweichungen'),
         metric('Entscheidung wie beste Kombination', 62., 84., '%', 'higher')],
        ids=('cate_model_cf_konformanz_simv3', 'cate_model_cf_konformanz_rw_konzept',
             'cate_model_cf_konformanz_rw_leads', 'cate_model_cf_konformanz_rw_nachlegen', 'cate_model_cf_konformanz_rw_nachv'),
        sources=(BF, R+'rollout_cf_20261123/forest_wahlen.md'),
        design='Gepaarter Online-Vergleich; Paket aus stufenweiser Datenerzeugung und Rückwärtsinduktion',
        limitation='Zusätzliche Simulator-Trainingsdaten pro Stufe; kein isolierter Vergleich allein des Lernalgorithmus. Nicht mit PSP-Rückwärtsinduktion verwechseln. '+paired_se,
        source_note='24.11., 12:00')

    add('M45', 'Training auf Simulator-RCT statt echtem BPIC17', 'Durchlaufzeit',
        'T-Learner, besonders Nachlegen', 'T-Learner auf echtem BPIC17', 'Gleiche Bauart auf älterem Simulator-RCT', f12,
        'Geholfen', 'RCT-Training verbessert in diesem Simulator die Entscheidungen, besonders beim Nachlegen.',
        [metric('Gewinn gegen Bank', 1.52, 1.98, 'Tage', 'higher', paired=.47, se=.21),
         metric('Nachlegen: Abweichung von Regel', 39., 19., '%')],
        ids=(REAL+'_t_aktion', REAL+'_t_referenz', 'rct_zaehler_zeit_tf1',
             'rct_zaehler_zeit_tf1_t_aktion', 'rct_zaehler_zeit_tf1_t_referenz'),
        sources=(BF, R+'modellvergleich_20261116/f_zwoelf_auswertung.md'),
        design='Gepaarte Online-Auswertung zweier Trainingsdaten-/Trainingspakete',
        limitation='Training und Prüfung im gleichen Simulator: optimistische Obergrenze, kein Nachweis für reale Prozesse. Älteres RCT, nicht der aktuelle v4/v5-60k-Lauf. Gerundete Mittel ergeben +0,46 statt gepaart +0,47. '+paired_se,
        source_note='19.11., 17:55')

    # Derselbe Prüfstand nach dem ersten TF-Abfall; nur nach abgeschlossener Messung.
    ep12_path=dpath+'tf10_step005/diagnose_ep12_20261205/summary.json'
    if (root/ep12_path).exists():
        s12=json.loads((root/ep12_path).read_text())
        assert s12['checkpoint']['epoch']==12
        assert s12['design']==s6['design'] and s12['script_sha256']==s6['script_sha256']
        new_sources=(dpath+'tf10_step005/diagnose_ep6_20261204/summary.json',ep12_path,
                     dpath+'tf10_step005/diagnose_ep12_20261205/vergleich_ep3_ep6_ep12.html')
        for key,label,name,unit in [('M46','Zeit / Kontexteffekte','rest_tage','Tage'),
                                    ('M47','Conformance / Kontexteffekte','abweichungen','Alignment-Abweichungen')]:
            a,b=s6['effects'][name],s12['effects'][name]
            change=100*(b['mae']/a['mae']-1)
            status='Teilweise geholfen' if b['mae']<a['mae'] else 'Verschlechtert'
            add(key,'Weitertraining plus TF-Abfall: Epoche 6 → 12',label,
                'Aktionskontraste und Unterschiede zwischen Kontextgruppen',
                'Epoche 6, TF 1,00','Epoche 12, TF 0,90',v5data,status,
                f"Effekt-MAE {change:+.1f} %. Richtige Aktionsrichtungen {a['same_direction']} → {b['same_direction']} von 19; "
                f"richtige klare Kontextinteraktionen {a['context_same_direction']} → {b['context_same_direction']} von {a['clear_context_interactions']}.",
                [metric('MAE der 19 Effektschätzungen',a['mae'],b['mae'],unit),
                 metric('Effektvorzeichen richtig',a['same_direction'],b['same_direction'],'von 19','higher'),
                 metric('Richtung klarer Kontextinteraktionen richtig',a['context_same_direction'],b['context_same_direction'],
                        'von '+str(a['clear_context_interactions']),'higher'),
                 metric('Beidseits klar, Richtung richtig (unter klaren RCT-Effekten)',a['both_clear_same_direction'],
                        b['both_clear_same_direction'],'von '+str(a['rct_clear']),'higher')],
                ids=(V5,),sources=new_sources,design='Gleiche Prüfgruppe, Zufallszahlen und Prüfcode; zwei Checkpoints einer Trainingskurve',
                limitation='Mehr Epochen und verändertes Teacher Forcing treten gemeinsam auf; keine isolierte TF-Wirkung. „Klar“ = |Effekt| > 1,96 × SE ohne Mehrfachtestkorrektur. Keine Unsicherheit über Trainingsseeds.')
        a,b=s6['validity'][2],s12['validity'][2]
        metrics_valid=[metric(title,a[field],b[field],unit) for title,field,unit in [
            ('Unbekannte direkte Übergänge','bad_between_per100_events','je 100 Events'),
            ('Unbekannte Lifecycle-Wechsel','bad_within_per100_events','je 100 Events'),
            ('Suffixe mit mindestens einem Übergangsfehler','suffixes_with_bad_pct','%'),
            ('Suffixe ohne fachlichen Abschluss','missing_business_end_pct','%')]]
        add('M48','Weitertraining plus TF-Abfall: Gültigkeit nach Epoche 12','Sequenzgüte',
            'Alle Aktionen, 23.200 Suffixe je Checkpoint','Epoche 6, TF 1,00','Epoche 12, TF 0,90',v5data,
            'Teilweise geholfen' if any(m['Nachher']<m['Vorher'] for m in metrics_valid) else 'Verschlechtert',
            'Die einzelnen Fehlerarten und Abschlussraten werden getrennt ausgewiesen; dies ist keine Alignment-Conformance-Messung.',
            metrics_valid,ids=(V5,),sources=new_sources,
            design='Bytegleiche Prüfgruppe und gleicher Prüfcode; Veränderung entlang einer Trainingskurve',
            limitation='Unbekannte Übergänge gegenüber dem Trainingsteil sind keine formal verbotenen Übergänge. Weitertraining und TF-Abfall nicht getrennt untersucht.')
        a,b=s6['validity'][0],s12['validity'][0]
        ref=s6['validity'][1]
        calibration=[metric(title,a[field],b[field],unit,'target',truth=ref[field]) for title,field,unit in [
            ('Mittlere Restzeit bei beobachteter Aktion','remaining_days','Tage'),
            ('Mittlere Alignment-Abweichungen bei beobachteter Aktion','conformance_deviations','Abweichungen')]]
        add('M49','Weitertraining plus TF-Abfall: Kalibrierung nach Epoche 12','Zeit / Conformance',
            'Nur beobachtete Aktionen, gleicher Wahrheitsbezug','Epoche 6, TF 1,00','Epoche 12, TF 0,90',v5data,
            'Teilweise geholfen' if any(m['Betragsfehler_nachher']<m['Betragsfehler_vorher'] for m in calibration) else 'Verschlechtert',
            'Die absoluten Prognosen werden mit der RCT-Referenz derselben Prefixe und beobachteten Aktionen verglichen.',
            calibration,ids=(V5,),sources=new_sources,
            design='Gleiche Fälle und beobachtete Aktionen; deskriptive Checkpointdifferenz',
            limitation='Korrektes mittleres Zeit-/Conformance-Niveau und korrekte Unterschiede zwischen Aktionen sind verschiedene Lernziele. Kein Online-Policy-Gewinn gemessen.')

    # Links zu Basismodellen sind ausdrücklich Kontext, nicht nur Gewinnerlabels.
    for r in runs:
        evidence = [e for e in records if r['id'] in e['Lauf_IDs']]
        r['measure_evidence_ids'] = [e['ID'] for e in evidence]
        r['measure_evidence_summary'] = '; '.join(
            f"{e['ID']} {e['Bewertung']}: {e['Maßnahme']}" for e in evidence
        ) or 'Kein belastbarer Maßnahmenvergleich zugeordnet; nicht automatisch erfolglos.'
    for e in records:
        if not e['Lauf_IDs']:
            raise ValueError('Maßnahme ohne Laufzuordnung: '+e['ID'])
        for src in e['Quellen']:
            if not (root/src).exists():
                raise FileNotFoundError(src)
    return records


def effect_metric_rows(records):
    return [{'ID': e['ID'], 'Maßnahme': e['Maßnahme'], 'Bewertung': e['Bewertung'],
             'Ziel': e['Ziel'], 'Wo': e['Wo'], 'Basis': e['Basis'], 'Variante': e['Variante'],
             **m, 'Datensatz_und_Prüfung': e['Datensatz_und_Prüfung'],
             'Vergleichsart': e['Vergleichsart'], 'Grenzen': e['Grenzen'],
             'Quellen': e['Quellen'], 'Fundstelle': e['Fundstelle']}
            for e in records for m in e['Kennzahlen']]
