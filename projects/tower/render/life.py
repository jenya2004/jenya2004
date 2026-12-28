"""Люди, деревья, трава, машины: всё из геометрии, без чужих моделей и картинок."""
from core import *
# ---------- люди: гладкое объединение капсул -> сетка ----------
def person(seed, pose='stand', style=None, vox=.014):
    """x вперёд, y влево. Части: 0 кожа, 1 верх, 2 низ, 3 обувь, 4 волосы, 5 сумка"""
    f = f'{WORK}/cache/p{seed}_{pose}_{style}_{vox}d.npz'
    if os.path.exists(f): z = np.load(f); return z['V'], z['F'], z['part'], z['zz']
    from skimage.measure import marching_cubes
    g = rng(seed); style = style or ['jacket', 'coat', 'dress', 'shirt'][seed % 4]; fem = style == 'dress' or g.random() < .45; H = 1.0; hip = np.array([0, 0, .93]); sit = pose == 'sit'
    if sit: hip = np.array([0., 0, .52])
    lean = g.uniform(-.02, .06) + (.05 if pose == 'walk' else 0) - (.12 if sit else 0); neck = hip + [lean * 1.2 + (.0), g.uniform(-.015, .015), .53]; sw = .165 if fem else .19; hw = .088; pr = []
    c = lambda a, b, r0, r1, part, sy=1., k=.035: pr.append((np.array(a, float), np.array(b, float), r0, r1, part, sy, k))
    ph = g.uniform(.6, 1.) * (1 if seed % 2 else -1); S = .36 * ph if pose == 'walk' else 0.; yaw = g.uniform(-.5, .5)
    for s in (1, -1):
        h = hip + [0, s * hw, -.02]; fr = S * s
        if sit: kn = h + [.42, s * g.uniform(.0, .10), .02]; an = kn + [g.uniform(-.10, .14), 0, -.43]
        else:
            kn = h + [math.sin(fr) * .43 + (.03 if pose == 'walk' else g.uniform(0, .03)), s * g.uniform(0, .04), -math.cos(fr) * .43]; back = max(0, -fr); an = kn + [math.sin(fr - back * 1.5) * .42, s * .01, -math.cos(fr - back * 1.5) * .42]; an[2] = max(an[2], .075)
        c(h, kn, .088, .062, 2); c(kn, an, .060, .044 if style != 'jacket' else .055, 2 if style != 'dress' else 0); toe = an + [.15, s * .025, -.035 - (.0 if fr >= 0 else .02)]; c(an + [-.035, 0, -.035], toe, .042, .032, 3, 1.25, .015)
        sh = neck + [-.01, s * sw, -.055]; bend = g.uniform(.15, .5); aw = -S * s * 1.1
        mode = pose if pose in ('phone', 'cup') and s == 1 else ('sit' if sit else 'free'); el = sh + [math.sin(aw) * .27 - .02, s * g.uniform(.03, .09), -.27]; wr = el + [math.sin(aw + bend) * .25, -s * .02, -math.cos(aw + bend) * .25]
        if mode == 'phone': el = sh + [.05, .05, -.26]; wr = el + [.20, -.10, .13]
        if mode == 'cup': el = sh + [.03, .06, -.27]; wr = el + [.22, -.04, .03]
        if mode == 'sit': el = sh + [.10, s * .05, -.25]; wr = el + [.22, -s * .06, -.05]
        c(sh, el, .055, .043, 1, 1., .03); c(el, wr, .043, .034, 1, 1., .015); c(wr, wr + (wr - el) * .30, .032, .022, 0, 1., .01)
    c(hip + [0, -.05, .0], hip + [0, .05, 0], .115, .115, 2 if style in ('jacket', 'shirt') else 1, 1.); wst = hip + [lean * .5, 0, .20]
    c(hip + [0, 0, .03], wst, .135 if not fem else .13, .118 if not fem else .10, 1, 1.35); c(wst, neck + [-.01, 0, -.12], .12 if not fem else .105, .135 if not fem else .118, 1, 1.45); c(neck + [-.01, -sw * .72, -.055], neck + [-.01, sw * .72, -.055], .062, .062, 1, 1.)
    if style in ('coat', 'dress') and not sit: c(hip + [0, 0, .12], hip + [0, 0, -.42], .125, .152 if style == 'dress' else .146, 1, 1.22, .02)
    c(neck + [0, 0, -.05], neck + [.02, 0, .07], .052, .050, 0, 1., .012); hd = neck + [.035, 0, .165]; c(hd + [0, 0, -.035], hd + [.0, 0, .025], .076, .086, 0, .92, .015); hx = lambda x, y, z: hd + [x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw), z]; c(hx(.085, 0, -.03), hx(.098, 0, -.035), .012, .010, 0, 1., .012)
    c(hx(-.030, 0, .012), hx(-.018, 0, .050), .096, .096, 4, .95, .004)
    if fem: c(hx(-.045, 0, .02), hx(-.075, 0, -.17), .075, .045, 4, 1.15, .01)
    if seed % 5 == 1: c(neck + [-.17, 0, -.13], neck + [-.19, 0, -.36], .10, .115, 5, 1.3, .01)
    elif seed % 5 == 3 and not sit: c(hip + [.02, -.27, -.12], hip + [.04, -.27, -.30], .05, .075, 5, .6, .008)
    lo, hi = np.array([-.62, -.50, -.02]), np.array([.72, .50, 1.86 if not sit else 1.45]); G_ = [np.arange(a, b, vox) for a, b in zip(lo, hi)]; X = np.stack(np.meshgrid(*G_, indexing='ij'), -1).astype(np.float32); d = np.full(X.shape[:3], 9., np.float32); best = d.copy(); part = np.zeros(X.shape[:3], np.int8)
    for a, b, r0, r1, p, sy, k in pr:
        q = X - a.astype(np.float32); e = (b - a).astype(np.float32); q[..., 1] /= sy; e = e.copy(); e[1] /= sy; t = np.clip((q @ e) / (e @ e + 1e-9), 0, 1); di = np.sqrt(((q - t[..., None] * e) ** 2).sum(-1)) - (r0 + (r1 - r0) * t); w = di < best; part[w] = p; best = np.minimum(best, di); h = np.clip(.5 + .5 * (d - di) / k, 0, 1); d = d * (1 - h) + di * h - k * h * (1 - h)
    # складки одежды
    fold = .0028 * np.sin(X[..., 2] * 34 + 8 * np.sin(X[..., 1] * 9 + seed) + 7 * np.sin(X[..., 0] * 11 + X[..., 2] * 5)) * np.isin(part, (1, 2)); V, F, _, _ = marching_cubes(d + fold, 0, spacing=(vox,) * 3); V = V + lo; ix = np.clip(((V - lo) / vox).round().astype(int), 0, np.array(d.shape) - 1); pv = part[ix[:, 0], ix[:, 1], ix[:, 2]]; V[:, 2] -= V[:, 2].min(); F = F[:, ::-1]
    os.makedirs(f'{WORK}/cache', exist_ok=True); pf = np.array([np.bincount(pv[t], minlength=6).argmax() for t in F]); np.savez(f, V=V, F=F, part=pf, zz=V[:, 2]); return V, F, pf, V[:, 2]
