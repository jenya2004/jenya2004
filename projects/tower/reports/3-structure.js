// Конструктор: прикидка каркаса башни «Күн» и запись page/structure.json.
// Запуск: node reports/3-structure.js. Уровень точности: эскиз, не расчёт для стройки.
const fs = require('fs'), path = require('path');
const G = require(path.join(__dirname, '../page/geometry.js'));
const { D, R, r: rim2, phi, wrap, rim } = G, PI = Math.PI;

// ---------- 1. ДОПУЩЕНИЯ ----------
const A = {
  gFloor: 6.8,   // кН/м²: плита по профлисту 3,2; балки 0,8; полы, потолки, сети 1,8; перегородки 1,0
  gBelt: 15,     // кН/м²: пояс с фермами и оборудованием
  qLive: { pub: 4, off: 3, hot: 2, res: 2, top: 4, tec: 5 }, liveRed: .6,   // полезная и её снижение на большое число этажей
  gGlass: 1.0,   // кН/м² фасада
  gCoreIn: 6,    // кН/м² внутри ядра: лестницы, шахты, лобби
  coreCross: .35, // внутренние стены ядра, доля веса колец
  rc: 26,        // кН/м³
  qb: .77, z0: .3, cf: .9,  // ветер: 0,77 кПа (отчёт климата, выдержка), городская местность, лобовой коэффициент
  Ecore: 40e6, Ecol: 48e6,  // кПа; колонны со сталью 6 %
  coreCrack: .7, // проёмы и трещины ядра
  fcol: z => z < 240 ? 53e3 : 44e3, // кПа: C80 / C60 + 6 % стали, запас на случайный изгиб 0,85
  fcore: 45e3 * .85, open: .8,  // кПа, C80; доля сечения стен без проёмов
};
// ---------- 2. СХЕМА ----------
const N = 12, ANG = i => i * 30, KR = .68;               // колонны через 30° от востока
const colR = [1.2, 1.15, 1.05, .95, .85, .75, .65, .5, .35]; // радиус колонны по отсекам
const Z = [0, 48, 96, 144, 192, 240, 288, 336, 384];     // узлы колонн, верх поясов
const beltH = [6, 6, 6, 4.8, 4.8, 4.8, 4.8, 4.8];        // пояс i: Z[i+1]-beltH[i] … Z[i+1]
const OUT = process.env.OUT ? process.env.OUT.split(',').map(Number) : [1, 2, 4, 6]; // пояса с радиальными фермами
const core = [
  { z0: 0, z1: 96, cx: 0, cy: 0, r: 14, t: 1.5 }, { z0: 96, z1: 144, cx: 0, cy: 0, r: 14, t: 1.3 },
  { z0: 144, z1: 240, cx: 0, cy: 0, r: 12, t: 1 }, { z0: 240, z1: 288, cx: 0, cy: 0, r: 12, t: .8 },
  { z0: 0, z1: 336, cx: 0, cy: 0, r: 10, t: .8 }, { z0: 336, z1: 384, cx: 0, cy: 0, r: 10, t: .6 },
  { z0: 384, z1: 402, cx: 5.5, cy: 0, r: 6.5, t: .4 }];  // r — наружная грань
const bay = z => { let k = 0; while (k < 8 && z >= Z[k + 1]) k++; return k; };
const Rc = z => { if (z >= 384) return KR * R(z); const k = bay(z), t = (z - Z[k]) / 48; return KR * (R(Z[k]) * (1 - t) + R(Z[k + 1]) * t); }; // прямые между поясами
const P = (rad, deg, z) => [rad * Math.cos(deg * D), rad * Math.sin(deg * D), z];
const CLR = .4, CUT = 1.9;                                // отступ от стекла; отступ от косого среза по вертикали (стекло на 1,5 м ниже края)

