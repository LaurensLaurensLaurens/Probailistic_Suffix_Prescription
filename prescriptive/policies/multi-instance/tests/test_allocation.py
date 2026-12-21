"""
Abnahmetests der Spezifikation v2.2, soweit sie Karte und BILP betreffen (T01-T09, T13, T14, Zusatztests), ohne Modell und Simulator.
Aufruf aus multi-instance/:  ../../../process-simulation-engine/.venv/bin/python -m unittest discover -s tests -v
"""
import itertools
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from batch_allocation import bilp
from batch_allocation.config import Config, load_config
from batch_allocation.contracts import FORECAST, REQUESTED, RUNNING, Binding, CaseForecast, CaseState, DemandItem, Request
from batch_allocation.demand import aggregate
from batch_allocation.rates import load_rates, synthetic_rates
from batch_allocation.sessions import observed, parse

H = 3600.0


def item(case, activity, start, end, hours, eligible=(), kind=FORECAST, fixed=None, occurrence=1):
    return DemandItem((case, activity, occurrence), kind, 100, start, end, hours, fixed_resource=fixed, eligible=list(eligible))


def events(*pairs):
    return [(label, hour * H) for label, hour in pairs]


def forecast(samples, degraded=False):
    return CaseForecast("C1", samples, degraded=degraded)


CASE = CaseState("C1", ({},), 0.0, {})
CONFIG = Config()


class Sessions(unittest.TestCase):
    def test_t04_suspend_und_resume_sind_zwei_bindungen(self):
        result = parse(events(("W_V|start", 10), ("O_Create Offer|complete", 10.5), ("W_V|suspend", 11), ("W_V|resume", 13), ("W_V|complete", 15)), False, {}, {}, 10)
        self.assertEqual([(s.occurrence, s.start / H, s.end / H) for s in result], [(1, 10, 11), (2, 13, 15)])

    def test_schedule_und_withdraw_binden_nicht(self):
        self.assertEqual(parse(events(("W_V|schedule", 1), ("W_V|withdraw", 2), ("A_Accepted|complete", 3)), True, {}, {}, 10), [])

    def test_vorkommen_zaehlt_ab_dem_beobachteten_stand(self):
        result = parse(events(("W_V|suspend", 1), ("W_V|resume", 2), ("W_V|suspend", 3)), False, {"W_V": 4}, {"W_V": 0.0}, 10)
        self.assertEqual([(s.occurrence, s.known) for s in result], [(4, True), (5, False)])

    def test_start_an_event_9_freigabe_an_event_12(self):
        filler = [(f"A_{k}|complete", k) for k in range(1, 9)]
        path = events(*filler, ("W_V|start", 9), ("A_x|complete", 10), ("W_U|start", 11), ("W_V|complete", 12))
        result = parse(path, False, {}, {}, 10)
        self.assertEqual([(s.activity, s.start / H, s.end / H) for s in result], [("W_V", 9, 12)])  # W_U beginnt erst nach Event 10

    def test_t13_limit_ohne_ende_erfindet_keine_dauer(self):
        session, = parse(events(("W_V|start", 1), ("A_x|complete", 2)), False, {}, {}, 10)
        self.assertIsNone(session.end)
        self.assertEqual(session.release, "abgeschnitten")

    def test_fallende_gibt_frei(self):
        session, = parse(events(("W_V|start", 1), ("A_Denied|complete", 2)), True, {}, {}, 10)
        self.assertEqual((session.end / H, session.release), (2, "EOS"))

    def test_beobachteter_stand(self):
        prefix = [{"concept:name": a, "lifecycle:transition": l} for a, l in
                  (("W_V", "schedule"), ("W_V", "start"), ("W_V", "suspend"), ("W_V", "resume"), ("O_Sent", "complete"))]
        self.assertEqual(observed(prefix), ({"W_V": 2}, {"W_V": "resume"}))


