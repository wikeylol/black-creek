"""Boundary tests for spoken ritual 3.4. No equipment or combat simulation."""
import unittest
from black_creek_rules import Ritual, Person, load_rules, father_search_location


class SpokenRitualTests(unittest.TestCase):
    def test_parameters_come_from_canon(self):
        r = load_rules()
        self.assertEqual((r.target, r.responders, r.break_rounds, r.range_cells), (6, 2, 2, 6))

    def test_release_on_sixth_round_and_shield_falls(self):
        r = Ritual()
        self.assertTrue(r.activate())
        for _ in range(5):
            r.finish_round()
            self.assertTrue(r.shield)
        r.finish_round()
        self.assertEqual((r.progress, r.phase, r.shield), (6, 'выход', False))

    def test_reader_needs_each_required_human_condition(self):
        for attr in ('adult', 'conscious', 'near', 'hears', 'willing', 'knows', 'acted'):
            with self.subTest(condition=attr):
                r = Ritual()
                setattr(r.reader, attr, False)
                self.assertFalse(r.activate())

    def test_two_distinct_responders_are_required(self):
        r = Ritual(responders=[Person('Сара'), Person('Сара'), Person('Рид'), Person('Элайджа')])
        self.assertFalse(r.activate())

    def test_inactive_responder_is_not_counted(self):
        for attr in ('adult', 'conscious', 'near', 'hears', 'willing', 'knows', 'acted'):
            with self.subTest(condition=attr):
                r = Ritual()
                setattr(r.responders[0], attr, False)
                self.assertFalse(r.activate())

    def test_third_responder_can_replace_missing_voice(self):
        r = Ritual()
        r.responders[0].willing = False
        r.responders.append(Person('Хранитель'))
        self.assertTrue(r.activate())

    def test_child_must_be_present_conscious_and_hear(self):
        for attr in ('conscious', 'near', 'hears'):
            r = Ritual()
            setattr(r.conductor, attr, False)
            self.assertFalse(r.activate())

    def test_child_is_not_required_to_read_or_understand_spell(self):
        r = Ritual()
        r.conductor.knows = r.conductor.acted = False
        self.assertTrue(r.activate())

    def test_transient_interruption_resets_without_full_round_credit(self):
        r = Ritual()
        r.activate()
        r.finish_round()
        r.interrupt()
        r.finish_round()
        self.assertEqual((r.progress, r.broken_rounds, r.phase), (0, 0, 'чтение'))
        r.finish_round()
        self.assertEqual(r.progress, 1)

    def test_two_full_rounds_without_child_stop_and_lock_attempt(self):
        r = Ritual()
        r.activate()
        r.finish_round()
        r.conductor.near = False
        r.finish_round()
        self.assertEqual((r.phase, r.progress), ('чтение', 0))
        r.finish_round()
        self.assertEqual((r.phase, r.shield), ('сорван', True))
        r.conductor.near = True
        self.assertFalse(r.activate())

    def test_missing_voice_and_missing_reader_stop_too(self):
        for role in ('reader', 'responder'):
            r = Ritual()
            r.activate()
            p = r.reader if role == 'reader' else r.responders[0]
            p.willing = False
            r.finish_round()
            r.finish_round()
            self.assertEqual(r.phase, 'сорван')

    def test_partial_absence_does_not_count_as_whole_round(self):
        r = Ritual()
        r.activate()
        r.conductor.near = False
        r.finish_round(full_break=False)
        self.assertEqual(r.broken_rounds, 0)
        r.finish_round()
        self.assertEqual(r.broken_rounds, 1)

    def test_resumption_resets_consecutive_full_breaks(self):
        r = Ritual()
        r.activate()
        r.reader.willing = False
        r.finish_round()
        r.reader.willing = True
        r.finish_round()
        r.reader.willing = False
        r.finish_round()
        self.assertEqual((r.broken_rounds, r.phase), (1, 'чтение'))

    def test_reader_change_breaks_order_even_if_replacement_is_ready(self):
        r = Ritual()
        r.activate()
        r.finish_round()
        r.change_reader(Person('Другой хранитель'))
        r.finish_round()
        self.assertEqual((r.progress, r.broken_rounds), (0, 0))

    def test_after_release_stopping_voices_cannot_restore_shield(self):
        r = Ritual()
        r.activate()
        for _ in range(6):
            r.finish_round()
        r.reader.conscious = False
        r.conductor.near = False
        r.interrupt()
        for _ in range(3):
            r.finish_round()
        self.assertEqual((r.phase, r.shield), ('выход', False))

    def test_police_arrival_still_needs_information_road_and_time(self):
        self.assertEqual(father_search_location(20), 'ищет подъезд')
        self.assertEqual(father_search_location(20.25, route_received_at=20), 'готовится/едет')
        self.assertEqual(father_search_location(20.5, route_received_at=20), 'у машины')
        self.assertEqual(father_search_location(21, route_received_at=20, route_open=False), 'путь закрыт')


if __name__ == '__main__':
    unittest.main()
