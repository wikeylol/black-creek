"""Short session and flexible scheduling."""
import re
import unittest
from black_creek_rules import SCENARIO, Ritual, Person


class ScheduleTests(unittest.TestCase):
    def test_reading_has_no_time_limit(self):
        doc = SCENARIO.read_text(encoding='utf-8')
        self.assertNotRegex(doc.lower(), r'\bокн[аоуе]\b|21:05|три недели|раундов разрыва')
        self.assertIn('Начало в любое время', doc)
        self.assertIn('Время и место можно изменить', doc)

    def test_a_delay_cannot_supply_the_missing_voices(self):
        r = Ritual()
        for _ in range(50):
            r.finish_round()
        self.assertTrue(r.shield)
        self.assertFalse(r.activate())
        r.responders = [Person('Нора', bound=False), Person('Бен', bound=False)]
        self.assertTrue(r.activate())

    def test_five_scenes_and_200_minutes_remain(self):
        doc = SCENARIO.read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'^## ([1-5])\. .+ — \d+ минут$', doc, re.M), list('12345'))
        plan = doc.split('<a id="session-plan"></a>', 1)[1].split('<a id="gm-clock"></a>', 1)[0]
        self.assertEqual(sum(map(int, re.findall(r'^\| (?:\[.+|Эпилог) \| (\d+) \|', plan, re.M))), 200)
        for phrase in ('Мэгги работает до 23:30', 'T+1, 14:00', 'Свободные локации'):
            self.assertIn(phrase, doc)