class Map(unittest.TestCase):
    def sample(self, activity="W_V", start=1.0, hours=1.0, end=True):
        from batch_allocation.contracts import SessionSample
        return SessionSample(activity, 1, start * H, (start + hours) * H if end else None, "complete", False)

    def test_t02_schwelle_70(self):
        for count, expected in ((70, 1), (69, 0)):
            items, _ = aggregate(CASE, forecast([[self.sample()]] * count + [[]] * (100 - count)), 0.0, CONFIG)
            self.assertEqual(len(items), expected)

    def test_t02_nenner_bleibt_100_auch_bei_weniger_gueltigen(self):
        self.assertEqual(aggregate(CASE, forecast([[self.sample()]] * 69, degraded=True), 0.0, CONFIG)[0], [])
        items, _ = aggregate(CASE, forecast([[self.sample()]] * 70, degraded=True), 0.0, CONFIG)
        self.assertIn("degradiert", items[0].flags)

    def test_t02_vorkommen_werden_nicht_zusammengefasst(self):
        second = self.sample().__class__("W_V", 2, 5 * H, 6 * H, "complete", False)
        samples = [[self.sample()]] * 60 + [[self.sample(), second]] * 30 + [[]] * 10
        items, _ = aggregate(CASE, forecast(samples), 0.0, CONFIG)
        self.assertEqual([(i.key[2], i.count) for i in items], [(1, 90)])

    def test_t03_mittlere_dauer_und_quantile(self):
        samples = [[self.sample(hours=h)] for h in (2, 4, 6)] * 25 + [[]] * 25
        one, = aggregate(CASE, forecast(samples), 0.0, CONFIG)[0]
        self.assertAlmostEqual(one.mean_hours, 4.0)  # keine Nulldauer für die 25 fehlenden, keine Gewichtung mit 0,75
        self.assertAlmostEqual(one.end / H, 7.0)

    def test_t06_disjunkte_alternativen(self):
        samples = [[self.sample("W_A")]] * 75 + [[self.sample("W_B")]] * 25
        self.assertEqual([i.activity for i in aggregate(CASE, forecast(samples), 0.0, CONFIG)[0]], ["W_A"])

    def test_abgeschnittene_zaehlen_als_auftreten_aber_nicht_fuer_dauer(self):
        samples = [[self.sample(hours=2)]] * 40 + [[self.sample(end=False)]] * 35 + [[]] * 25
        one, = aggregate(CASE, forecast(samples), 0.0, CONFIG)[0]
        self.assertEqual((one.count, one.truncated), (75, 35))
        self.assertAlmostEqual(one.mean_hours, 2.0)

    def test_ohne_jedes_ende_nicht_planbar(self):
        items, lost = aggregate(CASE, forecast([[self.sample(end=False)]] * 100), 0.0, CONFIG)
        self.assertEqual((items, len(lost)), ([], 1))

    def test_bekannte_anfrage_und_laufende_ohne_filter(self):
        now = 10 * H
        state = CaseState("C1", ({},), now, {"W_V": 3, "W_A": 1}, (Binding("W_A", "R1", 9 * H),), Request("C1", "W_V", "resume", 9 * H))
        session = self.sample().__class__
        samples = [[session("W_V", 3, now, 12 * H, "suspend", True)]] * 5 + [[]] * 95
        items, _ = aggregate(state, forecast(samples), now, CONFIG)
        found = {i.kind: i for i in items}
        self.assertEqual((found[REQUESTED].start, found[REQUESTED].end / H), (now, 12.0))
        self.assertEqual((found[RUNNING].fixed_resource, found[RUNNING].end), ("R1", float("inf")))  # kein Ende bekannt: gesperrt

    def test_einstellungen(self):
        config = load_config()
        self.assertEqual((config.samples, config.base_events, config.min_count, config.start_quantile, config.end_quantile), (100, 10, 70, 0.1, 0.9))
        with self.assertRaises(ValueError):
            load_config(schwelle=1)


