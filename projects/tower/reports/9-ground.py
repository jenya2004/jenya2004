"""Участок 310 × 310 м, этаж 1, подвал и лист первого пуска -> ../page/ground.json и рисунки ../court/ground-*.png.
Запуск: python3 9-ground.py. Нужны shapely и matplotlib. Берёт page/core-ground.json (ядро) и page/structure.json (колонны), только читает.
Метры, x восток, y север, центр башни 0,0, угол a от востока против часовой. Форма башни: page/geometry.js при z = 0."""
import json, math, os, random
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity, set_precision
HERE = os.path.dirname(os.path.abspath(__file__)); D = math.pi / 180
load = lambda n: json.load(open(os.path.join(HERE, '../page', n)))
CORE, ST = load('core-ground.json'), load('structure.json')
P = lambda r, a: (r * math.cos(a * D), r * math.sin(a * D))
wrap = lambda d: (d + 180) % 360 - 180
def skin(a):
    e = abs(wrap(a + 45)); return 31 * (1 - (.26 * math.cos(math.pi / 2 * e / 40) ** 2 if e < 40 else 0))
IN = lambda a: skin(a) - .3                                         # внутренний край фасада
def ang(a, b, st=1.0): n = max(1, math.ceil(abs(b - a) / st)); return [a + (b - a) * i / n for i in range(n + 1)]
def sec(a, b, r0, r1):
    f = lambda r: r if callable(r) else (lambda t: r)
    r0, r1 = f(r0), f(r1); T = ang(a, b); return Polygon([P(r1(t), t) for t in T] + [P(r0(t), t) for t in reversed(T)]).buffer(0)
def disc(r): return Polygon([P(r if not callable(r) else r(t), t) for t in range(360)])
def rot(a, r0, r1, w): return Polygon([(r0, -w), (r1, -w), (r1, w), (r0, w)]) if a == 0 else affinity.rotate(Polygon([(r0, -w), (r1, -w), (r1, w), (r0, w)]), a, origin=(0, 0))   # прямоугольник вдоль луча a, полуширина w
COLS = [(c['id'], *c['segs'][0]['a'][:2], c['segs'][0]['r']) for g in ('columns', 'posts') for c in ST[g] if c['segs'][0]['a'][2] == 0]
COLU = unary_union([Point(x, y).buffer(r, 48) for _, x, y, r in COLS])

KIND = {                                                            # короткий список: имя для легенды и цвет заливки
    'core': ('Стены ядра, конструкции', '#2f363b'), 'lift': ('Лифты', '#b9c6ce'), 'stair': ('Лестницы', '#8f9aa0'), 'shaft': ('Шахты, приямки', '#d9dcdd'),
    'hall': ('Холлы, проходы людей', '#f6efdf'), 'exit': ('Закрытый ход наружу', '#cfe3c4'), 'public': ('Город: залы для всех', '#f3cdb8'), 'office': ('Офисы', '#bcd4e2'),
    'hotel': ('Гостиница и вершина', '#f1dca3'), 'res': ('Жильцы', '#e3aaa0'), 'shop': ('Лавки и кафе', '#eab58f'), 'gallery': ('Открытая галерея в тени', '#e6e9dc'),
    'wc': ('Туалеты', '#a9d2cd'), 'service': ('Служба, персонал, склад', '#cdc3dc'), 'dock': ('Разгрузка', '#b9a6cf'), 'tech': ('Машины и щиты', '#c3c8b4'), 'tank': ('Баки', '#8fbfd6'),
    'parking': ('Стоянка', '#dcdfe2'), 'drive': ('Проезд машин', '#c9cbcd'), 'ramp': ('Рампа', '#aeb3b7'), 'fire': ('Пожарный проезд, он же прогулочное кольцо', '#e3c9a4'),
    'path': ('Дорожки для людей', '#efe6d2'), 'plaza': ('Площади и мощёные места', '#e8dfce'), 'green': ('Зелень', '#cfdfb8'), 'water': ('Вода', '#9cc9dc'), 'play': ('Детская площадка', '#f0c27b'),
    'podium': ('Подиум', '#eab58f'), 'tower': ('Башня', '#5d666c'), 'site': ('Стройка, вход закрыт', '#e2b6a6'), 'closed': ('Закрыто до следующего пуска', '#e4e4e2')}

def simple(g):
    """Многоугольники без дыр: дыру режем вертикалью через её середину."""
    if g.is_empty: return []
    if g.geom_type in ('MultiPolygon', 'GeometryCollection'): return [q for p in g.geoms if p.geom_type in ('Polygon', 'MultiPolygon') for q in simple(p)]
    if g.area < .05: return []
    if not g.interiors: return [g]
    h = max(g.interiors, key=lambda i: Polygon(i).area); x = round(Polygon(h).centroid.x, 2); a, b, c, d = g.bounds
    return simple(g.intersection(box(a - 1, b - 1, x, d + 1), grid_size=.01)) + simple(g.intersection(box(x, b - 1, c + 1, d + 1), grid_size=.01))
def flat(g, m=0): return unary_union([q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > m])
class Sheet:
    def __init__(s, title, bound): s.title, s.bound, s.used = title, flat(set_precision(bound.buffer(0), .01)), Polygon(); s.areas, s.lines, s.doors, s.marks, s.paths, s.extra = [], [], [], [], [], {}
    def add(s, name, kind, g, n=True, note=None, over=False):
        """Кладёт помещение в свободное место: что положено раньше, то главнее."""
        assert kind in KIND, kind
        g = flat(flat(set_precision(g.buffer(0), .01).intersection(s.bound, grid_size=.01)).difference(s.used, grid_size=.01), .05)      # щепки прочь
        if g.area < .3: raise ValueError(('пусто', name))
        s.used = s.used.union(g, grid_size=.01); s.areas.append(dict(name=name, kind=kind, g=g, n=n, note=note)); return g
    def line(s, kind, pts, w=.1): s.lines.append(dict(kind=kind, pts=[tuple(p) for p in pts], w=w))
    def door(s, r, a, w, name, turn=0, t='door'): x, y = P(r, a); s.doors.append(dict(x=x, y=y, a=(a + turn) % 360, w=w, name=name, type=t))
    def doorxy(s, x, y, a, w, name, t='door'): s.doors.append(dict(x=x, y=y, a=a % 360, w=w, name=name, type=t))
    def mark(s, x, y, text, **k): s.marks.append(dict(x=x, y=y, text=text, **k))
    def path(s, who, pts, half=.45, hide=False): s.paths.append(dict(who=who, pts=[tuple(p) for p in pts], len=LineString(pts).length, half=half, hide=hide))
    def json(s):
        r = lambda v: round(v, 2)
        A = []
        for a in s.areas:
            for q in simple(a['g']):
                f = Polygon([(r(x), r(y)) for x, y in q.exterior.coords[:-1]])
                if not f.is_valid: f = max(simple(f.buffer(0)), key=lambda g: g.area)                    # округление свело вершины
                d = dict(name=a['name'], kind=a['kind'], poly=[[r(x), r(y)] for x, y in f.exterior.coords[:-1]], m2=round(q.area, 1))
                if a.get('no'): d['n'] = a['no']
                if a['note']: d['note'] = a['note']
                A.append(d)
        return dict(title=s.title, areas=A, lines=[dict(kind=l['kind'], pts=[[r(x), r(y)] for x, y in l['pts']], w=l['w']) for l in s.lines],
                    doors=[dict(x=r(d['x']), y=r(d['y']), a=round(d['a'], 1), w=d['w'], name=d['name'], type=d['type']) for d in s.doors],
                    marks=[{k: (r(v) if isinstance(v, float) else v) for k, v in m.items()} for m in s.marks], paths=[dict(who=p['who'], pts=[[r(x), r(y)] for x, y in p['pts']], len=round(p['len'], 1)) for p in s.paths], **s.extra)
def closed(g): return list(g.exterior.coords)

# ------------------------------------------------------------------ ход лестниц, общий для листов
def through(p, q, x0, x1): k = (q[1] - p[1]) / (q[0] - p[0]); return LineString([(x0, p[1] + k * (x0 - p[0])), (x1, p[1] + k * (x1 - p[0]))])
RING = disc(44).difference(disc(14))
AXB = through((12.814, 5.638), P(29.95, 15), 12, 47); AXA = through((-21.08, -2.90), (-29.7, -1.53), -12, -47)
EXB = AXB.buffer(1.35, cap_style=2).intersection(RING)
EXA = unary_union([AXA.buffer(1.35, cap_style=2), sec(196, 210.5, 14, 17.2).intersection(box(-40, -30, 0, -4.2))]).intersection(RING); EXA = max(simple(EXA), key=lambda g: g.area)
side = lambda l, up: Polygon([l.coords[0], l.coords[1], (l.coords[1][0], up), (l.coords[0][0], up)])
NORTHB, SOUTHA = side(through((12.814, 5.638), P(29.95, 15), -60, 60), 90), side(through((-21.08, -2.90), (-29.7, -1.53), -60, 60), -90)      # к северу от хода Б, к югу от хода А
OUTB, OUTA = [tuple(l.intersection(LineString([P(44, t) for t in ang(*q)])).coords[0]) for l, q in ((AXB, (5, 20)), (AXA, (170, 190)))]
aB, aA = [math.degrees(math.atan2(q[1], q[0])) % 360 for q in (OUTB, OUTA)]
STC, STD = rot(60, 22.6, 31, 1.8), rot(225, 22.6, 31, 1.8)           # лестницы В и Г этажей 2–7
LJ, LG = [affinity.rotate(box(17.25, -2.4, 19.65, 2.4), a, origin=(0, 0)) for a in (220, 161)]   # по два лифта из подвала: жильцы, гости
P1, P2 = [affinity.rotate(box(36.2, -2.7, 39, 2.7), a, origin=(0, 0)) for a in (75, 262)]          # лестницы подвала
TOWER = disc(IN)
chord = lambda a: 20.36 / math.cos((a % 30 - 15) * D)     # прямая между соседними внутренними колоннами

