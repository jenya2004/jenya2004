"""Шесть новых зданий: python ideas.py <имя> <ширина> <выборок> [final]. Форма из page/forms.js (export.js), инструменты башни из ../../tower/render."""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../tower/render'))
from core import *; import city, life
GEO = os.environ.get('IDEAS_GEO', '/tmp/claude-0/s/084188723586/scratchpad/ideas/geo'); OUT = os.environ.get('IDEAS_OUT', '/tmp/claude-0/s/084188723586/scratchpad/ideas/exr'); os.makedirs(OUT, exist_ok=True)
shot, width, spp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); final = len(sys.argv) > 4; name = shot.split('_')[0]; t0 = time.time(); s = reset(); g = rng(7); C, S = np.cos, np.sin; FAR = 12000.

# ---------- материалы ----------
def m_brick(nm, col, course=.075, L=.26, joint=.009, mortar=(.40, .36, .30), var=.22):
    """Кирпич на любой, в том числе кривой стене: u вдоль стены берём из нормали"""
    t = T(nm); p = t.pos(); x, y, z = (t.n('SeparateXYZ', p, out=i) for i in range(3)); N = t.n('NewGeometry', out=3); nx, ny = t.n('SeparateXYZ', N), t.n('SeparateXYZ', N, out=1); flat = t.m('GREATER_THAN', t.m('ABSOLUTE', t.n('SeparateXYZ', N, out=2)), .7)
    a = t.m('ARCTAN2', ny, nx); u = t.m('SUBTRACT', t.m('MULTIPLY', y, nx), t.m('MULTIPLY', x, ny)); r = t.m('ADD', t.m('MULTIPLY', x, nx), t.m('MULTIPLY', y, ny)); u = t.m('ADD', u, t.m('MULTIPLY', a, r)); v = t.n('Mix', _Factor=flat, _A=z, _B=r, data_type='FLOAT')
    row = t.m('FLOOR', t.m('DIVIDE', v, course)); U = t.m('ADD', t.m('DIVIDE', u, L), t.m('MULTIPLY', row, .5)); fu, fv = t.m('FRACT', U), t.m('FRACT', t.m('DIVIDE', v, course)); wn = t.n('TexWhiteNoise', noise_dimensions='2D', _Vector=t.n('CombineXYZ', t.m('FLOOR', U), row, 0))
    ex = t.m('MULTIPLY', t.m('SUBTRACT', .5, t.m('ABSOLUTE', t.m('SUBTRACT', fu, .5))), L); ey = t.m('MULTIPLY', t.m('SUBTRACT', .5, t.m('ABSOLUTE', t.m('SUBTRACT', fv, .5))), course); d = t.m('MINIMUM', ex, ey); jt = t.ramp(d, joint * .35, joint * .75, 1, 0)
    f = t.m('ADD', 1 - var, t.m('MULTIPLY', wn, var * 2)); c = t.vm('MULTIPLY', tuple(col), t.n('CombineXYZ', f, t.m('MULTIPLY', f, f), t.m('MULTIPLY', f, f))); c = t.mix(t.ramp(t.noise(.5, 6), .45, .75, 0, .35), c, tuple(np.array(col) * .55)); c = t.mix(jt, c, mortar)
    return t.out(t.bsdf(c, .82, 0, t.bump(t.m('ADD', t.m('MULTIPLY', jt, -1.), t.m('MULTIPLY', t.noise(60, 4), .25)), .006), .3))
def m_tiles(nm, col, col2, size=.11, rough=.28, joint=.004, coat=0.):
    """Мелкая плитка с разнотоном: крыша ковра, глазурь"""
    t = T(nm); q = t.scale(t.pos(), 1 / size); fl = t.vm('FLOOR', t.vm('ADD', q, (.37, .21, .13))); wn = t.n('TexWhiteNoise', _Vector=fl); w2 = t.n('TexWhiteNoise', _Vector=t.vm('ADD', fl, (91.3, 17.1, 5.5))); c = t.mix(wn, tuple(col), tuple(col2)); f = t.m('ADD', .80, t.m('MULTIPLY', w2, .4)); c = t.vm('MULTIPLY', c, t.n('CombineXYZ', f, f, f)); c = t.mix(t.ramp(t.noise(.3, 5), .5, .8, 0, .25), c, (.22, .17, .13))
    return t.out(t.bsdf(c, t.ramp(t.noise(6., 4), .3, .7, rough * .7, rough * 1.4), 0, t.bump(t.noise(3.2, 3), .012), .5, _Coat_Weight=coat, _Coat_Roughness=.08))