PM = None
def people_lib(poses, n=10, seed=0, vox=.014):
    """Готовит n сеток с разной позой, одеждой и цветом кожи"""
    global PM
    t = T('people'); c = t.attr('col'); f = t.ramp(t.noise(9, 4), .3, .7, .85, 1.1); PM = t.out(t.bsdf(t.vm('MULTIPLY', c, t.n('CombineXYZ', f, f, f)), t.attr('rnd', 2), 0, t.bump(t.noise(140, 2), .002), .3)); g = rng(seed + 50); out = []
    top = [(.025, .028, .035), (.045, .06, .10), (.13, .10, .07), (.10, .10, .105), (.46, .46, .46), (.20, .035, .03), (.09, .115, .075), (.16, .17, .19), (.02, .02, .022), (.42, .44, .47)]; bot = [(.02, .025, .04), (.03, .03, .032), (.20, .17, .13), (.045, .06, .10), (.10, .10, .11)]; sk = [(.52, .33, .23), (.42, .26, .17), (.60, .41, .30), (.30, .17, .10)]; ha = [(.012, .009, .007), (.018, .013, .010), (.035, .022, .014), (.22, .21, .20)]
    for i in range(n):
        V, F, p, _ = person(seed + i, poses[i % len(poses)], vox=vox); C = np.array([sk[g.integers(4)], top[g.integers(10)], bot[g.integers(5)], [(.03, .028, .026), (.5, .5, .48)][g.integers(2)], ha[g.choice(4, p=[.4, .3, .2, .1])], (.08, .05, .03)]); r = np.array([.5, .85, .85, .5, .55, .5]); out.append(mesh_obj(f'man{i}', V, F, [PM], None, dict(col=C[p], rnd=r[p]), smooth=180, link=False))
    return out
