"""Места: площадь, Утренний зал, Полуденный сад, амфитеатр. Положения берутся из extras.js (tower.json) и отчёта 4."""
from core import *; import tower as tw, life
from tower import W
def arcbox(m, r1, r2, a0, a1, z0, z1, mat=0, b=.012, n=None, **k):
    """Дуга-коробка со скруглённой кромкой"""
    n = n or max(4, int(abs(a1 - a0) / 1.2)); a = np.linspace(a0, a1, n + 1); q = [(r1, z0), (r1, z1 - b), (r1 + b, z1), (r2 - b, z1), (r2, z1 - b), (r2, z0)]
    for (ra, za), (rb, zb) in zip(q[:-1], q[1:]): m.strip(W(a, rb, zb), W(a, ra, za), mat, **k)
    m.strip(W(a, r1, z0), W(a, r2, z0), mat, **k)
    for e in (a0, a1): m.quads(np.stack([W(e, r1, z0), W(e, r2, z0), W(e, r2, z1 - b), W(e, r1, z1 - b)])[None], mat, **k)
def rail(m, r, a0, a1, z, gl=1, br=0, h=1.1, dead=1.5):
    """Перила: стеклянные листы со стыком, поручень, зажимы"""
    k = max(1, round((a1 - a0) * D * r / dead)); e = np.linspace(a0, a1, k + 1); gp = .012 / r / D
    for x0, x1 in zip(e[:-1], e[1:]): a = np.linspace(x0 + gp, x1 - gp, 4); m.strip(W(a, r, z - .15), W(a, r, z + h - .06), gl, rnd=(x0 * 7) % 1)
    a = np.linspace(a0, a1, k * 4 + 1); p = W(a, r, z + h); m.tube(p[:-1], p[1:], .024, 10, br, cap=False)
def ang(p): return math.degrees(math.atan2(p[1], p[0]))
def extras_points(kind='lathe', idx=0, zr=(-1, 1)):
    L = [i for i in tw.J['extras']['inst'] if i['g'] == kind][idx]['l']; return np.array([[l[0], -l[2], l[1]] for l in L if zr[0] <= l[1] <= zr[1]])
def planter(m, soil, p, r, h=.45, stone=0): a = np.linspace(0, 360, 41); o = np.array([p[0], p[1], 0]); z = p[2]; m.strip(W(a, r, z) + o, W(a, r, z + h - .02) + o, stone); m.strip(W(a, r, z + h - .02) + o, W(a, r - .02, z + h) + o, stone); m.strip(W(a, r - .02, z + h) + o, W(a, r - .16, z + h) + o, stone); m.strip(W(a, r - .16, z + h) + o, W(a, r - .16, z + h - .10) + o, stone); m.strip(W(a, r - .16, z + h - .10) + o, W(a, .01, z + h - .05) + o, soil)
def soil(): t = T('soil'); return t.out(t.bsdf(t.mix(t.ramp(t.noise(18, 6), .35, .65), (.028, .019, .012), (.075, .052, .033)), .95, 0, t.bump(t.noise(30, 5), .04)))