// ---------- 3. МОДЕЛЬ ----------
const topOf = (rad, deg, rho) => { let z = 432; for (let i = 0; i < 40; i++) z = Math.min(z, rim(rad(z) * Math.cos(deg * D) - rho) - CUT); return z; };
const columns = [];
for (let i = 0; i < N; i++) {
  const d = ANG(i), segs = [];
  for (let k = 0; k < 8; k++) segs.push({ a: P(Rc(Z[k]), d, Z[k]), b: P(KR * R(Z[k + 1]), d, Z[k + 1]), r: colR[k] });
  const zt = topOf(z => KR * R(z), d, colR[8]); if (zt > 385) segs.push({ a: P(Rc(384), d, 384), b: P(KR * R(zt), d, zt), r: colR[8] });
  columns.push({ id: 'К' + (i + 1), segs });
}
const posts = [], POST = [.35, .3, .3, .28, .28, .28, .25, .25, .22], skipped = [];
for (let k = 0; k < 9; k++) for (let j = 0; j < 24; j++) {
  const d = j * 15, rho = POST[k], hang = k === 0 && Math.abs(wrap(d - phi(0))) < 20, za = hang ? 27 : Z[k]; let zb = k < 8 ? Z[k + 1] - beltH[k] : topOf(z => R(z) - CLR - rho - .05, d, rho);
  if (k === 8 && zb < 390) continue;
  // самая наружная прямая, которая вся лежит внутри контура
  const zs = []; for (let q = 0; q <= 60; q++) zs.push(za + (zb - za) * q / 60);
  const lim = zs.map(z => { let m = 1e9; for (let w = -1; w <= 1; w++) m = Math.min(m, rim2((d + w * rho / R(z) / D) * D, z)); return m - CLR - rho - .03; });
  let best = null; for (let ra = lim[0]; ra > Rc(za); ra -= .05) { let rb = 1e9; zs.forEach((z, q) => { if (q) { const t = q / 60; rb = Math.min(rb, (lim[q] - ra * (1 - t)) / t); } }); rb = Math.min(rb, lim[60]); if (!best || ra + rb > best[0] + 1e-9) best = [ra + rb, ra, rb]; }
  const gapA = best ? best[1] - Rc(za) : 0, gapB = best ? best[2] - Rc(zb) : 0, need = k === 8 ? 1.5 : 2.2;
  if (Math.min(gapA, gapB) < need) { skipped.push({ k, d, over: Math.max(...zs.map(z => rim2(d * D, z) - Rc(z))) }); continue; }
  // у главного входа до земли стоек нет: этажи 27–42 м висят на поясе (подвеска «П»)
  posts.push({ id: (hang ? 'П' : 'С') + (k + 1) + '-' + String(d).padStart(3, '0'), k, d, segs: [{ a: P(best[1], d, za), b: P(best[2], d, zb), r: rho }] });
}
const braces = [], bar = (a, b, r, kind) => braces.push({ a, b, r, kind });
const mid = (p, q) => p.map((v, i) => (v + q[i]) / 2);
for (let k = 0; k < 8; k++) {
  const zt = Z[k + 1] - .35, zb = Z[k + 1] - beltH[k] + .35, c = (i, z) => P(Rc(z), ANG(i), z);
  for (let i = 0; i < N; i++) { // кольцевая ферма между колоннами
    const a = c(i, zb), b = c(i + 1, zb), u = c(i, zt), v = c(i + 1, zt), m = mid(u, v);
    bar(a, b, .3, 'ring'); bar(u, v, .3, 'ring'); bar(a, m, .28, 'ring'); bar(b, m, .28, 'ring');
    if (OUT.includes(k)) { // радиальная ферма ядро-колонна
      const rc = G.core(zb) + .36, e = P(rc, ANG(i), zb), f = P(rc, ANG(i), zt), m = mid(f, u); bar(e, a, .35, 'out'); bar(f, u, .35, 'out'); bar(e, m, .35, 'out'); bar(a, m, .35, 'out'); // «домиком»: под вершиной проход
    }
  }
  for (const p of posts.filter(p => p.k === k + 1)) { // кронштейн под стойкой, стоящей на поясе
    const on = p.d % 30 === 0, i = Math.floor(p.d / 30), foot = p.segs[0].a.slice(); foot[2] = zt;
    const u = on ? c(i, zt) : mid(c(i, zt), c(i + 1, zt)), l = on ? c(i, zb) : mid(c(i, zb), c(i + 1, zb));
    // нижний узел стойки держим внутри контура и на отметке верхнего пояса фермы
    const rf = Math.min(Math.hypot(foot[0], foot[1]), rim2(p.d * D, zt) - CLR - .3); const F = P(rf, p.d, zt);
    bar(u, F, .22, 'brk'); bar(l, F, .22, 'brk');
  }
}
for (const p of posts.filter(p => p.k === 8)) { // вершина: стойки стекла связаны с колоннами
  const s = p.segs[0], cs = columns[p.d / 30 | 0]; if (p.d % 30 || !cs.segs[8]) continue;
  const at = (g, z) => { const t = (z - g.a[2]) / (g.b[2] - g.a[2]); return g.a.map((v, i) => v + t * (g.b[i] - v)); }, g = cs.segs[8], zm = Math.min(g.b[2], s.b[2]) - .3;
  let prev = null; for (let z = 396; ; z += 8) { const zz = Math.min(z, zm), a = at(g, zz), b = at(s, zz); bar(a, b, .15, 'top'); if (prev) bar(prev, b, .12, 'top'); prev = a; if (zz === zm) break; }
}
{ // косая крыша: балки север-юг между парами колонн и скаты с востока на запад
  const T = columns.map(c => c.segs[c.segs.length - 1].b);
  for (let i = 1; i <= 5; i++) bar(T[i], T[12 - i], .25, 'roof');
  for (let i = 0; i < 6; i++) { bar(T[i], T[i + 1], .25, 'roof'); bar(T[(12 - i) % 12], T[11 - i], .25, 'roof'); }
}

