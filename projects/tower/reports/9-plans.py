"""Шесть планов башни «Күн» после суда -> ../page/plans.json (продолжение 3-planner.py). Нужны node, shapely, numpy, scipy, matplotlib (картинка).
Форму берёт из page/geometry.js. Комнаты даны по осям стен, стены — отрезки, разрыв в стене = дверь или открытый проход."""
import json, math, os, subprocess, sys, importlib.util
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, linemerge
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../page/plans.json')
D = math.pi / 180; STEP = 2.5; SMOKE = 115                       # шаг ломаной 2,5°
_s = importlib.util.spec_from_file_location('lifts', os.path.join(HERE, '3-lifts.py')); lifts = importlib.util.module_from_spec(_s); _s.loader.exec_module(lifts)
FL = lifts.FL
JS = "const G=require(process.argv[1]);const o={};for(const n of [12,31,36,60,95,96,99]){const f=G.floors[n-1];o[n]=[];for(let i=0;i<3600;i++)o[n].push(G.r(i*G.D/10,f.z))}console.log(JSON.stringify(o))"
RAD = json.loads(subprocess.check_output(['node', '-e', JS, os.path.join(HERE, '../page/geometry.js')]))
pt = lambda r, a: (r * math.cos(a * D), r * math.sin(a * D))
def angs(a, b): k = round((b - a) / STEP); assert abs(k * STEP - (b - a)) < 1e-9, (a, b); return [a + i * STEP for i in range(k + 1)]
def arc(r, a, b): return [pt(r(t) if callable(r) else r, t) for t in angs(a, b)]
disc = lambda r: Polygon(arc(r, 0, 357.5))
ST = json.load(open(os.path.join(HERE, '../page/structure.json')))     # стены ядра и колонны — от конструктора
def ringwall(z): return [(c['r'], c['r'] - c['t']) for c in sorted(ST['core'], key=lambda c: -c['r']) if c['z0'] <= z < c['z1']]   # наружное, внутреннее кольцо
def bars(kind, z):                                           # сечение стержней на отметке: x, y, радиус, имя
    o = []
    for c in ST[kind]:
        for g in c['segs']:
            (x0, y0, z0), (x1, y1, z1) = g['a'], g['b']
            if z0 <= z < z1: t = (z - z0) / (z1 - z0); o.append((x0 + t * (x1 - x0), y0 + t * (y1 - y0), g['r'], c['id']))
    return o

class Plan:
    def __init__(s, n, title, note, corr, corrname='Кольцевой коридор'):
        s.n, s.title, s.note = n, title, note; s.f = FL[n]; w = ringwall(s.f['z']); (s.core, s.ci), (s.k1, s.k0) = w if len(w) == 2 else ((w[0][0],) * 2, w[0]); s.src = [(7.55, 3.2), (-7.55, -3.2)]; s.ringA = math.pi * (s.core ** 2 - s.ci ** 2 + s.k1 ** 2 - s.k0 ** 2); s.cr = s.core + corr; s.cols = bars('columns', s.f['z']); s.posts = bars('posts', s.f['z'] + .5)
        tab = RAD[str(n)]; s.out = lambda a: tab[int(round((a % 360) * 10)) % 3600] - .35
        s.rooms, s.gaps, s.extra, s.open = [], [], [], []
        s.contour = Polygon([pt(s.out(t / 2), t / 2) for t in range(720)]); s.disc = disc(s.k0); s.used = Polygon()
        # кольцо коридора режем надвое, чтобы у многоугольника не было дыры
        for a, b, t in ((SMOKE - 180, SMOKE, 'дымовой отсек Б'), (SMOKE, SMOKE + 180, 'дымовой отсек А')):
            if n == 12:                                      # перед лифтами кольцо шире: 2,8 м вместо 1,8
                m = 40 if a < 0 else 140; w = 16.8; o = (arc(s.cr, a, m) + arc(w, m, b)) if a < 0 else (arc(w, a, m) + arc(s.cr, m, b))
                s.add(f'{corrname}, {t}', 'corridor', Polygon(arc(s.core, a, b) + o[::-1]))
            else: s.add(f'{corrname}, {t}', 'corridor', Polygon(arc(s.core, a, b) + arc(s.cr, a, b)[::-1]))
        for a in (SMOKE, SMOKE - 180):                       # дымовые двери: стена поперёк кольца с проёмом
            e = 16.8 if n == 12 and a > 0 else s.cr; s.pdoor((s.core + e) / 2, a, 1.8 if e - s.core > 2.2 else 1.2)
    def add(s, name, kind, poly):
        assert poly.geom_type == 'Polygon' and poly.is_valid and not poly.interiors, (name, poly.geom_type)
        s.rooms.append([name, kind, poly])
    def sec(s, name, kind, a, b, r0=None, r1=None):
        s.add(name, kind, Polygon(arc(r0 or s.cr, a, b) + arc(r1 or s.out, a, b)[::-1]))
    def c(s, name, kind, x0, y0, x1, y1, cut=None):         # помещение ядра: прямоугольник, обрезанный внутренней стеной ядра
        g = box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)).intersection(s.disc)
        if cut: g = g.difference(cut)
        g = g.difference(s.used)
        ps = [p for p in getattr(g, 'geoms', [g]) if p.area > .3]
        for i, p in enumerate(ps): s.add(name if len(ps) == 1 else f'{name} {i + 1}', kind, p); s.used = s.used.union(p.buffer(1e-7, join_style=2))
    def door(s, x, y, w=1.0): s.gaps.append(Point(x, y).buffer(w / 2))
    def pdoor(s, r, a, w=1.0): s.door(*pt(r, a), w)
    def cdoor(s, a, w=1.0, inner=True):                      # проём сквозь обе стены ядра (или только наружную)
        g = LineString([pt((s.k0 if inner else s.ci) - .3, a), pt(s.core + .25, a)]).buffer(w / 2, cap_style=2)
        if a == SV: g = g.difference(box(-20, -20, 20, 2 * DY + .1))     # раньше этот проём срезал угол стены пожарного холла Б
        s.gaps.append(g)
    def ann(s, name, kind, a, b): s.sec(name, kind, a, b, s.k1, s.ci)     # отсек между кольцами ядра
    def wall(s, pts): s.extra.append(LineString(pts))
    def walls(s):
        L = unary_union([p.exterior for _, _, p in s.rooms] + s.extra)
        L = L.difference(unary_union(s.gaps + [o.buffer(.12, cap_style=2) for o in s.open]))
        L = linemerge(L) if L.geom_type != 'LineString' else L; out = []
        for g in getattr(L, 'geoms', [L]):
            q = list(g.simplify(.004).coords)
            out += [[[round(v, 3) for v in a], [round(v, 3) for v in b]] for a, b in zip(q, q[1:]) if math.dist(a, b) > .03]
        return out

