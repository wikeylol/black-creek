"""Check pregen point budgets and player-safe export; not a SWADE playtest."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = (ROOT / 'Блэк-Крик_сценарий.md').read_text(encoding='utf-8-sig')
SAFE = SOURCE.split('<!-- HEROES_START -->', 1)[1].split('<!-- HEROES_END -->', 1)[0].strip()
CARDS = dict(re.findall(r'<a id="(pc-[a-z]+)"></a>\s*(.*?)(?=<a id="pc-|$)', SAFE, re.S))
LINKED = {
    'Атлетика': 'Ловкость', 'Внимание': 'Смекалка',
    'Общие знания': 'Смекалка', 'Убеждение': 'Характер',
    'Скрытность': 'Ловкость', 'Ремонт': 'Смекалка',
    'Электроника': 'Смекалка', 'Вождение': 'Ловкость',
    'Драка': 'Ловкость', 'Выживание': 'Смекалка',
    'Лечение': 'Смекалка', 'Исследование': 'Смекалка',
    'Оккультизм': 'Смекалка',
}
CORE = {'Атлетика', 'Внимание', 'Общие знания', 'Убеждение', 'Скрытность'}


def line(card, label):
    return re.search(r'\*\*' + re.escape(label) + r':\*\* ([^\n]+)', card).group(1)


def dice(card, label):
    return {name.strip(): int(value) for name, value in
            re.findall(r'([^;]+?) d(\d+)', line(card, label))}


class PregenTests(unittest.TestCase):
    def test_exactly_five_complete_cards(self):
        self.assertEqual(set(CARDS), {'pc-alex', 'pc-nora', 'pc-ben', 'pc-lena', 'pc-ethan'})
        for name, card in CARDS.items():
            with self.subTest(hero=name):
                for field in ('Атрибуты', 'Навыки', 'Показатели', 'Черта', 'Изъяны',
                              'Личные вещи', 'Почему едешь', 'Связи', 'Личная цель на старте'):
                    self.assertTrue(line(card, field))

    def test_attribute_budget(self):
        for name, card in CARDS.items():
            with self.subTest(hero=name):
                attrs = dice(card, 'Атрибуты')
                self.assertEqual(set(attrs), {'Ловкость', 'Смекалка', 'Характер', 'Сила', 'Выносливость'})
                self.assertTrue(all(value in (4, 6, 8, 10, 12) for value in attrs.values()))
                self.assertEqual(sum((value - 4) // 2 for value in attrs.values()), 6)

    def test_skill_budget_including_above_attribute_cost(self):
        for name, card in CARDS.items():
            with self.subTest(hero=name):
                attrs, skills = dice(card, 'Атрибуты'), dice(card, 'Навыки')
                self.assertTrue(CORE <= skills.keys())
                cost = 0
                for skill, value in skills.items():
                    self.assertIn(skill, LINKED)
                    self.assertIn(value, (4, 6, 8, 10, 12))
                    free = 4 if skill in CORE else 0
                    cost += sum(1 if step <= attrs[LINKED[skill]] else 2
                                for step in (4, 6, 8, 10, 12) if free < step <= value)
                self.assertEqual(cost, 14)

    def test_hindrance_budget(self):
        for name, card in CARDS.items():
            with self.subTest(hero=name):
                hindrances = line(card, 'Изъяны')
                self.assertEqual(hindrances.count('крупный'), 1)
                self.assertEqual(hindrances.count('мелкий'), 2)

    def test_edge_requirements_and_derived_values(self):
        for name, card in CARDS.items():
            with self.subTest(hero=name):
                attrs, skills = dice(card, 'Атрибуты'), dice(card, 'Навыки')
                edge = line(card, 'Черта')
                stats = {key: int(value) for key, value in
                         re.findall(r'([А-Яа-яЁё]+) (\d+)', line(card, 'Показатели'))}
                size = 1 if '(Brawny)' in edge else 0
                self.assertEqual(stats['Защита'], 2 + skills['Драка'] // 2)
                self.assertEqual(stats['Стойкость'], 2 + attrs['Выносливость'] // 2 + size)
                self.assertEqual(stats['Размер'], size)
                self.assertEqual(stats['Шаг'], 6)
                self.assertEqual(stats['фишки'], 3 + int('(Luck)' in edge))
                if '(Brawny)' in edge:
                    self.assertGreaterEqual(attrs['Сила'], 6)
                    self.assertGreaterEqual(attrs['Выносливость'], 6)
                if '(Quick)' in edge:
                    self.assertGreaterEqual(attrs['Ловкость'], 8)
                if '(Brave)' in edge:
                    self.assertGreaterEqual(attrs['Характер'], 6)

    def test_player_export_matches_canon_and_has_no_gm_secrets(self):
        exported = (ROOT / 'Блэк-Крик_герои.md').read_text(encoding='utf-8-sig')
        self.assertEqual(exported.split('# Блэк-Крик — герои игроков\n\n', 1)[1].strip(), SAFE)
        html = (ROOT / 'Блэк-Крик_герои.html').read_text(encoding='utf-8-sig')
        for secret in ('Элайджа', 'Тысячеликий', 'Щит', 'npc-', 'gm-truth'):
            self.assertNotIn(secret, exported)
            self.assertNotIn(secret, html)
        self.assertEqual(html.count('class="sheet-start"'), 5)
        self.assertIn('совпали отпуска', exported)
        self.assertIn('объехать Америку', exported)
        self.assertIn('арендовали RV на четыре недели', exported)


if __name__ == '__main__':
    unittest.main()
