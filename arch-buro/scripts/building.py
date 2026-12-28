#!/usr/bin/env python3
"""Один файл здания, три программы. Размеры в миллиметрах.

  python3 building.py check HOUSE.json            проверка геометрии и площадей
  python3 building.py dxf   HOUSE.json OUT.dxf    план для AutoCAD (рядом PNG для просмотра)
  python3 building.py ifc   HOUSE.json OUT.ifc    модель для Revit
  python3 building.py max   HOUSE.json OUT.ms     сцена для 3ds Max (рядом OBJ)

Формат показан в examples/house.json:
  walls     ось стены from→to, толщина t. Комнаты обводят по граням стен, не по осям.
  openings  at — отступ от точки from вдоль стены (у стены, нарисованной справа налево, и отсчёт справа).
            kind: door | window | open (проём без двери). w — ширина проёма в стене, в свету будет меньше.
            hinge: start | end, петли у начала или конца проёма. side: left | right, куда открывается, если смотреть по ходу стены.
  furniture (по желанию) level, name, poly. Проверяется, что предмет не в стене, не на другом предмете и не мешает двери.
Каждый выход перечитывается и сверяется с исходником. При ошибке код возврата 1.
Установка: pip install shapely ezdxf matplotlib ifcopenshell
"""
import argparse, json, math, sys
from pathlib import Path

def fail(*errs):
    for e in errs:
        print("ОШИБКА:", e, file=sys.stderr)
    sys.exit(1)

def pt(w, x, y=0.0):
    """Точка стены: x вдоль, y поперёк (плюс — слева по ходу)."""
    return w["from"][0] + w["ux"] * x - w["uy"] * y, w["from"][1] + w["uy"] * x + w["ux"] * y

def load(path):
    from shapely.geometry import Polygon
    try:
        s = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        fail(f"не читается {path}: {e}")
    err = []
    if s.get("units") != "mm":
        fail('нужно "units": "mm"')
    lv = {l["id"]: l for l in s["levels"]}
    for kind in ("levels", "walls", "openings", "rooms"):
        ids = [x["id"] for x in s.get(kind, [])]
        err += [f"{kind}: id {i} повторяется" for i in {i for i in ids if ids.count(i) > 1}]
    ws = {}
    for w in s["walls"]:
        dx, dy = w["to"][0] - w["from"][0], w["to"][1] - w["from"][1]
        n = math.hypot(dx, dy)
        if n < 1 or w["t"] <= 0 or w["level"] not in lv:
            err.append(f"стена {w['id']}: нулевая длина или толщина либо неизвестный этаж"); continue
        ws[w["id"]] = {**w, "n": n, "ux": dx / n, "uy": dy / n, "a": 0.0, "b": n, "z": lv[w["level"]]["z"], "h": w.get("height", lv[w["level"]]["height"]), "ops": []}
    for o in s.get("openings", []):
        w = ws.get(o["wall"])
        if not w:
            err.append(f"проём {o['id']}: нет стены {o['wall']}"); continue
        o = {"sill": 0, "hinge": "start", "side": "left", **o}
        if o["w"] <= 0 or o["h"] <= 0 or o["at"] < 0 or o["at"] + o["w"] > w["n"] or o["sill"] < 0 or o["sill"] + o["h"] > w["h"]:
            err.append(f"проём {o['id']} не помещается в стену {w['id']}")
        if o["kind"] not in ("door", "window", "open"):
            err.append(f"проём {o['id']}: kind должен быть door, window или open")
        w["ops"].append(o)
    if err:
        fail(*err)
    L = list(ws.values())
    join(L)
    for w in L:
        w["ops"].sort(key=lambda o: o["at"])
        for o in w["ops"]:
            if o["at"] < w["ia"] - 1 or o["at"] + o["w"] > w["ib"] + 1:
                err.append(f"проём {o['id']} попал в угол стены {w['id']}")
        err += [f"проёмы {p['id']} и {q['id']} накладываются" for p, q in zip(w["ops"], w["ops"][1:]) if p["at"] + p["w"] > q["at"]]
    solid = {i: walls_union(L, i) for i in lv}
    polys = []
    for r in s.get("rooms", []):
        if r["level"] not in lv:
            err.append(f"комната {r['id']}: неизвестный этаж"); continue
        g = Polygon(r["poly"])
        if not g.is_valid or g.area < 1:
            err.append(f"комната {r['id']}: контур пересекает сам себя"); continue
        r["m2"] = g.area / 1e6
        if "target_m2" in r and abs(r["m2"] - r["target_m2"]) > max(.1, .01 * r["target_m2"]):
            err.append(f"комната {r['id']}: {r['m2']:.2f} м² вместо {r['target_m2']}")
        if g.intersection(solid[r["level"]]).area > 1e4:
            err.append(f"комната {r['id']} заходит на стену")
        err += [f"комнаты {r['id']} и {k['id']} накладываются" for k, h in polys if k["level"] == r["level"] and g.intersection(h).area > 1e4]
        polys.append((r, g))
    swing = [(o["id"], w["level"], Polygon(leaf(w, o))) for w in L for o in w["ops"] if o["kind"] == "door"]
    things = []
    for f in s.get("furniture", []):
        g = Polygon(f["poly"])
        if f["level"] not in lv or not g.is_valid or g.area < 1:
            err.append(f"мебель {f['name']}: неверный этаж или контур"); continue
        if g.intersection(solid[f["level"]]).area > 1e3:
            err.append(f"мебель {f['name']} заходит на стену")
        err += [f"мебель {f['name']} мешает двери {i}" for i, l, d in swing if l == f["level"] and g.intersection(d).area > 1e3]
        err += [f"мебель {f['name']} стоит на {n}" for n, l, h in things if l == f["level"] and g.intersection(h).area > 1e3]
        things.append((f["name"], f["level"], g))
    s["warn"] = [f"двери {a[0]} и {b[0]} задевают друг друга" for n, a in enumerate(swing) for b in swing[n + 1:] if a[1] == b[1] and a[2].intersection(b[2]).area > 1e4]
    if err:
        fail(*err)
    return s, lv, L

