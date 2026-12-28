"""Башня из tower.json: отдельные кассеты со швами, комнаты за стеклом, каркас, пояса, подиум, козырёк."""
from core import *
J = None
def load():
    global J, Cs
    J = json.load(open(f'{WORK}/tower.json')); C = J['cassettes']; Cs = {k: np.array(v) for k, v in C.items()}; Cs['p'] = Cs['p'].reshape(-1, 4, 3).astype(float); return J
R = lambda z: 31 - 13 * (np.asarray(z) / 432.) ** 1.1
phi = lambda z: -45 - 135 * np.asarray(z) / 432.
def skin(a, z):
    """Радиус стены по таблице из geometry.js: угол в градусах, высота"""
    S = np.array(J['skin']); a = np.asarray(a, float) % 360; z = np.clip(np.asarray(z, float) / 2, 0, len(S) - 1.001); i, j = np.floor(a).astype(int), np.floor(z).astype(int); fa, fz = a - i, z - j; g = lambda q, w: S[w, q % 360]
    return (g(i, j) * (1 - fa) + g(i + 1, j) * fa) * (1 - fz) + (g(i, j + 1) * (1 - fa) + g(i + 1, j + 1) * fa) * fz
W = lambda deg, r, z=0.: np.stack(np.broadcast_arrays(np.asarray(r) * np.cos(np.asarray(deg) * D), np.asarray(r) * np.sin(np.asarray(deg) * D), z), -1).astype(float)

def mats(warm=1.):
    M = {}
    M['pearl'] = m_metal('pearl', rgb('#E9ECEE'), .34, var=.035, wave=.0016, metal=.55); M['bronze'] = m_metal('bronze', (.40, .27, .155), .46, var=.13, wave=.0016, metal=.75); M['graph'] = m_metal('graphite', (.055, .06, .067), .45, var=.10, metal=.5); M['belt'] = m_metal('belt', (.082, .086, .094), .45, var=.10, metal=.5)
    M['glass'] = m_glass('glass'); M['spand'] = m_glass('spandrel', .13, (.62, .7, .67)); M['frit'] = m_plain('frit', (.30, .315, .32), .6, var=.05); M['dark'] = m_plain('gasket', (.012, .012, .013), .8, var=.05); M['room'] = m_room(); M['lamp'] = m_emit('lamp'); M['blind'] = m_blind()
    M['white'] = m_plain('white', (.78, .77, .74), .6, var=.05, scale=.6); M['conc'] = m_plain('conc', (.36, .345, .32), .75, var=.22, scale=.8, bump=.003, dirt=.2); M['clear'] = m_clear('clear'); M['steel'] = m_metal('steelpaint', (.70, .71, .71), .4, metal=.1); M['wood'] = m_wood('wood'); M['stone'] = m_stone('stone', polar=(0, 0, 24), tile=(1.2, .6), rough=.24, dirt=.05, vein=.16)
    return M
def m_blind():
    t = T('blind'); z = t.n('SeparateXYZ', t.pos(), out=2); s = t.ramp(t.m('ABSOLUTE', t.m('SUBTRACT', t.m('FRACT', t.m('DIVIDE', z, .05)), .5)), .30, .5, 1., .45); c = t.vm('MULTIPLY', t.attr('col'), t.n('CombineXYZ', s, s, s)); return t.out(t.n('MixShader', .30, t.bsdf(c, .5, emi=t.attr('emi'), emis=1.), t.n('BsdfTranslucent', c)))

