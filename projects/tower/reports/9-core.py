"""Лифты, лестницы и ядро башни «Күн» по высоте. python3 9-core.py [write]
write — записать ../page/section.json и верх ../page/structure.json. Без него — только проверка. Нужны shapely, numpy, scipy, node.
Запас над кабиной и приямок — оценка по формулам лифтовых норм (EN 81-20 по памяти, укороченный буфер); подтвердит поставщик."""
import json, math, os, sys, importlib.util
from shapely.geometry import Point, Polygon, box
HERE = os.path.dirname(os.path.abspath(__file__)); PAGE = os.path.join(HERE, '../page/')
def load(n): s = importlib.util.spec_from_file_location(n.replace('-', '_'), os.path.join(HERE, n)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
L = load('3-lifts.py'); Z = {n: f['z'] for n, f in L.FL.items()}; Z[-1] = -6.0; HT = {n: f['h'] for n, f in L.FL.items()}
RIM = lambda x: 432 + 48 / 32.5 * (x - 18)                    # косой срез из geometry.js
def need(v):                                                  # запас над верхней остановкой и приямок, м
    s = .0674 * v * v; s = max(.42, s) if v <= 2.5 else max(.42, s / 2) if v <= 4 else max(.54, s / 3)
    return 3.8 + .035 * v * v + s, 1.6 + 2.3 * s              # кабина 3,0 + зазор 0,8 + подскок + ход буфера; ниша 1,6 + буфер
DY = 2.65; cell = lambda t: (lambda k, y: box(min(k * 1.6, k * 4.4), y, max(k * 1.6, k * 4.4), y + DY))(-1 if t[0] == 'W' else 1, -3 * DY + DY * (int(t[1]) - 2))
sect = lambda a, b, r0=10, r1=12.5: Polygon([(r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for r, q in ((r0, 1), (r1, -1)) for t in [a + (b - a) * i / 7 for i in range(8)][::q]])
W = ['W4', 'W5', 'W6', 'W7']
#  id, имя, зона, с, до, скорость, машинное (0 = привод в шахте), место в плане, x0, x1 на условном разрезе, вид, примечание
T = [('city', 'Город', 'Город', 1, 8, 2.5, 0, [sect(a, a + 17.5) for a in (-25, 0, 160, 177.5)], -12.4, -11.3, 'lift', 'Рядом с эскалаторами, восток и запад ядра'),
 ('office-low', 'Офисы 9–18', 'Офисы низ', 1, 18, 5, 1, [sect(a, a + 17.5) for a in (42.5, 60, 102.5, 120)], 10.1, 12.4, 'lift', 'Две палубы: посадка с пола 0 и антресоли +4,2'),
 ('office-high', 'Офисы 20–28', 'Офисы верх', 1, 28, 5, 1, [sect(a, a + 17.5) for a in (222.5, 240, 282.5, 300)], -11.2, -10.1, 'lift', 'Две палубы. Выше 28 нельзя: на 138 м начинается кольцо ядра 12 м'),
 ('hotel', 'Гостиница', 'Гостиница', 1, 41, 6, 1, W, -4.9, -2.5, 'lift', 'Первая остановка 29 (офисы), дальше 31–41; на 42 только грузовой'),
 ('homes-low', 'Жильё 44–68', 'Жильё низ местные', 44, 68, 2.5, 0, W, -4.9, -2.5, 'lift', 'Пересадка на 44; привод в шахте, 2,5 м/с вместо 3'),
 ('homes-high', 'Жильё 70–94', 'Жильё верх местные', 70, 94, 2.5, 0, W, -4.9, -2.5, 'lift', 'Пересадка в Саду жильцов на 70; та же шахта'),
 ('homes-express', 'Экспресс жильцов', 'Жильё экспресс', 1, 70, 8, 1, ['E2', 'E3', 'W2'], -2.3, -.8, 'lift', 'Остановки только 44 и 70'),
 ('top-e5', 'Экспресс вершины E5', 'Вершина экспресс', 1, 99, 7, 1, ['E5'], 2.9, 4.0, 'lift', 'Остановки 95–99, 7 м/с вместо 8'),
 ('fire-a2', 'Экспресс вершины и пожарный E4', 'Вершина и пожарный А2', 1, 99, 7, 1, ['E4'], 1.6, 2.7, 'fire', 'Днём экспресс, при пожаре — второй лифт пожарных; остановки 95–99'),
 ('fire-b', 'Пожарный Б, E6', 'Пожарный Б', -1, 99, 7, 1, ['E6'], 4.2, 5.3, 'fire', 'Все этажи; открывается в холл лестницы Б'),
 ('fire-a', 'Пожарный А, W3', 'Пожарный А', -1, 94, 5, 1, ['W3'], -6.2, -5.1, 'fire', 'Все этажи до 94; выше его сменяет E4 у той же лестницы'),
 ('freight-1', 'Грузовой Г1', 'Грузовой Г1', -1, 94, 4, 1, [box(-6.9, 3.55, -4.4, 6.05)], -7.5, -6.4, 'freight', 'Мебель, мусор, отделка; на 1-м двери нет'),
 ('freight-2', 'Грузовой Г2', 'Грузовой Г2', -1, 42, 2.5, 1, [box(4.4, -6.05, 6.9, -3.55)], 5.5, 6.6, 'freight', 'Кухня и бельё гостиницы; на 1-м двери нет'),
 ('service', 'Служебный E7', 'Служебный', -1, 94, 3, 1, ['E7'], .1, 1.3, 'freight', 'Уборка и персонал')]
SLAB, MR = .3, 2.4
def shafts():
    o = []
    for id, name, zone, a, b, v, mr, foot, x0, x1, kind, note in T:
        oh, pit = need(v); dd = .5 if id.startswith('office') else 0
        o.append(dict(id=id, name=name, zone=zone, **{'from': a}, to=b, z0=round(Z[a] - pit - dd, 2), z1=round(Z[b] + oh, 2), zm=round(Z[b] + oh + (SLAB + MR if mr else .4), 2), count=len(foot), x0=x0, x1=x1, kind=kind, v=v, note=note, foot=[cell(f) if isinstance(f, str) else f for f in foot]))
    return o
STAIRS = [dict(id='B', name='Лестница Б', **{'from': 1}, to=100, z0=0, z1=402.4, x0=7.0, x1=8.4, kind='stair', foot=[box(5.6, -3.55, 8.4, DY)]),
 dict(id='A', name='Лестница А', **{'from': 1}, to=95, z0=0, z1=383.7, x0=-9.1, x1=-7.7, kind='stair', foot=[box(-8.4, -DY, -5.6, 3.55)]),
 dict(id='A2', name='Лестница А, продолжение', **{'from': 95}, to=100, z0=379.2, z1=402.4, x0=-2.3, x1=-.8, kind='stair', foot=[box(-1.6, -5.45, 4.6, -DY)])]
BELTS = {8: 'техника города, машины и верх городских лифтов', 19: 'машины лифтов 9–18, убежище, гасители', 30: 'техника, убежище, гасители; кольцо ядра 14 м переходит в 12', 43: 'приямки жильцов, верх Г2 ниже пола, убежище, гасители', 56: 'техника, убежище, гасители', 69: 'стык шахт W4–W7, убежище, гасители', 82: 'техника, убежище, гасители', 95: 'переход лестницы А, убежище, воздух вершины, два бака, вместе 546 т воды'}

def structure():
    """Верх ядра и стекло над амфитеатром. Остальное в structure.json не меняется; повторный запуск ничего не портит."""
    f = PAGE + 'structure.json'; S = json.load(open(f)); near = lambda p, q: math.dist(p, q) < .02
    for c in S['columns']:
        if c['id'] in ('К6', 'К8'): c['segs'] = [g for g in c['segs'] if g['a'][2] < 383.9]
    P6, P8, K7 = [-11.49, 6.63, 386.03], [-11.49, -6.63, 386.03], [-13.31, 0.0, 384.0]; new = []
    for b in S['braces']:
        e = [any(near(q, p) for p in (P6, P8)) for q in (b['a'], b['b'])]
        if all(e) or any(e) and any(near(q, K7) for q in (b['a'], b['b'])): continue           # балка поперёк вида и две её стяжки
        if any(e):                                                                               # край стекла уходит к фасадной колонне
            i = 'ab'[e.index(True)]; b = {**b, i: [-11.43, 14.9, 384.0] if b[i][1] > 0 else [-11.4, -14.86, 384.0]}
        new.append(b)
    raft = [dict(a=[-13.4, y, 384.0], b=[-6.3, y, round(RIM(-6.3) - .7, 2)], r=.2) for y in (-9.2, -3.1, 3.1, 9.2)]
    S['braces'] = [b for b in new if b not in raft] + raft
    S['core'] = [c for c in S['core'] if c['z0'] < 399] + [dict(z0=399.5, z1=405.6, cx=3, cy=y, r=2.2, t=.25) for y in (-1.325, 1.325, 3.975)]
    json.dump(S, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))

def section():
    pub = lambda s: {k: v for k, v in s.items() if k != 'foot'}
    J = dict(shafts=[pub(s) for s in shafts()], stairs=[pub(s) for s in STAIRS], refuges=[dict(floor=n, z=Z[n]) for n in (19, 30, 43, 56, 69, 82, 95)], belts=[dict(floor=n, z=Z[n], h=HT[n], what=w) for n, w in BELTS.items()],
        notes=['Место шахт по x условное: на плане часть из них стоит друг за другом.', 'z1 — верх запаса над кабиной, zm — верх машинного помещения.', 'Этаж 29 теряет офисный лифт: туда идёт лифт гостиницы.', 'Этаж 42 теряет 30 номеров: там службы гостиницы и грузовой лифт.', 'На 95 этаже лестница А переходит на 6 м к востоку внутри ядра.', 'Вершина принимает до 400 человек сразу, а не 600.', 'Этаж 100 — машины и техника, без посетителей.'])
    json.dump(J, open(PAGE + 'section.json', 'w'), ensure_ascii=False, indent=1)

def flows():
    p = L.people(); r = {}
    p['rooms'] -= 30; p['hot'] = p['rooms'] * 1.5 * .85; f29 = L.ring(29, 1.8) / 12; p['off_hi'] -= f29
    def g(n, pop, sh, N, cap, v, ex, fl, h, dd=False): T, P = L.rtt(cap, v, ex, fl, h, dd); print(f'  {n}: людей {pop:.0f}, интервал {T / N:.0f} с, везёт {300 * P * N / T:.0f} при надо {pop * sh:.0f}; без одного {300 * P * (N - 1) / T:.0f}')
    g('офисы 9–18', p['off_lo'], .12, 4, 21, 5, 48, 5, 8.4, True); g('офисы 20–28', p['off_hi'], .12, 4, 21, 5, 96, 5, 8.4, True)
    g('гостиница и 29', p['hot'] * 1.3 + f29, .12, 4, 21, 6, 134, 12, 4.2); g('жильё 44–68', p['res_lo'], .07, 4, 13, 2.5, 3.6, 24, 3.7); g('жильё 70–94', p['res_hi'], .07, 4, 13, 2.5, 3.6, 24, 3.7); g('вершина, 400', 400, .07, 2, 21, 7, 384, 4, 4)

def check():
    S = json.load(open(PAGE + 'structure.json')); A = shafts() + STAIRS; bad = []; say = lambda ok, t: (print('  ок ' if ok else '  НЕТ', t), ok or bad.append(t))
    print('Высоты: приямок, запас, машинное'); ext = lambda s: (s['z0'] - SLAB, s.get('zm', s['z1']))
    for s in A[:-3]: print(f"  {s['name']}: {s['from']}…{s['to']}, {s['v']} м/с, низ {s['z0']}, запас до {s['z1']}, машина до {s['zm']}")
    hit = [(a['id'], b['id'], round(p.intersection(q).area, 2)) for i, a in enumerate(A) for b in A[:i] if min(ext(a)[1], ext(b)[1]) > max(ext(a)[0], ext(b)[0]) for p in a['foot'] for q in b['foot'] if p.intersection(q).area > .02]
    say(not hit, f'шахты и лестницы не пересекаются в плане и по высоте {hit or ""}')
    x = [(a['id'], b['id']) for i, a in enumerate(A) for b in A[:i] if min(ext(a)[1], ext(b)[1]) > max(ext(a)[0], ext(b)[0]) and min(a['x1'], b['x1']) > max(a['x0'], b['x0'])]; say(not x, f'на условном разрезе не накладываются {x or ""}')
    ring = []
    for c in S['core']:
        o = Point(c['cx'], c['cy']); g = o.buffer(c['r'], 128).difference(o.buffer(c['r'] - c['t'], 128))
        for s in A:
            h = min(s.get('zm', s['z1']), c['z1']) - max(s['z0'], c['z0'])
            if c['z0'] >= 399.5: continue                     # три цилиндра над 399,5 и есть оболочка трёх шахт
            if h > .01 and max(p.intersection(g).area for p in s['foot']) > .02: ring.append((s['id'], c['z0'], c['r'], round(max(p.intersection(g).area for p in s['foot']), 2)))
    say(not ring, f'шахты не задевают кольца ядра {ring or ""}')
    for s in A[:-3]:
        if s['to'] == 99: m = min(RIM(p.bounds[0] - .8) for p in s['foot']) - s['zm'] - SLAB; say(m > .5, f"{s['id']}: крыша машинного ниже среза на {m:.2f} м по вертикали")
    nxt = {'hotel': 'homes-low', 'homes-low': 'homes-high'}; I = {s['id']: s for s in A}
    for a, b in nxt.items(): d = I[b]['z0'] - I[a]['zm']; say(d >= SLAB, f'{a} → {b}: на плиту между шахтами {d:.2f} м')
    say(I['office-high']['zm'] <= 138, f"верх офисных 20–28 {I['office-high']['zm']} м ниже кольца 138"); say(I['freight-2']['zm'] <= 192 - SLAB, 'верх Г2 ниже пола 44'); say(max(I[i]['zm'] for i in ('homes-high', 'fire-a', 'freight-1', 'service')) <= 384 - SLAB, 'верх W3–W7, Г1 и E7 ниже пола вершины')
    for i in ('B', 'A2'): m = min(RIM(p.bounds[0]) for p in I[i]['foot']) - 402.4; say(m > 0, f'лестница {i} до 100-го под срезом, запас {m:.2f} м')
    ex = [n for n in range(1, 101) if sum(s['from'] <= n <= s['to'] for s in STAIRS) < 2]; say(not ex, f'у каждого этажа 1–100 две лестницы {ex or ""}'); ex = [n for n in range(9, 100) if sum(s['kind'] == 'fire' and s['from'] <= n <= s['to'] and (s['id'] != 'fire-a2' or n >= 95) for s in A) < 2]; say(not ex, f'у каждого этажа 9–99 два пожарных лифта {ex or ""}')
    import contextlib, io
    P9 = load('9-plans.py'); print('Планы'); R = {}
    for f in (P9.office, P9.garden, P9.hotel, P9.flats, P9.belt, P9.summit, P9.restaurant):
        P = f(); w = P.walls(); q = io.StringIO()
        with contextlib.redirect_stdout(q):
            P9.exits(P, w)
            if P.n < 99: P9.check(P, w); P9.columns(P)
        R[P.n] = P; near = [(i, round(Point(a, b).distance(g) - r, 2)) for a, b, r, i in P.cols + P.posts for g in P.gaps if Point(a, b).distance(g) < r + .05]
        say(not near and not getattr(P, 'fail', None), f"этаж {P.n}: двери свободны от колонн, из каждой комнаты есть путь к двум лестницам; до ближней ≤ {max(r[0] for r in P.res):.0f} м, до дальней ≤ {max(r[1] for r in P.res):.0f} м {near or ''}{getattr(P, 'fail', '')}")
    b = R[95]; print(f'  пояс 95: убежища {b.ref:.0f} м², это {b.ref / .3:.0f} человек по 0,3 м²; вода {b.tank[0]:.0f} + {b.tank[1]:.0f} м³; установка {b.ahu:.0f} м²')
    T9 = lambda L: 2 * L / math.sqrt(9.81 * 2.3 * math.tanh(math.pi / L * 2.3) / (math.pi / L * 2.3)); q = sum(b.tank) / 1000; print(f'  плеск воды: {T9(math.radians(87.5) * 14.45):.1f} и {T9(math.radians(82.5) * 14.45):.1f} с при периоде башни 9,15; качка (37 мg без всего, 12 с 1000 т, 8 с гасителями): {37 / (1 + (37 / 12 - 1) * q + 37 / 8 - 1):.1f} мg вместе, {37 / (1 + (37 / 12 - 1) * q):.0f} только с водой; сила бака при 1,26 g {sum(b.tank) * 9.81 * 1.26 / 1000:.1f} МН')
    d = [(-.95, -5.45), (-5.9, -5.45), (-5.9, -5.2), (-7.55, -2.65)]; print(f'  переход лестницы А на 95: {sum(math.dist(u, v) for u, v in zip(d, d[1:])):.0f} м от двери до двери')
    step = lambda h, n, t: n * math.hypot(.28, h / n) + 2 * t; down = 3 * step(4, 24, 2) + step(4.8, 28, 4); print(f'  спуск 99 → 95 по лестнице {down:.0f} м, по высоте 16,8 м'); print('Потоки'); flows(); return bad
if __name__ == '__main__':
    if 'write' in sys.argv: structure(); section()
    b = check(); print('ИТОГ:', 'всё сходится' if not b else f'не прошло {len(b)}'); sys.exit(bool(b))