// ---------- 4. ПРОВЕРКА ГЕОМЕТРИИ ----------
const segD = (p1, q1, p2, q2) => { let m = 1e9; for (let i = 0; i <= 40; i++) { const p = p1.map((v, k) => v + (q1[k] - v) * i / 40); const d = q2.map((v, k) => v - p2[k]), L = d.reduce((s, v) => s + v * v, 0); const t = Math.max(0, Math.min(1, d.reduce((s, v, k) => s + v * (p[k] - p2[k]), 0) / L)); m = Math.min(m, Math.hypot(...p.map((v, k) => v - p2[k] - t * d[k]))); } return m; };
const rnd = v => +v.toFixed(2), rs = s => ({ a: s.a.map(rnd), b: s.b.map(rnd), r: rnd(s.r) });
const out = { columns: columns.map(c => ({ id: c.id, segs: c.segs.map(rs) })), posts: posts.map(p => ({ id: p.id, segs: p.segs.map(rs) })), braces: braces.map(rs), core };
const clear = s => { let glass = 1e9, slope = 1e9, inner = 1e9; for (let i = 0; i <= 200; i++) { const t = i / 200, c = s.a.map((v, k) => v + t * (s.b[k] - v));
  for (let j = 0; j < 24; j++) { const x = c[0] + s.r * Math.cos(j * PI / 12), y = c[1] + s.r * Math.sin(j * PI / 12); glass = Math.min(glass, rim2(Math.atan2(y, x), c[2]) - Math.hypot(x, y)); if (c[2] > 384) slope = Math.min(slope, rim(x) - c[2]); }
  for (const q of core) if (c[2] > q.z0 + .01 && c[2] < q.z1 - .01) inner = Math.min(inner, Math.hypot(c[0] - q.cx, c[1] - q.cy) - q.r - s.r); } return { glass, slope, inner }; };