class Assignment(unittest.TestCase):
    RATES = {"R1": 10.0, "R2": 15.0, "R3": 20.0}

    def check(self, items, solution):
        by_key = {i.key: i for i in items}
        for a, b in itertools.combinations(solution.assignments, 2):
            if solution.assignments[a] == solution.assignments[b]:
                self.assertFalse(bilp.conflict(by_key[a], by_key[b]), (a, b))

    def test_t09_beispiel_85_euro(self):
        both = ("R1", "R2")
        items = [item("C1", "A", 0, 3, 2, both, REQUESTED), item("C1", "B", 2, 4, 1, both), item("C2", "T", 1, 7, 4, both)]
        solution = bilp.solve(items, self.RATES)
        self.assertEqual(solution.mode, bilp.HARD)
        self.assertAlmostEqual(solution.cost, 85.0, places=4)
        self.assertEqual([solution.assignments[i.key] for i in items], ["R2", "R2", "R1"])

    def test_t05_gleicher_fall_darf_dieselbe_person_haben(self):
        items = [item("C1", "A", 0, 3, 1, ["R1"]), item("C1", "B", 2, 4, 1, ["R1"])]
        self.assertEqual(bilp.solve(items, self.RATES).mode, bilp.HARD)

    def test_t07_halboffene_huellen(self):
        touching = [item("C1", "A", 0, 2, 1, ["R1"]), item("C2", "A", 2, 4, 1, ["R1"])]
        self.assertEqual(bilp.solve(touching, self.RATES).mode, bilp.HARD)
        overlapping = [item("C1", "A", 0, 2.1, 1, ["R1"]), item("C2", "A", 2, 4, 1, ["R1"])]
        solution = bilp.solve(overlapping, self.RATES)
        self.assertTrue(solution.infeasible)
        self.assertEqual(len(solution.uncovered), 1)

    def test_laufende_bindung_sperrt_nur_andere_faelle(self):
        running = item("C1", "A", 0, 5, 1, kind=RUNNING, fixed="R1")
        solution = bilp.solve([running, item("C1", "B", 4, 6, 1, ["R1", "R2"]), item("C2", "B", 4, 6, 1, ["R1", "R2"])], self.RATES)
        self.assertEqual(solution.assignments, {("C1", "A", 1): "R1", ("C1", "B", 1): "R1", ("C2", "B", 1): "R2"})

    def test_t13_abdeckung_vor_kosten(self):
        # Eine Session über alles oder zwei kurze: zwei abgedeckte gewinnen, obwohl sie teurer sind
        items = [item("C1", "A", 0, 10, 0.1, ["R1"]), item("C2", "A", 0, 4, 9, ["R1"]), item("C3", "A", 5, 9, 9, ["R1"])]
        solution = bilp.solve(items, self.RATES)
        self.assertEqual((solution.mode, solution.uncovered), (bilp.LEXICOGRAPHIC, [("C1", "A", 1)]))
        self.assertAlmostEqual(solution.cost, 180.0)

    def test_t13_aktuelle_anfrage_bleibt(self):
        request = item("C1", "A", 0, 10, 1, ["R1"], REQUESTED)
        items = [request, item("C2", "A", 0, 4, 1, ["R1"]), item("C3", "A", 5, 9, 1, ["R1"])]
        self.assertEqual(bilp.solve(items, self.RATES, trigger=request.key).assignments, {request.key: "R1"})

    def test_ohne_kandidat_bleibt_offen(self):
        solution = bilp.solve([item("C1", "A", 0, 1, 1, []), item("C2", "A", 0, 1, 1, ["R1"])], self.RATES)
        self.assertEqual((solution.uncovered, solution.assignments), ([("C1", "A", 1)], {("C2", "A", 1): "R1"}))

    def test_gegen_vollstaendige_suche(self):
        rng = np.random.default_rng(1)
        for _ in range(60):
            items = []
            for k in range(6):
                start = rng.integers(0, 8)
                eligible = [r for r in self.RATES if rng.random() < 0.7]
                items.append(item(f"C{rng.integers(0, 4)}", "A", start, start + rng.integers(1, 5), float(rng.integers(1, 6)), eligible, occurrence=k))
            best = None
            for choice in itertools.product(*[[None] + i.eligible for i in items]):
                if any(a is not None and a == b and bilp.conflict(items[x], items[y]) for (x, a), (y, b) in itertools.combinations(enumerate(choice), 2)):
                    continue
                value = (sum(c is None for c in choice), sum(i.mean_hours * self.RATES[c] for i, c in zip(items, choice) if c))
                best = value if best is None or value < best else best
            solution = bilp.solve(items, self.RATES)
            self.check(items, solution)
            self.assertEqual(len(solution.uncovered), best[0])
            self.assertAlmostEqual(solution.cost, best[1], places=3)
            self.assertEqual(solution.mode == bilp.HARD, best[0] == 0)


class Inputs(unittest.TestCase):
    def test_fehlender_satz_ist_ein_fehler(self):
        path = Path(__file__).resolve().parents[1] / "rates_bpic17.yaml"
        self.assertGreater(len(load_rates(path)), 100)
        with self.assertRaises(ValueError):
            load_rates(path, required=["User_gibt_es_nicht"])

    def test_stufen_gleich_gross(self):
        values = list(synthetic_rates([f"U{k}" for k in range(9)]).values())
        self.assertEqual(sorted(values), [40.0] * 3 + [55.0] * 3 + [70.0] * 3)

    def test_t14_kein_zugriff_auf_verdeckte_zukunft(self):
        """pending, rng und model_state eines Falls und die Ereignis-Warteschlange dürfen nicht gelesen werden."""
        from datetime import datetime
        from batch_allocation import adapter

        class Guarded(SimpleNamespace):
            def __getattribute__(self, name):
                if name in ("pending", "rng", "model_state", "queue"):
                    raise AssertionError(f"verdeckt: {name}")
                return super().__getattribute__(name)

        adapter._seconds = lambda t: t.timestamp()
        begin = datetime(2016, 1, 4, 9)
        event = {"concept:name": "W_V", "lifecycle:transition": "start", "time:timestamp": begin}
        engine = Guarded(cases={"C1": Guarded(case_id="C1", prefix=[event], sessions={"W_V": "R1"}, pending=1),
                                "C2": Guarded(case_id="C2", prefix=[], sessions={}, pending=1)},
                         busy={"R1": ("C1", "W_V", begin.timestamp())}, waiting=[], events=[event], queue=[])
        state = adapter.snapshot(engine, begin.timestamp() + 60)
        self.assertEqual([c.case_id for c in state.cases], ["C1"])  # C2 hat noch kein beobachtetes Event
        self.assertEqual(state.cases[0].running, (Binding("W_V", "R1", begin.timestamp()),))


if __name__ == "__main__":
    unittest.main()