def place_people(lib, P, rot, seed=1):
    g = rng(seed)
    for i, (p, r) in enumerate(zip(P, rot)): put(lib[int(g.integers(len(lib)))], p, r, g.uniform(.93, 1.06), 'man')

# ---------- деревья ----------
def tree(h=9., crown=4.5, seed=0, trunk=.30, leaf=.075, nleaf=26000, kind='linden', name='tree', mats=None):
    """Ствол, ветви трёх порядков, листья из двух согнутых половин. Начало кроны: доля высоты trunk"""
    g = rng(seed); segs, tips = [], []; r0 = h * .017 + .03; olive = kind == 'olive'
    def branch(p, d, L, r, lvl, n):
        q = [p]; rr = [r]; st = L / n
        for i in range(n):
            d = d + g.normal(0, (.10 if lvl else (.16 if olive else .035)), 3) * (1 + lvl * .5); d[2] += (.10 if lvl else 0) - (.03 if kind == 'birch' and lvl > 1 else 0); d /= np.linalg.norm(d); p = p + d * st; q.append(p); rr.append(r * (1 - (i + 1) / n * (.75 if lvl else .7)))
        for i in range(n): segs.append((q[i], q[i + 1], rr[i], rr[i + 1], lvl))
        return q, rr
    q, rr = branch(np.zeros(3), np.array([.0, 0, 1.]), h * .93, r0, 0, 12); q = np.array(q); nb = 22 if not olive else 15
    for i in range(nb):
        t = trunk + (1 - trunk) * (i + g.random() * .6) / nb; k = t * 12; j = min(11, int(k)); p = q[j] + (q[j + 1] - q[j]) * (k - j); s = (t - trunk) / (1 - trunk); env = {'linden': math.sqrt(max(.05, 1 - (1.45 * s - .45) ** 2)) , 'birch': (1 - s) ** .7 * .8 + .2, 'platan': math.sqrt(max(.12, 1 - (1.35 * s - .35) ** 2)) * 1.05, 'olive': math.sqrt(max(.1, 1 - (1.5 * s - .5) ** 2)), 'ficus': math.sqrt(max(.1, 1 - (1.7 * s - .7) ** 2))}[kind]; a = i * 2.4 + g.normal(0, .35); el = g.uniform(.25, .75) + .5 * s; L = crown / 2 * env * g.uniform(.75, 1.1); d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)])
        b1, r1 = branch(p, d, L, r0 * .42 * (1 - s * .6), 1, 6)
        for u in range(8):
            t2 = .25 + .75 * (u + g.random()) / 8; k2 = t2 * 6; j2 = min(5, int(k2)); p2 = b1[j2] + (b1[j2 + 1] - b1[j2]) * (k2 - j2); d2 = (b1[j2 + 1] - b1[j2]); d2 = d2 / np.linalg.norm(d2) + g.normal(0, .75, 3); d2 /= np.linalg.norm(d2); b2, _ = branch(p2, d2, L * g.uniform(.25, .45) + .15, r1[j2] * .5, 2, 4)
            for _ in range(5): j3 = int(g.integers(1, 5)); d3 = g.normal(0, 1, 3) + (b2[j3] - b2[j3 - 1]) * 6; d3 /= np.linalg.norm(d3); b3, _ = branch(b2[j3], d3, L * .14 + .12, .006, 3, 2); tips += [(b3[0], b3[1]), (b3[1], b3[2]), (b2[j3 - 1], b2[j3])]
    m = MB(); S = [s for s in segs if s[3] > .0008 or s[4] < 3]
    for lv, n in ((0, 12), (1, 7), (2, 4), (3, 3)):
        s = [x for x in S if x[4] == lv]
        if s: m.tube([x[0] for x in s], [x[1] for x in s], [x[2] for x in s], n, 0, cap=False, r2=[x[3] for x in s])
    A, B = np.array([t[0] for t in tips]), np.array([t[1] for t in tips]); i = g.integers(0, len(A), nleaf); u = g.random((nleaf, 1)); c = A[i] + (B[i] - A[i]) * u + g.normal(0, leaf * .55, (nleaf, 3)); d = (B[i] - A[i]); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; d = d * .6 + g.normal(0, .6, (nleaf, 3)); d[:, 2] -= .35 if not olive else -.1; d /= np.linalg.norm(d, axis=1)[:, None]; nn = g.normal(0, .55, (nleaf, 3)); nn[:, 2] += 1; sd = np.cross(d, nn); sd /= np.linalg.norm(sd, axis=1)[:, None] + 1e-9; up = np.cross(sd, d); sz = leaf * g.uniform(.65, 1.25, (nleaf, 1)); wd = {'olive': .16, 'ficus': .27, 'linden': .40, 'birch': .34, 'platan': .46}[kind]
    b, tp, md = c, c + d * sz - up * sz * .12, c + d * sz * .45 - up * sz * .10; l, r = c + d * sz * .42 + sd * sz * wd + up * sz * .04, c + d * sz * .42 - sd * sz * wd + up * sz * .04; rn = g.random(nleaf); m.quads(np.stack([b, md, tp, l], 1), 1, rnd=rn); m.quads(np.stack([b, r, tp, md], 1), 1, rnd=rn)
    return m.obj(name, mats or leafmats(kind), link=False)
