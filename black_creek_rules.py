"""Limited model of the scenario's house rules, not a SWADE combat engine."""
from dataclasses import dataclass, field
from pathlib import Path
import re


SCENARIO = Path(__file__).with_name('Блэк-Крик_сценарий.md')
PARAMETERS = {
    'Предел открытия': 'target',
    'Предел попытки в раундах': 'limit',
    'Раунды закрепления': 'settling',
    'Полные раунды изоляции': 'isolation',
    'Жетоны на станции А': 'work_a',
    'Жетоны на станции Б': 'work_b',
    'Операции разрушения Опоры': 'core_actions',
    'Рычаги на станции А': 'levers_a',
    'Рычаги на станции Б': 'levers_b',
    'Круг — А, клетки': 'distance_a',
    'А — Б, клетки': 'distance_ab',
    'Круг — Б через камеру, клетки': 'distance_b',
    'Замена одной катушки, часы': 'replace_one',
    'Замена двух катушек, часы': 'replace_two',
    'Замена разъёма станции, часы': 'connector_hours',
    'Подготовка и путь Марка, минуты': 'police_travel_minutes',
    'Отправка катушек, минуты от T0': 'delivery_start',
    'Прибытие катушек, минуты от T0': 'delivery_arrival',
    'Начало монтажа, минуты от T0': 'install_start',
    'Конец испытания, минуты от T0': 'install_finish',
    'Начало окна, минуты от T0': 'window_start',
    'Конец окна, минуты от T0': 'window_end',
}


@dataclass(frozen=True)
class Rules:
    target: int
    limit: int
    settling: int
    isolation: int
    work_a: int
    work_b: int
    core_actions: int
    levers_a: int
    levers_b: int
    distance_a: int
    distance_ab: int
    distance_b: int
    replace_one: int
    replace_two: int
    connector_hours: int
    police_travel_minutes: int
    delivery_start: int
    delivery_arrival: int
    install_start: int
    install_finish: int
    window_start: int
    window_end: int


def load_rules(path=SCENARIO):
    """Read the actual GM numeric table; do not pretend to interpret all prose."""
    doc = Path(path).read_text(encoding='utf-8')
    values = {}
    for label, attribute in PARAMETERS.items():
        matches = re.findall(r'^\| ' + re.escape(label) + r' \| (\d+) \|$', doc, re.M)
        if len(matches) != 1:
            raise ValueError(f'Expected one numeric scenario row: {label}')
        values[attribute] = int(matches[0])
    return Rules(**values)


def equipment_at(hour, *, rules=None):
    """Hours from T0 midnight; T+1 17:30 is 41.5. Thresholds come from MD."""
    rules = rules or load_rules()
    minute = hour * 60
    if minute < rules.delivery_start:
        return 'церковь'
    if minute < rules.delivery_arrival:
        return 'перевозка'
    if minute < rules.install_start:
        return 'склад'
    if minute < rules.install_finish:
        return 'монтаж/испытание'
    return 'станции'


def in_activation_window(hour, *, rules=None):
    """First activation only; a running attempt has its separate round limit."""
    rules = rules or load_rules()
    return rules.window_start <= hour * 60 < rules.window_end


def father_search_location(hour, *, route_received_at=None, route_open=True, rules=None):
    """Only information and road travel; arriving does not discover the cave body.

    Hours are measured from T0 midnight. Who supplied the actual route, availability
    of officers, the trail search and body discovery remain narrative premises.
    """
    if route_received_at is None or hour < route_received_at:
        return 'ищет подъезд'
    if not route_open:
        return 'путь закрыт'
    rules = rules or load_rules()
    if (hour - route_received_at) * 60 < rules.police_travel_minutes:
        return 'готовится/едет'
    return 'у машины'


def replacement_finish(discovered, *, coils=0, connectors=0, harry=True,
                       access=True, parts=True, rules=None):
    """Resource availability is a supplied premise, not an inferred NPC decision."""
    if coils not in (0, 1, 2) or connectors not in (0, 1, 2):
        raise ValueError('There are only two stations')
    if not access or not parts or (coils and not harry):
        return None
    rules = rules or load_rules()
    hours = {0: 0, 1: rules.replace_one, 2: rules.replace_two}[coils]
    return discovered + hours + connectors * rules.connector_hours


@dataclass
class Witness:
    ready: bool = True
    consenting: bool = True
    conscious: bool = True
    at_plate: bool = True

    @property
    def available(self):
        return self.ready and self.consenting and self.conscious and self.at_plate


