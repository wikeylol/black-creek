"""Text guardrails complement state tests; they do not understand the full plot."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOC = (ROOT / 'Блэк-Крик_сценарий.md').read_text(encoding='utf-8-sig')


class StoryTests(unittest.TestCase):
    def test_ritual_stays_oral(self):
        active = DOC.split('## Архив и проверка редакции', 1)[0]
        for pattern in (r'катуш', r'\bОпор[аыуе]', r'пульт', r'перемыч', r'рычаг', r'пластин', r'станци[яию] [АБ]'):
            self.assertNotRegex(active, pattern)
        self.assertIn('Сама книга для обряда не нужна', active)
        self.assertIn('минимум двое взрослых чужаков', active)
        self.assertIn('Шахта выбрана ради уединения', active)

    def test_book_can_be_checked_without_trusting_reed(self):
        for phrase in ('id="oath-book"', 'Все страницы пустые', 'Рид и Билл, даже не слыша друг друга',
                       'На снимке у всех чистая бумага', 'Текст открывается только тем',
                       'новорождённых и новых постоянных жителей'):
            self.assertIn(phrase, DOC)

    def test_refusal_is_effective(self):
        for phrase in ('Если согласных меньше двух', 'Новых добровольцев за кадром не вводи',
                       'Сара, Билл, охрана и другие местные не могут отвечать',
                       'За их решения не бросают'):
            self.assertIn(phrase, DOC)
        for phrase in ('Сара и Кларк отвечают', 'Рид сам звал его отвечать',
                       'местные способны провести обряд без героев'):
            self.assertNotIn(phrase, DOC)

    def test_two_requests_and_childs_true_memory_gap_remain(self):
        for phrase in ('завтра в церковь, часа в два, после обеда', 'Помогите остановить обряд',
                       'Мальчика убивать не надо', 'Дэниел погиб до начала игры',
                       'не разыгрывает амнезию', 'Я считаю, что мой сын — бог'):
            self.assertIn(phrase, DOC)

    def test_road_and_caves_are_real_and_night(self):
        for phrase in ('Солнце уже село', '600 м', '400 м', 'доступен исследованию сразу',
                       'Обнаружение тела не наступает в момент выезда'):
            self.assertIn(phrase, DOC)

    def test_apparatus_art_is_retired_from_current_story(self):
        records = json.loads((ROOT / 'assets/illustrations/manifest.json').read_text(encoding='utf-8'))
        for name in ('08-chamber.png', '10-avatar.png', '14-secret-cult.png'):
            self.assertNotIn(name, DOC)
            self.assertTrue(next(item for item in records if item['file'] == name)['retired'])

    def test_city_visits_and_real_repair_are_not_removed(self):
        for anchor in ('visit-market', 'visit-police', 'visit-workshop', 'visit-motel', 'visit-radio'):
            self.assertIn(f'id="{anchor}"', DOC)
        self.assertIn('Исправный RV действительно едет', DOC)


if __name__ == '__main__':
    unittest.main()