def site(M, people=True, seed=3):
    """Площадь: гранитные плиты, бронзовые часовые линии, деревья в кадках, скамьи, фонари, опавшие листья"""
    g = rng(seed); gran = m_stone('granite', (.44, .425, .395), (1.2, .6), .52, .006, var=.13, vein=.10, dirt=.22); m = MB(); m.quads(np.array([[[-50, -60, .12], [70, -60, .12], [70, 60, .12], [-50, 60, .12]]]), 0); [m.quads(np.array([[[*a, 0], [*b, 0], [*b, .12], [*a, .12]]]), 0) for a, b in (((-50, -60), (70, -60)), ((70, -60), (70, 60)), ((70, 60), (-50, 60)), ((-50, 60), (-50, -60)))]
    h = np.array(tw.J['extras']['bars'][0]['l'])
    for l in h: a, b = l[:2], l[3:5]; d = (b - a) / np.linalg.norm(b - a); q = np.array([-d[1], d[0]]) * l[6]; m.quads(np.array([[[*(a - q), .1235], [*(b - q), .1235], [*(b + q), .1235], [*(a + q), .1235]]]), 1)
    so = MB(); T_ = np.array([[l[0], -l[2]] for l in [i for i in tw.J['extras']['inst'] if i['g'] == 'cyl'][0]['l'] if l[1] < 5 and math.hypot(l[0], l[2]) > 45]); lib = [life.tree(8.8, 5.6, 40 + i, .28, .075, 90000, 'platan', f'pl{i}') for i in range(3)]; sh = [life.shrub(i, .55, .45, .05, 4000) for i in range(2)]
    for i, p in enumerate(T_):
        planter(m, 2, [*p, .12], 1.35, .46); put(lib[i % 3], (*p, .50), g.uniform(0, 6), g.uniform(.9, 1.08), 'tree')
        for a in g.uniform(0, 6.28, 7): put(sh[int(a * 9) % 2], (p[0] + .75 * math.cos(a), p[1] + .75 * math.sin(a), .50), a, g.uniform(.7, 1.1), 'shr')
        if i % 2 == 0: arcs = MB(); r = 1.95; e = np.linspace(20, 160, 24) + g.uniform(0, 360); o = np.array([*p, 0]); [arcs.strip(W(e, r + a, z) + o, W(e, r + b, z2) + o, 0) for a, b, z, z2 in ((-.24, .24, .57, .57), (.24, .24, .50, .57), (-.24, -.24, .57, .50))]; arcs.tube(W(e[2::6], r, .12) + o, W(e[2::6], r, .5) + o, .03, 8, 1); arcs.obj('ringbench', [M['wood'], M['graph']])
    m.obj('site', [gran, M['bronze'], soil()])
    q = MB(); lm = MB()                                                                                                     # фонари, столбики, урны
    for x, y in [(66, -y) for y in range(-54, 58, 12)] + [(x, -57) for x in range(-40, 66, 13)]: p = np.array([x, y, .12]); q.tube(p, p + [0, 0, 6.4], .065, 14, 0, r2=.045); q.tube(p, p + [0, 0, .5], .10, 14, 0); q.box(p + [0, 0, 6.42], (.9, .16, .06), 0 if y == -57 else math.pi / 2, 0, .01); lm.box(p + [0, 0, 6.385], (.7, .10, .012), 0 if y == -57 else math.pi / 2, 0, emi=(.25, .2, .14))
    q.obj('posts', [M['graph']], smooth=40); lm.obj('postlamps', [M['lamp']])
    n = 5000; P = T_[g.integers(0, len(T_), n)] + g.normal(0, 4.5, (n, 2)); k = (P[:, 0] < 69) & (P[:, 1] > -59) & (np.hypot(*P.T) > 38); P = P[k]; n = len(P); a = g.random(n) * 6.28; s = g.uniform(.03, .055, n); d = np.stack([np.cos(a), np.sin(a), g.normal(0, .15, n)], 1) * s[:, None]; e = np.stack([-np.sin(a), np.cos(a), g.normal(0, .25, n)], 1) * s[:, None] * .7; c = np.concatenate([P, np.full((n, 1), .135)], 1); L = MB(); L.quads(np.stack([c - d, c - e + [0, 0, .012], c + d, c + e], 1), 0, rnd=g.random(n)); L.obj('litter', [m_leaf('dryleaf', (.22, .13, .03), (.34, .22, .05), .7, .15)])