def put_core(s, fl):
    f = next(q for q in CORE['floors'] if q['floor'] == fl)
    for q in f['shafts']: s.add(q['name'], 'shaft' if q['kind'] == 'pit' else 'lift', Polygon(q['poly']), n=False)
    for q in f['stairs']: s.add(q['name'], 'stair', Polygon(q['poly']), n=False)
    for q in f['halls']:
        g = Polygon(q['poly']); k = 'res' if 'жильцов' in q['name'] or 'юг' in q['name'] else 'hotel' if 'гостиницы' in q['name'] or 'север' in q['name'] else 'service' if 'лужебн' in q['name'] or 'Г1' in q['name'] or 'Г2' in q['name'] else 'hall'
        s.add(q['name'], k, g, n=False)
    s.add('Ядро: стены и шахты сетей', 'core', disc(14), n=False)
    for q in f['shafts'] + f['stairs']:
        for d in q['doors']:
            if 'a' in d: s.door(d['r1'], d['a'], d['w'], d['id'], t='lift')
            else: s.doorxy(d['x'], d['y'], 90 if q['kind'] == 'stair' else 0, d['w'], d['id'], 'lift' if q['kind'] != 'stair' else 'door')
    for d in f['ringDoors']: s.door(d['r1'], d['a'], d['w'], 'Ядро: ' + d['to'], t='core')

# ================================================================== ЭТАЖ 1
def floor1():
    s = Sheet('Этаж 1, отметка 0', unary_union([TOWER, sec(-5, 275, IN, 44)])); put_core(s, 1)
    s.add('Закрытый ход лестницы Б, 2,4 м', 'exit', EXB); s.add('Закрытый ход лестницы А, 2,4 м', 'exit', EXA)
    s.add('Лестница В, этажи 2–7', 'stair', STC.intersection(TOWER)); s.add('Лестница Г, этажи 2–7', 'stair', STD.intersection(TOWER))
    s.add('Лифты жильцов из гаража, 2', 'lift', LJ); s.add('Лифты гостей из гаража, 2', 'lift', LG)
    # восток и юг — офисы и город, запад — дом и гостиница
    s.add('Лифтовый зал офисов 9–18, за турникетами', 'office', sec(22, 82, 14, chord))
    s.add('Лифтовый зал офисов 20–28, за турникетами', 'office', sec(275.5, 313, 14, chord))
    s.add('Запасная нижняя палуба, север', 'office', sec(96, 142, 14, 17.2)); s.add('Запасная нижняя палуба, юг', 'office', sec(210.5, 264.5, 14, 17.2))
    s.add('Вход на вершину и касса', 'hotel', unary_union([sec(82, 96, 14, 17.3), sec(82, 98, 17.2, IN)]))
    s.add('Проход гостей к лифтам', 'hotel', sec(98, 142, 17.2, 19.7)); s.add('Туалеты гостиницы', 'wc', sec(98, 108, 24, IN)); s.add('Гостиная и бар гостиницы', 'hotel', sec(98, 142, 19.7, IN))
    s.add('Багаж и администратор', 'hotel', sec(142, 155, 25.2, IN)); s.add('Лобби гостиницы', 'hotel', sec(142, 190, 14, IN).difference(SOUTHA))
    s.add('Проход жильцов к лифтам', 'res', unary_union([sec(228.6, 275.5, 17.2, 19.7), sec(264.5, 275.5, 14, 17.3)]))
    s.add('Почта и посылки', 'res', sec(204, 225, 25.2, IN)); s.add('Коляски и самокаты', 'res', sec(225, 237, 22.6, IN)); s.add('Лобби жильцов', 'res', sec(180, 237, 17.2, IN).intersection(SOUTHA))
    s.add('Пожарный пост и охрана', 'service', sec(66, 82, 20, IN)); s.add('Туалеты северного зала', 'wc', sec(16, 31, 24.6, IN)); s.add('Северный зал, офисы 9–18', 'office', sec(12, 66, 19.6, IN).intersection(NORTHB))
    s.add('Южный зал и кафе, офисы 20–28', 'office', unary_union([sec(237, 300, 19.7, IN), sec(300, 303.6, 21, IN)]))
    s.add('Утренний зал, вход для всех', 'public', sec(300, 384, 14, IN))
    # подиум: открытая галерея в тени и лавки с дверью в парк
    SK = lambda a: IN(a)
    s.add('Восточное крыльцо', 'gallery', sec(-5, aB, SK, 36)); s.add('Северная галерея', 'gallery', sec(aB - 3, aA + 6, SK, 36).difference(SOUTHA).intersection(NORTHB.union(sec(30, 190, 30, 37)))); s.add('Галерея жильцов', 'gallery', sec(aA, 275, SK, 36))
    s.add('Лестница и лифт персонала в подвал', 'stair', P1); s.add('Вторая лестница подвала', 'stair', P2)
    s.add('Вход персонала и диспетчер', 'service', sec(70, 80, 36, 44)); s.add('Выход из подвала, сторож', 'service', sec(257.6, 266.4, 36, 44))
    GATES = [('Ворота сквозь подиум', *q) for q in ((42, 48), (87, 93), (161, 169), (191, 199), (222, 228))]
    for n, a, b in GATES: s.add(n, 'gallery', sec(a, b, 36, 44))
    s.add('Туалеты для парка', 'wc', sec(3.2, aB, 36, 44)); s.shops = []
    # лавки между готовыми кусками
    def shops(a, b, k, names):
        for i in range(k):
            p, q = a + (b - a) * i / k, a + (b - a) * (i + 1) / k; g = s.add(names[i], 'shop', sec(p, q, 36, 44)); c = g.representative_point(); m = math.degrees(math.atan2(g.centroid.y, g.centroid.x)) % 360; s.shops.append(m)
            s.door(44, m, 1.5, names[i] + ': дверь в парк'); s.door(36, m, 1.2, names[i] + ': дверь в галерею')
    n = iter(range(1, 99)); L = lambda k: [f'Лавка {next(n)}' for _ in range(k)]
    shops(-5, 3.2, 1, ['Кафе на площади']); shops(aB, 42, 2, L(2)); shops(48, 70, 2, L(2)); shops(80, 87, 1, L(1)); shops(93, 161, 6, L(6)); shops(169, aA, 1, ['Прокат велосипедов']); shops(aA, 191, 1, ['Приём посылок с улицы']); shops(199, 222, 2, L(2)); shops(228, 257.6, 3, L(3)); shops(266.4, 275, 1, ['Чайхана'])
    # двери
    d = s.door
    d(22.5, 310, 3.0, 'Главный вход: барабан Ø3 м', t='drum'); d(21.65, 320, 1.5, 'Главный вход: раздвижной тамбур, внутри', t='slide'); d(24.15, 320, 1.5, 'Главный вход: раздвижной тамбур, снаружи', t='slide'); [q.update(dep=1.3) for q in s.doors[-2:]]
    for a, b in ((82, 86), (94, 98), (265.4, 265.9), (273.9, 275.5)): s.line('glass', [P(17.25, a + (b - a) * i / 8) for i in range(9)], .12)      # перегородки у дверей к ядру
    s.line('glass', [P(21.65, 316.3), P(24.15, 316.7), P(24.15, 323.3), P(21.65, 323.7), P(21.65, 316.3)], .12)
    for a, w, nm in ((45, 1.8, 'Офисы 9–18'), (90, 1.8, 'Вершина'), (165, 1.8, 'Гостиница'), (195, 1.8, 'Жильцы'), (285, 1.8, 'Офисы 20–28'), (0, 1.5, 'Зал — крыльцо')):
        d(skin(a) - .15, a, w, nm + ': вход', t='slide'); d(skin(a) - 2.9, a, w, nm + ': тамбур', t='slide')
        s.line('glass', [P(r, a + sg * math.degrees((w / 2 + .55) / r)) for r, sg in ((skin(a) - .3, -1), (skin(a) - 2.9, -1), (skin(a) - 2.9, 1), (skin(a) - .3, 1))], .12)
    for nm, l, q in (('А', AXA, OUTA), ('Б', AXB, OUTB)): k = math.degrees(math.atan2(l.coords[1][1] - l.coords[0][1], l.coords[1][0] - l.coords[0][0])); s.doorxy(*q, k, 2.4, f'Выход лестницы {nm} наружу', 'exit')
    d(IN(60), 60, 1.6, 'Лестница В: выход', t='exit'); d(IN(225), 225, 1.6, 'Лестница Г: выход', t='exit')
    for a, r, w, nm, t in ((75, IN(75), 1.2, 'Пожарный пост: дверь к проезду', 0), (22.4, 24.6, 1.0, 'Туалеты', 0), (27, 24.6, 1.0, 'Туалет доступный', 0), (103, 24, 1.0, 'Туалеты гостиницы', 0), (148.5, 25.2, 1.2, 'Багаж', 0), (212, 25.2, 1.2, 'Посылки', 0), (232.8, 22.6, 1.2, 'Коляски', 0),
                           (106, 19.7, 2.4, 'Бар', 0), (90, 17.25, 2.4, 'Холл вершины', 0), (269.9, 17.25, 2.4, 'Жильцы: к ядру', 0), (75, 44, 1.2, 'Персонал: вход 15°', 0), (75, 39, 1.1, 'Персонал: лестница и лифт вниз', 0), (262, 44, 1.4, 'Выход из подвала', 0), (262, 39, 1.2, 'Лестница подвала', 0), (7, 36, 1.2, 'Туалеты: дверь к крыльцу', 0), (141, 15.6, 1.2, 'Аварийная дверь', 90), (238, 17.2, 1.2, 'Аварийная дверь', 0)):
        d(r, a, w, nm, t)
    d(18.45, 98, 2.0, 'Гости: к лифтам', 90, 'open'); d(18.45, 142, 2.2, 'Лобби — проход', 90, 'open'); d(18.45, 228.6, 2.2, 'Лобби — проход', 90, 'open')
    for a in (158, 164, 217, 223): d(19.65, a, 1.1, 'Лифт из гаража', t='lift')
    for n_, a, b in GATES:
        m = (a + b) / 2; w = round(40 * (b - a) * D - .6, 1); d(44, m, w, n_, t='open'); d(36, m, w, n_, t='open')
    for a, w in ((-5, 4.4), (275, 4.4)): d(33.5, a, w, 'Галерея открыта к площади', 90, 'open')
    # турникеты: три по 0,6 и широкий 1,0; малые ворота посетителей
    def gate(p, q, off, name, lanes=(.6, .6, .6, 1.0)):
        u = ((q[0] - p[0]), (q[1] - p[1])); L_ = math.hypot(*u); u = (u[0] / L_, u[1] / L_); a = math.degrees(math.atan2(u[1], u[0])) + 90; t = off
        for w in lanes: t += .25 + w / 2; s.doorxy(p[0] + u[0] * t, p[1] + u[1] * t, a, w, name + (': широкий' if w >= 1 else ''), 'gate'); t += w / 2
        return (p[0] + u[0] * (off + t + .25) / 2, p[1] + u[1] * (off + t + .25) / 2)
    GN = gate(P(21.08, 30), P(21.08, 60), 1.5, 'Турникет, север'); GS = gate(P(21.08, 270), P(21.08, 300), 1.5, 'Турникет, юг'); GV = gate(P(14, 313), P(20, 313), .15, 'Проход посетителей', (.6, 1.0))
    s.gn, s.gs, s.gv = GN, GS, GV
    # эскалаторы: один пролёт 9 м для города, по одному на антресоль +4,2 для офисов
    esc = lambda a, d0, d1, h: affinity.rotate(box(d0, -h, d1, h), a, origin=(0, 0))
    for nm, g in (('Эскалаторы 0 → +9,0', esc(8, 22.9, 26.3, 10.3)), ('Эскалатор на +4,2, север', esc(62.5, 17.2, 18.75, 6.15)), ('Эскалатор на +4,2, юг', esc(298.5, 17.2, 18.75, 6.15))):
        s.line('escalator', closed(g), .12); a, b, c, d_ = g.exterior.coords[:4]
        s.extra.setdefault('over', []).append(dict(name=nm, poly=[[round(x, 3), round(y, 3)] for x, y in g.exterior.coords[:-1]]))
    for a, b in ((42.5, 137.5), (222.5, 317.5)): s.line('mezzanine', [P(17.0, t) for t in ang(a, b)], .1)
    for a in (105, 229): s.line('stair-up', closed(sec(a, a + 26, 15.75, 17.0)), .1)
    s.line('canopy', closed(rot(-45, 21.5, 38, 7)), .15)
    # пути людей: точка у подиума -> лифт
    s.path('Жилец: ворота → лифт', [P(45, 195), P(27, 195), P(24, 201), P(23.7, 211), P(21.1, 217), P(21.1, 226), P(18.6, 229)] + [P(18.45, t) for t in ang(232, 268, 4)] + [P(16.8, 270), (0, -6.6), (1.2, -6.6)])
    s.path('Гость гостиницы: ворота → лифт', [P(45, 165), P(27, 164.5), P(23.8, 158), P(23.8, 150), P(21.9, 144.6), P(18.6, 142)] + [P(18.45, t) for t in ang(139, 93, 4)] + [P(16.6, 90), (0, 1.3), (-1.2, 1.3)])
    s.path('Гость вершины: ворота → лифт', [P(45, 90), P(26, 90), P(23.2, 85), P(19, 85), P(17, 89.5), (0, 1.3), (1.2, 1.3)])
    s.path('Офис 9–18: ворота → лифт', [P(45, 45), P(22.8, 45), GN, P(17.9, 39.5), P(15.6, 45), P(14.4, 51.2)])
    s.path('Офис 20–28: дверь → лифт', [P(36, 285), P(23.5, 285), GS, P(17.9, 276.6), P(15.6, 283), P(14.4, 291.2)])
    s.path('Коляска: аллея → тамбур → городской лифт', [P(45, 315), P(30, 317.5), P(24.4, 320), P(19.5, 320.5), P(16.6, 331), P(14.4, 343.7)])
    s.path('Город: барабан → эскалатор', [P(30, 312), P(22.5, 310), P(19.4, 316), P(17.6, 331), P(17.4, 344), P(23.4, 343.5)], .4)
    s.path('Пожарные: улица → ход Б → лифт Б', [P(47, 12.45), OUTB, (13.5, 5.73), P(9.2, 24), (4.9, 4.0)], .55)
    s.path('Пожарные: улица → ход А → лифт А', [P(47, 179.4), OUTA, (-20, -3.07), P(15.6, 199.5), P(13.7, 203.75), P(9.2, 205), (-4.9, -4.0)], .55)
    s.path('Персонал: вход 15° → лифт вниз', [P(44.8, 75), P(37, 75)], .5)
    for x, y, q, h in ((21, -34.5, 'Главный вход', 'left'), (11.5, -37.5, 'Офисы 20–28', 'left'), (33.5, 33.5, 'Офисы 9–18', 'left'), (0, 46.6, 'Вершина', 'center'), (*P(46.5, 164.5), 'Гостиница', 'right'), (*P(46.5, 195.5), 'Жильцы', 'right'), (*P(47, 74), 'Персонал', 'center'), (46.6, 7.2, 'Выход Б', 'left'), (-46.6, 3.6, 'Выход А', 'right')): s.mark(x, y, q, ha=h)
    s.entr = dict(main=P(24.35, 320))
    return s

