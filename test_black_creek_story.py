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

    def test_first_night_and_early_warning(self):
        evening, morning = DOC.split('## 3. Другой местный', 1)
        for phrase in ('оба колена сбиты', 'Первым делом просит воды', 'Первое знакомство с Биллом',
                       'Билл уже ушёл', 'Осматривает RV только с разрешения', 'отпусти людей',
                       'отдельно спрашивает водителя и пассажира'):
            self.assertIn(phrase, evening)
        self.assertIn('Если уже говорили ночью', morning)
        self.assertNotIn('Я считаю, что мой сын — бог', evening)

    def test_radio_is_a_family_request(self):
        for phrase in ('Рик Моррисон, мой брат', 'сама открывает дом Рика',
                       'Двое соседей уехали на запад', 'повторный визит не создаёт нового сигнала'):
            self.assertIn(phrase, DOC)
        self.assertEqual(DOC.count('SOS… Майкл Тернер'), 1)
        for phrase in ('Вот запасной ключ', 'Мэгги даст', 'запасной ключ к радио'):
            self.assertNotIn(phrase, DOC)

    def test_oath_and_informed_choice(self):
        self.assertNotIn('хозяина шахты', DOC)
        self.assertIn('никогда этого обета не давали', DOC)
        scene = DOC.split('## 4. Церковь', 1)[1].split('## 5. Решение', 1)[0]
        self.assertLess(scene.index('Фрэнк Дойл зашёл'), scene.index('мой сын — бог'))
        self.assertLess(scene.index('Щита не станет'), scene.index('Что нужно произнести?'))
        self.assertIn('он сам дочитывает последнюю строку', scene)

    def test_either_ending_has_a_cost(self):
        for phrase in ('id="family-plan"', 'Не устраивай нападение за отказ',
                       'фрагмент остаётся в мальчике', 'больше не служит проводником',
                       'Город лишился Щита', 'не вызывают немедленного нападения'):
            self.assertIn(phrase, DOC)

    def test_voices_do_not_force_or_complete_the_last_response(self):
        scene = DOC.split('id="chant-scene"', 1)[1].split('id="avatar-reveal"', 1)[0]
        self.assertEqual(re.findall(r'^\| (\d+) \|', scene, re.M), ['1', '3', '5'])
        for phrase in ('Сара, уведи его отсюда', 'До шестого ответа', 'не считаются ответами'):
            self.assertIn(phrase, scene)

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
