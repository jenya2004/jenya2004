"""Три комнаты под каркас версии 2: строит page/interiors.json, проверяет его и рисует court/rooms-new.png.
Запуск: python3 reports/9-interior.py   Нужны shapely, matplotlib.
Комната — сектор кольца. s — расстояние от центра башни, t — угол от середины комнаты (+ вправо, если стекло сверху).
Местные координаты: x вдоль стекла, y от стекла внутрь (вниз на экране): вид сверху, повёрнут, не отражён."""
import json, math, os
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
H = os.path.dirname(os.path.abspath(__file__)); D = math.pi / 180
ST = json.load(open(f'{H}/../page/structure.json'))
def glass(a, z):                                              # внутренняя грань стекла: формула page/geometry.js минус 0,35 м
    e = abs((a + 45 + 135 * z / 432 + 180) % 360 - 180); R = 31 - 13 * (z / 432) ** 1.1
    return R * (1 - (.26 * math.cos(math.pi / 2 * e / 40) ** 2 if e < 40 else 0)) - .35
def bars(kind, z):
    for c in ST[kind]:
        for g in c['segs']:
            (x0, y0, z0), (x1, y1, z1) = g['a'], g['b']
            if z0 <= z < z1: k = (z - z0) / (z1 - z0); yield c['id'], x0 + k * (x1 - x0), y0 + k * (y1 - y0), g['r']

OAK, MUL, FELT, LIN, CER, STONE, DARK = '#C9A274', '#94633A', '#A79D8E', '#EDE6D8', '#FBFAF6', '#D8CDBB', '#4A545A'
SUN, EVE, POM, IND, LEAF, BRZ, WAT = '#E3B23C', '#CF8A4A', '#A6442E', '#35607A', '#7C9468', '#C58B3A', '#CFE0E4'