# ================================================================== ПОДВАЛ
ZB = {-1: -6.0, -2: -9.6, -3: -13.2, -4: -16.8, -5: -22.0}
BR = 39.2; RAMP = sec(212.5, 257, 32, BR)
YARD, DOCK = box(-78, 1, -41, 30), box(-41, 9, -20, 30)
def base1():
    PLAT = DOCK.difference(disc(40)); s = Sheet('Подвал −1, отметка −6,0', unary_union([disc(BR), YARD, PLAT, box(-78, -8, -37, -1)])); put_core(s, -1)
    s.add('Служебное кольцо 3 м', 'service', sec(0, 180, 14, 17).union(sec(180, 360, 14, 17)))
    s.add('Лифты жильцов из гаража, 2', 'lift', LJ); s.add('Лифты гостей из гаража, 2', 'lift', LG); s.add('Лестница и лифт персонала', 'stair', P1); s.add('Вторая лестница подвала', 'stair', P2)
    s.add('Рампа вниз на −2', 'ramp', RAMP); s.add('Заезд легковых', 'drive', unary_union([box(-78, -8, -36, -1), sec(178.4, 212.5, 31.2, BR)]))
    for i, y in enumerate((13, 18.5)): s.add(f'Место разгрузки {i + 1}, 4 × 12 м', 'dock', box(-53, y, -41, y + 4))
    s.add('Двор грузовиков, 4,5 м в свету', 'drive', YARD); s.add('Платформа разгрузки', 'dock', PLAT)
    s.add('Холл зимней высадки', 'hall', sec(179, 216, 17, 31.2)); s.add('Кладовые жильцов и велосипеды', 'res', sec(212.5, 257.6, 17, 32).union(sec(257, 266.4, 17, BR)))
    s.add('Приёмка грузов', 'dock', sec(136, 152.5, 17, BR)); s.add('Велосипеды и душ для сотрудников', 'service', sec(152.5, 179, 24.5, BR)); s.add('Холл гостей у лифтов', 'hall', sec(152.5, 179, 17, 24.5)); s.add('Мусор: сортировка, холод, пресс', 'service', sec(118, 136, 17, BR)); s.add('Бельё гостиницы', 'service', sec(98, 118, 17, BR))
    s.add('Персонал: раздевалки, столовая', 'service', sec(62, 98, 17, BR)); s.add('Мастерские, запас стекла', 'service', sec(28, 62, 17, BR)); s.add('Ввод электричества, щиты', 'tech', sec(-10, 28, 17, BR))
    s.add('Кухня-заготовочная', 'service', sec(308, 350, 17, BR)); s.add('Склад города и лавок', 'service', sec(266.4, 308, 17, BR))
    d = s.door
    for a, w, nm in ((141.5, 3.0, 'Приёмка — кольцо'), (128, 2.0, 'Мусор — кольцо'), (108, 1.8, 'Бельё'), (80, 1.5, 'Персонал'), (45, 2.0, 'Мастерские'), (10, 1.5, 'Щиты'), (330, 2.0, 'Кухня'), (287, 1.8, 'Склад лавок'), (240, 1.8, 'Кладовые'), (186, 1.8, 'Холл — кольцо'), (172.5, 1.5, 'Гости — кольцо')): d(17, a, w, nm)
    s.doorxy(-41, 15, 0, 3.0, 'Ворота места 1', 'dock'); s.doorxy(-41, 20.5, 0, 3.0, 'Ворота места 2', 'dock'); d(BR + .4, 145, 5.0, 'Платформа — приёмка, шов', t='open'); d(BR + .4, 133, 2.0, 'Мусор — платформа', t='open')
    d(31.2, 198, 3.0, 'Высадка — холл', t='slide'); d(35.6, 212.5, 6.8, 'На рампу', 90, 'open'); s.doorxy(-39.2, -4.5, 0, 6.6, 'Въезд с рампы', 'open')
    d(36.2, 72.6, 1.1, 'Персонал: лестница'); d(36.2, 262, 1.2, 'Лестница подвала'); d(23.4, 152.5, 1.2, 'Приёмка — гости', 90); d(24.5, 168, 1.5, 'Велосипеды'); d(24, 216, 1.8, 'Холл — кладовые', 90)
    for a in (158, 164, 217, 223): d(17.25, a, 1.1, 'Лифт из гаража', t='lift')
    s.doorxy(-78, 4.5, 0, 6.6, 'Рампа грузовая', 'open'); s.doorxy(-78, -4.5, 0, 6.6, 'Рампа легковая', 'open')
    s.path('Груз: место 1 → приёмка → Г1', [(-47, 15), (-39.5, 15), P(40, 146), P(27, 145.6), P(23.8, 139.5), P(17, 141.5), P(15.5, 145), P(13.7, 148), P(9.3, 149), (-7.2, 4.8)], .6)
    s.path('Груз: приёмка → Г2', [P(17, 141.5)] + [P(15.5, t) for t in ang(144, 327, 6)] + [P(13.7, 328), P(9.3, 329), (7.2, -4.8)], .6)
    s.path('Мусор: лифт E7 → сортировка', [(4.9, 6.6), P(9.2, 39.5), P(13.8, 38.75)] + [P(15.5, t) for t in ang(41, 127, 6)] + [P(24.5, 128)], .6)
    s.path('Грузовик: рампа → двор → место 1', [(-78, 4.5), (-70, 4.8), (-64, 8), (-62, 15), (-63, 24), (-61, 17), (-54, 15)], 1.3)
    s.path('Легковая: рампа → −2', [(-78, -4.5), (-37, -4.6)] + [P(35.6, t) for t in ang(190, 255, 5)], 1.0)
    return s
