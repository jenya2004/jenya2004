#!/usr/bin/env python3
"""Ищет неточности в чертеже или модели: зазоры, перекосы, волны, дубли, незамкнутые контуры.

  python3 precision.py FILE.dxf|FILE.ifc|FILE.obj [--gap 20] [--angle 1.0] [--json OUT.json]

Размеры в миллиметрах. DXF в других единицах пересчитывается по заголовку.
Блокирует: почти касание, перекос, незамкнутый контур, дубль, дыра в объёме, битый файл.
Предупреждает: дробный размер, короткий отрезок, элемент далеко от нуля, стена не в сетке.
Код возврата: 0 чисто, 1 есть блокирующие, 2 файл не прочитан.
Чего скрипт не видит: верна ли сама идея размера, нормы, читаемость, пересечения труб.
Установка: pip install ezdxf ifcopenshell
"""
import argparse, collections, json, math, sys

UNIT = {1: 25.4, 2: 304.8, 4: 1.0, 5: 10.0, 6: 1000.0}

class Report:
    def __init__(s): s.rows = []
    def add(s, level, kind, where, value): s.rows.append(dict(level=level, kind=kind, where=where, value=value))

def lines(segs, R, gap, ang):
    """segs: (x1, y1, x2, y2, имя). Перекос, дубли, почти касания, короткие и дробные отрезки."""
    seen, ends, S = {}, collections.defaultdict(list), []
    main = collections.Counter()
    for x1, y1, x2, y2, n in segs:
        d = math.hypot(x2 - x1, y2 - y1)
        if d > 0: main[round(math.degrees(math.atan2(y2 - y1, x2 - x1)) % 90, 1) % 90] += d
    base = main.most_common(1)[0][0] if main else 0
    for x1, y1, x2, y2, n in segs:
        d = math.hypot(x2 - x1, y2 - y1); at = f"{n} у точки ({x1:.0f}, {y1:.0f})"
        if d < .01: R.add("блокирует", "отрезок нулевой длины", at, "0 мм"); continue
        if d < 5: R.add("предупреждение", "очень короткий отрезок", at, f"{d:.2f} мм")
        k = tuple(sorted(((round(x1, 1), round(y1, 1)), (round(x2, 1), round(y2, 1)))))
        if k in seen: R.add("блокирует", "линия нарисована дважды", at, f"совпадает с {seen[k]}")
        else: seen[k] = n
        a = (math.degrees(math.atan2(y2 - y1, x2 - x1)) - base + 45) % 90 - 45
        if .001 < abs(a) <= ang and d * math.sin(math.radians(abs(a))) > .05:
            R.add("блокирует", "перекос: почти прямой угол", at, f"{a:+.3f}°, увод {d*math.sin(math.radians(abs(a))):.1f} мм на {d:.0f} мм")
        if abs(d - round(d)) > .05 and abs(a) < .001:
            R.add("предупреждение", "дробная длина", at, f"{d:.3f} мм")
        S.append((x1, y1, x2, y2, n))
    cell = max(gap, 1.0)
    for i, (x1, y1, x2, y2, n) in enumerate(S):
        for p in ((x1, y1), (x2, y2)): ends[int(p[0] // cell), int(p[1] // cell)].append((p, i, n))
    done = set()
    for (cx, cy), L in list(ends.items()):
        near = [e for a in (-1, 0, 1) for b in (-1, 0, 1) for e in ends.get((cx + a, cy + b), [])]
        for p, i, n in L:
            if any(j != i and math.dist(p, q) <= .05 for q, j, _ in near): continue
            for q, j, m in near:
                d = math.dist(p, q); key = tuple(sorted(((round(p[0], 1), round(p[1], 1)), (round(q[0], 1), round(q[1], 1)))))
                if j != i and .05 < d < gap and key not in done:
                    if any(k == j and math.dist(p, r) < .05 for r, k, _ in near): continue
                    done.add(key); R.add("блокирует", "концы почти сошлись", f"{n} и {m} у ({p[0]:.0f}, {p[1]:.0f})", f"зазор {d:.2f} мм")

def do_dxf(path, R, o):
    import ezdxf
    from ezdxf import recover
    d, aud = recover.readfile(path)
    for e in aud.errors: R.add("блокирует", "ошибка структуры DXF", str(e.entity or ""), e.message)
    if d.units not in UNIT: R.add("блокирует", "в файле не указаны единицы", "$INSUNITS", str(d.units))
    k = UNIT.get(d.units, 1.0); segs, polys, texts = [], {}, {}
    for e in d.modelspace():
        t, l = e.dxftype(), e.dxf.layer
        if l == "0" and t not in ("INSERT", "VIEWPORT"): R.add("предупреждение", "объект на слое 0", t, e.dxf.handle)
        if t == "LINE":
            a, b = e.dxf.start * k, e.dxf.end * k; segs.append((a.x, a.y, b.x, b.y, f"{l}:LINE"))
            if abs(a.z) + abs(b.z) > .01: R.add("предупреждение", "линия плана не в нулевой плоскости", l, f"z {a.z:.1f} / {b.z:.1f}")
        elif t == "LWPOLYLINE":
            raw = [(p[0] * k, p[1] * k, p[4]) for p in e.get_points()]; P = [p[:2] for p in raw]
            if len(P) > 2 and not e.closed:
                g = math.dist(P[0], P[-1])
                if g < max(o.gap, 1) * 5: R.add("блокирует", "контур не замкнут", f"{l} у ({P[0][0]:.0f}, {P[0][1]:.0f})", f"разрыв {g:.2f} мм")
            key = (l, tuple(sorted((round(x, 1), round(y, 1)) for x, y in P)))
            if key in polys: R.add("блокирует", "контур нарисован дважды", f"{l} у ({P[0][0]:.0f}, {P[0][1]:.0f})", e.dxf.handle); continue
            polys[key] = 1
            n = len(P)
            segs += [(*P[i], *P[(i + 1) % n], f"{l}:контур") for i in range(n if e.closed else n - 1) if abs(raw[i][2]) < 1e-9]
        elif t in ("TEXT", "MTEXT"):
            s = e.dxf.text if t == "TEXT" else e.text; p = e.dxf.insert; key = (s, round(p.x), round(p.y))
            if key in texts: R.add("предупреждение", "надпись поверх такой же", s[:30], f"({p.x:.0f}, {p.y:.0f})")
            texts[key] = 1
        elif t == "DIMENSION" and e.dxf.get("text", "") not in ("", "<>"):
            m = e.get_measurement(); m = m if isinstance(m, (int, float)) else 0
            R.add("блокирует", "размер вписан руками", l, f"написано «{e.dxf.text}», измерено {m*k:.1f} мм")
    by = collections.defaultdict(list)
    for s in segs: by[s[4].split(":")[0]].append(s)      # сравниваем внутри слоя: стена и окно вправе совпасть
    for L in by.values(): lines(L, R, o.gap, o.angle)
    if segs and max(max(abs(v) for v in s[:4]) for s in segs) > 1e7: R.add("предупреждение", "чертёж дальше 10 км от нуля", "координаты", "теряется точность")
    return f"DXF: отрезков {len(segs)}, контуров {len(polys)}"

def do_ifc(path, R, o):
    import ifcopenshell, ifcopenshell.util.element as U, ifcopenshell.util.placement as PL, ifcopenshell.util.unit as UN, ifcopenshell.validate as V
    f = ifcopenshell.open(path); k = UN.calculate_unit_scale(f) * 1000
    log = V.json_logger(); V.validate(f, log)
    for s in log.statements[:20]: R.add("блокирует", "нарушение схемы IFC", str(s.get("instance", ""))[:60], str(s.get("message", ""))[:120])
    if len(log.statements) > 20: R.add("блокирует", "нарушение схемы IFC", "ещё", str(len(log.statements) - 20))
    main, rows, pos = collections.Counter(), [], {}
    for e in f.by_type("IfcElement"):
        if not e.ObjectPlacement: R.add("блокирует", "элемент без положения", e.is_a(), e.Name or e.GlobalId); continue
        m = PL.get_local_placement(e.ObjectPlacement); n = f"{e.is_a()[3:]} {e.Name or e.GlobalId}"
        key = (e.is_a(), U.get_type(e).id() if U.get_type(e) else e.Name, tuple(round(float(v) * k, 0) for v in m[:3, 3]), round(math.degrees(math.atan2(m[1, 0], m[0, 0])), 1))
        if key in pos and not e.is_a("IfcOpeningElement"): R.add("предупреждение", "два одинаковых элемента в одной точке", n, pos[key])
        pos[key] = n
        if e.is_a("IfcWall"):
            a = math.degrees(math.atan2(m[1, 0], m[0, 0])) % 90; main[round(a, 1) % 90] += 1; rows.append((a, n))
        if 1e-6 < abs(abs(m[2, 2]) - 1) < .1:
            t = math.degrees(math.acos(min(1, abs(m[2, 2]))))
            if any(e.is_a(c) for c in ("IfcWall", "IfcColumn", "IfcDoor", "IfcWindow")): R.add("блокирует", "элемент завален от вертикали", n, f"{t:.3f}°")
            else: R.add("предупреждение", "уклон: намеренный или ошибка?", n, f"{100*math.tan(math.radians(t)):.2f} %")
        if not e.is_a("IfcFeatureElement") and not U.get_container(e) and not U.get_aggregate(e): R.add("предупреждение", "элемент не привязан к этажу", n, e.GlobalId)
        if e.is_a("IfcBuildingElementProxy"): R.add("предупреждение", "тип элемента не определён", n, "BuildingElementProxy")
    base = main.most_common(1)[0][0] if main else 0
    for a, n in rows:
        x = (a - base + 45) % 90 - 45
        if .001 < abs(x) <= o.angle: R.add("блокирует", "перекос: почти прямой угол", n, f"{x:+.3f}°")
    for t in ("IfcDoor", "IfcWindow"):
        for e in f.by_type(t):
            if not e.FillsVoids: R.add("предупреждение", "дверь или окно без проёма в стене", f"{t[3:]} {e.Name}", e.GlobalId)
            for q in (e.OverallWidth, e.OverallHeight):
                if q and abs(q * k - round(q * k)) > .05: R.add("предупреждение", "дробный размер", f"{t[3:]} {e.Name}", f"{q*k:.3f} мм")
    return f"IFC: элементов {len(f.by_type('IfcElement'))}, стен {len(rows)}"

def do_obj(path, R, o):
    V, name, F = [], "без имени", collections.defaultdict(list)
    for i, ln in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
        p = ln.split()
        if not p: continue
        if p[0] == "v": V.append(tuple(map(float, p[1:4])))
        elif p[0] in "og" and len(p) > 1: name = p[1]
        elif p[0] == "f":
            ix = [int(x.split("/")[0]) for x in p[1:]]; ix = [x - 1 if x > 0 else len(V) + x for x in ix]
            if any(x < 0 or x >= len(V) for x in ix): R.add("блокирует", "грань ссылается на несуществующую точку", name, f"строка {i}"); continue
            F[name].append(ix)
    boxes = {}
    for n, fs in F.items():
        E, key = collections.Counter(), lambda i: tuple(round(c, 2) for c in V[i])
        for f in fs:
            for a, b in zip(f, f[1:] + f[:1]): E[key(a), key(b)] += 1
            if len(f) > 3:
                a, b, c = (V[f[j]] for j in (0, 1, 2)); u = [b[j] - a[j] for j in range(3)]; v = [c[j] - a[j] for j in range(3)]
                N = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]); L = math.hypot(*N)
                if L:
                    w = max(abs(sum(N[j] * (V[i][j] - a[j]) for j in range(3))) / L for i in f[3:])
                    if w > .5: R.add("блокирует", "грань искривлена", n, f"выход из плоскости {w:.2f} мм")
        hole = sum(1 for (a, b), c in E.items() if E.get((b, a), 0) != c)
        if hole: R.add("блокирует", "дыра в объёме или вывернутая грань", n, f"рёбер без пары {hole}")
        ids = {i for f in fs for i in f}; bb = tuple(round(g(V[i][j] for i in ids), 1) for j in range(3) for g in (min, max))
        if bb in boxes: R.add("блокирует", "объект лежит поверх такого же", n, boxes[bb])
        boxes[bb] = n
        if min(bb[1] - bb[0], bb[3] - bb[2], bb[5] - bb[4]) < 1: R.add("предупреждение", "объект тоньше 1 мм", n, str(bb))
    return f"OBJ: объектов {len(F)}, точек {len(V)}"

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("file"); a.add_argument("--gap", type=float, default=20); a.add_argument("--angle", type=float, default=1.0); a.add_argument("--json")
    o = a.parse_args(); R = Report(); ext = o.file.lower().rsplit(".", 1)[-1]
    if ext not in ("dxf", "ifc", "obj"): a.error("нужен DXF, IFC или OBJ")
    try: head = {"dxf": do_dxf, "ifc": do_ifc, "obj": do_obj}[ext](o.file, R, o)
    except Exception as e: print(f"НЕ ПРОЧИТАН: {type(e).__name__}: {e}", file=sys.stderr); sys.exit(2)
    print(head); G = collections.defaultdict(list)
    for r in R.rows: G[r["level"], r["kind"]].append(r)
    for (lv, kd), L in sorted(G.items()):
        print(f"[{lv}] {kd}: {len(L)}")
        for r in L[:5]: print("   ", r["where"], "|", r["value"])
        if len(L) > 5: print(f"    ... ещё {len(L)-5}, полный список через --json")
    if o.json: json.dump(R.rows, open(o.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    bad = sum(r["level"] == "блокирует" for r in R.rows); print(f"Итог: блокирующих {bad}, предупреждений {len(R.rows)-bad}"); sys.exit(bool(bad))
