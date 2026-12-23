"""Boundary tests for spoken ritual 3.5. No equipment or combat simulation."""
import unittest
from black_creek_rules import Ritual, Person, load_rules, father_search_location


def with_guests():
    return Ritual(responders=[Person('Алекс', bound=False), Person('Нора', bound=False)])


class SpokenRitualTests(unittest.TestCase):
    def test_parameters_come_from_canon(self):
        r = load_rules()
        self.assertEqual((r.target, r.responders, r.range_cells), (6, 2, 6))

    def test_release_on_sixth_round_and_shield_falls(self):
        r = with_guests()
        self.assertTrue(r.activate())
        for _ in range(5):
            r.finish_round()
            self.assertTrue(r.shield)
        r.finish_round()
        self.assertEqual((r.progress, r.phase, r.shield), (6, 'выход', False))

    def test_reader_needs_each_required_human_condition(self):
        for attr in ('adult', 'conscious', 'near', 'hears', 'willing', 'informed', 'knows', 'acted'):
            with self.subTest(condition=attr):
                r = with_guests()
                setattr(r.reader, attr, False)
                self.assertFalse(r.activate())

    def test_two_distinct_responders_are_required(self):
        r = Ritual(responders=[Person(name, bound=False) for name in ('Алекс', 'Алекс', 'Рид', 'Элайджа')])
        self.assertFalse(r.activate())

    def test_inactive_responder_is_not_counted(self):
        for attr in ('adult', 'conscious', 'near', 'hears', 'willing', 'informed', 'knows', 'acted'):
            with self.subTest(condition=attr):
                r = with_guests()
                setattr(r.responders[0], attr, False)
                self.assertFalse(r.activate())

    def test_third_responder_can_replace_missing_voice(self):
        r = with_guests()
        r.responders[0].willing = False
        r.responders.append(Person('Бет', bound=False))
        self.assertTrue(r.activate())

    def test_child_must_be_present_conscious_and_hear(self):
        for attr in ('conscious', 'near', 'hears'):
            r = with_guests()
            setattr(r.conductor, attr, False)
            self.assertFalse(r.activate())

    def test_child_is_not_required_to_read_or_understand_spell(self):
        r = with_guests()
        r.conductor.knows = r.conductor.acted = False
        self.assertTrue(r.activate())

    def test_no_guests_no_ritual(self):
        self.assertFalse(Ritual().activate())
        r = Ritual(responders=[Person(name) for name in ('Сара', 'Кларк', 'Билл', 'Охранник')])
        self.assertFalse(r.activate())
        r.responders.append(Person('Алекс', bound=False))
        self.assertFalse(r.activate())

    def test_unbound_reader_cannot_petition(self):
        r = with_guests()
        r.reader = Person('Эмма', bound=False)
        self.assertFalse(r.activate())

    def test_last_moment_refusal_cannot_be_replaced_by_local(self):
        r = with_guests()
        r.responders.append(Person('Кларк'))
        self.assertTrue(r.activate())
        for _ in range(5):
            r.finish_round()
        r.responders[0].willing = False
        r.finish_round()
        self.assertEqual((r.phase, r.progress, r.shield), ('ожидание', 0, True))
        self.assertFalse(r.activate())

    def test_interruption_requires_six_new_rounds(self):
        r = with_guests()
        r.activate()
        r.finish_round()
        r.interrupt()
        r.finish_round()
        self.assertEqual((r.progress, r.phase), (0, 'ожидание'))
        self.assertTrue(r.activate())
        for _ in range(5):
            r.finish_round()
        self.assertTrue(r.shield)
        r.finish_round()
        self.assertFalse(r.shield)

    def test_missing_participants_end_attempt(self):
        for role in ('reader', 'responder', 'child'):
            with self.subTest(role=role):
                r = with_guests()
                r.activate()
                p = {'reader': r.reader, 'responder': r.responders[0], 'child': r.conductor}[role]
                p.near = False
                r.finish_round()
                self.assertEqual(r.phase, 'ожидание')
                self.assertFalse(r.activate())
                p.near = True
                self.assertTrue(r.activate())

    def test_third_guest_answers_in_time(self):
        r = with_guests()
        r.activate()
        r.finish_round()
        r.responders[0].willing = False
        r.responders.append(Person('Эмма', bound=False))
        r.finish_round()
        self.assertEqual(r.progress, 2)

    def test_reader_change_breaks_order_even_if_replacement_is_ready(self):
        r = with_guests()
        r.activate()
        r.finish_round()
        r.change_reader(Person('Кларк'))
        r.finish_round()
        self.assertEqual((r.progress, r.phase), (0, 'ожидание'))
        self.assertTrue(r.activate())

    def test_after_release_stopping_voices_cannot_restore_shield(self):
        r = with_guests()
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