const min = L => L.map(clear).reduce((m, c) => ({ glass: Math.min(m.glass, c.glass), slope: Math.min(m.slope, c.slope), inner: Math.min(m.inner, c.inner) }));
const chk = { columns: min(out.columns.flatMap(c => c.segs)), posts: min(out.posts.flatMap(c => c.segs)), braces: min(out.braces) };
let pc = 1e9; for (const p of out.posts) for (const c of out.columns) for (const s of c.segs) pc = Math.min(pc, segD(p.segs[0].a, p.segs[0].b, s.a, s.b) - p.segs[0].r - s.r);
const f2 = (v, n = 2) => v.toFixed(n);
console.log('ПРОВЕРКА ГЕОМЕТРИИ (зазор от поверхности стержня), м'); for (const k in chk) console.log(' ', k, 'до стекла', f2(chk[k].glass), 'до среза', f2(chk[k].slope), 'до ядра', f2(chk[k].inner));
console.log('  стойка до колонны', f2(pc), '| колонн', columns.length, 'стоек', posts.length, 'по отсекам', Z.map((_, k) => posts.filter(p => p.k === k).length).join(' '), 'раскосов', braces.length);
console.log('  вынос без стойки по отсекам, наибольший, м:', Z.map((_, k) => f2(Math.max(0, ...skipped.filter(s => s.k === k).map(s => s.over)), 1)).join(' '));
const inGar = posts.filter(p => p.k < 8 && Math.abs(wrap(p.d - phi(Z[p.k]))) < G.garden(p.k)[0]); console.log('  стойки в садах, угол от оси борозды:', inGar.map(p => p.id + ':' + wrap(p.d - phi(Z[p.k])).toFixed(0)).join(' '));
let tilt = 0; for (const p of posts) { const s = p.segs[0]; tilt = Math.max(tilt, Math.atan2(Math.hypot(s.b[0] - s.a[0], s.b[1] - s.a[1]), s.b[2] - s.a[2]) / D); } let over = 0; for (const p of posts.filter(p => p.k < 8)) { const s = p.segs[0]; for (let i = 0; i <= 20; i++) { const t = i / 20, z = s.a[2] + t * (s.b[2] - s.a[2]), x = s.a[0] + t * (s.b[0] - s.a[0]), y = s.a[1] + t * (s.b[1] - s.a[1]); over = Math.max(over, rim2(p.d * D, z) - Math.hypot(x, y)); } }
console.log('  наклон стоек до', f2(tilt, 1), '°, от оси стойки до стекла не больше', f2(over, 1), 'м; наклон колонн', f2(Math.atan((Rc(0) - Rc(384)) / 384) / D, 2), '°');

// ---------- 5. ВЕС ----------
const ringA = q => 2 * PI * (q.r - q.t / 2) * q.t, coreAt = z => core.filter(q => z >= q.z0 && z < q.z1);
const ACC = coreAt, S = 144; // шагов на круг
const fl = G.floors.map(f => { // нагрузка этажа: на 12 колонн и на ядро
  const z = f.z, k = f.seg, rk = G.core(z), Rm = (rk + Rc(z)) / 2, g = f.belt ? A.gBelt : A.gFloor, q = A.qLive[f.use] * A.liveRed, vw = G.voidAt(f);
  const col = Array(N).fill(0), live = Array(N).fill(0); let ar = 0, mx = 0, my = 0, cg = 0, cq = 0, gross = 0;
  for (let s = 0; s < S; s++) { const d = s * 360 / S, a = d * D, da = 2 * PI / S, ro = rim2(a, z); 
    if (z > 384 && rim(ro * .7 * Math.cos(a)) < z + 1) continue; // грубо: срез вершины
    const cut = vw && Math.abs(wrap(d - phi(z))) < vw, A2 = (x, y) => Math.max(0, (y * y - x * x) / 2 * da), out = cut ? 0 : A2(Rm, ro), inn = A2(rk, cut ? rk + 2.5 : Rm), i = Math.round(d / 30) % N;
    const gl = ro * da * f.h * A.gGlass; col[i] += out * g + gl; live[i] += out * q; cg += inn * g; cq += inn * q; ar += out + inn; gross += A2(0, ro);
    const w = (out * (g + q) + gl), rr = (Rm + ro) / 2; mx += w * rr * Math.cos(a); my += w * rr * Math.sin(a); }
  const wall = coreAt(z).reduce((s, q) => s + ringA(q), 0) * f.h * A.rc * (1 + A.coreCross) * .9; cg += wall + PI * rk * rk * A.gCoreIn; if (z >= 384) mx += (wall + PI * rk * rk * 6) * 5.5;
  const cw = PI * colR[bay(z)] ** 2 * f.h * A.rc; for (let i = 0; i < N; i++) col[i] += cw;
  return { f, z, h: f.h, col, live, cg, cq, ar, mx, my, gross, w: col.reduce((a, b) => a + b) + live.reduce((a, b) => a + b) + cg + cq }; });
