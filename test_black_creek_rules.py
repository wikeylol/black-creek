"""Regression cases for the fictional ritual; no claim of SWADE combat coverage."""
import unittest

from black_creek_rules import Ritual, SCENARIO, father_search_location, equipment_at, load_rules, replacement_finish


class RitualTests(unittest.TestCase):
    def active(self):
        ritual = Ritual()
        self.assertTrue(ritual.activate())
        return ritual

    def manifested(self, names=()):
        ritual = self.active()
        for name in names:
            self.assertTrue(ritual.contact(name, True))
        for _ in range(ritual.rules.target):
            ritual.finish_round()
        self.assertEqual(ritual.phase, 'проявление')
        return ritual

    def test_scenario_parameters(self):
        rules = load_rules()
        self.assertEqual((rules.target, rules.limit, rules.settling, rules.isolation), (6, 12, 2, 2))
        self.assertEqual((rules.work_a, rules.work_b, rules.levers_a, rules.levers_b), (2, 2, 2, 1))
        self.assertEqual((rules.distance_a, rules.distance_ab, rules.distance_b), (6, 8, 10))
        self.assertEqual((rules.replace_one, rules.replace_two, rules.connector_hours), (4, 8, 1))
        self.assertEqual(rules.police_travel_minutes, 30)

    def test_activation_requires_both_coils_conductor_and_window(self):
        for missing in ('А', 'Б'):
            ritual = Ritual()
            ritual.coils[missing] = False
            self.assertFalse(ritual.activate())
        ritual = Ritual()
        ritual.conductor = False
        self.assertFalse(ritual.activate())
        self.assertFalse(Ritual().activate(in_window=False))

    def test_single_switch_pauses_but_does_not_close(self):
        ritual = self.active()
        ritual.finish_round()
        ritual.toggle('А', False)
        ritual.finish_round()
        self.assertEqual((ritual.progress, ritual.elapsed, ritual.phase), (1, 2, 'призыв'))
        ritual.toggle('А', True)
        ritual.finish_round()
        self.assertEqual(ritual.progress, 2)

    def test_tokens_are_local_not_a_shared_pool(self):
        ritual = self.active()
        ritual.work_at('А', 8)
        ritual.work_at('Б', 1)
        self.assertEqual(ritual.work, {'А': 2, 'Б': 1})
        self.assertEqual(ritual.phase, 'призыв')
        ritual.work_at('Б', 1)
        self.assertEqual(ritual.phase, 'закрыт')
        self.assertTrue(ritual.shield and ritual.locked)

    def test_guard_must_undo_both_local_operations(self):
        ritual = self.active()
        ritual.work_at('А', 2)
        self.assertTrue(ritual.undo_at('А'))
        self.assertFalse(ritual.powered)
        self.assertTrue(ritual.undo_at('А'))
        self.assertTrue(ritual.powered)

    def test_guard_cannot_invent_stolen_parts(self):
        ritual = self.active()
        ritual.work_at('А', 1)
        ritual.coils['А'] = False
        self.assertFalse(ritual.undo_at('А'))
        self.assertFalse(ritual.toggle('А', True))

    def test_early_work_does_not_create_window_lock(self):
        ritual = Ritual()
        ritual.work_at('А', 2)
        ritual.work_at('Б', 2)
        self.assertFalse(ritual.locked)
        self.assertFalse(ritual.activate())
        for station in ('А', 'Б'):
            ritual.undo_at(station)
            ritual.undo_at(station)
        self.assertTrue(ritual.activate())

    def test_partial_round_does_not_count_as_full_isolation(self):
        ritual = self.active()
        ritual.finish_round(conductor=False, full_absence=False)
        ritual.finish_round(conductor=False, full_absence=True)
        self.assertEqual(ritual.phase, 'призыв')
        ritual.finish_round(conductor=False, full_absence=True)
        self.assertEqual(ritual.phase, 'закрыт')

    def test_return_resets_consecutive_absence_only(self):
        ritual = self.active()
        ritual.finish_round()
        ritual.finish_round(conductor=False, full_absence=True)
        ritual.finish_round(conductor=True)
        self.assertEqual((ritual.progress, ritual.away_full), (2, 0))
        ritual.finish_round(conductor=False, full_absence=True)
        self.assertEqual(ritual.phase, 'призыв')

    def test_isolation_locks_restart(self):
        ritual = self.active()
        for _ in range(2):
            ritual.finish_round(conductor=False, full_absence=True)
        ritual.set_conductor(True)
        self.assertFalse(ritual.activate())
        self.assertFalse(ritual.undo_at('А'))

    def test_pauses_consume_absolute_attempt_limit(self):
        ritual = self.active()
        ritual.toggle('А', False)
        for _ in range(12):
            ritual.finish_round()
        self.assertEqual(ritual.phase, 'закрыт')
        self.assertTrue(ritual.shield and ritual.locked)

    def test_manifestation_on_last_round_still_gets_two_rounds(self):
        ritual = self.active()
        ritual.toggle('А', False)
        for _ in range(6):
            ritual.finish_round()
        ritual.toggle('А', True)
        for _ in range(6):
            ritual.finish_round()
        self.assertEqual((ritual.elapsed, ritual.phase), (12, 'проявление'))
        ritual.finish_round()
        self.assertEqual(ritual.phase, 'проявление')
        ritual.finish_round()
        self.assertEqual(ritual.phase, 'неуправляемый')

    def test_live_critical_accelerates_opening(self):
        ritual = self.active()
        ritual.record_critical('А', under_voltage=True)
        ritual.finish_round()
        self.assertEqual(ritual.progress, 2)

    def test_unpowered_critical_does_not_accelerate(self):
        ritual = self.active()
        ritual.record_critical('А', under_voltage=False)
        ritual.finish_round()
        self.assertEqual(ritual.progress, 1)

    def test_disconnection_before_round_end_cancels_extra_tick(self):
        ritual = self.active()
        ritual.record_critical('А', under_voltage=True)
        ritual.toggle('Б', False)
        ritual.finish_round()
        self.assertEqual(ritual.progress, 0)
        ritual.toggle('Б', True)
        ritual.finish_round()
        self.assertEqual(ritual.progress, 1)

    def test_failed_contact_never_creates_a_node(self):
        ritual = self.active()
        self.assertFalse(ritual.contact('согласившийся', False))
        for _ in range(8):
            ritual.finish_round()
        self.assertEqual(ritual.phase, 'неуправляемый')
        self.assertFalse(ritual.gifts)

    def test_outside_npc_can_be_witness_local_cannot(self):
        ritual = self.active()
        self.assertFalse(ritual.contact('местный', True, outsider=False))
        self.assertTrue(ritual.contact('беженец-статист', True))
        for _ in range(8):
            ritual.finish_round()
        self.assertEqual(ritual.gifts, {'беженец-статист'})

    def test_no_gifts_at_six_and_only_two_later_full_rounds_settle(self):
        ritual = self.manifested(('Лия',))
        self.assertFalse(ritual.gifts)
        ritual.finish_round()
        self.assertFalse(ritual.gifts)
        ritual.finish_round()
        self.assertEqual((ritual.phase, ritual.gifts), ('управляемый', {'Лия'}))

    def test_withdrawal_before_manifestation(self):
        ritual = self.active()
        ritual.contact('Лия', True)
        ritual.withdraw('Лия')
        for _ in range(8):
            ritual.finish_round()
        self.assertEqual(ritual.phase, 'неуправляемый')

    def test_return_before_six_requires_a_new_contact(self):
        ritual = self.active()
        ritual.contact('Лия', True)
        ritual.update_witness('Лия', at_plate=False)
        ritual.update_witness('Лия', at_plate=True)
        self.assertFalse(ritual.witnesses['Лия'].available)
        self.assertTrue(ritual.contact('Лия', True))
        self.assertTrue(ritual.witnesses['Лия'].available)

    def test_withdrawal_during_settling(self):
        ritual = self.manifested(('Лия',))
        ritual.withdraw('Лия')
        for _ in range(2):
            ritual.finish_round()
        self.assertEqual(ritual.phase, 'неуправляемый')

    def test_last_witness_leaving_or_fainting_breaks_node_permanently(self):
        for change in ({'at_plate': False}, {'conscious': False}):
            with self.subTest(change=change):
                ritual = self.manifested(('Лия',))
                ritual.update_witness('Лия', **change)
                ritual.update_witness('Лия', at_plate=True, conscious=True)
                for _ in range(2):
                    ritual.finish_round()
                self.assertEqual(ritual.phase, 'неуправляемый')

    def test_other_witness_preserves_control_without_binding_decliners(self):
        ritual = self.manifested(('Лия', 'Анна'))
        ritual.withdraw('Лия')
        for _ in range(2):
            ritual.finish_round()
        self.assertEqual(ritual.gifts, {'Анна'})

    def test_no_late_contact_after_six(self):
        ritual = self.manifested()
        self.assertFalse(ritual.contact('опоздавший', True))

    def test_lost_conductor_cannot_recover_control_after_six(self):
        ritual = self.manifested(('Лия',))
        ritual.set_conductor(False)
        ritual.set_conductor(True)
        for _ in range(2):
            ritual.finish_round()
        self.assertEqual(ritual.phase, 'неуправляемый')

    def test_isolation_after_manifestation_does_not_banish(self):
        ritual = self.manifested()
        for _ in range(2):
            ritual.finish_round(conductor=False, full_absence=True)
        self.assertEqual(ritual.phase, 'неуправляемый')

    def test_safe_closure_during_settling_cancels_gifts(self):
        ritual = self.manifested(('Лия',))
        ritual.work_at('А', 2)
        ritual.work_at('Б', 2)
        self.assertEqual(ritual.phase, 'закрыт')
        self.assertTrue(ritual.shield)
        self.assertFalse(ritual.gifts)

    def test_core_requires_both_operations_and_permanently_loses_shield(self):
        ritual = self.manifested(('Лия',))
        ritual.damage_core(True)
        self.assertEqual(ritual.phase, 'проявление')
        ritual.damage_core(True)
        self.assertEqual(ritual.phase, 'закрыт')
        self.assertFalse(ritual.shield or ritual.core_intact or ritual.gifts)

    def test_conductor_death_after_settling_does_not_release_avatar(self):
        ritual = self.manifested(('Лия',))
        for _ in range(2):
            ritual.finish_round()
        ritual.set_conductor(False)
        self.assertEqual(ritual.phase, 'управляемый')
        self.assertEqual(ritual.gifts, {'Лия'})
        self.assertFalse(ritual.shield)

    def test_completed_release_always_loses_shield_even_with_a_pact(self):
        for names in ((), ('Лия',)):
            with self.subTest(witnesses=names):
                ritual = self.manifested(names)
                self.assertTrue(ritual.shield)  # There are still two rounds to close it.
                ritual.finish_round()
                self.assertTrue(ritual.shield)
                ritual.finish_round()
                self.assertFalse(ritual.shield)
                self.assertEqual(ritual.phase, 'управляемый' if names else 'неуправляемый')

    def test_equipment_follows_calendar_not_scene_number(self):
        self.assertEqual([equipment_at(h) for h in (19, 41.49, 41.5, 41.75, 42, 42.5)],
                         ['церковь', 'церковь', 'перевозка', 'склад', 'монтаж/испытание', 'станции'])

    def test_repair_respects_discovery_resources_and_deadline(self):
        self.assertEqual(replacement_finish(20.5, coils=2), 28.5)
        self.assertEqual(replacement_finish(43.5, coils=1), 47.5)
        self.assertGreater(replacement_finish(43.5, coils=1), 45 + 5 / 60)
        self.assertIsNone(replacement_finish(20.5, coils=2, harry=False))
        self.assertIsNone(replacement_finish(20.5, connectors=1, parts=False))
        self.assertIsNone(replacement_finish(20.5, connectors=1, access=False))
        self.assertEqual(replacement_finish(20.5, connectors=2, harry=False), 22.5)

    def test_retired_contradictory_phrases_are_absent(self):
        doc = SCENARIO.read_text(encoding='utf-8')
        for phrase in ('показывает подозрительное вмешательство', 'А через два дня увидел Фрэнка',
                       'На стене три старых рычага', 'сознательно согласившаяся Дикая карта на площадке',
                       'встретиться с Анной (медиком)'):
            self.assertNotIn(phrase, doc)
        self.assertIn('T0, 16:30–16:50', doc)
        self.assertIn('при закрытии сорок лет назад ему было около 33', doc)
        self.assertIn('Другой сохранившийся узел достаточен', doc)


