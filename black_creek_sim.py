"""Ten deterministic transition cases, with no dice and no SWADE combat claims."""
import io
from pathlib import Path
import unittest
from black_creek_rules import Ritual, Person


def play(key):
    r = Ritual()
    events = []
    if key == 'A':
        r.activate()
        for _ in range(6): r.finish_round()
        events.append('Люди добровольно продолжают шесть раундов. Шоггот вышел, Щит пал.')
        assert r.phase == 'выход' and not r.shield
    elif key == 'B':
        r.conductor.near = False
        assert not r.activate()
        events.append('По условию кейса мать и сын приняли защиту до конца окна. Без мальчика чтение не начинается.')
    elif key in ('C', 'D', 'I'):
        r.activate()
        for _ in range(5): r.finish_round()
        if key == 'C':
            r.responders[0].willing = False
            events.append('Сара согласилась перестать отвечать; второго голоса не осталось.')
        elif key == 'D':
            r.reader.willing = False
            events.append('Рид согласился остановиться; остальные не начали подмену.')
        else:
            r.conductor.near = False
            events.append('Билл и герои по условию кейса успели вывести мальчика; путь свободен, он согласен уйти.')
        r.finish_round()
        r.finish_round()
        assert r.phase == 'сорван' and r.shield
        events.append('Два полных раунда разрыва погасили связь. Сегодня повторного начала нет.')
    elif key == 'E':
        r.activate()
        r.finish_round()
        r.interrupt()
        r.finish_round()
        assert r.broken_rounds == 0
        for _ in range(6): r.finish_round()
        assert r.phase == 'выход'
        events.append('Мимолётный сбой сбросил прогресс, но герои ушли. Шесть новых раундов завершили призыв.')
    elif key == 'F':
        r.responders[0].willing = False
        r.responders.append(Person('Другой хранитель'))
        assert r.activate()
        for _ in range(6): r.finish_round()
        events.append('Другой заранее подготовленный взрослый действительно заменил отказавшуюся Сару.')
        assert r.phase == 'выход'
    elif key == 'G':
        assert not r.activate(hour=2705 / 60)
        events.append('Окно пропущено. Заново начать после 21:05 нельзя.')
    elif key == 'H':
        r.activate()
        r.finish_round()
        r.change_reader(Person('Кларк'))
        r.responders = [Person('Сара'), Person('Подготовленный хранитель')]
        r.finish_round()
        assert r.progress == 0
        for _ in range(6): r.finish_round()
        events.append('Кларк заменил Рида, а хранитель — Кларка в ответах. Замена чтеца сбила порядок; потом прочли заново.')
    elif key == 'J':
        r.activate()
        for _ in range(6): r.finish_round()
        r.reader.willing = False
        r.conductor.near = False
        r.finish_round()
        events.append('После выхода голоса замолчали, ребёнок ушёл. Щит от этого не восстановился.')
        assert not r.shield and r.phase == 'выход'
    return r, events


def main():
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent), pattern='test_black_creek*.py')
    result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=2).run(suite)
    if not result.wasSuccessful():
        for name, trace in result.errors + result.failures: print(name, trace)
        raise SystemExit(1)
    lines = ['# Блэк-Крик — проверки устного обряда 3.4', '',
             '10 детерминированных тест-кейсов переходов, без бросков. Это не игра с людьми, не симуляция боевого баланса SWADE и не измерение длительности сессии. Решения NPC, доступность людей, расстояние и успешное перемещение заданы условиями кейса; модель не решает их за игроков.', '',
             '| Кейс | Итог | Щит |', '|---|---|---|']
    details = []
    for key in 'ABCDEFGHIJ':
        r, events = play(key)
        print(key, 'OK', r.phase, 'Shield:', r.shield)
        lines.append(f'| {key} | {r.phase} | {"сохранён" if r.shield else "пал"} |')
        details.extend([f'## {key}', '', *events, ''])
    lines += ['', f'Автоматизированных проверок: {result.testsRun}; ошибок и провалов: 0.', '', *details,
              'Старые проверки предметного обряда 3.3 сохранены в archive и к текущему канону не применяются.']
    (Path(__file__).resolve().parent / 'Блэк-Крик_тестовые_прогоны.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('Regression cases:', result.testsRun, 'OK')


if __name__ == '__main__':
    main()
