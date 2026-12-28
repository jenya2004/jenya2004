// Единственный источник формы башни. Метры, z вверх, угол a в радианах от востока против часовой стрелки.
// Отсюда берут размеры сцена, чертежи, таблицы и файлы DXF, IFC, OBJ (через export.js).
const G = (() => {
  const D = Math.PI / 180, H = 432, WALL = 384, LAST = 404, TURN = 135, START = -45;
  const wrap = d => { d = (d + 180) % 360; return (d < 0 ? d + 360 : d) - 180; };
  const R = z => 31 - 13 * Math.pow(z / H, 1.1);                       // сужение кверху
  const phi = z => START - TURN * z / H;                               // градусы: куда смотрит главная борозда
  const dent = (a, z) => { const e = Math.abs(wrap(a / D - phi(z))); return e < 40 ? .26 * Math.cos(Math.PI / 2 * e / 40) ** 2 : 0; };   // одна борозда: глубина 0,26R, полуширина 40°
  const r = (a, z) => R(z) * (1 - dent(a, z));
  const groove = (a, z) => Math.max(0, 1 - Math.abs(wrap(a / D - phi(z))) / 40);   // 1 на оси солнечной борозды, 0 за её краем
  const rim = x => H + 48 / 32.5 * (x - 18);                           // косой срез вершины
  const zcap = (a, z) => { let q = z; for (let i = 0; i < 12; i++) { const t = Math.min(z, rim(r(a, q) * Math.cos(a))); q = Math.max(WALL, (q + t) / 2); } return z <= WALL ? z : Math.min(z, Math.max(WALL, rim(r(a, q) * Math.cos(a)))); };
  const rimX = z => 18 + (z - H) * 32.5 / 48;                            // где срез проходит на высоте z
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
  // наружная бронзовая решётка борозды (reports/9-groove-shade.py): вынос рёбер и полок, м; высоты полок на этаже
  const lat_ = (a, z) => { const t = Math.min(1, Math.max(0, (groove(a, z) - .28) / .16)); return z < 6 || z > WALL ? 0 : .4 * t * t * (3 - 2 * t); };
  const wide = f => f.use === 'pub' || f.seg < 8 && f.j <= garden(f.seg)[1];                       // сады: одна полка под швом, вид открыт; над главным входом до 48 м полок нет: лёд
  const shelves = f => { if (f.z >= WALL) return []; if (f.seg === 0) return []; if (wide(f)) { return [f.z + f.h - .15]; } const n = Math.round(f.h / (f.z < 288 ? .6 : f.z < 331 ? .5 : .4)); return [...Array(n).keys()].map(k => f.z + f.h * (k + .5) / n); };   // полки мимо уровня глаз
  return { D, H, WALL, LAST, lat: 41.3, R, phi, dent, r, groove, rim, rimX, zcap, wrap, uses, floors, core, garden, voidAt, inGarden, lattice: lat_, shelves, wide, panels: 156 };
})();
if (typeof module !== 'undefined') module.exports = G;