def stall(a, r0, y, w=2.5, l=5.3): return affinity.rotate(box(r0, y - w / 2, r0 + l, y + w / 2), a, origin=(0, 0))
def stalls():
    """Места на −2…−4: внутренний ряд между колоннами К, наружный между фасадными. Проезд 6,7 м между рядами."""
    bad = unary_union([COLU.buffer(.15), LJ.buffer(.1), LG.buffer(.1), sec(210, 259, 30.8, BR + 1)]); o = []
    for k in range(12):
        for da in (-1, 0, 1):
            g = stall(15 + 30 * k, 17.0, da * 2.5)
            if not g.intersects(bad) and not stall(15 + 30 * k, 22.3, da * 2.5, 2.3, 5).intersects(COLU): o.append(g)       # перед местом 5 м без колонн
    for k in range(24):
        for y in (-1.83, .69):                                            # сбоку остаётся проход 1,3 м к кладовым; у лестниц вместо места — проход 3 м
            if (15 * k, y) in ((75, .69), (270, -1.83)): continue
            g = stall(15 * k, 29.35, y)
            if not g.intersects(bad) and not stall(15 * k, 24.35, y, 2.3, 5).intersects(COLU): o.append(g)
    return o
STALLS = stalls()
def lane(w):                                                         # остаётся ли сквозное кольцо проезда шириной w
    g = disc(34.6).difference(disc(17.1)).difference(unary_union(STALLS + [COLU, LJ, LG, sec(212.5, 257, 31.9, 36)])).buffer(-w / 2); return any(Polygon(i).contains(Point(0, 0)) for q in getattr(g, 'geoms', [g]) for i in q.interiors)
def baseP(l):
    z = f"{abs(ZB[l]):.1f}".replace('.', ','); s = Sheet(f'Подвал −{-l}, отметка −{z}', disc(BR)); s.add('Ядро: приямки и насосы', 'core', disc(14), n=False); s.add('Лифты жильцов из гаража, 2', 'lift', LJ); s.add('Лифты гостей из гаража, 2', 'lift', LG)
    s.add('Лестница подвала 1', 'stair', P1); s.add('Лестница подвала 2', 'stair', P2)
    if l > -4: s.add('Рампа вниз', 'ramp', RAMP)
    else: s.add('Рампа сверху', 'ramp', RAMP)
    s.add('Проход к лифтам, 3 м', 'hall', sec(0, 180, 14, 17).union(sec(180, 360, 14, 17))); s.add('Стоянка, проезд 3,5–6,7 м', 'parking', disc(34.8)); s.add('Кладовые жильцов' if l > -4 else 'Кладовые и вентиляция', 'service', disc(BR))
    for a in (158, 164, 217, 223): s.door(17.25, a, 1.1, 'Лифт из гаража', t='lift')
    s.door(36.2, 75, 1.2, 'Лестница подвала 1'); s.door(36.2, 262, 1.2, 'Лестница подвала 2'); s.door(35.6, 212.5, 6.6, 'Рампа', 90, 'open'); s.door(33.4, 257, 2.6, 'Рампа', 90, 'open'); s.doorxy(*P(32, 252), 252, 5.0, 'Съезд с рампы', 'open')
    for k in range(12): k in (5, 7) or s.door(17, 30 * k, 1.2, 'К лифтам', t='open')
    for k in range(24):
        q = 15 * k; x, y = P(34.8, q); q in (225, 240, 255) or s.doorxy(x - 2.6 * math.sin(q * D), y + 2.6 * math.cos(q * D), q, 1.2, 'К кладовым', 'open')
    for g in STALLS: s.line('stall', closed(g), .08)
    s.extra['stalls'] = len(STALLS); return s
def base5():
    s = Sheet('Подвал −5, отметка −22,0', disc(BR)); s.add('Ядро: приямки, насосы откачки', 'core', disc(14), n=False); s.add('Лестница подвала 1', 'stair', P1); s.add('Лестница подвала 2', 'stair', P2)
    s.add('Кольцо обслуживания 3 м', 'service', sec(0, 180, 14, 17).union(sec(180, 360, 14, 17)))
    for nm, k, a, b in (('Питьевая вода, 250 м³ в двух баках', 'tank', 30, 50), ('Пожарная вода, 400 м³ в двух баках', 'tank', 50, 82), ('Насосы воды и пожара', 'tech', 82, 110), ('Холодильные машины', 'tech', 110, 190), ('Серая вода и полив, 300 м³', 'tank', 190, 214), ('Тепло и обмен с грунтом', 'tech', 214, 256), ('Дренажные насосы, резерв ×2', 'tech', 256, 290), ('Вентиляция подвала', 'tech', 290, 330), ('Место под будущее оборудование, люк', 'service', 330, 390)): s.add(nm, k, sec(a, b, 17, BR))
    return s

# ================================================================== УЧАСТОК
LOT = 155; LOTG = box(-LOT, -LOT, LOT, LOT); R1, R2 = 53, 59
def tangent(a, r):
    """Прямая из угла участка к кругу r: точка касания по каждую сторону."""
    d = LOT * math.sqrt(2); k = math.degrees(math.acos(r / d)); return a - k, a + k
def site():
    s = Sheet('Участок 310 × 310 м', LOTG); rr = 56
    s.add('Башня', 'tower', disc(skin)); s.add('Подиум: лавки и галерея', 'podium', sec(-5, 275, IN, 44))
    s.add('Рампа легковых, 10 %', 'ramp', box(-138, -8, -93, -1)); s.add('Рампа грузовая, 10 %', 'ramp', box(-138, 1, -93, 8))
    ring = disc(R2).difference(disc(R1)); s.add('Пожарное кольцо 6 м', 'fire', ring)
    s.add('Пожарный въезд с востока', 'fire', box(R1, -3, LOT, 3)); s.add('Пожарный съезд с петли', 'fire', box(-67, 26, -45, 32).difference(disc(R1)))
    s.add('Петля машин, одно направление', 'drive', unary_union([box(-LOT, 26, -61, 32), box(-LOT, -32, -61, -26), box(-67, -32, -61, 32)])); s.add('Въезд в подвал', 'drive', box(-LOT, -8, -138, 8))
    s.add('Такси, 8 мест', 'drive', box(-72.5, -11, -67, 11)); s.add('Автобус гостиницы', 'drive', box(-112, 22.4, -96, 26))
    s.add('Арык вдоль аллеи', 'water', affinity.rotate(box(100, -6.9, 194, -4.9), -45, origin=(0, 0)))
    # две дорожки насквозь: касательные от углов к кольцу
    W = 2.5; a1 = tangent(225, rr)[1]; a2 = tangent(45, rr)[0]; b1 = tangent(315, rr)[1]; b2 = tangent(135, rr)[0]; C = lambda a: P(LOT * math.sqrt(2) - 1.5, a)
    T1 = [C(225), P(rr, a1)] + [P(rr, t) for t in ang(a1, a2 + 360, 3)] + [C(45)]; T2 = [C(315), P(rr, b1 - 360)] + [P(rr, t) for t in ang(b1 - 360, b2, 3)] + [C(135)]
    s.t1, s.t2 = T1, T2; j = dict(join_style=2, cap_style=2)
    s.add('Аллея к главному входу', 'path', affinity.rotate(box(R2, -4.5, LOT * 1.45, 4.5), -45, origin=(0, 0)))
    s.add('Тенистая дорожка юго-запад — северо-восток', 'path', LineString(T1).buffer(W)); s.add('Тенистая дорожка юго-восток — северо-запад', 'path', LineString(T2).buffer(W))
    s.add('Дорожка с севера к вершине', 'path', box(-2, R2, 2, LOT)); s.add('Дорожка с северо-востока к офисам', 'path', rot(45, R2, LOT * 1.45, 2)); s.add('Дорожка с юга к офисам', 'path', unary_union([LineString([(0, -LOT), (0, -100), P(R2 - .5, 283)]).buffer(2, join_style=2)]))
    s.add('Дорожки с запада к гостинице и дому', 'path', unary_union([box(-LOT, 32, -57, 35), box(-LOT, -35, -57, -32)]).difference(disc(R2)))
    s.add('Зимний обход', 'path', sec(-135, 135, 95, 98))
    s.add('Площадь у главного входа', 'plaza', sec(-85, -5, skin, R1).union(sec(-68, -22, R2, 74))); s.add('Терраса лавок', 'plaza', sec(-5, 275, 44, R1)); s.add('Место высадки', 'plaza', box(-61, -26, -40, 26).difference(disc(R2)))
    s.add('Детская площадка', 'play', box(-38, -128, -14, -110)); s.add('Дождевой сад', 'water', affinity.scale(Point(126, -52).buffer(1, 24), 17, 26)); s.add('Дорожка к детям', 'path', LineString([P(R2 - .5, 251), P(97, 256), (-24, -110.5)]).buffer(1.5, cap_style=2).union(LineString([(-14, -119), (0, -119)]).buffer(1.5, cap_style=2)))
    s.add('Сад над гаражом, без крупных деревьев', 'green', box(-LOT, -50, -50, 50)); s.add('Парк', 'green', LOTG)
    # крыши над путями
    gal = affinity.rotate(box(38, -3, 92, 3), -45, origin=(0, 0)); s.gal = gal
    cn = [('Крытая галерея, r 38–92', gal), ('Козырёк главного входа', affinity.rotate(box(21.5, -7, 38, 7), -45, origin=(0, 0))), ('Навес гостиницы', rot(165, 44, 62.8, 3)), ('Навес жильцов', rot(195, 44, 62.8, 3)), ('Навес офисов, юг', sec(277, 301, skin, 36)), ('Навес к крыльцу', sec(329, 355, skin, 36)), ('Навес выхода Б', rot(aB, 44, R1, 2)), ('Навес выхода А', rot(aA, 44, R1, 2)), ('Навес персонала', rot(75, 44, R1, 2)), ('Навес офисов, север', rot(45, 44, R1, 2.5)), ('Навес вершины', rot(90, 44, R1, 2.5))]
    for nm, g in cn: s.line('canopy', closed(g), .3)
    s.extra['roofs'] = [dict(name=n, poly=[[round(x, 2), round(y, 2)] for x, y in closed(g)[:-1]]) for n, g in cn]
    for r in (66, 92): s.line('ice', [P(r, t) for t in range(0, 361, 2)], .4)
    s.gar = [box(-150, 9.5, -80, 48), box(-150, -48, -50, -9.5)]
    for g in s.gar: s.line('under', closed(g), .3)
    s.line('under', closed(YARD), .3); s.line('under', closed(disc(40)), .3); s.line('under', [(-93, -8), (-40, -8)], .3); s.line('under', [(-93, -1), (-39.8, -1)], .3)
    # деревья: чинары вдоль дорожек и рощи; не на крыше гаража, не ближе 62 м к центру
    hard = unary_union([a['g'] for a in s.areas if a['kind'] != 'green']); no = unary_union([hard.buffer(.9), disc(62), box(-LOT, -50, -50, 50), gal.buffer(3), rot(-45, 59, 92, 4.6)]); tr = []
    def tree(x, y, d, k=.43):
        if max(abs(x), abs(y)) < LOT - d * .42 and not Point(x, y).within(no) and all((x - u) ** 2 + (y - v) ** 2 > ((d + e) * k) ** 2 for u, v, e in tr): tr.append((x, y, d))
    def row(pts, off, step=9, d=9.5):
        l = LineString(pts)
        for i in range(int(l.length / step)):
            q, e = l.interpolate(i * step + 3), l.interpolate(i * step + 3.1); ux, uy = (e.x - q.x) / .1, (e.y - q.y) / .1
            for sg in (-1, 1): tree(q.x - sg * off * uy, q.y + sg * off * ux, d, .34)
    row([P(76, 315), P(215, 315)], 8.6, 9.5, 10); row(T1, 3.5, 7.5); row(T2, 3.5, 7.5); row([P(62, 45), P(214, 45)], 4, 8); row([(0, 62), (0, 154)], 4); row([(0, -154), (0, -100), P(R2, 283)], 4); row([(62, 0), (154, 0)], 5.2); row([P(96.5, t) for t in ang(-135, 135, 3)], 4.2)
    rnd = random.Random(4)
    for _ in range(5200):
        x, y = rnd.uniform(-152, 152), rnd.uniform(-152, 152)
        if math.sin(x * .045 + 1) * math.cos(y * .05) > -.12: tree(x, y, rnd.choice((5.5, 7, 8)))
    s.extra['trees'] = [[round(x, 1), round(y, 1), d] for x, y, d in tr]; s.trees = tr
    for x, y, a, w, n in ((-LOT, 29, 0, 6, 'Въезд в петлю'), (-LOT, -29, 180, 6, 'Выезд из петли'), (-LOT, 0, 0, 16, 'Рампы подвала'), (LOT, 0, 180, 6, 'Пожарный въезд, столбики')): s.doorxy(x, y, a, w, n, 'open')
    s.path('Дорожка 1 насквозь', T1, hide=True); s.path('Дорожка 2 насквозь', T2, hide=True)
    go = lambda *q: list(q)
    s.path('Коляска и гость города: угол ЮВ → тамбур', go(P(217.5, 315), P(30, 317), P(24.35, 320)))
    s.path('Офис 20–28: южная улица → дверь', go((0, -155), (0, -100), P(R2, 283), P(30.4, 285)))
    s.path('Офис 9–18: угол СВ → дверь', go(P(217.5, 45), P(30.7, 45)))
    s.path('Жилец: западная улица → дверь', go((-155, -33.5), (-60, -33.5), P(56, 208), P(50, 196), P(30.7, 195)))
    s.path('Жилец: такси → дверь', go((-62, -16.7), P(30.7, 195)))
    s.path('Гость гостиницы: такси → дверь', go((-62, 16.7), P(30.7, 165)))
    s.path('Вершина: северная улица → дверь', go((0, 155), (0, 30.7)))
    s.path('Ребёнок: дверь жильцов → площадка', go(P(30.7, 195), P(50, 195)) + [P(56, t) for t in ang(199, 250, 4)] + go(P(97, 256), (-24, -112)))
    s.path('Пожарные: западная улица → кольцо → вокруг', go((-155, 29), (-58, 29), P(56, 149)) + [P(56, t) for t in ang(148, -212, 5)], hide=True)
    s.path('Груз: улица → двор на −1', go((-155, 4.5), (-41, 4.5)))
    i1 = LineString(T1).intersection(disc(96.5).exterior); g_ = sorted(i1.geoms, key=lambda q: q.x); a0, a9 = [math.degrees(math.atan2(q.y, q.x)) for q in g_]
    s.path('Зимний обход дорожки 1', go(T1[0], P(96.5, a0)) + [P(96.5, t) for t in ang(a0, a9, 3)] + go(T1[-1]), hide=True)
    for x, y, q, r in ((0, 163, 'Северная улица', 0), (0, -164, 'Южная улица', 0), (-163.5, 95, 'Западная улица: все машины', 90), (163.5, 95, 'Восточная улица', 90)): s.mark(x, y, q, rot=r)
    s.mark(-141, 29.2, 'въезд', fs=9.5); s.mark(-141, -28.8, 'выезд', fs=9.5)
    return s