def park(M, cam=None, seed=11):
    """Парк участка 310 × 310 м (стороны в 155 м от оси): мощёная аллея на оси входа, арык вдоль неё, чинары, скамьи, фонари, газон. Место зрителя cam (x, y) держим свободным.
    Местные оси аллеи: x от башни, y вправо для идущего к башне"""
    g = rng(seed); c0, s0 = math.cos(-45 * D), math.sin(-45 * D); w = lambda x, y, z=0.: np.stack(np.broadcast_arrays(c0 * np.asarray(x, float) - s0 * np.asarray(y, float), s0 * np.asarray(x, float) + c0 * np.asarray(y, float), z), -1); cl = np.array([1e4, 0.]) if cam is None else np.array([c0 * cam[0] + s0 * cam[1], -s0 * cam[0] + c0 * cam[1]]); X0, X1 = 70., 216.
    t = T('lawn'); c = t.mix(t.ramp(t.noise(.16, 5), .35, .65), (.050, .080, .020), (.105, .120, .038)); c = t.mix(t.ramp(t.noise(9, 4), .35, .7, 0, .5), c, (.040, .055, .018)); lawn = t.out(t.bsdf(c, .9, 0, t.bump(t.noise(26, 4), .05)))
    L = MB(); L.quads(np.array([[[-155, -155, .06], [155, -155, .06], [155, 155, .06], [-155, 155, .06]]]), 0); L.obj('lawn', [lawn])
    pav = m_stone('alley', (.40, .375, .335), (.9, .45), .60, .006, var=.17, vein=.10, dirt=.30); kerb = m_plain('kerbstone', (.42, .40, .36), .8, var=.18, dirt=.25, bump=.002); t = T('arykwater'); wat = t.out(t.bsdf((.018, .026, .020), .03, 0, t.bump(t.noise(5, 4), .018), .5)); bed = m_plain('arykbed', (.10, .09, .07), .9, var=.3)
    m = MB(); pl = lambda x0, x1, y0, y1, z: np.array([[[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]]]); m.quads(pl(X0, X1, -4.5, 4.5, .125), 0); m.box([(X0 + X1) / 2, 4.62, .10], (X1 - X0, .22, .13), 0, 1, .012)
    for y in (-4.68, -6.72): x = np.arange(X0, X1, 1.2); m.box(np.stack([x + .6, 0 * x + y, 0 * x + .09], 1), (1.192, .30, .14), 0, 1, .015)                                                     # борта арыка камнями по 1,2 м
    m.quads(pl(X0, X1, -6.57, -4.83, .112), 2)
    for x in (84., 129., 171.): m.box([x, -5.70, .20], (2.4, 2.5, .07), 0, 1, .012)                                                          # мостки к газону
    wd = m_wood('benchwood', (.24, .135, .066), .5, 0, .30); B = MB(); lm = MB(); q = MB(); xb = [x for s in (1, -1) for x in ()]
    for i, x in enumerate(np.arange(78., 206, 9.)):                                                                                              # скамьи под чинарами через одну, фонари между ними
        s = 1 if i % 2 else -1; y = 5.75 if s > 0 else -3.75; k = 1 if s > 0 else 1
        if abs(x - cl[0]) < 3.: continue
        if i % 4 < 3:
            back = .34 if s > 0 else -.34; [B.box([x, y + d, .575], (2.2, .085, .04), 0, 0, .006) for d in np.linspace(-.22, .22, 5)]; [B.box([x + e, y, .34], (.09, .46, .43), 0, 1, .008) for e in (-.85, .85)]; [B.box([x, y - back * -1.0 * (1 if s > 0 else 1), z], (2.2, .035, .085), 0, 0, .006) for z in (.76, .89)]; [B.box([x + e, y + back, .72], (.05, .03, .42), 0, 2, .004) for e in (-.85, .85)]
        p = np.array([x + 4.5, 5.2, .12]); q.tube(p, p + [0, 0, 4.4], .05, 14, 0, r2=.036); q.tube(p, p + [0, 0, .35], .085, 14, 0); q.tube(p + [0, 0, 4.4], p + [0, 0, 4.48], .20, 24, 0, r2=.16); lm.tube(p + [0, 0, 4.385], p + [0, 0, 4.398], .15, 20, 0, emi=(.3, .24, .16))
    q.box([cl[0] - 14.3, 5.62, .635], (.24, .16, .035), .5, 1, .004) if cam is not None else None                                    # забытая книга
    R = lambda o: (setattr(o, 'rotation_euler', (0, 0, -45 * D)), o)[1]; [R(o) for o in (m.obj('alley', [pav, kerb, wat, bed]), B.obj('benches', [wd, kerb, M['graph']]), q.obj('alleyposts', [M['graph'], m_plain('bookp', (.30, .06, .04), .6)], smooth=40), lm.obj('alleylamps', [M['lamp']]))]
    hi = [life.tree(12.5 + i, 9.6, 300 + i, .33, .095, 120000, 'platan', f'chinar{i}') for i in range(3)]; lo = [life.tree(11. + i, 8.4, 320 + i, .22, .17, 22000, ['platan', 'linden', 'platan'][i], f'parktree{i}') for i in range(3)]; sh = [life.shrub(50 + i, .8, .9, .06, 6000) for i in range(3)]; k = 0
    for x in np.arange(92., 212, 9.):
        for s, y in ((1, 8.3), (-1, -9.2)):
            if math.hypot(x - cl[0], y - cl[1]) < 5.5: continue
            k += 1; put(hi[k % 3] if x > cl[0] - 60 or cam is None else lo[k % 3], w(x + g.normal(0, .3), y + g.normal(0, .25), .06), g.uniform(0, 6.28), g.uniform(.88, 1.1), 'tree')
    a, r = g.uniform(0, 6.283, 330), 78 + 125 * g.random(330); x, y = r * np.cos(a), r * np.sin(a); o = np.maximum(np.abs(x), np.abs(y)); u, v = c0 * x + s0 * y, -s0 * x + c0 * y; ok = (o > 64) & (o < 146) & ~((u > 0) & (np.abs(v) < 14)) & (np.abs(y) > 5) & (np.hypot(u - cl[0], v - cl[1]) > 14); P = np.stack([x, y, 0 * x + .06], 1)[ok]; pk = g.integers(0, 3, len(P)); ro, sc = g.uniform(0, 6.28, len(P)), g.uniform(.6, 1.12, len(P)); [scatter(lo[i], P[pk == i], ro[pk == i], sc[pk == i], f'pk{i}') for i in range(3)]
    n = 420; i = g.integers(0, len(P), n); S = P[i] + np.concatenate([g.normal(0, 3., (n, 2)), np.zeros((n, 1))], 1); pk = g.integers(0, 3, n); [scatter(sh[j], S[pk == j], g.uniform(0, 6, (pk == j).sum()), g.uniform(.6, 1.5, (pk == j).sum()), f'psh{j}') for j in range(3)]
    if cam is not None:                                                                                                       # трава стеблями и сухие листья только рядом со зрителем
        gm = m_leaf('grass', (.055, .095, .020), (.13, .165, .045), .5, .3); nb = 46; tf = []
        for i in range(3): b = np.concatenate([g.normal(0, .055, (nb, 2)), np.zeros((nb, 1))], 1); a = g.uniform(0, 6.28, nb); h = g.uniform(.05, .13, nb)[:, None]; e = np.stack([np.cos(a), np.sin(a), 0 * a], 1); f = np.stack([-e[:, 1], e[:, 0], 0 * a], 1); up = np.array([0, 0, 1.]); tf.append(MB().quads(np.stack([b - e * .0028, b + e * .0028, b + e * .002 + up * h * .6 + f * h * .15, b - e * .001 + up * h + f * h * .45], 1), 0, rnd=g.random(nb)).obj(f'tuft{i}', [gm], link=False))
        for s, y0, y1 in ((1, 4.8, 17.), (-1, 6.95, 18.)):
            n = 26000; x = cl[0] + 4 - 40 * g.random(n) ** 1.5; y = s * (y0 + (y1 - y0) * g.random(n) ** 1.3); P = w(x, y, .055); pk = g.integers(0, 3, n); [scatter(tf[i], P[pk == i], g.uniform(0, 6.28, (pk == i).sum()), g.uniform(.7, 1.4, (pk == i).sum()), f'grass{s}{i}') for i in range(3)]
        n = 2600; x = cl[0] + 2 - 50 * g.random(n) ** 1.3; y = np.where(g.random(n) < .75, np.where(g.random(n) < .5, 1, -1) * (4.4 - np.abs(g.normal(0, 1.1, n))), g.uniform(-9, 9, n)); z = np.where(np.abs(y) < 4.5, .137, .11); k_ = ~((y < -4.5) & (y > -6.95)); P = w(x, y, z)[k_]; n = len(P); a = g.random(n) * 6.28; s = g.uniform(.035, .075, n); d = np.stack([np.cos(a), np.sin(a), g.normal(0, .15, n)], 1) * s[:, None]; e = np.stack([-np.sin(a), np.cos(a), g.normal(0, .3, n)], 1) * s[:, None] * .75; F = MB(); F.quads(np.stack([P - d, P - e + [0, 0, .014], P + d, P + e], 1), 0, rnd=g.random(n)); F.obj('alleylitter', [m_leaf('dryleaf2', (.20, .12, .035), (.33, .23, .06), .7, .15)])