class Room:
    def __init__(s, id, title, note, z, a0, a1, r0, r1, wall=.1):
        s.J = dict(id=id, title=title, note=note, r0=r0, r1=r1, a0=a0, a1=a1, items=[], walls=[], doors=[], columns=[], labels=[], circles=[]); s.m, s.R, s.z = (a0 + a1) / 2, r1, z
        h = s.h = (a1 - a0) / 2; n = 48; s.w = wall
        s.gl = [s.p(glass(s.m - (-h + 2 * h * i / n), z), -h + 2 * h * i / n) for i in range(n + 1)]                 # слева направо
        inner = [s.p(r0, h - 2 * h * i / n) for i in range(n + 1)]
        s.sector = Polygon(s.gl + inner); g = Polygon(s.gl + [s.p(r0 + wall, h - 2 * h * i / n) for i in range(n + 1)])
        s.floor = g.difference(s.W(-h, 0, 40, -9, wall)).difference(s.W(h, 0, 40, -wall, 9)); s.cut = []; s.raw = []
        s.sweep = {}
        for kind in ('columns', 'posts'):
            for id_, x, y, r in bars(kind, z):
                f = lambda x, y: s.p(math.hypot(x, y), s.m - math.degrees(math.atan2(y, x)) % 360)
                q = f(x, y); X, Y, _ = next((X, Y, R) for i, X, Y, R in bars(kind, z + 2.75) if i == id_); top = f(X, Y)
                if Point(q).buffer(r).intersection(s.sector).area > .05:
                    s.J['columns'].append(dict(id=id_, x=q[0], y=q[1], r=r, top=[round(v, 3) for v in top]))
    def p(s, r, t): return (r * math.sin(t * D), s.R - r * math.cos(t * D))
    def q(s, t, a, d): u = t * D; return (a * math.sin(u) + d * math.cos(u), s.R - a * math.cos(u) + d * math.sin(u))   # вдоль луча t на a, вбок на d
    def W(s, t, a0, a1, d0, d1): return Polygon([s.q(t, a0, d0), s.q(t, a1, d0), s.q(t, a1, d1), s.q(t, a0, d1)])       # прямоугольник у луча t
    def A(s, r0, r1, t0, t1, n=24):
        T = [t0 + (t1 - t0) * i / n for i in range(n + 1)]; return Polygon([s.p(r0, t) for t in T] + [s.p(r1, t) for t in T[::-1]])
    def G(s, d0, d1, t0, t1, n=30):                            # полоса вдоль стекла на расстоянии d0…d1
        T = [t0 + (t1 - t0) * i / n for i in range(n + 1)]; g = lambda t: glass(s.m - t, s.z)
        return Polygon([s.p(g(t) - d0, t) for t in T] + [s.p(g(t) - d1, t) for t in T[::-1]])
    def ring(s, k, r0, r1, a0, a1, n=28):                      # кольцо вокруг колонны k, углы на экране
        c = next(c for c in s.J['columns'] if c['id'] == k); P = lambda r, a: (c['x'] + r * math.cos(a * D), c['y'] + r * math.sin(a * D)); T = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
        return Polygon([P(r0, a) for a in T] + [P(r1, a) for a in T[::-1]])
    def col(s, c, z0, z1):                                     # тело наклонной колонны между отметками, с зазором 2 см
        f = lambda z: (c['x'] + (c['top'][0] - c['x']) * z / 2.75, c['y'] + (c['top'][1] - c['y']) * z / 2.75); return LineString([f(z0), f(min(z1, 2.75))]).buffer(c['r'] + .02, 48)
    def add(s, name, g, z, h, color, clip=True, r=0):
        if clip: g = g.intersection(s.floor.buffer(-.01))
        for k in s.J['columns']:
            if not name.startswith('~'): g = g.difference(s.col(k, z, z + h))
        if r: g = g.buffer(-r, join_style=2).buffer(r, 6)
        if g.geom_type != 'Polygon': g = max(g.geoms, key=lambda q: q.area)
        for o in g.interiors: q = Polygon(o); c = q.centroid; e = g.exterior.interpolate(g.exterior.project(c)); g = g.difference(q.union(LineString([c, e]).buffer(.004)))      # отверстие под колонну: тонкий разрез к краю
        if g.geom_type != 'Polygon': g = max(g.geoms, key=lambda q: q.area)
        g = Polygon(g.exterior).simplify(.004); s.J['items'].append(dict(name=name.lstrip('~'), poly=[[round(v, 3) for v in q] for q in list(g.exterior.coords)[:-1]], z=round(z, 3), h=round(h, 3), color=color)); return g
    def wall(s, g, glass=False): s.raw.append((g, glass))
    def circle(s, t, a, d): x, y = s.q(t, a, d); s.J['circles'].append(dict(x=round(x, 3), y=round(y, 3), r=.75))
    def door(s, t, a, d, a2, d2, swing, wide=.3):              # точка петли и дальний край проёма в осях луча t; swing 0 — сдвижная, уходит назад от петли
        P, Q = s.q(t, a, d), s.q(t, a2, d2); w = math.dist(P, Q); s.cut.append(LineString([P, Q]).buffer(wide, cap_style=2))
        s.J['doors'].append(dict(x=round(P[0], 3), y=round(P[1], 3), a=round(math.degrees(math.atan2(Q[1] - P[1], Q[0] - P[0])), 2), w=round(w, 3), swing=swing))
    def label(s, x, y, text): s.J['labels'].append(dict(x=round(x, 2), y=round(y, 2), text=text))
    def lab(s, r, t, text): s.label(*s.p(r, t), text)
    def abr(s, P, z, c1, c2, n=5, m=.12):                      # абровая полоса на ткани: четырёхугольник P, зубчатый край как у основы, крашенной до ткачества
        B = lambda u, v: tuple((1 - v) * ((1 - u) * P[0][i] + u * P[1][i]) + v * ((1 - u) * P[3][i] + u * P[2][i]) for i in (0, 1))
        for k, (c, a) in enumerate(((c1, .36), (c2, .17))):
            N = n * 8; up, dn = [], []
            for i in range(N + 1):
                u = m + (1 - 2 * m) * i / N; f = abs(((i / 8) % 1) * 2 - 1); f = round(f * 4) / 4; e = .03 + a * (1 - f); up.append(B(u, .5 - e)); dn.append(B(u, .5 + e))
            s.add('~абровый узор', Polygon(up + dn[::-1]).buffer(0), z + .004 * k, .004, c)
    def done(s):
        cut = unary_union(s.cut)
        for g, gl in s.raw:
            g = g.difference(cut)
            for q in getattr(g, 'geoms', [g]):
                if q.area > .002: s.J['walls'].append(dict(poly=[[round(v, 3) for v in c] for c in list(q.exterior.coords)[:-1]], **({'glass': True} if gl else {})))
        s.J['floor'] = [[round(v, 3) for v in c] for c in list(s.sector.exterior.coords)[:-1]]; s.J['glass'] = [[round(v, 3) for v in c] for c in s.gl]
        for c in s.J['columns']: c['x'], c['y'] = round(c['x'], 3), round(c['y'], 3)
        g = unary_union([s.sector.buffer(.15)] + [Point(c['x'], c['y']).buffer(c['r']) for c in s.J['columns']]); s.J['box'] = [round(v, 2) for v in g.bounds]; return s.J
    def shell(s, tg=None):                                     # tg: левее этого угла стена в коридор стеклянная
        s.wall(s.W(-s.h, s.J['r0'] - .1, glass(s.m + s.h, s.z), -.1, .1)); s.wall(s.W(s.h, s.J['r0'] - .1, glass(s.m - s.h, s.z), -.1, .1)); q = -s.h if tg is None else tg; s.wall(s.A(s.J['r0'] - .1, s.J['r0'] + .1, q, s.h, 48))
        if tg is not None: s.wall(s.A(s.J['r0'] - .05, s.J['r0'] + .05, -s.h, q, 48), True)