LM = {}
def leafmats(kind):
    if kind not in LM:
        c = {'platan': ((.075, .115, .022), (.165, .19, .04)), 'linden': ((.050, .095, .016), (.115, .15, .026)), 'birch': ((.12, .16, .03), (.30, .26, .04)), 'olive': ((.15, .17, .105), (.31, .33, .24)), 'ficus': ((.050, .085, .026), (.115, .170, .048))}[kind]; LM[kind] = [m_plain('bark' + kind, {'birch': (.45, .43, .39), 'platan': (.30, .28, .21)}.get(kind, (.13, .10, .075)), .9, var=.35, scale=9, bump=.02), m_leaf('leaf' + kind, *c, rough=.30 if kind == 'ficus' else .45)]
    return LM[kind]
def shrub(seed=0, r=.5, h=.6, leaf=.05, n=5000, kind='ficus'):
    g = rng(seed); a = g.random(n) * 6.283; q = np.sqrt(g.random(n)) * r; z = g.random(n) ** .7 * h * np.sqrt(np.maximum(0, 1 - (q / r) ** 2) + .05); c = np.stack([q * np.cos(a), q * np.sin(a), z], 1); d = g.normal(0, .6, (n, 3)) + c / r * [1, 1, .5]; d[:, 2] += .5; d /= np.linalg.norm(d, axis=1)[:, None]; nn = g.normal(0, .5, (n, 3)); nn[:, 2] += 1; s = np.cross(d, nn); s /= np.linalg.norm(s, axis=1)[:, None]; k = leaf * g.uniform(.6, 1.3, (n, 1)); rn = g.random(n)
    return MB().quads(np.stack([c, c + d * k * .5 - s * k * .3, c + d * k, c + d * k * .5 + s * k * .3], 1), 1, rnd=rn).obj('shrub', leafmats(kind), link=False)