def hall(M, seed=4, sun_people=True):
    """Утренний зал 0–27 м: камень, бронзовая черта на оси −45°, галереи, двери-барабаны, скамьи-дуги, мостик, фикусы"""
    g = rng(seed); fl = m_stone('hallfloor', (.55, .50, .42), (1.2, .8), .15, .004, (0, 0, 22), var=.10, vein=.32, dirt=.07); m = MB(); a = np.linspace(-122, 32, 155); m.strip(W(a, 14, .13), W(a, tw.skin(a, 1.) - .02, .13), 0); ax = -45.; e = np.array([ax - .22, ax + .22]); m.strip(W(e, 14.03, .13), W(e, 14.03, 27), 1); m.quads(np.stack([W(ax - .18, 14.0, .134), W(ax - .11, 23, .134), W(ax + .11, 23, .134), W(ax + .18, 14., .134)])[None], 1)
    for i in (13, 16): pass
    for a0, a1 in ((-85, -57), (-33, -5)):                                                                                     # скамьи: камень, деревянное сиденье, спинка к ядру
        arcbox(m, 17.28, 17.72, a0 + .3, a1 - .3, .13, .50, 2); arcbox(m, 17.2, 17.8, a0, a1, .515, .56, 3); arcbox(m, 17.17, 17.22, a0, a1, .60, .92, 3)
        for q in np.arange(a0 + 2, a1, 4.): m.tube(W(q, 17.2, .5), W(q, 17.18, .9), .012, 8, 1)
    for z in (9., 15., 21.):                                                                                                    # галереи: кромка, потолок-поглотитель, перила
        arcbox(m, 15.9, 16.56, -120, 30, z - .55, z + .02, 4, .02); a = np.linspace(-120, 30, 151); m.strip(W(a, 16.0, z - .5), W(a, 14, z - .5), 5); rail(m, 16.5, -119.5, 29.5, z + .02, 6, 1); m.strip(W(a, 14, z + .03), W(a, 16.5, z + .03), 0)
    a = np.linspace(-120, 30, 301); m.strip(W(a, 14, 26.5), W(a, tw.skin(a, 26.5) - .3, 26.5), 5)
    f = np.arange(-119.5, 30, .5); ro = tw.skin(f, 26) - .5
    m.quads(np.stack([W(f, 14.1, 26.05), W(f, ro, 26.05), W(f, ro, 26.5), W(f, 14.1, 26.5)], 1), 3); m.quads(np.stack([W(f + .08, ro, 26.05), W(f + .08, 14.1, 26.05), W(f + .08, 14.1, 26.5), W(f + .08, ro, 26.5)], 1), 3); m.quads(np.stack([W(f, 14.1, 26.05), W(f + .08, 14.1, 26.05), W(f + .08, ro, 26.05), W(f, ro, 26.05)], 1), 3)
    for e0 in (-120, 30):                                                                                                       # торцевые стены: рейки, выше штукатурка
        r = np.arange(14.05, float(tw.skin(e0, 2)) - .4, .12); s = 1 if e0 < 0 else -1; m.quads(np.stack([W(e0, 14, .13), W(e0, 30.6, .13), W(e0, 29.8, 26.5), W(e0, 14, 26.5)])[None], 4); m.box(W(e0 + s * .10, r, 4.5), (.07, .05, 8.8), e0 * D, 3)
    q = MB(); b = W(-83.6, 17.48, .56); q.box(b + [0, 0, .16], (.36, .15, .30), -83.6 * D + 1.4, 0, .03); q.tube(W(-83.9, 17.48, .86), W(-83.2, 17.48, .90), .010, 8, 0); q.box(W(-81.9, 17.5, .572), (.24, .17, .02), .9, 1, .003); q.box(W(-81.8, 17.52, .592), (.21, .15, .018), 1.3, 2, .003); q.tube(W(-80.9, 17.55, .56), W(-80.9, 17.55, .67), .036, 20, 3, r2=.043); q.obj('hallthings', [m_plain('bagl', (.10, .05, .025), .55, var=.25, bump=.002), m_plain('mag1', (.45, .44, .40), .4), m_plain('mag2', (.05, .10, .16), .4), m_plain('cupw', (.55, .52, .46), .5)])   # сумка, журналы, стакан: люди только что ушли
    # лифтовые порталы в ядре: бронзовая рама, светлая ниша
    lm = MB()
    for q in (-75., -66., -24., -15.):
        w = .95 / 14 / D; [m.strip(W(np.array([q + s0 - .1 / 14 / D, q + s0 + .1 / 14 / D]), 14.09, .13), W(np.array([q + s0 - .1 / 14 / D, q + s0 + .1 / 14 / D]), 14.09, 2.9), 1) for s0 in (-w, w)]; b = np.linspace(q - w, q + w, 6); m.strip(W(b, 14.09, 2.75), W(b, 14.09, 2.95), 1); m.strip(W(b[:4] * 0 + np.linspace(q - w, q, 4), 14.05, .13), W(np.linspace(q - w, q - .04, 4), 14.05, 2.75), 7); m.strip(W(np.linspace(q + .04, q + w, 4), 14.05, .13), W(np.linspace(q + .04, q + w, 4), 14.05, 2.75), 7); m.box(W(q + w + .8, 14.05, 1.2), (.03, .10, .22), q * D, 7, .004)
    for r, z, n, k in ((15.2, 8.44, 50, 22.), (15.2, 14.44, 50, 22.), (15.2, 20.44, 50, 22.), (18., 26.0, 34, 40.), (21.5, 26.0, 40, 40.)):
        b = np.linspace(-118, 28, n); b = b[r < tw.skin(b, z) - 1]; lm.tube(W(b, r, z), W(b, r, z + .03), .07, 12, 0, emi=np.array([1, .72, .45]) * k)
    # двери: два барабана
    A = np.linspace(0, 360, 49)
    for q in (-50, -40):
        o = W(q, 23.2, 0.13)
        for s in (0, 180): b = np.linspace(q + 90 + s - 48, q + 90 + s + 48, 13); m.strip(W(b, 1.45, 0) + o, W(b, 1.45, 2.45) + o, 6)
        for z0, z1, mt in ((2.45, 2.75, 1),): m.strip(W(A, 1.5, z0) + o, W(A, 1.5, z1) + o, mt); m.strip(W(A, .01, z0) + o, W(A, 1.5, z0) + o, mt); m.strip(W(A, .01, z1) + o, W(A, 1.5, z1) + o, mt)
        rt = 23 + (q % 7) * 9
        for s in (0, 90, 180, 270): p0, p1 = W(rt + s, .05, 0) + o, W(rt + s, 1.38, 0) + o; m.quads(np.stack([p0, p1, p1 + [0, 0, 2.4], p0 + [0, 0, 2.4]])[None], 6, rnd=.3); m.tube(np.stack([p1, p0 + [0, 0, .06], p0 + [0, 0, 1.05]]), np.stack([p1 + [0, 0, 2.4], p1 + [0, 0, .06], p1 + [0, 0, 1.05]]), .02, 8, 1)
        m.tube(o, o + [0, 0, 2.4], .045, 12, 1)
    b = np.linspace(-54.2, -35.8, 20); rs = tw.skin(b, 3) - .03; m.strip(W(b, rs, 2.88), W(b, rs, 3.12), 1); m.strip(W(b, rs - .12, 2.88), W(b, rs, 2.88), 1)
    for b0 in (-54.2, -46.4, -43.6, -35.8): m.tube(W(b0, float(tw.skin(b0, 2)) - .05, .13), W(b0, float(tw.skin(b0, 2)) - .05, 3.), .05, 8, 1)
    for b0, b1 in ((-46.4, -43.6),): b = np.linspace(b0, b1, 6); m.strip(W(b, tw.skin(b, 2) - .05, .13), W(b, tw.skin(b, 2) - .05, 2.9), 6)
    # мостик над входом
    c, t = W(-45, 1, 0), W(45, 1, 0); m.box(c * 18.55 + [0, 0, 8.80], (4.1, 2.4, .30), -45 * D, 4, .02); m.box(c * 18.55 + [0, 0, 8.965], (4.06, 2.36, .02), -45 * D, 3)
    for P0, P1 in ((c * 16.5 + t * 1.15, c * 20.55 + t * 1.15), (c * 20.55 + t * 1.15, c * 20.55 - t * 1.15), (c * 20.55 - t * 1.15, c * 16.5 - t * 1.15)): z = np.array([0, 0, 1.]); m.quads(np.stack([P0 + z * 8.8, P1 + z * 8.8, P1 + z * 10.0, P0 + z * 10.0])[None], 6, rnd=.4); m.tube(P0 + z * 10.06, P1 + z * 10.06, .024, 10, 1)
    # деревья: фикусы, места из extras.js
    sh = [life.shrub(10 + i, .45, .5, .06, 3500) for i in range(3)]
    for i, (q, r, h, cr) in enumerate(((-79, 25, 9., 4.2), (-11, 25, 9., 4.2), (-103, 26.5, 7., 3.8), (13, 26.5, 7., 3.8))):
        p = W(q, r, .13); planter(m, 8, p, 1.5, .38, 2); put(life.tree(h, cr, 60 + i, .38, .10, 30000, 'ficus', f'fic{i}'), p + [0, 0, .33], g.uniform(0, 6), 1, 'tree'); [put(sh[k % 3], p + [.95 * math.cos(k * .8), .95 * math.sin(k * .8), .32], k, g.uniform(.7, 1.1), 'shr') for k in range(8)]
    m.obj('hall', [fl, M['bronze'], M['limestone'], M['wood'], M['white'], m_plain('acoustic', (.70, .68, .63), .95, var=.04, scale=3), M['clear'], M['bronze'], soil()]); lm.obj('halllamps', [M['lamp']])
