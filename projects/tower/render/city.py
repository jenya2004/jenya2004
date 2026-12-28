"""Условный город: улицы, кварталы, дома с настоящими нишами окон, дворы, деревья, машины, река. Ташкентский характер (зелень, платаны, арыки, невысокие дома), но НЕ план Ташкента."""
from core import *
import life
def cmats(lit=.3, lamp=.12):
    t = T('cwall'); r = t.n('ObjectInfo', out=5); c = t.attr('col'); hs = t.n('HueSaturation', t.m('ADD', .485, t.m('MULTIPLY', r, .03)), t.m('ADD', .6, t.m('MULTIPLY', r, .7)), t.m('ADD', .78, t.m('MULTIPLY', t.m('FRACT', t.m('MULTIPLY', r, 7.3)), .42)), 1., c); g = t.n('TexNoise', _Vector=t.vm('MULTIPLY', t.pos(), (.8, .8, .09)), _Scale=1., _Detail=5.); c = t.mix(t.ramp(g, .5, .78, 0, .35), hs, (.13, .12, .11)); wall = t.out(t.bsdf(c, .8))
    t = T('cwin'); r = t.attr('rnd', 2); ob = t.n('ObjectInfo', out=5); q = t.m('FRACT', t.m('ADD', t.m('MULTIPLY', r, 13.7), t.m('MULTIPLY', ob, 5.1))); q2 = t.m('FRACT', t.m('ADD', t.m('MULTIPLY', r, 91.3), t.m('MULTIPLY', ob, 17.))); base = t.mix(t.m('GREATER_THAN', q2, .72), (.012, .015, .018), (.05, .048, .044)); on = t.m('LESS_THAN', q, lit); warm = t.mix(q2, (1, .52, .22), (1, .80, .56))
    N = t.vm('NORMALIZE', t.vm('ADD', t.n('NewGeometry', out=1), t.scale(t.vm('SUBTRACT', t.n('TexWhiteNoise', noise_dimensions='1D', _W=q, out=1), (.5, .5, .5)), .022))); N = t.vm('NORMALIZE', t.vm('ADD', N, t.scale(t.vm('SUBTRACT', t.noise(.7, 1, out=1), (.5, .5, .5)), .018))); F = t.m('ADD', .07, t.m('MULTIPLY', t.m('POWER', t.n('LayerWeight', .5, N, out=1), 5.), .93)); em = t.n('Emission', t.vm('MULTIPLY', warm, (1, 1, 1)), t.m('MULTIPLY', on, t.m('MULTIPLY', t.m('ADD', .35, q2), lamp)))
    win = t.out(t.n('MixShader', F, t.n('AddShader', t.n('BsdfDiffuse', base), em), t.n('BsdfAnisotropic', (.9, .95, 1), .02, _Normal=N)))
    return [wall, win, m_metal('cmetal', (.30, .31, .32), .45, metal=.4), m_plain('croof', (.17, .165, .155), .95, var=.45, scale=.25, dirt=.4), m_plain('cconc', (.33, .32, .30), .85, var=.2, streak=.3)]
