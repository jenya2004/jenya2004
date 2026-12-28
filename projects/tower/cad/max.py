#!/usr/bin/env python3
"""Точная сетка башни для 3ds Max: python3 max.py full.json папка → kun_max.txt
   full.json делает render/export.js. Файл читает kun_build.ms. Метры, z вверх, номера материалов ниже."""
import json, math, random, sys
from pathlib import Path
import numpy as np
d = json.loads(Path(sys.argv[1]).read_text()); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); st = d["struct"]
GLASS, ALU, BRONZE, LOUVRE, SLAB, STEEL, STONE, GREEN, PAVE, WOOD, CITY, WATER, TRUNK, GLOW, CEIL = range(1, 16)
COL = {"#a8713f": WOOD, "#5b4636": TRUNK, "#4b3a2b": TRUNK, "#4f7a3a": GREEN, "#7d9a3f": GREEN, "#cdc6b8": PAVE, "#2b3238": WATER, "#5c7440": GREEN, "#dfe3e5": ALU, "#cfe3e6": GLASS, "#c58b3a": BRONZE, "glow": GLOW}
L = []
class M:
    def __init__(s, n): s.n, s.v, s.t = n, [], []
    def add(s, v, t, m): b = len(s.v); s.v += [tuple(map(float, q)) for q in v]; s.t += [(a + b + 1, c + b + 1, e + b + 1, m) for a, c, e in t]
    def quad(s, a, b, c, e, m): s.add([a, b, c, e], [(0, 1, 2), (0, 2, 3)], m)
    def tube(s, a, b, r, m, n=12, cap=False):
        a, b = np.array(a, float), np.array(b, float); w = b - a; w /= np.linalg.norm(w) + 1e-9; u = np.cross(w, [0, 0, 1] if abs(w[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(w, u)
        o = [u * math.cos(i / n * 2 * math.pi) * r + v * math.sin(i / n * 2 * math.pi) * r for i in range(n)]
        s.add([a + q for q in o] + [b + q for q in o], [t for i in range(n) for t in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i))], m)
    def box(s, c, sz, m, rot=0):
        k, q = math.cos(rot), math.sin(rot); P = []
        for z in (-.5, .5):
            for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)): X, Y = x * sz[0], y * sz[1]; P.append((c[0] + X * k - Y * q, c[1] + X * q + Y * k, c[2] + z * sz[2]))
        s.add(P, [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)] + [t for i in range(4) for t in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))], m)
    def end(s):
        if s.t: L.append(f"O {s.n} {len(s.v)} {len(s.t)}"); L.extend("%.3f %.3f %.3f" % q for q in s.v); L.extend("%d %d %d %d" % q for q in s.t)
# ---------- город вокруг: условные кварталы, не настоящие здания ----------
random.seed(5); g = M("Ground"); n = 72; g.add([(0, 0, -.12)] + [(3500 * math.cos(i / n * 2 * math.pi), 3500 * math.sin(i / n * 2 * math.pi), -.12) for i in range(n)], [(0, i + 1, (i + 1) % n + 1) for i in range(n)], PAVE); g.end()
c = M("City"); step = 78
for i in range(-26, 27):
    for j in range(-26, 27):
        x, y = i * step, j * step; r = math.hypot(x, y)
        if r < 175 or r > 2000: continue
        for a, b in ((-19, -19), (19, -19), (19, 19), (-19, 19)):
            if random.random() < .16: continue
            h = random.choice((3, 3, 4, 4, 5, 5, 7, 9, 9, 12)) * 3.1; w, e = random.uniform(16, 31), random.uniform(14, 28); c.box((x + a, y + b, h / 2), (w, e, h), CITY); c.box((x + a + random.uniform(-5, 5), y + b, h + 1.2), (w * .3, e * .3, 2.4), CITY)
c.end()
# ---------- этажи ----------
C = d["cassettes"]; N = len(C["j"]); P = np.array(C["p"]).reshape(N, 4, 3); rows = {}
for k in range(N): rows.setdefault(C["row"][k], []).append(k)
S = {round(s["z"], 3): s["r"] for s in d["slabs"]}; FL = d["floors"]
def segs(m, lst, z0, z1, mat, n):
    for c in lst:
        for s in c.get("segs", [c]):
            if z0 <= s["a"][2] < z1: m.tube(s["a"], s["b"], s.get("r", .2), mat, n)
