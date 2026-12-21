"""Erstbesuchsregel muss trotz gelöschter/verschobener O_Created-Logeinträge halten."""
from types import SimpleNamespace
import unittest

from prescriptive.scripts.run_v5_slearner_online import ProcessVisitCounter


class OnlineVisitGuardTests(unittest.TestCase):
    def test_composite_point_is_controlled_once_even_if_log_marker_is_missing(self):
        guard=ProcessVisitCounter({'angebot_nachlegen'})
        point=SimpleNamespace(name='channel+angebot_nachlegen')
        self.assertEqual(guard.enter(point,'caseA'),(1,False))
        self.assertEqual(guard.enter(point,'caseA'),(2,True))
        self.assertEqual(guard.enter(point,'caseA'),(3,True))
        self.assertEqual(guard.enter(point,'caseB'),(1,False))

    def test_other_points_remain_repeatable_and_forced_first_visits_count(self):
        guard=ProcessVisitCounter({'angebot_nachlegen'})
        other=SimpleNamespace(name='handle_leads')
        self.assertEqual(guard.enter(other,'caseA'),(1,False))
        self.assertEqual(guard.enter(other,'caseA'),(2,False))
        channel=SimpleNamespace(name='channel+angebot_nachlegen')
        # Auch eine erste Ein-Option-Entscheidung verbraucht den ersten Besuch.
        self.assertEqual(guard.enter(channel,'caseA'),(1,False))
        self.assertEqual(guard.enter(channel,'caseA'),(2,True))


if __name__=='__main__':unittest.main()
