#!/usr/bin/env python3
"""Deterministic scenario-path smoke tests for Black Creek 3.3.
Not a full SWADE engine or a real player playtest. Simulates key trait rolls,
raises, Bennies, choice/state transitions and ritual clock; writes an MD report.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from random import Random
import io
import unittest

from black_creek_rules import Ritual, father_search_location, equipment_at, in_activation_window, replacement_finish

SKILLS={
  'Ник': {'Вождение':8,'Ремонт':10,'Электроника':6,'Внимание':6,'Атлетика':6,'Убеждение':4,'Характер':4},
  'Лия': {'Вождение':4,'Ремонт':4,'Электроника':4,'Внимание':8,'Расследование':8,'Убеждение':8,'Скрытность':6,'Оккультизм':6,'Характер':8,'Атлетика':6},
  'Анна': {'Лечение':8,'Внимание':8,'Убеждение':6,'Атлетика':6,'Выживание':6,'Вождение':4,'Характер':8,'Ремонт':4,'Электроника':4},
  'Марк': {'Внимание':6,'Запугивание':8,'Драка':6,'Стрельба':8,'Атлетика':6,'Ремонт':4,'Убеждение':6,'Характер':6},
  'Оливер': {'Электроника':10,'Ремонт':6,'Расследование':8,'Выживание':6,'Оккультизм':6,'Внимание':6,'Убеждение':4,'Атлетика':6,'Характер':6}
}
for traits in SKILLS.values():
    traits['Сила'] = 6

@dataclass
class Roll:
    total:int
    first:int
    wild:int
    success:bool
    raises:int
    critical:bool
    die:int
    mod:int

def ace(rng:Random, d:int):
    v=0
    first=None
    for _ in range(30):
        n=rng.randint(1,d)
        if first is None:first=n
        v+=n
        if n<d:break
    return v,first

@dataclass
class Test:
    title:str
    party:list[str]
    seed:int
    rng:Random=field(init=False)
    events:list[str]=field(default_factory=list)
    benny:dict=field(init=False)
    state:str='не завершён'
    shield:bool=True
    ritual_progress:int=0
    clues:set=field(default_factory=set)
    binding:set=field(default_factory=set)
    ritual:Ritual=field(init=False)
    positions:dict=field(default_factory=dict)
    travel:dict=field(default_factory=dict)
    shaken:set=field(default_factory=set)
    _fails:int=0
    def __post_init__(self):
        self.rng=Random(self.seed)
        self.benny={k:3 for k in self.party}
        self.ritual=Ritual()
    def say(self,s):self.events.append(s)
    def roll(self,actor,skill,mod=0,reroll=False):
        die=SKILLS[actor].get(skill,4)
        if skill not in SKILLS[actor]:mod-=2  # SWADE: untrained d4−2; Wild d6 also suffers −2
        a,af=ace(self.rng,die);w,wf=ace(self.rng,6)
        val=max(a,w)+mod
        return Roll(val,af,wf,val>=4,max(0,(val-4)//4) if val>=4 else 0,af==1 and wf==1,die,mod)
    def check(self,actor,skill,mod=0,reroll=False,context=''):
        r=self.roll(actor,skill,mod)
        before=f'({r.first} на d{r.die} / {r.wild} на d6, mod {r.mod:+})'
        if not r.success and not r.critical and reroll and self.benny[actor]>0:
            self.benny[actor]-=1
            r2=self.roll(actor,skill,mod)
            self.say(f'{context}: {actor}, {skill} {r.total} {before} — провал; бенни → {r2.total} '+('успех' if r2.success else 'провал'))
            r=r2
        else:
            self.say(f'{context}: {actor}, {skill} {r.total} {before} — '+('подъём' if r.raises else 'успех' if r.success else 'критический провал' if r.critical else 'провал'))
        if not r.success:self._fails+=1
        return r
    def gather(self,*clues):
        for c in clues:self.clues.add(c)
        self.say('Полученные без броска сведения: '+', '.join(clues)+'.')
    def radio(self,actor):
        self.check(actor,'Электроника',reroll=True,context='Связь с Огайо')
        self.gather('глобальные разрушения по радио')
        self.say('Если настройка не удалась, герои пользуются оставленным списком частот; контакт с Майклом не блокируется.')
    def outdoors(self, actor):
        self.check(actor,'Выживание',reroll=True,context='Разрушенная северная дорога')
        self.gather('катастрофа за границей Щита')
        self.say('Группа видит брошенные машины и сломанный мост. Волшебного возврата в город нет.')
    def begin(self, hour=None):
        if self.ritual.phase == 'ожидание':
            hour = self.ritual.rules.window_start / 60 if hour is None else hour
            assert self.ritual.activate(in_window=in_activation_window(hour)), 'Не выполнены условия активации или пропущено окно'
            self.say('Условие кейса: наступило окно в T+1, 21:00. Первая активация: Открытие 0/6; общий предел 12 раундов с паузами.')

    def move_to(self, actor, station):
        if self.positions.get(actor, 'круг') == station:
            return True
        if actor not in self.travel:
            current = self.positions.get(actor, 'круг')
            distance = (self.ritual.rules.distance_ab if current in ('А', 'Б') else
                        self.ritual.rules.distance_a if station == 'А' else self.ritual.rules.distance_b)
            self.travel[actor] = distance
        distance = self.travel[actor]
        self.travel[actor] = max(0, distance - 6)
        self.say(f'{actor}: движение к {station}, пройдено {min(6, distance)} клеток; работа в этот ход не моделируется.')
        if self.travel[actor] == 0:
            self.positions[actor] = station
            del self.travel[actor]
        return False

    def work_turn(self, actor, station):
        if not self.move_to(actor, station):
            return
        cap = self.ritual.rules.work_a if station == 'А' else self.ritual.rules.work_b
        if self.ritual.work[station] >= cap:
            return
        skill = max(('Электроника', 'Ремонт'), key=lambda s: SKILLS[actor].get(s, 0))
        live = self.ritual.coils[station] and self.ritual.switches[station]
        roll = self.check(actor, skill, context=f'Раунд {self.ritual.elapsed + 1}, станция {station}')
        if roll.critical:
            self.ritual.record_critical(station, under_voltage=live)
        if roll.success:
            self.ritual.work_at(station, 1 + roll.raises)
        self.say(f'Операции: А {self.ritual.work["А"]}/2, Б {self.ritual.work["Б"]}/2; цепь '+('включена.' if self.ritual.powered else 'приостановлена.'))

    def end_round(self, **kwargs):
        if self.ritual.phase == 'проявление' and not self.ritual.provisional_control:
            local = [a for a in self.party if self.positions.get(a, 'круг') == 'круг']
            if local:
                self.check(local[self.ritual.elapsed % len(local)], 'Атлетика', context='Рельеф в центральном зале')
        self.ritual.finish_round(**kwargs)
        self.ritual_progress = self.ritual.progress
        self.shield = self.ritual.shield
        self.say(f'Конец раунда: время {self.ritual.elapsed}, Открытие {self.ritual.progress}/6; {self.ritual.phase}.')

    def result(self):
        self.shield = self.ritual.shield
        self.binding = set(self.ritual.gifts)
        if self.ritual.phase == 'закрыт':
            self.state = 'призыв сорван, Щит сохранён' if self.shield else 'призыв сорван, Щит разрушен'
        elif self.ritual.phase == 'управляемый':
            self.state = 'управляемый аватар; Щит утрачен; всадники: ' + ', '.join(sorted(self.binding))
        elif self.ritual.phase == 'неуправляемый':
            self.state = 'неуправляемое проявление; эвакуация'
        else:
            raise AssertionError('Незавершённая попытка: ' + self.ritual.phase)

    def shield_task(self, station_team):
        self.begin()
        self.say('Условие тест-кейса: охрана отведена переговорами; контрдействия охраны проверяются отдельно. Все начинают у круга.')
        while self.ritual.phase in ('призыв', 'проявление'):
            for index, actor in enumerate(station_team):
                self.work_turn(actor, 'А' if index % 2 == 0 else 'Б')
                if self.ritual.phase == 'закрыт':
                    break
            if self.ritual.phase != 'закрыт':
                self.end_round()
        self.result()
        return self.ritual.phase == 'закрыт' and self.shield

    def break_core(self, actors):
        self.begin()
        self.say('Условие: тяжёлый инструмент и доступ к общему валу; сначала обе блокировки, затем сердечник.')
        while self.ritual.phase in ('призыв', 'проявление'):
            for actor in actors:
                skill = 'Ремонт' if SKILLS[actor].get('Ремонт', 0) >= 6 else 'Сила'
                roll = self.check(actor, skill, reroll=True, context=f'Операция Опоры {self.ritual.core_steps + 1}')
                self.ritual.damage_core(roll.success)
                if self.ritual.phase == 'закрыт':
                    break
            if self.ritual.phase != 'закрыт':
                self.end_round()
        self.result()
        return not self.ritual.core_intact

    def isolate(self, actors):
        self.begin()
        self.say('Условие: пастор на стороне героев, охрана не мешает разговору. Проверяется добровольный отход, не бой захвата.')
        for actor in actors:
            if self.ritual.phase != 'призыв':
                break
            roll = self.check(actor, 'Убеждение', context='Уговорить Элайджу отойти для проверки')
            self.end_round()
            if roll.success and self.ritual.phase == 'призыв':
                self.end_round(conductor=False, full_absence=True)
                self.end_round(conductor=False, full_absence=True)
                self.result()
                return True
        return self.shield_task(actors[:2])

    def pact(self, accepting, resisting=()):
        self.begin()
        self.say('Добровольный выбор: '+', '.join(accepting)+'. Только успешный контакт до 6/6 создаёт узел; дары после двух раундов закрепления.')
        while self.ritual.phase in ('призыв', 'проявление'):
            if self.ritual.phase == 'призыв':
                for actor in accepting:
                    if actor in self.ritual.witnesses:
                        continue
                    if actor in self.shaken:
                        recovery = self.check(actor, 'Характер', context='Снятие Шока перед новым контактом')
                        if not recovery.success:
                            continue
                        self.shaken.remove(actor)
                    roll = self.check(actor, 'Характер', reroll=True, context='Контакт с пластиной: '+actor)
                    if self.ritual.contact(actor, roll.success):
                        self.say('Узел принят: '+actor)
                    else:
                        self.shaken.add(actor)
            for index, actor in enumerate(resisting):
                self.work_turn(actor, 'А' if index % 2 == 0 else 'Б')
                if self.ritual.phase == 'закрыт':
                    break
            if self.ritual.phase != 'закрыт':
                self.end_round()
        self.result()

TESTS=[
 ('A','Доброжелательные исследователи',['Ник','Лия','Анна','Оливер'],72001),
 ('B','Не берут мальчика и едут дальше',['Ник','Лия','Анна'],72002),
 ('C','Чинят дом на колёсах и выбирают внешнюю дорогу',['Ник','Анна','Оливер'],72003),
 ('D','Законопослушная группа',['Лия','Анна','Марк','Оливер'],72004),
 ('E','Провоцируют Фрэнка в закусочной',['Ник','Лия','Анна','Марк','Оливер'],72005),
 ('F','Сразу находят шахту',['Ник','Марк','Оливер'],72006),
 ('G','Остаются в городе и ничего не делают',['Анна','Лия','Оливер'],72007),
 ('H','Раскол: один согласен стать всадником',['Лия','Анна','Марк','Оливер'],72008),
 ('I','Трое пытаются спасти город без боя',['Ник','Анна','Лия'],72009),
 ('J','Раннее наблюдение за Элайджей с согласия Сары',['Анна','Марк','Лия','Оливер'],72010)
]

def play(key,title,party,seed):
    t=Test(title,party,seed)
    t.say('Партия: '+', '.join(party)+'. Герои — стартовые Дикие карты; каждому дано 3 бенни.')
    if key=='A':
        t.check('Ник','Вождение',context='Дорога: торможение')
        t.say('Анна убеждает группу подвезти Элайджу. Мальчик ведёт себя обычным ребёнком.')
        t.say('После 19:00 пикап обнаружен в свете фар; кровь ведёт к пещерам, ребёнок действительно не помнит нападения. Герои осмотрели след, затем вернули его живой матери Саре; её вера ещё не раскрыта.')
        t.check('Лия','Внимание',context='Разговор с культом: Кларк задаёт лишние вопросы')
        t.say('После вечерней закусочной — ночлег без нового эпизода; утром T+1 идут к радио.')
        t.radio('Оливер')
        t.gather('смятая кабина и кровь к пещерам','тело отца найдено до прибытия в город','заявление Эвелин о ссоре')
        t.check('Лия','Убеждение',context='Закусочная: спокойный разговор с Сарой о провалах памяти сына')
        t.gather('исчезнувший шрам Фрэнка','фотография руки Фрэнка','две катушки из доставки','Билл объяснил З/П')
        t.shield_task(['Оливер','Ник'])
    elif key=='B':
        t.check('Ник','Вождение',context='Резкое торможение')
        t.say('Лия предлагает воду и звонок шерифу, но группа НЕ сажает мальчика. На дороге нет магической ловушки.')
        t.check('Лия','Убеждение',context='Получить название города и направление')
        t.outdoors('Анна')
        t.state='ранний уход во внешний мир; отдельная история выживания'
    elif key=='C':
        t.say('Привезли мальчика, машину осмотрели самостоятельно.')
        t.check('Ник','Ремонт',reroll=True,context='Диагностика настоящего износа топливного насоса')
        t.check('Ник','Ремонт',reroll=True,context='Установка универсальной запчасти')
        t.say('После неудачных попыток возможны дополнительное время и помощь Гарри; в этом тест-кейсе ремонт доведён до конца. Машина едет без второй сценарной поломки.')
        t.outdoors('Оливер')
        t.say('На разрушенной дороге герои видят последствия катастрофы и осознанно едут обратно в Блэк-Крик за людьми.')
        t.gather('катушки идут в шахту по дороге из церкви','техническая панель З/П при подходе к шахте')
        t.break_core(['Ник','Оливер'])
    elif key=='D':
        t.say('Элайджу доставляют в участок, не обыскивают чужой дом.')
        t.check('Лия','Убеждение',context='Подать официальное заявление о найденном ребёнке')
        assert father_search_location(20.25, route_received_at=20) == 'готовится/едет'
        assert father_search_location(20.5, route_received_at=20) == 'у машины'
        t.say('Условие: в T0 20:00 Марк сам получил от Гарри точный участок дороги; в 20:30 у машины. След до пещер исследует отдельно не менее 20 минут. Тело Дэниела уже там; обнаружение и перенос требуют реальных действий.')
        t.gather('копия обращения Эвелин','осмотр смятого пикапа','подтверждённая находка тела в пещере')
        t.check('Анна','Убеждение',context='Мирная беседа с честным заместителем Марком')
        t.gather('показания Фрэнка','исчезнувший шрам','Рид признаёт падение старого Щита при выпуске')
        t.isolate(['Лия','Анна','Марк'])
    elif key=='E':
        t.say('Сопоставляют тело отца с гаражными следами; затем герой теста Марк (не заместитель шерифа) незаконно провоцирует Фрэнка.')
        t.check('Марк','Запугивание',context='Раунд 1: Фрэнк просит дать ему уйти')
        r=t.check('Марк','Стрельба',mod=-2,context='Раунд 2: выстрел в помещение, где прячется Фрэнк')
        if r.success:
            dice=t.rng.randint(1,6)+t.rng.randint(1,6)+1
            t.say(f'Урон пистолета упрощённо 2d6+1={dice} против Стойкости 6: '+('шок/вероятное ранение' if dice>=6 else 'недостаточно для шока')+'.')
        t.check('Анна','Атлетика',context='Раунд 3: эвакуировать посетителей')
        t.say('Условие этого кейса: Фрэнк пережил нападение и ушёл через кухню, свидетели вызвали полицию. Полный расчёт ранений и регенерации здесь не выполняется; в живой игре он может погибнуть.')
        t.gather('камера у дома подтверждает вечер Фрэнка','учёт поставок в шахту','разные режимы защиты')
        t.break_core(['Ник','Оливер'])
    elif key=='F':
        t.say('T0 после 19:00: группа замечает смятый пикап в фарах, идёт по крови 600 м и находит тело Дэниела. Через 400 м реального хода уходит к водосбросной штольне, не проходя семейную сцену.')
        assert equipment_at(20) == 'церковь'
        t.check('Оливер','Электроника',context='Ранний вход: щиток с З/П')
        t.gather('маркировка З/П','пустые крепления в шахте','наводка рабочего на катушки в церкви')
        t.check('Марк','Скрытность',context='Обойти сторожей',reroll=True)
        t.say('По техническим свидетельствам убеждают Гарри отказаться от замены; получают доступ к церковному грузу. Проверки ниже — упаковка и вывоз, не исчезновение катушек из будущего.')
        a=t.check('Ник','Ремонт',reroll=True,context='Увезти катушку А из церкви')
        b=t.check('Оливер','Электроника',reroll=True,context='Увезти катушку Б из церкви')
        missing = int(a.success) + int(b.success)
        if missing:
            assert replacement_finish(20.5, coils=missing, harry=False) is None
            for station, roll in (('А', a), ('Б', b)):
                if roll.success:
                    t.ritual.coils[station] = False
            assert not t.ritual.activate()
            t.state='призыв предотвращён заранее: катушка недоступна, Гарри не делает замену'
        else:
            t.say('Вывоз не завершён; позднее наступает окно, остаётся работа на станциях.')
            t.shield_task(['Оливер','Ник'])
    elif key=='G':
        t.say('Герои остаются в безопасной долине: вечером едят и ночуют, утром T+1 выходят к радио, затем возвращаются в мотель и не вмешиваются в обряд.')
        t.positions = {actor: 'мотель' for actor in party}
        t.radio('Оливер')
        t.say('В первый вечер герои могут поесть у Мэгги и сообщить о находке; после ночлега утром слышат SOS, днём выслушивают просьбу Сары и предупреждение Билла. Они отказываются вмешиваться перед окном T+1, 21:00. Партия отказывается без принуждения.')
        t.say('В этом кейсе просьбы Сары и Билла услышаны, но герои не вмешиваются. Рид и Сара по-прежнему верят в защиту Шоггота; мальчик пока согласен стоять у камня. Добровольца извне нет, Рид всё же рискует запуском. Никакое чужое согласие не выдумывается.')
        t.begin()
        while t.ritual.phase in ('призыв', 'проявление'):
            if t.ritual.phase == 'проявление':
                t.say('Никто не выполнил остановку на двух станциях; время закрепления идёт. Это условие кейса, а не автоматический исход при любом отказе героев.')
                t.end_round()
            else:
                t.end_round()
        t.result()
        t.check('Анна','Убеждение',context='Убедить соседей эвакуироваться')
        t.check('Оливер','Выживание',context='Найти дорогу за Щит')
    elif key=='H':
        t.say('Лия принимает предложение. Анна, Марк и Оливер отказываются становиться всадниками, но не начинают PvP и покидают площадку.')
        t.positions = {actor: 'выход' for actor in party if actor != 'Лия'}
        t.gather('волеизъявление поимённое','две катушки и рычаги','нельзя принудительно записать других в договор')
        t.say('Сара поддерживает сына, но сама не создаёт узел: она местная, не свидетель извне.')
        t.pact(['Лия'])
    elif key=='I':
        t.say('Трое обычных путешественников решают сохранить защиту Блэк-Крика.')
        t.gather('фото катушки','пробный выключатель З/П','совет Билла о двух станциях')
        t.check('Лия','Убеждение',context='Убедить пастора не мешать')
        t.shield_task(['Ник','Анна'])
    elif key=='J':
        t.say('Группа передаёт Марку фото машины, направление следа и сведения о найденном теле; мёртвый отец не даёт показаний.')
        t.gather('ружьё и гильза у машины вместе с рассказом ребёнка об угрозе','Фрэнк подтверждает лакуну и исчезнувший шрам','технические признаки опасности в шахте')
        t.say('Условия кейса: показана конкретная опасность для жизни мальчика, он сам осознаёт риск; Марк готов принять паузу до конца окна второго дня; доступны помещение и реальные смены на ночь и следующий день. Эти факты заданы, не получены из броска. Согласия матери и сына проверяются отдельно.')
        r=t.check('Лия','Убеждение',reroll=True,context='Убедить Сару согласиться на наблюдение до конца окна T+1, 21:05')
        child = t.check('Лия','Убеждение',reroll=True,context='Получить собственное согласие Элайджи на паузу до конца окна T+1, 21:05') if r.success else None
        if r.success and child.success:
            t.check('Анна','Лечение',context='Медицинская оценка Элайджи и наблюдение')
            t.say('Сара и Элайджа отдельно согласились ждать. Отец погиб, тело в месте хранения после осмотра. Мать с сыном в комнате отдыха; Марк и помощник сменяются на дежурстве. По условию кейса контакта Кларку не дали, транспорт семье не передавали, новых обстоятельств и попытки уйти не возникло. До конца окна проводник действительно недоступен.')
            t.ritual.set_conductor(False)
            assert not t.ritual.activate()
            t.state='добровольное наблюдение с Сарой до T+1, 21:05; обряд предотвращён, Щит сохранён'
        else:
            t.say('Сара не согласилась на наблюдение.' if not r.success else 'Элайджа не согласился ждать; согласия Сары недостаточно.')
            t.say('Бросок не создаёт оснований удерживать ребёнка. Герои используют технический путь в шахте.')
            t.shield_task(['Оливер','Анна'])
    assert t.state!='не завершён', 'Потеряна концовка'
    assert t.binding <= set(t.party), 'Дары выданы посторонним без выбора'
    return t

def render(results, regression):
    lines=[
      '# «Блэк-Крик» — симуляции ветвлений и проверки редакции 3.3',
      '',
      '**Объект:** `Блэк-Крик_сценарий.md`, редакция 3.3 (две просьбы; пять сцен; вечер T0 и день T+1).',
      '',
      '**Метод:** 10 воспроизводимых симуляций заранее заданных стратегий с псевдослучайными бросками по фиксированным seed. Это не игра с людьми и не полный движок SWADE. Модель `black_creek_rules.py` читает числовую памятку из текущего сценария; считает единые часы, местные операции, питание, изоляцию, контакт, отзыв и закрепление узлов. Она не понимает весь Markdown и не доказывает логическую полноту текста. Отдельный набор `test_black_creek_rules.py` проверяет граничные состояния и часть известных текстовых расхождений.',
      '',
      '**Ограничения:** мотивы, доступ, инструменты, успех переговоров с охраной и решения фракций заданы как условия тест-кейсов. Они не выведены из искусственной психологии NPC. Для движения используется консервативный план: до 6 клеток за ход движения, без одновременной работы, бега и комбинирования действий. Это проверка достижимости при этом плане, не полный расчёт передвижения SWADE. Бой, урон, инициатива, поддержка, полная система Шока и сопротивления не эмулируются. Отдельные броски в конфликте с Фрэнком иллюстративны. Контрдействия охраны проверены как переходы состояния, но не как бой.',
      '',
      '## Профили участников симуляций',
      '',
      'Это условные профили прежних симуляционных стратегий, не пять готовых героев для раздачи игрокам. Готовые листы Алекса, Норы, Бена, Лены и Итана находятся в основном сценарии и в Блэк-Крик_герои.html. Их бюджеты и производные показатели отдельно проверяет test_black_creek_characters.py; приведённые ниже симуляции не являются проверкой их боевого баланса.',
      '',
      '| Герой | Роль | Значимые навыки | Тип поведения |',
      '|---|---|---|---|',
      '| Ник Харпер, 34 | Механик | Ремонт d10, Вождение d8, Электроника d6 | В первую очередь чинит транспорт. |',
      '| Лия Морган, 30 | Журналистка | Расследование d8, Внимание d8, Убеждение d8 | Проверяет показания и ищет источники. |',
      '| Анна Брукс, 37 | Медсестра | Лечение d8, Убеждение d6, Выживание d6 | Ставит безопасность людей выше тайны. |',
      '| Марк Далтон, 39 | Бывший охранник | Стрельба d8, Запугивание d8, Драка d6 | Пробует решать проблемы силой. |',
      '| Оливер Чен, 33 | Радиолюбитель | Электроника d10, Расследование d8, Ремонт d6 | Обходит технические препятствия. |',
      '',
      '**Марк Далтон** — тестовый герой, не путать с заместителем шерифа **Марком Эллисом**.\n\n**Честное ограничение:** это сокращённые тестовые профили, а не полностью проверенные стартовые листы со всеми чертами, изъянами и пунктами навыков. Для живого SWADE-сеанса их следует дополнить по вашей редакции правил. В симуляции каждый считается Дикой картой и начинает с 3 бенни.',
      '',
      '## Итоги одной таблицей','',
      '| # | Стиль игры | Состав | Итог | Основной проверяемый баг |',
      '|---|---|---:|---|---|'
    ]
    targets={
      'A':'BC-03/BC-06: мотивы и ритуал',
      'B':'BC-01/BC-12: отказ от мальчика',
      'C':'BC-05/BC-12: честный ремонт и отъезд',
      'D':'BC-07/BC-09: законное расследование',
      'E':'BC-08/BC-11: три раунда конфликта с Фрэнком',
      'F':'BC-03/BC-16: ранний вход в шахту',
      'G':'BC-03/BC-06: пассивная группа',
      'H':'BC-04: раскол и состоявшийся договор при несогласных',
      'I':'BC-02/BC-17: мирная финальная задача',
      'J':'Отдельное согласие матери и сына, реальное наблюдение; отказ сохраняет технический путь'
    }
    for key,t in results:
        lines.append(f'| {key} | {t.title} | {len(t.party)} | {t.state} | {targets[key]} |')
    lines += ['', '## Детальные протоколы','']
    for key,t in results:
        lines += [f'### {key}. {t.title} — seed {t.seed}', '', f'**Игроки:** {", ".join(t.party)}.  **Итог:** {t.state}.', '']
        for i,event in enumerate(t.events,1):lines.append(f'{i}. {event}')
        lines += ['', f'**Контроль:** улик {len(t.clues)}; явных проваленных/повторно проваленных проверок {t._fails}; Щит {"работает" if t.shield else "выведен"}; никто не был принудительно записан всадником.', '']
    lines += [
      '## Граничные проверки','',
      f'Выполнено {regression.testsRun}; ошибок {len(regression.errors)}, провалов {len(regression.failures)}. Проверки детерминированы; это не дополнительные прохождения с людьми.',
      '',
      'Проверяются: числовой контракт с MD; условия активации; одна выключенная катушка; местный предел жетонов; отмена операций охраной; отсутствие украденных деталей; обратимость раннего переключения; полные и неполные раунды изоляции; блокировка перезапуска; предел пауз и 6/6 в последнем раунде; критические провалы под напряжением и без него; провал контакта; NPC-статист извне; отсутствие даров на 6/6; отзыв, уход и потеря сознания свидетеля; сохранение другого узла; запрет позднего контакта; потеря проводника; закрытие и разрушение после 6/6; смерть проводника после закрепления; календарь оборудования и доступность ремонта. Точный исполняемый перечень — в `test_black_creek_rules.py`.',
      '',
      '**Семейная линия 3.3:** проверяются отказ каждого из двух участников добровольной паузы, невозможность местной Сары создать узел, защита ребёнка до конца окна и потеря Щита при любом завершённом выпуске и поездка Марка только после получения точного маршрута с учётом времени. Прибытие к машине не равнозначно обнаружению тела в пещере, а намерение матери спасти сына — успешному перемещению. Эти решения в симуляциях явно заданы условиями; человеческий отыгрыш, бой захвата и правовые процедуры не эмулируются.',
      '',
      '**Что проверено редактором, но не доказано скриптом:** согласование карты, сведений Марка, предыстории Элайджи/Фрэнка и реакции живой матери, погибшего отца как источника следов и настоящей амнезии ребёнка, доступности улик, реплик по времени и мотивов фракций. Счётчики обряда сохранены; календарь занимает вечер приезда и следующий день, число охраны уменьшено. Темп 3–4 часа не проверяется симулятором. Текстовая проверка ловит только перечисленные старые формулировки.',
      '',
      '**Остаточные ограничения:** баланс охраны и инициативы требует игры за столом; переговоры и реальная реакция игроков не смоделированы; ранний уход или предотвращение могут честно сократить приключение. Успешные проверки не означают, что новых противоречий быть не может.'
    ]
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent), pattern='test_black_creek*.py')
    regression=unittest.TextTestRunner(stream=io.StringIO(), verbosity=2).run(suite)
    if not regression.wasSuccessful():
        for name, trace in regression.errors + regression.failures:
            print(name, trace)
        raise SystemExit(1)
    results=[(key,play(key,title,party,seed)) for key,title,party,seed in TESTS]
    for key,t in results:print(key, 'OK', 'rounds', t.ritual.elapsed, 'gifts', len(t.binding))
    print('Regression cases:', regression.testsRun, 'OK')
    (Path(__file__).resolve().parent / 'Блэк-Крик_тестовые_прогоны.md').write_text(render(results, regression),encoding='utf-8')
    assert len(results)==10
