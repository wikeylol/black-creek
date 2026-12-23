"""Regression guardrails for revision 3.3; not an interpretation of all prose."""
import json
import re
import struct
import unittest
from pathlib import Path

from black_creek_rules import Ritual, SCENARIO, equipment_at, father_search_location

ROOT = Path(__file__).resolve().parent
DOC = SCENARIO.read_text(encoding='utf-8-sig')


def section(start, end):
    return DOC.split(f'<a id="{start}"></a>', 1)[1].split(f'<a id="{end}"></a>', 1)[0]


class NewCanonTests(unittest.TestCase):
    def test_dead_father_and_true_memory_gap_do_not_revert(self):
        truth = section('gm-truth', 'system')
        self.assertIn('Дэниел погиб до начала игры', truth)
        self.assertIn('Сознательного приказа не было', truth)
        self.assertIn('не помнит их', truth)
        current = DOC.split('<a id="earlier-fixes"></a>', 1)[0]
        for retired in ('Оба родителя живы', 'Признание Дэниела',
                        'Элайджа хочет призвать и подчинить',
                        'Пытается задержать Дэниела', 'сознательное уклонение'):
            self.assertNotIn(retired, current)

    def test_night_car_has_light_and_nonblocking_blood_clue(self):
        car = section('roadside-car', 'blood-trail')
        self.assertIn('Солнце уже село', car)
        self.assertIn('11-crushed-pickup-night.png', car)
        self.assertIn('с фонарём без броска', car)
        self.assertIn('Кровь и направление следа видны независимо', car)
        self.assertNotIn('day-draft', car)

    def test_cave_route_exists_early_without_future_coils(self):
        body = section('daniel-body', 'section-014')
        self.assertIn('400 м', body)
        self.assertIn('доступен исследованию сразу', body)
        self.assertIn('не устанавливает катушки раньше срока', body)
        self.assertEqual(equipment_at(20), 'церковь')
        self.assertEqual(equipment_at(41.75), 'склад')

    def test_road_manifestation_does_not_prestep_main_ritual(self):
        ritual = Ritual()
        self.assertEqual((ritual.progress, ritual.phase), (0, 'ожидание'))
        self.assertFalse(ritual.activate(in_window=False))
        self.assertEqual((ritual.progress, ritual.phase), (0, 'ожидание'))
        self.assertTrue(ritual.activate())
        ritual.finish_round()
        self.assertEqual(ritual.progress, 1)
        truth = DOC.split('<a id="gm-truth"></a>', 1)[1]
        self.assertIn('не означает готовое 6/6', truth)
        self.assertIn('запас фрагмента истощён', truth)

    def test_two_requests_and_afternoon_appointment_drive_the_story(self):
        mother = section('short-2', 'short-3')
        warning = section('bill-warning', 'short-4')
        church = section('short-4', 'short-5')
        self.assertIn('завтра в церковь, часа в два, после обеда', mother)
        self.assertIn('Почему не местные', mother)
        self.assertIn('Помогите остановить обряд', warning)
        self.assertIn('Мальчика убивать не надо', warning)
        self.assertIn('Как проверить его слова', warning)
        self.assertIn('T+1, 14:00', church)
        self.assertIn('Старый контур погаснет', church)
        self.assertIn('приход в церковь и обещание выслушать согласием не считаются', church)

    def test_police_arrival_at_car_is_not_body_discovery(self):
        self.assertEqual(father_search_location(19.25, route_received_at=19), 'готовится/едет')
        self.assertEqual(father_search_location(19.5, route_received_at=19), 'у машины')
        self.assertEqual(father_search_location(20, route_received_at=19, route_open=False), 'путь закрыт')
        police = section('police-search', 'optional-evidence')
        self.assertIn('Обнаружение тела не наступает в момент выезда', police)
        self.assertIn('не в закрытой комнате как живой задержанный', police)
        self.assertIn('Раннее прямое обращение', police)

    def test_new_assets_are_local_valid_and_cabin_is_retired(self):
        records = json.loads((ROOT / 'assets/illustrations/manifest.json').read_text(encoding='utf-8'))
        by_name = {item['file']: item for item in records}
        for name in ('11-crushed-pickup-night.png', '12-blood-trail-night.png',
                     '13-daniel-cave-night.png', '14-secret-cult.png'):
            with self.subTest(asset=name):
                data = (ROOT / 'assets/illustrations' / name).read_bytes()
                self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
                width, height = struct.unpack('>II', data[16:24])
                self.assertGreater(width, 1000)
                self.assertGreater(height, 600)
                self.assertIn('image_gen', by_name[name]['generationMode'])
                self.assertIn('assets/illustrations/' + name, DOC)
        self.assertTrue(by_name['06-forest-cabin.png']['retired'])
        self.assertNotIn('assets/illustrations/06-forest-cabin.png', DOC)


if __name__ == '__main__':
    unittest.main()
