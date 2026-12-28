#!/usr/bin/env python3
"""Башня «Күн», каркас версии 2: геометрия, пространственная модель, землетрясение, гасители. Уровень эскиза.
Запуск (нужны numpy и scipy):
  python3 8-structure-v2.py            все проверки и числа отчёта, файлы не меняет (несколько минут)
  python3 8-structure-v2.py write      то же и запись ../page/structure.json
  python3 8-structure-v2.py geom       только геометрия (секунды), с write - и запись
Способ 1 (основной): пространственная рама - ядро стержнем, каждая колонна и каждая кольцевая балка отдельно, полы жёсткие в своей плоскости,
  3 перемещения на этаж, 6 на узел. Упругая конструкция + нелинейные гасители, шаг за шагом.
Способ 2 (проверка): 6-seismic.py (для версии 1) и плоская модель «ядро + труба» с ручными формулами (для версии 2).
Спектр берётся из 6-seismic.py без изменений; его допущения остаются в силе.
"""
import sys, os, json, time, math
for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ.setdefault(_k, '1')
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy.linalg import eigh, eig
from scipy.optimize import linprog
import importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); g, PI, D = 9.81, np.pi, np.pi / 180
_s = importlib.util.spec_from_file_location('seis6', os.path.join(HERE, '6-seismic.py')); sys.dont_write_bytecode = True; S6 = importlib.util.module_from_spec(_s); _s.loader.exec_module(S6)
say = lambda *a: print(*a, flush=True)

# ---------- 1. ФОРМА: те же формулы, что в page/geometry.js ----------
R = lambda z: 31 - 13 * (np.maximum(z, 0) / 432) ** 1.1
phi = lambda z: -45 - 135 * np.asarray(z, float) / 432
wrap = lambda d: (np.asarray(d) + 180) % 360 - 180
def rg(deg, z): e = np.abs(wrap(deg - phi(z))); return R(np.asarray(z, float)) * (1 - np.where(e < 40, .26 * np.cos(PI / 2 * e / 40) ** 2, 0))
rim = lambda x: 432 + 48 / 32.5 * (x - 18)
gcore = lambda z: 14 if z < 144 else 12 if z < 288 else 10 if z < 384 else 6.5
FL = []; _z = 0.
for seg_, s in enumerate([[('pub', 9)] + [('pub', 6)] * 3 + [('pub', 5)] * 3 + [('tec', 6)]] + [[(u, h)] * n + [('tec', b)] for u, h, n, b in (('off', 4.2, 10, 6), ('off', 4.2, 10, 6), ('hot', 3.6, 12, 4.8), *[('res', 3.6, 12, 4.8)] * 4)] + [[('top', 4)] * 5]):
    for j, (u, h) in enumerate(s): FL.append(dict(z=round(_z, 3), h=h, use=u, seg=seg_, j=j, belt=u == 'tec')); _z += h
zf = np.array([f['z'] for f in FL] + [404.]); NL = len(zf)                     # уровни: пол этажей 1..100 и крыша 404
GARD = {0: (75, 3), 3: (40, 3), 6: (40, 3)}
def void(f): w, n = GARD.get(f['seg'], (30, 1)); return w if f['seg'] < 8 and 1 <= f['j'] <= n else 0
Z = np.array([0, 48, 96, 144, 192, 240, 288, 336, 384.]); BH = [6, 6, 6, 4.8, 4.8, 4.8, 4.8, 4.8]
P3 = lambda r, d, z: np.array([r * math.cos(d * D), r * math.sin(d * D), z])
bay = lambda z: int(min(np.searchsorted(Z, z, 'right') - 1, 8))

# ---------- 2. РАЗМЕРЫ ----------
KR, CI = .68, [1.2, 1.15, 1.05, .95, .85, .75, .65, .5, .35]                     # 12 внутренних колонн, как в версии 1
Rc = lambda z: KR * R(z) if z >= 384 else float(np.interp(z, Z, KR * R(Z)))
CF = [.65, .60, .55, .50, .45, .45, .40, .40, .30]                              # фасадная колонна, радиус, м
TF = [.060, .045, .040, .035, .030, .030, .025, .025, .020]                      # стенка её трубы, м
CLR, CUT = .35, 1.9
ANGF = [7.5 + 15 * i for i in range(24)]; SHIFT = {322.5: 327.5, 307.5: 303.5}    # у главного входа пара раздвинута у земли, иначе встаёт в вертушки (extras.js)
THIN = {307.5: (.55, .080)}                                                       # рядом К11: внизу колонна тоньше, стенка толще
CORE1 = [(0, 96, 0, 0, 14, 1.5), (96, 144, 0, 0, 14, 1.3), (144, 240, 0, 0, 12, 1.), (240, 288, 0, 0, 12, .8), (0, 336, 0, 0, 10, .8), (336, 384, 0, 0, 10, .6), (384, 399.5, 3, -1, 7, .4)]
CORE2 = [(0, 48, 0, 0, 14, 1.4), (48, 96, 0, 0, 14, 1.2), (96, 144, 0, 0, 14, 1.), (138, 192, 0, 0, 12, 1.), (192, 240, 0, 0, 12, .9), (240, 252, 0, 0, 12, .6), (252, 265.2, 0, 0, 12, .4),
         (0, 384, 0, 0, 10, .8), (384, 399.5, 3, -1, 7, .25)]
ES, EC, ECOL, GS = 206e6, 40e6, 48e6, 79e6
RB = dict(A=.055, I=.0065)                                                        # кольцевая балка: двутавр 0,8 x 0,4 м, 430 кг/м
ringA = lambda c: 2 * PI * (c[4] - c[5] / 2) * c[5]
ringI = lambda c: PI * (c[4] - c[5] / 2) ** 3 * c[5]
def fcol(k, c=None):
    r, t = (c['r'][k], c['t'][k]) if c else (CF[k], TF[k]); As = PI * (r * r - (r - t) ** 2); Ac = PI * (r - t) ** 2; Is = PI / 4 * (r ** 4 - (r - t) ** 4); Ic = PI / 4 * (r - t) ** 4
    return dict(EA=ES * As + EC * Ac, EI=ES * Is + .6 * EC * Ic, w=As * 78.5 + Ac * 25, As=As, Ac=Ac)

# ---------- 3. ГЕОМЕТРИЯ ФАСАДНЫХ КОЛОНН: самые наружные прямые от пояса до пояса, которые целиком лежат за стеклом ----------
def limit(deg, z, rho):                                                           # наибольший радиус оси: поверхность круга не ближе CLR к стеклу
    w = np.linspace(-1, 1, 13)[:, None]; q = rg(deg + w * rho / R(z) / D, z) - rho * np.sqrt(1 - w * w); return q.min(0) - CLR - .05
def solve_col(d0, d1, kink=.3):
    rr = [THIN[d0][0] if d0 in THIN else CF[0], *CF[1:]]; ang = np.full(9, d0, float); ang[0] = d1; A, b = [], []
    for k in range(8):
        t = np.linspace(0, 1, 97); a = ang[k] + (ang[k + 1] - ang[k]) * t; lim = limit(a, Z[k] + 48 * t, rr[k])
        for t_, l in zip(t, lim): q = np.zeros(16); q[k] = 1 - t_; q[k + 1] = t_; A.append(q); b.append(l)
    for i in range(1, 8):
        for s in (1, -1): q = np.zeros(16); q[i - 1:i + 2] = np.array([1, -2, 1]) * s; q[8 + i] = -1; A.append(q); b.append(0)
    x = linprog(np.r_[-3. if d0 in THIN else -1., -np.ones(8), np.full(7, kink)], np.array(A), np.array(b), bounds=[(5, 40)] * 9 + [(0, 9)] * 7).x; return x[:9], ang
def facade():
    out = []
    for i, d0 in enumerate(ANGF):
        x, ang = solve_col(d0, SHIFT.get(d0, d0)); rr, tt = list(CF), list(TF)
        if d0 in THIN: rr[0], tt[0] = THIN[d0]
        segs = [(P3(x[k], ang[k], Z[k]), P3(x[k + 1], ang[k + 1], Z[k + 1]), rr[k]) for k in range(8)]
        zt = 432.                                                                 # выше 384 м: до среза минус 1,9 м
        for _ in range(60):
            t = np.linspace(.02, 1, 60); lim = limit(d0, 384 + (zt - 384) * t, CF[8]); rt = min(np.min((lim - x[8] * (1 - t)) / t), x[8]); zt = min(zt, rim(rt * math.cos(d0 * D) - CF[8]) - CUT, rim(x[8] * math.cos(d0 * D) - CF[8]) - CUT + 48 if zt < 385 else 432)
            if zt < 386: break
        if zt > 388: segs.append((P3(x[8], d0, 384), P3(rt, d0, zt), CF[8]))
        out.append(dict(id='Ф-%03d' % round(d0), d=d0, r=rr, t=tt, x=x, ang=ang, top=zt if zt > 388 else 384., rt=rt if zt > 388 else x[8], segs=segs))
    return out
FC = facade()
def fpos(c, z):                                                                    # ось фасадной колонны на отметке z
    k = bay(z) if z < 384 else 8
    a, b, _ = c['segs'][min(k, len(c['segs']) - 1)]; t = (z - a[2]) / (b[2] - a[2]); return a + t * (b - a)
IC = []
for i in range(12):
    d = 30 * i; zt = 432.
    for _ in range(60): zt = min(zt, rim(KR * R(zt) * math.cos(d * D) - CI[8]) - CUT)
    IC.append(dict(id='К%d' % (i + 1), d=d, top=zt if zt > 385 else 384.))
ipos = lambda c, z: P3(Rc(z) if z < 384 else KR * R(z), c['d'], z)
V10 = [-120, -97, -75, -53, 17, 38, 58, 79, 100, 120]                            # стальные стойки кольца r=10 выше 384 м; запад открыт для амфитеатра, на востоке кольцо замыкает шахта r=7
v10top = lambda d: min(404., rim(9.75 * math.cos(d * D) - .25) - CUT)