# ================================================================== ПЕРВЫЙ ПУСК, 144 м
def start():
    s = Sheet('Первый пуск, 144 м', LOTG); a = site()
    T = {q['name']: q['g'] for q in a.areas}
    s.add('Башня: этажи 1–28 работают', 'tower', disc(skin)); s.add('Подиум: открыт восток', 'podium', unary_union([sec(-5, 100, IN, 44)])); s.add('Подиум: запад закрыт до второго пуска', 'closed', sec(100, 275, IN, 44))
    s.add('Рампы под прочной крышей: работают', 'ramp', box(-155, -8, -93, 8))
    FE = lambda t: 92; tun = lambda ax, r0, r1, w: rot(ax, r0, r1, w)
    walk = [('Галерея 1: аллея → главный вход и офисы 20–28', rot(-45, 23, 92, 3)), ('Галерея 2: северо-восток → офисы 9–18', rot(45, 44, 92, 3)), ('Галерея 3: выход лестницы Б', rot(aB, 44, 92, 2)), ('Галерея 4: выход лестницы Г', rot(225, 31, 92, 2.5)), ('Галерея 5: выход А, в галерею 4', LineString([OUTA, P(74, 224)]).buffer(1.6, cap_style=2)), ('Навес: главный вход — офисы 20–28', sec(277, 303, skin, 36).union(sec(303, 312, 25.5, 36)))]
    for n, g in walk: s.add(n, 'path', g)
    s.add('Пожарное кольцо: свободно всегда', 'fire', disc(R2).difference(disc(R1))); s.add('Пожарный въезд с востока', 'fire', box(R1, -3, LOT, 3))
    s.add('Стройплощадка, забор r 92', 'site', disc(92)); s.add('Склад и бытовки стройки', 'site', box(-155, 9.5, -80, 155).difference(disc(92))); s.add('Ворота и бетон', 'site', box(-155, -60, -80, -9.5).difference(disc(92)))
    s.add('Аллея', 'path', T['Аллея к главному входу']); s.add('Дорожки парка', 'path', unary_union([v for k, v in T.items() if 'орожка' in k or k == 'Зимний обход' or 'Дорожки' in k])); s.add('Парк открыт', 'green', LOTG)
    s.line('fence', [P(92, t) for t in range(0, 361, 2)], .5); s.line('ice', [P(66, t) for t in range(0, 361, 2)], .3)
    for ax in (105, 120, 240, 255): s.line('hoist', closed(rot(ax, 31.3, 34.5, 2.2)), .3)
    s.path('Офис 20–28: аллея → дверь', [P(217, 315), P(33, 315), P(33, 286), P(30.5, 285)]); s.path('Офис 9–18: угол СВ → дверь', [P(217, 45), P(30.7, 45)]); s.path('Эвакуация: лестница Б за забор', [OUTB, P(95, aB)]); s.path('Эвакуация: лестница А за забор', [OUTA, P(74, 224.6), P(95, 225)]); s.path('Эвакуация: лестница Г за забор', [P(31, 225), P(95, 225)])
    for x, y, q, r in ((0, 163, 'Северная улица', 0), (0, -164, 'Южная улица', 0), (-163.5, 95, 'Западная улица: стройка и въезд в подвал', 90), (163.5, 95, 'Восточная улица', 90)): s.mark(x, y, q, rot=r)
    s.extra['section'] = [dict(z0=0, z1=48, state='open', text='Этажи 1–8: город, лавки востока, антресоль'), dict(z0=48, z1=138, state='open', text='Этажи 9–28: офисы, свои лифты; 29 — машины лифтов'), dict(z0=138, z1=144, state='deck', text='Защитная палуба, вода, временные приводы, резервный ток'), dict(z0=144, z1=192, state='buffer', text='Пустой отсек: низ открывают, когда стройка ушла выше 192 м'), dict(z0=192, z1=404, state='site', text='Стройка: свои подъёмники снаружи с запада')]
    return s

