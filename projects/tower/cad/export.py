#!/usr/bin/env python3
"""Башня «Күн» для AutoCAD, Revit и 3ds Max из одного источника формы. Миллиметры.
   node dump.js > tower.json ; python3 export.py dxf|ifc|obj|live tower.json ПАПКА"""
import json, math, sys, collections
from pathlib import Path
def shaft_out(d, z): return max([k["r"] for k in d["core"] if k["z0"] <= z < k["z1"]] or [0])

def dxf(d, out):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment as TA
    from shapely.geometry import Polygon
    x = ezdxf.new("R2018", setup=True); x.units = 4; x.header["$MEASUREMENT"] = 1; x.styles.add("ARCH", font="arial.ttf")
    for n, c, w in (("A-FACADE", 4, 35), ("A-WALL", 7, 35), ("A-ROOM", 8, 13), ("A-TEXT", 7, 18), ("A-DIMS", 3, 18), ("S-CORE", 1, 50), ("S-COLS", 5, 50), ("S-POST", 150, 25), ("S-BRACE", 30, 18), ("A-ELEV", 7, 13), ("A-GOLD", 40, 35), ("A-SLAB", 252, 25), ("A-GRID", 9, 9), ("A-VPORT", 9, 0)): x.layers.add(n, color=c, lineweight=w)
    x.layers.get("A-VPORT").dxf.plot = 0
    st = x.dimstyles.duplicate_entry("EZDXF", "KUN"); st.dxf.dimtxt, st.dxf.dimscale, st.dxf.dimlfac, st.dxf.dimtsz, st.dxf.dimexe, st.dxf.dimexo, st.dxf.dimdec, st.dxf.dimtxsty, st.dxf.dimpost = 2.5, 100, 1, 1.5, 1.5, 2, 0, "ARCH", "<>"
    m = x.modelspace(); T = lambda s, p, h, l="A-TEXT", a=TA.MIDDLE_CENTER: m.add_text(s, height=h, dxfattribs={"layer": l, "style": "ARCH"}).set_placement(p, align=a)
    at = lambda s, z: (lambda t: [s["a"][i] + (s["b"][i] - s["a"][i]) * t for i in (0, 1)])((z - s["a"][2]) / (s["b"][2] - s["a"][2]))
    rows = {r["row"]: r for r in d["rows"]}; views = []
    for i, p in enumerate(d["plans"]):
        ox = i * 100000; f = d["floors"][p["floor"] - 1]; S = lambda q: (q[0] + ox, q[1]); z = f["z"] + 1200; rr = rows[p["floor"]]; k = 1200 / f["h"]; N = len(rr["v"]) // 2
        m.add_lwpolyline([S([a + (b - a) * k for a, b in zip(rr["v"][j][:2], rr["v"][j + N][:2])]) for j in range(N)], close=True, dxfattribs={"layer": "A-FACADE"})
        for a, b in p["walls"]: m.add_line(S(a), S(b), dxfattribs={"layer": "A-WALL"})
        for r in p["rooms"]:
            m.add_lwpolyline([S(q) for q in r["poly"]], close=True, dxfattribs={"layer": "A-ROOM"}); P = Polygon(r["poly"]); c = P.representative_point(); b = P.bounds; h = min(420, (b[2] - b[0]) * .9 / (.7 * len(r["name"])))
            if h > 90: T(r["name"], (c.x + ox, c.y), h)
        for g, l in ((d["columns"], "S-COLS"), (d["posts"], "S-POST")):
            for c in g:
                for s in c["segs"]:
                    if s["a"][2] <= z < s["b"][2]:
                        q = at(s, z); m.add_circle(S(q), s["r"], dxfattribs={"layer": l}); h = m.add_hatch(dxfattribs={"layer": l, "color": 256}); h.paths.add_edge_path().add_arc(S(q), s["r"], 0, 360)
                        if l == "S-COLS": T(c["id"], (q[0] + ox + s["r"] + 500, q[1] + s["r"] + 300), 350, l)
        for a in range(0, 180, 30): m.add_line(S([36000 * math.cos(math.radians(a)), 36000 * math.sin(math.radians(a))]), S([-36000 * math.cos(math.radians(a)), -36000 * math.sin(math.radians(a))]), dxfattribs={"layer": "A-GRID", "linetype": "CENTER", "ltscale": 500})
        xs = [v[0] for v in rr["v"]]; ys = [v[1] for v in rr["v"]]
        m.add_linear_dim(base=(ox, min(ys) - 4000), p1=(min(xs) + ox, 0), p2=(max(xs) + ox, 0), dimstyle="KUN", dxfattribs={"layer": "A-DIMS"}).render(); m.add_linear_dim(base=(min(xs) + ox - 4000, 0), p1=(ox, min(ys)), p2=(ox, max(ys)), angle=90, dimstyle="KUN", dxfattribs={"layer": "A-DIMS"}).render()
        T(f"Этаж {p['floor']}. {p['title']}. Отметка +{f['z']/1000:.1f} м", (ox - 34000, 41500), 1100, a=TA.LEFT); T(p["note"], (ox - 34000, 39600), 500, a=TA.LEFT); T("ЭСКИЗ, НЕ ДЛЯ СТРОИТЕЛЬСТВА", (ox - 34000, -40500), 500, a=TA.LEFT)
        m.add_line((ox + 33000, 36000), (ox + 33000, 41000), dxfattribs={"layer": "A-TEXT"}); T("С", (ox + 33000, 42000), 900); views.append((f"План {p['floor']}", (ox, 500), 88000, 118000, 100))
    ex, sx = 500000, 640000   # южный фасад и разрез север-юг
    for r in d["rows"]:
        for a, b, c, e, mt in r["f"]:
            v = r["v"]; q = [v[a], v[b], v[c], v[e]]
            if (q[1][0] - q[0][0]) > 0: m.add_lwpolyline([(ex + k[0], k[2]) for k in q], close=True, dxfattribs={"layer": "A-GOLD" if mt in ("Стекло золотое", "Бронза") else "A-ELEV"})
    m.add_line((ex - 45000, 0), (ex + 45000, 0), dxfattribs={"layer": "A-WALL"}); T("Южный фасад", (ex, -9000), 4000)
    for side, s in ((d["north"], -1), (d["south"], 1)): m.add_lwpolyline([(sx + s * -a, z) for a, z in side], dxfattribs={"layer": "A-FACADE"})
    for f in d["floors"]:
        n = len(f["edge"]); up, dn = f["edge"][n // 4][1], f["edge"][3 * n // 4][1]; m.add_lwpolyline([(sx + dn, f["z"]), (sx + up, f["z"]), (sx + up, f["z"] - 420), (sx + dn, f["z"] - 420)], close=True, dxfattribs={"layer": "A-SLAB"})
    for k in d["core"]:
        for s in (-1, 1): m.add_lwpolyline([(sx + k["cy"] + s * k["r"], k["z0"]), (sx + k["cy"] + s * k["r"], k["z1"]), (sx + k["cy"] + s * (k["r"] - k["t"]), k["z1"]), (sx + k["cy"] + s * (k["r"] - k["t"]), k["z0"])], close=True, dxfattribs={"layer": "S-CORE"})
    for c in d["columns"]:
        if c["id"] in ("К4", "К10"):
            for s in c["segs"]: m.add_lwpolyline([(sx + s[e][1] + w * s["r"], s[e][2]) for e, w in (("a", -1), ("b", -1), ("b", 1), ("a", 1))], close=True, dxfattribs={"layer": "S-COLS"})
    T("Разрез юг–север", (sx, -9000), 4000); m.add_line((sx - 45000, 0), (sx + 45000, 0), dxfattribs={"layer": "A-WALL"})
    zs = [0] + [f["z"] + f["h"] for f in d["floors"] if f["belt"]] + [404000, 432000]
    for z in zs: m.add_line((sx + 36000, z), (sx + 52000, z), dxfattribs={"layer": "A-DIMS"}); T(f"+{z/1000:.1f}", (sx + 53000, z), 3000, "A-DIMS", TA.MIDDLE_LEFT)
    views.append(("Фасад и разрез", (577000, 212000), 260000, 480000, 500))
    for n, c, w, h, sc in views:
        L = x.layouts.new(n); W, HH = w / sc + 20, h / sc + 20; L.page_setup(size=(W, HH), margins=(5, 5, 5, 5), units="mm"); L.add_viewport(center=(W / 2 - 5, HH / 2 - 5), size=(w / sc, h / sc), view_center_point=c, view_height=h, dxfattribs={"layer": "A-VPORT"})
    x.layouts.delete("Layout1"); path = Path(out) / "kun.dxf"; x.saveas(path)
    b = ezdxf.readfile(path); a = b.audit(); assert not a.has_errors, a.errors[:3]
    n = collections.Counter(e.dxf.layer for e in b.modelspace()); assert n["A-WALL"] == sum(len(p["walls"]) for p in d["plans"]) + 2; print("DXF:", dict(n), "листов", len(views))

def ifc(d, out):
    import numpy as np, ifcopenshell, ifcopenshell.api, ifcopenshell.validate
    run = ifcopenshell.api.run; m = run("project.create_file", version="IFC4"); new = lambda c, n: run("root.create_entity", m, ifc_class=c, name=n)
    proj = new("IfcProject", d["name"]); run("unit.assign_unit", m, length={"is_metric": True, "raw": "MILLIMETERS"}); ctx = run("context.add_context", m, context_type="Model"); body = run("context.add_context", m, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=ctx)
    site, bld = new("IfcSite", "Участок условный"), new("IfcBuilding", d["name"]); run("aggregate.assign_object", m, products=[site], relating_object=proj); run("aggregate.assign_object", m, products=[bld], relating_object=site)
    P = lambda *c: m.createIfcCartesianPoint([float(v) for v in c]); D = lambda *c: m.createIfcDirection([float(v) for v in c])
    def place(e, z=0): k = np.eye(4); k[2, 3] = z; run("geometry.edit_object_placement", m, product=e, matrix=k, is_si=False)
    sty = {}
    def paint(it, n, rgb, tr=0.):
        if n not in sty: s = run("style.add_style", m, name=n); run("style.add_surface_style", m, style=s, ifc_class="IfcSurfaceStyleShading", attributes={"SurfaceColour": {"Name": None, "Red": rgb[0], "Green": rgb[1], "Blue": rgb[2]}, "Transparency": tr}); sty[n] = s
        m.createIfcStyledItem(it, [sty[n]], None)
    st, box = {}, collections.defaultdict(list)
    for f in d["floors"]: s = new("IfcBuildingStorey", f"{f['n']}. {f['name']}"); s.Elevation = f["z"]; st[f["n"]] = s; place(s, f["z"])
    run("aggregate.assign_object", m, products=list(st.values()), relating_object=bld)
    floor = lambda z: max((f for f in d["floors"] if f["z"] <= z + 1), key=lambda f: f["z"])["n"]
    def add(c, n, items, typ, lv): e = new(c, n); run("geometry.assign_representation", m, product=e, representation=m.createIfcShapeRepresentation(body, "Body", typ, items)); place(e); box[lv].append(e); return e
    for f in d["floors"]:
        pr = m.createIfcArbitraryClosedProfileDef("AREA", None, m.createIfcPolyline([P(*q) for q in f["edge"] + f["edge"][:1]])); it = m.createIfcExtrudedAreaSolid(pr, m.createIfcAxis2Placement3D(P(0, 0, f["z"] - 420)), D(0, 0, 1), 420.); paint(it, "Плита", (.78, .76, .72)); add("IfcSlab", f"Плита {f['n']}", [it], "SweptSolid", f["n"]).PredefinedType = "FLOOR"
    def rod(s, n, c, col, lv):
        a, b = np.array(s["a"], float), np.array(s["b"], float); v = b - a; L = float(np.linalg.norm(v)); v /= L; u = np.cross(v, [1, 0, 0] if abs(v[0]) < .9 else [0, 1, 0]); u /= np.linalg.norm(u); it = m.createIfcExtrudedAreaSolid(m.createIfcCircleProfileDef("AREA", None, None, float(s["r"])), m.createIfcAxis2Placement3D(P(*a), D(*v), D(*u)), D(0, 0, 1), L); paint(it, *col); return add(c, n, [it], "SweptSolid", lv)
    for c in d["columns"]:
        for i, s in enumerate(c["segs"]): rod(s, f"{c['id']}.{i+1}", "IfcColumn", ("Колонна", (.35, .45, .55)), floor(s["a"][2]))
    for c in d["posts"]:
        for s in c["segs"]: rod(s, c["id"], "IfcColumn", ("Стойка", (.85, .87, .88)), floor(s["a"][2]))
    for i, s in enumerate(d["braces"]): rod(s, f"Раскос {i+1}", "IfcMember", ("Раскос", (.75, .35, .2)), floor(min(s["a"][2], s["b"][2])))
    for i, k in enumerate(d["core"]):
        pr = m.createIfcCircleHollowProfileDef("AREA", None, m.createIfcAxis2Placement2D(P(k["cx"], k["cy"])), float(k["r"]), float(k["t"])); it = m.createIfcExtrudedAreaSolid(pr, m.createIfcAxis2Placement3D(P(0, 0, k["z0"])), D(0, 0, 1), float(k["z1"] - k["z0"])); paint(it, "Ядро", (.6, .62, .64)); add("IfcWall", f"Ядро {i+1}", [it], "SweptSolid", floor(k["z0"]))
    COL = {"Стекло": ((.62, .74, .80), .35), "Стекло золотое": ((.85, .62, .28), .25), "Алюминий": ((.91, .92, .93), 0.), "Графит": ((.23, .25, .26), 0.), "Бронза": ((.77, .55, .23), 0.)}
    for r in d["rows"]:
        its = []
        for mt in COL:
            fs = [q for q in r["f"] if q[4] == mt]
            if not fs: continue
            tri = [t for a, b, c, e, _ in fs for t in ((a, b, c), (a, c, e)) if len({tuple(r["v"][i]) for i in t}) == 3]; used = sorted({i for t in tri for i in t}); ix = {v: i + 1 for i, v in enumerate(used)}
            it = m.createIfcTriangulatedFaceSet(m.createIfcCartesianPointList3D([[float(c) for c in r["v"][i]] for i in used]), None, False, [[ix[i] for i in t] for t in tri]); paint(it, mt, *COL[mt]); its.append(it)
        if its: add("IfcCurtainWall", f"Фасад, ряд {r['row']}", its, "Tessellation", r["n"])
    for n, e in box.items(): run("spatial.assign_container", m, products=e, relating_structure=st[n])
    for p in d["plans"]:
        f = d["floors"][p["floor"] - 1]; sp = []
        for r in p["rooms"]:
            pr = m.createIfcArbitraryClosedProfileDef("AREA", None, m.createIfcPolyline([P(*q) for q in r["poly"] + r["poly"][:1]])); e = new("IfcSpace", r["name"]); run("geometry.assign_representation", m, product=e, representation=m.createIfcShapeRepresentation(body, "Body", "SweptSolid", [m.createIfcExtrudedAreaSolid(pr, m.createIfcAxis2Placement3D(P(0, 0, f["z"])), D(0, 0, 1), f["h"] - 420.)])); place(e); sp.append(e)
        run("aggregate.assign_object", m, products=sp, relating_object=st[p["floor"]])
    path = Path(out) / "kun.ifc"; m.write(str(path)); b = ifcopenshell.open(str(path)); log = ifcopenshell.validate.json_logger(); ifcopenshell.validate.validate(b, log); assert not log.statements, log.statements[:2]
    print("IFC:", {c: len(b.by_type(c)) for c in ("IfcBuildingStorey", "IfcSlab", "IfcColumn", "IfcMember", "IfcWall", "IfcCurtainWall", "IfcSpace")}, path.stat().st_size // 1024, "КБ")

if __name__ == "__main__":
    d = json.loads(Path(sys.argv[2]).read_text()); Path(sys.argv[3]).mkdir(exist_ok=True, parents=True); globals()[sys.argv[1]](d, sys.argv[3])