def hotel():
    R = Room('hotel', 'Номер 3611, этаж 36, 41 м²', 'Колонна у стекла держит лежанку, как столб держит айван, открытую веранду узбекского дома. Гость сидит на подушках спиной к колонне и смотрит в небо. От двери до света идёт прямой проход 1,2 м.', 162, 30, 40, 13.6, 26.23)
    R.shell(); hall = 1.3
    R.wall(R.W(-5, 13.6, 16.95, hall, hall + .1)); R.wall(R.A(16.85, 16.95, -.2, 5).union(R.A(16.85, 16.95, -.58, 0)))
    bath = R.floor.intersection(R.A(13.6, 16.85, -5, 5)).difference(R.W(-5, 0, 40, -9, hall + .1))
    R.door(-5, 13.6, .27, 13.6, 1.17, -90); R.door(-5, 15.35, hall + .05, 16.25, hall + .05, 0, .1)
    a = R.add
    a('душ в уровень пола', R.A(13.7, 14.95, -5, 5).intersection(bath.buffer(-.01)), 0, .02, WAT); a('стекло душа', R.A(14.95, 14.98, -5, 5).intersection(bath).intersection(R.W(5, 14, 16, -.75, 0)), .02, 2, '#8FB6C0')
    a('унитаз', R.W(5, 15.08, 15.46, -.64, -.1), .05, .4, CER, r=.1); a('полка с раковиной', R.W(5, 16.38, 16.83, -1.0, -.1), .5, .35, STONE); a('раковина', R.W(5, 16.43, 16.77, -.85, -.35), .85, .02, CER, r=.1)
    a('полка вокруг колонны', R.ring('К2', .97, 1.17, 104, 250), 1.05, .05, MUL)
    a('шкаф', R.W(5, 19.12, 20.32, -.7, -.1), 0, 2.3, OAK); a('скамья для чемодана', R.W(-5, 18.9, 20.1, .1, .55), 0, .45, MUL)
    a('тумба', R.W(5, 20.38, 20.8, -.52, -.1), 0, .5, OAK); a('тумба', R.W(5, 22.7, 23.12, -.52, -.1), 0, .5, OAK)
    a('ковёр шерстяной', R.W(5, 20.5, 23, -2.75, -1.1), 0, .015, '#E6D3A6', r=.05)
    a('изголовье', R.W(5, 20.8, 22.7, -.19, -.1), 0, 1.15, MUL); a('кровать 1,8 × 2,0', R.W(5, 20.85, 22.65, -2.2, -.2), .02, .5, LIN, r=.06)
    for k in (20.97, 21.83): a('подушка', R.W(5, k, k + .7, -.72, -.27), .52, .12, CER, r=.08)
    P = R.W(5, 20.85, 22.65, -2.2, -1.5); a('покрывало', P, .52, .03, SUN, r=.05); c = list(P.exterior.coords); R.abr([c[0], c[1], c[2], c[3]], .55, LIN, IND, 5, .06)
    a('экран', R.W(-5, 21.15, 22.35, .1, .15), 1, .7, DARK); a('поручень', R.W(-5, 17.45, 18.8, .1, .15), .9, .05, BRZ)
    a('стол у окна', R.W(5, 23.2, 24.5, -.67, -.1), .7, .04, OAK); a('стул', R.W(5, 23.62, 24.08, -1.16, -.7), 0, .8, FELT, r=.08)
    a('помост айвана', R.A(24.62, 26.2, -5, 5), 0, .4, MUL)
    a('шкафчик в щели у колонны', R.W(-5, 25.1, 26.1, .1, .57), .4, 1, OAK)
    P = R.A(25.42, 26.1, -.85, 4.75); a('тёр: матрас на помосте', P, .4, .12, SUN, r=.06); e = [R.p(26.05, -.7), R.p(26.05, 4.6), R.p(25.47, 4.6), R.p(25.47, -.7)]
    R.abr(e, .52, LIN, POM, 6, .02)
    a('спинка вокруг колонны', R.ring('Ф-038', .52, .66, -75, 60), .53, .45, FELT); a('валик', R.W(4.0, 25.47, 26.04, 0, .2), .53, .2, POM, r=.08)
    a('низкий столик', R.W(1.6, 24.72, 25.28, -.42, .42), .4, .3, OAK, r=.05); a('чайник и пиалы', Point(R.p(25, 1.6)).buffer(.1), .7, .12, IND)
    a('матрасик для сидения', R.W(-2.2, 24.68, 25.02, -.85, .35), .4, .06, '#EFD489', r=.05)
    L = R.lab; L(24.25, -2.6, 'айван'); L(21.75, 2.0, 'кровать'); L(23.4, -2.6, '1,5'); L(19.72, 3.75, 'шкаф'); L(15.95, 2.4, 'душ'); L(15.3, -2.3, '1,2 м')
    R.J['labels'] = [l for l in R.J['labels'] if l['text'] != '1,5']
    R.chk = dict(main=[(14.35, -2.3), (24.0, -.5)], ways=[(15.85, 1.8), (23.14, 1.0), (20.0, 0)], circles=[('у окна', R.W(-5, 20, 24.6, .1, 3))]); return R

