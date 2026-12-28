// Единственный источник формы башни. Метры, z вверх, угол a в радианах от востока против часовой стрелки.
// Отсюда берут размеры сцена, чертежи, таблицы и файлы DXF, IFC, OBJ (через export.js).
const G = (() => {
  const D = Math.PI / 180, H = 432, WALL = 384, LAST = 404, TURN = 135, START = -45;
  const wrap = d => { d = (d + 180) % 360; return (d < 0 ? d + 360 : d) - 180; };
  const R = z => 31 - 13 * Math.pow(z / H, 1.1);                       // сужение кверху
  const phi = z => START - TURN * z / H;                               // градусы: куда смотрит главная борозда
  const cuts = [[0, .26, 40], [120, .14, 32], [-120, .14, 32]];        // сдвиг, глубина в долях R, полуширина
  const dent = (a, z, all = true) => { let s = 0; for (const [o, d, w] of all ? cuts : [cuts[0]]) { const e = Math.abs(wrap(a / D - phi(z) - o)); if (e < w) s += d * Math.cos(Math.PI / 2 * e / w) ** 2; } return s; };
  const r = (a, z) => R(z) * (1 - dent(a, z));
  const groove = (a, z) => dent(a, z, false) / .26;                    // 0…1, только солнечная борозда
  const rim = x => H + 48 / 32.5 * (x - 18);                           // косой срез вершины
  const zcap = (a, z) => { let q = z; for (let i = 0; i < 12; i++) { const t = Math.min(z, rim(r(a, q) * Math.cos(a))); q = Math.max(WALL, (q + t) / 2); } return z <= WALL ? z : Math.min(z, Math.max(WALL, rim(r(a, q) * Math.cos(a)))); };
  const uses = { pub: { id: 0, name: 'Город и встречи', color: '#e0622f' }, off: { id: 1, name: 'Офисы', color: '#3d7ea6' }, hot: { id: 2, name: 'Гостиница', color: '#e2ab3d' }, res: { id: 3, name: 'Жильё', color: '#b8483c' }, gar: { id: 4, name: 'Сады', color: '#5d8f47' }, top: { id: 5, name: 'Вершина', color: '#8a5aa0' }, tec: { id: 6, name: 'Пояса', color: '#7b8088' } };
  const seg = [[['pub', 9], ['pub', 6], ['pub', 6], ['pub', 6], ['pub', 5], ['pub', 5], ['pub', 5], ['tec', 6]]];
  const rep = (u, h, n, b) => [...Array(n).fill([u, h]), ['tec', b]];
  seg.push(rep('off', 4.2, 10, 6), rep('off', 4.2, 10, 6), rep('hot', 3.6, 12, 4.8)); for (let i = 0; i < 4; i++) seg.push(rep('res', 3.6, 12, 4.8)); seg.push(Array(5).fill(['top', 4]));
  const floors = []; let z = 0; seg.forEach((s, k) => s.forEach(([use, h], j) => { floors.push({ i: floors.length, n: floors.length + 1, z: +z.toFixed(3), h, use, seg: k, j, belt: use === 'tec' }); z += h; }));
  const core = z => z < 144 ? 14 : z < 288 ? 12 : z < 384 ? 10 : 6.5;
  // сад у подошвы каждого 48-метрового отсека: полуширина в градусах и число вырезанных плит над полом
  const garden = k => k === 0 ? [75, 3] : k === 3 || k === 6 ? [40, 3] : [30, 1];
  const voidAt = f => { const [w, n] = garden(f.seg); return f.seg < 8 && f.j >= 1 && f.j <= n ? w : 0; };
  const inGarden = (a, f) => { const [w, n] = garden(f.seg); return f.seg < 8 && f.j <= n && Math.abs(wrap(a / D - phi(f.z))) < w; };
  return { D, H, WALL, LAST, top: WALL, lat: 51.1, R, phi, dent, r, groove, rim, zcap, wrap, uses, floors, core, garden, voidAt, inGarden, panels: 156 };
})();
if (typeof module !== 'undefined') module.exports = G;