def join(L, eps=1.0):
    """Угол: стена, что раньше в списке, проходит, вторая упирается. Т-стык: упирается в грань."""
    cut = []
    for i, w in enumerate(L):
        for end, p in (("a", w["from"]), ("b", w["to"])):
            best, clear = None, 0
            for j, v in enumerate(L):
                if i == j or v["level"] != w["level"]:
                    continue
                dx, dy = p[0] - v["from"][0], p[1] - v["from"][1]
                along, off = dx * v["ux"] + dy * v["uy"], abs(dx * v["uy"] - dy * v["ux"])
                sin = abs(w["ux"] * v["uy"] - w["uy"] * v["ux"])
                if off > eps or along < -eps or along > v["n"] + eps or sin < .05:
                    continue
                if sin < .999:
                    fail(f"стык {w['id']} и {v['id']} не под прямым углом: этот инструмент такое не строит, ведите узел в Revit или AutoCAD")
                middle = eps < along < v["n"] - eps
                r = v["t"] / 2 * (1 if not middle and i < j else -1)
                best, clear = r if best is None else min(best, r), max(clear, v["t"] / 2)
            w["i" + end] = clear if end == "a" else w["n"] - clear   # внутренняя грань угла
            if best is not None:
                cut.append((w, end, best))
    for w, end, r in cut:
        w[end] += r if end == "b" else -r

def leaf(w, o):
    """След открывающейся двери: четверть круга."""
    e, t = (1 if o["side"] == "left" else -1), w["t"] / 2
    x, d = (o["at"], 1) if o["hinge"] == "start" else (o["at"] + o["w"], -1)
    return [pt(w, x, e * t)] + [pt(w, x + d * o["w"] * math.cos(k * math.pi / 32), e * (t + o["w"] * math.sin(k * math.pi / 32))) for k in range(17)]

def quad(w, x0, x1, t=None):
    t = (t or w["t"]) / 2
    return [pt(w, x0, -t), pt(w, x1, -t), pt(w, x1, t), pt(w, x0, t)]

def runs(w):
    """Куски стены между проёмами на плане."""
    x, out = w["a"], []
    for o in w["ops"]:
        out.append((x, o["at"])); x = o["at"] + o["w"]
    return [(p, q) for p, q in out + [(x, w["b"])] if q - p > .5]

