"""Mechanik und Kontextwechsel von v4, ohne Training oder großen Simulatorlauf.

Im Engine-Ordner: .venv/bin/python -m unittest kuenstliche_effekte.test_effekte_v4 -v
Realer Simulator einschließlich Alignments: .venv/bin/python -m kuenstliche_effekte.probe_v4 --cases 120
"""
import copy
from datetime import timedelta
import itertools
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import yaml

import interventions
import kuenstliche_effekte as ke
from simulation.case_engine_lifecycle_aware import Case, CaseEngine, to_datetime


PROJECT = Path(__file__).resolve().parents[2]
CATALOG = PROJECT / "prescriptive/data/catalog_effekte_v4.yaml"
V4 = ke.HERE / "effekte_v4.yaml"


class KontextEffekteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.effekte = ke.laden(V4)
        cls.kontexte = [({"case:RequestedAmount": betrag, "case:LoanGoal": ziel, "case:ApplicationType": typ}, dauer)
                        for betrag, ziel, typ, dauer in itertools.product(
                            (0, 10999, 11000, 25000), ("Car", "Existing loan takeover", "Home improvement", None),
                            ("New credit", "Limit raise", None), (0, 1.7099, 1.71, 6.9999, 7, 30))]

    def test_jede_option_hat_eindeutigen_kontext_und_keine_wiederholung(self):
        # Auch Grenzwerte und unbekannte Kategorien sind abgedeckt; keine versehentliche Addition überlappender Gruppen.
        for punkt, optionen in self.effekte["punkte"].items():
            for option, regeln in optionen.items():
                for attrs, dauer in self.kontexte:
                    with self.subTest(punkt=punkt, option=option, attrs=attrs, dauer=dauer):
                        self.assertEqual(sum(ke.trifft_zu(r, attrs, dauer) for r in regeln), 1)
                        self.assertEqual(ke.delay_days(self.effekte, punkt, option, attrs, dauer, besuch=2), 0)
                        self.assertEqual(ke.abweichung_regeln(self.effekte, punkt, option, attrs, dauer, besuch=2), [])
                        self.assertEqual(ke.ablauf_regeln(self.effekte, punkt, option, attrs, dauer, besuch=2), [])

    def test_zeit_und_risiko_rangfolge_wechseln_an_jedem_punkt(self):
        # Prüft den gewünschten Kontextwechsel, ohne die einzelnen YAML-Zahlen in den Test zu kopieren.
        for punkt, optionen in self.effekte["punkte"].items():
            schnellste, risikoaermste = set(), set()
            for attrs, dauer in self.kontexte:
                zeit = {o: ke.delay_days(self.effekte, punkt, o, attrs, dauer) for o in optionen}
                risiko = {o: sum(r["abweichung"].get("anteil", 1) for r in
                                ke.abweichung_regeln(self.effekte, punkt, o, attrs, dauer)) for o in optionen}
                schnellste.add(tuple(o for o, v in zeit.items() if v == min(zeit.values())))
                risikoaermste.add(tuple(o for o, v in risiko.items() if v == min(risiko.values())))
            with self.subTest(punkt=punkt):
                self.assertGreater(len(schnellste), 1)
                self.assertGreater(len(risikoaermste), 1)

    def test_katalog_deckt_die_aktuellen_prozesspunkte_ab(self):
        aktuell = yaml.safe_load((PROJECT / "prescriptive/catalog.yaml").read_text())["bpic17"]
        profil = yaml.safe_load(CATALOG.read_text())["bpic17"]
        prozesspunkte = {p["name"] for p in aktuell["interventionen"] if p["art"] == "control_flow"}
        self.assertLessEqual(prozesspunkte, self.effekte["punkte"].keys())
        self.assertEqual({p["name"] for p in profil["interventionen"]}, self.effekte["punkte"].keys())
        self.assertEqual(profil["lauf"]["mitarbeiterwahl"], [])
        with patch.object(interventions, "CANDIDATES_FILE", str(CATALOG)):
            interventions._catalog.cache_clear()
            interventions._from_catalog.cache_clear()
            try:
                points = interventions.choice_points("bpic17")
                self.assertEqual(len(points), 5)
                gemeinsam = next(p for p in points if p.activity == "O_Created")
                self.assertEqual(len(gemeinsam.options), 3)
                for option in gemeinsam.options:
                    token = interventions.option_token(option)
                    erwartete = next(self.effekte["punkte"][p][token] for p in gemeinsam.name.split("+")
                                     if token in self.effekte["punkte"][p])
                    self.assertEqual(ke.regeln_fuer(self.effekte, gemeinsam.name, token), erwartete)
            finally:
                interventions._catalog.cache_clear()
                interventions._from_catalog.cache_clear()

    def test_gemeinsamer_versand_zaehlt_einmal_und_exakte_regel_hat_vorrang(self):
        punkt = "channel+angebot_nachlegen"
        option = "O_Sent (mail and online)|complete"
        attrs = {"case:RequestedAmount": 5000}
        self.assertEqual(ke.delay_days(self.effekte, punkt, option, attrs, 0),
                         ke.delay_days(self.effekte, "channel", option, attrs, 0))
        self.assertEqual(len(ke.abweichung_regeln(self.effekte, punkt, option, attrs, 0)), 1)
        effekte = copy.deepcopy(self.effekte)
        effekte["punkte"][punkt] = {option: [{"tage": 0.125}]}
        self.assertEqual(ke.delay_days(effekte, punkt, option, attrs, 0), 0.125)
        self.assertEqual(ke.regeln_fuer(effekte, punkt, "O_Create Offer|complete"), [])

    def test_v1_bis_v3_bleiben_ladbar_und_zeitregeln_erhalten(self):
        for version in (1, 2, 3):
            effekte = ke.laden(ke.HERE / f"effekte_v{version}.yaml")
            self.assertEqual(ke.delay_days(effekte, "handle_leads", "W_Handle leads|start",
                                          {"case:RequestedAmount": 5000}, 0), -2.4)
            self.assertNotIn("kontextzeit", effekte)