class FamilyScenarioTests(unittest.TestCase):
    def test_police_can_follow_own_route_without_party_and_cannot_arrive_early(self):
        self.assertEqual(father_search_location(19.75, route_received_at=20), 'ищет подъезд')
        self.assertEqual(father_search_location(20.25, route_received_at=20), 'готовится/едет')
        self.assertEqual(father_search_location(20.5, route_received_at=20), 'у машины')
        self.assertEqual(father_search_location(20.25, route_received_at=20), 'готовится/едет')
        self.assertEqual(father_search_location(20.5, route_received_at=20), 'у машины')

    def test_missing_route_or_closed_road_does_not_spawn_police_at_car(self):
        self.assertEqual(father_search_location(22), 'ищет подъезд')
        self.assertEqual(father_search_location(22, route_received_at=20, route_open=False), 'путь закрыт')

    def test_living_mother_replaces_old_version_but_not_michaels_wife(self):
        doc = SCENARIO.read_text(encoding='utf-8')
        for retired in ('Где мама? — Умерла', 'его покойная жена Сара', 'после смерти жены Дэниел'):
            self.assertNotIn(retired, doc)
        self.assertIn('Дэниел погиб до начала игры', doc)
        self.assertIn('Я считаю, что мой сын — бог', doc)
        self.assertIn('вывез сына за город', doc)
        self.assertIn('Это голос моей жены. Она умерла три года назад', doc)
        self.assertIn('id="npc-sara"', doc)

    def test_local_mother_and_pastor_cannot_stop_manifestation_by_late_isolation(self):
        ritual = Ritual()
        self.assertTrue(ritual.activate())
        self.assertFalse(ritual.contact('Сара', True, outsider=False))
        for _ in range(6):
            ritual.finish_round()
        for _ in range(2):
            ritual.work_at('Б', 1)
            ritual.finish_round(conductor=False, full_absence=True)
        self.assertEqual(ritual.phase, 'неуправляемый')
        self.assertEqual(ritual.work, {'А': 0, 'Б': 2})
        self.assertFalse(ritual.shield or ritual.gifts)

    def test_mothers_observation_choice_has_both_real_outcomes(self):
        from unittest.mock import patch
        from black_creek_sim import Roll, Test, play
        for mother, child in ((True, True), (False, True), (True, False), (False, False)):
            with self.subTest(mother=mother, child=child):
                def controlled_check(simulation, actor, skill, **kwargs):
                    context = kwargs.get('context', '')
                    refused = ('Сару' in context and not mother) or ('согласие Элайджи' in context and not child)
                    total = 2 if refused else 8
                    return Roll(total, total, 2, total >= 4, 1 if total >= 8 else 0, False, 8, 0)
                with patch.object(Test, 'check', controlled_check):
                    simulation = play('J', 'Наблюдение', ['Анна', 'Марк', 'Лия', 'Оливер'], 72010)
                self.assertTrue(simulation.shield)
                self.assertEqual(simulation.ritual.started, not (mother and child))
                if mother and child:
                    self.assertIn('добровольное наблюдение с Сарой', simulation.state)
                else:
                    expected = 'Сара не согласилась' if not mother else 'Элайджа не согласился ждать'
                    self.assertTrue(any(expected in event for event in simulation.events))
                    self.assertEqual(simulation.ritual.phase, 'закрыт')