def flat():
    R = Room('family', 'Квартира для семьи с двумя детьми, этаж 60, 92 м²', 'Две настоящие спальни: детская и родительская, у каждой своё окно. Колонна в детской держит полку с книгами, в родительской от неё идёт рабочий стол. Ванная с кругом 1,5 м, все двери 0,9 м.', 250.8, 30, 60, 13.6, 23.5)
    R.shell(); k = 5.77; w = .06; a = R.add
    R.wall(R.W(-k, 13.6, 23.45, -w, w)); R.wall(R.A(16.55, 16.67, -15, -k)); R.wall(R.A(18.38, 18.5, -15, -k))                 # слева: ванная, кладовая, детская
    R.wall(R.W(k, 13.6, 15.5, -w, w)); R.wall(R.A(14.95, 15.07, k, 15)); R.wall(R.A(18.68, 18.8, k - .22, 15)); R.wall(R.W(k, 18.68, 23.45, -w, w))
    R.door(0, 13.6, -.62, 13.6, .28, -90); R.door(-k, 15.1, 0, 16.0, 0, 0, .1); R.door(-k, 16.95, 0, 17.85, 0, 0, .1); R.door(-k, 18.6, 0, 19.5, 0, -90, .1)
    R.door(k, 14.75, 0, 13.85, 0, 0, .1); R.door(k, 19.85, 0, 18.95, 0, 0, .1)
    # прихожая
    a('шкаф для пальто', R.W(-k, 13.75, 14.6, w, .62), 0, 2.4, OAK); a('скамья для обуви', R.W(-k, 14.63, 15.03, w, .5), 0, .45, MUL)
    # ванная
    a('душ в уровень пола 1,1 × 1,1', R.W(-15, 13.72, 14.85, .1, 1.2), 0, .02, WAT); a('сиденье в душе', R.W(-15, 14.05, 14.45, .1, .5), .45, .05, OAK)
    a('унитаз', R.W(-k, 13.72, 14.27, -.71, -.33), .05, .42, CER, r=.1); a('поручень', R.W(-k, 13.9, 14.6, -.14, -w), .8, .04, BRZ)
    a('раковина, под ней место для колен', R.W(-k, 15.96, 16.44, -1.5, -.88), .7, .15, CER, r=.08); a('полка на колонне', R.ring('К3', .77, .92, 0, 88), 1.2, .05, MUL)
    # туалет у входа
    a('унитаз', R.W(15, 14.12, 14.5, -.64, -.1), .05, .4, CER, r=.1); a('раковина', R.W(9.3, 14.62, 14.93, -.25, .25), .7, .15, CER, r=.07)
    # кладовая
    a('стиральная и сушильная', R.W(-15, 17.02, 17.64, .1, .72), 0, 1.75, CER, r=.04); a('полки кладовой', R.A(17.96, 18.37, -15, -k - .25), 0, 2.3, OAK)
    # детская
    a('ковёр для игры', Point(R.p(20.9, -9.9)).buffer(.8, 40), 0, .015, '#E9C9A0')
    for s0, nm, c in ((18.6, 'кровать старшего', EVE), (20.62, 'кровать младшего', LEAF)):
        a(nm + ' 0,9 × 2,0', R.W(-15, s0, s0 + 2, .11, 1.01), .02, .45, LIN, r=.05); a('подушка', R.W(-15, s0 + .08, s0 + .48, .26, .86), .47, .1, CER, r=.07)
        P = R.W(-15, s0 + .85, s0 + 1.95, .12, 1.0); a('одеяло', P, .47, .03, c, r=.05)
        R.abr([R.q(-15, s0 + 1.3, .14), R.q(-15, s0 + 1.3, .98), R.q(-15, s0 + 1.7, .98), R.q(-15, s0 + 1.7, .14)], .5, LIN, c, 4, .04)
    a('бортик от стекла', R.W(-15, 22.63, 22.68, .11, 1.01), 0, 1.1, MUL)
    a('шкаф детский', R.W(-k, 19.62, 20.82, -.61, -w), 0, 2.3, OAK); a('стол уроков у колонны', R.W(-k, 20.86, 22.42, -.66, -w), .68, .04, OAK); a('стул', R.W(-k, 21.5, 21.92, -1.12, -.7), 0, .75, EVE, r=.08)
    a('полка с книгами на колонне', R.ring('Ф-052', .47, .66, 100, 215), .3, 1.3, MUL)
    # родительская
    a('гардероб', R.W(15, 21.78, 23.28, -.7, -.1), 0, 2.4, OAK)
    a('ковёр шерстяной', R.W(15, 19.45, 21.7, -2.6, -.9), 0, .015, '#E8D2BC', r=.05)
    a('изголовье', R.W(15, 19.7, 21.42, -.19, -.1), 0, 1.15, MUL); a('кровать 1,6 × 2,0', R.W(15, 19.76, 21.36, -2.19, -.19), .02, .5, LIN, r=.06)
    for q in (19.86, 20.6): a('подушка', R.W(15, q, q + .65, -.7, -.27), .52, .12, CER, r=.08)
    P = R.W(15, 19.76, 21.36, -2.19, -1.45); a('покрывало', P, .52, .03, POM, r=.05); R.abr(list(P.exterior.coords)[:4], .55, LIN, EVE, 5, .06)
    for q in (19.32, 21.43): a('тумба', R.W(15, q, q + .33, -.46, -.1), 0, .5, OAK)
    a('рабочий стол от колонны', R.A(22.86, 23.4, 7.5, 13.1).union(R.ring('Ф-038', .47, .61, 20, 175)), .7, .04, OAK); a('стул', R.W(10.9, 22.38, 22.82, -.22, .22), 0, .8, FELT, r=.08); a('лампа', Point(R.p(23.12, 9.4)).buffer(.09), .74, .4, BRZ)
    # кухня и стол
    a('кухня 2,2 м', R.A(18.08, 18.67, k + .05, 12.65, 3), 0, .9, STONE); a('холодильник', R.A(18.06, 18.67, 12.7, 14.95, 1).buffer(-.01), 0, 2, '#DADDDC'); a('мойка', R.W(10.6, 18.18, 18.55, -.25, .25), .9, .02, WAT, r=.05); a('плита', R.W(8, 18.15, 18.6, -.28, .28), .9, .02, DARK, r=.03)
    a('скамья у колонны', R.A(15.08, 15.52, k + .35, 12.2), 0, .45, MUL); P = R.A(15.1, 15.5, k + .5, 12.0); a('матрас скамьи', P, .45, .07, EVE, r=.05); R.abr([R.p(15.48, 6.5), R.p(15.48, 11.8), R.p(15.12, 11.8), R.p(15.12, 6.5)], .52, LIN, POM, 5, .02)
    a('обеденный стол 1,6 × 0,8', R.W(8.7, 15.62, 16.4, -.8, .8), .71, .04, MUL, r=.08)
    for d in (-.75, -.2, .35): a('стул', R.W(8.7, 16.46, 16.86, d, d + .42), 0, .8, FELT, r=.08)
    a('полка на колонне', R.ring('К2', .77, .95, 110, 268), 1.3, .05, OAK); a('фрукты', Point(R.p(16.0, 8.7)).buffer(.14), .75, .1, BRZ)
    # гостиная
    a('ковёр', R.W(-k, 19.95, 22.6, 1.02, 3.0), 0, .015, '#E8D2BC', r=.05)
    a('тёр: семейная лежанка', R.W(-k, 20.05, 22.45, w, 1.02), 0, .3, MUL); P = R.W(-k, 20.1, 22.4, .3, 1.0); a('матрас', P, .3, .14, EVE, r=.06); R.abr(list(P.exterior.coords)[:2] + list(P.exterior.coords)[2:4], .44, LIN, IND, 6, .03)
    for q in (20.12, 20.9, 21.68): a('подушка-спинка', R.W(-k, q, q + .7, .08, .28), .3, .45, FELT, r=.07)
    a('низкий столик', R.W(-k, 20.8, 21.75, 1.45, 1.95), 0, .32, OAK, r=.06)
    a('книжная стенка', R.W(k, 20.55, 22.7, -.4, -w), 0, 2.2, OAK); a('тутовое деревце в кадке', Point(R.p(22.95, 4.35)).buffer(.26, 24), 0, 1.6, LEAF)
    a('ограждение у стекла, 1,2 м', R.G(.05, .09, -8.6 + 3.05, 5.5), 0, 1.2, DARK); a('ограждение у стекла, 1,2 м', R.G(.05, .09, -14.6, -8.75), 0, 1.2, DARK)
    L = R.lab; L(22.95, -11.9, 'детская'); L(19.15, 9.5, 'спальня'); L(22.55, .2, 'гостиная'); L(17.45, 9.6, 'кухня'); R.circle(-k, 15.1, -.84); L(15.1, -8.9, 'ванная'); L(17.3, -9.2, 'кладовая'); L(14.2, 9.4, 'туалет'); L(15.2, 1.2, 'прихожая'); L(18.6, 0, '')
    R.J['labels'] = [l for l in R.J['labels'] if l['text']]
    R.chk = dict(main=[(14.5, 0), (18.6, 0), (22.7, 1.4), (17.47, 10)], ways=[(15.2, -9), (17.4, -8.5), (19.6, -9), (22.7, -10.4), (14.2, 9), (19.4, 8.2), (19.25, 11), (21.85, 11), (22.6, 0)],
        circles=[('ванная', R.A(13.7, 16.55, -15, -k)), ('детская', R.A(18.5, 23.5, -15, -k)), ('прихожая', R.A(13.7, 18, -k, k)), ('гостиная', R.A(18.8, 23.5, -k, k))]); return R

