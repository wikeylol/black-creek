"""Short session and start-window checks for the people-only ritual."""
import re
import unittest
from black_creek_rules import SCENARIO, Ritual, in_activation_window, load_rules


class ScheduleTests(unittest.TestCase):
    def test_start_window_remains_second_evening(self):
        r = load_rules()
        self.assertEqual((r.window_start, r.window_end), (2700, 2705))
        for minute, result in ((1380, False), (2699, False), (2700, True), (2704, True), (2705, False)):
            self.assertEqual(in_activation_window(minute / 60), result)
            self.assertEqual(Ritual().activate(hour=minute / 60), result)

    def test_started_attempt_can_finish_after_start_window(self):
        r = Ritual()
        self.assertTrue(r.activate(hour=2704.9 / 60))
        for _ in range(6):
            r.finish_round()
        self.assertEqual(r.phase, 'выход')

    def test_five_scenes_and_200_minutes_remain(self):
        doc = SCENARIO.read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^## ([1-5])\. .+ — \d+ минут$', doc, re.M), list('12345'))
        plan = doc.split('<a id="session-plan"></a>', 1)[1].split('<a id="gm-clock"></a>', 1)[0]
        self.assertEqual(sum(map(int, re.findall(r'^\| (?:\[.+|Эпилог) \| (\d+) \|', plan, re.M))), 200)
        for phrase in ('Мэгги работает до 23:30', 'T+1, 14:00', 'Свободные локации'):
            self.assertIn(phrase, doc)

    def test_overnight_help_alone_does_not_remove_tomorrow_evening(self):
        r = Ritual()
        r.conductor.near = False
        self.assertFalse(r.activate(hour=23))
        r.conductor.near = True
        self.assertTrue(r.activate(hour=45))
