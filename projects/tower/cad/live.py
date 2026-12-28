#!/usr/bin/env python3
"""Сценарии для показа на экране: AutoCAD чертит, 3ds Max строит башню ярус за ярусом.
   python3 live.py tower.json ПАПКА   →  kun_draw.lsp, kun_build.ms. Только латиница в именах слоёв, миллиметры (max: сантиметры для Corona)."""
import json, sys
from pathlib import Path
d = json.loads(Path(sys.argv[1]).read_text()); out = Path(sys.argv[2]); out.mkdir(exist_ok=True, parents=True)
n0 = lambda v: f"{v:.0f}"
# ---------- AutoCAD: своя новая вкладка, чужие чертежи не трогаются ----------
L = ['; Tower KUN. Draws in the current EMPTY drawing only. Units: mm.', '(defun k:lay (n c) (if (not (tblsearch "LAYER" n)) (entmake (list (cons 0 "LAYER") (cons 100 "AcDbSymbolTableRecord") (cons 100 "AcDbLayerTableRecord") (cons 2 n) (cons 70 0) (cons 62 c) (cons 6 "Continuous")))))',
 '(defun k:pl (l z c p / e) (entmake (append (list (cons 0 "LWPOLYLINE") (cons 100 "AcDbEntity") (cons 8 l) (cons 100 "AcDbPolyline") (cons 90 (length p)) (cons 70 c) (cons 38 z)) (mapcar (function (lambda (q) (cons 10 q))) p))))',
 '(defun k:ln (l a b) (entmake (list (cons 0 "LINE") (cons 8 l) (cons 10 a) (cons 11 b))))', '(defun k:ci (l c r) (entmake (list (cons 0 "CIRCLE") (cons 8 l) (cons 10 c) (cons 40 r))))',
 '(defun k:tx (p h s) (entmake (list (cons 0 "TEXT") (cons 8 "K-TEXT") (cons 10 p) (cons 40 h) (cons 1 s))))',
 '(defun k:wait (ms) (command "_.REDRAW") (command "_.DELAY" ms))', '(defun c:KUN ( / )', '(if (ssget "_X") (alert "KUN: open a NEW empty drawing first. Nothing was changed.") (progn', '(setvar "CMDECHO" 0) (setvar "INSUNITS" 4)',
 '(foreach q (quote (("K-FACADE" 4) ("K-BELT" 8) ("K-GOLD" 40) ("K-CORE" 1) ("K-COLS" 5) ("K-POST" 150) ("K-WALL" 7) ("K-TEXT" 7))) (k:lay (car q) (cadr q)))',
 '(command "_.-VIEW" "_SWISO") (command "_.ZOOM" "_W" (list -60000 -60000 0) (list 60000 60000 432000)) (command "_.ZOOM" "_C" (list 0 0 216000) 620000)']
P = lambda pts: "(quote (" + " ".join(f"({n0(x)} {n0(y)})" for x, y in pts) + "))"
for f in d["floors"]:
    e = f["edge"][::2]; L.append(f'(k:pl "{"K-BELT" if f["belt"] else "K-FACADE"}" {n0(f["z"])} 1 {P(e)})')
    z = f["z"]
    for k in d["core"]:
        if k["z0"] <= z < k["z1"]: L.append(f'(k:ci "K-CORE" (list {n0(k["cx"])} {n0(k["cy"])} {n0(z)}) {n0(k["r"])})')
    for g, l in (("columns", "K-COLS"), ("posts", "K-POST")):
        for c in d[g]:
            for s in c["segs"]:
                if z <= s["a"][2] < z + f["h"]: L.append(f'(k:ln "{l}" (list {" ".join(map(n0, s["a"]))}) (list {" ".join(map(n0, s["b"]))}))')
    a = [q for q in d["axis"] if z <= q[2] <= z + f["h"]]
    L += [f'(k:ln "K-GOLD" (list {" ".join(map(n0, p))}) (list {" ".join(map(n0, q))}))' for p, q in zip(a, a[1:])] + ['(k:wait 60)']
for i, p in enumerate(d["plans"]):
    ox = 150000 + i * 95000; f = d["floors"][p["floor"] - 1]; L.append(f'(command "_.PLAN" "_W") (command "_.ZOOM" "_C" (list {ox} 0 0) 80000)'); L.append(f'(k:pl "K-FACADE" 0 1 {P([(x + ox, y) for x, y in f["edge"]])})')
    for j, (a, b) in enumerate(p["walls"]):
        L.append(f'(k:ln "K-WALL" (list {n0(a[0]+ox)} {n0(a[1])} 0) (list {n0(b[0]+ox)} {n0(b[1])} 0))')
        if j % 25 == 24: L.append('(k:wait 30)')
    for c in d["columns"]:
        for s in c["segs"]:
            if s["a"][2] <= f["z"] < s["b"][2]: t = (f["z"] - s["a"][2]) / (s["b"][2] - s["a"][2]); L.append(f'(k:ci "K-COLS" (list {n0(s["a"][0]+(s["b"][0]-s["a"][0])*t+ox)} {n0(s["a"][1]+(s["b"][1]-s["a"][1])*t)} 0) {n0(s["r"])})')
    L += [f'(k:tx (list {ox-30000} 34000 0) 1500 "KUN  Floor {p["floor"]}  +{f["z"]/1000:.1f} m")', '(k:wait 900)']
L += ['(command "_.ZOOM" "_E")', '(princ "\\nKUN: done")', '))', '(princ))', '(princ "\\nType KUN and press Enter")', '(princ)']
# команда закрывается: progn, if, defun
src = "\n".join(L) + "\n"; (out / "kun_draw.lsp").write_text(src, "ascii")
depth = 0; q = False
for ch_i, ch in enumerate(src.split("\n", 1)[1]):
    if ch == '"': q = not q
    elif not q: depth += (ch == "(") - (ch == ")")
print("lsp скобки", depth, len(src) // 1024, "КБ")