def club():
    R = Room('neighbours', 'Общая комната соседей у борозды, этаж 60, 46 м²', 'Днём здесь детская, вечером клуб дома. Дети играют на мягком полу в середине, взрослые видят их с айвана и со скамьи у колонны. Стена в коридор стеклянная, есть туалет, а вдоль окна стоит решётка от лазания.', 250.8, 210, 240, 13.6, round(glass(210, 250.8), 2))
    R.shell(5.6); a = R.add; k = 5.6; w = .06
    R.wall(R.W(k, 13.6, 15.98, -w, w)); R.wall(R.A(15.92, 16.04, k - .2, 15))
    R.door(-7, 13.6, .6, 13.6, -.3, 90); R.door(-7, 13.6, -.6, 13.6, -.3, -90); R.door(k, 15.75, 0, 14.85, 0, 0, .1)
    # туалет
    a('унитаз', R.W(15, 14.1, 14.48, -.68, -.12), .05, .4, CER, r=.1); a('поручень', R.W(15, 14.65, 15.25, -.16, -.1), .8, .04, BRZ); a('раковина', R.W(k, 13.72, 14.12, .5, 1.0), .7, .14, CER, r=.08)
    # мягкий пол
    P = Point(R.p(16.75, 1.0)).buffer(1.35, 60); a('мягкий пол для игры', P, 0, .03, '#EBC48F'); q = R.p(16.75, 1.0)
    a('~абровый узор', Polygon([(q[0] + (1.05 if i % 2 else .82) * math.cos(i * math.pi / 14), q[1] + (1.05 if i % 2 else .82) * math.sin(i * math.pi / 14)) for i in range(28)]), .03, .004, LIN)
    a('~абровый узор', Polygon([(q[0] + (.72 if i % 2 else .5) * math.cos(i * math.pi / 9), q[1] + (.72 if i % 2 else .5) * math.sin(i * math.pi / 9)) for i in range(18)]), .034, .004, EVE)
    for x, y, r, c in ((-.42, -1.0, .19, IND), (.0, -1.08, .17, POM), (-.12, -.72, .16, LEAF)): a('мягкий кубик', Polygon([(q[0] + x + r * math.cos(b), q[1] + y + r * math.sin(b)) for b in (.3, 1.87, 3.44, 5.01)]), .04, .3, c)
    # айван вокруг наклонной колонны
    a('помост айвана', R.W(15, 18.15, 21.8, -3.35, -.1).intersection(R.G(.3, 5, 2, 15)), 0, .3, MUL, r=.12)
    a('ниша для одеял', R.W(15, 18.3, 20.6, -.55, -.1), .3, 1.2, OAK)
    a('полка вокруг колонны', R.ring('Ф-218', .47, .66, -35, 150), .85, .05, OAK)
    for s0, s1, c, c2 in ((18.25, 18.87, POM, EVE), (19.89, 20.51, EVE, IND)):
        P = R.W(15, s0, s1, -2.0, -.62); a('матрас', P, .3, .1, c, r=.06); e = [R.q(15, s0, -2.0), R.q(15, s0, -.62), R.q(15, s1, -.62), R.q(15, s1, -2.0)]; R.abr(e, .4, LIN, c2, 4, .04)
    a('низкий стол 1,0 × 0,8', R.W(15, 18.98, 19.78, -1.72, -.7), .3, .32, OAK, r=.06); a('чайник и пиалы', Point(R.q(15, 19.38, -1.2)).buffer(.13), .62, .12, IND)
    # чай
    a('чайная стойка', R.A(16.05, 16.55, k + .1, 11.9, 2), 0, .85, STONE); a('мойка', R.W(8.6, 16.14, 16.45, -.2, .2), .85, .02, WAT, r=.05)
    a('шкаф игрушек', R.W(15, 17.05, 17.75, -.6, -.1), 0, 1.5, OAK)
    # колонны слева
    a('скамья взрослых вокруг колонны', R.ring('К9', .77, 1.2, 18, 86), 0, .45, MUL); a('матрас скамьи', R.ring('К9', .8, 1.17, 20, 84), .45, .06, EVE)
    a('стол поделок вокруг колонны', R.ring('Ф-232', .47, 1.0, -44, 76), .55, .04, OAK)
    c = next(c for c in R.J['columns'] if c['id'] == 'Ф-232')
    for b in (-30, 5, 40, 75): a('табурет', Point(c['x'] + 1.2 * math.cos(b * D), c['y'] + 1.2 * math.sin(b * D)).buffer(.16, 20), 0, .34, [EVE, IND, LEAF, POM][round((b + 30) / 35)])
    a('скамья для обуви', R.A(13.72, 14.05, -2.3, 3.0), 0, .3, MUL)
    for t0, t1 in ((-14.6, -9.4), (-5.3, 5.5), (9.6, 14.7)): a('решётка от лазания, 1,3 м', R.G(.12, .17, t0, t1), 0, 1.3, DARK)
    L = R.lab; R.circle(k, 15.1, .84); L(16.75, 1.0, 'игра'); L(15.1, 8.8, 'туалет'); L(16.95, 8.4, 'чай'); L(18.52, 5.9, 'айван'); L(14.75, -11.6, 'скамья'); L(15.02, -2.1, 'поделки')
    R.chk = dict(main=[(14.75, -5), (16.6, 1.5), (17.3, 7.6)], ways=[(15.1, 8.8), (14.6, -11.5), (16.4, -10.7)], circles=[('туалет', R.A(13.7, 15.92, k, 15)), ('игра', R.A(13.7, 19, -4, 6))]); return R

