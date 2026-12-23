"""One-session, two-day schedule checks; no measurement of human session length."""
import re
import unittest

from black_creek_rules import (
    SCENARIO, Ritual, equipment_at, in_activation_window, load_rules, replacement_finish,
)


class ShortSessionTests(unittest.TestCase):
    def test_five_scenes_and_200_minute_budget(self):
        doc = SCENARIO.read_text(encoding='utf-8')
        headings = re.findall(r'^## ([1-5])\. .+ — \d+ минут$', doc, re.M)
        self.assertEqual(headings, ['1', '2', '3', '4', '5'])
        plan = doc.split('<a id="session-plan"></a>', 1)[1].split('<a id="gm-clock"></a>', 1)[0]
        minutes = [int(value) for value in re.findall(r'^\| (?:\[.+|Эпилог) \| (\d+) \|', plan, re.M)]
        self.assertEqual(minutes, [45, 30, 30, 35, 50, 10])
        self.assertEqual(sum(minutes), 200)
        self.assertIn('Реальное время и время истории различаются', plan)

    def test_shipping_and_installation_boundaries_come_from_md(self):
        rules = load_rules()
        self.assertEqual((rules.delivery_start, rules.delivery_arrival, rules.install_start,
                          rules.install_finish), (2490, 2505, 2520, 2550))
        self.assertEqual([equipment_at(m / 60) for m in (2489, 2490, 2504, 2505, 2519, 2520, 2549, 2550)],
                         ['церковь', 'перевозка', 'перевозка', 'склад', 'склад',
                          'монтаж/испытание', 'монтаж/испытание', 'станции'])

    def test_window_is_second_evening_and_excludes_deadline(self):
        rules = load_rules()
        self.assertEqual((rules.window_start, rules.window_end), (2700, 2705))
        for minute, allowed in ((1380, False), (1440, False), (2699, False),
                                (2700, True), (2704, True), (2705, False)):
            with self.subTest(minute=minute):
                self.assertEqual(in_activation_window(minute / 60), allowed)

    def test_early_repair_can_finish_but_late_removal_outlasts_window(self):
        rules = load_rules()
        self.assertLess(replacement_finish(20.5, coils=1) * 60, rules.window_start)
        self.assertGreater(replacement_finish(42.5, coils=1) * 60, rules.window_end)
        self.assertIsNone(replacement_finish(20.5, coils=1, harry=False))
        ritual = Ritual()
        ritual.coils['А'] = False
        self.assertFalse(ritual.activate(in_window=in_activation_window(45)))
        self.assertEqual((ritual.progress, ritual.shield), (0, True))

    def test_simulator_cannot_start_early_or_after_deadline(self):
        from black_creek_sim import Test
        for hour in (23, 44.99, 45 + 5 / 60):
            with self.subTest(hour=hour):
                simulation = Test('Окно', ['Ник'], 72001)
                with self.assertRaises(AssertionError):
                    simulation.begin(hour=hour)
                self.assertEqual(simulation.ritual.phase, 'ожидание')
        simulation = Test('Окно', ['Ник'], 72001)
        simulation.begin(hour=45)
        simulation.begin(hour=45.1)  # An active attempt keeps its round clock.
        self.assertEqual(simulation.ritual.phase, 'призыв')

    def test_short_route_has_evening_location_then_morning_without_repeating(self):
        doc = SCENARIO.read_text(encoding='utf-8')
        self.assertNotRegex(doc, r'T\+2')
        self.assertIn('T+1, 08:30', doc)
        self.assertIn('Мэгги работает до 23:30', doc)
        self.assertIn('### Ночлег и переход ко второму дню', doc)
        self.assertIn('Не устраивайте обязательный отдельный обыск дома', doc)
        self.assertIn('возвращаться в церковь не надо', doc)
        self.assertIn('2 для трёх героев, 3 для четырёх-пяти', doc)
        self.assertIn('archive/Блэк-Крик_сценарий_3.0_до_сокращения.md', doc)

    def test_first_night_does_not_move_coils_or_start_ritual(self):
        self.assertEqual(equipment_at(23.5), 'церковь')
        self.assertEqual(equipment_at(33), 'церковь')  # Next morning, 09:00.
        ritual = Ritual()
        self.assertFalse(ritual.activate(in_window=in_activation_window(23)))
        self.assertEqual((ritual.phase, ritual.progress), ('ожидание', 0))

    def test_overnight_only_observation_does_not_prevent_next_evening(self):
        ritual = Ritual()
        ritual.set_conductor(False)  # Safe overnight, not available to the cult.
        self.assertFalse(ritual.activate(in_window=in_activation_window(23)))
        ritual.set_conductor(True)  # Released in the morning; later returns.
        self.assertTrue(ritual.activate(in_window=in_activation_window(45)))
        self.assertEqual(ritual.phase, 'призыв')


if __name__ == '__main__':
    unittest.main()
