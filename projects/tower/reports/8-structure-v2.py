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
TF = [.050, .045, .040, .035, .030, .030, .025, .025, .020]                      # стенка её трубы, м
CLR, CUT = .35, 1.9
ANGF = [7.5 + 15 * i for i in range(24)]; SHIFT = {322.5: 327.5, 307.5: 302.5}    # у главного входа ось раздвинута на 5° у земли
CORE1 = [(0, 96, 0, 0, 14, 1.5), (96, 144, 0, 0, 14, 1.3), (144, 240, 0, 0, 12, 1.), (240, 288, 0, 0, 12, .8), (0, 336, 0, 0, 10, .8), (336, 384, 0, 0, 10, .6), (384, 399.5, 3, -1, 7, .4)]
CORE2 = [(0, 48, 0, 0, 14, 1.4), (48, 96, 0, 0, 14, 1.2), (96, 144, 0, 0, 14, 1.), (144, 192, 0, 0, 12, 1.), (192, 240, 0, 0, 12, .9), (240, 288, 0, 0, 12, .7), (288, 316.8, 0, 0, 12, .5),
         (0, 384, 0, 0, 10, .8), (384, 399.5, 3, -1, 7, .25)]
ES, EC, ECOL, GS = 206e6, 40e6, 48e6, 79e6
RB = dict(A=.055, I=.0065)                                                        # кольцевая балка: двутавр 0,8 x 0,4 м, 430 кг/м
ringA = lambda c: 2 * PI * (c[4] - c[5] / 2) * c[5]
ringI = lambda c: PI * (c[4] - c[5] / 2) ** 3 * c[5]
def fcol(k):
    r, t = CF[k], TF[k]; As = PI * (r * r - (r - t) ** 2); Ac = PI * (r - t) ** 2; Is = PI / 4 * (r ** 4 - (r - t) ** 4); Ic = PI / 4 * (r - t) ** 4
    return dict(EA=ES * As + EC * Ac, EI=ES * Is + .6 * EC * Ic, w=As * 78.5 + Ac * 25, As=As, Ac=Ac)

# ---------- 3. ГЕОМЕТРИЯ ФАСАДНЫХ КОЛОНН: самые наружные прямые от пояса до пояса, которые целиком лежат за стеклом ----------
def limit(deg, z, rho):                                                           # наибольший радиус оси: поверхность круга не ближе CLR к стеклу
    w = np.linspace(-1, 1, 13)[:, None]; q = rg(deg + w * rho / R(z) / D, z) - rho * np.sqrt(1 - w * w); return q.min(0) - CLR - .03
def solve_col(d0, d1, kink=.3):
    ang = np.full(9, d0, float); ang[0] = d1; A, b = [], []
    for k in range(8):
        t = np.linspace(0, 1, 97); a = ang[k] + (ang[k + 1] - ang[k]) * t; lim = limit(a, Z[k] + 48 * t, CF[k])
        for t_, l in zip(t, lim): q = np.zeros(16); q[k] = 1 - t_; q[k + 1] = t_; A.append(q); b.append(l)
    for i in range(1, 8):
        for s in (1, -1): q = np.zeros(16); q[i - 1:i + 2] = np.array([1, -2, 1]) * s; q[8 + i] = -1; A.append(q); b.append(0)
    x = linprog(np.r_[-np.ones(9), np.full(7, kink)], np.array(A), np.array(b), bounds=[(5, 40)] * 9 + [(0, 9)] * 7).x; return x[:9], ang
def facade():
    out = []
    for i, d0 in enumerate(ANGF):
        x, ang = solve_col(d0, SHIFT.get(d0, d0)); segs = [(P3(x[k], ang[k], Z[k]), P3(x[k + 1], ang[k + 1], Z[k + 1]), CF[k]) for k in range(8)]
        zt = 432.                                                                 # выше 384 м: до среза минус 1,9 м
        for _ in range(60):
            t = np.linspace(.02, 1, 60); lim = limit(d0, 384 + (zt - 384) * t, CF[8]); rt = min(np.min((lim - x[8] * (1 - t)) / t), x[8]); zt = min(zt, rim(rt * math.cos(d0 * D) - CF[8]) - CUT, rim(x[8] * math.cos(d0 * D) - CF[8]) - CUT + 48 if zt < 385 else 432)
            if zt < 386: break
        if zt > 388: segs.append((P3(x[8], d0, 384), P3(rt, d0, zt), CF[8]))
        out.append(dict(id='Ф-%03d' % round(d0), d=d0, x=x, ang=ang, top=zt if zt > 388 else 384., rt=rt if zt > 388 else x[8], segs=segs))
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
V10 = [d for d in range(-120, 121, 24)]                                          # стальные стойки кольца r=10 выше 384 м; запад открыт для амфитеатра
v10top = lambda d: min(404., rim(9.75 * math.cos(d * D) - .25) - CUT)