# ---------- проверка готового файла ----------
def check(J, chk, R):
    PG = lambda i: Polygon(i['poly']); bad = []; I = J['items']; fl = R.floor
    def colz(c, z0, z1):                                       # колонна наклонена: берём тело между отметками предмета
        f = lambda z: (c['x'] + (c['top'][0] - c['x']) * z / 2.75, c['y'] + (c['top'][1] - c['y']) * z / 2.75); return LineString([f(z0), f(min(z1, 2.75))]).buffer(c['r'], 48)
    W = unary_union([PG(w) for w in J['walls']]); n = 0
    for i, A in enumerate(I):
        p = PG(A); assert p.is_valid, A['name']; z0, z1 = A['z'], A['z'] + A['h']
        if p.difference(fl.buffer(.005)).area > .003: bad.append(f"{A['name']}: за пределами комнаты")
        if p.intersection(W).area > .003: bad.append(f"{A['name']}: в стене {p.intersection(W).area:.3f}")
        for c in J['columns']:
            n += 1; v = p.intersection(colz(c, z0, z1)).area
            if v > .012: bad.append(f"{A['name']}: в колонне {c['id']} {v:.3f}")
        for B in I[i + 1:]:
            n += 1
            if min(z1, B['z'] + B['h']) <= .035: continue      # ковёр и мягкий пол лежат под мебелью
            if min(z1, B['z'] + B['h']) - max(z0, B['z']) > .001 and p.intersection(PG(B)).area > .004: bad.append(f"{A['name']} × {B['name']} {p.intersection(PG(B)).area:.3f}")
    low = [PG(i) for i in I if i['z'] < 2 and i['z'] + i['h'] > .05]; SW = []
    for d in J['doors']:
        if d['swing']:
            T = [d['a'] + d['swing'] * k / 16 for k in range(17)]; SW.append(Polygon([(d['x'], d['y'])] + [(d['x'] + d['w'] * math.cos(t * D), d['y'] + d['w'] * math.sin(t * D)) for t in T]))
    for k, q in enumerate(SW):
        for i in I:
            if i['z'] < 2.1 and i['z'] + i['h'] > .02 and PG(i).intersection(q).area > .002: bad.append(f"дверь {k} бьёт: {i['name']}")
        for c in J['columns']:
            if colz(c, 0, 2.1).intersects(q): bad.append(f'дверь {k} бьёт колонну')
        if W.buffer(-.02).intersection(q.buffer(-.1)).area > .002: bad.append(f'дверь {k} бьёт стену')
        if any(q.intersection(o).area > .002 for o in SW[k + 1:]): bad.append('дверь бьёт дверь')
    free = fl.difference(unary_union(low + [W.buffer(.001)] + [colz(c, 0, 2) for c in J['columns']]))
    def conn(pts, r, nm):
        e = free.buffer(-r + .006, 24); P = [Point(R.p(*q)) for q in pts]; g = [x for x in getattr(e, 'geoms', [e]) if x.distance(P[0]) < .12]
        if not g: bad.append(f'{nm}: старт занят'); return
        for q, z in zip(P[1:], pts[1:]):
            if min(x.distance(q) for x in g) > .12: bad.append(f'{nm}: нет прохода {2 * r:.1f} до s={z[0]}, t={z[1]}')
    conn(chk['main'], .6, 'главный проход'); conn([chk['main'][0]] + chk['ways'], .45, 'проход')
    for nm, z in chk['circles']:
        e = free.intersection(z); lo, hi = .1, 3
        for _ in range(24): m = (lo + hi) / 2; lo, hi = (m, hi) if not e.buffer(-m, 24).is_empty else (lo, m)
        print(f'   круг, {nm}: Ø{2 * lo:.2f} м'); bad += [f'{nm}: круг {2 * lo:.2f}'] if lo < .75 else []
    for o in J['circles']:
        if not free.buffer(.006).contains(Point(o['x'], o['y']).buffer(o['r'])): bad.append('круг 1,5 м занят')
    for i in I:
        if 'кровать' in i['name'] or 'лежанка' in i['name']: print(f"   {i['name']}: до стекла {PG(i).distance(LineString(J['glass'])):.2f} м")
    print('   шкафы, м³:', round(sum(PG(i).area * i['h'] for i in I if any(k in i['name'] for k in ('шкаф', 'гардероб', 'полки кладовой', 'книжная', 'ниша')) and i['z'] < .5), 1))
    for d in J['doors']: assert d['w'] >= .899 or J['id'] == 'neighbours', d
    print(f"{J['id']}: предметов {len(I)}, пар проверено {n}, пол в чистоте {fl.area:.1f} м², вход до мебели свободно {free.area:.1f} м², ошибок {len(bad)}"); [print('   !!', b) for b in bad]; return len(bad)