# ---------- 4. ВЕС ----------
QL = dict(pub=4, off=3, hot=2, res=2, top=4, tec=5)
def loads(v2, core, live=.5, ring12=0):
    """кН по этажам: на колонны (внутренние, фасадные), на ядро; центр тяжести и момент инерции"""
    out = []
    for f in FL:
        z, h = f['z'], f['h']; k = min(f['seg'], 8); rk = gcore(z); gd = 15. if f['belt'] else (5. if v2 and z >= 384 else 6.8); q = QL[f['use']] * live; vw = void(f)
        d = np.arange(720) * .5; a = d * D; da = .5 * D; ro = rg(d, z); ok = np.ones(720, bool)
        if z > 384: ok = rim(ro * .7 * np.cos(a)) >= z + 1
        cut = (np.abs(wrap(d - phi(z))) < vw) if vw else np.zeros(720, bool)
        area = lambda x, y: np.maximum(0, (y * y - x * x) / 2 * da)
        ci = np.round(d / 30).astype(int) % 12; cf = (d // 15).astype(int) % 24; rcol = Rc(z); m1 = (rk + rcol) / 2
        rf = np.array([math.hypot(*fpos(c, min(z, c['top']))[:2]) for c in FC])[cf]; m2 = np.where(rf > rcol, (rcol + rf) / 2, rcol) if v2 else ro
        A0 = np.where(cut, area(rk, rk + 2.5), area(rk, m1)); A1 = np.where(cut, 0, area(m1, m2)); A2 = np.where(cut, 0, area(m2, ro)); gl = ro * da * h
        A0, A1, A2, gl = [x * ok for x in (A0, A1, A2, gl)]
        Ni = np.bincount(ci, A1 * gd, 12); Li = np.bincount(ci, A1 * q, 12); Nf = np.zeros(24); Lf = np.zeros(24)
        if v2: Nf = np.bincount(cf, A2 * gd + gl, 24); Lf = np.bincount(cf, A2 * q, 24)
        else: Ni += np.bincount(ci, gl, 12)
        cs = [c for c in core if c[0] <= min(z, 399) < c[1]]; wall = sum(ringA(c) for c in cs) * h * 26 * 1.35 * .9; Nc = A0.sum() * gd + wall + PI * rk * rk * 6; Lc = A0.sum() * q
        if v2 and z >= 384: Nc += 10 * .06 * h * 78.5 * 1.5                         # стальное кольцо r=10
        for i, c in enumerate(IC): Ni[i] += PI * CI[k] ** 2 * h * 26 if c['top'] > z else 0
        if v2:
            for i, c in enumerate(FC): Nf[i] += (fcol(k, c)['w'] * h if c['top'] > z else 0) + (RB['A'] * 78.5 * ro.mean() * 15 * D * 1.1 if z > 0 and not (vw and abs(wrap(c['d'] - phi(z))) < vw) else 0)
        ex = cs[-1] if z >= 384 else (0, 0, 0, 0, 0, 0)
        W = Ni.sum() + Nf.sum() + Li.sum() + Lf.sum() + Nc + Lc; mx = my = J = 0.
        for w, r0 in ((A0 * (gd + q), (rk + m1) / 2), (A1 * (gd + q), (m1 + m2) / 2), (A2 * (gd + q), (m2 + ro) / 2), (gl, ro)): mx += (w * r0 * np.cos(a)).sum(); my += (w * r0 * np.sin(a)).sum(); J += (w * r0 * r0).sum()
        J += (wall + PI * rk * rk * 6) * (rk * .8) ** 2; mx += wall * ex[2]; my += wall * ex[3]
        for i, c in enumerate(IC): J += PI * CI[k] ** 2 * h * 26 * rcol ** 2
        out.append(dict(z=z, W=W, mx=mx, my=my, J=J, Ni=Ni, Li=Li, Nf=Nf, Lf=Lf, Nc=Nc, Lc=Lc))
    crown = 5000. if v2 else 6000.                                                # стена, стекло и сталь выше 404 м, оценка: стена ~1 500 м2, срез ~1 200 м2, сталь ~150 т
    out.append(dict(z=404., W=crown, mx=crown * 7, my=0, J=crown * 200, Ni=np.zeros(12), Li=np.zeros(12), Nf=np.zeros(24), Lf=np.zeros(24), Nc=crown, Lc=0.)); return out

# ---------- 5. ПРОСТРАНСТВЕННАЯ МОДЕЛЬ ----------
class Model:
    def __init__(s, v2=True, core=None, rigid=(1, 2, 4, 6), damp=(), damp_in=(), facade_on=True, crack=.7, kb=.65e6, belts=range(8), ringbelts=None, base=None, crown=True, beams=1., live=.5, fac=1., ecc=0., lost=None):
        """rigid: пояса, где ферма жёстко держит внутреннюю колонну; damp: пояса с гасителями у фасада; damp_in: пояса с гасителями и у внутренних колонн; lost: номер фасадной колонны без нижнего яруса 0-9 м; base: податливость основания, кН*м/рад"""
        s.v2, s.core, s.damp, s.damp_in = v2, core or (CORE2 if v2 else CORE1), list(damp), list(damp_in); v2 = v2 and facade_on; s.facade_on = v2
        ringbelts = not s.v2 if ringbelts is None else ringbelts                    # кольцевые фермы между внутренними колоннами: только в версии 1
        s.L = loads(s.v2, s.core, live); L = s.L
        for q in L: q['my'] += ecc * 2 * R(q['z']) * q['W']
        if not crown: L[-1].update(W=1., mx=0, my=0, J=1.)
        nd, s.key = [], {}                                                         # узлы: ключ -> номер
        def node(key, p, free=False): s.key[key] = len(nd); nd.append((*p, key[1], free)); return s.key[key]
        for l in range(NL): node(('c', l), (0, 0, zf[l]))
        isv = lambda l, deg: l < 100 and void(FL[l]) and abs(wrap(deg - phi(zf[l]))) < void(FL[l])
        for i, c in enumerate(IC):
            for l in range(NL):
                if zf[l] <= c['top'] + .5: node(('i%d' % i, l), ipos(c, zf[l]), isv(l, c['d']))
        if v2:
            for i, c in enumerate(FC):
                for l in range(NL):
                    if zf[l] <= c['top'] + .5: p = fpos(c, zf[l]); node(('f%d' % i, l), p, isv(l, math.degrees(math.atan2(p[1], p[0]))))
        lev = lambda z: int(np.argmin(np.abs(zf - z))); s.tips = []
        E = []                                                                     # элементы: узлы, плечи, EA, GJ, EIy (в вертикальной плоскости), EIz, GA
        zero = np.zeros(3)
        def el(kind, a, b, EA, GJ, EI, EIz=None, GA=0, a1=zero, b1=zero): E.append((kind, a, b, EA, GJ, EI, EI if EIz is None else EIz, GA, a1, b1))
        def sect(z): cs = [c for c in s.core if c[0] <= z < c[1]]; return cs, sum(map(ringI, cs)), sum(map(ringA, cs))
        for l in range(NL - 1):
            cs, I, A = sect(min(zf[l] + .1, 399)); off = np.array([3, -1, 0.]) if zf[l] >= 384 else zero
            if s.v2 and zf[l] >= 384: I += .06 * sum((9.75 * math.sin(d * D)) ** 2 for d in V10 if v10top(d) > zf[l] + 3) * ES / EC / crack   # стальное кольцо r=10, запад-восток жёстче, берём меньшее
            el('core', s.key['c', l], s.key['c', l + 1], EC * A * .8, EC / 2.4 * 2 * I * .5 * crack, EC * I * crack, None, EC / 2.4 * A * .8 * .5 * crack, off, off)
        for i, c in enumerate(IC):
            for l in range(NL - 1):
                if ('i%d' % i, l + 1) in s.key: r = CI[bay(zf[l]) if zf[l] < 384 else 8]; el('i%d' % i, s.key['i%d' % i, l], s.key['i%d' % i, l + 1], ECOL * PI * r * r, 0.3 * ECOL * PI * r ** 4 / 2, .6 * ECOL * PI * r ** 4 / 4)
        if v2:
            for i, c in enumerate(FC):
                for l in range(NL - 1):
                    if ('f%d' % i, l + 1) in s.key and not (i == lost and l == 0): q = fcol(bay(zf[l]) if zf[l] < 384 else 8, c); el('f%d' % i, s.key['f%d' % i, l], s.key['f%d' % i, l + 1], q['EA'] * fac, .6 * q['EI'], q['EI'])
                j = (i + 1) % 24
                for l in range(1, NL):
                    if all(('f%d' % q, l) in s.key for q in (i, j)):
                        a, b = s.key['f%d' % i, l], s.key['f%d' % j, l]
                        if not nd[a][4] and not nd[b][4]: el('ring', a, b, ES * RB['A'], 1e2, ES * RB['I'] * beams, ES * RB['I'] * .2)
                for k in belts:
                    zt, zb = Z[k + 1], Z[k + 1] - BH[k]; lt, lb = lev(zt), lev(zb)
                    for p, q in ((i, j), (j, i)): el('belt', s.key['f%d' % p, lb], s.key['f%d' % q, lt], ES * .035, 0, 0)
        if ringbelts:
            for k in range(8):
                lt, lb = lev(Z[k + 1]), lev(Z[k + 1] - BH[k])
                for i in range(12):
                    j = (i + 1) % 12
                    for p, q in ((i, j), (j, i)): el('ibelt', s.key['i%d' % p, lb], s.key['i%d' % q, lt], ES * .025, 0, 0)
        for k in sorted(set(rigid) | set(damp) | set(damp_in)):
            zt = Z[k + 1]; lt = lev(zt); hh = BH[k] - .7; rc = gcore(zt - 1)
            for i in range(12):
                u = np.array([math.cos(30 * i * D), math.sin(30 * i * D), 0]); rin = Rc(zt); arm = rin - rc; Lh = math.hypot(arm / 2, hh); GA = ES * .2 * hh * hh / (2 * Lh ** 3) * arm; EI = ES * 2 * .2 * (hh / 2) ** 2
                cn, inn = s.key['c', lt], s.key['i%d' % i, lt]
                if k in rigid: el('out%d' % k, cn, inn, ES * .4, 1e2, EI, EI, GA, u * rc)
                mid = inn
                if k in damp_in and k not in rigid: mid = node(('m%d' % (k * 100 + i), lt), u * rin + [0, 0, zt]); el('out%d' % k, cn, mid, ES * .4, 1e2, EI, EI, GA, u * rc); s.tips.append((k, i, mid, inn, inn))
                if k in damp and v2:
                    a, b = s.key['f%d' % ((2 * i - 1) % 24), lt], s.key['f%d' % (2 * i), lt]; rt = min(rg(30 * i, z_) for z_ in np.linspace(zt - BH[k], zt, 5)) - .9
                    t = node(('t%d' % (k * 100 + i), lt), u * rt + [0, 0, zt]); L2 = max(rt - rin, .8); GA2 = ES * .12 * hh * hh / (hh * hh + min(L2, hh) ** 2) ** 1.5 * L2
                    if k in rigid or k in damp_in: el('tip', mid, t, ES * .3, 1e2, EI, EI, GA2)
                    else: el('out%d' % k, cn, t, ES * .4, 1e2, EI, EI, ES * .2 * .45, u * rc)
                    s.tips.append((k, i, t, a, b))
        s.nd = nd; s.E = E; s.kb = kb; s.base = base; s.assemble()

    def assemble(s):
        nn = len(s.nd); X = np.array([n[:3] for n in s.nd]); lv = np.array([n[3] for n in s.nd]); free = np.array([n[4] for n in s.nd], bool); s.X, s.lv = X, lv
        # независимые перемещения: 3 на этаж (вперёд), затем свои у узлов
        nm = 3 * (NL - 1); r_, c_, v_ = [], [], []; n = nm + (2 if s.base else 0)
        for i in range(nn):
            l = lv[i]
            if l == 0:
                if s.base: r_ += [6 * i + 2, 6 * i + 2, 6 * i + 3, 6 * i + 4]; c_ += [nm, nm + 1, nm, nm + 1]; v_ += [X[i, 1], -X[i, 0], 1, 1]   # плита поворачивается целиком
                continue
            b = 3 * (l - 1); x, y = X[i, :2]
            if free[i]:
                for q in range(6): r_.append(6 * i + q); c_.append(n); v_.append(1.); n += 1
            else:
                r_ += [6 * i, 6 * i, 6 * i + 1, 6 * i + 1, 6 * i + 5]; c_ += [b, b + 2, b + 1, b + 2, b + 2]; v_ += [1, -y, 1, x, 1]
                for q in (2, 3, 4): r_.append(6 * i + q); c_.append(n); v_.append(1.); n += 1
        T = sp.csr_matrix((v_, (r_, c_)), (6 * nn, n)); s.T, s.nm = T, nm
        I, J, V = [], [], []; s.els = []
        for kind, a, b, EA, GJ, EIy, EIz, GA, a1, b1 in s.E:
            pa, pb = X[a] + a1, X[b] + b1; d = pb - pa; L = np.linalg.norm(d); ex = d / L; up = np.array([0, 0, 1.]) if abs(ex[2]) < .9 else np.array([1., 0, 0]); ey = np.cross(up, ex); ey /= np.linalg.norm(ey); ez = np.cross(ex, ey); Q = np.array([ex, ey, ez])
            k = np.zeros((12, 12)); k[np.ix_([0, 6], [0, 6])] = EA / L * np.array([[1, -1], [-1, 1]]); k[np.ix_([3, 9], [3, 9])] = GJ / L * np.array([[1, -1], [-1, 1]])
            for EI, ix, sg in ((EIz, [1, 5, 7, 11], 1), (EIy, [2, 4, 8, 10], -1)):
                if EI == 0: continue
                f = 12 * EI / GA / L ** 2 if GA else 0; c = EI / L ** 3 / (1 + f); q = c * np.array([[12, 6 * L * sg, -12, 6 * L * sg], [0, (4 + f) * L * L, -6 * L * sg, (2 - f) * L * L], [0, 0, 12, -6 * L * sg], [0, 0, 0, (4 + f) * L * L]]); q = q + np.triu(q, 1).T; k[np.ix_(ix, ix)] += q
            B = np.zeros((12, 12))
            for e, arm in ((0, a1), (1, b1)):                                        # узел -> конец стержня с жёстким плечом, затем местные оси
                H = np.eye(6); x, y, z = arm; H[:3, 3:] = np.array([[0, z, -y], [-z, 0, x], [y, -x, 0]]); O = np.zeros((6, 6)); O[:3, :3] = Q; O[3:, 3:] = Q; B[6 * e:6 * e + 6, 6 * e:6 * e + 6] = O @ H
            kl = k @ B; ke = B.T @ kl; dof = np.r_[6 * a:6 * a + 6, 6 * b:6 * b + 6]; I.append(np.repeat(dof, 12)); J.append(np.tile(dof, 12)); V.append(ke.ravel()); s.els.append((kind, a, b, dof, kl, Q, L))
        K = sp.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (6 * nn, 6 * nn)); K = (T.T @ K @ T).tocsc()
        w = np.array([q['W'] for q in s.L]); s.w = w; Pab = np.array([w[l:].sum() for l in range(1, NL)]); r2 = np.array([s.L[l]['J'] / max(s.L[l]['W'], 1) for l in range(1, NL)])
        Kg = sp.lil_matrix((n, n))                                                  # вес на сдвинутых этажах (P-дельта)
        for l in range(1, NL):
            c = Pab[l - 1] / (zf[l] - zf[l - 1])
            for q, m in ((0, 1.), (1, 1.), (2, r2[l - 1])):
                i = 3 * (l - 1) + q; Kg[i, i] -= c * m
                if l > 1: Kg[i - 3, i - 3] -= c * m; Kg[i, i - 3] += c * m; Kg[i - 3, i] += c * m
        if s.base: Kg[nm, nm] += s.base; Kg[nm + 1, nm + 1] += s.base
        K = K + Kg.tocsc(); s.Kfull = K
        Ksm = K[nm:, :nm]; s.lu = spl.splu(K[nm:, nm:].tocsc(), permc_spec='COLAMD'); G = -s.lu.solve(Ksm.toarray()); s.Psi = np.vstack([np.eye(nm), G]); s.Kc = K[:nm, :nm].toarray() + Ksm.T @ G; s.Kc = (s.Kc + s.Kc.T) / 2
        Kgm = Kg.tocsr()[:nm, :nm].toarray(); s.lcr = 1 / eigh(-Kgm, s.Kc - Kgm, eigvals_only=True)[-1]   # во сколько раз вес меньше критического
        M = np.zeros((nm, nm))
        for l in range(1, NL):
            q = s.L[l]; b = 3 * (l - 1); M[b:b + 3, b:b + 3] = np.array([[q['W'], 0, -q['my']], [0, q['W'], q['mx']], [-q['my'], q['mx'], q['J']]]) / g
        s.M = M; lam, P = eigh(s.Kc, M); s.om = np.sqrt(np.maximum(lam, 1e-9)); s.P = P; s.Tn = 2 * PI / s.om
        iota = np.zeros((nm, 2)); iota[0::3, 0] = 1; iota[1::3, 1] = 1; s.iota = iota; s.Gam = P.T @ M @ iota
        nd_ = len(s.tips); b = np.zeros((n, nd_)); Tr = T.tocsr()
        for j, (k, i, t, a, c) in enumerate(s.tips): b[:, j] = (Tr[6 * t + 2] - .5 * Tr[6 * a + 2] - .5 * Tr[6 * c + 2]).toarray().ravel()
        s.b = b
        if nd_: s.Kb = s.lu.solve(b[nm:]); s.B = b[:nm] + G.T @ b[nm:]; s.Floc = b[nm:].T @ s.Kb; s.Dm = np.vstack([np.zeros((nm, nd_)), -s.Kb])
        else: s.B = np.zeros((nm, 0)); s.Dm = np.zeros((n, 0)); s.Floc = np.zeros((0, 0))

    def info(s, k=12):
        Mx = np.einsum('ij,ij->j', s.P, s.M @ s.P); eff = s.Gam ** 2 / (s.w[1:].sum() / g); out = []
        for j in range(k):
            p = s.P[:, j]; a = np.array([np.abs(p[i::3] * (18 if i == 2 else 1)).max() for i in range(3)]); out.append((s.Tn[j], eff[j, 0], eff[j, 1], 'кручение' if a[2] > max(a[:2]) else 'изгиб'))
        return out

    def rows(s):
        """Матрицы отклика: перемещения этажей -> усилия. Возвращает словарь имя -> (матрица на формы, матрица на силы гасителей)"""
        F = (s.T @ s.Psi) @ s.P; H = s.T @ s.Dm if len(s.tips) else np.zeros((s.T.shape[0], 0)); out = {}
        def pick(kinds, comp, end=0): L_ = [e for e in s.els if e[0] in kinds]; return L_, np.array([e[4][6 * end + comp] @ F[e[3]] for e in L_]), np.array([e[4][6 * end + comp] @ H[e[3]] for e in L_])
        for nm_, kinds in (('Ni', ['i%d' % i for i in range(12)]), ('Nf', ['f%d' % i for i in range(24)])):
            L_, a, h = pick(kinds, 0, 1)
            if L_: out[nm_] = (a, h, [(e[0], s.X[e[1], 2]) for e in L_])
        core = [e for e in s.els if e[0] == 'core']
        for nm_, c in (('Mc1', 4), ('Mc2', 5), ('Vc1', 1), ('Vc2', 2), ('Nc', 0)): out[nm_] = (np.array([e[4][c] @ F[e[3]] for e in core]), np.array([e[4][c] @ H[e[3]] for e in core]), zf[:-1])
        L_ = [e for e in s.els if e[0].startswith('f') and s.X[e[1], 2] < 390]
        if L_: out['Mf1'] = (np.array([e[4][4] @ F[e[3]] for e in L_]), np.array([e[4][4] @ H[e[3]] for e in L_]), [(e[0], s.X[e[1], 2]) for e in L_])
        for kd in ('ring', 'belt', 'ibelt'):
            L_, a, h = pick([kd], 0 if kd != 'ring' else 4); 
            if L_: out[kd] = (a, h, [s.X[e[1], 2] for e in L_])
        L_ = [e for e in s.els if e[0].startswith('out')]
        if L_: out['outM'] = (np.array([e[4][4] @ F[e[3]] for e in L_]), np.array([e[4][4] @ H[e[3]] for e in L_]), [e[0] for e in L_]); out['outV'] = (np.array([e[4][2] @ F[e[3]] for e in L_]), np.array([e[4][2] @ H[e[3]] for e in L_]), [e[0] for e in L_])
        return out

    def static(s, Fm, Fs=None, damp_lock=False):
        """Перемещения этажей от сил; Fm по 3 на этаж"""
        return np.linalg.solve(s.Kc, Fm)
    def gravity(s):
        F = np.zeros(6 * len(s.nd))
        for l in range(NL):
            q = s.L[l]; F[6 * s.key['c', l] + 2] -= q['Nc'] + q['Lc']
            for i in range(12):
                if ('i%d' % i, l) in s.key: F[6 * s.key['i%d' % i, l] + 2] -= q['Ni'][i] + q['Li'][i]
            for i in range(24):
                if ('f%d' % i, l) in s.key: F[6 * s.key['f%d' % i, l] + 2] -= q['Nf'][i] + q['Lf'][i]
        f = s.T.T @ F; nm = s.nm; us = s.lu.solve(f[nm:]); fm = f[:nm] + s.Psi[nm:].T @ f[nm:]; um = np.linalg.solve(s.Kc, fm); return um, s.T @ (s.Psi @ um + np.r_[np.zeros(nm), us])

