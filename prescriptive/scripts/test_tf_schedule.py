"""Grenzen des TF-Plans und Fortsetzung über Gesamtepochen, ohne Modelltraining."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "probabilistic_suffix_prediction_U-ED-LSTM/src"))
from trainer.trainer import teacher_forcing_with_hold


class TeacherForcingPlanTest(unittest.TestCase):
    def test_zehn_epochen_halten_schritt_null_komma_null_fuenf(self):
        plan = [teacher_forcing_with_hold(e, 0.05, 10) for e in range(1, 41)]
        self.assertEqual(plan[:10], [1.0] * 10)
        for epoch, expected in ((11, 0.95), (20, 0.5), (29, 0.05), (30, 0), (40, 0)):
            self.assertAlmostEqual(plan[epoch - 1], expected)
        self.assertTrue(all(a >= b for a, b in zip(plan, plan[1:])))
        for offset in (9, 10, 11, 20, 29):
            resumed = [teacher_forcing_with_hold(offset + e + 1, 0.05, 10) for e in range(30 - offset)]
            self.assertEqual(resumed, plan[offset:30])

    def test_zwanzig_epochen_halten_dann_bis_null(self):
        plan = [teacher_forcing_with_hold(e, 0.02, 20) for e in range(1, 81)]
        self.assertEqual(plan[:20], [1.0] * 20)
        for epoch, expected in ((21, 0.98), (30, 0.8), (69, 0.02), (70, 0), (80, 0)):
            self.assertAlmostEqual(plan[epoch - 1], expected)
        self.assertTrue(all(a >= b for a, b in zip(plan, plan[1:])))

    def test_alter_plan_bleibt_unveraendert(self):
        for epoch in range(1, 80):
            self.assertEqual(teacher_forcing_with_hold(epoch, 0.02), max(0, 1 - (epoch - 1) * 0.02))

    def test_fortsetzung_zaehlt_die_gesamtepoche(self):
        uninterrupted = [teacher_forcing_with_hold(e, 0.02, 20) for e in range(1, 71)]
        for offset in (15, 20, 33, 69):
            resumed = [teacher_forcing_with_hold(offset + local + 1, 0.02, 20) for local in range(70 - offset)]
            self.assertEqual(resumed, uninterrupted[offset:])

    def test_untergrenze_und_ungueltige_plaene(self):
        self.assertEqual(teacher_forcing_with_hold(100, 0.02, 20, minimum=0.1), 0.1)
        for args in ((0, 0.02, 20), (1, -0.02, 20), (1, 0.02, 0)):
            with self.assertRaises(ValueError):
                teacher_forcing_with_hold(*args)


if __name__ == "__main__":
    unittest.main()