# ---------- чертёж ----------
def draw(JJ, out):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm; from matplotlib.patches import Polygon as MP, Circle, Arc
    from matplotlib.colors import to_rgb; import textwrap; plt.rcParams['font.family'] = 'Inter'
    INK = '#22303A'; mul = lambda c, k: tuple(min(1, v * k) for v in to_rgb(c)); XX = [0, 9.7, 21.9]; Wd, Ht = 31.6, 18.8; f = plt.figure(figsize=(Wd * .92, Ht * .92), dpi=100); x = f.add_axes([0, 0, 1, 1]); x.set_xlim(-3.2, Wd - 3.2); x.set_ylim(Ht - 2.4, -2.4); x.axis('off'); f.patch.set_facecolor('#F7F4EE')
    for J, ox in zip(JJ, XX):
        mv = lambda P: [(a + ox, b) for a, b in P]; cl = MP(mv(J['floor']), fc='#F1E3CB', ec='none', zorder=1); x.add_patch(cl); b = J['box']
        for k in range(110):                                    # доски пола
            X = ox - 8 + k * .16; ln, = x.plot([X, X], [-1, 14], color='#E4D1B2', lw=.7, zorder=1.1); ln.set_clip_path(cl)
        for i in sorted(J['items'], key=lambda i: i['z']):
            z = 2 + i['z']; P = mv(i['poly'])
            if i['h'] > .1 or i['z'] > .3 and i['h'] > .02 and i['name'] != 'абровый узор':
                o = min(.13, .03 + .06 * (i['h'])); sh = MP([(a + o, c + o) for a, c in P], fc='#3a2a18', ec='none', alpha=.17, zorder=z - .001); x.add_patch(sh); sh.set_clip_path(cl)
            flat_ = i['name'] == 'абровый узор' or i['h'] < .02; x.add_patch(MP(P, fc=i['color'], ec='none' if flat_ else mul(i['color'], .62), lw=.9, zorder=z, joinstyle='round'))
        for c in J['columns']:
            m = Circle((c['x'] + ox, c['y']), c['r'], fc='#5A646B', ec=INK, lw=1.6, zorder=20); x.add_patch(m)
            x.add_patch(Circle((c['x'] + ox, c['y']), c['r'] - .1, fc='#707A80', ec='none', zorder=20.1)); d = math.dist((c['x'], c['y']), c['top'])
            if d > .05: x.add_patch(Circle((c['top'][0] + ox, c['top'][1]), c['r'], fc='none', ec='#F7F4EE', lw=1, ls=(0, (3, 3)), zorder=20.2))
        for w in J['walls']: x.add_patch(MP(mv(w['poly']), fc='#7FB4C4' if w.get('glass') else INK, ec='none', zorder=15))
        g = mv(J['glass']); x.plot(*zip(*g), color='#5FA3B8', lw=7, zorder=16, solid_capstyle='butt'); x.plot(*zip(*g), color='#DDEFF3', lw=2.4, zorder=16.1, solid_capstyle='butt')
        for d in J['doors']:
            t0, t1 = d['a'], d['a'] + d['swing']; P = lambda r, t: (d['x'] + ox + r * math.cos(t * D), d['y'] + r * math.sin(t * D))
            if d['swing']:
                T = [t0 + (t1 - t0) * k / 20 for k in range(21)]; x.plot(*zip(*[P(d['w'], t) for t in T]), color=INK, lw=.9, zorder=17); x.plot(*zip(P(0, t1), P(d['w'], t1)), color=BRZ, lw=4, zorder=17, solid_capstyle='butt')
            else: x.plot(*zip(P(-.62 * d['w'], t0), P(.3 * d['w'], t0)), color=BRZ, lw=4, zorder=17, solid_capstyle='butt'); x.plot(*zip(P(.3 * d['w'], t0), P(d['w'], t0)), color=BRZ, lw=1.1, ls=(0, (3, 2)), zorder=17)
        for o in J['circles']: x.add_patch(Circle((o['x'] + ox, o['y']), o['r'], fc='none', ec='#35607A', lw=1.3, ls=(0, (5, 3)), zorder=18)); x.text(o['x'] + ox, o['y'] + .45, 'Ø1,5', fontsize=13, color='#35607A', ha='center', va='center', zorder=30)
        for l in J['labels']: x.text(l['x'] + ox, l['y'], l['text'], ha='center', va='center', fontsize=17, color=INK, weight='semibold', zorder=30, bbox=dict(boxstyle='round,pad=.22,rounding_size=.35', fc='#FFFDF8', ec='none', alpha=.86))
        L = b[0] + ox; wr = {'hotel': 40, 'family': 80, 'neighbours': 64}[J['id']]; x.text(L, -1.7, '\n'.join(textwrap.wrap(J['title'], 26 if wr == 40 else 60)), fontsize=25, weight='bold', color=INK, va='center'); x.text(L, {'hotel': 13.55, 'family': 11.15, 'neighbours': 10.0}[J['id']], '\n'.join(textwrap.wrap(J['note'], wr)), fontsize=17, color='#4A565E', va='top', linespacing=1.45)
        x.text((b[0] + b[2]) / 2 + ox, {'neighbours': 1.35}.get(J['id'], -.55), 'стекло', fontsize=15, color='#3F8399', ha='center') if J['id'] != 'neighbours' else x.text(ox - 3.0, 3.0, 'стекло, золотая борозда', fontsize=15, color='#3F8399', ha='center', rotation=0)
        x.text(ox + (-1.0 if J['id'] == 'hotel' else -.2 if J['id'] == 'family' else -1.66), {'hotel': 13.05, 'family': 10.3, 'neighbours': 8.85}[J['id']], '▲ вход', fontsize=15, color=BRZ, ha='center', weight='bold', va='center')
    X = XX[2] - 4.8; x.plot([X, X + 5], [13.6, 13.6], color=INK, lw=3, solid_capstyle='butt'); [x.plot([X + k, X + k], [13.5, 13.7], color=INK, lw=2) for k in (0, 1, 5)]; x.text(X + 5.2, 13.6, '5 м', fontsize=16, va='center', color=INK)
    x.add_patch(Circle((X + 7.3, 13.6), .28, fc='#707A80', ec=INK, lw=1.6)); x.text(X + 7.75, 13.6, 'колонна каркаса', fontsize=16, va='center', color=INK)
    f.savefig(out); plt.close(f)

if __name__ == '__main__':
    RR = [hotel(), flat(), club()]; [R.done() for R in RR]; F = f'{H}/../page/interiors.json'
    json.dump(dict(rooms=[R.J for R in RR]), open(F, 'w'), ensure_ascii=False, separators=(',', ':')); JJ = json.load(open(F))['rooms']
    err = sum(check(J, R.chk, R) for J, R in zip(JJ, RR)); draw(JJ, f'{H}/../court/rooms-new.png'); print('ИТОГО ошибок', err, '| файл', os.path.getsize(F) // 1024, 'КБ'); raise SystemExit(err > 0)