# ================================================================== проверка
MINW = dict(slide=1.5, exit=1.6, door=1.0, core=1.1, lift=1.1, gate=.55, open=1.2, dock=3.0, drum=3.0)
def check(s, name, cols=True, solid=()):
    bad = []; J = s.json(); g = [(a['name'], Polygon(a['poly'])) for a in J['areas']]
    from shapely.strtree import STRtree
    t = STRtree([q for _, q in g]); mx = 0
    for i, (n, q) in enumerate(g):
        if not q.is_valid: bad.append(('кривой контур', n))
        for k in t.query(q):
            if k > i: v = q.intersection(g[k][1]).area if q.is_valid and g[k][1].is_valid else 0; mx = max(mx, v); (v > (.05 if cols else .2)) and bad.append(('наложение', n, g[k][0], round(v, 2)))
    left = s.bound.difference(unary_union([q for _, q in g]).buffer(.02)).area
    for d in s.doors:
        if d['w'] < MINW[d['type']] - 1e-6: bad.append(('узкая дверь', d['name'], d['w']))
        c, z0 = math.radians(d['a']), [a['g'] for a in s.areas if a['kind'] == 'exit']                  # в закрытый ход ведут только двери лестницы и улицы
        if d['type'] not in ('exit', 'core') and any(q.contains(Point(d['x'] + k * math.cos(c), d['y'] + k * math.sin(c))) for q in z0 for k in (-.6, .6)): bad.append(('чужая дверь в закрытом ходе', d['name']))
        if solid and d['type'] == 'door':                                                              # дверь стоит на границе двух помещений
            e = [next((a['name'] for a in s.areas if a['g'].contains(Point(d['x'] + k * math.cos(c), d['y'] + k * math.sin(c)))), 'улица') for k in (-.6, .6)]
            screen = any(LineString(l['pts']).distance(Point(d['x'], d['y'])) < d['w'] / 2 + .1 for l in s.lines if l['kind'] == 'glass')         # или в стеклянной перегородке
            if e[0] == e[1] and not screen: bad.append(('дверь не в стене', d['name'], e[0]))
        if cols and d['type'] != 'drum':
            z = affinity.rotate(box(d['x'] - 1.2, d['y'] - d['w'] / 2, d['x'] + 1.2, d['y'] + d['w'] / 2), d['a'], origin=(d['x'], d['y']))
            v = z.intersection(COLU).area; v > .01 and bad.append(('колонна у двери', d['name'], round(v, 2)))
        if cols and d['type'] == 'drum' and Point(d['x'], d['y']).buffer(1.5).intersects(COLU): bad.append(('колонна у барабана',))
    if cols:
        for a in s.areas:
            if a['kind'] in ('exit', 'stair', 'lift', 'drive', 'ramp') or 'роход' in a['name'] or 'кольцо' in a['name'] or 'Рампа' in a['name']:
                v = a['g'].intersection(COLU).area; v > .01 and bad.append(('колонна в проходе', a['name'], round(v, 2)))
    for a in s.areas:
        if a['kind'] == 'exit':
            any(q.bounds[0] < 0 and Point(0, 0).distance(q) < 16.5 and Point(0, 0).hausdorff_distance(q) > 42 or q.bounds[2] > 41 and Point(0, 0).distance(q) < 16.5 for q in simple(a['g'].buffer(-1.32))) or bad.append(('ход уже 2,4 м', a['name']))
    # путь: коридор шириной 2·half не задевает колонн и пересекает стены только в дверях
    W = walls(s) if solid else None
    for p in s.paths:
        b = LineString(p['pts']).buffer(p['half'], cap_style=2)
        if cols and b.intersection(COLU).area > .01: bad.append(('колонна на пути', p['who'], round(b.intersection(COLU).area, 2)))
        if W is not None:
            v = LineString(p['pts']).intersection(W); v = 0 if v.is_empty else 1
            if v: bad.append(('стена на пути', p['who'], LineString(p['pts']).intersection(W).wkt[:90]))
    print(f'{name}: площадей {len(g)}, наибольшее наложение {mx:.3f} м², не закрыто {left:.2f} м², дверей {len(s.doors)}, колонн {len(COLS) if cols else 0}, замечаний {len(bad)}')
    for b in bad: print('   !', *b)
    return bad
def gap(d, dep=.9):
    dep = d.get('dep', dep); return affinity.rotate(box(d['x'] - dep, d['y'] - d['w'] / 2, d['x'] + dep, d['y'] + d['w'] / 2), d['a'], origin=(d['x'], d['y']))
OPENKIND = {'path', 'plaza', 'green', 'fire', 'drive', 'water', 'play'}
def walls(s):
    """Стены этажа: границы помещений минус проёмы дверей."""
    L = unary_union([a['g'].boundary for a in s.areas if a['name'] != 'Ядро: стены и шахты сетей']); G_ = [gap(d) for d in s.doors]
    L = L.difference(disc(13.95)); return L.difference(unary_union(G_)) if G_ else L

# ================================================================== расчёты
def ice(h, u=6, th=.025):
    """Снос плоского куска льда толщиной th с высоты h, ветер u на 10 м, рост с высотой в степени 0,22."""
    m = 900 * th; x = z = 0; z = h; vx = vz = 0; dt = .01
    while z > 0:
        w = u * (max(z, 2) / 10) ** .22; rx, rz = w - vx, -vz; v = math.hypot(rx, rz); k = .5 * 1.15 * 1.1 / m * v; vx += k * rx * dt; vz += (k * rz - 9.81) * dt; x += vx * dt; z += vz * dt
    return x
def numbers(S, F, B):
    n = len(STALLS); ga = sum(g.area for g in S.gar); ext = int(ga / 30); flats = 48 * 9; need = math.ceil(flats * .7)
    print('Сквозной проезд на стоянке, м:', [w for w in (3, 3.5, 4, 4.5, 5, 5.5, 6, 6.5) if lane(w)][-1:])
    print(f'Стоянка: норма жилья {flats} × 0,7 = {need}; под башней 3 × {n} = {3 * n}; отдельный гараж {ga:.0f} м² / 30 = {ext}; всего {3 * n + ext}')
    oth = dict(офисы=round(2600 / 10), гостиница=round(318 * .2), город=round(17300 / 200)); print('Допущение сверх жилья', oth, sum(oth.values()), 'всего', need + sum(oth.values()), 'не вошло', need + sum(oth.values()) - 3 * n - ext)
    A = lambda k: sum(a['g'].area for a in S.areas if a['kind'] in k); hard = 310 * 310 - A(('green',)); print(f'Участок 96 100 м²: зелень {A(("green",)):.0f} ({A(("green",)) / 961:.0f} %), твёрдое {hard:.0f}; ливень 30 мм: {hard * .9 * .03 + A(("green",)) * .15 * .03:.0f} м³; дождевой сад {[a["g"].area for a in S.areas if a["name"] == "Дождевой сад"][0]:.0f} м²; деревьев {len(S.trees)}')
    crown = unary_union([Point(x, y).buffer(d / 2) for x, y, d in S.trees])
    for nm, t in (('дорожка 1', S.t1), ('дорожка 2', S.t2)): l = LineString(t).buffer(2.5); print(f'  крона над {nm}: {100 * l.intersection(crown).area / l.area:.0f} %, длина {LineString(t).length:.0f} м')
    up = lambda w: (27 - w) * 9.81; A_ = math.pi * 40 ** 2; wt = 3.5e6 / A_; pl = 5 * 25; print(f'Вода: напор под плитой {up(5):.0f}–{up(2):.0f} кПа, вес башни {wt:.0f} кПа, плита {pl}; подвал 5 × 12 = 60; чтобы не всплыть при запасе 1,1, надо ещё {1.1 * up(2) - pl - 60:.0f} кПа = {100 * (1.1 * up(2) - pl - 60) / wt:.0f} % веса башни')
    print('Лёд 25 мм, ветер 6 м/с внизу, от центра:', {h: round(ice(h) + 31 - 13 * (h / 432) ** 1.1) for h in (48, 90, 144, 288, 384, 432)}); print('  при 3 м/с:', {h: round(ice(h, 3) + 31 - 13 * (h / 432) ** 1.1) for h in (144, 384, 432)})
    for q in (S, F, B):
        for p in q.paths: print(f"  {q.title}: {p['who']}: {p['len']:.0f} м")
    print('Дверей лавок в парк:', len(F.shops), '; ход А', round(LineString([(-12.8, -5.6), (-15, -4.6), OUTA]).length, 1), 'ход Б', round(LineString([(12.8, 5.6), OUTB]).length, 1))

# ================================================================== рисунки
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.patches import PathPatch, Rectangle, Circle
from matplotlib.path import Path
from shapely import maximum_inscribed_circle
for f_ in fm.findSystemFonts():
    if '/Inter-' in f_ and f_.endswith(('Regular.otf', 'Bold.otf', 'SemiBold.otf')): fm.fontManager.addfont(f_)
plt.rcParams['font.family'] = ['Inter', 'DejaVu Sans']; import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR); INK = '#1d262b'
WHO = {'Жилец': '#b5372c', 'Ребёнок': '#b5372c', 'Гость гост': '#a77710', 'Гость верш': '#7a4d94', 'Вершина': '#7a4d94', 'Офис': '#1f6594', 'Коляска': '#2f7d4b', 'Город': '#d2601a', 'Пожарн': '#d01f2e', 'Персонал': '#5c4a86', 'Груз:': '#5c4a86', 'Мусор': '#77602f', 'Грузовик': '#444c52', 'Легковая': '#444c52', 'Эвакуация': '#2f7d4b'}
def patch(ax, g, **k):
    for q in getattr(g, 'geoms', [g]):
        if q.geom_type != 'Polygon': continue
        v, c = [], []
        for r in [q.exterior, *q.interiors]: xy = list(r.coords); v += xy; c += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(v, c), **k))
def seg(ax, g, **k):
    for l in getattr(g, 'geoms', [g]):
        if l.geom_type == 'LineString': ax.plot(*l.xy, **k)