# ---------- 4. ВЕС ----------
QL = dict(pub=4, off=3, hot=2, res=2, top=4, tec=5)
def loads(v2, core, live=.5, ring12=0):
    """кН по этажам: на колонны (внутренние, фасадные), на ядро; центр тяжести и момент инерции"""
    out = []
    for f in FL:
        z, h = f['z'], f['h']; k = min(f['seg'], 8); rk = max(gcore(z), 12 if v2 and 288 <= z < 316 else 0); gd = 15. if f['belt'] else (5. if v2 and z >= 384 else 6.8); q = QL[f['use']] * live; vw = void(f)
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
        if v2 and z >= 384: Nc += 11 * .06 * h * 78.5 * 1.5                         # стальное кольцо r=10
        for i, c in enumerate(IC): Ni[i] += PI * CI[k] ** 2 * h * 26 if c['top'] > z else 0
        if v2:
            for i, c in enumerate(FC): Nf[i] += (fcol(k)['w'] * h if c['top'] > z else 0) + (RB['A'] * 78.5 * ro.mean() * 15 * D * 1.1 if z > 0 and not (vw and abs(wrap(c['d'] - phi(z))) < vw) else 0)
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
    def __init__(s, v2=True, core=None, rigid=(1, 2, 4, 6), damp=(), through=(), facade_on=True, crack=.7, kb=.65e6, belts=range(8), ringbelts=True, base=None, crown=True, beams=1., live=.5, fac=1.):
        """rigid: пояса, где ферма жёстко держит внутреннюю колонну; damp: пояса с гасителями у фасада; through: пояса, где ферма идёт мимо внутренней колонны; base: податливость основания, кН*м/рад"""
        s.v2, s.core, s.damp = v2, core or (CORE2 if v2 else CORE1), list(damp); v2 = v2 and facade_on; s.facade_on = v2
        s.L = loads(s.v2, s.core, live); L = s.L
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
                    if ('f%d' % i, l + 1) in s.key: q = fcol(bay(zf[l]) if zf[l] < 384 else 8); el('f%d' % i, s.key['f%d' % i, l], s.key['f%d' % i, l + 1], q['EA'] * fac, .6 * q['EI'], q['EI'])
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
        for k in sorted(set(rigid) | set(damp)):
            zt = Z[k + 1]; lt = lev(zt); hh = BH[k] - .7; rc = gcore(zt - 1)
            for i in range(12):
                u = np.array([math.cos(30 * i * D), math.sin(30 * i * D), 0]); rin = Rc(zt); arm = rin - rc; Lh = math.hypot(arm / 2, hh); GA = ES * .2 * hh * hh / (2 * Lh ** 3) * arm; EI = ES * 2 * .2 * (hh / 2) ** 2
                cn, inn = s.key['c', lt], s.key['i%d' % i, lt]
                if k in rigid: el('out%d' % k, cn, inn, ES * .4, 1e2, EI, EI, GA, u * rc)
                if k in damp and v2:
                    a, b = s.key['f%d' % ((2 * i - 1) % 24), lt], s.key['f%d' % (2 * i), lt]; rt = min(rg(30 * i, z_) for z_ in np.linspace(zt - BH[k], zt, 5)) - .9
                    t = node(('t%d' % (k * 100 + i), lt), u * rt + [0, 0, zt]); L2 = max(rt - rin, .8); GA2 = ES * .12 * hh * hh / (hh * hh + min(L2, hh) ** 2) ** 1.5 * L2
                    if k in rigid and k not in through: el('tip', inn, t, ES * .3, 1e2, EI, EI, GA2)
                    else: el('out%d' % k, cn, t, ES * .4, 1e2, EI, EI, ES * .2 * .45, u * rc)
                    s.tips.append((k, i, t, a, b))
        s.nd = nd; s.E = E; s.kb = kb; s.base = base; s.assemble()

    def assemble(s):
        nn = len(s.nd); X = np.array([n[:3] for n in s.nd]); lv = np.array([n[3] for n in s.nd]); free = np.array([n[4] for n in s.nd], bool); s.X, s.lv = X, lv
        # независимые перемещения: 3 на этаж (вперёд), затем свои у узлов
        nm = 3 * (NL - 1); r_, c_, v_ = [], [], []; n = nm
        for i in range(nn):
            l = lv[i]
            if l == 0: continue
            b = 3 * (l - 1); x, y = X[i, :2]
            if free[i]:
                for q in range(6): r_.append(6 * i + q); c_.append(n); v_.append(1.); n += 1
            else:
                r_ += [6 * i, 6 * i, 6 * i + 1, 6 * i + 1, 6 * i + 5]; c_ += [b, b + 2, b + 1, b + 2, b + 2]; v_ += [1, -y, 1, x, 1]
                for q in (2, 3, 4): r_.append(6 * i + q); c_.append(n); v_.append(1.); n += 1
        T = sp.csr_matrix((v_, (r_, c_)), (6 * nn, n)); s.T, s.nm = T, nm
        if s.base: pass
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
        K = K + Kg.tocsc(); s.Kfull = K
        Ksm = K[nm:, :nm]; s.lu = spl.splu(K[nm:, nm:].tocsc(), permc_spec='COLAMD'); G = -s.lu.solve(Ksm.toarray()); s.Psi = np.vstack([np.eye(nm), G]); s.Kc = K[:nm, :nm].toarray() + Ksm.T @ G; s.Kc = (s.Kc + s.Kc.T) / 2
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

if __name__ == '__main__' and 'dev' in sys.argv:
    t0 = time.time(); a = Model(False, crown=False, ringbelts=False); say('v1', [('%.2f %.2f %.2f %s' % q) for q in a.info(9)], a.w.sum() / 1e6, time.time() - t0)
    a = Model(False); say('v1 crown', [('%.2f %.2f %.2f %s' % q) for q in a.info(9)], a.w.sum() / 1e6)
    for nm_, kw in (('v2 rigid', {}), ('v2 none', dict(rigid=())), ('v2 noFac', dict(facade_on=False)), ('v2 core1', dict(core=CORE1)), ('v2 rigid 1,2', dict(rigid=(1, 2))), ('v2 damp', dict(damp=(1, 2, 4, 6)))):
        t0 = time.time(); a = Model(True, **kw); say(nm_, [('%.2f %.2f %.2f %s' % q) for q in a.info(9)], a.w.sum() / 1e6, '%.1f' % (time.time() - t0))