def setup(M):
    M['stone_v'] = m_stone('stone_v', (.60, .53, .43), (1.8, 1.5), .40, .006, (0, 0, 14), var=.12, vein=.55, dirt=.03, vertical=True); M['limestone'] = m_plain('limestone', (.55, .50, .43), .5, var=.10, scale=2.5, bump=.001); M['green'] = m_plain('green', (.075, .105, .03), .95, var=.45)

def garden(M, z0=144., seed=5):
    """Полуденный сад 144–158,4 м: каменный пол, грядки, оливы и лавры, скамья у ядра, галереи и мостик-дуга"""
    g = rng(seed); fl = m_stone('gardenfloor', (.52, .47, .39), (.9, .6), .48, .005, (0, 0, 18), var=.13, vein=.20, dirt=.18); A0, A1 = -131., -49.; m = MB(); a = np.linspace(A0, A1, 121); sk = lambda q, z=z0 + 1.: tw.skin(q, z); zf = z0 + .05; m.strip(W(a, 12, zf), W(a, sk(a) - .05, zf), 0); m.strip(W(a, sk(a) - .34, zf), W(a, sk(a) - .34, zf + .10), 1); m.strip(W(a, sk(a) - .34, zf + .10), W(a, sk(a) - .06, zf + .10), 1)
    # грядки у стекла и у пола: низкие каменные борта, почва, розмарин
    beds = [(-127, -112, 20.2, -1.3), (-68, -53, 20.2, -1.3), (-110, -99, 15.8, 18.3), (-81, -70, 15.8, 18.3)]; sh = [life.shrub(30 + i, .34, .55, .035, 4200, 'olive') for i in range(3)] + [life.shrub(40 + i, .30, .35, .05, 2600, 'ficus') for i in range(2)]
    for b0, b1, r1, r2 in beds:
        q = np.linspace(b0, b1, 16); ro = sk(q) + r2 if r2 < 0 else 0 * q + r2; h = zf + .42
        for rr, s in ((0 * q + r1, 1), (ro, -1)): m.strip(W(q, rr, zf), W(q, rr, h), 2); m.strip(W(q, rr, h), W(q, rr + .12 * s, h), 2); m.strip(W(q, rr + .12 * s, h), W(q, rr + .12 * s, h - .08), 2)
        for e, x in ((0, 1), (-1, -1)): m.quads(np.stack([W(q[e], r1, zf), W(q[e], ro[e], zf), W(q[e], ro[e], h), W(q[e], r1, h)])[None], 2); m.quads(np.stack([W(q[e], r1, h), W(q[e], ro[e], h), W(q[e] + x * .35, ro[e], h), W(q[e] + x * .35, r1, h)])[None], 2)
        m.strip(W(q, r1 + .1, h - .07), W(q, ro - .1, h - .07), 8); n = int((b1 - b0) * D * r1 * (ro.mean() - r1) * 3.4)
        for u, v, k in zip(g.uniform(b0 + 1, b1 - 1, n), g.random(n), g.integers(0, 5, n)): put(sh[k], W(u, r1 + .4 + v * (float(np.interp(u, q, ro)) - r1 - .8), h - .08), g.uniform(0, 6), g.uniform(.7, 1.35), 'shr')
    T_ = [l for l in [i for i in tw.J['extras']['inst'] if i['g'] == 'cyl'][0]['l'] if z0 < l[1] < z0 + 10]
    for i, l in enumerate(T_):
        p = np.array([l[0], -l[2], zf]); h = l[4] / .6; ol = h > 6; put(life.tree(h, 4.3 if ol else 3.2 if h > 4 else 1.9, 80 + i, .30 if ol else .34, .062 if ol else .075, 52000 if ol else 26000, 'olive' if ol else 'ficus', f'gt{i}'), p + [0, 0, .0 if min(abs(ang(p) - q) for q in (-119.5, -60.5)) > 9 else .34], g.uniform(0, 6), 1, 'tree')
        if not any(b0 < ang(p) < b1 and r1 < math.hypot(*p[:2]) for b0, b1, r1, _ in beds): planter(m, 8, p, .62, .42, 2)
    # скамья: камень и тёплое дерево
    arcbox(m, 12.86, 13.34, -114.6, -65.4, zf, z0 + .42, 2); arcbox(m, 12.8, 13.4, -115, -65, z0 + .435, z0 + .48, 3); m.strip(W(a, 12.02, zf), W(a, 12.02, zf + .12), 1)
    for z in (z0 + 3.6, z0 + 7.2, z0 + 10.8):                                                                                     # галереи
        arcbox(m, 13.9, 14.56, A0, A1, z - .42, z + .02, 4, .02); m.strip(W(a, 14, z - .38), W(a, 12, z - .38), 3); rail(m, 14.5, A0 + .4, A1 - .4, z + .02, 6, 1); m.strip(W(a, 12, z + .03), W(a, 14.5, z + .03), 0)
    arcbox(m, 15.4, 16.8, -130, -50, z0 + 7.02, z0 + 7.2, 4, .02); q = np.linspace(-130, -50, 90); m.strip(W(q, 15.44, z0 + 7.212), W(q, 16.76, z0 + 7.212), 3); m.strip(W(q, 16.76, z0 + 7.01), W(q, 15.44, z0 + 7.01), 3); rail(m, 16.78, -129.6, -50.4, z0 + 7.2, 6, 1); rail(m, 15.42, -129.6, -50.4, z0 + 7.2, 6, 1)
    for q0 in np.arange(-126, -50, 9.): m.tube(W(q0, 16.1, z0 + 7.05), W(q0, 14.5, z0 + 7.05), .05, 10, 1); [m.tube(W(q0, r, z0 + 7.2), W(q0, r + .1, z0 + 14.1), .012, 8, 1) for r in (15.42, 16.78)]
    m.strip(W(a, 12, z0 + 14.02), W(a, sk(a, z0 + 14) - .3, z0 + 14.02), 5); f = np.arange(A0, A1, .7); ro = sk(f, z0 + 14) - .5; m.quads(np.stack([W(f, 14.6, z0 + 13.72), W(f, ro, z0 + 13.72), W(f, ro, z0 + 14.02), W(f, 14.6, z0 + 14.02)], 1), 3); m.quads(np.stack([W(f + .12, ro, z0 + 13.72), W(f + .12, 14.6, z0 + 13.72), W(f + .12, 14.6, z0 + 14.02), W(f + .12, ro, z0 + 14.02)], 1), 3); m.quads(np.stack([W(f, 14.6, z0 + 13.72), W(f + .12, 14.6, z0 + 13.72), W(f + .12, ro, z0 + 13.72), W(f, ro, z0 + 13.72)], 1), 3)
    for e0, s in ((A0 + .5, 1), (A1 - .5, -1)):                                                                                    # торцы: дерево и дверь
        R1 = float(sk(e0)) - .4; m.quads(np.stack([W(e0, 12, zf), W(e0, R1, zf), W(e0, R1, z0 + 14), W(e0, 12, z0 + 14)])[None], 4); r = np.arange(12.1, R1, .10); r = r[(r < 14.7) | (r > 16.1)]; m.box(W(e0 + s * .22, r, z0 + 1.75), (.06, .05, 3.4), e0 * D, 3); m.box(W(e0 + s * .15, 15.4, z0 + 1.2), (1.3, .05, 2.3), e0 * D, 7, .01); m.tube(W(e0 + s * .5, 14.95, z0 + .8), W(e0 + s * .5, 14.95, z0 + 1.4), .014, 8, 1)
    m.obj('garden', [fl, M['bronze'], M['limestone'], M['wood'], M['white'], m_plain('acoustic', (.70, .68, .63), .95, var=.04, scale=3), M['clear'], M['graph'], soil()])
    lm = MB(); b = np.linspace(-127, -53, 22); [lm.tube(W(b, 13.2, z0 + z), W(b, 13.2, z0 + z + .02), .05, 12, 0, emi=np.array([1, .74, .48]) * 40.) for z in (3.20, 6.80, 10.4)]; lm.obj('gardenlamps', [M['lamp']])
    # лейка, книга, сумка, стулья: следы жизни
    q = MB(); [q.box(W(-104 + k * 1.5, 13.05, z0 + .50 + .02 * (k == 1)), (.16, .23, .03), k, 1 + k % 3, .003) for k in (0, 1)]; p = W(-111.0, 17.3, zf); q.tube(p, p + [0, 0, .28], .12, 20, 0, r2=.10); q.tube(p + [.10, 0, .05], p + [.34, .05, .32], .015, 8, 0); q.obj('things', [m_plain('zinc', (.42, .44, .44), .4, .8), M['white'], m_plain('bookred', (.35, .07, .05), .6), m_plain('bookblue', (.06, .11, .2), .6)], smooth=40)
    ch = MB()
    for u, r, t in ((-93, 19.6, 1.9), (-90.5, 20.4, -2.4), (-86, 19.4, .8)):
        c = W(u, r, zf); R_ = lambda x, y, z: c + [x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t), z]
        for x, y in ((-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2)): ch.tube(R_(x * 1.1, y * 1.1, 0), R_(x * .9, y * .9, .44), .011, 8, 1)
        ch.box(R_(0, 0, .455), (.44, .44, .03), t, 0, .01); ch.tube(R_(-.18, -.18, .45), R_(-.25, -.19, .84), .011, 8, 1); ch.tube(R_(-.18, .18, .45), R_(-.25, .19, .84), .011, 8, 1); ch.box(R_(-.245, 0, .74), (.02, .42, .20), t, 0, .008)
    c = W(-90.8, 19.3, zf); ch.tube(c, c + [0, 0, .70], .025, 12, 1); ch.tube(c + [0, 0, .70], c + [0, 0, .725], .34, 40, 0); ch.tube(c, c + [0, 0, .02], .2, 30, 1); ch.tube(c + [.08, .05, .725], c + [.08, .05, .80], .036, 16, 2); ch.tube(c + [-.12, -.06, .725], c + [-.12, -.06, .80], .036, 16, 2); ch.obj('cafe', [M['wood'], M['graph'], M['white']], smooth=40)