# ---------- машины: обвод по сечениям ----------
def car(kind=0, col=(.5, .5, .52), name='car'):
    L, Wd, Hh = [(4.55, 1.82, 1.46), (4.70, 1.88, 1.68), (4.2, 1.76, 1.50)][kind]; x = np.array([0, .02, .10, .26, .34, .46, .62, .74, .86, .97, 1.]) * L - L / 2; zt = np.array([[.55, .70, .84, .93, 1.0, 1.44, 1.46, 1.36, 1.02, .88, .60], [.6, .85, .98, 1.06, 1.15, 1.62, 1.68, 1.66, 1.5, .95, .65], [.55, .72, .86, .95, 1.05, 1.46, 1.50, 1.47, 1.3, .85, .60]][kind]); zb = np.array([.38, .30, .22, .2, .2, .2, .2, .2, .22, .30, .38]); bel = np.minimum(zt, .93 if kind != 1 else 1.05); y = np.array([.78, .90, .96, 1, 1, 1, 1, 1, .98, .92, .80]) * Wd / 2
    from scipy.interpolate import PchipInterpolator as I; X = np.linspace(x[0], x[-1], 45); zt, zb, bel, y = (I(x, q)(X) for q in (zt, zb, bel, y)); m = MB(); cab = zt > bel + .03; rf = np.where(cab, y * .74, y * .86); rows = [np.stack([X, y * .80, zb], 1), np.stack([X, y * .98, zb + .14], 1), np.stack([X, y, (zb + bel) / 2 + .05], 1), np.stack([X, y * .95, bel - .03], 1), np.stack([X, np.where(cab, y * .93, y * .84), np.where(cab, bel, zt - .012)], 1), np.stack([X, rf, np.where(cab, zt - .06, zt - .004)], 1), np.stack([X, rf * .82, zt], 1), np.stack([X, 0 * X, zt + .012], 1)]
    for sd in (1, -1):
        r = [q * [1, sd, 1] for q in rows]
        for i in range(7):
            P = np.stack([r[i][:-1], r[i][1:], r[i + 1][1:], r[i + 1][:-1]], 1); c_ = cab[:-1] & cab[1:]; mt = np.where((i == 4) & c_, 1, 0); xs = (X[:-1] + X[1:]) / 2 / L; mt = np.where((i >= 5) & c_ & ((np.gradient(zt, X)[:-1] > .35) | (np.gradient(zt, X)[:-1] < -.42)) & (np.abs(xs) < .40), 1, mt); mt = np.where((i == 0), 2, mt); m.quads(P if sd < 0 else P[:, ::-1], mt)
        for wx in (-L * .305, L * .30): m.tube([wx, sd * (Wd / 2 - .20), .33], [wx, sd * (Wd / 2 + .005), .33], .33, 20, 2); m.tube([wx, sd * (Wd / 2 - .02), .33], [wx, sd * (Wd / 2 + .012), .33], .21, 12, 3)
        m.box([-L / 2 + .06, sd * Wd * .33, .70], (.10, .36, .13), 0, 4, .02); m.box([L / 2 - .05, sd * Wd * .34, .80], (.08, .34, .12), 0, 5, .02); m.box([-L * .13, sd * (Wd / 2 + .08), 1.0], (.12, .18, .12), 0, 0, .03)
    return m.obj(name, [carpaint(col), CM('cg'), CM('ct'), CM('cr'), CM('ch'), CM('cb')], smooth=35, link=False)
_C = {}
def CM(k):
    if k not in _C:
        if k == 'cg': _C[k] = m_plain('carglass', (.012, .014, .016), .04, var=.05)
        if k == 'ct': _C[k] = m_plain('tyre', (.018, .018, .019), .85, var=.1)
        if k == 'cr': _C[k] = m_plain('rim', (.35, .35, .36), .35, .7, var=.1)
        if k in 'ch cb'.split(): t = T(k); _C[k] = t.out(t.n('Emission', (1, .86, .70) if k == 'ch' else (1, .05, .02), 14. if k == 'ch' else 3.))
    return _C[k]
def carpaint(c): t = T('paint'); return t.out(t.bsdf(tuple(c), .38, .15, None, .5, _Coat_Weight=1., _Coat_Roughness=.03))
def cars(): return [car(k % 3, c, f'car{k}') for k, c in enumerate([(.62, .62, .61), (.03, .032, .036), (.22, .23, .24), (.40, .41, .43), (.75, .75, .73), (.05, .07, .13), (.24, .03, .025), (.09, .10, .10)])]