# ---------- 6. ЗЕМЛЕТРЯСЕНИЕ: спектры 6-seismic.py и искусственные записи ----------
ZETA = .025
CASES = {'жёсткий': lambda T: S6.specB(np.asarray(T, float), 8, 1), 'мягкий': lambda T: S6.specB(np.asarray(T, float), 9, 2),
         'мягкий, длинные x2': lambda T: S6.specB(np.asarray(T, float), 9, 2) * np.where(np.asarray(T) > 4, 2., 1.)}      # доли g, затухание 2,5 %
TS = np.r_[np.geomspace(.05, 1, 40), np.geomspace(1.05, 16, 60)]
def resp_spec(A, dt, Ts=TS, zeta=ZETA):
    n = 2 ** int(np.ceil(np.log2(A.shape[1] + 120 / dt))); F = np.fft.rfft(A, n); w = 2 * PI * np.fft.rfftfreq(n, dt); out = np.zeros((A.shape[0], len(Ts)))
    for i, T in enumerate(Ts): w0 = 2 * PI / T; out[:, i] = w0 ** 2 * np.abs(np.fft.irfft(F * (-1 / (w0 ** 2 - w ** 2 + 2j * zeta * w0 * w)), n)).max(1)
    return out
def records(sa, n=11, dt=.01, seed=5, it=14):
    """n искусственных записей: случайные фазы, своя длительность, подгонка амплитуд под спектр по кругу"""
    rs = np.random.default_rng(seed); nt = int(150 / dt); t = np.arange(nt) * dt; w = np.fft.rfftfreq(nt, dt); tgt = sa(TS); env = []
    for q in range(n): t1, t2 = rs.uniform(6, 20), rs.uniform(40, 80); env.append(np.where(t < t1, (t / t1) ** 2, np.where(t < t2, 1, np.exp(-(t - t2) / rs.uniform(12, 25)))))
    env = np.array(env); Tw = 1 / np.maximum(w, 1e-3); amp = np.interp(np.log(np.clip(Tw, .02, 30)), np.log(TS), tgt); hp = 1 / (1 + (.045 / np.maximum(w, 1e-4)) ** 8); F = np.sqrt(np.maximum(w, .02)) * amp * hp * np.exp(1j * rs.uniform(0, 2 * PI, (n, len(w)))) * (w < 35)
    for k in range(it + 1):
        a = np.fft.irfft(F, nt) * env; F1 = np.fft.rfft(a) * hp; a = np.fft.irfft(F1, nt); S = resp_spec(a, dt)
        if k == 0: a_ = np.median(tgt / S); F *= a_; continue
        if k == it: break
        F = np.fft.rfft(a) * np.array([np.interp(np.log(np.clip(Tw, .05, 16)), np.log(TS), np.clip(tgt / s_, .4, 2.5)) for s_ in S])
    a *= np.median(tgt[TS > .3] / S.mean(0)[TS > .3]); return a, S