def bricks(w):
    """Бруски стены: вдоль x0..x1, по высоте z0..z1."""
    out = [(p, q, 0, w["h"]) for p, q in runs(w)]
    for o in w["ops"]:
        out += [(o["at"], o["at"] + o["w"], 0, o["sill"]), (o["at"], o["at"] + o["w"], o["sill"] + o["h"], w["h"])]
    return [b for b in out if b[3] - b[2] > .5]

def walls_union(L, level):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    return unary_union([Polygon(quad(w, w["a"], w["b"])).buffer(.5, join_style=2) for w in L if w["level"] == level]).buffer(-.5, join_style=2)

def slabs(L, level):
    from shapely.geometry import Polygon
    u = walls_union([w for w in L if w["external"]], level)
    return [Polygon(g.exterior).simplify(.5) for g in getattr(u, "geoms", [u]) if not g.is_empty]

def volume(L):
    return sum((q - p) * (b - a) * w["t"] for w in L for p, q, a, b in bricks(w)) / 1e9

def do_dxf(s, lv, L, out):
    import ezdxf, matplotlib
    matplotlib.use("Agg")
    from ezdxf.addons.drawing import matplotlib as draw
    d = ezdxf.new("R2018", setup=True); d.units = 4; d.header["$MEASUREMENT"] = 1
    d.styles.add("ARCH", font="arial.ttf")
    for n, c, lw in (("A-WALL", 7, 50), ("A-WALL-FILL", 253, 0), ("A-DOOR", 1, 25), ("A-GLAZ", 4, 25), ("A-ROOM", 8, 13), ("A-FURN", 9, 13), ("A-TEXT", 7, 18), ("A-DIMS", 3, 18)):
        d.layers.add(n, color=c, lineweight=lw)
    d.layers.get("A-ROOM").dxf.plot = 0
    st = d.dimstyles.duplicate_entry("EZDXF", "ARCH-100")
    st.dxf.dimtxt, st.dxf.dimscale, st.dxf.dimlfac, st.dxf.dimtsz, st.dxf.dimexe, st.dxf.dimexo, st.dxf.dimgap, st.dxf.dimdec, st.dxf.dimtxsty, st.dxf.dimpost = 2.5, 100, 1, 1.5, 1.5, 2, .8, 0, "ARCH", "<>"
    m = d.modelspace(); shift = 0
    txt = lambda t, p, h, a="MIDDLE_CENTER": m.add_text(t, height=h, dxfattribs={"layer": "A-TEXT", "style": "ARCH"}).set_placement(p, align=getattr(ezdxf.enums.TextEntityAlignment, a))
    for i, l in lv.items():
        W = [w for w in L if w["level"] == i]
        X = [p[k] for w in W for p in quad(w, w["a"], w["b"]) for k in (0,)]; Y = [p[1] for w in W for p in quad(w, w["a"], w["b"])]
        x0, x1, y0, y1 = min(X), max(X), min(Y), max(Y); S = lambda p: (p[0] + shift, p[1])
        for w in W:
            for p, q in runs(w):
                k = [S(c) for c in quad(w, p, q)]
                m.add_lwpolyline(k, close=True, dxfattribs={"layer": "A-WALL"})
                m.add_hatch(dxfattribs={"layer": "A-WALL-FILL", "color": 256}).paths.add_polyline_path(k, is_closed=True)
            for o in w["ops"]:
                a, b, t = o["at"], o["at"] + o["w"], w["t"] / 2
                if o["kind"] == "window":
                    m.add_lwpolyline([S(c) for c in quad(w, a, b)], close=True, dxfattribs={"layer": "A-GLAZ"})
                    m.add_line(S(pt(w, a)), S(pt(w, b)), dxfattribs={"layer": "A-GLAZ"})
                elif o["kind"] == "door":
                    e = 1 if o["side"] == "left" else -1
                    hx, far = (a, b) if o["hinge"] == "start" else (b, a)
                    H, F, O = S(pt(w, hx, e * t)), S(pt(w, far, e * t)), S(pt(w, hx, e * (t + o["w"])))
                    m.add_line(H, O, dxfattribs={"layer": "A-DOOR"})
                    A, B = (math.degrees(math.atan2(q[1] - H[1], q[0] - H[0])) for q in (F, O))
                    if (B - A) % 360 > 180:
                        A, B = B, A
                    m.add_arc(H, o["w"], A, B, dxfattribs={"layer": "A-DOOR"})
                e = -1 if o["kind"] != "door" or o["side"] == "left" else 1
                if o["kind"] == "open":
                    for x in (a, b): m.add_line(S(pt(w, x, -t)), S(pt(w, x, t)), dxfattribs={"layer": "A-DOOR"})
                txt(o["id"], S(pt(w, (a + b) / 2, e * (t + 260))), 200)
        for r in s.get("rooms", []):
            if r["level"] == i:
                from shapely.geometry import Polygon
                c = Polygon(r["poly"]).representative_point()
                m.add_lwpolyline([S(p) for p in r["poly"]], close=True, dxfattribs={"layer": "A-ROOM"})
                xs = [p[0] for p in r["poly"]]; h = max(120, min(280, (max(xs) - min(xs)) * .85 / (.72 * len(r["name"]))))
                txt(r["name"], (c.x + shift, c.y + .7 * h), h); txt(f"{r['m2']:.1f} м²", (c.x + shift, c.y - .9 * h), .9 * h)
        for f in s.get("furniture", []):
            if f["level"] == i:
                m.add_lwpolyline([S(p) for p in f["poly"]], close=True, dxfattribs={"layer": "A-FURN"})
        for k, base, lo, hi, sg in ((0, y0, x0, x1, -1), (0, y1, x0, x1, 1), (1, x0, y0, y1, -1), (1, x1, y0, y1, 1)):
            cuts, out_ = {lo, hi}, 0   # k: 0 — размеры вдоль X, 1 — вдоль Y; sg: с какой стороны дома
            for w in W:
                along, face = (w["uy"], w["from"][1]) if k == 0 else (w["ux"], w["from"][0])
                if w["external"] and abs(along) < .01 and abs(face + sg * w["t"] / 2 - base) < 2:
                    for o in w["ops"]:
                        cuts |= {pt(w, v)[k] for v in (o["at"], o["at"] + o["w"])}
                        if o["kind"] == "door": out_ = max(out_, max(sg * (q[1 - k] - base) for q in leaf(w, o)))
            c, far = sorted(cuts), 1100 + out_
            for off, segs in ([(far, list(zip(c, c[1:])))] if len(c) > 2 else []) + [(far + 800, [(lo, hi)])] * (len(c) > 2 or sg < 0):
                for p, q in segs:
                    at = base + sg * off
                    if k == 0:
                        m.add_linear_dim(base=(shift, at), p1=(p + shift, base), p2=(q + shift, base), dimstyle="ARCH-100", dxfattribs={"layer": "A-DIMS"}).render()
                    else:
                        m.add_linear_dim(base=(at + shift, 0), p1=(base + shift, p), p2=(base + shift, q), angle=90, dimstyle="ARCH-100", dxfattribs={"layer": "A-DIMS"}).render()
        txt(f"{s['name']}. {l['name']}", (x0 + shift, y1 + 4400), 450, "LEFT"); txt(s.get("status", "ЭСКИЗ, НЕ ДЛЯ СТРОИТЕЛЬСТВА"), (x0 + shift, y1 + 3850), 250, "LEFT")
        n = math.radians(s.get("north_deg", 0)); N = (x1 + shift - 300, y1 + 3700); T = (N[0] - 900 * math.sin(n), N[1] + 900 * math.cos(n))
        m.add_line(N, T, dxfattribs={"layer": "A-TEXT"}); txt("С", (N[0] - 1200 * math.sin(n), N[1] + 1200 * math.cos(n)), 300)
        shift += x1 - x0 + 10000
    d.saveas(out)
    b = ezdxf.readfile(out); au = b.audit(); bm = b.modelspace(); bad = []
    if au.has_errors:
        bad.append(f"аудит DXF: {len(au.errors)} ошибок")
    if b.units != 4:
        bad.append("единицы DXF не миллиметры")
    from shapely.geometry import Polygon
    area = sum(Polygon([p[:2] for p in e.get_points()]).area for e in bm.query('LWPOLYLINE[layer=="A-WALL"]'))
    want = sum((q - p) * w["t"] for w in L for p, q in runs(w))
    if abs(area - want) > want * 1e-6:
        bad.append("площадь стен в DXF не совпала с исходником")
    arcs, doors = len(bm.query("ARC")), sum(o["kind"] == "door" for w in L for o in w["ops"])
    if arcs != doors:
        bad.append(f"дверей {arcs} вместо {doors}")
    if bad:
        fail(*bad)
    png = str(Path(out).with_suffix(".png")); draw.qsave(bm, png, bg="#FFFFFF", fg="#000000", dpi=130)
    print(f"DXF проверен: стены {area/1e6:.2f} м² в плане, дверей {doors}, аудит без ошибок. Посмотрите {png} до передачи.")