def m_grass(nm='grass'):
    t = T(nm); c = t.mix(t.ramp(t.noise(.22, 6), .3, .7), (.035, .070, .014), (.095, .115, .028)); c = t.mix(t.ramp(t.noise(60, 3), .3, .75), c, (.03, .055, .012)); return t.out(t.bsdf(c, .9, 0, t.bump(t.noise(90, 3), .06), .1))
def m_water():
    t = T('water'); return t.out(t.n('MixShader', t.n('LayerWeight', .22), t.bsdf((.018, .040, .036), .05, 0, None, .5), t.n('BsdfGlossy', (.95, .97, 1.), .03, _Normal=t.bump(t.n('TexNoise', _Vector=t.vm('MULTIPLY', t.pos(), (1., 2.2, 1.)), _Scale=1.1, _Detail=6.), .035))))
MATS = {
 'brick': lambda: m_brick('brick', (.36, .150, .065) if name != 'nadkus' else (.155, .058, .036)), 'lime': lambda: m_plain('lime', (.72, .67, .58), .8, var=.10, bump=.003, dirt=.12), 'glass': lambda: m_glass('glass', .10, (.80, .86, .84), dust=.03), 'wood': lambda: m_plain('wood', (.40, .215, .10), .5, var=.35, scale=3., bump=.002),
 'floor': lambda: m_stone('floor', (.50, .44, .36), (.6, .6), .5), 'tileA': lambda: m_tiles('tileA', (.27, .015, .010), (.14, .007, .008), .16, .34), 'tileB': lambda: m_tiles('tileB', (.52, .125, .032), (.36, .075, .022), .16, .34), 'glaze': lambda: m_tiles('glaze', (.010, .130, .150), (.022, .235, .235), .12, .16, coat=.6), 'stage': lambda: m_wood('stage', (.42, .25, .13), .4),
 'dark': lambda: m_plain('dark', (.02, .025, .03), .08), 'terra': lambda: m_brick('terra', (.40, .135, .062), .30, 1.2, .012, (.16, .08, .05), .10), 'stone': lambda: m_plain('stone', (.70, .655, .57), .62, var=.08, bump=.001, dirt=.08), 'steelW': lambda: m_plain('steelW', (.78, .77, .74), .38, var=.05), 'steelT': lambda: m_plain('steelT', (.50, .155, .070), .42, var=.10),
 'deck': lambda: m_wood('deck', (.36, .21, .115), .55, 1, .14), 'grass': m_grass, 'track': lambda: m_plain('track', (.33, .055, .028), .85, var=.1, bump=.003), 'stall0': lambda: m_plain('stall0', (.62, .30, .03), .7), 'stall1': lambda: m_plain('stall1', (.42, .05, .04), .7), 'stall2': lambda: m_plain('stall2', (.13, .22, .05), .7), 'stall3': lambda: m_plain('stall3', (.62, .52, .30), .7)}