const W = fl.reduce((s, q) => s + q.w, 0), Wcore = fl.reduce((s, q) => s + q.cg + q.cq, 0), GA = fl.reduce((s, q) => s + q.gross, 0);
const above = (z, key) => fl.filter(q => q.z >= z - .01).reduce((s, q) => s + (key === 'cg' || key === 'cq' ? q[key] : 0), 0);
const colN = (z, i, key) => fl.filter(q => q.z >= z - .01).reduce((s, q) => s + q[key][i], 0);

// ---------- 6. ВЕТЕР ----------
const HW = 404, dz = 2, cz = z => .215 * Math.log(Math.max(z, 5) / A.z0), qp = z => (1 + 7 / Math.log(Math.max(z, 5) / A.z0)) * cz(z) ** 2 * A.qb;
const wl = z => qp(z) * A.cf * 2 * R(z) * (z > 384 ? .7 : 1); // кН/м
const grid = []; for (let z = dz / 2; z < 432; z += dz) grid.push(z);
const V0 = grid.reduce((s, z) => s + wl(z) * dz, 0), M = z => grid.reduce((s, t) => s + (t > z ? wl(t) * dz * (t - z) : 0), 0), M0 = M(0);

// ---------- 7. ЯДРО + КОЛОННЫ, метод сил ----------
const Icore = z => coreAt(Math.min(z, 401)).reduce((s, q) => s + PI * (q.r - q.t / 2) ** 3 * q.t, 0) * A.coreCrack;
const Icol = z => N * PI * colR[bay(z)] ** 2 * Rc(z) ** 2 / 2;
const solve = (m, b) => { const n = b.length; m = m.map((r, i) => [...r, b[i]]); for (let i = 0; i < n; i++) { for (let j = 0; j < n; j++) if (j !== i) { const f = m[j][i] / m[i][i]; for (let k = i; k <= n; k++) m[j][k] -= f * m[i][k]; } } return m.map((r, i) => r[n] / r[i]); };
function lateral(OUTS, Mf) {
  const zi = OUTS.map(k => Z[k + 1] - beltH[k] / 2), g = grid.filter(z => z < 404), n = zi.length;
  const kout = OUTS.map(k => { const arm = Rc(Z[k + 1]) - G.core(Z[k + 1] - 1), h = beltH[k], hh = h - .7, L = Math.hypot(arm / 2, hh), As = .2; const ks = 200e6 * As * hh * hh / (2 * L ** 3); return ks * N / 2 * Rc(Z[k + 1]) ** 2; }); // раскосы 0,20 м² стали
  const Fm = zi.map((a, i) => zi.map((b, j) => g.reduce((s, z) => s + (z < a && z < b ? dz * (1 / (A.Ecore * Icore(z)) + 1 / (A.Ecol * Icol(z))) : 0), 0) + (i === j ? 1 / kout[i] : 0)));
  const X = n ? solve(Fm, zi.map(a => g.reduce((s, z) => s + (z < a ? dz * Mf(z) / (A.Ecore * Icore(z)) : 0), 0))) : [];
  const Mc = z => X.reduce((s, x, i) => s + (z < zi[i] ? x : 0), 0); let th = 0, u = 0; const U = []; for (const z of g) { const dth = dz * (Mf(z) - Mc(z)) / (A.Ecore * Icore(z)); u += (th + dth / 2) * dz; th += dth; U.push([z, u]); }
  return { X, zi, Mc, U, top: u };
}
const mass = fl.map(q => [q.z, q.w / 9.81]);
const uAt = (U, z) => U[Math.min(U.length - 1, Math.max(0, Math.round((z - dz / 2) / dz)))][1];
function period(OUTS) { let shape = z => (z / 404) ** 1.6, T = 0; for (let it = 0; it < 6; it++) { const F = mass.map(([z, m]) => [z, m * shape(z)]), Mf = z => F.reduce((s, [t, p]) => s + (t > z ? p * (t - z) : 0), 0); const L = lateral(OUTS, Mf); const U = mass.map(([z, m]) => [z, m, uAt(L.U, z)]); T = 2 * PI * Math.sqrt(U.reduce((s, [z, m, u]) => s + m * u * u, 0) / U.reduce((s, [z, m, u]) => s + m * shape(z) * u, 0)); shape = z => uAt(L.U, z) / L.top; } return { T, shape }; }
const Mw = z => M(z);
console.log('\nСРАВНЕНИЕ ФЕРМ (пояса сверху на отметках): прогиб 404 м, период');
for (const o of [[], [4], [2, 5], [2, 4, 6], [1, 2, 4, 6], [1, 3, 5, 7], [0, 1, 2, 3, 4, 5, 6, 7]]) { const L = lateral(o, Mw); console.log('  ', o.map(k => Z[k + 1]).join(',') || 'нет', '| прогиб', f2(L.top), 'м = H/' + (404 / L.top).toFixed(0), '| T', f2(period(o).T, 1), 'с'); }
const L = lateral(OUT, Mw), pr = period(OUT), T = pr.T;