DY = 2.65                                                    # ширина ячейки лифта; глубина 2,8 м
def cell(i): return -3 * DY + DY * (i - 2)                   # низ ячейки i = 2…7
FA, FB, SV, NW, SE = 203.75, 23.75, 38.75, 148, 328          # оси сквозных проёмов, градусы: одинаковы на этажах 1–95
def core(P):
    """Внутри кольца r = 10 всё, что идёт насквозь до 384 м. Лифты офисов и санузлы — между кольцами."""
    n = P.n; use = {12: 'off', 31: 'hot', 36: 'hot', 60: 'res'}[n]
    for i in range(2, 8):
        for sd, k in (('W', -1), ('E', 1)):
            t = sd + str(i)
            if t in ('E6', 'W3'): nm, stop = 'Пожарный лифт', True
            elif t == 'E7': nm, stop = 'Служебный лифт', True
            elif t in ('E4', 'E5'): nm, stop = ('Экспресс вершины и пожарный' if t == 'E4' else 'Экспресс вершины'), False
            elif t in ('E2', 'E3', 'W2'): nm, stop = 'Экспресс жильцов', False
            else: nm, stop = ('Лифт жильцов', True) if use == 'res' else ('Лифт гостиницы', use == 'hot')
            P.c(f'{nm} {t}' + ('' if stop else ' (мимо)'), 'lift', k * 1.6, cell(i), k * 4.4, cell(i) + DY)
            if stop: P.door(k * (4.4 if t in ('E6', 'E7', 'W3') else 1.6), cell(i) + DY / 2, 1.1)
    P.c('Лестница Б', 'stair', 5.6, -3.55, 8.4, DY); P.c('Лестница А', 'stair', -8.4, -DY, -5.6, 3.55)
    for k in (1, -1): P.wall([(7 * k, k * (-3.55 + 1.3)), (7 * k, k * (DY - 1.3))])      # стенка между маршами
    P.c('Подпор воздуха Б', 'shaft', 4.4, -3.55, 5.6, DY); P.c('Подпор воздуха А', 'shaft', -5.6, -DY, -4.4, 3.55)
    P.c('Пожарный холл Б, место ожидания', 'hall', 4.4, DY, 14, 2 * DY); P.c('Пожарный холл А, место ожидания', 'hall', -14, -2 * DY, -4.4, -DY)
    P.door(7.55, DY); P.door(-7.55, -DY)
    P.c('Мусорная и уборка, закрыта от холла Б', 'service', 4.4, 2 * DY, 14, 3 * DY)
    goods = n <= 42
    P.c('Грузовой лифт Г1', 'lift', -6.9, 3.55, -4.4, 6.05)
    P.c('Грузовой лифт Г2' if goods else 'Колясочная, без зарядки', 'lift' if goods else 'service', 4.4, -6.05, 6.9, -3.55)
    P.c('Тамбур Г1', 'service', -14, 3.55, -6.9, 6.05); P.c('Тамбур Г2' if goods else 'Тамбур колясочной', 'service', 6.9, -6.05, 14, -3.55)
    P.door(-6.9, 4.8, 1.3); P.door(6.9, -4.8, 1.3)
    if n == 12: P.c('Серверная, архив, почта', 'service', -1.6, -2, 1.6, 14); P.c('Шахта сетей офисов', 'shaft', -1.6, -14, 1.6, -2)
    else: P.c('Холл лифтов за дымовыми дверями', 'hall', -1.6, -14, 1.6, 14)
    for nm, q in (('СВ', (0, 0, 14, 14)), ('СЗ', (-14, 0, 0, 14)), ('ЮЗ', (-14, -14, 0, 0)), ('ЮВ', (0, -14, 14, 0))): P.c('Сети ' + nm, 'shaft', *q)
    A = P.ann                                                # между кольцами: 2,5 м до 30 этажа, 1,0–1,2 м выше
    A('Проход к лестнице Б', 'hall', 17.5, 30); P.cdoor(FB, 1.2); A('Проход к лестнице А', 'hall', 197.5, 210); P.cdoor(FA, 1.2)
    A('Проход служебный', 'service', 30, 42.5 if n == 12 else 47.5); P.cdoor(SV, 1.1)
    A('Проход грузовой Г1', 'service', 142.5, 155); P.cdoor(NW, 1.3)
    A('Проход грузовой Г2' if goods else 'Проход к колясочной', 'service', 322.5, 335); P.cdoor(SE, 1.3)
    if n == 12:
        for i, a in enumerate((42.5, 60, 102.5, 120)): A(f'Лифт офисов низ {i + 1}, две палубы', 'lift', a, a + 17.5); P.cdoor(a + 8.75, 1.2, False)
        for i, a in enumerate((222.5, 240, 282.5, 300)): A(f'Лифт офисов верх {i + 1}, две палубы (мимо)', 'lift', a, a + 17.5)
        A('Проход к серверной', 'service', 82.5, 97.5); P.cdoor(90, 1.8); A('Шахта офисов юг', 'shaft', 262.5, 277.5)
        for a, b in ((77.5, 82.5), (97.5, 102.5), (137.5, 142.5), (257.5, 262.5), (277.5, 282.5), (317.5, 322.5)): A(f'Шахта {b:g}°', 'shaft', a, b)
        for nm, k, a, b in (('Санузел женский 1', 'wc', 335, 360), ('Санузел мужской 1', 'wc', 0, 17.5), ('Санузел женский 2', 'wc', 155, 167.5), ('Санузел доступный', 'wc', 167.5, 180), ('Санузел мужской 2', 'wc', 180, 197.5), ('Уборочная и вода', 'service', 210, 222.5)): A(nm, k, a, b); P.cdoor((a + b) / 2, 1.0, False)
    else:
        A('Проход холла север', 'hall', 82.5, 97.5); A('Проход холла юг', 'hall', 262.5, 277.5); P.cdoor(90, 1.6); P.cdoor(270, 1.6)
        for i, (a, b) in enumerate(((47.5, 82.5), (97.5, 142.5), (155, 197.5), (210, 262.5), (277.5, 322.5), (335, 377.5))): A(f'Шахта сетей кольцевая {i + 1}', 'shaft', a, b)
    rest = P.disc.difference(P.used); P.rest = rest.area
    if P.rest > .5: print('  ядро: не распределено, м²', round(P.rest, 2))

