#!/usr/bin/env python3
"""Показ на экране: AutoCAD сам чертит башню этаж за этажом, потом планы.
   python3 live.py tower.json kun_show.scr [путь для сохранения DWG]
   Только обычные команды черчения, без LISP: загрузку кода AutoCAD справедливо блокирует. Миллиметры, слои латиницей.
   Запуск: acad.exe /t acadiso.dwt /b kun_show.scr  — всегда новый чертёж, открытые файлы не трогает."""
import json, sys
from pathlib import Path
d = json.loads(Path(sys.argv[1]).read_text()); quick = "--quick" in sys.argv; args = [a for a in sys.argv[1:] if a != "--quick"]
L = []; add = L.append; p3 = lambda q: "_non " + ",".join(f"{v:.0f}" for v in (list(q) + [0])[:3]); cur = None
def lay(n):
    global cur
    if n != cur: add(f"_.-LAYER _S {n}"); add(""); cur = n
def line(l, a, b): lay(l); add(f"_.LINE {p3(a)} {p3(b)}"); add("")
def ring(l, pts, z): lay(l); add("_.3DPOLY " + " ".join(p3((x, y, z)) for x, y in pts) + " _C")
def circ(l, c, r): lay(l); add(f"_.CIRCLE {p3(c)} {r:.0f}")
wait = lambda ms: None if quick else add(f"_.DELAY {ms}")
for n, c in dict(FACADE=4, BELT=8, GOLD=40, CORE=1, COLS=5, POST=150, WALL=7, TEXT=7).items(): add(f"_.-LAYER _M K-{n} _C {c} K-{n}"); add("")
add("_.-VIEW _SWISO"); add("_.ZOOM _C _non 0,0,216000 620000")
for f in d["floors"]:
    z = f["z"]; ring("K-BELT" if f["belt"] else "K-FACADE", f["edge"][::2], z)
    for k in d["core"]:
        if k["z0"] <= z < k["z1"]: circ("K-CORE", (k["cx"], k["cy"], z), k["r"])
    for g, l in (("columns", "K-COLS"), ("posts", "K-POST")):
        for c in d[g]:
            for s in c["segs"]:
                if z <= s["a"][2] < z + f["h"]: line(l, s["a"], s["b"])
    a = [q for q in d["axis"] if z <= q[2] <= z + f["h"]]
    for p, q in zip(a, a[1:]): line("K-GOLD", p, q)
    wait(100)
wait(1500)
for i, p in enumerate(d["plans"]):
    ox = 150000 + i * 95000; f = d["floors"][p["floor"] - 1]; add("_.PLAN _W"); add(f"_.ZOOM _C _non {ox},0,0 80000"); ring("K-FACADE", [(x + ox, y) for x, y in f["edge"]], 0)
    for k in d["core"]:
        if k["z0"] <= f["z"] < k["z1"]: circ("K-CORE", (k["cx"] + ox, k["cy"], 0), k["r"])
    for c in d["columns"]:
        for s in c["segs"]:
            if s["a"][2] <= f["z"] < s["b"][2]: t = (f["z"] - s["a"][2]) / (s["b"][2] - s["a"][2]); circ("K-COLS", (s["a"][0] + (s["b"][0] - s["a"][0]) * t + ox, s["a"][1] + (s["b"][1] - s["a"][1]) * t, 0), s["r"])
    for j, (a, b) in enumerate(p["walls"]):
        line("K-WALL", (a[0] + ox, a[1]), (b[0] + ox, b[1]))
        if j % 8 == 7: wait(60)
    lay("K-TEXT"); add(f"_.-TEXT _non {ox-30000},34000,0 1500 0 KUN  Floor {p['floor']}  +{f['z']/1000:.1f} m"); wait(1200)
add("_.-VIEW _SWISO"); add("_.ZOOM _E")
if len(args) > 2: add(f'_.SAVEAS 2018 "{args[2]}"')
Path(args[1]).write_text("\n".join(L) + "\n", "ascii"); print(len(L), "строк,", sum(map(len, L)) // 1024, "КБ")
