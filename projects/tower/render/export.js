// Экспорт формы башни для рендера. Форма: ../page/geometry.js, каркас: ../page/structure.json, низ, сады и вершина: ../page/extras.js.
// Запуск: NODE_PATH=<папка с three@0.128>/node_modules node export.js <куда>/tower.json
const fs = require('fs'), path = require('path'), vm = require('vm'), T = require('three'), P = path.join(__dirname, '../page');
const G = require(P + '/geometry.js'), STRUCT = JSON.parse(fs.readFileSync(P + '/structure.json')), D = G.D, r3 = x => Math.round(x * 1e4) / 1e4;
const out = { floors: G.floors.map(f => ({ ...f, void: G.voidAt(f), core: G.core(f.z) })), uses: G.uses, struct: STRUCT };

// ---------- кассеты: по одной на этаж, высокие этажи делятся на ряды около 3 м (отчёт 4) ----------
const NP = G.panels, rows = [...G.floors]; for (let z = G.LAST, i = 100; z < G.H; z += 4, i++) rows.push({ i, z, h: 4, use: 'top', seg: 8, j: 9, belt: false });
const pt = (j, q) => { const a = j / NP * 2 * Math.PI, z = G.zcap(a, q), r = G.r(a, z); return [r * Math.cos(a), r * Math.sin(a), z]; };
const C = out.cassettes = { p: [], row: [], sub: [], nsub: [], shelf: [], j: [], use: [], belt: [], groove: [], gar: [], lat0: [], lat1: [], z0: [], z1: [] };
for (const f of rows) { const sh = f.use === 'top' ? 0 : G.shelves(f).length && G.wide(f) ? 1 : G.shelves(f).length, n = f.h > 5.9 ? Math.round(f.h / 3) : 1; for (let s = 0; s < n; s++) for (let j = 0; j < NP; j++) {
  const z0 = f.z + f.h * s / n, z1 = f.z + f.h * (s + 1) / n, a = (j + .5) / NP * 2 * Math.PI, q = [pt(j, z0), pt(j + 1, z0), pt(j + 1, z1), pt(j, z1)];
  if (f.z >= G.WALL && q[2][2] - q[1][2] + q[3][2] - q[0][2] < .02) continue;
  C.p.push(...q.flat().map(r3)); C.row.push(f.i); C.sub.push(s); C.nsub.push(n); C.shelf.push(sh); C.j.push(j); C.use.push(G.uses[f.use].id); C.belt.push(+f.belt); C.groove.push(r3(G.groove(a, (z0 + z1) / 2))); C.lat0.push(r3(G.lattice(j / NP * 2 * Math.PI, Math.max(6.01, (z0 + z1) / 2) * (z0 >= 6)))); C.lat1.push(r3(G.lattice((j + 1) / NP * 2 * Math.PI, (z0 + z1) / 2 * (z0 >= 6)))); C.gar.push(+(f.i < 100 && G.inGarden(a, f))); C.z0.push(r3(z0)); C.z1.push(r3(z1)); } }

// ---------- края перекрытий: то же правило, что в ../page/scene.js ----------
const K = 360, edge = (f, z, k) => { const a = k / K * 2 * Math.PI; let r = G.r(a, z) - .34; const w = f ? G.voidAt(f) : 0; if (w && Math.abs(G.wrap(a / D - G.phi(f.z))) < w) r = Math.min(r, G.core(z) + 2.5);
  if (f && (f.z === 388 || f.z === 392) && Math.cos(a) < 0 && Math.abs(5.3 * Math.tan(a)) < 9.2) r = Math.min(r, -5.3 / Math.cos(a));
  if (z > G.WALL) { const lim = G.rimX(z + (f ? f.h : 0)); if (r * Math.cos(a) < lim) r = Math.cos(a) < 0 && lim < 0 ? lim / Math.cos(a) : Math.max(0, .1); } return r3(Math.max(.1, r)); };
out.slabs = [...G.floors, null].map(f => ({ z: f ? f.z : G.LAST, r: [...Array(K).keys()].map(k => edge(f, f ? f.z : G.LAST, k)) }));
out.skin = []; for (let z = 0; z <= 440; z += 2) out.skin.push([...Array(K).keys()].map(k => r3(G.r(k * D, Math.min(z, 432)))));   // для проверок и мебели

// ---------- низ, сады, вершина: выполняем extras.js и записываем, что он ставит ----------
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, X = out.extras = { inst: [], mesh: [], bars: [] }, yup = v => [r3(v[0]), r3(-v[2]), r3(v[1])];
const std = (c, o = {}) => { const m = new T.MeshStandardMaterial({ color: c }); m.name = c; return m; }, V3 = (x, y, z) => new T.Vector3(x, y, z), extra = new T.Group();
const nm = (g, n) => { g.name = n; return g; }, box = nm(new T.BoxGeometry(1, 1, 1), 'box'), cyl = nm(new T.CylinderGeometry(1, 1, 1, 14), 'cyl'), ball = nm(new T.IcosahedronGeometry(1, 1), 'ball'), cone = nm(new T.ConeGeometry(1, 1, 8), 'cone');
const api = { T, M: { glow: std('glow') }, box, cyl, ball, cone, std, V3, rnd, extra, CP: [], line: () => {}, lin: c => new T.Color(c),
  inst: (g, m, list) => { X.inst.push({ g: g.name || 'lathe', m: m.name, l: list.map(l => l.slice(0, 7).map(v => typeof v === 'number' ? r3(v) : v)) }); },
  mesh: (g, m, p, o = {}) => { const x = new T.Mesh(g, m); if (o.at) x.position.set(...o.at); x.userData.rec = 1; p.add(x); return x; } };
vm.runInNewContext(fs.readFileSync(P + '/extras.js', 'utf8') + ';buildExtras(api)', { G, api, Math, console, Object, Array, Set });
extra.updateMatrixWorld(true);
extra.traverse(o => { if (o.isInstancedMesh) { const l = [], m = new T.Matrix4(), a = V3(), q = new T.Quaternion(), s = V3(), y = V3(); for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, m); m.decompose(a, q, s); y.set(0, 1, 0).applyQuaternion(q).multiplyScalar(s.y / 2); l.push([...yup([a.x - y.x, a.y - y.y, a.z - y.z]), ...yup([a.x + y.x, a.y + y.y, a.z + y.z]), r3(s.x)]); } X.bars.push({ m: o.material.name, l }); }
  else if (o.isMesh) { const p = o.geometry.attributes.position, v = []; for (let i = 0; i < p.count; i++) v.push(...yup(V3().fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld).toArray())); X.mesh.push({ g: o.geometry.name || 'strip', m: o.material.name, v, i: o.geometry.index ? [...o.geometry.index.array] : null }); } });
out.phi = [...Array(433).keys()].map(z => r3(G.phi(z))); out.R = [...Array(433).keys()].map(z => r3(G.R(z)));
fs.writeFileSync(process.argv[2], JSON.stringify(out));
console.log('кассет', C.j.length, '| перекрытий', out.slabs.length, '| inst', X.inst.map(i => i.g + i.m + ':' + i.l.length).join(' '), '| mesh', X.mesh.map(m => m.g + m.m).join(' '), '| bars', X.bars.map(b => b.m + ':' + b.l.length).join(' '));