def net(p, t=.1): return p.buffer(-t, join_style=2).area    # чистая площадь: минус половины стен 0,2 м
def mid_wall(P, a, r0, r1, off=0):                            # стена вдоль радиуса, сдвинутая параллельно на off метров
    u = (math.cos(a * D), math.sin(a * D)); v = (-u[1], u[0]); return [(r * u[0] + off * v[0], r * u[1] + off * v[1]) for r in (r0, r1)]

def office():
    P = Plan(12, 'Офисный этаж', 'Три рабочих зала у стекла, встречи и техника в тени у ядра. Кольцо разделено дымовыми дверями: у каждой лестницы свой отсек.', 1.8); core(P)
    P.sec('Кухня и столовая этажа', 'room', -90, -60); P.pdoor(P.cr, -75, 1.8); P.sec('Гостиная у золотой борозды', 'room', -60, -30); P.pdoor(P.cr, -45, 1.8); P.pdoor(17.4, -60, 2)
    P.sec('Библиотека, тихая работа', 'room', 60, 75, 16.8); P.pdoor(16.8, 67.5)
    P.sec('Зал встреч на 60', 'room', 150, 180); P.pdoor(P.cr, 157.5, 1.2); P.pdoor(P.cr, 172.5, 1.2)
    work, r = 0, 20.0                                        # средний ряд комнат кончается на оси колонн, перегородки — в колонны
    def hall(nm, a, b, inner, ks, doors):
        nonlocal work
        poly = Polygon(inner + arc(P.out, a, b)[::-1]); m = int(net(poly) / 8.5); work += m; P.add(f'Рабочий зал {nm}, {m} мест', 'work', poly)
        for q in doors: P.pdoor(*q)
        for q, c0, c1 in ks: P.sec(q, 'service' if 'Печать' in q else 'room', c0, c1, r1=r); P.pdoor(P.cr, (c0 + c1) / 2)
    hall('восток', -30, 60, arc(P.cr, -30, -15) + arc(r, -15, 30) + arc(P.cr, 30, 40) + arc(16.8, 40, 60), [('Переговорная на 8', -15, 0), ('Кабинки для звонков', 0, 15), ('Печать и гардероб', 15, 30)], [(P.cr, -23, 1.8), (16.8, 51, 1.8)])
    hall('север', 75, 150, arc(16.8, 75, 140) + arc(P.cr, 140, 150), [], [(16.8, 82.5, 1.8), (16.8, 105, 1.8), (P.cr, 145, 1.2)])
    hall('юго-запад', 180, 270, arc(P.cr, 180, 195) + arc(r, 195, 255) + arc(P.cr, 255, 270), [('Переговорная на 8', 195, 210), ('Печать и гардероб', 210, 225), ('Кабинки для звонков', 225, 240), ('Переговорная на 8', 240, 255)], [(P.cr, 187, 1.8), (P.cr, 263, 1.8)])
    P.people = work; return P

