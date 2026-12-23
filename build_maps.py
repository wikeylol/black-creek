"""Draw consistent SVG location maps. No external packages or network required."""
from html import escape
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'assets/maps'

TOWN = {
    'motel': (180, 325, 'Мотель Хелен'),
    'workshop': (180, 520, 'Мастерская Гарри'),
    'church': (300, 255, 'Церковь Св. Марка'),
    'sheriff': (300, 535, 'Участок шерифа'),
    'bill': (455, 650, 'Дом Билла'),
    'diner': (585, 520, 'Закусочная Мэгги'),
    'store': (705, 325, 'Магазин Уолтера'),
    'wards': (945, 265, 'Дом Уордов'),
    'evelyn': (1060, 265, 'Эвелин'),
    'radio': (950, 605, 'Дом Рика · радио'),
}


def text(x, y, label, size=19, cls='', anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}" text-anchor="{anchor}">{escape(label)}</text>'


def start(title, subtitle, current=None):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 860" role="img" aria-labelledby="title desc">',
             f'<title id="title">{escape(title)}</title><desc id="desc">{escape(subtitle)}</desc>',
             '<defs><pattern id="trees" width="84" height="76" patternUnits="userSpaceOnUse"><path d="M20 12l-11 21h7l-12 19h32L24 33h7Z M62 40l-9 17h6l-10 15h27L66 57h5Z" fill="#315647" opacity=".33"/></pattern></defs>',
             '<style>text{font-family:Arial,"DejaVu Sans",sans-serif;fill:#263e35}.muted{fill:#61746a}.road-label{fill:#755b36;font-weight:700;letter-spacing:1px}.small{fill:#65756b}.water{fill:none;stroke:#699fa3;stroke-width:14;opacity:.65}.road{fill:none;stroke:#c4ad7c;stroke-width:38;stroke-linejoin:round;stroke-linecap:round}.center{fill:none;stroke:#f8f0d7;stroke-width:2;stroke-dasharray:10 12}.walk{fill:none;stroke:#d0c4a6;stroke-width:8}.route{fill:none;stroke:#9b4e3b;stroke-width:5;stroke-dasharray:9 7}.pin{fill:#a73e36;stroke:#fff8e9;stroke-width:4}</style>',
             '<rect width="1200" height="860" fill="#edf0df"/><rect y="165" width="1200" height="610" fill="url(#trees)"/>',
             '<rect width="1200" height="155" fill="#183b32"/>',
             f'<text x="44" y="61" font-family="Arial,sans-serif" font-size="35" font-weight="700" letter-spacing="3" style="fill:#fff8e9">{escape(title)}</text>',
             f'<text x="44" y="96" font-family="Arial,sans-serif" font-size="18" style="fill:#d6e1d1">{escape(subtitle)}</text>']
    if current:
        parts.append(f'<text x="44" y="133" font-family="Arial,sans-serif" font-size="19" font-weight="700" style="fill:#f4c59c">СЕЙЧАС: {escape(current)}</text>')
    else:
        parts.append('<text x="44" y="133" font-family="Arial,sans-serif" font-size="18" style="fill:#d6e1d1">Ориентиры для путешественников</text>')
    return parts


def pin(x, y):
    return f'<circle cx="{x}" cy="{y}" r="47" fill="#bc493b" opacity=".14"/><circle cx="{x}" cy="{y}" r="39" fill="none" stroke="#a73e36" stroke-width="5"/><path class="pin" d="M{x} {y-35}l-13-25h26Z"/>'


def finish(parts, footnote):
    parts += ['<rect y="776" width="1200" height="84" fill="#e3e6d3"/>',
              text(42, 810, footnote, 17),
              text(42, 840, 'Схема не в масштабе · красная отметка — место текущего эпизода', 16, 'muted'),
              '</svg>']
    return '\n'.join(parts) + '\n'