def load(sm={}):
    J = json.load(open(f'{GEO}/{name}.json')); B = np.fromfile(f'{GEO}/{name}.bin', np.float32); O = {}
    for k, (o, n) in J['m'].items():
        V = B[o:o + n].reshape(-1, 3); F = np.arange(len(V)).reshape(-1, 3); a = V[F]; ok = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) > 1e-7; F = F[ok]; uv = np.tile(np.array([[0, 0], [1, 0], [1, 1]], np.float32), (len(F), 1)); r = g.random(len(F))
        if k == 'glass': r = np.repeat(g.random(len(F) // 2 + 1), 2)[:len(F)]
        O[k] = mesh_obj(k, V, F, [MATS[k]()], None, dict(rnd=r), uv, smooth=sm.get(k, 30), weld=True)
    return J, O
def plane(r, mat, z=0., cx=0, cy=0, hole=None, n=96):
    a = np.linspace(0, 2 * np.pi, n + 1); R = [hole or 0., r]; P = [np.stack([cx + q * C(a), cy + q * S(a), 0 * a + z], 1) for q in R]; return MB().strip(P[0], P[1], 0).obj('ground', [mat])
def rect(x0, y0, x1, y1, mat, z=0., nm='rect'): return MB().quads([[[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]]], 0, uv=[[[x0, y0], [x1, y0], [x1, y1], [x0, y1]]]).obj(nm, [mat])
def trees(P, h=(9, 12), kind=('platan', 'linden'), near=None, seed=0):
    P = np.atleast_2d(P); near = np.zeros(2) if near is None else np.asarray(near)[:2]; hi = [life.tree(10. + i, 7.4, 500 + i + seed, .28, .085, 90000, kind[i % len(kind)], f'hi{i}{seed}') for i in range(2)]; lo = [life.tree(10. + i, 7.6, 520 + i + seed, .24, .16, 20000, kind[i % len(kind)], f'lo{i}{seed}') for i in range(3)]
    for i, p in enumerate(P): d = np.hypot(*(p[:2] - near)); k = g.uniform(*h) / 10.5; put((hi if d < 60 else lo)[int(g.integers(2))], (p[0], p[1], p[2] if len(p) > 2 else 0), g.uniform(0, 6.28), k, 'tree')
def people(P, rot=None, poses=('walk', 'stand', 'walk', 'phone', 'walk', 'cup', 'stand', 'walk'), n=12, seed=0, sc=1.):
    P = np.atleast_2d(np.asarray(P, float)); life.place_people(life.people_lib(list(poses), n, seed), P, g.uniform(0, 6.28, len(P)) if rot is None else np.broadcast_to(rot, (len(P),)), 5)
def lamps(P, col=(1., .72, .42), w=60., r=.12):
    for p in P: l = bpy.data.lights.new('l', 'POINT'); l.energy = w; l.color = col; l.shadow_soft_size = r; o = bpy.data.objects.new('l', l); o.location = p; s.collection.objects.link(o)
def res(a, b): return (width, round(width * b / a / 2) * 2) if a >= b else (round(width * a / b / 2) * 2, width)
def town(cam, to, fov, keep=260, dz=-.35, **k):
    if os.environ.get('NOCITY'): return
    old = set(bpy.data.objects); city.build(np.array(cam, float), np.array(to, float), fov, 5000 if final else 2500, keep, site=False, **{**dict(lit=.12, lamp=.6), **k})
    for o in set(bpy.data.objects) - old:                                                       # город чуть ниже нашей площади, чтобы земля не спорила
        if o.parent is None: o.location.z += dz
def ring(r0, r1, n, clear=lambda p: True):
    o = []
    while len(o) < n:
        a, r = g.uniform(0, 6.283), g.uniform(r0, r1); p = np.array([r * C(a), r * S(a)])
        if clear(p) and all(np.hypot(*(p - q)) > 6.5 for q in o): o.append(p)
    return np.array(o)
def off(cam, to, w):                                                                              # не ставить деревья между камерой и зданием
    c, d = np.array(cam[:2], float), np.array(to[:2], float) - np.array(cam[:2], float); L = np.linalg.norm(d); d /= L
    return lambda p: not (-15 < (p - c) @ d < L + 5 and abs((p - c) @ [-d[1], d[0]]) < w * (.35 + .65 * max(0, (p - c) @ d) / L))

# ---------- сцены ----------
def svitok():
    SK = sky('evening'); cam, to = (-25.5, -13., 11.5), (.3, .6, 1.4); camera(cam, to, 30, False, res(3, 2)); town(cam, to, 66, 170); J, _ = load(); plane(70, m_grass(), -.02); pv = m_stone('path', (.60, .53, .43), (.3, .15), .7, polar=(0, 0, 10)); a = np.linspace(90, 445, 160) * D; u = 1.25 + np.linspace(0, 1, 160)
    r = lambda u: 3.5 + 5 * u; A = lambda u: 90 * D + 2 * np.pi * u; U = np.linspace(.76, 2.25, 220); MB().strip(np.stack([(r(U) + .3) * C(A(U)), (r(U) + .3) * S(A(U)), 0 * U + .015], 1), np.stack([(r(U) + 2.1) * C(A(U)), (r(U) + 2.1) * S(A(U)), 0 * U + .015], 1), 0).obj('path', [pv]); plane(3.2, pv, .02)
    ok = off(cam, to, 15); trees(ring(20, 62, 46, ok), (8, 12), near=cam); put(life.tree(5.2, 3.6, 77, .3, .06, 60000, 'olive', 'court'), (0, 0, 0), 1., 1, 'tree'); sh = [life.shrub(i, .55, .7, .05, 5000) for i in range(3)]
    for q in np.linspace(.9, 2.2, 46): put(sh[int(g.integers(3))], ((r(q) + 2.7 + g.uniform(0, .8)) * C(A(q)), (r(q) + 2.7) * S(A(q)), 0), g.uniform(0, 6), g.uniform(.6, 1.2), 'shrub')
    lamps([((r(q) + 2.5) * C(A(q)), (r(q) + 2.5) * S(A(q)), 2.5) for q in np.arange(.06, .75, .083)], w=130.); people([(-13.9, -3.0, .0), (-13.2, -4.6, 0)], [1.2, 4.4], ('stand', 'phone'), 8); return SK
def kover():
    SK = sky('evening'); cam, to = (-122., -78., 19.), (-22., 2., 4.); camera(cam, to, 29, False, res(16, 9)); town(cam, to, 68, 330, lit=.2, lamp=.9, seed=11); J, _ = load(dict(tileA=60, tileB=60, wood=40)); pv = m_stone('plaza', (.55, .49, .40), (1.2, .6), .6, dirt=.2); rect(-125, -62, 105, 62, pv, -.01); plane(300, m_grass(), -.05)
    ok = off(cam, to, 52); trees([p for p in ring(75, 170, 130, ok) if abs(p[1]) > 46 or p[0] > 100 or p[0] < -118], (8, 12), near=cam); X = [J['p']['L'] * .72 ** i for i in range(12)]; x0 = -84.05; P = []
    for i in range(5): P += [(x0 + sum(X[:i]) + X[i] * g.uniform(.25, .75), g.uniform(-27, 27), 0) for _ in range(int(26 * .72 ** i))]
    P += [(g.uniform(-110, 70), -g.uniform(33, 58), 0) for _ in range(46)]; people(P); q = J['p']; lamps([(x0 + sum(X[:i]) + X[i] / 2, y, 18 * .72 ** i - 1.6) for i in range(5) for y in (-23, -12, 0, 12, 23)], w=900.); return SK
def kover_in():
    SK = sky('evening'); cam, to = (-72.6, -9.2, 1.62), (-58., 30., 6.4); camera(cam, to, 20, True, res(3, 2)); town(cam, to, 95, 230, lit=.2, lamp=.9); J, _ = load(dict(tileA=60, tileB=60, wood=40)); rect(-125, -62, 105, 62, m_stone('plaza', (.55, .49, .40), (.8, .4), .45, dirt=.2), -.01); plane(300, m_grass(), -.05)
    trees([(x, y) for x in np.arange(-100, 20, 9.) for y in (44, 54)], (8, 12), near=cam); x0 = -84.05; m = MB(); pal = np.array([(.55, .10, .02), (.45, .03, .02), (.60, .36, .03), (.14, .24, .04), (.35, .16, .05), (.50, .42, .22)])
    for q in np.linspace(.24, .76, 9):
        for j in (2, 4, 6, 8, 3, 5, 7, 9):                                               # горки фруктов и специй на прилавках
            c = np.array([x0 + 48 * q, -25.7 + 5.14 * j, 1.02])
            if j % 2 == 0: k = 900; a = np.stack([c[0] + g.uniform(-.75, .75, k), c[1] + g.uniform(-1.7, 1.7, k), np.zeros(k)], 1); a[:, 2] = 1.05 + .16 * np.abs(np.sin((a[:, 1] - c[1]) * 2.6)) + g.uniform(0, .05, k); m.box(a, .082, g.uniform(0, 3, k), 0, .03, col=pal[(np.floor((a[:, 1] - c[1] + 1.7) / 1.21).astype(int) + j) % 6])
    m.obj('fruit', [m_plain('fruit', (1, 1, 1), .45, attr=True)], smooth=180); P = []
    while len(P) < 34:
        p = np.array([x0 + g.uniform(9, 39), g.uniform(-24, 27)]); q = (p[0] - x0) / 48; dx = min(abs(p[0] - (x0 + 48 * u)) for u in np.linspace(.24, .76, 9))
        if dx > 1.25 and np.hypot(*(p - np.array(cam[:2]))) > 4.5: P.append((*p, 0))
    people(P); lamps([(x0 + 48 * u, y, 18 * math.sin(math.pi * u) ** 2 - 2.) for u in (.3, .5, .7) for y in (-20, -10, 0, 10, 20)], w=520.); return SK
def nadkus():
    SK = sky('morning'); cam, to = (72., 54., 9.), (3., 3., 11.); camera(cam, to, 27, False, res(3, 2)); town(cam, to, 66, 210); J, _ = load(dict(glaze=24)); rect(-90, -90, 120, 120, m_stone('plaza', (.55, .49, .41), (1.2, .6), .6, dirt=.2), -.01); plane(300, m_grass(), -.05)
    ok = off(cam, to, 46); trees([p for p in ring(52, 150, 110, ok) if max(abs(p[0]), abs(p[1])) > 44], (8, 12), near=cam); trees([(-8 + 0 * k, 41 + 0 * k) if k > 9 else (-26 + 9 * k, 40.) if k < 4 else (40., -26 + 9 * (k - 4)) for k in range(8)], (7, 9), near=cam, seed=4); R = lambda z: math.sqrt(27 ** 2 - (26 - z) ** 2); P, ro = [], []
    for k in range(1, 9):
        z = .45 * k
        for a in np.arange(146, 304, 1.55 * 20 / R(z)):
            if g.random() < .42 and ((a - 143.5) / 40.75) % 1 > .08 and ((a - 143.5) / 40.75) % 1 < .92: P.append((20 + (R(z) + .22) * C(a * D), 20 + (R(z) + .22) * S(a * D), z + .05)); ro.append(a * D + np.pi)
    lib = life.people_lib(['sit'] * 14, 14, 30); [put(lib[int(g.integers(14))], p, r, 1., 'man') for p, r in zip(P, ro)]; people([(17, 19, 0.03), (21, 22, 0.03), (23, 18, 0.03)], [3.9] * 3, ('stand', 'cup', 'stand'), 6, 3); people([(g.uniform(33, 62), g.uniform(-28, 60), 0) for _ in range(26)]); return SK
def poklon():
    SK = sky('morning8'); cam, to = (74., -62., 1.7), (2., -6., 15.); camera(cam, to, 27, True, res(3, 2)); town(cam, to, 72, 180); load(); rect(-60, -80, 60, 60, m_stone('plaza', (.60, .55, .47), (1.2, .6), .5, dirt=.18), -.01); plane(240, m_grass(), -.05)
    ok = off(cam, to, 30); trees([p for p in ring(34, 130, 90, ok) if max(abs(p[0]) - 12, abs(p[1])) > 28], (9, 13), near=cam); people([(g.uniform(-26, 40), g.uniform(-40, -16), 0) for _ in range(30)]); sit = life.people_lib(['sit'] * 6, 6, 30); [put(sit[i], (-20 + 8.1 * i, -11.75, .47), -np.pi / 2, 1., 'man') for i in range(6)]; return SK
def most():
    SK = sky('evening'); cam, to = (-17., -47., 8.5), (2., 0., .6); camera(cam, to, 29, False, res(16, 9)); town(cam, to, 72, 330, dz=-4.4, lit=.25, lamp=.9, seed=23); load(); rect(-24, -2500, 24, 2500, m_water(), -4., 'water'); q = m_stone('quay', (.50, .45, .38), (1.4, .7), .7, dirt=.35); w = m_stone('quayw', (.46, .41, .34), (1.4, .7), .8, dirt=.4, vertical=True, polar=(0, -900, 900))
    for e in (-1, 1): rect(*sorted((e * 24, e * 36))[:1], -400, sorted((e * 24, e * 36))[1], 400, q, 0.); MB().quads([[[e * 24, -400, -4.5], [e * 24, 400, -4.5], [e * 24, 400, .02], [e * 24, -400, .02]]], 0).obj('w', [w]); rect(*sorted((e * 36, e * 400))[:1], -400, sorted((e * 36, e * 400))[1], 400, GR if e > 0 else GR, -.02)
    y = np.arange(-190, 190, 9.); trees([(e * (39 + 7 * k), v + g.uniform(-1.5, 1.5)) for e in (-1, 1) for k in (0, 1) for v in y if np.hypot(e * 39 - cam[0], v - cam[1]) > 18 and abs(v) > 14], (8, 12), near=cam)
    P = [(g.uniform(-20, 20), (int(g.integers(8)) - 3.5) * 2.9 + g.uniform(-.6, .6), 0) for _ in range(30)]; P = [(x * .72 if abs(x) > 5 else x, y_, 0) for x, y_, _ in P]; tz = lambda x: .6 * (1 - (min(x, 4) / 24) ** 2) + (5.2 * ((x - 4) / 16) ** 2 if x > 4 else 0); Q = []
    for x, y_, _ in P:
        m = round(y_ / 2.9 + 3.5); sx = x if m % 2 == 0 else -x
        if sx < 5: Q.append((x, y_, tz(sx)))
    people(Q, None); people([(e * g.uniform(26, 34), g.uniform(-60, 60), 0) for e in (-1, 1) for _ in range(14)], seed=20); return SK
def poyas():
    SK = sky('morning'); a0 = 210 * D; cam, to = (-88., -47., 24.), (-6., 2., 3.); camera(cam, to, 27, False, res(16, 9)); town(cam, to, 68, 230); load(); plane(300, m_grass(), -.05); plane(37.2, m_stone('yard', (.62, .55, .45), (1.2, .6), .7, polar=(0, 0, 37), dirt=.15), .0, hole=22.); pv = m_stone('ap', (.60, .54, .45), (1.2, .6), .7, dirt=.2); plane(58, pv, -.02, hole=50.3)
    ok = off(cam, to, 58); trees(ring(66, 180, 120, ok), (8, 12), near=cam); trees(ring(3, 20, 13), (7, 10), near=(0, 0), seed=9); P, ro = [], []; z = lambda t: .45 + .042 * 44 * t * D
    for _ in range(60): t = g.uniform(2, 390); r = g.uniform(42, 46.5); P.append((r * C(a0 + t * D), r * S(a0 + t * D), z(t) + .04)); ro.append(a0 + t * D + np.pi / 2 * g.choice([1, -1]))
    people(P, ro, ('walk', 'walk', 'stand', 'walk')); people([(r * C(a), r * S(a), 0) for r, a in zip(g.uniform(22, 36, 34), g.uniform(0, 6.28, 34))], seed=20); return SK
GR = m_grass('g2') if name == 'most' else None
SK = globals()[shot](); print(f'{shot}: сборка {time.time() - t0:.0f} с', flush=True)
for o in bpy.data.objects:
    if 'lamp' in o.name: o.visible_diffuse = o.visible_shadow = False
vl = s.view_layers[0]; vl.use_pass_mist = True; vl.cycles.denoising_store_passes = True; s.world.mist_settings.start = 0; s.world.mist_settings.depth = FAR; s.world.mist_settings.falloff = 'LINEAR'; c = s.cycles; c.samples = spp; c.adaptive_threshold = .02 if final else .06; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; s.render.film_transparent = True
im = s.render.image_settings
if hasattr(im, 'media_type'): im.media_type = 'MULTI_LAYER_IMAGE'
im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '32'; f = f'{OUT}/{shot}.exr'; s.render.filepath = f; cm = s.camera; bpy.context.view_layer.update(); t1 = time.time(); bpy.ops.render.render(write_still=True)
json.dump(dict(far=FAR, sky=SK_ if (SK_ := {k: v for k, v in SK.items() if k != 'obj'}) else {}, cam=dict(at=list(cm.location), mat=[list(r) for r in cm.matrix_world], lens=cm.data.lens, sx=cm.data.shift_x, sy=cm.data.shift_y, fit='auto'), spp=spp), open(f[:-4] + '.json', 'w')); print(f'КАДР {shot}: рендер {time.time() - t1:.0f} с', flush=True)