def do_ifc(s, lv, L, out):
    import numpy as np, ifcopenshell, ifcopenshell.api, ifcopenshell.validate, ifcopenshell.geom
    run = ifcopenshell.api.run
    m = run("project.create_file", version="IFC4")
    new = lambda c, n: run("root.create_entity", m, ifc_class=c, name=n)
    proj = new("IfcProject", s["name"]); run("unit.assign_unit", m, length={"is_metric": True, "raw": "MILLIMETERS"})
    ctx = run("context.add_context", m, context_type="Model")
    body = run("context.add_context", m, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=ctx)
    a = math.radians(s.get("north_deg", 0)); ctx.TrueNorth = m.createIfcDirection([-math.sin(a), math.cos(a)])
    site, bld = new("IfcSite", "Участок"), new("IfcBuilding", s["name"])
    run("aggregate.assign_object", m, products=[site], relating_object=proj); run("aggregate.assign_object", m, products=[bld], relating_object=site)
    P = lambda *c: m.createIfcCartesianPoint([float(v) for v in c])
    def ext(prof, h):
        e = m.createIfcExtrudedAreaSolid(prof, m.createIfcAxis2Placement3D(P(0, 0, 0)), m.createIfcDirection([0., 0., 1.]), float(h))
        return m.createIfcShapeRepresentation(body, "Body", "SweptSolid", [e])
    def rect(x0, x1, t, h):
        return ext(m.createIfcRectangleProfileDef("AREA", None, m.createIfcAxis2Placement2D(P((x0 + x1) / 2, 0)), float(x1 - x0), float(t)), h)
    def poly(pts, h):
        pts = [tuple(p) for p in pts]; pts += [] if pts[0] == pts[-1] else [pts[0]]
        return ext(m.createIfcArbitraryClosedProfileDef("AREA", None, m.createIfcPolyline([P(*p) for p in pts])), h)
    def put(e, x=0, y=0, z=0, ux=1, uy=0):
        k = np.eye(4); k[:3, 0] = ux, uy, 0; k[:3, 1] = -uy, ux, 0; k[:3, 3] = x, y, z
        run("geometry.edit_object_placement", m, product=e, matrix=k, is_si=False)
    st = {}
    for i, l in lv.items():
        st[i] = new("IfcBuildingStorey", l["name"]); st[i].Elevation = float(l["z"])
        run("aggregate.assign_object", m, products=[st[i]], relating_object=bld); put(st[i], z=l["z"])
    def add(c, n, rep, level=None):
        e = new(c, n); run("geometry.assign_representation", m, product=e, representation=rep)
        if level:
            run("spatial.assign_container", m, products=[e], relating_structure=st[level])
        return e
    for w in L:
        e = add("IfcWall", w["id"], rect(w["a"], w["b"], w["t"], w["h"]), w["level"]); e.Tag = w["id"]; put(e, *w["from"], w["z"], w["ux"], w["uy"])
        run("pset.edit_pset", m, pset=run("pset.add_pset", m, product=e, name="Pset_WallCommon"), properties={"IsExternal": bool(w["external"])})
        for o in w["ops"]:
            pos = (*pt(w, o["at"]), w["z"] + o["sill"], w["ux"], w["uy"])
            v = add("IfcOpeningElement", "Проём " + o["id"], rect(0, o["w"], w["t"] + 100, o["h"])); put(v, *pos)
            run("feature.add_feature", m, feature=v, element=e)
            if o["kind"] == "open": continue
            f = add("IfcDoor" if o["kind"] == "door" else "IfcWindow", o["id"], rect(0, o["w"], 50, o["h"]), w["level"])
            f.Tag, f.OverallWidth, f.OverallHeight = o["id"], float(o["w"]), float(o["h"]); put(f, *pos)
            run("feature.add_filling", m, opening=v, element=f)
    low = min(l["z"] for l in lv.values())
    for i, l in lv.items():
        for n, g in enumerate(slabs(L, i), 1):
            e = add("IfcSlab", f"Плита {i}.{n}", poly(g.exterior.coords, s["slab"]), i); e.PredefinedType = "BASESLAB" if l["z"] == low else "FLOOR"; put(e, z=l["z"] - s["slab"])
    for r in s.get("rooms", []):
        e = add("IfcSpace", r["id"], poly(r["poly"], lv[r["level"]]["height"])); e.LongName = r["name"]
        run("aggregate.assign_object", m, products=[e], relating_object=st[r["level"]]); put(e, z=lv[r["level"]]["z"])
    m.write(str(out))
    b = ifcopenshell.open(str(out)); log = ifcopenshell.validate.json_logger(); ifcopenshell.validate.validate(b, log)
    bad = [f"IFC: {x.get('message', x)}" for x in log.statements[:10]]
    from ifcopenshell.util.shape import get_volume
    v = sum(get_volume(ifcopenshell.geom.create_shape(ifcopenshell.geom.settings(), w).geometry) for w in b.by_type("IfcWall"))
    if abs(v - volume(L)) > .001 * volume(L):
        bad.append(f"объём стен в IFC {v:.3f} м³ вместо {volume(L):.3f}")
    if bad:
        fail(*bad)
    print(f"IFC проверен: стены {v:.2f} м³,", ", ".join(f"{c[3:]} {len(b.by_type(c))}" for c in ("IfcWall", "IfcDoor", "IfcWindow", "IfcSlab", "IfcSpace")))