@dataclass
class Ritual:
    rules: Rules = field(default_factory=load_rules)
    phase: str = 'ожидание'
    progress: int = 0
    elapsed: int = 0
    settling_elapsed: int = 0
    away_full: int = 0
    locked: bool = False
    started: bool = False
    core_intact: bool = True
    core_steps: int = 0
    conductor: bool = True
    shield: bool = True
    coils: dict = field(default_factory=lambda: {'А': True, 'Б': True})
    switches: dict = field(default_factory=lambda: {'А': True, 'Б': True})
    work: dict = field(default_factory=lambda: {'А': 0, 'Б': 0})
    witnesses: dict = field(default_factory=dict)
    eligible: set = field(default_factory=set)
    gifts: set = field(default_factory=set)
    control_broken: bool = False
    criticals: int = 0

    def activate(self, *, in_window=True):
        if (not in_window or self.locked or self.phase != 'ожидание'
                or not self.core_intact or not self.conductor
                or not self.powered):
            return False
        self.started = True
        self.phase = 'призыв'
        self.work = {'А': 0, 'Б': 0}
        return True

    @property
    def powered(self):
        return (not self.locked and self.core_intact
                and all(self.coils[s] and self.switches[s] for s in ('А', 'Б')))

    @property
    def provisional_control(self):
        return self.phase == 'проявление' and not self.control_broken and bool(self.eligible)

    def toggle(self, station, enabled):
        if enabled and (self.work[station] or not self.coils[station]):
            return False
        if self.locked:
            return False
        self.switches[station] = enabled
        return True

    def work_at(self, station, tokens):
        if self.phase not in ('ожидание', 'призыв', 'проявление') or self.locked:
            return False
        cap = self.rules.work_a if station == 'А' else self.rules.work_b
        self.work[station] = min(cap, self.work[station] + max(0, tokens))
        if self.work[station]:
            self.switches[station] = False
        if self.work['А'] == self.rules.work_a and self.work['Б'] == self.rules.work_b:
            if self.started:
                self.close()
        return True

    def undo_at(self, station):
        if (self.locked or self.phase not in ('ожидание', 'призыв', 'проявление')
                or not self.work[station] or not self.coils[station]):
            return False
        self.work[station] -= 1
        if self.work[station] == 0:
            self.switches[station] = True
        return True

    def record_critical(self, station, *, under_voltage):
        if (under_voltage and self.phase == 'призыв'
                and self.coils[station] and self.switches[station]):
            self.criticals += 1

    def contact(self, name, success, *, outsider=True):
        if self.phase != 'призыв' or not outsider or not success:
            return False
        self.witnesses[name] = Witness()
        return True

    def update_witness(self, name, **changes):
        witness = self.witnesses[name]
        for key, value in changes.items():
            setattr(witness, key, value)
        if self.phase in ('призыв', 'проявление') and not witness.available:
            witness.ready = False
        if self.phase == 'проявление' and not witness.available:
            self.eligible.discard(name)

    def withdraw(self, name):
        self.update_witness(name, consenting=False)

    def set_conductor(self, present):
        self.conductor = present
        if self.phase == 'проявление' and not present:
            self.control_broken = True

    def close(self):
        self.phase = 'закрыт'
        self.shield = self.core_intact
        self.locked = self.started
        self.eligible.clear()
        self.gifts.clear()
        self.criticals = 0

    def damage_core(self, success):
        if not success or not self.core_intact:
            return False
        self.core_steps += 1
        if self.core_steps >= self.rules.core_actions:
            self.core_intact = False
            self.close()
        return True

    def finish_round(self, *, conductor=None, full_absence=False):
        if conductor is not None:
            self.set_conductor(conductor)
        if self.phase not in ('призыв', 'проявление'):
            return
        self.elapsed += 1
        if self.phase == 'проявление':
            self.settling_elapsed += 1
            self.eligible.intersection_update(
                name for name, witness in self.witnesses.items() if witness.available)
            if self.settling_elapsed >= self.rules.settling:
                if self.provisional_control:
                    self.phase = 'управляемый'
                    self.shield = False  # Release consumes the barrier even with a binding pact.
                    self.gifts = set(self.eligible)
                else:
                    self.phase = 'неуправляемый'
                    self.shield = False
            return
        self.away_full = self.away_full + 1 if not self.conductor and full_absence else 0
        if self.away_full >= self.rules.isolation:
            self.close()
            return
        if self.conductor and self.powered:
            self.progress = min(self.rules.target, self.progress + 1 + self.criticals)
        self.criticals = 0
        if self.progress >= self.rules.target:
            self.phase = 'проявление'
            self.eligible = {name for name, witness in self.witnesses.items() if witness.available}
            self.control_broken = not self.conductor
        elif self.elapsed >= self.rules.limit:
            self.close()