cores = [k for k in st["core"]]
for r in sorted(rows):
    f = FL[r] if r < len(FL) else None; z = f["z"] if f else 404 + (r - 100) * 4; h = f["h"] if f else 4; b = M(f"Bones_{r+1:03d}")
    for zs in ([z] if f else [404] if r == 100 else []):
        e = S.get(round(zs, 3))
        if e:
            K = len(e); cr = (f or {}).get("core", 6.5) or 6.5; A = [i / K * 2 * math.pi for i in range(K)]; o = [(q * math.cos(a), q * math.sin(a)) for q, a in zip(e, A)]; p = [(min(cr, q) * math.cos(a), min(cr, q) * math.sin(a)) for q, a in zip(e, A)]
            for i in range(0, K, 2):
                j = (i + 2) % K; b.quad((*p[i], zs), (*o[i], zs), (*o[j], zs), (*p[j], zs), SLAB); b.quad((*p[j], zs - .3), (*o[j], zs - .3), (*o[i], zs - .3), (*p[i], zs - .3), CEIL); b.quad((*o[i], zs - .3), (*o[j], zs - .3), (*o[j], zs), (*o[i], zs), SLAB)
    segs(b, st["columns"], z, z + h, SLAB, 20); segs(b, st["posts"], z, z + h, STEEL, 8); segs(b, st["braces"], z, z + h, STEEL, 8)
    for k in cores:
        z0, z1 = k.get("z0", 0), k.get("z1", 0)
        if z0 <= z < z1: cx, cy = k.get("cx", 0), k.get("cy", 0); b.tube((cx, cy, z), (cx, cy, min(z + h, z1)), k["r"], STONE, 40)
    b.end(); m = M(f"Skin_{r+1:03d}")
    for k in rows[r]:
        a, q, t, u = P[k]; j = C["j"][k]; e = C["groove"][k]; gd = C["gar"][k]; belt = C["belt"][k]; top = C["use"][k] == 5
        nr = np.cross(q - a, u - a) if np.linalg.norm(u - a) > .02 else np.cross(q - a, t - q); nr = nr / (np.linalg.norm(nr) + 1e-9); gold = e > .3; fin = BRONZE if gold else ALU
        per = 2 if nr[0] < -.62 else 3; solid = j % per == per - 1 and not (gd or top or belt or e > .005)
        m.quad(a, q, t, u, LOUVRE if belt and not gold else BRONZE if belt else ALU if solid else GLASS)
        w = (q - a) / (np.linalg.norm(q - a) + 1e-9); dp, wd = (.42, .11) if gold else (.16, .06); f0, f1 = a - w * wd / 2, a + w * wd / 2; g0, g1 = u - w * wd / 2, u + w * wd / 2; o = nr * dp
        m.quad(f0, f0 + o, g0 + o, g0, fin); m.quad(f0 + o, f1 + o, g1 + o, g1, fin); m.quad(f1 + o, f1, g1, g1 + o, fin)
        if C["sub"][k] == 0 and np.linalg.norm(u - a) > .5:
            o = nr * .1; up = np.array([0, 0, .32]); m.quad(a + o, q + o, q + o + up, a + o + up, fin); m.quad(a + o + up, q + o + up, q + up, a + up, fin); m.quad(a, q, q + o, a + o, fin)
        if belt:                                                     # ламели технического этажа
            for s in range(1, 9): lo, hi = a + (u - a) * s / 9, q + (t - q) * s / 9; m.quad(lo, hi, hi + nr * .14 - [0, 0, .1], lo + nr * .14 - [0, 0, .1], fin)
    m.end()
# ---------- низ, сады, вершина ----------
X = d["extras"]; m = M("Podium")
for q in X["mesh"]:
    v = np.array(q["v"]).reshape(-1, 3); ix = q["i"] or list(range(len(v))); m.add(v, [tuple(ix[i:i + 3]) for i in range(0, len(ix), 3)], COL.get(q["m"], ALU))
for q in X["bars"]:
    for b in q["l"]: m.tube(b[:3], b[3:6], b[6], COL.get(q["m"], ALU), 8)
m.end(); m = M("Trees")
t = (1 + 5 ** .5) / 2; IV = [np.array(v) / math.hypot(1, t) for v in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]; IT = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))
for q in X["inst"]:
    k = COL.get(q["m"])
    if q["g"] == "lathe" or q["m"] == "#b98d6d": continue             # люди-манекены в фоторендер не идут
    for l in q["l"]:
        x, y, z, sx, sy, sz = l[0], -l[2], l[1], l[3], l[5], l[4]
        if q["g"] == "box": m.box((x, y, z), (sx, sy, sz), k, l[6] if len(l) > 6 else 0)
        elif q["g"] == "cyl": m.tube((x, y, z - sz / 2), (x, y, z + sz / 2), sx, k, 10)
        else:
            for _ in range(5): o = np.array([random.gauss(0, .45) * sx, random.gauss(0, .45) * sy, random.gauss(0, .35) * sz]); s = random.uniform(.45, .7); m.add([(x, y, z) + o + v * [sx, sy, sz] * s * random.uniform(.85, 1.15) for v in IV], IT, k)
m.end()
(out / "kun_max.txt").write_text("\n".join(L) + "\n"); print("объектов", sum(q[0] == "O" for q in L), "строк", len(L), sum(map(len, L)) // 1024, "КБ")