# ---------- 7. РАСЧЁТ ВО ВРЕМЕНИ ----------
def tha(m, ag, dt, C=None, al=.3, dirs=(1., 0.), zeta=ZETA, nmode=90, sub=2, every=4, full=True):
    """ag: записи x время, доли g. C: кН/(м/с)^al на каждый гаситель. Все записи идут сразу."""
    nr = ag.shape[0]; P, om = m.P[:, :nmode], m.om[:nmode]; Gm = (m.Gam[:nmode] @ np.array(dirs))[:, None]; h = dt / sub; nt = ag.shape[1]; iota = (m.iota @ np.array(dirs))[:, None]
    wd = om * math.sqrt(1 - zeta ** 2); e = np.exp(-zeta * om * h); s_, c_ = np.sin(wd * h), np.cos(wd * h)
    a11 = e * (c_ + zeta * om / wd * s_); a12 = e * s_ / wd; a21 = -e * om * om / wd * s_; a22 = e * (c_ - zeta * om / wd * s_)
    k2 = om * om; b0 = (1 - a11) / k2; b0v = -a21 / k2                                   # постоянная нагрузка внутри шага
    a11, a12, a21, a22, b0, b0v = [x[:, None] for x in (a11, a12, a21, a22, b0, b0v)]
    q = np.zeros((nmode, nr)); p = np.zeros_like(q); nd = 0 if C is None else len(C); f = np.zeros((nd, nr)); en = np.zeros(nr); Bq = P.T @ m.B if nd else np.zeros((nmode, 0)); stroke = np.zeros((nd, nr)); vmax = np.zeros((nd, nr)); disp = np.zeros((nd, nr)); f2 = np.zeros((nd, nr)); v2 = np.zeros((nd, nr))
    if nd: Kd = np.linalg.inv(m.Floc + np.eye(nd) / m.kb); kd = np.diag(Kd)[:, None] * h; Ko = (Kd - np.diag(np.diag(Kd))) * h; Kd = Kd * h; C = np.asarray(C, float)[:, None]; pw = 1 / al; kv = kd / C ** pw
    fl = np.arange(3 * (NL - 1)); hs = np.diff(zf)[:, None]; Mm = m.M; zc = zf[1:, None]; pk = {}
    rows = m.rows() if full else {}; rw = {}
    for k, v in rows.items():
        A, H, lab = v
        if k in ('Ni', 'Nf', 'Mf1'): ii = [i for i, l in enumerate(lab) if min(abs(l[1] - z0) for z0 in Z) < .1]; A, H, lab = A[ii], H[ii], [lab[i] for i in ii]
        rw[k] = (A[:, :nmode], H, lab)
    def upd(key, x): x = np.abs(x); pk[key] = x if key not in pk else np.maximum(pk[key], x)
    MP = Mm @ P; Mi = Mm @ iota; w = m.w[1:, None]
    for i in range(nt - 1):
        for j in range(sub):
            agm = (ag[:, i] + (ag[:, i + 1] - ag[:, i]) * (j + .5) / sub) * g; load = -Gm * agm
            if nd:
                dv = Bq.T @ p; rhs = f + Kd @ dv - Ko @ (np.sign(f) * np.abs(f / C) ** pw); ar = np.maximum(np.abs(rhs), 1e-4); x = np.minimum(ar, (ar / kv) ** al)
                for _ in range(4): xp = x ** (pw - 1); x = np.maximum(x - (x + kv * xp * x - ar) / (1 + kv * pw * xp), 1e-5)
                f1 = np.sign(rhs) * x; fm = (f + f1) / 2; f = f1; vd = np.sign(f) * (x / C) ** pw; load = load - Bq @ fm; en += (fm * dv).sum(0) * h; disp += vd * h; stroke = np.maximum(stroke, np.abs(disp)); vmax = np.maximum(vmax, np.abs(vd)); f2 += f * f; v2 += vd * vd
            q, p = a11 * q + a12 * p + b0 * load, a21 * q + a22 * p + b0v * load
        if i % every: continue
        u = P @ q; x, y, t = u[0::3], u[1::3], u[2::3]; upd('ux', x); upd('uy', y)
        d = np.diff(np.vstack([np.zeros((3, nr)), u]).reshape(NL, 3, nr), axis=0) / hs[:, None]; upd('dc', np.hypot(d[:, 0], d[:, 1])); Rl = R(zf[1:])[:, None]; upd('de', np.maximum(np.hypot(d[:, 0], np.abs(d[:, 1]) + Rl * np.abs(d[:, 2])), np.hypot(np.abs(d[:, 0]) + Rl * np.abs(d[:, 2]), d[:, 1])))
        qa = -2 * zeta * om[:, None] * p - k2[:, None] * q - Gm * (ag[:, i] * g) - (Bq @ f if nd else 0); ac = P @ qa + iota * (ag[:, i] * g); upd('ax', np.hypot(ac[0::3], ac[1::3]) / g)
        F = MP @ qa + Mi * (ag[:, i] * g); Fx, Fy, Ft = F[0::3], F[1::3], F[2::3]; Vx, Vy = Fx[::-1].cumsum(0)[::-1], Fy[::-1].cumsum(0)[::-1]; upd('V', np.hypot(Vx, Vy)); upd('Tq', Ft[::-1].cumsum(0)[::-1])
        upd('M', np.hypot((Fx * zc).sum(0) - (w * x).sum(0), (Fy * zc).sum(0) - (w * y).sum(0)))
        for k, (A, H, _) in rw.items():
            r = A @ q + (H @ f if nd else 0)
            if k == 'Mc1': r1 = r
            elif k == 'Mc2': upd('Mc', np.hypot(r1, r))
            elif k == 'Vc1': r2 = r
            elif k == 'Vc2': upd('Vc', np.hypot(r2, r))
            else: upd(k, r)
    pk['lab'] = {k: v[2] for k, v in rw.items()}
    if nd: pk.update(F=x * 0 + np.abs(f), stroke=stroke, vmax=vmax, Fmax=C * vmax ** al, Ed=en, frms=np.sqrt(f2), vrms=np.sqrt(v2))
    return pk
av = lambda x: x.mean(-1)                                                          # среднее по записям
def rsa(m, sa, dirs=(1., 0.), nm=90):
    """Спектральный метод, полная квадратичная комбинация близких форм"""
    T, om = m.Tn[:nm], m.om[:nm]; G = m.Gam[:nm] @ np.array(dirs); A = sa(T) * g; r = om[None] / om[:, None]; z = ZETA; rho = 8 * z * z * (1 + r) * r ** 1.5 / ((1 - r * r) ** 2 + 4 * z * z * r * (1 + r) ** 2); P = m.P[:, :nm]
    cq = lambda X: np.sqrt(np.einsum('ij,jk,ik->i', X, rho, X)); u = P * (G * A / om ** 2); F = (m.M @ P) * (G * A); w = m.w[1:]; x = u[0::3]; y = u[1::3]
    V = np.hypot(cq(F[0::3].sum(0)[None])[0], cq(F[1::3].sum(0)[None])[0]); M = np.hypot(*[cq(((F[q::3] * zf[1:, None]).sum(0) + (w[:, None] * u[q::3]).sum(0))[None])[0] for q in (0, 1)])
    d = [np.diff(np.vstack([np.zeros(nm), u[q::3]]), axis=0) / np.diff(zf)[:, None] for q in (0, 1)]; return dict(V=V, M=M, top=np.hypot(cq(x)[-1], cq(y)[-1]), drift=np.hypot(cq(d[0]), cq(d[1])))
def damping(m, ceq, n=9):
    """Затухание форм с вязкими гасителями ceq (кН*с/м) через упругие крепления: собственные числа полной системы"""
    nmode = 60; P, om = m.P[:, :nmode], m.om[:nmode]; Bq = P.T @ m.B; nd = len(ceq); Kd = np.linalg.inv(m.Floc + np.eye(nd) / m.kb)
    A = np.block([[np.zeros((nmode, nmode)), np.eye(nmode), np.zeros((nmode, nd))], [-np.diag(om ** 2), -np.diag(2 * ZETA * om), -Bq], [np.zeros((nd, nmode)), Kd @ Bq.T, -Kd / np.asarray(ceq)[None, :]]])
    lam, X = np.linalg.eig(A); k = lam.imag > .05; lam, X = lam[k], X[:, k]; o = np.argsort(np.abs(lam)); lam, X = lam[o], X[:, o]
    r = [(2 * PI / abs(l), -l.real / abs(l), int(np.argmax(np.abs(X[:nmode, i])))) for i, l in enumerate(lam)]; return r[:n]

def brief(tag, m, pk):
    s = '%-26s T %.2f/%.2f/%.2f | V %.0f МН | M %.1f | верх %.2f м | перекос центр 1/%.0f (%.0f м) край 1/%.0f | уск. верха %.2f g, 200 м %.2f' % (tag, m.Tn[0], m.Tn[2], m.Tn[5], av(pk['V'])[0] / 1e3, av(pk['M'][None])[0] / 1e6 if pk['M'].ndim == 1 else pk['M'].mean() / 1e6, av(np.hypot(pk['ux'], pk['uy']))[-1], 1 / av(pk['dc']).max(), zf[av(pk['dc']).argmax()], 1 / av(pk['de']).max(), av(pk['ax'])[-2], av(pk['ax'])[np.abs(zf[1:] - 200).argmin()])
    if 'Mc' in pk: s += ' | ядро M0 %.1f' % (av(pk['Mc'])[0] / 1e6)
    if 'Fmax' in pk: s += ' | гасители F %.1f МН, ход ±%.0f мм, v %.2f' % (av(pk['Fmax']).max() / 1e3, av(pk['stroke']).max() * 1e3, av(pk['vmax']).max())
    say(s)