def do_max(s, lv, L, out):
    from shapely import constrained_delaunay_triangles
    from shapely.geometry.polygon import orient
    q = lambda t: str(t).replace("\\", "_").replace('"', "'")
    ms = ["-- Сделано building.py. Единицы: миллиметры. Запускать в новой пустой сцене.", "(",
          'if objects.count > 0 then messageBox "Сцена не пустая. Откройте новую и запустите снова."', "else (",
          "units.SystemType = #millimeters", "units.SystemScale = 1.0",
          "fn mat n c = (local m = PhysicalMaterial name:n; m.base_color = c; m)",
          "fn lay n = (local l = LayerManager.getLayerFromName n; if l == undefined do l = LayerManager.newLayerFromName n; l)",
          "fn bx n w d h x y z a m l = (local b = Box width:w length:d height:h mapcoords:true name:n; b.material = m; b.transform = (rotateZMatrix a) * (transMatrix [x,y,z]); l.addNode b)",
          'local mW = mat "Стена" (color 226 220 206), mS = mat "Плита" (color 168 166 160), mG = mat "Стекло" (color 200 225 230), mD = mat "Дверь" (color 140 96 58)',
          "mG.transparency = 0.9", "mG.roughness = 0.02",
          'local lW = lay "Стены", lS = lay "Плиты", lO = lay "Окна и двери", lC = lay "Камеры"']
    V, F = [], []
    def mesh(n, mt, p, f):
        k = len(V); V.extend(p); F.extend([f"o {n.replace(' ', '_')}", f"usemtl {mt}"] + ["f " + " ".join(str(k + i + 1) for i in x) for x in f])
    def brick(n, w, a, b, c, d, t, mt, mv, l):
        x, y = pt(w, (a + b) / 2)
        ms.append(f'bx "{q(n)}" {b-a:.1f} {t:.1f} {d-c:.1f} {x:.1f} {y:.1f} {w["z"]+c:.1f} {math.degrees(math.atan2(w["uy"], w["ux"])):.4f} {mv} {l}')
        mesh(n, mt, [(*p, w["z"] + z) for z in (c, d) for p in quad(w, a, b, t)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    for w in L:
        for n, b in enumerate(bricks(w), 1):
            brick(f"Стена_{w['id']}_{n}", w, *b, w["t"], "wall", "mW", "lW")
        for o in w["ops"]:
            if o["kind"] == "open": continue
            dr = o["kind"] == "door"
            brick(("Дверь_" if dr else "Окно_") + o["id"], w, o["at"], o["at"] + o["w"], o["sill"], o["sill"] + o["h"], 50 if dr else 24, "door" if dr else "glass", "mD" if dr else "mG", "lO")
    B = None
    for i, l in lv.items():
        for n, g in enumerate(slabs(L, i), 1):
            g = orient(g); c = list(g.exterior.coords)[:-1]; k = len(c); z = l["z"] - s["slab"]; B = B or g.bounds; name = f"Плита_{i}_{n}"
            ms += [f'local p{i if i.isalnum() and i.isascii() else "x"}_{n} = splineShape name:"{q(name)}"'.replace("local p", "p"),]
            var = ms[-1].split(" = ")[0]; ms += [f"addNewSpline {var}"] + [f"addKnot {var} 1 #corner #line [{x:.1f},{y:.1f},{z:.1f}]" for x, y in c]
            ms += [f"close {var} 1", f"updateShape {var}", f"addModifier {var} (Extrude amount:{s['slab']:.1f})", f"{var}.material = mS", f"lS.addNode {var}"]
            ix = {(round(x, 3), round(y, 3)): j for j, (x, y) in enumerate(c)}
            T = [[ix[round(x, 3), round(y, 3)] for x, y in list(orient(t).exterior.coords)[:-1]] for t in constrained_delaunay_triangles(g).geoms]
            mesh(name, "slab", [(x, y, h) for h in (z, z + s["slab"]) for x, y in c], [t[::-1] for t in T] + [[j + k for j in t] for t in T] + [[j, (j + 1) % k, (j + 1) % k + k, j + k] for j in range(k)])
    x0, y0, x1, y1 = B; r = max(x1 - x0, y1 - y0); z = min(l["z"] for l in lv.values()); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for n, p, t in (("Камера_угол", (x0 - .9 * r, y0 - .9 * r, z + .7 * r), (cx, cy, z + 1000)), ("Камера_глаз", (cx, y0 - r, z + 1600), (cx, cy, z + 1600))):
        ms += [f'cam = TargetCamera pos:[{p[0]:.0f},{p[1]:.0f},{p[2]:.0f}] target:(TargetObject pos:[{t[0]:.0f},{t[1]:.0f},{t[2]:.0f}]) name:"{n}"', "cam.fov = 50", "lC.addNode cam", "lC.addNode cam.target"]
    ms += ['format "Готово, объектов: %\\n" objects.count', ")", ")"]
    out = Path(out); out.write_text("\ufeff" + "\n".join(ms) + "\n", encoding="utf-8")
    ob = out.with_suffix(".obj"); ob.write_text("\n".join(["# единицы: мм, ось Z вверх"] + [f"v {x:.2f} {y:.2f} {h:.2f}" for x, y, h in V] + F) + "\n", encoding="utf-8")
    vv, wall, tot = [], False, 0.0
    for ln in ob.read_text(encoding="utf-8").splitlines():
        k = ln.split()
        if k[0] == "v": vv.append(tuple(map(float, k[1:])))
        elif k[0] == "usemtl": wall = k[1] == "wall"
        elif k[0] == "f" and wall:
            p = [vv[int(i) - 1] for i in k[1:]]
            for b, c in zip(p[1:], p[2:]):
                a = p[0]; tot += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6e9
    if abs(tot - volume(L)) > .001 * volume(L):
        fail(f"объём стен в OBJ {tot:.3f} м³ вместо {volume(L):.3f}")
    print(f"OBJ проверен: стены {tot:.2f} м³. Скрипт .ms проверяется только запуском в 3ds Max.")

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=["check", "dxf", "ifc", "max"]); a.add_argument("spec"); a.add_argument("out", nargs="?")
    o = a.parse_args()
    if o.what != "check" and not o.out:
        a.error("укажите файл результата")
    s, lv, L = load(o.spec)
    if "slab" not in s:
        s["slab"] = 200; print("ВНИМАНИЕ: толщина плиты не задана, взято допущение 200 мм")
    for x in s["warn"]: print("ВНИМАНИЕ:", x)
    if o.what == "check":
        print(f"Исходник в порядке: стен {len(L)}, объём стен {volume(L):.2f} м³"); [print(f"  {r['id']} {r['name']}: {r['m2']:.2f} м²") for r in s.get("rooms", [])]
    else:
        {"dxf": do_dxf, "ifc": do_ifc, "max": do_max}[o.what](s, lv, L, o.out)