def hotel():
    P = Plan(36, 'Гостиничный этаж', '30 номеров. Щель между фасадной колонной и стеной номера закрыта шкафом, у окна остаётся около 2,8 м.', 1.6); core(P)
    k = [0]
    def room(a, b, kind='std'):
        k[0] += 1; g = Polygon(arc(P.cr, a, b) + arc(P.out, a, b)[::-1]); nm = {'std': 'Номер', 'suite': 'Сюит', 'acc': 'Номер доступный'}[kind]
        P.add(f'{nm} {3600 + k[0]}, {net(g):.0f} м²', 'room', g)
        if kind == 'std':                                    # санузел у той стены, где колонна: за ним она становится нишей шкафа
            left = a % 30 == 0; side, wet = (b, a) if left else (a, b); o = -1.2 if left else 1.2
            w = mid_wall(P, side, 14.1, 17.1, o); P.wall(w); P.wall([w[0], pt(14.1, wet)]); P.wall([w[1], pt(17.1, wet)])
            P.door(w[0][0] * .4 + w[1][0] * .6, w[0][1] * .4 + w[1][1] * .6, .85); P.door(*mid_wall(P, side, P.cr, P.cr, o * .52)[0], .95)
        else:                                                # большой санузел 2,5 × 3,3 м, разворот коляски 1,5 м
            r1 = 17.1; left = kind == 'suite' or a % 30 == 0; h = a + 7.5 if left else b - 7.5; wet = (a, h) if left else (h, b); dry = (h, b) if left else (a, h)
            P.wall(arc(r1, *wet)); P.wall([pt(P.cr, h), pt(r1, h)]); P.pdoor(15.3, h, 1.0); P.pdoor(P.cr, h + (1 if left else -1) * 3.4, 1.0)
    P.sec('Гостиная этажа у золотой борозды', 'hall', -110, -90); P.pdoor(P.cr, -100, 2.2); room(-90, -70, 'suite')
    for a in range(-70, 0, 10): room(a, a + 10)
    room(0, 15, 'acc'); room(15, 30, 'acc')
    for a in range(30, 150, 10): room(a, a + 10)
    for x, y, q, i in P.posts:                               # щель между фасадной колонной и ближней перегородкой закрыта шкафом
        a = math.atan2(y, x) / D % 360; s0 = round(a / 10) * 10; rp = math.hypot(x, y)
        if s0 % 360 not in (0, 10, 20, 230, 260, 280, 160) and .7 < rp * math.sin(abs(a - s0) * D) < 1.6: P.wall([pt((rp - q) , s0), pt(rp - q * .9, s0 + (a - s0) * .8)]); P.niche = getattr(P, 'niche', 0) + 1
    P.sec('Бельевая и горничные', 'service', 150, 160); P.pdoor(P.cr, 155)
    for a in range(160, 220, 10): room(a, a + 10)
    room(220, 240, 'suite'); room(240, 250); P.people = round(k[0] * 1.5 * .85); return P

def flats():
    P = Plan(60, 'Жилой этаж', 'Девять квартир: перегородки у окна встают рядом с фасадными колоннами, колонна держит полку или стол. Мелкое место борозды отдано соседям.', 1.6); core(P)
    ri = 16.2; ppl = 0; P.fl = []
    def flat(a, n, flip=False, acc=False):
        nonlocal ppl
        w = 45 if n == 4 else 30; b = a + w; m = lambda t: b - t if flip else a + t
        g = Polygon(arc(P.cr, a, b) + arc(P.out, a, b)[::-1]); P.add(f'Квартира{" доступная" if acc else ""}, {n + 1 if n == 2 else n} комн., {net(g):.0f} м²', 'flat', g); P.fl.append((n, round(net(g)))); ppl += {1: 1.5, 2: 2.3, 4: 3.4}[n]
        rad = lambda t, r0, r1: P.wall([pt(r0, m(t)), pt(r1 or P.out(m(t)), m(t))]); arcw = lambda r, t0, t1: P.wall([pt(r, m(t0 + (t1 - t0) * i / 8)) for i in range(9)])
        # перегородки двухкомнатной совпадают с 9-interior.py: у окна они в 0,7 м от фасадных колонн, колонна держит полку или стол
        kids = lambda: (rad(9.23, P.cr, 0), arcw(16.6, 0, 9.23), arcw(18.44, 0, 9.23), [P.pdoor(q, m(9.23), .9) for q in (15.55, 17.4, 19.05)])
        if n == 2:
            kids(); rad(20.77, P.cr, 15.5); rad(20.77, 18.74, 0); arcw(15.0, 20.77, 30); arcw(18.74, 20.77, 30); [P.pdoor(q, m(20.77), .9) for q in (14.3, 19.4)]; P.pdoor(P.cr, m(14.28), .9)
        elif n == 4:                                         # гостиная 15° и три спальни; к дальней спальне проход за колонной
            kids(); rad(24.25, P.cr, 16.95); rad(35.77, P.cr, 0); rad(24.25, 18.74, 0); arcw(16.95, 24.25, 45); arcw(18.74, 24.25, 35.77)
            P.pdoor(15.0, m(24.25), 1.4); P.pdoor(17.85, m(35.77), .9); P.pdoor(18.74, m(32.5), .9); P.pdoor(16.95, m(41), .9); P.pdoor(P.cr, m(16.5), .9)
        else:                                                # одна большая комната, кухня у мелкой части
            P.wall(arc(ri, a, b)); mid = (P.cr + ri) / 2; rad(10, P.cr, ri); P.pdoor(mid, m(10), .9); P.gaps.append(LineString(arc(ri, *sorted((m(12.5), m(25))))).buffer(.15)); P.pdoor(P.cr, m(20))
    P.sec('Общая комната соседей у борозды', 'hall', -150, -120); P.pdoor(P.cr, -128, 1.2)
    KT = 5.6; P.wall([pt(P.cr, 225 - KT), pt(15.98, 225 - KT)]); P.wall([pt(15.98, 225 - KT - (15 - KT) * i / 6) for i in range(7)]); P.pdoor(15.3, 225 - KT, .9)
    flat(-120, 1, True); flat(-90, 2, True); flat(-60, 4); flat(-15, 4, True); flat(30, 2, True); flat(60, 2, True); flat(90, 4); flat(135, 4, True); flat(180, 2, True, acc=True); P.people = round(ppl); return P