console.log('\nВЕС', (W / 1e6).toFixed(2), 'ГН; площадь контура', GA.toFixed(0), 'м²;', f2(W / GA, 1), 'кН/м²; ядро', (Wcore / W * 100).toFixed(0), '%');
console.log('ВЕТЕР qp(10/200/400)', [10, 200, 400].map(z => f2(qp(z))).join('/'), 'кПа; сила', (V0 / 1e3).toFixed(0), 'МН =', f2(V0 / W * 100, 1), '% веса; момент у земли', f2(M0 / 1e6, 1), 'ГН·м; запас на опрокидывание по плите r=37:', f2(.9 * W * 37 / (1.5 * M0), 1));
console.log('  ферма, момент ГН·м:', L.X.map((x, i) => f2(L.zi[i], 0) + ' м: ' + f2(x / 1e6, 2)).join('; '), '| доля колонн внизу', (L.Mc(1) / M0 * 100).toFixed(0), '%; прогиб', f2(L.top), 'м = H/' + (404 / L.top).toFixed(0), '; T1', f2(T, 1), 'с, f', f2(1 / T, 3), 'Гц');
for (const k of OUT) { const i = OUT.indexOf(k), Lr = beltH[k] - .7, w = (Rc(Z[k + 1]) - G.core(Z[k + 1] - 1)) / 2, V = 2 * L.X[i] / (N * Rc(Z[k + 1])); console.log('  радиальная ферма', Z[k + 1], ': плечо', f2(2 * w, 1), 'м, сила на колонну', f2(V / 1e3, 0), 'МН, раскос', f2(V * Math.hypot(w, Lr) / Lr / .2 / 1e3, 0), 'МПа нормативно'); }
{ const save = core.splice(2, 2), L2 = lateral(OUT, Mw), p2 = period(OUT); core.splice(2, 0, ...save); console.log('  без кольца r=12 (не доверяем пересадке):', f2(L2.top), 'м, T', f2(p2.T, 1), 'с'); }

console.log('\nКОЛОННЫ отсек | Ø м | R кольца | N норм. средн./наиб. МН | ветер ±МН | N расч. | исп. | минимум МН (0,9G−1,5W)');
for (let k = 0; k < 8; k++) { const z = Z[k], ar = PI * colR[k] ** 2; const g = [...Array(N)].map((_, i) => colN(z, i, 'col')), q = [...Array(N)].map((_, i) => colN(z, i, 'live')), w = 2 * L.Mc(z + 1) / (N * Rc(z)); const s = g.map((v, i) => v + q[i]), mx = Math.max(...s), i = s.indexOf(mx), Nd = Math.max(1.35 * g[i] + 1.5 * q[i] + .9 * w, 1.35 * g[i] + 1.5 * w + 1.05 * q[i]);
  console.log('  ', z, '|', f2(2 * colR[k]), '|', f2(Rc(z), 1), '|', (s.reduce((a, b) => a + b) / N / 1e3).toFixed(0), '/', (mx / 1e3).toFixed(0), 'К' + (i + 1), '|', (w / 1e3).toFixed(0), '|', (Nd / 1e3).toFixed(0), '|', f2(Nd / ar / A.fcol(z)), '|', ((.9 * Math.min(...g) - 1.5 * w) / 1e3).toFixed(0)); }