def town(current=None):
    label = TOWN[current][2] if current in TOWN else ('Въезд с северной дороги' if current == 'arrival' else None)
    p = start('БЛЭК-КРИК', 'Три улицы · горная долина Западной Виргинии', label)
    p += ['<path d="M65 230Q15 305 100 420H1110 M380 205V697 M850 205V697" class="road"/>',
          '<path d="M65 230Q15 305 100 420H1110 M380 205V697 M850 205V697" class="center"/>',
          '<path d="M0 730Q150 690 300 735T600 730T900 735T1200 710" class="water"/>',
          text(67, 202, 'К северной дороге', 17), text(67, 224, 'и развилке к шахте', 17),
          text(450, 404, 'ГЛАВНАЯ УЛИЦА · 600 м', 17, 'road-label'),
          '<g transform="translate(402 640) rotate(-90)">' + text(0, 0, 'ЦЕРКОВНЫЙ ПЕРЕУЛОК · 300 м', 17, 'road-label') + '</g>',
          '<g transform="translate(829 650) rotate(-90)">' + text(0, 0, 'СОСНОВАЯ УЛИЦА · 350 м', 17, 'road-label') + '</g>',
          '<path d="M1137 235v-49l-9 15m9-15 9 15" fill="none" stroke="#263e35" stroke-width="3"/>', text(1137, 177, 'С', 20, anchor='middle')]
    # Private drives and paths do not create additional streets.
    for key, (x, y, name) in TOWN.items():
        if key in ('church', 'sheriff', 'bill'):
            road_x, road_y = 380, y
        elif key in ('wards', 'evelyn', 'radio'):
            road_x, road_y = 850, y
        else:
            road_x, road_y = x, 420
        p.append(f'<path d="M{x} {y}L{road_x} {road_y}" class="walk"/>')
        p += [f'<rect x="{x-33}" y="{y-23}" width="66" height="46" rx="5" fill="#f9f3df" stroke="#6b7963" stroke-width="2"/>',
              f'<path d="M{x-39} {y-22}L{x} {y-43}L{x+39} {y-22}Z" fill="#7e8770"/>',
              text(x, y+7, str(list(TOWN).index(key)+1), 21, anchor='middle')]
        if key == 'radio':
            p.append(f'<path d="M{x+35} {y-20}v-53m-16 12h32m-26-12h20" stroke="#53675a" stroke-width="3"/>')
        p.append(text(x, y+53, name, 17, anchor='middle'))
    for x, y in ((485, 305), (585, 305), (685, 650), (555, 650), (1040, 510)):
        p.append(f'<rect x="{x-20}" y="{y-16}" width="40" height="32" rx="3" fill="#c6ceb5" stroke="#91a184"/><path d="M{x-25} {y-16}l25-15 25 15Z" fill="#98a68b"/>')
    if current in TOWN:
        p.append(pin(*TOWN[current][:2]))
    elif current == 'arrival':
        p.append(pin(105, 420))
    return finish(p, 'От Мэгги: дом Уордов 3 минуты · радио Рика 5 минут · церковь 5 минут пешком.')


def region(current):
    names = {'road': 'Встреча с мальчиком', 'pickup': 'Пикап на обочине',
             'caves': 'Пещеры и обнаруженный ход', 'mine': 'Старая шахта'}
    subtitle = ('Дорожные расстояния от центра города; лесные — от пикапа' if current == 'caves'
                else 'Расстояния по дорогам от центра города · схема не в масштабе')
    p = start('ОКРЕСТНОСТИ БЛЭК-КРИКА', subtitle, names[current])
    p += ['<path d="M1070 191L920 230L860 280L780 370Q720 480 830 570L885 680" class="road"/>',
          '<path d="M1070 191L920 230L860 280L780 370Q720 480 830 570L885 680" class="center"/>',
          '<path d="M838 590Q660 690 470 575L360 540" class="road"/>',
          text(585, 190, 'М · встреча с мальчиком', 20), text(585, 214, '500 м за северным съездом', 16),
          text(910, 289, 'N · северный съезд', 19), text(910, 312, '12 км от центра', 17),
          '<rect x="806" y="654" width="198" height="65" rx="10" fill="#f9f3df" stroke="#75866c" stroke-width="2"/>',
          text(905, 682, 'БЛЭК-КРИК', 24, anchor='middle'), text(905, 706, 'три улицы', 17, anchor='middle'),
          '<path d="M322 539l38-35 38 35v37h-76Z" fill="#747b68"/>',
          text(355, 613, 'Старая шахта', 22, anchor='middle'), text(355, 639, '3 км к северо-западу от центра', 17, anchor='middle'),
          text(580, 690, 'Отдельная подъездная дорога', 17, anchor='middle')]
    if current in ('pickup', 'caves'):
        p += [text(845, 407, 'Около 8 км', 18), text(845, 431, 'от съезда до пикапа', 17),
              text(850, 525, '4 км от центра', 18),
              '<rect x="756" y="354" width="53" height="25" rx="4" fill="#3e5d4b" stroke="#f9f3df" stroke-width="3"/>',
              text(708, 336, 'C · пикап', 21), text(708, 359, 'карман у дороги', 16)]
    if current == 'caves':
        p += ['<path d="M760 370Q660 300 568 363 M542 399Q420 413 369 503" class="route"/>',
              '<path d="M516 399Q550 324 584 399Z" fill="#4a5a49"/>',
              text(562, 308, '600 м по лесу', 19, anchor='middle'),
              text(550, 437, 'Пещеры', 21, anchor='middle'),
              text(475, 469, '400 м к водосбросу', 19, anchor='middle'),
              text(470, 494, 'подземный ход', 16, anchor='middle')]
    coords = {'road': (920, 230), 'pickup': (780, 370), 'caves': (550, 380), 'mine': (360, 540)}
    p.append(pin(*coords[current]))
    note = 'Пещеры и подземный ход нанесены после их обнаружения.' if current == 'caves' else 'Названия мест не означают, что герои уже знают происходящее там.'
    return finish(p, note)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = {'town-overview.svg': town()}
    for place in ('arrival', 'diner', 'radio', 'church', 'wards', 'workshop', 'store', 'sheriff', 'motel'):
        files[f'town-{place}.svg'] = town(place)
    for place in ('road', 'pickup', 'caves', 'mine'):
        files[f'region-{place}.svg'] = region(place)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding='utf-8')
    records = [{'file': f'assets/maps/{name}', 'kind': 'location-map',
                'revealsCavePassage': name == 'region-caves.svg'} for name in files]
    (OUT / 'manifest.json').write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Built {len(files)} SVG location maps.')


if __name__ == '__main__':
    main()
