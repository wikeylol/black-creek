"""Ten deterministic transition cases, with no dice and no SWADE combat claims."""
import io
from pathlib import Path
import unittest
from black_creek_rules import Ritual, Person


def play(key):
    r = Ritual()
    guests = [Person('Алекс', bound=False), Person('Нора', bound=False)]
    if key == 'A':
        r.responders = [Person('Сара'), Person('Кларк')]
        assert not r.activate() and r.shield
        return r, ['Герои уехали. Сара и Кларк не могут ответить за них.']
    if key == 'B':
        r.responders = [guests[0], Person('Охранник')]
        assert not r.activate() and r.shield
        return r, ['Согласен один гость. Местный охранник не заменяет второго.']
    r.responders = guests
    if key == 'C':
        guests[1].informed = False
        assert not r.activate() and r.shield
        return r, ['Гостю не сказали о потере защиты. Повторение слов вслепую не считается согласием.']
    if key == 'D':
        r.conductor.near = False
        assert not r.activate() and r.shield
        return r, ['Двое согласны, но Элайджа в другом месте. Чтение невозможно.']

    assert r.activate()
    for _ in range(5):
        r.finish_round()
    assert r.shield and r.progress == 5
    if key == 'E':
        guests[0].willing = False
        r.finish_round()
        assert r.progress == 0 and r.shield and not r.activate()
        return r, ['Услышав голос отца, один из двоих по условию кейса отказался перед последним ответом. Призыв сорван.']
    if key == 'F':
        r.conductor.near = False
        r.finish_round()
        assert r.progress == 0 and r.shield and not r.activate()
        return r, ['Элайджа согласился уйти и смог выйти вместе с Биллом. Счёт обнулился.']
    if key in ('G', 'H'):
        if key == 'G':
            r.interrupt()
            event = 'После сбоя те же участники решили сразу начать сначала.'
        else:
            r.change_reader(Person('Кларк'))
            event = 'Кларк заменил Рида и начал с первой строки. Гости снова согласились.'
        r.finish_round()
        assert r.progress == 0 and r.activate()
        for _ in range(6):
            r.finish_round()
        assert r.phase == 'выход' and not r.shield
        return r, [event + ' Шесть новых раундов завершили призыв.']
    if key == 'I':
        guests[0].willing = False
        r.responders.append(Person('Бен', bound=False))
        r.finish_round()
        assert r.phase == 'выход' and not r.shield
        return r, ['Третий осведомлённый гость добровольно ответил вовремя вместо отказавшегося.']
    assert key == 'J'
    r.finish_round()
    r.reader.willing = False
    r.conductor.near = False
    r.finish_round()
    assert r.phase == 'выход' and not r.shield
    return r, ['Двое гостей ответили шесть раз. После выхода уход мальчика и молчание чтеца не вернули Щит.']


def main():
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent), pattern='test_black_creek*.py')
    result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=2).run(suite)
    if not result.wasSuccessful():
        for name, trace in result.errors + result.failures: print(name, trace)
        raise SystemExit(1)
    lines = ['# Блэк-Крик — проверки устного обряда 3.6', '',
             '10 детерминированных тест-кейсов переходов, без бросков. Это не игра с людьми, не симуляция боевого баланса SWADE и не измерение длительности сессии. Решения NPC, доступность людей, расстояние и успешное перемещение заданы условиями кейса; модель не решает их за игроков. Голоса в сцене описаны в тексте и не добавляют ответов.', '',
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