console.log('ЯДРО отметка | площадь стен м² | N МН | M ГН·м | расчётное сжатие МПа | исп. | наименьшее МПа (0,9G−1,5W)');
for (const z of [0, 96, 144, 240, 288, 336]) { const q = coreAt(z), ar = q.reduce((s, c) => s + ringA(c), 0) * A.open * (1 + A.coreCross), I = q.reduce((s, c) => s + PI * (c.r - c.t / 2) ** 3 * c.t, 0) * A.open, ro = Math.max(...q.map(c => c.r)), g = above(z, 'cg'), l = above(z, 'cq'), m = M(z) - L.Mc(z + 1), sw = m * ro / I, hi = (1.35 * g + 1.05 * l) / ar + 1.5 * sw, lo = .9 * g / ar - 1.5 * sw; console.log('  ', z, '|', f2(ar, 0), '|', ((g + l) / 1e3).toFixed(0), '|', f2(m / 1e6, 1), '|', f2(hi / 1e3, 1), '|', f2(hi / A.fcore), '|', f2(lo / 1e3, 1), '| нормативно G−W', f2((g / ar - sw) / 1e3, 1)); }
console.log('СТРОЙНОСТЬ: здание 432/62 =', f2(432 / 62, 1), '; до 404 м по кольцу колонн', f2(404 / (2 * Rc(0)), 1), '; ядро 384/28 =', f2(384 / 28, 1), ', верх ядра 96/20 =', f2(96 / 20, 1));

// ---------- 8. ПОСТОЯННЫЙ КРЕН ОТ НЕСИММЕТРИИ ----------
const Mx = z => fl.reduce((s, q) => s + (q.z >= z ? q.mx : 0), 0), My = z => fl.reduce((s, q) => s + (q.z >= z ? q.my : 0), 0);
{ const lx = lateral(OUT, Mx).top, ly = lateral(OUT, My).top; console.log('НЕСИММЕТРИЯ: момент веса у земли', f2(Math.hypot(Mx(0), My(0)) / 1e6, 2), 'ГН·м (восток', f2(Mx(0) / 1e6, 2), 'север', f2(My(0) / 1e6, 2), ') =', (Math.hypot(Mx(0), My(0)) / M0 * 100).toFixed(0), '% ветрового; уход верха сразу', f2(Math.hypot(lx, ly) * 100, 0), 'см, с ползучестью ×2,5', f2(Math.hypot(lx, ly) * 250, 0), 'см, на азимут', ((90 - Math.atan2(ly, lx) / D + 360) % 360).toFixed(0)); }
// укорочение колонн и ядра от постоянной нагрузки, упруго
{ let c = 0, k = 0, best = 0; for (let z = 1; z < 384; z += 2) { const n = [...Array(N)].map((_, i) => colN(z, i, 'col')).reduce((a, b) => a + b) / N; c += n / (PI * colR[bay(z)] ** 2 * A.Ecol) * 2; k += above(z, 'cg') / (coreAt(z).reduce((s, q) => s + ringA(q), 0) * A.open * (1 + A.coreCross) * A.Ecore) * 2; } console.log('УКОРОЧЕНИЕ на 384 м, упругое: колонны', f2(c * 1e3, 0), 'мм, ядро', f2(k * 1e3, 0), 'мм'); }
// ---------- 9. ВИХРИ ПОПЕРЁК ВЕТРА, приём Еврокода 1, прил. E, грубо ----------
{ const b = 2 * R(300), St = .18, Vc = b / T / St, mM = mass.reduce((s, [z, m]) => s + m * pr.shape(z) ** 2, 0), me = mM / grid.filter(z => z < 404).reduce((s, z) => s + pr.shape(z) ** 2 * dz, 0), al = 7.84 * 404 / 404 ** 3;
  console.log('ВИХРИ: ширина', f2(b, 1), 'м, критический ветер на 300 м', f2(Vc, 0), 'м/с; расчётный средний там же', f2(cz(300) * 35, 0), 'м/с; модальная масса', (mM / 1e3).toFixed(0), 'тыс. т');
  for (const ze of [.015, .045]) { const Sc = 2 * 2 * PI * ze * me * 1e3 / (1.25 * b * b), y = b / St ** 2 / Sc * .13 * .6 * .3, a = (2 * PI / T) ** 2 * y, Mv = mass.reduce((s, [z, m]) => s + m * a * pr.shape(z) * z, 0); console.log('   затухание', ze * 100, '% : размах ±', f2(y), 'м, ускорение', f2(a / 9.81 * 1e3, 0), 'мg, момент', f2(Mv / 1e6, 1), 'ГН·м'); }
  let EI = 0; { const Lu = lateral(OUT, z => 100 * (404 - z) ** 2 / 2); EI = 100 * 404 ** 4 / 8 / Lu.top; } console.log('УСТОЙЧИВОСТЬ: критический вес / вес =', f2(7.84 * EI / 404 ** 2 / W, 1), '; бак 15 × 1,5 м: период волны', f2(2 * PI / Math.sqrt(9.81 * PI / 15 * Math.tanh(PI * 1.5 / 15)), 1), 'с; длина маятника', f2(9.81 * T * T / 4 / PI / PI, 1), 'м'); }
