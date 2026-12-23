"""Limited model of a spoken ritual. Not a SWADE engine or proof of the plot."""
from dataclasses import dataclass, field
from pathlib import Path
import re

SCENARIO = Path(__file__).with_name('Блэк-Крик_сценарий.md')
PARAMETERS = {
    'Полных раундов чтения': 'target',
    'Взрослых отвечающих': 'responders',
    'Полных раундов разрыва': 'break_rounds',
    'Близость к чтецу, клетки': 'range_cells',
    'Подготовка и путь Марка, минуты': 'police_travel_minutes',
    'Начало окна, минуты от T0': 'window_start',
    'Конец окна, минуты от T0': 'window_end',
}


@dataclass(frozen=True)
class Rules:
    target: int
    responders: int
    break_rounds: int
    range_cells: int
    police_travel_minutes: int
    window_start: int
    window_end: int


def load_rules(path=SCENARIO):
    doc = Path(path).read_text(encoding='utf-8-sig')
    values = {}
    for label, key in PARAMETERS.items():
        found = re.findall(r'^\| ' + re.escape(label) + r' \| (\d+) \|$', doc, re.M)
        if len(found) != 1:
            raise ValueError(f'Expected one numeric row: {label}')
        values[key] = int(found[0])
    return Rules(**values)


def in_activation_window(hour, *, rules=None):
    rules = rules or load_rules()
    return rules.window_start <= hour * 60 < rules.window_end


def father_search_location(hour, *, route_received_at=None, route_open=True, rules=None):
    if route_received_at is None or hour < route_received_at:
        return 'ищет подъезд'
    if not route_open:
        return 'путь закрыт'
    rules = rules or load_rules()
    if (hour - route_received_at) * 60 < rules.police_travel_minutes:
        return 'готовится/едет'
    return 'у машины'


@dataclass
class Person:
    name: str
    adult: bool = True
    conscious: bool = True
    near: bool = True
    hears: bool = True
    willing: bool = True
    knows: bool = True
    acted: bool = True

    @property
    def can_chant(self):
        return all((self.adult, self.conscious, self.near, self.hears,
                    self.willing, self.knows, self.acted))


@dataclass
class Ritual:
    rules: Rules = field(default_factory=load_rules)
    reader: Person = field(default_factory=lambda: Person('Рид'))
    responders: list = field(default_factory=lambda: [Person('Сара'), Person('Кларк')])
    conductor: Person = field(default_factory=lambda: Person('Элайджа', adult=False))
    phase: str = 'ожидание'
    progress: int = 0
    broken_rounds: int = 0
    elapsed: int = 0
    shield: bool = True
    interrupted: bool = False

    @property
    def ready(self):
        # Physical range, consent and actions are supplied premises, not simulated combat.
        child = self.conductor
        if not (child.conscious and child.near and child.hears):
            return False
        if self.reader.name == child.name or not self.reader.can_chant:
            return False
        voices = {p.name for p in self.responders if p.can_chant
                  and p.name not in (self.reader.name, child.name)}
        return len(voices) >= self.rules.responders

    def activate(self, hour=45):
        if self.phase != 'ожидание' or not self.ready or not in_activation_window(hour, rules=self.rules):
            return False
        self.phase = 'чтение'
        return True

    def interrupt(self):
        if self.phase == 'чтение':
            self.interrupted = True
            self.progress = 0

    def change_reader(self, person):
        if person.name != self.reader.name:
            self.interrupt()
        self.reader = person

    def finish_round(self, *, full_break=True):
        """full_break states whether missing conditions lasted this entire round.

        A momentary interruption resets progress but cannot invent two complete
        rounds without participation. The caller must track actual actions/timing.
        """
        if self.phase != 'чтение':
            return
        self.elapsed += 1
        if self.ready and not self.interrupted:
            self.progress += 1
            self.broken_rounds = 0
            if self.progress >= self.rules.target:
                self.phase = 'выход'
                self.shield = False
        else:
            self.progress = 0
            self.broken_rounds = self.broken_rounds + 1 if not self.ready and full_break else 0
            if self.broken_rounds >= self.rules.break_rounds:
                self.phase = 'сорван'
        self.interrupted = False