class EngineEffekteTest(unittest.TestCase):
    def engine_und_fall(self, effekte=None):
        # Echte _happen-/Protokoll-/Scheduling-Methoden, kontrollierter Fortgang statt geladenem LSTM.
        engine = ke.EffectEngine.__new__(ke.EffectEngine)
        engine.effekte = copy.deepcopy(effekte or ke.laden(V4))
        engine.seed, engine.effect_log, engine._advancing = 7, [], None
        tokens = ["O_Created|complete", "O_Sent (mail and online)|complete", "O_Sent (online only)|complete",
                  "O_Create Offer|complete", "A_Complete|complete", "W_Validate application|start"]
        engine._tokens = [tuple(t.split("|")) for t in tokens]
        engine.model = SimpleNamespace(encoder=SimpleNamespace(token_to_id={t: i for i, t in enumerate(tokens)},
                                                               dynamic_attributes_activity=None))
        engine.system_user, engine.work_item_prefix = "User_1", "W_"
        engine.queue, engine._sequence = [], itertools.count()
        point = interventions.ChoicePoint("channel+angebot_nachlegen", "control_flow", "O_Created", "complete",
                                          tuple(tokens[1:4]))
        engine.set_policy(None, [point])
        prefix = [{"concept:name": "A_Create Application", "lifecycle:transition": "complete", "time:timestamp": to_datetime(0)},
                  {"concept:name": "O_Created", "lifecycle:transition": "complete", "time:timestamp": to_datetime(ke.DAY)}]
        case = Case("Application_0", {"case:RequestedAmount": 5000}, None, {}, last_token=0,
                    last_time=ke.DAY, prefix=prefix, n_events=2)
        case.effekt_rng = SimpleNamespace(random=lambda: 0.0)  # jede konfigurierte Abweichung ziehen
        engine.events = list(prefix)
        return engine, case

    def test_kontext_vor_wahl_und_tatsaechliche_protokollabweichung(self):
        engine, case = self.engine_und_fall()
        # Die Aktion tritt erst NACH der 1,71-Tage-Grenze ein; die Wahl erfolgte davor.
        with patch.object(CaseEngine, "_advance"):
            engine._happen(case, 1, 2 * ke.DAY)
            self.assertEqual(engine.effect_log[0]["regeln"], ["versand_klein_jung_mail"])
            self.assertEqual(engine.effect_log[0]["dauer_tage"], 1)
            self.assertLess(engine.effect_log[0]["tage"], 0)
            engine._happen(case, 4, 3 * ke.DAY)
        self.assertEqual(sum(e["concept:name"] == "A_Complete" for e in engine.events), 2)
        self.assertEqual(engine.effect_log[0]["abweichung_angewandt"], 1)
        self.assertEqual(engine.events[-1]["time:timestamp"] - engine.events[-2]["time:timestamp"],
                         timedelta(milliseconds=1))

    def test_beschleunigung_haelt_mindestspalt_ein_und_protokolliert_rest(self):
        engine, case = self.engine_und_fall()
        with patch.object(CaseEngine, "_advance"):
            engine._happen(case, 1, 2 * ke.DAY)
        case.last_time = 2 * ke.DAY
        case.pending = (5, 3 * ke.DAY)
        engine._advancing = case
        engine._schedule(3 * ke.DAY, ke.EVENT, case.case_id)
        satz = engine.effect_log[0]
        self.assertAlmostEqual(case.pending[1] - case.last_time, ke.MIN_SPALT)
        self.assertAlmostEqual(satz["tage"], satz["angewandt_tage"] + satz["rest_tage"])
        self.assertLess(satz["rest_tage"], 0)
        self.assertEqual(engine.queue[0][0], case.pending[1])

    def test_alte_konfiguration_nutzt_weiter_optionszeit(self):
        effekte = ke.laden(V4)
        del effekte["kontextzeit"]
        engine, case = self.engine_und_fall(effekte)
        with patch.object(CaseEngine, "_advance"):
            engine._happen(case, 1, 2 * ke.DAY)
        self.assertEqual(engine.effect_log[0]["regeln"], ["versand_alt_mail"])
        self.assertEqual(engine.effect_log[0]["dauer_tage"], 2)


if __name__ == "__main__":
    unittest.main()