def amphi(M, seed=6):
    """Амфитеатр заката: 7 рядов по 20 мест, войлок на дереве, свет под ступенями, проходы со ступенями"""
    g = rng(seed); m = MB(); em = MB(); S = [i for i in tw.J['extras']['inst'] if i['m'] == '#a8713f'][0]['l']; felt = [(.115, .10, .085), (.16, .085, .045), (.10, .105, .11), (.22, .17, .11)]
    for i, l in enumerate(S):                                                                                                     # l: центр и размер ступени из extras.js
        x, z1 = l[0], l[1] + l[4] / 2; z0 = z1 - .5; m.box([x, 0, (384 + z1) / 2 - .02], (.9, 16, z1 - 384 - .04), 0, 0, .006); m.box([x - .01, 0, z1 - .02], (.92, 16.02, .04), 0, 0, .01); em.box([x - .455, 0, z0 + .055], (.012, 15.8, .018), 0, 0, emi=np.array([1, .52, .2]) * 26)
        y = -7.6 + .8 * np.arange(20); m.box(np.stack([0 * y + x - .20, y, 0 * y + z1 + .025], 1), (.46, .74, .05), 0, 1, .016, rnd=g.random(20), col=np.array([felt[(i * 3 + int(k * 1.7)) % 4] for k in range(20)]))
        for s in (1, -1): [m.box([x - .45 + .3 * k + .15, s * 8.6, (384 + z0 + .5 / 3 * (k + 1)) / 2], (.3, 1.18, z0 + .5 / 3 * (k + 1) - 384), 0, 0, .006) for k in range(3)]
    n = 40; m.box([-14.0, 0, 384.012], (3.0, 17, .02), 0, 2)
    for s in (1, -1):
        m.box([-8.2, s * 9.24, 386.6], (6.6, .06, 5.2), 0, 0); p0, p1 = np.array([-11.4, s * 9.12, 385.1]), np.array([-5.3, s * 9.12, 388.9]); m.tube(p0, p1, .022, 10, 3); [m.tube(p0 + (p1 - p0) * t - [0, 0, 0], p0 + (p1 - p0) * t + [0, s * .1, -.05], .01, 6, 3) for t in np.linspace(.05, .95, 6)]
    t = np.linspace(0, 360, 121); o = np.array([3, -1, 0]); m.strip(W(t, 7.03, 388) + o, W(t, 7.03, 399.4) + o, 4); m.obj('amphi', [M['wood'], m_feltmat(), M['limestone'], M['bronze'], M['stone_v']]); em.obj('steplamps', [M['lamp']])
def m_feltmat(): t = T('felt'); c = t.attr('col'); f = t.ramp(t.noise(220, 3), .3, .7, .7, 1.3); return t.out(t.bsdf(t.vm('MULTIPLY', c, t.n('CombineXYZ', f, f, f)), .95, 0, t.bump(t.noise(260, 3), .003), .2))