def garden():
    P = Plan(31, 'Полуденный сад', 'Лифт гостиницы открывается на юг: перед гостем сад высотой 14,4 м и колонна-гномон, по бокам стойка и ресторан. Из бара два выхода.', 2.5, 'Галерея'); core(P); g0 = P.cr
    P.sec('Полуденный сад, высота 14,4 м', 'garden', -130, -50); P.pdoor(g0, -115, 1.8); P.pdoor(g0, -90, 2.4); P.pdoor(g0, -59, 1.8)
    r = 17.4                                                 # ряд комнат у ядра кончается до колонн
    P.add('Лобби и стойка гостиницы', 'hall', Polygon(arc(g0, -50, -30) + arc(r, -30, -15) + arc(P.out, -50, -15)[::-1])); P.pdoor(g0, -42, 3); P.pdoor(16, -50, 1.8)
    P.sec('Багаж', 'service', -30, -15, r1=r); P.pdoor(g0, -25, 1.3); P.pdoor(16, -30, 1.2)
    for nm, k, a, b in (('Санузел женский', 'wc', -15, -2.5), ('Санузел мужской', 'wc', -2.5, 7.5), ('Санузел доступный', 'wc', 7.5, 15), ('Администратор', 'service', 15, 22.5), ('Второй выход из бара', 'corridor', 22.5, 30)): P.sec(nm, k, a, b, r1=r); P.pdoor(g0, (a + b) / 2, 1.2 if 'выход' in nm else 1.0)
    P.sec('Бар с видом на восток', 'room', -15, 30, r0=r); P.pdoor(r, 25.2, 1.2); P.open.append(LineString([pt(r + .8, -15), pt(25.5, -15)]))
    P.sec('Зал встреч', 'room', 30, 60); P.pdoor(g0, 36, 1.2); P.pdoor(g0, 54, 1.2)
    P.sec('Спортзал', 'room', 60, 90); P.pdoor(g0, 66, 1.2); P.pdoor(g0, 84, 1.2); P.sec('Раздевалки и сауна', 'room', 90, 105); P.pdoor(g0, 97.5); P.pdoor(23, 90, 1.2)
    P.sec('Комнаты персонала и бельё', 'service', 105, 120); P.pdoor(g0, 110); P.sec('Кухня', 'service', 120, 150); P.pdoor(g0, 146, 1.3); P.pdoor(g0, 125, 1.0)
    g = Polygon(arc(g0, 150, 230) + arc(P.out, 150, 230)[::-1]); P.add(f'Ресторан, {int(net(g) / 2.2)} мест', 'room', g); P.pdoor(g0, 170, 1.8); P.pdoor(g0, 220, 1.8); P.pdoor(16, 150, 1.4); P.pdoor(16, 230, 1.8)
    P.people = int(net(g) / 2.2) + 120; return P

def columns(P):
    """Колонны и стойки против дверей, коридора, ядра и середины комнат."""
    free = []; big = ('Общая комната', 'Фойе', 'Бак', 'Насосная', 'Убежище', 'Установка', 'Рабочий зал', 'Ресторан', 'Полуденный сад', 'Лобби', 'Бар')
    walls = unary_union([p.exterior for _, _, p in P.rooms] + P.extra); minc = 9
    for x, y, r, i in P.cols:
        c = Point(x, y).buffer(r)
        for n, k, p in P.rooms:
            if k in ('corridor', 'lift', 'stair', 'shaft') and not n.startswith(('Фойе', 'Под стеклом')): minc = min(minc, c.distance(p)); assert not c.intersects(p), (i, n)
        minc_d = min(c.distance(g) for g in P.gaps); assert minc_d > .05, ('колонна в двери', i, minc_d)
        if Point(x, y).distance(walls) > r:
            n = next(n for n, k, p in P.rooms if p.contains(Point(x, y))); free.append(f'{i}: {n}'); assert n.startswith(big), (i, n)
    print('   колонны: до коридора и ядра ≥ %.2f м, до дверей чисто; в стенах %d из 12; отдельно стоят в залах: %s' % (minc, 12 - len(free), '; '.join(free) or 'нет'))
    inner = walls.difference(Polygon([pt(P.out(t), t) for t in range(360)]).exterior.buffer(.3)); d = [Point(x, y).distance(inner) for x, y, r, _ in P.posts]
    print('   стойки у стекла: %d, из них в стене %d, у окна в комнате %d (до ближайшей стены %.1f–%.1f м)' % (len(d), sum(v < .7 for v in d), sum(v >= .7 for v in d), min([v for v in d if v >= .7]), max(d)))

def check(P, W):
    f = P.f; A = f['area']; ps = [p for _, _, p in P.rooms]; S = sum(p.area for p in ps)
    contour = P.contour
    ov = max((a.intersection(b).area for i, a in enumerate(ps) for b in ps[:i]), default=0)
    # хорда ломаной в 2,5° может срезать впадину борозды внутрь фасада: меряем в миллиметрах
    sag = max((Point(q).distance(contour) if not contour.contains(Point(q)) else 0) for p in ps for a, b in zip(p.exterior.coords, p.exterior.coords[1:]) for q in [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)])
    real = Polygon([pt(P.out(t / 2) + .35, t / 2) for t in range(720)]); assert all(real.contains(p) for p in ps)
    facade = A - contour.area; ring = P.ringA; bal = (S + facade + ring) / A
    kinds = {}
    for _, k, p in P.rooms: kinds[k] = kinds.get(k, 0) + p.area
    inner = unary_union([LineString(w) for w in W]).buffer(.1, cap_style=2).intersection(unary_union(ps)).area
    useful = sum(p.area for n, k, p in P.rooms if k != 'corridor' and p.representative_point().distance(Point(0, 0)) > P.core)
    print(f"  этаж {A:.0f}, комнаты {S:.0f}, фасад {facade:.0f}, стены ядра {ring:.0f}, баланс {bal:.4f}; перегородки внутри комнат ≈{inner:.0f}; вне ядра и коридора {useful:.0f} = {useful / A:.0%}; наложение {ov:.1e}; срез хорды {sag * 1000:.0f} мм; людей {P.people}")
    print('  ', {k: round(v) for k, v in sorted(kinds.items())})
    assert ov < 1e-3 and abs(bal - 1) < .02 and P.rest < 1
    return A, S, useful