def house(mats, wd, dp, n, style=0, h=3., seed=0, col=(.5, .45, .38), name='house', lift=0., setb=None):
    """Дом с нишами окон, балконами, крышей с парапетом, шахтами и вентиляцией"""
    g = rng(seed); m = MB(); bay = {0: 3., 1: 3.3, 2: 1.5, 3: 6., 4: 3.0}[style]; col = np.array(col); H0 = 4.2
    def wall(o, u, L, z0, z1, first=False):
        nx = max(1, round(L / bay)); b = L / nx; nf = max(1, round((z1 - z0) / h)); hh = (z1 - z0) / nf; u = np.array(u, float); nr = np.array([u[1], -u[0], 0.]); I_, J_ = np.meshgrid(np.arange(nx), np.arange(nf)); I_, J_ = I_.ravel(), J_.ravel(); N = len(I_); rn = g.random(N); rn = np.where(g.random(N) < .3, np.roll(rn, 1), rn)
        P = lambda x, z, d=0.: o + u * np.asarray(x + 0. * I_)[:, None] + np.array([0, 0, 1.]) * (z0 + np.asarray(z + 0. * I_))[:, None] + nr * np.asarray(d + 0. * I_)[:, None]; x0, y0 = I_ * b, J_ * hh; q = lambda a, c, d_, e, mt, **k: m.quads(np.stack([a, c, d_, e], 1), mt, **k)
        if first: wl, wr, wb, wt = .15, b - .15, .35, hh - .7
        elif style == 2: wl, wr, wb, wt = .04, b - .04, .75, hh - .04
        elif style == 3: wl, wr, wb, wt = .0, b, .95, hh - .55
        else: k = (.56 if style == 0 else .48); wl, wr, wb, wt = b * (1 - k) / 2, b * (1 + k) / 2, .85 if style != 4 else .15, hh - .42
        dp_ = -.06 if style == 2 else -.22; c1 = np.where(((I_ // 2 + (J_ if style == 4 else 0)) % 5 == 0)[:, None], col * .72, col)
        if style == 2: q(P(x0, y0), P(x0 + b, y0), P(x0 + b, y0 + wb), P(x0, y0 + wb), 1, rnd=.9995 - .0001 * rn)
        else: q(P(x0, y0), P(x0 + b, y0), P(x0 + b, y0 + wb), P(x0, y0 + wb), 0, col=c1)
        q(P(x0, y0 + wt), P(x0 + b, y0 + wt), P(x0 + b, y0 + hh), P(x0, y0 + hh), 2 if style == 2 else 0, col=c1)
        if wl > .01: q(P(x0, y0 + wb), P(x0 + wl, y0 + wb), P(x0 + wl, y0 + wt), P(x0, y0 + wt), 2 if style == 2 else 0, col=c1); q(P(x0 + wr, y0 + wb), P(x0 + b, y0 + wb), P(x0 + b, y0 + wt), P(x0 + wr, y0 + wt), 2 if style == 2 else 0, col=c1)
        a_, b_, c_, d_ = (x0 + wl, y0 + wb), (x0 + wr, y0 + wb), (x0 + wr, y0 + wt), (x0 + wl, y0 + wt)
        for s, e in ((a_, b_), (b_, c_), (c_, d_), (d_, a_)): q(P(*s, 0.), P(*e, 0.), P(*e, dp_), P(*s, dp_), 4 if style != 2 else 2, rnd=rn)
        q(P(*a_, dp_), P(*b_, dp_), P(*c_, dp_), P(*d_, dp_), 1, rnd=rn)
        if style != 2: xm = (x0 + wl) + (wr - wl) * .5; q(P(xm - .035, y0 + wb, dp_ + .04), P(xm + .035, y0 + wb, dp_ + .04), P(xm + .035, y0 + wt, dp_ + .04), P(xm - .035, y0 + wt, dp_ + .04), 2)
        if style in (0, 4) and not first and L > 20:                                                                  # балконы стояками
            k = (I_ % 4 == 1) & (J_ > 0); 
            if k.any(): rot = math.atan2(u[1], u[0]); ce = (P(x0 + b / 2, y0, .65))[k]; m.box(ce + [0, 0, .0], (b * .96, 1.3, .16), rot, 4); m.box(ce + nr * .62 + [0, 0, .55], (b * .96, .06, 1.0), rot, 1 if style == 4 else 0, col=col * .8 + .1, rnd=.95); [m.box(ce + u * (b * .48 * s) + [0, 0, hh / 2], (.08, 1.3, hh), rot, 0, col=col) for s in (1, -1)]
    def block(x0, y0, w_, d_, z0, z1, f=False):
        c = [np.array([x0, y0, 0.]), np.array([x0 + w_, y0, 0.]), np.array([x0 + w_, y0 + d_, 0.]), np.array([x0, y0 + d_, 0.])]
        for i, (u, L) in enumerate((((1, 0, 0), w_), ((0, 1, 0), d_), ((-1, 0, 0), w_), ((0, -1, 0), d_))): wall(c[i], u, L, z0, z1, f)
    def roof(x0, y0, w_, d_, z):
        m.quads(np.array([[[x0, y0, z], [x0 + w_, y0, z], [x0 + w_, y0 + d_, z], [x0, y0 + d_, z]]]), 3)
        for c, s in (((x0 + w_ / 2, y0 + .15), (w_, .3)), ((x0 + w_ / 2, y0 + d_ - .15), (w_, .3)), ((x0 + .15, y0 + d_ / 2), (.3, d_)), ((x0 + w_ - .15, y0 + d_ / 2), (.3, d_))): m.box([*c, z + .45], (*s, 1.1), 0, 0, col=col * .9)
        k = max(2, int(w_ * d_ / 110)); hh = g.uniform(.6, 2.6, k); m.box(np.stack([x0 + g.uniform(2, max(2.1, w_ - 2), k), y0 + g.uniform(2, max(2.1, d_ - 2), k), z + hh / 2], 1), np.stack([g.uniform(.8, 3.5, k), g.uniform(.8, 3, k), hh], 1), 0, 2); m.box([x0 + w_ * .5, y0 + d_ * .5, z + 1.5], (min(6, w_ * .4), min(5, d_ * .4), 3), 0, 0, col=col * .85); a = np.array([x0 + g.uniform(2, w_ - 2), y0 + d_ * .5, z]); m.tube(a, a + [0, 0, 6.5], .05, 4, 2)
    x0, y0 = -wd / 2, -dp / 2; z1 = H0 + n * h; block(x0, y0, wd, dp, 0, H0, True); top = H0 + h * n
    if setb: s0 = H0 + h * setb; block(x0, y0, wd, dp, H0, s0); roof(x0, y0, wd, dp, s0); k = .72; block(x0 * k, y0 * k, wd * k, dp * k, s0, top); roof(x0 * k, y0 * k, wd * k, dp * k, top)
    else: block(x0, y0, wd, dp, H0, top); roof(x0, y0, wd, dp, top)
    me = m.obj(name, mats, link=False); me['h'] = top; return me
RIV = lambda y: -820 + .42 * y + 220 * np.sin(y / 900.) + 70 * np.sin(y / 330.)   # канал
RW = 19.
def warp(p):
    p = np.asarray(p, float); x, y = p[..., 0], p[..., 1]; r = np.hypot(x, y); k = np.clip((r - 350) / 1800, 0, 1); k = k * k * (3 - 2 * k); return np.stack([x + k * (170 * np.sin(y / 1500 + .6) + 60 * np.sin(x / 700)), y + k * (190 * np.sin(x / 1700 - .4) + 50 * np.sin(y / 600 + 1))], -1)
def mahalla(mats, seed, name):
    """Махалля: дворы одно- и двухэтажных домов с пологими крышами вокруг садиков"""
    g = rng(700 + seed); m = MB(); rc = [(.30, .30, .30), (.36, .20, .14), (.24, .27, .26), (.42, .40, .37), (.20, .24, .30)]; wc = [(.62, .55, .44), (.70, .66, .58), (.55, .44, .33), (.66, .60, .50)]
    for i in range(3):
        for j in range(2):
            cx, cy = -30 + 30 * i, -15 + 30 * j; col = np.array(wc[g.integers(4)]); rf = np.array(rc[g.integers(5)]); m.box([cx, cy - 14.4, 1.1], (28.6, .25, 2.2), 0, 0, col=col * .9); m.box([cx - 14.4, cy, 1.1], (.25, 28.6, 2.2), 0, 0, col=col * .9)
            for (x, y, a, b) in ((cx - 4, cy + 9, 19, 9), (cx + 10, cy - 3, 7.5, 17), (cx - 10, cy - 8, 8, 6)):
                h = float(g.choice([3.4, 3.6, 6.6], p=[.45, .3, .25])); m.box([x, y, h / 2], (a, b, h), 0, 0, col=col); e = .5; X, Y, z, t = a / 2 + e, b / 2 + e, h, h + min(a, b) * .20; al = a >= b
                if al: r0, r1 = np.array([x - X + b * .4, y, t]), np.array([x + X - b * .4, y, t])
                else: r0, r1 = np.array([x, y - Y + a * .4, t]), np.array([x, y + Y - a * .4, t])
                p = [np.array([x - X, y - Y, z]), np.array([x + X, y - Y, z]), np.array([x + X, y + Y, z]), np.array([x - X, y + Y, z])]; Q = [[p[0], p[1], r1, r0], [p[2], p[3], r0, r1], [p[1], p[2], r1, r1], [p[3], p[0], r0, r0]] if al else [[p[1], p[2], r1, r0], [p[3], p[0], r0, r1], [p[0], p[1], r0, r0], [p[2], p[3], r1, r1]]; m.quads(np.array(Q), 0, col=rf)
                n = int(a // 3); xs_ = x - a / 2 + (np.arange(n) + .5) * a / n; zz = np.repeat(np.arange(1.7, h, 3.2), n); m.box(np.stack([np.tile(xs_, len(zz) // n), 0 * zz + y - b / 2 - .01, zz], 1), (1.3, .05, 1.4), 0, 1, rnd=g.random(len(zz)))
    me = m.obj(name, mats, link=False); me['h'] = 7.; return me
def build(cam, look, fov, far=7000., keep=700., lit=.3, lamp=.12, seed=4, near_trees=None, site=True, dens=1., park_dir=-45, clear=None):
    """cam, look: точка и направление камеры, fov в градусах; вне поля зрения строим только ближнее (для теней и отражений)"""
    g = rng(seed); M = cmats(lit, lamp); cols = [(.62, .55, .44), (.55, .36, .25), (.70, .67, .60), (.42, .24, .17), (.62, .60, .56), (.50, .47, .43), (.70, .58, .40), (.36, .37, .38)]; S, Pt, Of, Lo = [], [], [], []; k = 0
    for wd in (24, 36, 48, 63):
        for n in (4, 4, 5, 9): st = [0, 1, 4, 0][k % 4]; S.append((wd, 14., house(M, wd, 14, n - 1, st, 3., k, cols[k * 3 % 8], f'slab{k}'))); k += 1
    for wd, dp, n in ((24, 24, 12), (27, 22, 16), (24, 24, 20), (30, 22, 9), (22, 22, 16)): Pt.append((wd, dp, house(M, wd, dp, n, [4, 0, 1][k % 3], 3., k, cols[k * 5 % 8], f'pt{k}'))); k += 1
    for wd, dp, n, st, sb in ((36, 36, 19, 2, None), (48, 24, 12, 2, 5), (30, 30, 24, 3, None), (60, 22, 7, 3, None), (42, 30, 9, 2, 4), (54, 30, 5, 2, None)): Of.append((wd, dp, house(M, wd, dp, n, st, 3.9, k, [(.55, .54, .52), (.30, .30, .31), (.60, .57, .50)][k % 3], f'of{k}', setb=sb))); k += 1
    for wd, dp, n in ((60, 34, 1), (72, 44, 1), (48, 20, 2), (20, 12, 1)): Lo.append((wd, dp, house(M, wd, dp, n, 3 if n < 2 else 1, 3.6, k, cols[k % 8], f'lo{k}'))); k += 1
    Mh = [mahalla(M, k_, f'mah{k_}') for k_ in range(5)]
    cam = np.array(cam[:2], float); lk = np.array(look[:2], float) - cam; lk /= np.linalg.norm(lk) + 1e-9
    def vis(p, r=0.): d = np.asarray(p) - cam; L = np.linalg.norm(d); return np.hypot(*p) < keep + r or L < 260 or (L < far and d @ lk > L * math.cos(min(3.1, (fov / 2 + 4) * D + math.atan2(r + 60, L))))
    def lines(a0, a1, lo, hi):
        o = [(a0, a1)]; a, b = a0, a1
        while b < hi: s = g.choice([20, 24, 24, 38]); w_ = g.uniform(105, 215); o.append((b + s, b + s + w_)); b = o[-1][1]
        while a > lo: s = g.choice([20, 24, 24, 38]); w_ = g.uniform(105, 215); o.insert(0, (a - s - w_, a - s)); a = o[0][0]
        return o
    xs, ys = lines(-155, 155, -far, far), lines(-155, 155, -far, far); pads = MB(); road = MB(); side = MB(); ary = MB(); Tn, Tf, Ca, Yard = [], [], [], []; used = 0
    def onriver(p, w_=0): return abs(p[0] - RIV(p[1])) < 60 + w_
    for i, (x0, x1) in enumerate(xs):
        for j, (y0, y1) in enumerate(ys):
            c = warp([(x0 + x1) / 2, (y0 + y1) / 2]); r = np.hypot(*c); hs = max(x1 - x0, y1 - y0) * .6
            if not vis(c, hs) or r > far: continue
            home = x0 == -155 and y0 == -155; sx, sy = x1 - x0, y1 - y0; q = warp([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]); ax = q[1] - q[0]; rot = math.atan2(ax[1], ax[0]); loc = lambda u, v: warp([x0 + u, y0 + v]) if r > 350 else np.array([x0 + u, y0 + v])
            # улицы вдоль правой и верхней стороны
            if i + 1 < len(xs) and r < 4500: gp = xs[i + 1][0] - x1; e = warp([[x1, y0], [x1 + gp, y0], [x1 + gp, y1], [x1, y1]]); road.quads(np.array([[*e[1], .02], [*e[2], .02], [*e[3], .02], [*e[0], .02]])[None], 0, rnd=gp, uv=np.array([[0, 0], [sy, 0], [sy, gp], [0, gp]]))
            if j + 1 < len(ys) and r < 4500: gp = ys[j + 1][0] - y1; e = warp([[x0, y1], [x1, y1], [x1, y1 + gp], [x0, y1 + gp]]); road.quads(np.array([[*p, .02] for p in e])[None], 0, rnd=gp, uv=np.array([[0, 0], [sx, 0], [sx, gp], [0, gp]]))
            if r < 3200 and not onriver(c, -60):                                                                      # машины на полосах, деревья вдоль улиц
                for ax_, L in ((0, sx), (1, sy)):
                    gp = (ys[min(j + 1, len(ys) - 1)][0] - y1) if ax_ == 0 else (xs[min(i + 1, len(xs) - 1)][0] - x1)
                    if gp <= 0: continue
                    for ln in range(int(gp // 3.5)):
                        off = gp / 2 + (ln - (gp // 3.5) / 2 + .5) * 3.5; n = g.poisson(L / 48 * dens); s = g.uniform(0, L, n); sg = 0 if off < gp / 2 else math.pi
                        for u in s: p = warp([x0 + u, y1 + off] if ax_ == 0 else [x1 + gp - off, y0 + u]); Ca.append((*p, .02, rot + ax_ * math.pi / 2 + sg + g.normal(0, .02)))
                if True:
                    for u in np.arange(6, sx - 4, 9.): [Tf.append((*warp([x0 + u + g.normal(0, .5), v]), .15)) for v in (y0 + 3, y1 - 3) if g.random() < .8]
                    for u in np.arange(6, sy - 4, 9.): [Tf.append((*warp([v, y0 + u + g.normal(0, .5)]), .15)) for v in (x0 + 3, x1 - 3) if g.random() < .8]
            if home: continue
            pk = onriver(c, 30) or g.random() < (.10 if r > 300 else 0) or (r < 420 and abs((math.degrees(math.atan2(c[1], c[0])) - park_dir + 180) % 360 - 180) < 28); pads.quads(np.array([[*p, .15] for p in q])[None], 1 if pk else 0); [side.strip(np.array([[*q[a], z_] for z_ in (.0,)] + [[*q[(a + 1) % 4], .0]]), np.array([[*q[a], .15], [*q[(a + 1) % 4], .15]]), 0) for a in range(4)] if r < 900 else None; used += 1
            if r < 900:
                for a in range(4): p0, p1 = q[a], q[(a + 1) % 4]; d_ = (p1 - p0) / np.linalg.norm(p1 - p0); nr_ = np.array([-d_[1], d_[0]]); Z = lambda p, w_, z: np.array([*(p + nr_ * w_), z]); ary.quads(np.array([[Z(p0 + d_ * 3, 1.3, .16), Z(p1 - d_ * 3, 1.3, .16), Z(p1 - d_ * 3, 1.8, .16), Z(p0 + d_ * 3, 1.8, .16)]]), 1); [ary.quads(np.array([[Z(p0 + d_ * 3, w0, .25), Z(p1 - d_ * 3, w0, .25), Z(p1 - d_ * 3, w0 + .16, .25), Z(p0 + d_ * 3, w0 + .16, .25)], [Z(p0 + d_ * 3, w0, .15), Z(p1 - d_ * 3, w0, .15), Z(p1 - d_ * 3, w0, .25), Z(p0 + d_ * 3, w0, .25)], [Z(p0 + d_ * 3, w0 + .16, .25), Z(p1 - d_ * 3, w0 + .16, .25), Z(p1 - d_ * 3, w0 + .16, .15), Z(p0 + d_ * 3, w0 + .16, .15)]]), 0) for w0 in (1.14, 1.8)]
            if r < 5200:                                                                                                    # платаны вдоль улицы и арыка, с пропусками
                for L_, f_ in ((sx, lambda u: (u, 2.6)), (sx, lambda u: (u, sy - 2.6)), (sy, lambda u: (2.6, u)), (sy, lambda u: (sx - 2.6, u))):
                    for u in np.arange(7, L_ - 5, 8. if r < 2600 else 11.):
                        if g.random() < .86: Tf.append((*loc(*(np.array(f_(u + g.normal(0, .5))))), .15))
            if pk:
                n = int(sx * sy / (150 if r < 2500 else 400) * dens); P = np.stack([g.uniform(4, sx - 4, n), g.uniform(4, sy - 4, n)], 1); v = np.sin(P[:, 0] / 23 + r) + np.cos(P[:, 1] / 19); P = P[v > -.35]
                for p in P:
                    w_ = loc(*p)
                    if not abs(w_[0] - RIV(w_[1])) < RW + 9: Tf.append((*w_, .15))
                continue
            B = []; free = lambda u, v, a, b: all(abs(u - U) > (a + A) / 2 + 9 or abs(v - V) > (b + B_) / 2 + 9 for U, V, A, B_ in B)
            def add(u, v, lib, turn=False, sc=1.):
                w_, d_, me = lib; a, b = (d_, w_) if turn else (w_, d_)
                if u - a / 2 < 5 or u + a / 2 > sx - 5 or v - b / 2 < 5 or v + b / 2 > sy - 5 or not free(u, v, a, b): return
                p = loc(u, v); qd = p - cam; al = qd @ lk; ds = math.hypot(*p)
                lt = abs(qd @ np.array([-lk[1], lk[0]]))
                if clear and me['h'] > max(clear, (lt - 95) * .38) and ds < 900 and al > 0 and ds < np.hypot(*cam): return                 # вид на низ башни и парк открыт
                B.append((u, v, a, b)); put(me, (*p, .15), rot + (math.pi / 2 if turn else 0) + (math.pi if g.random() < .5 else 0), (1, 1, g.uniform(.9, 1.1)), 'b')
            t = g.random(); ch = lambda L_: L_[int(g.integers(len(L_)))]
            if r < 1200 and t < .22: [add(g.uniform(20, sx - 20), g.uniform(20, sy - 20), ch(Of), g.random() < .5) for _ in range(5)]
            elif r > 1100 and t < (.5 if r < 2600 else .62): [add(u, v, (90, 60, ch(Mh))) for u in np.arange(52, sx - 40, 100) for v in np.arange(37, sy - 28, 68)]
            elif r > 3600 and t < .5: [add(g.uniform(20, sx - 20), g.uniform(20, sy - 20), ch(Lo), g.random() < .5) for _ in range(10)]
            elif t < .86:                                                                                              # периметр двора
                hi_ = [s for s in S if (True if r < 1500 else s[2]['h'] < 20)]
                for v, tn, L in ((14, 0, sx), (sy - 14, 0, sx), (14, 1, sy), (sx - 14, 1, sy)):
                    u = 8.
                    while u < L - 28:
                        l = ch(hi_)
                        if u + l[0] > L - 6: u += 9; continue
                        add(*((u + l[0] / 2, v) if not tn else (v, u + l[0] / 2)), l, bool(tn)); u += l[0] + g.choice([1.5, 14, 22]) + 9.1 * 0 + 9.2
                if g.random() < .4: add(sx / 2, sy / 2, ch(Lo[2:]))
            elif t < .93: [add(g.uniform(18, sx - 18), g.uniform(18, sy - 18), ch(Pt), g.random() < .5) for _ in range(5)]
            else: [add(sx / 2, v, ch(S), False) for v in np.arange(20, sy - 12, 34)]
            if r < 4500:
                n = int(sx * sy / (105 if r < 1800 else 145) * dens); P = np.stack([g.uniform(8, sx - 8, n), g.uniform(8, sy - 8, n)], 1)
                for u, v in P:
                    if all(abs(u - U) > A / 2 + 2.5 or abs(v - V) > B_ / 2 + 2.5 for U, V, A, B_ in B): Tf.append((*loc(u, v), .15))
                for _ in range(int(3 * dens)):                                                                          # стоянка во дворе
                    u, v = g.uniform(18, sx - 40), g.uniform(18, sy - 20)
                    for e in range(int(g.integers(5, 12))):
                        a = u + e * 2.7
                        if a < sx - 10 and g.random() < .8 and all(abs(a - U) > A / 2 + 3 or abs(v - V) > B_ / 2 + 4 for U, V, A, B_ in B): Ca.append((*loc(a, v), .15, rot + math.pi / 2 + (math.pi if g.random() < .5 else 0)))
    # земля
    t = T('yard'); n1 = t.noise(.035, 5, .6); c = t.mix(t.ramp(n1, .47, .53), (.17, .165, .155), (.075, .095, .030)); c = t.mix(t.ramp(t.noise(.5, 5), .4, .7, 0, .5), c, (.12, .105, .07)); c = t.mix(t.ramp(t.noise(6, 3), .4, .7, 0, .3), c, (.20, .18, .14)); yard = t.out(t.bsdf(c, .9))
    t = T('park'); n1 = t.m('ABSOLUTE', t.m('SUBTRACT', t.noise(.012, 2, .4), .5)); c = t.mix(t.ramp(t.noise(.09, 5), .35, .65), (.060, .090, .022), (.13, .135, .045)); c = t.mix(t.ramp(n1, .006, .010, 1, 0), c, (.32, .29, .24)); c = t.mix(t.ramp(t.noise(5, 4), .4, .7, 0, .35), c, (.05, .065, .02)); park = t.out(t.bsdf(c, .95))
    pads.obj('pads', [yard, park]); road.obj('roads', [m_asphalt()]); 
    if ary.n: ary.obj('aryk', [m_plain('ledge', (.42, .40, .36), .8, var=.2, dirt=.3), m_plain('arykwater', (.03, .035, .028), .05, var=.1)])
    if side.n: side.obj('kerb', [m_plain('kerb', (.38, .37, .35), .8)])
    t = T('steppe'); c = t.mix(t.ramp(t.noise(.0009, 6), .38, .62), (.105, .110, .045), (.060, .085, .028)); c = t.mix(t.ramp(t.noise(.006, 5), .45, .7, 0, .5), c, (.17, .145, .09)); st = t.out(t.bsdf(c, 1.)); a = np.linspace(0, 2 * math.pi, 97)[:, None]; ring = lambda r_, z: np.concatenate([np.cos(a) * r_, np.sin(a) * r_, 0 * a + z], 1); m = MB(); m.strip(ring(.01, 0), ring(min(far, 4300), 0), 0); m.strip(ring(min(far, 4300), 0), ring(45000, -.0), 1); m.obj('ground', [m_asphalt('plain', False), st])
    ry = np.linspace(-9000, 9000, 500); rx = RIV(ry); t = T('water'); n1 = t.n('TexNoise', _Vector=t.vm('MULTIPLY', t.pos(), (.35, .6, 1)), _Scale=1., _Detail=5.); water = t.out(t.bsdf((.012, .022, .022), .06, 0, t.bump(n1, .22), .5)); m = MB(); e = lambda w_, z: np.stack([rx + w_, ry, 0 * ry + z], 1); m.strip(e(-RW, .30), e(RW, .30), 0); [m.strip(e(s * RW, .28), e(s * (RW + 3), 1.2), 1) for s in (1, -1)]; [m.strip(e(s * (RW + 3), 1.2), e(s * (RW + 7), 1.2), 1) for s in (1, -1)]; m.obj('river', [water, m_plain('quay', (.40, .38, .34), .8, var=.2)])
    far_ = [life.tree(10 + 1.6 * (i % 3), 7.6, i, .20, .46, 1700, ['platan', 'linden', 'platan'][i % 3], f'tf{i}') for i in range(5)]; mid = [life.tree(12.5, 8.6, 20 + i, .22, .20, 15000, ['platan', 'linden'][i % 2], f'tm{i}') for i in range(3)]
    Tf = np.array(Tf); la = (Tf[:, 0] + Tf[:, 1]) * .7071; ho = (np.abs(Tf[:, :2]).max(1) < 156) & (np.abs(la) < 11) & (Tf[:, 0] > 0); Tf = Tf[~ho & (np.linalg.norm(Tf[:, :2] - cam, axis=1) > 15)]; dc = np.linalg.norm(Tf[:, :2] - cam, axis=1) if len(Tf) else np.zeros(0); pick = g.integers(0, 60, len(Tf)); sc = g.uniform(.55, 1.2, len(Tf)); ro = g.uniform(0, 6.28, len(Tf)); nr = dc < 420
    for i, me in enumerate(far_): k_ = ~nr & (pick % 5 == i); scatter(me, Tf[k_], ro[k_], sc[k_], f'sf{i}')
    for i, me in enumerate(mid): k_ = nr & (pick % 3 == i); scatter(me, Tf[k_], ro[k_], sc[k_], f'sm{i}')
    Ca = np.array(Ca); Ca = Ca[np.linalg.norm(Ca[:, :2] - cam, axis=1) > 24]; cs = life.cars(); pick = g.integers(0, len(cs), len(Ca))
    for i, me in enumerate(cs): k_ = pick == i; scatter(me, Ca[k_, :3], Ca[k_, 3], 1., f'sc{i}') if k_.any() else None
    print('улицы у участка', [xs[i] for i in range(len(xs)) if abs(xs[i][0]) < 400], [ys[i] for i in range(len(ys)) if abs(ys[i][0]) < 400]); print('город: кварталов', used, 'домов', sum(o.name.startswith('b') for o in bpy.data.objects), 'деревьев', len(Tf), 'машин', len(Ca), flush=True)