# ---------- стена ----------
def facade(M, lamp=.12, night=.45, seed=3, door=True, zr=(0, 500), detail=lambda P: np.zeros(len(P), bool), rooms=True, ar=None, tilt=.0022):
    """zr: какие высоты строить; detail(P): у каких кассет ламели и шторы из настоящей геометрии; lamp: сила комнатного света"""
    g = rng(seed); C = Cs; keep = (C['z1'] > zr[0]) & (C['z0'] < zr[1])
    if ar: aa = np.degrees(np.arctan2(C['p'][:, :, 1].mean(1), C['p'][:, :, 0].mean(1))); keep &= np.abs((aa - ar[0] + 180) % 360 - 180) < ar[1]
    if door: aa = np.degrees(np.arctan2(C['p'][:, :, 1].mean(1), C['p'][:, :, 0].mean(1))); keep &= ~((C['z1'] < 3.1) & (np.abs(aa + 45) < 9.2))
    P = C['p'][keep]; K = {k: v[keep] for k, v in C.items() if k != 'p'}; N = len(P); A, B, Cc, Dd = (P[:, i] for i in range(4)); w = np.linalg.norm(B - A, axis=1); hl, hr = np.linalg.norm(Dd - A, axis=1), np.linalg.norm(Cc - B, axis=1); h = np.maximum((hl + hr) / 2, .05); n = np.cross(B - A, (Dd + Cc - A - B) / 2); n /= np.linalg.norm(n, axis=1)[:, None]
    gold = K['groove'] > .28; belt = K['belt'] > 0; gar = K['gar'] > 0; ang = np.degrees(np.arctan2(P[:, :, 1].mean(1), P[:, :, 0].mean(1))); west = -n[:, 0] > .62; per = np.where(west, 2, 3); solid = (K['j'] % per == per - 1) & ~belt & ~gar & (K['groove'] < .005) & (K['use'] != 5); gl = ~solid & ~belt; low = h < 1.2; rnd = g.random(N).astype(np.float32)
    def pt(ix, u, v, d): s, t = np.broadcast_to(u, len(ix))[:, None] / w[ix][:, None], np.broadcast_to(v, len(ix))[:, None] / h[ix][:, None]; return (A[ix] * (1 - s) + B[ix] * s) * (1 - t) + (Dd[ix] * (1 - s) + Cc[ix] * s) * t + n[ix] * np.broadcast_to(d, len(ix))[:, None]
    m = MB()
    def quad(ix, u0, u1, v0, v1, d, mat, tl=0., **k):
        if not len(ix): return
        dd = lambda: d + (g.random(len(ix)) - .5) * 2 * tl
        uv = np.zeros((len(ix), 4, 2)); uv[:, 1:3, 0] = 1; uv[:, 2:, 1] = 1; m.quads(np.stack([pt(ix, u0, v0, dd()), pt(ix, u1, v0, dd()), pt(ix, u1, v1, dd()), pt(ix, u0, v1, dd())], 1), mat, rnd=k.pop('rnd', rnd[ix]), uv=uv, **k)
    def panel(ix, u0, u1, v0, v1, db, df, b, mat, **k):
        if not len(ix): return
        quad(ix, u0 + b, u1 - b, v0 + b, v1 - b, df, mat, **k); e = df - b; q = lambda a: np.stack(a, 1); r = rnd[ix]
        F, E, G_ = [pt(ix, u, v, df) for u, v in ((u0 + b, v0 + b), (u1 - b, v0 + b), (u1 - b, v1 - b), (u0 + b, v1 - b))], [pt(ix, u, v, e) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))], [pt(ix, u, v, db) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        for i in range(4): j = (i + 1) % 4; m.quads(q([E[i], E[j], F[j], F[i]]), mat, rnd=r); m.quads(q([G_[i], G_[j], E[j], E[i]]), mat, rnd=r)
    I = lambda c: np.nonzero(c)[0]; al = np.arange(N); g0 = .011
    # швы: тёмная прокладка позади стыка
    for u0, u1, v0, v1 in ((0 * w, 0 * w + .03, 0 * h, h), (w - .03, w, 0 * h, h), (0 * w, w, 0 * h, 0 * h + .03), (0 * w, w, h - .03, h)): quad(al, u0, u1, v0, v1, -.045, 3)
    # глухие кассеты: лист с фаской; снизу отдельная планка у перекрытия
    i = I(solid & ~low); panel(i, 0 * w[i] + g0, w[i] - g0, .10, h[i] - g0, -.05, .003, .005, 0, tl=.0015); panel(i, 0 * w[i] + g0, w[i] - g0, 0 * w[i] + g0, .088, -.05, 0., .004, 0)
    i = I(low & ~belt); panel(i, 0 * w[i] + g0, w[i] - g0, 0 * w[i] + g0, h[i] - g0, -.05, .003, .004, 0)
    # стеклянные: стойки, низ, верх (перекрытие), стекло глубже рамы
    for gd in (0, 1):
        i = I(gl & ~low & (gold == bool(gd))); fw, pr, mt = (.105, .075, 1) if gd else (.055, .004, 0); top = np.where(gar[i] | (K['use'][i] == 5) | (K['sub'][i] < K['nsub'][i] - 1), .07, np.minimum(.66, h[i] * .25)); wi, hi, z = w[i], h[i], 0 * w[i]; gd_ = -.05 if gd else -.022
        if not len(i): continue
        panel(i, z + g0, z + fw, z + g0, hi - g0, -.09, pr, .008, mt); panel(i, wi - fw, wi - g0, z + g0, hi - g0, -.09, pr, .008, mt); panel(i, z + fw, wi - fw, z + g0, z + .10, -.09, pr * .3, .005, mt); panel(i, z + fw, wi - fw, hi - .06, hi - g0, -.09, pr * .3, .005, mt)
        sp = top > .1; q = i[sp]; tq = top[sp]
        if gd: panel(q, z[sp] + fw, wi[sp] - fw, hi[sp] - tq, hi[sp] - .062, -.09, -.012, .006, mt, tl=.001)
        else: panel(q, z[sp] + fw, wi[sp] - fw, hi[sp] - tq, hi[sp] - tq + .045, -.09, pr, .005, mt); quad(q, z[sp] + fw, wi[sp] - fw, hi[sp] - tq + .045, hi[sp] - .06, gd_, 5, tl=tilt * .6); quad(q, z[sp] + .02, wi[sp] - .02, hi[sp] - tq + .01, hi[sp] - .02, -.12, 6)
        quad(i, z + fw - .01, wi - fw + .01, z + .09, hi - top + .01, gd_, 4, tl=tilt)
    # пояса: рама и наклонные ламели
    for gd in (0, 1):
        i = I(belt & (gold == bool(gd))); mt = 1 if gd else 2
        if not len(i): continue
        z = 0 * w[i]; wi, hi = w[i], h[i]; panel(i, z + g0, z + .07, z + g0, hi - g0, -.14, .03 if gd else .004, .006, mt); panel(i, wi - .07, wi - g0, z + g0, hi - g0, -.14, .03 if gd else .004, .006, mt); quad(i, z, wi, z, hi, -.45, 3); nb = 11
        for k in range(nb): v = hi * (k + .5) / nb; L = [pt(i, z + .07, v - .10, z - .005), pt(i, wi - .07, v - .10, z - .005), pt(i, wi - .07, v + .055, z - .13), pt(i, z + .07, v + .055, z - .13)]; m.quads(np.stack(L, 1), mt, rnd=rnd[i]); m.quads(np.stack([L[0] - [0, 0, .012], L[1] - [0, 0, .012], L[1], L[0]], 1), mt, rnd=rnd[i])
    # решётка борозды: рёбра на стойках и полки (reports/9-groove-shade.py)
    i = I(K['lat0'] > .02)
    if len(i):
        d = K['lat0'][i]; z = 0 * w[i]; hi = h[i]; q = lambda a: np.stack(a, 1); r = rnd[i]; t = .025
        for a, b in ((-t, 0), (t, 1)): m.quads(q([pt(i, z + a, z, z + .01), pt(i, z + a, z, d), pt(i, z + a, hi, d), pt(i, z + a, hi, z + .01)][::1 if b else -1]), 1, rnd=r)
        m.quads(q([pt(i, z - t, z, d), pt(i, z + t, z, d), pt(i, z + t, hi, d), pt(i, z - t, hi, d)]), 1, rnd=r)
    i = I((K['lat0'] > .02) & (K['lat1'] > .02)); sh = K['shelf'][i]; one = sh == 1; ns = np.where(one, (K['sub'][i] == K['nsub'][i] - 1) * 1, np.round(sh / K['nsub'][i])).astype(int)
    for k in range(ns.max() if len(i) else 0):
        x = i[ns > k]; n_ = ns[ns > k]; v = h[x] * np.where(n_ == 1, .95, (k + .5) / n_); z = 0 * w[x]; a, b, wi, r = K['lat0'][x] * .97, K['lat1'][x] * .97, w[x], rnd[x]; q = lambda a: np.stack(a, 1); e = .03
        for s0 in np.arange(4) / 4:                                                                    # полка из четырёх прутков, просвет 30 %: меньше льда (решение суда)
            a0, a1, b0, b1 = a * (s0 + .04) + .01, a * (s0 + .215) + .01, b * (s0 + .04) + .01, b * (s0 + .215) + .01
            m.quads(q([pt(x, z, v, a1), pt(x, wi, v, b1), pt(x, wi, v, b0), pt(x, z, v, a0)]), 1, rnd=r); m.quads(q([pt(x, z, v - e, a0), pt(x, wi, v - e, b0), pt(x, wi, v - e, b1), pt(x, z, v - e, a1)]), 1, rnd=r); m.quads(q([pt(x, z, v - e, a1), pt(x, wi, v - e, b1), pt(x, wi, v, b1), pt(x, z, v, a1)]), 1, rnd=r)
    m.obj('facade', [M[k] for k in ('pearl', 'bronze', 'belt', 'dark', 'glass', 'spand', 'frit')])
    if not rooms: return
    # ---------- комнаты ----------
    q = MB(); lm = MB(); bl = MB(); det = detail(P); floors = J['floors']; byrow = {}
    for ix in range(N): byrow.setdefault((K['row'][ix]), []).append(ix)
    for row, ids in byrow.items():
        if row >= 95: continue
        f = floors[row]; use = f['use']; ids = np.array(ids)
        if f['belt']: continue
        z0, z1 = f['z'] + .02, f['z'] + f['h'] - (.68 if f['h'] < 5 else .9); fz = f['z']; js = K['j'][ids]; inside = ~gar[ids]; J1 = sorted(set(js[inside].tolist()))
        if not J1: continue
        lo, hi_ = {'hot': (3, 5), 'res': (3, 7), 'off': (8, 22), 'pub': (10, 24)}[use]; k = int(g.integers(0, 5)); st = J1[0]; J1s = set(J1); cur = 0
        while cur < 156:
            m_ = int(g.integers(lo, hi_)); js_ = [j for j in range(cur, min(156, cur + m_)) if j in J1s]; cur += m_
            if not js_: continue
            a = np.arange(js_[0], js_[-1] + 2) / 156 * 360; ro = skin(a, fz + 1.5) - .30; rb = max(f['core'] + (2.2 if use in ('hot', 'res') else .1), 0); rb = np.minimum(rb, ro - 1.5) * np.ones(len(a)); on = g.random() < night * dict(hot=.8, res=.8, off=1.25, pub=1.5)[use]; lv = lamp * g.uniform(.45, 1.5) * (1 if on else .012); ct = np.array([1., .66, .36] if use != 'off' or g.random() < .3 else [1., .86, .68]); E = ct * lv / 3.14
            wall = np.array([(.74, .71, .65), (.66, .62, .55), (.55, .56, .55), (.42, .34, .27), (.70, .70, .68), (.30, .36, .37)][g.integers(0, 6)]); fl = np.array([(.30, .19, .11), (.42, .29, .17), (.20, .19, .185), (.45, .42, .37)][g.integers(0, 4)] if use != 'off' else (.17, .175, .185)); ce = np.array((.78, .77, .74))
            so, si, to, ti = W(a, ro, z0), W(a, rb, z0), W(a, ro, z1), W(a, rb, z1); q.quads(np.stack([si[:-1], so[:-1], so[1:], si[1:]], 1), 0, col=fl, emi=fl * E * .9); q.quads(np.stack([ti[:-1], ti[1:], to[1:], to[:-1]], 1), 0, col=ce, emi=ce * E * .55); q.quads(np.stack([si[:-1], si[1:], ti[1:], ti[:-1]], 1), 0, col=wall, emi=wall * E * .9)
            for e in (0, -1): q.quads(np.stack([si[e], so[e], to[e], ti[e]])[None], 0, col=wall, emi=wall * E * .8)
            dp, wd = float(ro.mean() - rb.mean()), float(np.linalg.norm(so[0] - so[-1])); am, dA = a.mean(), wd / 2 / float(ro.mean()) / D * .9
            nf = {'hot': 5, 'res': 7, 'off': int(wd * 1.1), 'pub': int(wd * .6)}[use]                                    # мебель: коробки человеческих размеров с фаской
            fa = am + g.uniform(-dA, dA, nf); fa = np.clip(fa, a[0] + .8, a[-1] - .8) if a[-1] - a[0] > 2 else fa * 0 + am; frr = np.interp(fa, a, ro) - 1.3 - g.random(nf) ** 1.5 * min(dp - 1.6, 7); hh = g.choice([.42, .74, .75, .9, 1.7], nf, p=[.3, .3, .2, .1, .1]); sz = np.stack([g.uniform(.5, 1.1, nf), g.uniform(.6, 2.0, nf), hh], 1); fc = np.array([(.35, .22, .13), (.55, .52, .46), (.12, .13, .14), (.62, .60, .55), (.30, .12, .09), (.20, .26, .30)])[g.integers(0, 6, nf)]; q.box(W(fa, frr, z0 + hh / 2), sz, fa * D, 0, .02, col=fc, emi=fc * E * .7)
            nl = max(1, int(wd * dp / (7 if use == 'off' else 9))) if on else 0                                          # светильники
            if nl:
                la, lr = am + g.uniform(-dA, dA, nl), ro.mean() - .8 - g.random(nl) * max(.5, dp - 1.5)
                if use == 'off': lr = ro.mean() - 1.2 - np.arange(nl) % 4 * 2.; la = am - dA + 2 * dA * (np.arange(nl) + .5) / nl
                s0 = (np.array([.12, 1.2, .02]) if use == 'off' else np.array([.13, .13, .02])); lr = np.minimum(lr, np.interp(la, a, ro) - .5); lm.box(W(la, np.maximum(lr, rb.mean() + .3), z1 - .015), s0, la * D, 0, emi=ct * lamp * (28 if use == 'off' else 70))
                if use in ('hot', 'res') and g.random() < .6: aa = am + g.uniform(-dA, dA); rr = float(np.interp(aa, a, ro)) - g.uniform(.9, 3); lm.box(W(aa, rr, z0 + 1.35), (.28, .28, .26), 0, 0, emi=ct * [1, .85, .7] * lamp * 7)
            # шторы и жалюзи: согласованы в пределах комнаты
            idr = ids[np.isin(js, js_) & gl[ids]]
            if not len(idr): continue
            mode = g.random(); cc = np.array([(.72, .70, .65), (.62, .58, .50), (.50, .52, .53), (.80, .79, .77)][g.integers(0, 4)]); base = g.uniform(.15, 1.); top = np.where(K['sub'][idr] < K['nsub'][idr] - 1, .02, .66)
            if use in ('hot', 'res') and mode < .55:                                                                       # шторы складками по краям комнаты
                for e in (idr[:max(1, int(len(idr) * g.uniform(.1, .5)))], idr[len(idr) - max(1, int(len(idr) * g.uniform(.05, .4))):]):
                    ns = 14 if det[e].any() else 3; u = np.linspace(0, 1, ns + 1)
                    for s in range(ns): dA_, dB_ = -.38 + .045 * math.sin(s * 2.4 + base * 9), -.38 + .045 * math.sin((s + 1) * 2.4 + base * 9); we, he = w[e], h[e]; L = np.stack([pt(e, we * u[s], .05, dA_), pt(e, we * u[s + 1], .05, dB_), pt(e, we * u[s + 1], he - .6, dB_), pt(e, we * u[s], he - .6, dA_)], 1); bl.quads(L, 1, col=cc, emi=cc * E * .8)
            elif mode < (.80 if use != 'pub' else .3):
                dr = np.clip(base + g.normal(0, .05 if g.random() < .7 else .3, len(idr)), 0, 1); ok = dr > .06; e = idr[ok]; dr, tp = dr[ok], top[ok]; H = h[e] - tp - .1; de = det[e]
                if (~de).any(): c = e[~de]; L = np.stack([pt(c, .07, h[c] - tp[~de] - H[~de] * dr[~de], -.12), pt(c, w[c] - .07, h[c] - tp[~de] - H[~de] * dr[~de], -.12), pt(c, w[c] - .07, h[c] - tp[~de], -.12), pt(c, .07, h[c] - tp[~de], -.12)], 1); bl.quads(L, 0, col=(.60, .60, .585), emi=np.array((.6, .6, .58)) * E * .5)
                for c, tpp, Hh, dd in zip(e[de], tp[de], H[de], dr[de]):
                    v = np.arange(h[c] - tpp - Hh * dd, h[c] - tpp, .045); ii = np.full(len(v), c); ti_ = g.uniform(.25, 1.1); a0, b0 = .024 * math.cos(ti_), .024 * math.sin(ti_); bl.quads(np.stack([pt(ii, .06, v - b0, -.12 + a0), pt(ii, w[c] - .06, v - b0, -.12 + a0), pt(ii, w[c] - .06, v + b0, -.12 - a0), pt(ii, .06, v + b0, -.12 - a0)], 1), 1, col=(.66, .66, .645), emi=np.array((.6, .6, .58)) * E * .4)
    q.obj('rooms', [M['room']])
    if lm.n: lm.obj('lamps', [M['lamp']])
    if bl.n: bl.obj('blinds', [M['blind'], m_cloth()])
def m_cloth(): t = T('cloth'); c = t.attr('col'); return t.out(t.n('MixShader', .35, t.bsdf(c, .85, emi=t.attr('emi'), emis=1.), t.n('BsdfTranslucent', c)))

# ---------- кости ----------
def bones(M, zr=(0, 450), slabs=True, braces=True, cols=True, core=True):
    S = J['struct']; ok = lambda s: s['b'][2] > zr[0] and s['a'][2] < zr[1]
    if slabs:
        m = MB(); a = np.arange(360.); hole = J['floors']
        for s, f in zip(J['slabs'], J['floors'] + [None]):
            if not zr[0] - 1 < s['z'] < zr[1] + 1: continue
            r = np.array(s['r']); rc = min(9., r.min()) * np.ones(360); z = s['z']; m.strip(W(a, rc, z), W(a, r, z), 0, True); m.strip(W(a, r, z - .35), W(a, rc, z - .35), 0, True); m.strip(W(a, r, z - .35), W(a, r, z), 0, True)
        m.obj('slabs', [M['white']])
    m = MB()
    if cols:
        for c in S['columns']:
            for s in c['segs']:
                if ok(s): m.tube(s['a'], s['b'], s['r'], 40, 0)
        P = [s for c in S['posts'] for s in c['segs'] if ok(s)]
        if P: m.tube([s['a'] for s in P], [s['b'] for s in P], [s['r'] for s in P], 20, 1)
    if braces:
        B = [s for s in S['braces'] if ok(s)]
        if B: m.tube([s['a'] for s in B], [s['b'] for s in B], [s['r'] for s in B], 8, 1)
    if m.n: m.obj('frame', [M['white'], M['steel']], smooth=40)
    if core:
        m = MB(); a = np.linspace(0, 360, 121)
        for k in S['core']:
            if k['z1'] > zr[0] and k['z0'] < zr[1]: o = np.array([k['cx'], k['cy'], 0]); m.strip(W(a, k['r'], k['z0']) + o, W(a, k['r'], k['z1']) + o)
        m.obj('core', [M['stone_v'] if 'stone_v' in M else M['white']], smooth=40)
def cap(M, pane=True):
    """Стекло среза: отдельные листы между переплётами из extras.js"""
    X = J['extras']; B = [np.array(b['l']) for b in X['bars']]; b = [q for q in B if q[:, 2].min() > 383 and len(q) > 300][0]; rim = [q for q in B if q[:, 2].min() > 383 and len(q) < 300][0]; m = MB(); m.tube(b[:, :3], b[:, 3:6], b[:, 6] * .55, 8, 0); m.tube(rim[:, :3], rim[:, 3:6], rim[:, 6] * .6, 10, 1); m.obj('capbars', [M['pearl'], M['bronze']], smooth=40)
    if not pane: return
    cr = b[(np.abs(b[:, 0] - b[:, 3]) < 1e-6) & (b[:, 6] > .09)]; cr = cr[np.argsort(cr[:, 0])]; m = MB(); g = rng(5)
    for p, q in zip(cr[:-1], cr[1:]):
        ys = np.unique(np.clip(np.concatenate([np.arange(-15, 16, 3.), [-30, 30]]), -30, 30))
        for y0, y1 in zip(ys[:-1], ys[1:]):
            f = lambda c, y: np.array([c[0], np.clip(y, -abs(c[1]), abs(c[1])), c[2]]); Q = np.stack([f(p, y1), f(p, y0), f(q, y0), f(q, y1)])
            if np.ptp(Q[:, 1]) > .1: m.quads(Q[None], 0, rnd=g.random())
    m.obj('capglass', [M['clear']])
    # тень среза выше 404 м, где людей нет: гладкие ламели над стеклом, 3 на переплёт, закрывают 80 % (суд, дело о вершине)
    m = MB(); up = np.array([-.83, 0, .56]) * .10
    for p, q in zip(cr[:-1], cr[1:]):
        if min(p[2], q[2]) < 404: continue
        for k in range(3):
            f = lambda t, s_: np.array([p[0] + (q[0] - p[0]) * t, s_ * (abs(p[1]) + (abs(q[1]) - abs(p[1])) * t), p[2] + (q[2] - p[2]) * t]) + up; a, b = (k + .1) / 3, (k + .9) / 3
            for s0, s1 in zip(np.linspace(-1, 1, 7)[:-1], np.linspace(-1, 1, 7)[1:]): m.quads(np.stack([f(a, s1 - .004), f(a, s0 + .004), f(b, s0 + .004), f(b, s1 - .004)])[None], 0, rnd=g.random())
    m.obj('capshade', [M['pearl']])

# ---------- низ ----------
def podium(M, lamp=.3):
    X = J['extras']; B = X['bars']; a = np.arange(-5., 275.1, 2.); top = lambda d, r: 12 - 6 * (r * np.cos(d * D) - r * np.sin(d * D)) / 62.2; g = rng(9); m = MB(); em = MB()
    ribs = np.array(B[1]['l']); m.tube(ribs[:, :3], ribs[:, 3:6], ribs[:, 6], 12, 0); st = np.array(B[2]['l']); m.tube(st[:, :3], st[:, 3:6], st[:, 6], 8, 0)
    for r, s in ((43.9, 1), (36.1, -1)):                                                                                   # витрины: стекло, импосты, фриз
        for i in range(len(a) - 1):
            e = a[i:i + 2]; z1 = top(e, r) - .7; k = [W(e[0], r, .12), W(e[1], r, .12), W(e[1], r, z1[1]), W(e[0], r, z1[0])]; zs = [.12, 3.0, *np.arange(6., z1.min() - .8, 3.), None]
            for u, v in zip(zs[:-1], zs[1:]): lo = W(e, r, u); hi = W(e, r, v if v else z1); m.quads(np.stack([lo[0], lo[1], hi[1], hi[0]])[None], 1, rnd=g.random()); m.tube(lo[0], lo[1], .045, 6, 2)
        m.strip(W(a, r + .05 * s, top(a, r) - .75), W(a, r + .05 * s, top(a, r) + .15), 0, rnd=.5); m.tube(W(a, r, .05), W(a, r, top(a, r) - .7), .05, 6, 2)
    m.strip(W(a, 36.1, top(a, 36) + .15), W(a, 44, top(a, 44) + .15), 3); zz = 3.6 * np.ones(len(a)); m.strip(W(a, 36.2, zz), W(a, 43.7, zz), 4); m.strip(W(a, 43.7, zz + .4), W(a, 36.2, zz + .4), 4); m.strip(W(a, 36.2, top(a, 36) - .7), W(a, 43.7, top(a, 44) - .7), 4)
    r2 = MB(); i = 0
    while i < len(a) - 3:                                                                                                  # лавки: задняя стена, перегородки, товар, лампы
        k = int(g.integers(2, 5)); e = a[i:min(len(a), i + k + 1)]; i += k; E = np.array([1, .70, .42]) * lamp * g.uniform(.5, 1.5) / 3.14; c = np.array([(.62, .58, .5), (.35, .22, .14), (.5, .52, .5), (.16, .17, .18), (.6, .4, .25)][g.integers(0, 5)]); r2.strip(W(e, 39.6, .1), W(e, 39.6, 3.6), col=c, emi=c * E); r2.strip(W(e, 39.6, 4.), W(e, 39.6, top(e, 40) - .8), col=c, emi=c * E * .8); r2.strip(W(e, 36.4, .11), W(e, 43.8, .11), col=(.4, .36, .3), emi=np.array((.4, .36, .3)) * E); r2.strip(W(e, 36.4, 4.02), W(e, 43.8, 4.02), col=(.4, .36, .3), emi=np.array((.4, .36, .3)) * E)
        for zz0, zz1 in ((.1, 3.6), (4., top(e[0], 41) - .8)): r2.quads(np.stack([W(e[0], 39.6, zz0), W(e[0], 43.7, zz0), W(e[0], 43.7, zz1), W(e[0], 39.6, zz1)])[None], 0, col=c, emi=c * E * .9)
        n = 26; ea, er, hh = g.uniform(e[0], e[-1], n), g.choice([39.9, 41.2, 42.6], n), g.uniform(.3, 1.6, n); q = g.random((n, 3)) * .5 + .08; r2.box(W(ea, er, .1 + hh / 2), np.stack([g.uniform(.3, .6, n), g.uniform(.3, 1.4, n), hh], 1), ea * D, 0, .015, col=q, emi=q * E); n = 10; ea = g.uniform(e[0], e[-1], n); em.tube(W(ea, 41.5, 3.35), W(ea, 41.5, 3.55), .09, 8, 0, emi=E * 60); em.tube(W(ea, 42.8, 3.0), W(ea, 42.8, 3.25), .14, 10, 0, emi=E * 22)
    r2.obj('shops', [M['room']]); em.obj('shoplamps', [M['lamp']])
    for s in (6, 7, 8):                                                                                                     # стеклянная крыша улицы и торцы
        v = np.array(X['mesh'][s]['v']).reshape(-1, 3); m.quads(np.stack([v[0:-2:2], v[2::2], v[3::2], v[1:-2:2]], 1), 5, rnd=g.random(len(v) // 2 - 1))
    for e0 in (-5., 275.):                                                                                                  # торцы подиума: жемчужные листы со швами
        s = 1 if e0 < 0 else -1
        for i in range(8):
            r0, r1 = 36 + i + .01, 37 + i - .01; z0 = .12
            while z0 < top(e0, r0 + .5) - .2: z1 = min(z0 + 2.4, float(top(e0, r0 + .5)) + .1); c = W(e0, (r0 + r1) / 2, (z0 + z1) / 2); m.box(c, (r1 - r0, .06, z1 - z0 - .02), e0 * D, 0, .006, rnd=g.random()); z0 = z1
        m.strip(W(np.array([e0, e0]), np.array([36., 44.]), .1), W(np.array([e0, e0]), np.array([36., 44.]), top(e0, np.array([36., 44.])) - .1), 2)
    m.obj('podium', [M['pearl'], M['clear'], M['graph'], M['green'] if 'green' in M else M['frit'], M['white'], M['clear']], smooth=0)
def canopy(M):
    """Козырёк главного входа: бронза, фаска, тонкая кромка, рёбра снизу, врезные светильники"""
    m = MB(); r = -45 * D; e = np.array([math.cos(r), math.sin(r), 0]); t = np.array([-e[1], e[0], 0]); c = e * 29.5; m.box(c + [0, 0, 6.93], (17, 14, .18), r, 0, .03); m.box(c + [0, 0, 6.76], (16.5, 13.5, .16), r, 0, .02); L = np.arange(-8, 8.1, .5); m.box(c + e * L[:, None] + [0, 0, 6.62], (.05, 13.3, .14), r, 0, .008)
    for s in (-6, 6): p = e * 35.5 + t * s; m.tube(p, p + [0, 0, 6.6], .22, 32, 1); m.tube(p, p + [0, 0, .04], .32, 32, 0)
    m.obj('canopy', [M['bronze'], M['pearl']], smooth=40); q = MB(); X_, Y_ = np.meshgrid(np.arange(-7.25, 7.5, 2), np.arange(-5, 5.1, 2.5)); q.tube(c + e * X_.ravel()[:, None] + t * Y_.ravel()[:, None] + [0, 0, 6.60], c + e * X_.ravel()[:, None] + t * Y_.ravel()[:, None] + [0, 0, 6.66], .07, 12, 0, emi=np.array([1, .72, .42]) * 30.); q.obj('canlamps', [M['lamp']])