// ---------- 10. ФУНДАМЕНТ И СТОЙКИ ----------
{ console.log('ПОД ЯДРОМ: давление при растекании 45° через плиту 5 м', (Wcore / (PI * 19 ** 2)).toFixed(0), 'кПа, под общим пятном Ø54 (коробка подвала)', (W / (PI * 27 ** 2)).toFixed(0), 'кПа'); const d = 74, ar = PI * d * d / 4, raft = ar * 5 * 25, tot = W + raft; const pile = 16e3, n0 = tot * 1.0 / pile, n = 260, rp = 35, Mt = M0 + V0 * 20, dP = Mt * rp / (n * rp * rp / 2); console.log('ФУНДАМЕНТ: плита Ø', d, 'м ×5 м, вес с плитой', f2(tot / 1e6, 2), 'ГН, среднее давление', (tot / ar).toFixed(0), 'кПа; свай', n, 'шаг', f2(Math.sqrt(ar / n), 1), 'м, на сваю', f2(tot / n / 1e3, 1), '±', f2(dP / 1e3, 1), 'МН; плечо ветер/вес', f2(Mt / tot, 1), 'м'); }
let pmax = 0; { const txt = []; for (let k = 0; k < 8; k++) { let m = 0; for (const p of posts.filter(p => p.k === k)) { let n = 0; for (const f of G.floors.filter(f => f.seg === k && !f.belt && f.j > 0)) { const vw = G.voidAt(f); if (vw && Math.abs(wrap(p.d - phi(f.z))) < vw) continue; const s = p.segs[0], t = (f.z - s.a[2]) / (s.b[2] - s.a[2]), rp = Math.hypot(s.a[0] + t * (s.b[0] - s.a[0]), s.a[1] + t * (s.b[1] - s.a[1])), ro = rim2(p.d * D, f.z), rm = (rp + Rc(f.z)) / 2, ar = (ro * ro - rm * rm) / 2 * 15 * D; n += ar * (1.35 * A.gFloor + 1.5 * A.qLive[f.use]) + ro * 15 * D * f.h * 1.35; } m = Math.max(m, n); } txt.push(Z[k] + ': ' + f2(m / 1e3, 1)); } console.log('СТОЙКИ, расчётная сила внизу отсека, МН:', txt.join(' | ')); }
{ const d = .7, t = .025, I = PI / 64 * (d ** 4 - (d - 2 * t) ** 4); console.log('  стойка в Утреннем зале Ø0,7×25 мм, 27 м без связей: критическая сила', f2(PI ** 2 * 200e3 * I / 27 ** 2, 1), 'МН'); }
const js = JSON.stringify(out); if (!process.env.DRY) fs.writeFileSync(path.join(__dirname, '../page/structure.json'), js); console.log('\nstructure.json', (js.length / 1024).toFixed(0), 'КБ');
console.log('колонны, верх:', columns.map(c => c.id + ' ' + f2(c.segs[c.segs.length - 1].b[2], 1)).join(', '));