class SimulationIntegrationTests(unittest.TestCase):
    def test_failed_contact_in_simulator_does_not_award_a_gift(self):
        from black_creek_sim import Roll, Test
        simulation = Test('Все контакты сорваны', ['Лия'], 1)
        simulation.check = lambda *args, **kwargs: Roll(1, 1, 1, False, 0, True, 8, 0)
        simulation.pact(['Лия'])
        self.assertEqual(simulation.ritual.phase, 'неуправляемый')
        self.assertEqual(simulation.ritual.elapsed, 8)
        self.assertFalse(simulation.binding)

    def test_simulator_spends_movement_before_remote_work(self):
        from black_creek_sim import Roll, Test
        simulation = Test('Подход к Б', ['Ник'], 1)
        simulation.check = lambda *args, **kwargs: Roll(8, 8, 2, True, 1, False, 10, 0)
        simulation.begin()
        simulation.work_turn('Ник', 'Б')
        simulation.end_round()
        simulation.work_turn('Ник', 'Б')
        simulation.end_round()
        self.assertEqual(simulation.ritual.work['Б'], 0)
        self.assertEqual(simulation.ritual.progress, 2)
        simulation.work_turn('Ник', 'Б')
        self.assertEqual(simulation.ritual.work['Б'], 2)

    def test_resistance_and_contact_use_one_clock(self):
        from black_creek_sim import Roll, Test
        simulation = Test('Договор и саботаж', ['Лия', 'Ник', 'Оливер'], 1)
        simulation.check = lambda *args, **kwargs: Roll(8, 8, 2, True, 1, False, 10, 0)
        simulation.pact(['Лия'], resisting=['Ник', 'Оливер'])
        self.assertEqual(simulation.ritual.phase, 'закрыт')
        self.assertLess(simulation.ritual.elapsed, 6)
        self.assertFalse(simulation.binding)


if __name__ == '__main__':
    unittest.main()