# ---------- 8. МОДЕЛЬ ДЛЯ СТРАНИЦЫ, РЕНДЕРА И CAD ----------
RIG, DB = (), (1, 2, 3, 4, 5, 6)                                                    # жёстких радиальных ферм нет; гасители в шести поясах, 90-336 м
F0, ALF = 4e3, .3; CN = F0 / .3 ** ALF                                              # кН на узел при 0,3 м/с (два гасителя по 2 МН); степень
def scheme(**kw): return Model(True, **{**dict(rigid=RIG, damp=DB, damp_in=DB), **kw})
def inside(p, r, gap=.37):                                                           # сдвинуть точку внутрь, если стекло ближе
    a = math.degrees(math.atan2(p[1], p[0])); m_ = float(rg(a, p[2])) - gap - r; q = math.hypot(p[0], p[1]); return p if q <= m_ else np.array([p[0] * m_ / q, p[1] * m_ / q, p[2]])
def build():
    cols = [dict(id=c['id'], segs=[(P3(KR * R(Z[k]), c['d'], Z[k]), P3(KR * R(Z[k + 1]), c['d'], Z[k + 1]), CI[k]) for k in range(8)] + ([(P3(KR * R(384), c['d'], 384), P3(KR * R(c['top']), c['d'], c['top']), CI[8])] if c['top'] > 385 else [])) for c in IC]
    posts = [dict(id=c['id'], segs=c['segs']) for c in FC] + [dict(id='В10%+04d' % d, segs=[(P3(9.75, d, 384), P3(9.75, d, v10top(d)), .2)]) for d in V10]
    br, dm = [], []; bar = lambda a, b, r, k: br.append((k, np.array(a, float), np.array(b, float), r))
    def arc(a, b, r, k, parts=2):                                                    # балка вдоль стекла: ломаная из двух частей, если прямая выходит к стеклу
        m_ = (a + b) / 2; q = inside(m_, r)
        if q is m_: bar(a, b, r, k)
        else: bar(a, q, r, k); bar(q, b, r, k)
        return q
    for l in range(1, NL):                                                            # кольцевая балка каждого этажа, в садах её нет
        z = zf[l]
        for i, c in enumerate(FC):
            e = FC[(i + 1) % 24]; vw = void(FL[l]) if l < 100 else 0
            if min(c['top'], e['top']) < z + .5: continue
            pa, pb = fpos(c, z - .4), fpos(e, z - .4)
            if vw and any(abs(wrap(math.degrees(math.atan2(p[1], p[0])) - phi(z))) < vw for p in (pa, pb)): continue
            arc(pa, pb, .25, 'ring')
    for k in range(8):
        zt, zb = Z[k + 1] - .4, Z[k + 1] - BH[k] + .4
        for i, c in enumerate(FC):                                                    # фасадная ферма пояса: раскосы домиком к середине верхнего пояса
            e = FC[(i + 1) % 24]; u, v, a, b = fpos(c, zt), fpos(e, zt), fpos(c, zb), fpos(e, zb); m_ = inside((u + v) / 2, .25); bar(a, m_, .22, 'belt'); bar(b, m_, .22, 'belt')
        for i, c in enumerate(IC):
            p, q = ipos(c, zt), ipos(IC[(i + 1) % 12], zt); bar(p, q, .2, 'ring12')   # лёгкая связка внутренних колонн
            if k in DB:
                d = c['d']; rc = gcore(zb) + .36; rin = Rc(zt); e, f, a, u = P3(rc, d, zb), P3(rc, d, zt), P3(Rc(zb) - CI[k] - .45, d, zb), P3(rin - CI[k] - .45, d, zt); m_ = (f + u) / 2
                bar(e, a, .3, 'out'); bar(f, u, .3, 'out'); bar(e, m_, .3, 'out'); bar(a, m_, .3, 'out')                                             # радиальная ферма «домиком», проход под вершиной
                # воротник вокруг колонны: ферма держит его, колонна проходит свободно; два гасителя между воротником и консолькой колонны
                n = P3(1, d + 90, 0); w = CI[k] + .4; zm = zb + .5
                for sgn in (1, -1):
                    s1 = P3(rin, d, zt) + sgn * w * n - [0, 0, .3]; bar(u, s1, .2, 'out'); s0 = P3(Rc(zb), d, zm) + sgn * w * n; dm.append((s0, s1 - [0, 0, .25], .2)); bar(P3(Rc(zb), d, zm) + sgn * (CI[k] - .1) * n, s0, .18, 'out')
                g1, g2 = FC[(2 * i - 1) % 24], FC[2 * i]; top = inside((fpos(g1, zt) + fpos(g2, zt)) / 2, .25); rt = math.hypot(*top[:2]); zl = zb + 1.2; tip = min(rt, min(float(rg(d, z_)) for z_ in np.linspace(zb, zt, 5)) - .85)
                for sgn in (1, -1): bar(P3(rin, d, zt) + sgn * w * n - [0, 0, .3], P3(tip, d, zl) + sgn * .35 * n, .2, 'out'); lo = P3(Rc(zb), d, zb) + sgn * (w + .45) * n; bar(a, lo, .2, 'out'); bar(lo, P3(tip, d, zl) + sgn * .35 * n, .2, 'out'); bar(lo, P3(rin, d, zt) + sgn * w * n - [0, 0, .3], .15, 'out'); dm.append((P3(tip, d, zl) + sgn * .35 * n, P3(tip, d, zt - .2) + sgn * .35 * n, .18))
    for z in (412., 420., 428.):                                                       # «нос» выше 404 м: кольцо по фасаду и распорки к внутренним колоннам
        for i, c in enumerate(FC):
            e = FC[(i + 1) % 24]; j = IC[((i + 1) // 2) % 12]
            if min(c['top'], e['top']) > z + .3: arc(fpos(c, z), fpos(e, z), .18, 'top')
            if min(c['top'], j['top']) > z + .3: bar(ipos(j, z), fpos(c, z), .15, 'top')
    for l in range(96, NL):                                                            # стальное кольцо r=10: балки этажей и связи
        z = zf[l] - .4
        for a, b in zip(V10[:-1], V10[1:]):
            if b - a > 30 or min(v10top(a), v10top(b)) < z: continue
            bar(P3(9.75, a, z), P3(9.75, b, z), .16, 'r10')
            if a in (-120, -75, 38, 79): bar(P3(9.75, a, max(z - 3.6, 384)), P3(9.75, b, z), .13, 'r10')
    Ti = [c['segs'][-1][1] for c in cols]
    for i in range(1, 6): bar(Ti[i], Ti[12 - i], .25, 'roof')
    for i in range(6): bar(Ti[i], Ti[i + 1], .25, 'roof'); bar(Ti[(12 - i) % 12], Ti[11 - i], .25, 'roof')
    for i, c in enumerate(FC):
        e = FC[(i + 1) % 24]
        if max(c['top'], e['top']) > 385: arc(c['segs'][-1][1], e['segs'][-1][1], .18, 'roof')
    return cols, posts, br, dm
def geometry_report(write=False):
    cols, posts, br, dm = build(); say('ГЕОМЕТРИЯ')
    def clear(a, b, r):                                                                # зазоры поверхности стержня до стекла, среза, ядра
        t = np.linspace(0, 1, 121)[:, None]; p = a + t * (b - a); gl = sl = co = 9e9
        for w in np.arange(24) * PI / 12:
            x, y = p[:, 0] + r * math.cos(w), p[:, 1] + r * math.sin(w); gl = min(gl, (rg(np.degrees(np.arctan2(y, x)), p[:, 2]) - np.hypot(x, y)).min()); k = p[:, 2] > 384; sl = min(sl, (rim(x[k]) - p[k, 2]).min() if k.any() else 9e9)
        for q in CORE2:
            k = (p[:, 2] > q[0] + .01) & (p[:, 2] < q[1] - .01)
            if k.any(): co = min(co, (np.hypot(p[k, 0] - q[2], p[k, 1] - q[3]) - q[4] - r).min())
        return gl, sl, co
    S = lambda L: np.array([clear(*s_[-3:]) for s_ in L]).min(0)
    groups = [('внутренние колонны', [s for c in cols for s in c['segs']]), ('фасадные колонны', [s for c in FC for s in c['segs']]), ('стойки кольца r=10', [s for c in posts[24:] for s in c['segs']]), ('балки и фермы', [b[1:] for b in br]), ('гасители', dm)]
    for n_, L in groups: q = S(L); say('  %-20s шт. %4d | до стекла %.2f, до среза %s, до ядра %.2f м' % (n_, len(L), q[0], '%.2f' % q[1] if q[1] < 1e3 else '-', q[2]))
    ti, ki, ov = [], [], []
    for c in FC:
        v = [(b - a) / np.linalg.norm(b - a) for a, b, _ in c['segs']]; ti.append([math.degrees(math.acos(x[2])) for x in v]); ki.append([math.degrees(math.acos(min(1, x @ y))) for x, y in zip(v[:-1], v[1:])]); z_ = np.arange(0, 384, 2.)
        ov.append(max(float(rg(math.degrees(math.atan2(*fpos(c, z)[1::-1])), z)) - math.hypot(*fpos(c, z)[:2]) for z in z_))
    say('  наклон фасадных колонн до %.1f°, перелом в поясе до %.1f° (%s), от оси колонны до стекла до %.1f м' % (max(map(max, ti)), max(map(max, ki)), FC[int(np.argmax([max(k) for k in ki]))]['id'], max(ov)))
    d2 = min(np.linalg.norm(fpos(c, z)[:2] - ipos(i, z)[:2]) - c['r'][min(bay(z), 8)] - CI[min(bay(z), 8)] for c in FC for i in IC for z in np.arange(0, 384, 4.)); say('  фасадная колонна до внутренней, в свету не меньше %.2f м' % d2)
    for n_, a in (('главный, азимут 135', -45), ('второй, 255', 195), ('служебный, 15', 75)):
        w = sorted((abs(wrap(c['ang'][0] - a)), c['id'], fpos(c, 0)) for c in FC)[:2]; u = np.array([-math.sin(a * D), math.cos(a * D)]); s_ = [abs(q[2][:2] @ u) for q in w]; w_ = sum(c['r'][0] for c in FC if c['id'] in (w[0][1], w[1][1])); say('  вход %s: %s и %s, в свету %.1f м' % (n_, w[0][1], w[1][1], sum(s_) - w_))
    say('  вертушки главного входа (r 1,45 м): до колонн в свету %.2f м' % min(np.linalg.norm(fpos(c, z)[:2] - P3(22.6, e, 0)[:2]) - 1.45 - c['r'][0] for c in FC for e in (-50, -40) for z in (0, 1.3, 2.6)))
    say('  верх фасадных колонн, м:', ' '.join('%s:%.0f' % (c['id'][2:], c['top']) for c in FC)); say('  колонны в садах:', '; '.join('%d м: %d' % (Z[k], sum(abs(wrap(c['d'] - phi(Z[k]))) < GARD.get(k, (30, 1))[0] for c in FC)) for k in range(8)))
    r2 = lambda v: round(float(v), 2); sg = lambda s_: dict(a=[r2(v) for v in s_[0]], b=[r2(v) for v in s_[1]], r=r2(s_[2])); out = dict(columns=[dict(id=c['id'], segs=[sg(s_) for s_ in c['segs']]) for c in cols], posts=[dict(id=c['id'], segs=[sg(s_) for s_ in c['segs']]) for c in posts], braces=[sg(b[1:]) for b in br], core=[dict(z0=c[0], z1=c[1], cx=c[2], cy=c[3], r=c[4], t=c[5]) for c in CORE2], dampers=[sg(d_) for d_ in dm])
    old = json.load(open(os.path.join(HERE, '../page/structure-v1.json'))); df = max(abs(np.array(s_[k]) - np.array(t_[k])).max() for a, b in zip(out['columns'], old['columns']) for s_, t_ in zip(a['segs'], b['segs']) for k in 'ab'); say('  внутренние колонны против версии 1: наибольшая разница %.2f м, сегментов поровну: %s' % (df, all(len(a['segs']) == len(b['segs']) for a, b in zip(out['columns'], old['columns']))))
    say('  стержней: posts %d, braces %d, dampers %d' % (len(posts), len(br), len(dm)))
    if write: json.dump(out, open(os.path.join(HERE, '../page/structure.json'), 'w'), ensure_ascii=False, separators=(',', ':')); say('  записано page/structure.json')
    return out

if __name__ == '__main__' and 'geom' in sys.argv: geometry_report('write' in sys.argv)

# ---------- 9. ПРОВЕРКИ СЕЧЕНИЙ ----------
FY, FC_, FYR = 440e3, 60e3, 500e3                                                   # кПа: сталь труб S460, бетон C70-C80 (цилиндр), арматура
def cfst(k, L, c=None):
    """Труба с бетоном: сжатие с продольным изгибом, растяжение (только сталь), изгиб. Грубо, по идее Еврокода 4, по памяти"""
    r, t = (c['r'][k], c['t'][k]) if c else (CF[k], TF[k]); q = fcol(k, c); Npl = q['As'] * FY + q['Ac'] * FC_; Ncr = PI ** 2 * q['EI'] / L ** 2; lam = math.sqrt(Npl / Ncr); f = .5 * (1 + .21 * (lam - .2) + lam ** 2); chi = min(1, 1 / (f + math.sqrt(max(f * f - lam ** 2, 0)))); Mpl = FY * ((2 * r) ** 3 - (2 * r - 2 * t) ** 3) / 6 * 1.05
    return Npl, chi, q['As'] * FY, Mpl
def core_cap(core, z, N, rho=.02):
    """Предельный момент ядра (плоское сечение, кольца вместе, проёмы 20 %, арматура rho) при продольной силе N, кН"""
    a = np.arange(720) * .5 * D; xs, As, Ac = [], [], []
    for c in [c for c in core if c[0] <= min(z, 399) < c[1] and not (c[0] == 138 and z < 144)]: rm = c[4] - c[5] / 2; dA = rm * c[5] * .5 * D * .8; xs.append(rm * np.cos(a)); As.append(np.full(720, dA * rho)); Ac.append(np.full(720, dA))
    x, As, Ac = map(np.concatenate, (xs, As, Ac)); best = None
    for c in np.linspace(x.min(), x.max(), 400):
        p = x > c; n = (Ac[p] * .85 * FC_ + As[p] * FYR).sum() - (As[~p] * FYR).sum(); m_ = ((Ac[p] * .85 * FC_ + As[p] * FYR) * x[p]).sum() - (As[~p] * FYR * x[~p]).sum()
        if best is None or abs(n - N) < best[0]: best = (abs(n - N), m_)
    return best[1]

# ---------- 10. ВТОРОЙ СПОСОБ: плоская модель «ядро + труба», ручные формулы жёсткости, без пространственной матрицы ----------
def planar(v2=True, core=None):
    core = core or CORE2; n = NL - 1; K = np.zeros((3 * NL, 3 * NL)); w = np.array([q['W'] for q in loads(v2, core)])
    for l in range(n):
        z = zf[l] + .1; h = zf[l + 1] - zf[l]; k = min(bay(z), 8); cs = [c for c in core if c[0] <= min(z, 399) < c[1]]; EIc = EC * .7 * sum(map(ringI, cs)) * (1 if z < 384 else 1.3); GAc = EC / 2.4 * sum(map(ringA, cs)) * .4 * .7
        act = [c for c in FC if c['top'] >= zf[l + 1] - .5]; ps = [fpos(c, z)[:2] for c in act]; EIt = sum(fcol(k, c)['EA'] * p[0] ** 2 for c, p in zip(act, ps)) - sum(fcol(k, c)['EA'] * p[0] for c, p in zip(act, ps)) ** 2 / sum(fcol(k, c)['EA'] for c in act); Lb = 15 * D * np.mean([math.hypot(*p) for p in ps]); Ic = np.mean([fcol(k, c)['EI'] for c in act]) / ES
        nb = len(act) - (2 * void(FL[l]) / 15 if void(FL[l]) else 0); GAt = .5 * nb * 12 * ES / (h * (h / Ic + Lb / RB['I'])) * 1.0
        if FL[l]['belt']: Ld = math.hypot(h, Lb); GAt = .5 * len(act) * 2 * ES * .035 * (Lb / Ld) ** 2 * h / Ld
        for EI, GA, r in ((EIc, GAc, 1), (EIt, GAt, 2)):                              # перемещение общее, поворот у ядра и у трубы свой
            f = 12 * EI / GA / h ** 2; c = EI / h ** 3 / (1 + f); ke = c * np.array([[12, 6 * h, -12, 6 * h], [6 * h, (4 + f) * h * h, -6 * h, (2 - f) * h * h], [-12, -6 * h, 12, -6 * h], [6 * h, (2 - f) * h * h, -6 * h, (4 + f) * h * h]]); ix = [3 * l, 3 * l + r, 3 * l + 3, 3 * l + 3 + r]; K[np.ix_(ix, ix)] += ke
        P = w[l + 1:].sum() / h; ix = [3 * l, 3 * l + 3]; K[np.ix_(ix, ix)] += -P * np.array([[1, -1], [-1, 1]])
    fr = np.arange(3, 3 * NL); u = [i for i, q in enumerate(fr) if q % 3 == 0]; t = [i for i, q in enumerate(fr) if q % 3]; K = K[np.ix_(fr, fr)]; Kc = K[np.ix_(u, u)] - K[np.ix_(u, t)] @ np.linalg.solve(K[np.ix_(t, t)], K[np.ix_(t, u)]); m_ = w[1:] / g
    lam, P = eigh(Kc, np.diag(m_)); T = 2 * PI / np.sqrt(lam); G = P.T @ m_; return T, P, G, w
def planar_rsa(T, P, G, w, sa, nm=40):
    A = sa(T[:nm]) * g; F = P[:, :nm] * w[1:, None] / g * (G[:nm] * A); u = P[:, :nm] * (G[:nm] * A * (T[:nm] / 2 / PI) ** 2); s_ = lambda x: math.sqrt((x ** 2).sum()); return s_(F.sum(0)), s_((F * zf[1:, None]).sum(0) + (u * w[1:, None]).sum(0)), s_(u[-1])

# ---------- 11. ПРОГОНЫ ----------
_AG = {}
def job(a):
    name, kind, kw, case, dirs, cf, full = a
    if case not in _AG: _AG[case] = records(CASES[case])[0]
    m = Model(False, **kw) if kind == 1 else scheme(**kw); C = None
    if m.tips: C = np.full(len(m.tips), CN) * cf if not isinstance(cf, tuple) else np.array([CN * cf[1] if t[1] in cf[0] else CN for t in m.tips])
    pk = tha(m, _AG[case], .01, C, ALF, dirs, full=full); pk['T'] = m.Tn[:9]; pk['w'] = m.w; pk['tips'] = [t[0] for t in m.tips]
    if m.tips: pk['ceq'] = pk['frms'].mean(1) / np.maximum(pk['vrms'].mean(1), 1e-6); pk['zeta'] = damping(m, pk['ceq'])
    return a, pk
def wind_case(m, ceq_on=True, zeta0=.015, water=0.):
    """Срыв вихрей, приём Еврокода 1 (прил. E) как в 3-structure.js; гасители линеаризованы по амплитуде"""
    b = 2 * R(300.); St = .18; T = m.Tn[0]; p = m.P[:, 0]; ph = np.hypot(p[0::3], p[1::3]); ph = ph / ph[-1]; me = (m.w[1:] / g * ph ** 2).sum() / (ph ** 2 * np.diff(zf)).sum(); lamb = 2 ** (2 + ALF) * math.gamma(1 + ALF / 2) ** 2 / math.gamma(2 + ALF)
    nt = len(m.tips); y = .3; zadd = 0.
    for it in range(60):
        if nt and ceq_on:
            nmode = 40; Bq = m.P[:, :nmode].T @ m.B; Kd = np.linalg.inv(m.Floc + np.eye(nt) / m.kb); sc = y / np.hypot(p[0::3], p[1::3])[-1]; w = m.om[0]
            if it == 0: ceq = np.full(nt, 1e5)
            vd0 = 1j * w * Bq[0] * sc; A = 1j * w * np.eye(nt) + Kd / ceq[None, :]; f = np.linalg.solve(A, Kd @ vd0); v = np.abs(f) / ceq; ceq = np.exp(.6 * np.log(ceq) + .4 * np.log(lamb / PI * CN * np.maximum(v, 1e-6) ** (ALF - 1))); E = .5 * (np.abs(f) ** 2 / ceq).sum(); zadd = E / (w * w * sc ** 2) / w
        z_ = zeta0 + water + zadd; Sc = 4 * PI * z_ * me * 1e3 / (1.25 * b * b); y1 = b / St ** 2 / Sc * .13 * .6 * .3; y = .5 * y + .5 * y1
    a_ = m.om[0] ** 2 * y; return dict(T=T, Vcr=b / T / St, z=z_, y=y, a=a_ / 9.81 * 1e3, F=(np.abs(f).max() if nt and ceq_on else 0), d=(v.max() / m.om[0] * 1e3 if nt and ceq_on else 0))
def wind_static(m):
    V0, k = 54.5e3, .48 / .77; fw = np.array([.48 * np.interp(z, [5, 100, 200, 300, 480], [.5, 1.6, 2.1, 2.5, 2.75]) * 2 * R(z) * h for z, h in zip(zf[1:], np.r_[np.diff(zf[1:]), 14])]); fw *= V0 * k / fw.sum(); out = []
    for q in (0, 1): F = np.zeros(m.nm); F[q::3] = fw; u = np.linalg.solve(m.Kc, F); x = u[q::3]; out.append((x[-1], (np.diff(np.r_[0, x]) / np.diff(zf)).max(), (fw * zf[1:]).sum()))
    return max(out)
def main():
    from multiprocessing import Pool
    t0 = time.time(); geometry_report('write' in sys.argv); a, b = Model(False), scheme(); v1n = Model(False, crown=False, ringbelts=False)
    say('\nВЕС с половиной полезной: версия 1 %.2f ГН, версия 2 %.2f ГН' % (a.w.sum() / 1e6, b.w.sum() / 1e6))
    cs = lambda core: sum(ringA(c) * (min(c[1], 1e3) - c[0]) for c in core); fs = sum(fcol(min(bay(s_[0][2]), 8), c)['As'] * np.linalg.norm(s_[1] - s_[0]) for c in FC for s_ in c['segs']) * 7.85; say('  бетон стен ядра: %.0f -> %.0f м3; сталь труб фасадных колонн %.0f т; кольцевые балки %.0f т; радиальных ферм 48 -> %d' % (cs(CORE1), cs(CORE2), fs, sum(RB['A'] * 7.85 * 2 * PI * R(z) * .93 for z in zf[1:]), 12 * len(DB)))
    say('\nФОРМЫ: период, доли массы по X и Y')
    for n, m in (('версия 1 как у конструктора', v1n), ('версия 1 полная', a), ('версия 2', b)): say('  %-28s' % n, '; '.join('%.2f с (%.2f/%.2f %s)' % q for q in m.info(7)))
    Fl = S6.flex()[0]; T6 = S6.modes(Fl)[0]; say('ВТОРОЙ СПОСОБ: версия 1 по 6-seismic.py без P-дельты: %.2f / %.2f / %.2f с' % tuple(T6[:3]))
    P2 = planar(); say('  версия 2, плоская «ядро + труба»: %s с против %s с' % (' / '.join('%.2f' % t for t in P2[0][:3]), ' / '.join('%.2f' % b.Tn[i] for i in (0, 2, 5))))
    for c in CASES: q = rsa(b, CASES[c]); r_ = planar_rsa(*P2, CASES[c]); q1 = rsa(a, CASES[c]); say('  %-20s спектр, без гасителей: версия 1 V %.0f МН M %.1f верх %.2f | версия 2 V %.0f, M %.1f, верх %.2f | версия 2 плоская V %.0f, M %.1f, верх %.2f' % (c, q1['V'] / 1e3, q1['M'] / 1e6, q1['top'], q['V'] / 1e3, q['M'] / 1e6, q['top'], r_[0] / 1e3, r_[1] / 1e6, r_[2]))
    for c in CASES: ag, S = records(CASES[c]); e = S / CASES[c](TS); say('  записи «%s»: среднее/спектр %.2f-%.2f, отдельные %.2f-%.2f при T 0,1-12 с; пик %.2f g' % (c, *[f(e.mean(0)[(TS > .1) & (TS < 12)]) for f in (np.min, np.max)], *[f(e[:, (TS > .1) & (TS < 12)]) for f in (np.min, np.max)], np.abs(ag).max(1).mean()))
    X, Y = (1., 0.), (0., 1.); J = [('в1', 1, {}, c, d, 1., True) for c in CASES for d in (X, Y)] + [('в2', 2, {}, c, d, 1., True) for c in CASES for d in (X, Y)]; s_ = 'мягкий'
    J += [('в2 без гасителей', 2, dict(damp=(), damp_in=()), s_, X, 1., True)] + [('в2 жёсткие фермы вместо гасителей', 2, dict(rigid=(1, 2, 4, 6), damp=(), damp_in=()), s_, X, 1., True)]
    J += [(n, 2, kw, s_, X, cf, False) for n, kw, cf in (('сила гасителей +15 %', {}, 1.15), ('сила гасителей -15 %', {}, .85), ('не работает половина (азимуты через один)', {}, (range(0, 12, 2), 1e-3)), ('не работает треть с одной стороны', {}, (range(0, 4), 1e-3)), ('ядро треснуло 0,5', dict(crack=.5), 1.), ('ядро целое 1,0', dict(crack=1.), 1.), ('основание 4e10 кН·м/рад', dict(base=4e10), 1.), ('основание 1,5e10', dict(base=1.5e10), 1.), ('сдвиг массы 5 % ширины', dict(ecc=.05), 1.), ('крепления вдвое мягче', dict(kb=.32e6), 1.), ('балки фасада x0,5', dict(beams=.5), 1.), ('гасители и в поясе 379-384', dict(damp=(*DB, 7), damp_in=(*DB, 7)), 1.), ('только 4 пояса паспорта', dict(damp=(1, 2, 4, 6), damp_in=(1, 2, 4, 6)), 1.), ('уступ 288 как был (ядро v1)', dict(core=CORE1[:-1] + CORE2[-1:]), 1.), ('с внутренними кольцевыми фермами', dict(ringbelts=True), 1.))]
    ca = os.environ.get('KUN_CACHE')                                                  # необязательно: файл, чтобы не считать записи заново
    if ca and os.path.exists(ca): import pickle; RS = pickle.load(open(ca, 'rb'))
    else:
        with Pool(os.cpu_count() or 2) as p: RS = p.map(job, J, chunksize=1)
        if ca: import pickle; pickle.dump(RS, open(ca, 'wb'))
    say('\nВО ВРЕМЕНИ, 11 записей, среднее наибольших (в скобках наибольшая запись); упругая конструкция'); by = {}
    for (n, k, kw, c, d, cf, fu), q in RS:
        by[n, c, d] = q; W = q['w'].sum(); top = np.hypot(q['ux'], q['uy'])[-1]; i = av(q['dc']).argmax(); t = '%-34s %-19s %s T1 %.2f | V %.0f (%.0f) МН = %.0f %% | M %.1f (%.1f) | верх %.2f (%.2f) м | перекос 1/%.0f (1/%.0f) на %.0f м, край 1/%.0f | ускорение 400 м %.2f, 200 м %.2f g' % (n, c, 'X' if d == X else 'Y', q['T'][0], av(q['V'])[0] / 1e3, q['V'][0].max() / 1e3, 100 * av(q['V'])[0] / W, q['M'].mean() / 1e6, q['M'].max() / 1e6, top.mean(), top.max(), 1 / av(q['dc']).max(), 1 / q['dc'].max(), zf[i], 1 / av(q['de']).max(), av(q['ax'])[-2], av(q['ax'])[np.abs(zf[1:] - 200).argmin()])
        if 'Fmax' in q: t += ' | гаситель %.1f (%.1f) МН на узел, ход %.0f (%.0f) мм, %.2f м/с; затухание %s' % (av(q['Fmax']).max() / 1e3, q['Fmax'].max() / 1e3, av(q['stroke']).max() * 1e3, q['stroke'].max() * 1e3, q['vmax'].max(), ' '.join('%.1fс:%.1f%%' % (x[0], x[1] * 100) for x in q['zeta'][:7]))
        say(' ', t)
    q = by['в2', s_, X]; tp = np.array(q['tips']); say('  по поясам (мягкий, X): ', '; '.join('%d м: %.1f МН, ход %.0f мм' % (Z[k + 1], av(q['Fmax'])[tp == k].max() / 1e3, av(q['stroke'])[tp == k].max() * 1e3) for k in DB), '| поглощено %.0f МДж' % (q['Ed'].mean() / 1e3))
    env = lambda n, c, key: np.maximum(av(by[n, c, X][key]), av(by[n, c, Y][key]))
    say('  перекос этажа по высоте, мягкий: м | в1 | в2:', '; '.join('%d: 1/%.0f | 1/%.0f' % (z, *(1 / env(n, s_, 'dc')[np.abs(zf[1:] - z).argmin()] for n in ('в1', 'в2'))) for z in (27, 90, 140, 150, 200, 262, 270, 292, 334, 370, 386, 400)))
    say('  кручение: край/центр по перекосу в1 %.3f, в2 %.3f; крутящий момент внизу в1 %.2f, в2 %.2f ГН·м; с массой, сдвинутой на 5 %%: край 1/%.0f' % (*[(env(n, s_, 'de') / env(n, s_, 'dc'))[zf[1:] > 40].max() for n in ('в1', 'в2')], *[env(n, s_, 'Tq')[0] / 1e6 for n in ('в1', 'в2')], 1 / av(by['сдвиг массы 5 % ширины', s_, X]['de']).max()))
    # усилия
    va = {c: .3 * .7 * S6.specB(np.array([.4]), 8 if c == 'жёсткий' else 9, 1 if c == 'жёсткий' else 2)[0] for c in CASES}   # вертикальный толчок: 0,7 горизонтального, 30 % одновременно, период колонн около 0,4 с
    say('\nКОЛОННЫ: сила веса и толчка, МН; вертикальный толчок добавляет к весу ±', ' '.join('%.2f' % v for v in va.values()))
    def colN(m, i, k, fac): L = m.L; key = ('Nf', 'Lf') if fac else ('Ni', 'Li'); z = Z[k]; return sum(q[key[0]][i] + q[key[1]][i] for q in L if q['z'] >= z - .01), sum(1.35 * q[key[0]][i] + 1.8 * q[key[1]][i] for q in L if q['z'] >= z - .01)
    for n, m, fac, nc in (('в1', a, 0, 12), ('в2', b, 0, 12), ('в2', b, 1, 24)):
        say('  %s, %s: отметка | Ø | вес | толчок жёсткий / мягкий / длинные | сжатие (мягкий) и доля предела | растяжение (мягкий / длинные), + сжата | доля предела вниз | изгиб' % (n, 'фасадные' if fac else 'внутренние'))
        for k in range(9 if fac else 8):
            Gk = np.array([colN(m, i, k, fac) for i in range(nc)]); e = {}
            for c in CASES:
                x = env(n, c, 'Nf' if fac else 'Ni'); lab = by[n, c, X]['lab']['Nf' if fac else 'Ni']; e[c] = np.array([next((x[j] for j, l in enumerate(lab) if l[0] == ('f%d' if fac else 'i%d') % i and abs(l[1] - Z[k]) < .1), 0) for i in range(nc)])
            C_ = Gk[:, 0] * (1 + va[s_]) + e[s_]; Tn = {c: .9 * Gk[:, 0] * (1 - va[c]) - e[c] for c in CASES}
            if fac:
                L = {0: 27, 3: 14.4, 6: 14.4}.get(k, 8.4); caps = [cfst(k, L, c) for c in FC]; use = np.array([v / (c[0] * c[1]) for v, c in zip(C_, caps)]); use_d = max(v / (c[0] * c[1]) * 1.15 for v, c in zip(Gk[:, 1], caps)); xm = env(n, s_, 'Mf1'); lab = by[n, s_, X]['lab']['Mf1']; useL = max((g_ * (1 + va[s_]) + e_) / (c[0] * c[1]) for g_, e_, c in zip(Gk[:, 0], e['мягкий, длинные x2'], caps)); mm = np.array([next((xm[j] for j, l in enumerate(lab) if l[0] == 'f%d' % i and abs(l[1] - Z[k]) < .1), 0) for i in range(nc)]); ex = 'длинные: сжатие %.2f предела; изгиб %.1f из %.1f МН·м; растяжение берёт сталь %.0f МН' % (useL, mm.max() / 1e3, caps[1][3] / 1e3, caps[1][2] / 1e3)
            else: cap = PI * CI[k] ** 2 * (53e3 if Z[k] < 240 else 44e3) * 1.3; use = C_ / cap; use_d = max(Gk[:, 1]) / cap * 1.3; ex = ''
            say('   %4d | %.2f | %.0f-%.0f | %.0f / %.0f / %.0f | %.0f, %.2f | %.0f / %.0f | вес с запасом %.2f | %s' % (Z[k], 2 * (CF if fac else CI)[k], Gk[:, 0].min() / 1e3, Gk[:, 0].max() / 1e3, *[e[c].max() / 1e3 for c in CASES], C_.max() / 1e3, use.max(), Tn[s_].min() / 1e3, Tn['мягкий, длинные x2'].min() / 1e3, use_d, ex))
    say('\nЯДРО: отметка | момент толчка ГН·м жёсткий/мягкий/длинные | предел ГН·м (арматура 2 %, вес 0,9) | спрос/предел | сдвиг, МПа (мягкий)')
    for n, m in (('в1', a), ('в2', b)):
        for z in (0, 48, 96, 144, 192, 240, 264 if n == 'в2' else 270, 270 if n == 'в2' else 283, 288, 336, 384):
            l = int(np.searchsorted(zf, z - .01)); l = min(l, NL - 2); N = .9 * sum(q['Nc'] + q['Lc'] for q in m.L[l:]); cap = core_cap(m.core, zf[l] + .1, N); Aw = sum(ringA(c) for c in m.core if c[0] <= min(zf[l] + .1, 399) < c[1]); M_ = [env(n, c, 'Mc')[l] for c in CASES]; say('  %s %4.0f | %.1f / %.1f / %.1f | %.1f | %.2f / %.2f / %.2f | %.1f' % (n, zf[l], *[v / 1e6 for v in M_], cap / 1e6, *[v / cap for v in M_], env(n, s_, 'Vc')[l] / (Aw * .8 * .5) / 1e3))
    for n in ('в1', 'в2'): V_, Vc = env(n, s_, 'V'), env(n, s_, 'Vc'); say('  %s: доля ядра в поперечной силе на 20 / 120 / 210 / 310 / 370 м: %s; в моменте у основания %.0f %%' % (n, ' / '.join('%.0f %%' % (100 * Vc[l] / V_[l]) for l in [np.abs(zf - z).argmin() for z in (20, 120, 210, 310, 370)]), 100 * env(n, s_, 'Mc')[0] / max(by[n, s_, X]['M'].mean(), by[n, s_, Y]['M'].mean())))
        
    say('  бак 1 000 т на 382 м, ускорение жёсткий/мягкий: в1 %.2f/%.2f g, в2 %.2f/%.2f g; сила на крепления в2 до %.0f МН' % (*[env(n, c, 'ax')[np.abs(zf[1:] - 382).argmin()] for n in ('в1', 'в2') for c in ('жёсткий', s_)], env('в2', s_, 'ax')[np.abs(zf[1:] - 382).argmin()] * g))
    Mr = .018 * 355e3
    for n, key, cap in (('кольцевая балка, момент', 'ring', Mr), ('раскос фасадной фермы пояса, сила', 'belt', .035 * 355e3)): say('  %s: жёсткий %.1f, мягкий %.1f, длинные %.1f при пределе %.1f МН(·м)' % (n, *[env('в2', c, key).max() / 1e3 for c in CASES], cap / 1e3))
    for c in CASES: x = env('в2', c, 'ring'); say('   балок за пределом упругости, %s: %.0f %%, наибольшее превышение %.1f' % (c, 100 * (x > Mr).mean(), x.max() / Mr))
    say('  радиальные фермы, сила у ядра, МН: версия 1 жёсткая %.0f (мягкий), версия 2 %.1f (ограничена гасителем)' % (env('в1', s_, 'outV').max() / 1e3, env('в2', s_, 'outV').max() / 1e3))
    for c in CASES:                                                                     # второй способ для силы с гасителями: спектр, сниженный за затухание (поправка Еврокода 8, по памяти)
        qz = by['в2', c, X]['zeta']; Tz, zt = np.array([z[0] for z in qz]), np.array([z[1] for z in qz]); et = lambda T: np.sqrt(7.5 / (5 + 100 * np.interp(T, Tz, zt))); r_ = planar_rsa(*planar(), lambda T: CASES[c](T) * et(T)); say('ВТОРОЙ СПОСОБ С ГАСИТЕЛЯМИ, %s: плоская модель и сниженный спектр V %.0f МН, M %.1f, верх %.2f | шаг за шагом V %.0f, M %.1f, верх %.2f' % (c, r_[0] / 1e3, r_[1] / 1e6, r_[2], av(by['в2', c, X]['V'])[0] / 1e3, by['в2', c, X]['M'].mean() / 1e6, av(np.hypot(by['в2', c, X]['ux'], by['в2', c, X]['uy']))[-1]))
    say('УСТОЙЧИВОСТЬ: критический вес / вес: версия 1 %.1f, версия 2 %.1f' % (a.lcr, b.lcr))
    say('ПОТЕРЯ НИЖНЕГО ЯРУСА ФАСАДНОЙ КОЛОННЫ (вес и половина полезной, без динамики)'); U0 = b.gravity()[1]; f_ = lambda m, U, kd: np.array([-(e[4][6] @ U[e[3]]) for e in m.els if e[0] == kd])
    for i in (20, 21, 0): m = scheme(lost=i); U = m.gravity()[1]; nb = [(abs(e[4][6] @ U[e[3]]) - abs(e0[4][6] @ U0[e0[3]])) for j in (i - 1, (i + 1) % 24) for e, e0 in [([x for x in m.els if x[0] == 'f%d' % (j % 24)][0], [x for x in b.els if x[0] == 'f%d' % (j % 24)][0])]]; n_ = m.key['f%d' % i, 1]; say('  %s: просадка узла %.0f мм; соседи получают +%.0f и +%.0f МН; раскос пояса %.1f МН (было %.1f) при пределе 12,4; кольцевая балка %.1f МН·м (было %.1f) при 6,4' % (FC[i]['id'], 1e3 * (U0[6 * n_ + 2] - U[6 * n_ + 2]), nb[0] / 1e3, nb[1] / 1e3, abs(f_(m, U, 'belt')).max() / 1e3, abs(f_(b, U0, 'belt')).max() / 1e3, *[max(abs(e[4][4] @ u_[e[3]]) for e in mm_.els if e[0] == 'ring') / 1e3 for mm_, u_ in ((m, U), (b, U0))]))
    # вес наклонённых колонн
    um, uf = b.gravity(); say('\nВЕС НА НАКЛОННЫХ КОЛОННАХ: верх уходит сразу на %.0f см к азимуту %.0f, с ползучестью x2,5 до %.0f см; версия 1 %.0f см' % (100 * np.hypot(um[-3], um[-2]), (90 - math.degrees(math.atan2(um[-2], um[-3]))) % 360, 250 * np.hypot(um[-3], um[-2]), 100 * np.hypot(*a.gravity()[0][-3:-1])))
    h_ = []
    for i, c in enumerate(FC):
        for k in range(1, 8): d1, d2 = [(s_1[1] - s_1[0]) / (s_1[1] - s_1[0])[2] for s_1 in c['segs'][k - 1:k + 1]]; N = sum(q['Nf'][i] + q['Lf'][i] for q in b.L if q['z'] >= Z[k] - .01); h_.append((N * np.linalg.norm((d2 - d1)[:2]), c['id'], Z[k]))
    say('  распор в переломе до %.1f МН (%s, %d м): берут кольцо пояса и плита' % (max(h_)[0] / 1e3, *max(h_)[1:]))
    # ветер
    say('\nВЕТЕР ТАШКЕНТА 0,48 кПа'); 
    for n, m in (('версия 1', a), ('версия 2', b)):
        t = wind_static(m); say('  %s: прогиб %.2f м = 1/%.0f, перекос 1/%.0f, момент %.1f ГН·м, T1 %.2f с' % (n, t[0], 404 / t[0], 1 / t[1], t[2] / 1e6, m.Tn[0]))
        for tx, on, wt in (('без всего', False, 0.), ('только вода', False, .03)) + ((('только новые гасители', True, 0.), ('новые и вода', True, .03)) if m.tips else ()): r_ = wind_case(m, on, .015, wt); say('     вихри, %-22s ветер %.0f м/с на 300 м, затухание %.1f %%, размах ±%.2f м, ускорение %.0f мg%s' % (tx, r_['Vcr'], r_['z'] * 100, r_['y'], r_['a'], ', гаситель %.1f МН, ход ±%.1f мм' % (r_['F'] / 1e3, r_['d']) if on else ''))
    # опрокидывание
    say('\nОПРОКИДЫВАНИЕ, упругий момент, подвал Hп (плита 5 м, стены и полы подвала 4 кН/м3): запас = вес·радиус/(M + V·Hп); во второй цифре вес уменьшен вертикальным толчком 0,7·A')
    for n, m in (('в1', a), ('в2', b)):
        for c in CASES:
            M_, V_ = [max(av(by[n, c, d]['M'][None])[0] if q == 'M' else av(by[n, c, d]['V'])[0] for d in (X, Y)) for q in 'MV']; Av = .7 * S6.ALPHA[8 if c == 'жёсткий' else 9] * .4; t = []
            for Hb, rf in ((15, 37), (22, 37), (22, 40), (43, 37)): sub = (PI * rf ** 2 * 5 * 25 + PI * rf ** 2 * (Hb - 5) * 4) * (1 if n == 'в2' else 1); mt = M_ + V_ * Hb; t.append('%d м, r %d: %.1f / %.1f (с весом подвала %.1f)' % (Hb, rf, m.w.sum() * rf / mt, m.w.sum() * rf / mt * (1 - Av), (m.w.sum() + sub) * rf / mt * (1 - Av)))
            Hb = 22; mt = M_ + V_ * Hb; npile = 300; tot = m.w.sum() + PI * 40 ** 2 * (5 * 25 + 17 * 4); dP = mt * 38 / (npile * 38 ** 2 / 2); say('  %s %-19s M %.1f ГН·м | %s | свая (300 шт., плита r 40): %.1f ± %.1f МН' % (n, c, mt / 1e6, '; '.join(t), tot / npile / 1e3, dP / 1e3))
    say('\nвремя счёта %.0f с' % (time.time() - t0))
if __name__ == '__main__' and 'geom' not in sys.argv: main()