LEG = {}
def draw(s, out, lim, notes, cols=True, wall=True, big=1, own=None, panel=None, H=15):
    """Чертёж слева, экспликация справа. Номер ставится сам: середина самого широкого свободного места; наложения проверяются."""
    x0, y0, x1, y1 = lim; W = H * (x1 - x0) / (y1 - y0); PW = 6.6; fig = plt.figure(figsize=(W + PW, H), dpi=110, facecolor='white'); ax = fig.add_axes([0, 0, W / (W + PW), 1]); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis('off'); m = (x1 - x0) / (W * 110)      # метров в точке
    for a in s.areas: patch(ax, a['g'], fc=KIND[a['kind']][1], ec=KIND[a['kind']][1], lw=.5, zorder=1)
    if own: own(ax, m)
    for x, y, d in getattr(s, 'trees', []): ax.add_patch(Circle((x, y), d / 2, fc='#9dbd83', ec='#6f9158', lw=.5, alpha=.62, zorder=3)); ax.add_patch(Circle((x, y), .45, fc='#5d7d47', lw=0, zorder=3))
    if wall:
        L = walls(s); glass = unary_union([a['g'].boundary for a in s.areas if a['kind'] in ('gallery',)]); seg(ax, L, color=INK, lw=2.1, solid_capstyle='butt', zorder=5)
        if 'Этаж' in s.title: sk = LineString([P(IN(t / 2) + .15, t / 2) for t in range(721)]).difference(unary_union([gap(d) for d in s.doors])); seg(ax, sk, color='white', lw=4.4, zorder=5); seg(ax, sk.buffer(.16, cap_style=2).boundary, color=INK, lw=1, zorder=5.1)
        core = disc(14).difference(unary_union([a['g'] for a in s.areas if a['g'].within(disc(14.1)) and a['name'] != 'Ядро: стены и шахты сетей'])); core = core.difference(unary_union([gap(d, 1.6 if d['type'] == 'core' else .5) for d in s.doors if math.hypot(d['x'], d['y']) < 14.1])); patch(ax, core, fc=KIND['core'][1], ec='none', zorder=4); inn = unary_union([a['g'].boundary for a in s.areas if a['g'].within(disc(14.1)) and a['name'] != 'Ядро: стены и шахты сетей']).difference(unary_union([gap(d) for d in s.doors])); seg(ax, inn, color=INK, lw=1, zorder=5)
        if 'Подвал −1' in s.title: patch(ax, disc(40).difference(disc(39.2)).difference(box(-41, -8, -30, 1)).difference(unary_union([gap(d) for d in s.doors])), fc=INK, ec='none', zorder=5)
        for a in s.areas:
            if a['kind'] == 'lift' and a['g'].area < 12:
                b = a['g'].minimum_rotated_rectangle; c = list(b.exterior.coords); ax.plot([c[0][0], c[2][0]], [c[0][1], c[2][1]], color='#6d7a82', lw=.5, zorder=4.5); ax.plot([c[1][0], c[3][0]], [c[1][1], c[3][1]], color='#6d7a82', lw=.5, zorder=4.5)
            if a['kind'] == 'stair':
                b = a['g'].minimum_rotated_rectangle; c = [Point(q) for q in b.exterior.coords]; i = 0 if c[0].distance(c[1]) > c[1].distance(c[2]) else 1; n = int(c[i].distance(c[i + 1]) / .3); p_, q_, r_, w_ = c[i], c[i + 1], c[(i + 2) % 4], c[(i + 3) % 4]
                for k in range(4, n - 3): t = k / n; ax.plot([p_.x + (q_.x - p_.x) * t, w_.x + (r_.x - w_.x) * t], [p_.y + (q_.y - p_.y) * t, w_.y + (r_.y - w_.y) * t], color='#4c585e', lw=.5, zorder=4.5)
                ax.plot([p_.x * .5 + w_.x * .5 + (q_.x - p_.x) * .15, p_.x * .5 + w_.x * .5 + (q_.x - p_.x) * .85], [p_.y * .5 + w_.y * .5 + (q_.y - p_.y) * .15, p_.y * .5 + w_.y * .5 + (q_.y - p_.y) * .85], color=INK, lw=1, zorder=4.6)
    ST_ = dict(canopy=dict(color='#a2542b', lw=1.5, ls=(0, (5, 2.5)), zorder=6), ice=dict(color='#2f7fa8', lw=1.6, ls=(0, (9, 4, 2, 4)), zorder=6), under=dict(color='#6a6f8a', lw=1.1, ls=(0, (2, 2)), zorder=6), escalator=dict(color='#7d3f14', lw=1.1, zorder=6), mezzanine=dict(color='#1f6594', lw=1.3, ls=(0, (6, 3)), zorder=6), glass=dict(color=INK, lw=1.2, zorder=6), stall=dict(color='#7d868c', lw=.8, zorder=4), fence=dict(color='#a3341f', lw=2.6, zorder=6), hoist=dict(color='#a3341f', lw=1.6, zorder=6))
    ST_['stair-up'] = dict(color='#1f6594', lw=.9, zorder=6)
    for l in s.lines:
        ax.plot(*zip(*l['pts']), **ST_[l['kind']])
        if l['kind'] == 'escalator':
            (ax0, ay0), (ax1, ay1), (ax2, ay2), (ax3, ay3) = l['pts'][:4]; n = 26
            for k in range(1, n): t = k / n; ax.plot([ax1 + (ax2 - ax1) * t, ax0 + (ax3 - ax0) * t], [ay1 + (ay2 - ay1) * t, ay0 + (ay3 - ay0) * t], color='#7d3f14', lw=.35, zorder=6)
        if l['kind'] == 'stair-up':
            for t in range(2, 24): a0 = math.degrees(math.atan2(l['pts'][0][1], l['pts'][0][0])) % 360; a0 = 105 if a0 < 180 else 229; ax.plot(*zip(P(15.75, a0 + t), P(17, a0 + t)), color='#1f6594', lw=.4, zorder=6)
    if cols:
        for _, x, y, r in COLS: ax.add_patch(Circle((x, y), r, fc=INK, ec='white', lw=.6, zorder=8))
    for d in s.doors:
        if not wall or d['type'] in ('core', 'open'): continue
        ux, uy = math.cos(d['a'] * D), math.sin(d['a'] * D); vx, vy = -uy, ux; h = d['w'] / 2; x, y = d['x'], d['y']; c = dict(color=INK, lw=1, zorder=7)
        if d['type'] == 'drum': ax.add_patch(Circle((x, y), 1.5, fc='white', ec=INK, lw=1.3, zorder=7)); [ax.plot([x - 1.4 * math.cos(q * D), x + 1.4 * math.cos(q * D)], [y - 1.4 * math.sin(q * D), y + 1.4 * math.sin(q * D)], **c) for q in (20, 110)]
        elif d['type'] == 'slide': [ax.plot([x + vx * h * a + ux * o, x + vx * h * b + ux * o], [y + vy * h * a + uy * o, y + vy * h * b + uy * o], color='#1f6594', lw=1.6, zorder=7) for a, b, o in ((-1, 0, .1), (0, 1, -.1))]
        elif d['type'] == 'gate': [ax.plot([x + vx * (h + .12) * q - ux * .6, x + vx * (h + .12) * q + ux * .6], [y + vy * (h + .12) * q - uy * .6, y + vy * (h + .12) * q + uy * .6], color='#1f6594', lw=2.2, zorder=7) for q in (-1, 1)]
        elif d['type'] == 'lift': ax.plot([x - vx * h, x + vx * h], [y - vy * h, y + vy * h], color='#0d7a8a', lw=2, zorder=7)
        elif d['type'] in ('door', 'exit', 'dock'):
            two = d['w'] > 1.3
            for q in ((-1, 1) if two else (-1,)):
                w = d['w'] / (2 if two else 1); hx, hy = x + vx * h * q, y + vy * h * q; T = [k / 8 * 90 * D for k in range(9)]; col = '#2f7d4b' if d['type'] == 'exit' else INK
                pts = [(hx + (-vx * q * math.cos(t) + ux * math.sin(t)) * w, hy + (-vy * q * math.cos(t) + uy * math.sin(t)) * w) for t in T]; ax.plot(*zip(*pts), color=col, lw=.6, zorder=7); ax.plot([hx, pts[-1][0]], [hy, pts[-1][1]], color=col, lw=1.3, zorder=7)
    for p in s.paths:
        if p.get('hide'): continue
        col = next(v for k, v in WHO.items() if p['who'].startswith(k)); q = p['pts']; ax.plot(*zip(*q), color='white', lw=4 * big, zorder=9, alpha=.75, solid_joinstyle='round'); ax.plot(*zip(*q), color=col, lw=1.9 * big, zorder=9.1, solid_joinstyle='round'); a, b = q[-2:]; n = math.hypot(b[0] - a[0], b[1] - a[1]); ax.annotate('', b, (b[0] - (b[0] - a[0]) / n * m * 9, b[1] - (b[1] - a[1]) / n * m * 9), arrowprops=dict(arrowstyle='-|>', color=col, lw=1.6, mutation_scale=13), zorder=9.2)
    # подписи: рамки храним, чтобы доказать отсутствие наложений
    boxes = []; busy = [COLU.buffer(.25)] if cols else []; busy += [LineString(p['pts']).buffer(m * 4) for p in s.paths if not p.get('hide')]; busy += [Polygon(l['pts']) for l in s.lines if l['kind'] in ('escalator', 'stair-up')]; busy += [gap(d, 1.4) for d in s.doors if wall]; busy += [LineString(l['pts']).buffer(m * 3) for l in s.lines if l['kind'] in ('canopy', 'under', 'ice', 'fence', 'mezzanine')]
    def put(x, y, t, fs=11, hal='center', col=INK, z=12, weight='normal', halo=True, r=0):
        import matplotlib.patheffects as pe; o = ax.text(x, y, t, fontsize=fs, ha=hal, va='center', color=col, zorder=z, weight=weight, rotation=r, linespacing=1.15, path_effects=[pe.withStroke(linewidth=3, foreground='white')] if halo else None); fig.canvas.draw(); b = o.get_window_extent().transformed(ax.transData.inverted()); boxes.append((t, box(b.x0, b.y0, b.x1, b.y1))); return o
    for k in s.marks: put(k['x'], k['y'], k['text'], k.get('fs', 12), k.get('ha', 'center'), k.get('col', INK), weight=k.get('weight', 'semibold'), r=k.get('rot', 0))
    rows, no = [], {}; n = 0; BUSY = unary_union(busy)
    for a in s.areas:
        if not a['n']: continue
        shop = a['name'].startswith('Лавка')
        key = 'Лавки' if shop else a['name']
        if key not in no: n += 1; no[key] = n; rows.append([n, key, a['g'].area, a['kind'], 1])
        else: q = next(r for r in rows if r[1] == key); q[2] += a['g'].area; q[4] += 1
        a['no'] = no[key]; t = str(no[key]); fs = 10.5; R_ = m * (10.5 + 2.4 * (len(t) - 1)); lab = unary_union([b.buffer(m * 3) for _, b in boxes]) if boxes else Polygon()
        free = a['g'].difference(BUSY).difference(lab); big_ = max(simple(free) or [a['g']], key=lambda q: maximum_inscribed_circle(q).length); l = maximum_inscribed_circle(big_, tolerance=.05); c = l.coords[0]
        if l.length < R_ * .92:                                        # тесно: выноска наружу
            cand = [(c[0] + r_ * math.cos(t_ * D), c[1] + r_ * math.sin(t_ * D)) for r_ in [m * k for k in range(24, 260, 8)] for t_ in range(0, 360, 15)]; every = unary_union([BUSY, lab]); W_ = unary_union([walls(s)]) if wall else Polygon()
            c2 = next(q for q in cand if not Point(q).buffer(R_ * 1.15).intersects(every) and not Point(q).buffer(R_).intersects(W_)); ax.plot([c[0], c2[0]], [c[1], c2[1]], color=INK, lw=.8, zorder=11); ax.add_patch(Circle(c, m * 2.2, fc=INK, lw=0, zorder=11)); c = c2
        ax.add_patch(Circle(c, R_, fc='white', ec=INK, lw=1, zorder=12)); ax.text(*c, t, fontsize=fs, ha='center', va='center_baseline', color=INK, zorder=13, weight='semibold'); boxes.append((t + ' ' + a['name'], Point(c).buffer(R_)))
    bad = [(u, v) for i, (u, b) in enumerate(boxes) for v, c in boxes[i + 1:] if b.intersection(c).area > 1e-6]; bad += [(u, p['who']) for u, b in boxes for p in s.paths if not p.get('hide') and LineString(p['pts']).intersects(b)]; print(f'{out}: подписей {len(boxes)}, наложений {len(bad)}', bad[:6]); s.over = bad
    # правая колонка
    pa = fig.add_axes([W / (W + PW), 0, PW / (W + PW), 1]); pa.set_xlim(0, PW); pa.set_ylim(0, H); pa.axis('off'); pa.plot([.05, .05], [.4, H - .4], color=INK, lw=1); y = H - .75; pa.text(.35, y, s.title, fontsize=21, weight='bold', color=INK, va='center'); y -= .42
    for q in notes[0]: pa.text(.35, y, q, fontsize=10.5, color='#46525a', va='center'); y -= .24
    y -= .12; nl = len({l['kind'] for l in s.lines} - {'glass', 'stair-up'}); left = y - .85 - .235 * (len(notes[1]) + len(s.paths)) - .25 * math.ceil(nl / 2); dy = min(.285, left / max(1, len(rows)))
    for r in rows:
        nm = r[1] + (f', {r[4]} шт.' if r[1] in ('Лавки', 'Ворота сквозь подиум') else ''); pa.add_patch(Rectangle((.35, y - dy * .36), .3, dy * .72, fc=KIND[r[3]][1], ec='#6d777d', lw=.5)); pa.text(.5, y, str(r[0]), fontsize=9.3, ha='center', va='center', weight='semibold', color='white' if r[3] in ('tower', 'core') else INK); pa.text(.78, y, nm, fontsize=10.3, va='center', color=INK); pa.text(PW - .3, y, f'{r[2]:,.0f}'.replace(',', ' '), fontsize=10.3, ha='right', va='center', color=INK); y -= dy
    pa.text(PW - .3, y + dy * len(rows) + dy * .95, 'м²', fontsize=9.5, ha='right', va='center', color='#46525a'); y -= .12; pa.plot([.35, PW - .3], [y + .1, y + .1], color='#9aa4aa', lw=.7); y -= .12
    LN = dict(canopy='крыша над дорогой людей', ice='зона льда: r 66 и r 92 м', under='под землёй: двор, гараж, плита, рампа', escalator='эскалатор', mezzanine='край антресоли +4,2 м', fence='забор стройки r 92', hoist='подъёмник стройки', stall='место машины 2,5 × 5,3')
    ks = [k for k in LN if any(l['kind'] == k for l in s.lines)]; cx = .35
    for i, k in enumerate(ks): X_ = .35 + (i % 2) * 3.1; Y_ = y - (i // 2) * .25; pa.plot([X_, X_ + .42], [Y_, Y_], **{**ST_[k], 'zorder': 2}); pa.text(X_ + .52, Y_, LN[k], fontsize=9, va='center', color=INK)
    y -= .25 * math.ceil(len(ks) / 2) + .08; seen = []
    for p in s.paths:
        k = next((k for k in WHO if p['who'].startswith(k)), None); k and not p.get('hide') and pa.plot([.35, .77], [y, y], color=WHO[k], lw=2.4); pa.text(.87, y, p['who'], fontsize=9.6, va='center', color=INK); pa.text(PW - .3, y, f"{p['len']:.0f} м", fontsize=9.6, ha='right', va='center', color=INK, weight='semibold'); y -= .235
    y -= .08
    for q in notes[1]: pa.text(.35, y, q, fontsize=9.6, color='#46525a', va='center'); y -= .235
    print('   низ колонки', round(y, 2)); L_ = 50 if x1 - x0 > 200 else 10; X_, Y_ = x0 + m * 40, y0 + m * 45; ax.plot([X_, X_, X_ + L_, X_ + L_], [Y_ + m * 8, Y_, Y_, Y_ + m * 8], color=INK, lw=2); ax.text(X_ + L_ + m * 10, Y_, f'{L_} м', fontsize=11, va='center', color=INK)
    X_, Y_ = x1 - m * 50, y1 - m * 110; ax.annotate('', (X_, Y_ + m * 70), (X_, Y_), arrowprops=dict(arrowstyle='-|>', color=INK, lw=2, mutation_scale=20)); ax.text(X_ - m * 18, Y_ + m * 35, 'С', fontsize=13, weight='bold', va='center', ha='center', color=INK)
    if panel: panel(pa, y)
    fig.savefig(os.path.join(HERE, '../court', out)); from matplotlib.transforms import Bbox; b_ = out.split('.')[0]; pa.remove(); fig.savefig(os.path.join(HERE, '../page/img', b_ + '.svg'), bbox_inches=Bbox([[0, 0], [W, H]]))
    LEG[b_] = dict(title=s.title, notes=notes[0] + notes[1], rows=[[r[0], r[1] + (f', {r[4]} шт.' if r[4] > 1 else ''), round(r[2]), KIND[r[3]][1]] for r in rows], paths=[[p['who'], round(p['len']), None if p.get('hide') else next((WHO[k] for k in WHO if p['who'].startswith(k)), None)] for p in s.paths]); plt.close(fig)

if __name__ == '__main__':
    F, S, B1, T0 = floor1(), site(), base1(), start(); BB = [(-1, B1)] + [(l, baseP(l)) for l in (-2, -3, -4)] + [(-5, base5())]
    bad = check(F, 'Этаж 1', solid=True) + check(S, 'Участок', cols=False) + check(B1, 'Подвал −1', solid=True) + check(T0, 'Пуск 144', cols=False)
    for l, b in BB[1:]: bad += check(b, f'Подвал {l}')
    numbers(S, F, B1)
    def street(ax, m): ax.add_patch(Rectangle((-172, -172), 344, 344, fc='#dcdedf', lw=0, zorder=0)); ax.add_patch(Rectangle((-158, -158), 316, 316, fc='#eeeae0', lw=0, zorder=.1))
    def section(pa, y):
        G0, k = 1.0, (y - 1.9) / 432; X = 1.35; pa.text(.35, y - .28, 'Разрез по высоте', fontsize=12.5, weight='semibold', color=INK, va='center'); Rz = lambda z: 31 - 13 * (z / 432) ** 1.1; C = dict(open='#bcd4e2', deck='#c58b3a', buffer='#f1ead6', site='#e2b6a6')
        for q in T0.extra['section']:
            zs = [q['z0'] + (q['z1'] - q['z0']) * i / 12 for i in range(13)]; pa.add_patch(PathPatch(Path([(X - Rz(z) * k * 1.5, G0 + z * k) for z in zs] + [(X + Rz(z) * k * 1.5, G0 + z * k) for z in reversed(zs)]), fc=C[q['state']], ec=INK, lw=.8)); ym = G0 + (q['z0'] + q['z1']) / 2 * k; q['_y'] = ym
        pa.add_patch(PathPatch(Path([(X - 40 * k * 1.5, G0), (X + 40 * k * 1.5, G0), (X + 40 * k * 1.5, G0 - 27 * k), (X - 40 * k * 1.5, G0 - 27 * k)]), fc='#c9cbcd', ec=INK, lw=.8)); pa.plot([.35, 2.35], [G0, G0], color=INK, lw=1.6); ly = 0
        for q in T0.extra['section']:
            yy = max(q['_y'], ly + .43); ly = yy; pa.plot([X + Rz((q['z0'] + q['z1']) / 2) * k * 1.5, 2.15, 2.4], [q['_y'], yy, yy], color='#6d777d', lw=.7); pa.text(2.48, yy, f"{q['z0']}–{q['z1']} м", fontsize=9.6, weight='semibold', va='center', color=INK); w = q['text'].split(' '); L1 = ''
            while w and len(L1) + len(w[0]) < 40: L1 += w.pop(0) + ' '
            pa.text(3.42, yy + (.09 if w else 0), L1, fontsize=8.8, va='center', color=INK); w and pa.text(3.42, yy - .09, ' '.join(w), fontsize=8.8, va='center', color=INK)
        for q in T0.extra['section']: q.pop('_y')
        pa.text(2.48, G0 - .13, '−22…0 м', fontsize=9.6, weight='semibold', va='center', color=INK); pa.text(3.42, G0 - .13, 'Подвал целиком: разгрузка, вода, ток, стоянка', fontsize=8.8, va='center', color=INK)
    draw(F, 'ground-1.png', (-54, -54, 54, 54), (['Восток и юг — офисы и город, запад — дом и гостиница.'], ['Антресоль +4,2 м над лифтовыми залами грузит вторую палубу.', 'Г1 и Г2 дверей здесь не имеют: груз ходит только на −1.']))
    draw(S, 'ground-site.png', (-172, -172, 172, 172), (['Машины только с западной улицы. Парк открыт с четырёх сторон.'], ['Галерея r 38–92 м идёт по оси аллеи, просвет 4,5 м над кольцом.', f'Под садом у западной улицы — отдельный гараж, {int(sum(g.area for g in S.gar) / 30)} мест, пол −4,0 м.']), cols=False, wall=False, own=street)
    draw(B1, 'ground-b1.png', (-82, -46, 44, 46), (['Груз и мусор не поднимаются в залы первого этажа.'], ['Чёрная стена r 40 м — край плиты башни. Двор стоит отдельно, через шов.']), H=13)
    draw(BB[1][1], 'ground-b2.png', (-44, -44, 44, 44), (['Этажи −3 и −4 такие же.'], [f'{len(STALLS)} мест на этаже, проезд между рядами 6,7 м, у главного входа уже.', 'Кладовые за машинами: проход 1,3 м у каждой колонны.']), H=11)
    draw(T0, 'ground-start.png', (-172, -172, 172, 172), (['Этажи 1–28 работают, пока верх строят.'], []), cols=False, wall=False, own=street, panel=section)
    J = dict(units='м, x восток, y север, центр башни 0,0; a — градусы от востока против часовой, у двери это направление прохода', kinds={k: dict(name=n, color=c) for k, (n, c) in KIND.items()}, columns=[dict(id=i, x=x, y=y, r=r) for i, x, y, r in COLS],
             site=S.json(), floor1=F.json(), basement=[dict(level=l, z=ZB[l], **b.json()) for l, b in BB], start144=T0.json())
    json.dump(J, open(os.path.join(HERE, '../page/ground.json'), 'w'), ensure_ascii=False, separators=(',', ':')); print('ground.json', os.path.getsize(os.path.join(HERE, '../page/ground.json')) // 1024, 'КБ; замечаний всего', len(bad) + sum(len(s.over) for s in (F, S, B1, T0)))
    json.dump(LEG, open(os.path.join(HERE, '../page/sheets.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