def exits(P, W, h=.15):
    """Обход сеткой: от каждой точки комнат, где бывают люди, до двух лестниц через разрывы в стенах."""
    import numpy as np, shapely
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    N = 2 * int(31 / h) + 1; xs = (np.arange(N) - N // 2) * h; X, Y = np.meshgrid(xs, xs)
    ps = unary_union([p for _, _, p in P.rooms if _ != 'x'] + P.gaps).intersection(P.contour).difference(unary_union([Point(x, y).buffer(q) for x, y, q, _ in P.cols + P.posts]))
    ban = unary_union([p for _, k, p in P.rooms if k in ('lift', 'shaft')]); wl = unary_union([LineString(w) for w in W]).buffer(.11)
    free = shapely.contains_xy(ps, X, Y) & ~shapely.contains_xy(ban, X, Y) & ~shapely.contains_xy(wl, X, Y)
    idx = -np.ones(free.shape, int); idx[free] = np.arange(free.sum()); I, J, V = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (1, -2), (2, -1)):
        a = idx[:N - dy, max(0, -dx):N - max(0, dx)]; b = idx[dy:, max(0, dx):N - max(0, -dx)]; m = (a >= 0) & (b >= 0)
        if max(abs(dx), dy) == 2:                             # ход конём не должен резать угол стены
            q = idx[dy // 2:N - dy + dy // 2, max(0, -dx) + int(dx / 2):N - max(0, dx) + int(dx / 2)]; m &= q >= 0
        I += [a[m]]; J += [b[m]]; V += [np.full(m.sum(), h * math.hypot(dx, dy))]
    G = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(free.sum(),) * 2).tocsr()
    src = lambda x, y: idx[int(round(y / h)) + N // 2, int(round(x / h)) + N // 2]
    d = dijkstra(G, directed=False, indices=[src(*q) for q in P.src]); xf, yf = X[free], Y[free]; res = []
    for n, k, p in P.rooms:
        if k in ('lift', 'shaft', 'stair') or n.startswith('Бак'): continue
        m = shapely.contains_xy(p.buffer(-.25), xf, yf); dd = d[:, m]; bad = ~np.isfinite(dd).all(0)
        if m.sum() == 0 or bad.mean() > .05: print('   НЕТ ПУТИ:', n, m.sum(), bad.mean()); P.fail = getattr(P, 'fail', []) + [n]
        else: v = dd[:, ~bad]; res.append((v.min(0).max(), v.max(0).max(), n))
    print('   путь до ближней лестницы ≤ %.0f м (%s), до дальней ≤ %.0f м' % (max(res)[0], max(res)[2], max(r[1] for r in res))); P.res = res; return max(res)[0], max(r[1] for r in res)

def belt():
    """Этаж 95, пояс 379,2: переход лестницы А, убежище, установка воздуха вершины, два бака гасителя по 86° дуги."""
    P = Plan(95, 'Пояс под вершиной', 'Лестница А переходит внутри ядра под вершину. Вокруг: два убежища, воздух вершины и два бака гасителя вместо сплошного кольца воды.', 1.5)
    c, d = P.c, P.door
    for i in range(4, 8): c(f'Верх шахты жильцов W{i}', 'lift', -1.6, cell(i), -4.4, cell(i) + DY)
    c('Верх пожарного лифта А и его машина', 'lift', -1.6, cell(3), -4.4, cell(3) + DY); c('Машина служебного лифта', 'lift', 1.6, cell(7), 4.4, cell(7) + DY)
    c('Экспресс вершины и пожарный E4', 'lift', 1.6, cell(4), 4.4, cell(4) + DY); c('Экспресс вершины E5', 'lift', 1.6, cell(5), 4.4, cell(5) + DY); c('Пожарный лифт E6', 'lift', 1.6, cell(6), 4.4, cell(6) + DY)
    d(1.6, cell(4) + DY / 2, 1.1); d(1.6, cell(5) + DY / 2, 1.1); d(4.4, cell(6) + DY / 2, 1.1)
    c('Лестница Б', 'stair', 5.6, -3.55, 8.4, DY); c('Лестница А, снизу до 95', 'stair', -8.4, -DY, -5.6, 3.55); c('Лестница А, от 95 вверх', 'stair', -1.6, -5.45, 4.6, -DY)
    for k in (1, -1): P.wall([(7 * k, k * (-3.55 + 1.3)), (7 * k, k * (DY - 1.3))])
    P.wall([(-.3, -4.05), (3.3, -4.05)])
    c('Подпор воздуха Б', 'shaft', 4.4, -DY, 5.6, DY); c('Подпор воздуха А', 'shaft', -5.6, -DY, -4.4, 3.55)
    c('Пожарный холл Б, место ожидания', 'hall', 4.4, DY, 14, 2 * DY); c('Пожарный холл А, место ожидания', 'hall', -14, -2 * DY, -4.4, -DY); d(7.55, DY); d(-7.55, -DY)
    c('Огнестойкий переход лестницы А', 'corridor', -7.2, -7.6, 1.6, -2 * DY); d(-5.9, -2 * DY, 1.2); d(-.95, -5.45, 1.1); d(-.95, -DY, 1.1)
    c('Холл лифта E4, место ожидания', 'hall', -1.6, -DY, 1.6, 0); c('Холл пояса', 'hall', -1.6, 0, 1.6, 14); d(0, 0, 1.3)
    c('Каналы воздуха вершины', 'shaft', 1.6, -14, 4.4, -5.45); c('Мусорная и уборка, закрыта от холла Б', 'service', 4.4, 2 * DY, 14, 3 * DY)
    c('Верх грузового лифта Г1 и машина', 'lift', -6.9, 3.55, -4.4, 6.05); c('Тамбур Г1', 'service', -14, 3.55, -6.9, 6.05); d(-6.9, 4.8, 1.3)
    c('Насосы пожарной воды', 'service', 4.4, -14, 14, -3.55)
    for nm, q in (('СВ', (0, 0, 14, 14)), ('СЗ', (-14, 0, 0, 14)), ('ЮЗ', (-14, -14, 0, 0)), ('ЮВ', (0, -14, 14, 0))): c('Сети ' + nm, 'shaft', *q)
    rest = P.disc.difference(P.used); P.rest = rest.area
    P.cdoor(FB, 1.2); P.cdoor(FA, 1.2); P.cdoor(SV, 1.1); P.cdoor(NW, 1.3); P.cdoor(SE, 1.3); P.cdoor(90, 1.6)
    g = P.cr; T = 17.4                                       # кольцо с дымовыми дверями — из Plan
    P.sec('Убежище Б', 'hall', 10, 50); P.pdoor(g, 20, 1.4); P.pdoor(g, 40, 1.4)
    P.sec('Ввод воды и электрика', 'service', 50, 57.5); P.pdoor(g, 54)
    P.sec('Бак гасителя север, вода 2,3 м', 'work', 57.5, 145, r1=T); P.sec('Обход бака север', 'service', 57.5, 145, r0=T)
    P.sec('Насосная баков', 'service', 145, 157.5); P.pdoor(g, 151, 1.2); P.pdoor(18.1, 145, .7)
    P.sec('Убежище А', 'hall', 157.5, 245); P.pdoor(g, 190, 1.4); P.pdoor(g, 218, 1.4)
    P.sec('Установка воздуха вершины', 'room', 245, 287.5); P.pdoor(g, 256, 1.8); P.pdoor(18.1, 287.5, .7)
    P.sec('Бак гасителя восток, вода 2,3 м', 'work', 287.5, 370, r1=T); P.sec('Обход бака восток', 'service', 287.5, 370, r0=T)
    P.src = [(7.55, 3.2), (-7.55, -3.2)]; P.people = 0
    a = {n: net(p) for n, k, p in P.rooms}; P.ref = a['Убежище А'] + a['Убежище Б']; P.tank = [2.3 * (a[n] - sum(math.pi * r * r for x, y, r, _ in P.cols if p.contains(Point(x, y)))) for n, k, p in P.rooms if n.startswith('Бак')]
    P.ahu = a['Установка воздуха вершины']; return P

def top_core(P):
    """Ядро вершины: круг r 7, центр (3; -1), стенка 0,25. Одинаково на 96-99."""
    c, d = P.c, P.door; C = (3, -1); P.disc = Polygon([(C[0] + 6.75 * math.cos(i * D), C[1] + 6.75 * math.sin(i * D)) for i in range(0, 360, 3)]); P.shell = Polygon([(C[0] + 7 * math.cos(i * D), C[1] + 7 * math.sin(i * D)) for i in range(0, 360, 3)])
    P.rdoors = []
    def ringdoor(a, w): u = (math.cos(a * D), math.sin(a * D)); P.gaps.append(LineString([(C[0] + 6.45 * u[0], C[1] + 6.45 * u[1]), (C[0] + 7.25 * u[0], C[1] + 7.25 * u[1])]).buffer(w / 2, cap_style=2)); P.rdoors.append((C[0] + 7 * u[0], C[1] + 7 * u[1]))
    c('Экспресс вершины и пожарный E4', 'lift', 1.6, cell(4), 4.4, cell(4) + DY); c('Экспресс вершины E5', 'lift', 1.6, cell(5), 4.4, cell(5) + DY); c('Пожарный лифт E6', 'lift', 1.6, cell(6), 4.4, cell(6) + DY)
    d(1.6, cell(4) + DY / 2, 1.1); d(1.6, cell(5) + DY / 2, 1.1); d(4.4, cell(6) + DY / 2, 1.1)
    c('Лестница Б', 'stair', 5.6, -3.55, 8.4, DY); c('Лестница А', 'stair', -1.6, -5.45, 4.6, -DY); P.wall([(7, -2.25), (7, 1.35)]); P.wall([(-.3, -4.05), (3.3, -4.05)])
    c('Подпор воздуха Б', 'shaft', 4.4, -DY, 5.6, DY); c('Пожарный холл Б, место ожидания', 'hall', 4.4, DY, 14, 2 * DY); d(7.55, DY)
    c('Каналы воздуха и подпор А', 'shaft', -14, -14, 5.6, -5.45); c('Сети ЮВ', 'shaft', 4.4, -14, 14, 0)
    lob = box(-14, -DY, 1.6, 0).union(box(-14, -5.45, -1.6, -DY)).intersection(P.disc).difference(P.used); P.add('Пожарный холл А, место ожидания', 'hall', lob); P.used = P.used.union(lob.buffer(1e-7, join_style=2)); d(-.95, -DY)
    c('Холл лифтов вершины', 'hall', -14, 0, 1.6, 14); d(-.6, 0, 1.4); c('Сети С', 'shaft', 1.6, 2 * DY, 14, 14); c('Сети В', 'shaft', 4.4, -DY, 14, 14)
    rest = P.disc.difference(P.used); P.rest = rest.area
    ringdoor(208, 1.2); ringdoor(50.8, 1.2); ringdoor(118, 1.8)
    P.ringA = P.shell.area - P.disc.area; P.core = 7; P.src = [(7.55, 2.2), (-.95, -3.2)]

def split_foyer(P, xw, inner, w=1.8, r0=30):
    """Фойе вокруг ядра вершины режем дымовой стеной по лучам ±115° на два отсека."""
    free = P.contour.intersection(box(xw, -40, 40, 40)).difference(P.shell).difference(inner)
    east = Polygon([(0, 0)] + [pt(60, a) for a in range(-115, 116, 5)]); e, wst = free.intersection(east), free.difference(east)
    for nm, g in (('Фойе, дымовой отсек Б', e), ('Фойе, дымовой отсек А', wst)):
        for i, p in enumerate(q for q in getattr(g, 'geoms', [g]) if q.area > .05): P.add(nm if not i else f'{nm} {i + 1}', 'corridor', p)

def summit():
    """Этаж 96, 384 м: амфитеатр заката. Стекло среза режет пол западнее x = -11,8."""
    P = Plan(96, 'Вершина, амфитеатр', 'Амфитеатр на 140 мест лицом к закату. Две лестницы в разных дымовых отсеках, у каждой пожарный лифт и место для коляски.', 1.0)
    P.rooms, P.gaps, P.extra, P.open, P.used = [], [], [], [], Polygon(); top_core(P); XW = -11.8; r = 14.2
    P.add('Под стеклом среза, жёлоб и уход', 'shaft', P.contour.intersection(box(-40, -40, XW, 40)))
    amph = box(XW, -9.2, -5.3, 9.2); P.add('Амфитеатр заката, 140 мест', 'garden', amph)
    names = [('Гардероб', 'service', -115, -97.5, 1.4), ('Санузел женский', 'wc', -97.5, -82.5, 1), ('Санузел мужской', 'wc', -82.5, -67.5, 1), ('Санузел доступный и для семьи', 'wc', -67.5, -52.5, 1), ('Буфет', 'room', -52.5, -37.5, 1.8), ('Выставка о солнце', 'room', -37.5, 37.5, 1.8), ('Мастерская для детей', 'room', 37.5, 67.5, 1.2), ('Класс', 'room', 67.5, 97.5, 1.2), ('Касса и охрана', 'service', 97.5, 115, 1.2)]
    for nm, k, a, b, w in names: P.sec(nm, k, a, b, r0=r); P.pdoor(r, (a + b) / 2 + (4 if abs((a + b) / 2) % 30 == 0 else 0), w)
    P.pdoor(r, -22, 1.8); P.pdoor(r, 22, 1.8)
    split_foyer(P, XW, unary_union([p for _, _, p in P.rooms if p.representative_point().distance(Point(3, -1)) > 7.2] ).buffer(1e-6, join_style=2))
    P.pdoor(8.4, 115, 1.8); P.pdoor(8.4, -115, 1.8)
    for s in (1, -1):                                         # амфитеатр: проход снизу у стекла и сверху за рядом 7 открыты в фойе
        P.gaps.append(LineString([(-11.7, 9.2 * s), (-9.9, 9.2 * s)]).buffer(.15, cap_style=2)); [P.wall([(-11.6 + .9 * i, 8 * s), (-11.6 + .9 * i, -8 * s)]) for i in range(1, 7) if s > 0]
    P.people = 200; return P

def restaurant():
    """Этаж 99, 396 м: только счёт путей, на страницу не идёт."""
    P = Plan(99, 'Ресторан', '', 1.0); P.rooms, P.gaps, P.extra, P.open, P.used = [], [], [], [], Polygon(); top_core(P)
    split_foyer(P, -4.95, Polygon()); P.pdoor(9, 115, 1.8); P.pdoor(9, -115, 1.8); P.pdoor(15, 115, 1.8); P.pdoor(15, -115, 1.8); P.rest = 0; return P


if __name__ == '__main__':
    _c = importlib.util.spec_from_file_location('core9', os.path.join(HERE, '9-core.py')); C9 = importlib.util.module_from_spec(_c); _c.loader.exec_module(C9)
    J = dict(plans=[], lifts=[{'zone': s['zone'], 'from': s['from'], 'to': s['to'], 'count': s['count'], 'note': s['note']} for s in C9.shafts()]); PL = []
    for P in (office(), hotel(), flats(), garden(), summit(), belt()):
        W = P.walls(); print(P.n, P.title, len(P.rooms), 'помещений,', len(W), 'стен'); check(P, W); columns(P); exits(P, W); PL.append((P, W))
        J['plans'].append(dict(floor=P.n, title=P.title, rooms=[dict(name=n, kind=k, poly=[[round(v, 3) for v in q] for q in p.exterior.coords[:-1]]) for n, k, p in P.rooms], walls=W, note=P.note))
    json.dump(J, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':')); print('лифтов', sum(l['count'] for l in J['lifts']), '| plans.json', os.path.getsize(OUT) // 1024, 'КБ')
    if len(sys.argv) > 1:
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        C = dict(work='#9fc3d8', room='#f0d79a', flat='#dda79c', hall='#f4ecd8', stair='#777', lift='#b9c2ca', shaft='#d8d8d8', wc='#a9d5cf', garden='#a9cc94', service='#cfc3dd', corridor='#fffaf0')
        for P, W in PL:
            fig, ax = plt.subplots(figsize=(17, 17)); ax.set_aspect('equal'); ax.axis('off')
            for n, k, p in P.rooms:
                ax.fill(*p.exterior.xy, color=C[k], lw=0); c = p.representative_point(); ax.text(c.x, c.y, n.replace(', ', '\n').replace(' (', '\n('), ha='center', va='center', fontsize=5 if c.distance(Point(0, 0)) < P.core else 8, wrap=True)
            for a, b in W: ax.plot([a[0], b[0]], [a[1], b[1]], 'k', lw=1.6)
            for x, y, r, _ in P.cols + P.posts: ax.add_patch(plt.Circle((x, y), r, color='#c0392b', alpha=.6))
            fig.savefig(os.path.join(sys.argv[1], f'plan{P.n}.png'), dpi=85, bbox_inches='tight'); plt.close(fig)
