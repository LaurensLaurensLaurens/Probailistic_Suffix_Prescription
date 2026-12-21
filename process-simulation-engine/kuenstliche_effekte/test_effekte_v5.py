"""Größere Gruppen bei gleichem Restprofil und begrenzter Änderung der Abweichungsarten."""
import copy
import unittest

import kuenstliche_effekte as ke
from kuenstliche_effekte import test_effekte_v4 as v4_tests


POINT = "annehmen_nach_vervollstaendigung"


class V5KontextTest(v4_tests.KontextEffekteTest):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.effekte = ke.laden(ke.HERE / "effekte_v5.yaml")
        cls.kontexte += [(attrs, duration) for attrs, _ in cls.kontexte[:48] for duration in (0.999999, 1, 1.000001)]

    def test_nur_der_seltene_punkt_ist_veraendert(self):
        old = copy.deepcopy(ke.laden(ke.HERE / "effekte_v4.yaml")["punkte"])
        new = copy.deepcopy(self.effekte["punkte"])
        self.assertNotEqual(old.pop(POINT), new.pop(POINT))
        self.assertEqual(old, new)

    def test_grenze_vor_der_wahl_und_abweichungsart(self):
        attrs = {"case:LoanGoal": "Car"}
        accept = "A_Accepted|complete"
        resume = "W_Complete application|resume"
        self.assertGreater(ke.delay_days(self.effekte, POINT, accept, attrs, 0.999999),
                           ke.delay_days(self.effekte, POINT, resume, attrs, 0.999999))
        for goal in ("Car", "Home improvement", None):
            attrs["case:LoanGoal"] = goal
            self.assertLess(ke.delay_days(self.effekte, POINT, accept, attrs, 1),
                            ke.delay_days(self.effekte, POINT, resume, attrs, 1))
            rules = ke.abweichung_regeln(self.effekte, POINT, accept, attrs, 1)
            self.assertEqual(rules[0]["abweichung"], {"art": "doppeln", "aktivitaet": "A_Complete", "anteil": 0.35})
            self.assertEqual(ke.abweichung_regeln(self.effekte, POINT, resume, attrs, 1), [])


if __name__ == "__main__":
    unittest.main()
