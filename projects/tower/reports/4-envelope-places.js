// Расчёт к отчёту 4-envelope-places.md: node 4-envelope-places.js [glare]. С «glare» считает и блики, это 2 минуты. Форма только из ../page/geometry.js
const G = require('../page/geometry.js'), { D, r, phi, wrap, R } = G, NP = 156, rad = d => d * D;
const P = (a, z) => { const q = r(a, z); return [q * Math.cos(a), q * Math.sin(a), z]; };
const sub = (a, b) => a.map((v, i) => v - b[i]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = a => Math.hypot(...a);
const cr = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], un = a => a.map(v => v / len(a));
const quad = (p, q, s, t) => (len(cr(sub(q, p), sub(t, p))) + len(cr(sub(q, s), sub(t, s)))) / 2;
const say = (k, v) => console.log(k.padEnd(58), typeof v === 'number' ? +v.toFixed(3) : v), pct = (a, p) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(a.length * p))];

// 1. площадь
let A = 0, g28 = 0, g40 = 0, belt = 0, Aup = 0; const N = 1440, side = { С: 0, В: 0, Ю: 0, З: 0 };
for (let z = 0; z < 432; z += .5) for (let i = 0; i < N; i++) {
  const a = i / N * 2 * Math.PI, b = (i + 1) / N * 2 * Math.PI, m = (a + b) / 2, zm = z + .25, p = P(m, zm);
  if (z >= 384 && zm > G.rim(p[0])) continue;
  const s = quad(P(a, z), P(b, z), P(b, z + .5), P(a, z + .5)), e = Math.abs(wrap(m / D - phi(zm)));
  A += s; if (z >= 384) Aup += s; if (e < 40) g40 += s; if (e < 28) g28 += s;
  if (G.floors.some(f => f.belt && zm > f.z && zm < f.z + f.h)) belt += s;
  const az = ((90 - m / D) % 360 + 360) % 360; side[az < 45 || az >= 315 ? 'С' : az < 135 ? 'В' : az < 225 ? 'Ю' : 'З'] += s;
}
let cutH = 0, ledge = 0, ch = 0; const st = .05;
for (let x = -22; x < 22; x += st) for (let y = -22; y < 22; y += st) {
  const a = Math.atan2(y, x), q = Math.hypot(x, y), zr = G.rim(x);
  if (zr >= 384 && zr <= 432 && q < r(a, zr)) cutH += st * st; if (zr < 384 && q < r(a, 384)) ledge += st * st;
}
const Acut = cutH * Math.hypot(1, 48 / 32.5);
say('стена, м2', A); say('  выше 384', Aup); say('борозда |e|<28, м2', g28); say('борозда |e|<40, м2', g40); say('пояса, м2', belt); say('стороны', JSON.stringify(side));
say('срез, м2', Acut); say('плоская полка на 384, м2', ledge); say('уклон среза', Math.atan(48 / 32.5) / D);

// 2. панели. mode fix: швы вертикальны (как в сцене); turn: швы идут за бороздой
function run(name, mode, np, z0, z1, split = () => 1) {
  const W = [], T = [], K = {}, wid = [], lean = [], area = []; let n = 0;
  for (const f of G.floors) { if (f.z < z0 || f.z >= z1) continue; const m = split(f);
    for (let k = 0; k < m; k++) { const za = f.z + f.h * k / m, zb = f.z + f.h * (k + 1) / m;
      for (let j = 0; j < np; j++) {
        const an = (i, z) => i / np * 2 * Math.PI + (mode === 'turn' ? rad(phi(z)) : 0);
        const p = P(an(j, za), za), q = P(an(j + 1, za), za), s = P(an(j + 1, zb), zb), t = P(an(j, zb), zb);
        if (za >= 384 && (p[2] > G.rim(p[0]) || q[2] > G.rim(q[0]))) continue;
        const nn = un(cr(sub(q, p), sub(t, p))), w = Math.abs(dot(sub(s, p), nn)) * 1000;
        const L = [len(sub(q, p)), len(sub(t, s)), len(sub(t, p)), len(sub(s, q)), len(sub(s, p)), len(sub(t, q))].map(v => v * 1000);
        n++; W.push(w); T.push([L, w]); wid.push(L[0], L[1]); area.push(quad(p, q, s, t)); lean.push(Math.asin(nn[2]) / D);
        for (const tol of [1, 2, 5, 10, 20]) { const key = [...L, w].map(v => Math.round(v / tol)).join(); (K[tol] = K[tol] || new Set()).add(key); }
      } } }
  console.log(`\n[${name}] панелей ${n}; ширина ${Math.min(...wid).toFixed(0)}–${Math.max(...wid).toFixed(0)}, средняя ${(wid.reduce((a, b) => a + b) / wid.length).toFixed(0)} мм; м2 до ${Math.max(...area).toFixed(2)}`);
  console.log(`  перекос мм: медиана ${pct(W, .5).toFixed(1)}, 95% ${pct(W, .95).toFixed(1)}, макс ${Math.max(...W).toFixed(1)}; доля >5: ${(W.filter(w => w > 5).length / n * 100).toFixed(1)}%, >10: ${(W.filter(w => w > 10).length / n * 100).toFixed(1)}%, >15: ${(W.filter(w => w > 15).length / n * 100).toFixed(1)}%`);
  console.log(`  наклон к вертикали от ${Math.min(...lean).toFixed(1)} до ${Math.max(...lean).toFixed(1)}; типов при округлении:`, Object.entries(K).map(([t, s]) => `${t} мм → ${s.size}`).join('; '));
  return T;
}
run('швы вертикальны, 156', 'fix', 156, 0, 404);
run('швы за бороздой, 156', 'turn', 156, 0, 404);
run('вертикальны, 156, до 384', 'fix', 156, 0, 384);
run('пары 78, 240–384', 'fix', 78, 240, 384);
const sp = f => f.h > 5.5 ? Math.round(f.h / 3) : f.h > 4.9 ? 1 : 1;
run('с делением высоких этажей', 'fix', 156, 0, 404, sp);
// семейства: стекло-прямоугольник вписан в проём, зазор рамы берёт остаток
for (const [stepW, name] of [[25, '25'], [50, '50'], [100, '100']]) {
  const S = new Set(), fr = []; for (const f of G.floors) for (let j = 0; j < 156; j++) { const m = sp(f);
    for (let k = 0; k < m; k++) { const za = f.z + f.h * k / m, zb = za + f.h / m, an = i => i / 156 * 2 * Math.PI; if (za >= 384 && za > G.rim(P(an(j), za)[0])) continue;
      const p = P(an(j), za), q = P(an(j + 1), za), s = P(an(j + 1), zb), t = P(an(j), zb), u = un(sub(q, p));
      // прямоугольник: пересечение проёма по горизонтали (сдвиг верхней кромки)
      const o0 = 0, o1 = len(sub(q, p)), t0 = dot(sub(t, p), u), t1 = dot(sub(s, p), u), w = Math.min(o1, t1) - Math.max(o0, t0), gw = Math.floor((w * 1000 - 80) / stepW) * stepW;
      S.add(gw + 'x' + (f.h / m).toFixed(1)); fr.push(Math.max(o1, t1) * 1000 - Math.min(o0, t0) * 1000 - gw); } }
  say(`стёкол-прямоугольников, шаг ${name} мм`, S.size); say('  рама и поле рамы на ширину, мм медиана/95%/макс', [pct(fr, .5), pct(fr, .95), Math.max(...fr)].map(Math.round).join('/'));
}
// зоны: гладкая, главная борозда, малые
function zones(small) {
  const Z = { гладкая: [], главная: [], малые: [] }, rr = small ? r : (a, z) => R(z) * (1 - G.dent(a, z, false)), PP = (a, z) => { const q = rr(a, z); return [q * Math.cos(a), q * Math.sin(a), z]; };
  for (const f of G.floors) { const m = sp(f); for (let k = 0; k < m; k++) { const za = f.z + f.h * k / m, zb = za + f.h / m; for (let j = 0; j < 156; j++) {
    const a = j / 156 * 2 * Math.PI, b = (j + 1) / 156 * 2 * Math.PI, p = PP(a, za), q = PP(b, za), s = PP(b, zb), t = PP(a, zb); if (za >= 384 && (za > G.rim(p[0]) || za > G.rim(q[0]))) continue;
    const e = [a, b].flatMap(x => [za, zb].map(z => wrap(x / D - phi(z)))), hit = (o, w) => e.some(v => Math.abs(wrap(v - o)) < w), zone = hit(0, 40) ? 'главная' : small && za < 408 && (hit(120, 32) || hit(-120, 32)) ? 'малые' : 'гладкая';
    const n = un(cr(sub(q, p), sub(t, p))), w = Math.abs(dot(sub(s, p), n)) * 1000, L = [len(sub(q, p)), len(sub(t, s)), len(sub(t, p)), len(sub(s, q))].map(v => v * 1000), u = un(sub(q, p)), gw = (Math.min(len(sub(q, p)), dot(sub(s, p), u)) - Math.max(0, dot(sub(t, p), u))) * 1000;
    Z[zone].push({ w, L, gw, h: f.h / m, z: za, f: f.i }); } } }
  console.log(small ? '\nТри борозды' : '\nТолько главная борозда'); for (const [k, v] of Object.entries(Z)) { if (!v.length) continue; const W = v.map(x => x.w), c = (a, b) => W.filter(w => w > a && w <= b).length;
    console.log(`  ${k}: ${v.length} шт; перекос медиана ${pct(W, .5).toFixed(1)}, 95% ${pct(W, .95).toFixed(1)}, макс ${Math.max(...W).toFixed(0)}; ≤2: ${c(-1, 2)}, 2–10: ${c(2, 10)}, 10–25: ${c(10, 25)}, >25: ${c(25, 1e9)}; типов точных(1 мм): ${new Set(v.map(x => [...x.L, x.w].map(Math.round).join())).size}, стёкол шаг 50: ${new Set(v.map(x => Math.floor((x.gw - 80) / 50) + 'x' + x.h.toFixed(1))).size}`); }
  const hi = Z.гладкая.filter(x => x.z >= 240 && x.z < 384).length; console.log('  гладких выше 240 (до 384):', hi, '→ парами', hi / 2);
}
zones(true); zones(false); console.log('высоты панелей', [...new Set(G.floors.map(f => (f.h / sp(f)).toFixed(2)))].join(', '), '\n');
// ширины в секциях
for (const z of [0, 48, 144, 240, 336, 383]) say(`R и шаг на ${z}`, `${R(z).toFixed(1)} м, ${(R(z) * 2 * Math.PI / 156).toFixed(3)} м`);

// 3. блики борозды: лучи от плоских панелей на землю, в «солнцах» (плотность потока к прямому лучу, отражение 1)
const sun = (dec, h) => { const L = rad(51.1), H = rad(15 * (h - 12)), d = rad(dec), s = Math.sin(L) * Math.sin(d) + Math.cos(L) * Math.cos(d) * Math.cos(H); const al = Math.asin(s); const E = -Math.cos(d) * Math.sin(H), Nn = Math.sin(d) * Math.cos(L) - Math.cos(d) * Math.sin(L) * Math.cos(H); return { v: [E, Nn, s], al: al / D, az: ((Math.atan2(E, Nn) / D) + 360) % 360 }; };
const free = (p, v, m = 45) => { for (let t = .4; t < m; t += .4) { const x = p[0] + v[0] * t, y = p[1] + v[1] * t, z = p[2] + v[2] * t; if (z < 0 || z > 432) return true; if (Math.hypot(x, y) < r(Math.atan2(y, x), z) - .05) return false; } return true; };
let best = []; if (process.argv[2] === 'glare') for (const [mon, dec] of [['дек', -23.4], ['фев', -12], ['мар', 0], ['апр', 11.6], ['июн', 23.4]]) for (let h = 8; h <= 18; h += .5) {
  const s = sun(dec, h); if (s.al < 6) continue; const bin = {};
  for (let z = .75; z < 200; z += 1) { const f = G.floors.find(f => z >= f.z && z < f.z + f.h); if (!f) continue;
    for (let j = 0; j < 156; j++) { const a0 = j / 156 * 2 * Math.PI, a1 = (j + 1) / 156 * 2 * Math.PI, p = P(a0, f.z), q = P(a1, f.z), t = P(a0, f.z + f.h), n = un(cr(sub(q, p), sub(t, p))), c = dot(n, s.v); if (c <= .02) continue;
      const v = n.map((x, i) => 2 * c * x - s.v[i]); if (v[2] > -.02) continue; const M = 3;
      for (let k = 0; k < M; k++) { const b = a0 + (a1 - a0) * (k + .5) / M, w = P(b, z), o = w.map((x, i) => x + n[i] * .25); const T = o[2] / -v[2], x = o[0] + v[0] * T, y = o[1] + v[1] * T; if (Math.hypot(x, y) > 250) continue; if (!free(o, s.v) || !free(o, v)) continue;
        const key = Math.floor(x / 3) + ',' + Math.floor(y / 3); bin[key] = (bin[key] || 0) + len(sub(q, p)) / M * 1 * c / 9 / -v[2]; } } }
  const [k, v] = Object.entries(bin).sort((a, b) => b[1] - a[1])[0] || ['', 0]; best.push([v, mon, h, s.al.toFixed(0), k.split(',').map(t => t * 3 + 1.5).join(' / ')]); }
if (best.length) console.log('\nблик, «солнц» при отражении 1:', best.sort((a, b) => b[0] - a[0]).slice(0, 6).map(b => `${b[0].toFixed(1)} (${b[1]} ${b[2]} ч, высота ${b[3]}°, точка ${b[4]})`).join('; '));

// 4. температура по слоям стены, °C (Rsi .13, Rse .04)
const temps = (name, Ti, Te, L) => { const Rt = .17 + L.reduce((s, l) => s + l[1], 0), q = (Ti - Te) / Rt; let t = Ti - q * .13; const o = [`внутр. пов. ${t.toFixed(1)}`]; for (const [n, x] of L) { t -= q * x; o.push(`${n} ${t.toFixed(1)}`); } console.log(`${name}: U ${(1 / Rt).toFixed(2)}, поток ${q.toFixed(0)} Вт/м2 | ` + o.join(' → ')); };
for (const Te of [-31.2, -51.6]) { temps(`стекло ${Te}`, 21, Te, [['внутр. стекло', .01], ['полость', .18], ['стеклопакет', 1.5]]); temps(`глухая ${Te}`, 21, Te, [['облицовка+сталь', .05], ['вата 220', 220 / 1000 / .038], ['полость+лист', .1]]); }
const Us = .8, Uo = .25, share = { С: .46, В: .46, Ю: .46, З: .35 }; let gl = 0; for (const k in side) gl += side[k] * share[k]; const Ag = g28 * .69 + (A - g28) * gl / A; say('стекла видимого, доля', Ag / A);
const Q = (Ag * Us + (A - Ag) * Uo + Acut * .8); say('средний U', Q / (A + Acut)); say('потери стены при −31,2, МВт', Q * 52.2 / 1e6); say('при −51,6, МВт', Q * 72.6 / 1e6);
say('темп. ход алюминия 3,6 м, −51…+75, мм', 23e-6 * 3600 * 126.6); say('стекло наружное 3,6 м, мм', 9e-6 * 3600 * 110);

// 5. места
const place = (k0, k1, w, cr0) => { let Af = 0, V = 0, gA = 0; for (let z = k0; z < k1; z += .5) for (let e = -w; e < w; e += .5) { const a = rad(phi(k0) + e + .25), q = r(a, z), da = rad(.5); const s = da / 2 * (q * q - cr0 * cr0); if (z === k0) Af += s; V += s * .5; gA += quad(P(a - da / 2, z), P(a + da / 2, z), P(a + da / 2, z + .5), P(a - da / 2, z + .5)); } return { Af, V, gA }; };
const hall = place(0, 27, 75, 14), noon = place(144, 158.4, 40, 12); console.log('\nУтренний зал', hall, '\nПолуденный сад', noon);
const df = (T, Aw, th, As, Rr) => T * Aw * th * .9 / (As * (1 - Rr * Rr));
say('КЕО сада, %', df(.55, noon.gA * .85, 75, 2 * noon.Af + noon.gA + 80 * D * 12 * 14.4 + 2 * 14.4 * 13, .4)); say('КЕО зала, %', df(.55, hall.gA * .7, 45, 2 * hall.Af + hall.gA + 150 * D * 14 * 27 + 2 * 27 * 16, .5));
for (const e of [-40, -35, -30, -25, -20, -15, -10, 0, 10, 15, 20, 25, 30, 35, 40]) { const a = rad(-90 + e); let mn = 99; for (let z = 144; z <= 158.4; z += 1.2) mn = Math.min(mn, r(a, z)); process.stdout.write(`e${e}: ${r(a, 144).toFixed(1)}/${mn.toFixed(1)}  `); } console.log();
for (const e of [-75, -60, -45, -40, -30, -20, -15, -10, 0, 10, 15, 20, 30, 40, 45, 60, 75]) { const a = rad(-45 + e); let mn = 99; for (let z = 0; z <= 27; z += 1.5) mn = Math.min(mn, r(a, z)); process.stdout.write(`e${e}: ${r(a, 0).toFixed(1)}/${mn.toFixed(1)}  `); } console.log();
// тени колонн (0,68R, углы от 0°) на ядро: зал — колонны −60° и −30°, сад — колонна −90°
const shade = (dec, h, col, rc, ro) => { const s = sun(dec, h), u = Math.hypot(s.v[0], s.v[1]), d = [-s.v[0] / u, -s.v[1] / u], c = [rc * Math.cos(rad(col)), rc * Math.sin(rad(col))], b = c[0] * d[0] + c[1] * d[1], q = b * b - rc * rc + ro * ro; if (q < 0) return 'мимо'; const t = -b - Math.sqrt(q); return (Math.atan2(c[1] + d[1] * t, c[0] + d[0] * t) / D).toFixed(0) + '°'; };
for (const h of [7, 8, 9, 9.45, 10, 11]) console.log(`зал, 21 марта ${h} ч: тени колонн на ядре ${shade(0, h, -60, .68 * R(0), 14)} и ${shade(0, h, -30, .68 * R(0), 14)}`);
for (const [m, dec] of [['дек', -23.4], ['мар', 0], ['июн', 23.4]]) console.log(`сад, ${m}: тень колонны −90° на ядре`, [10, 11, 12, 13, 14].map(h => `${h} ч ${shade(dec, h, -90, .68 * R(144), 12)}`).join(', '));
// амфитеатр: 10 ступеней вдоль y, |y| ≤ 8, проходы 8,0–9,2; вырез плит 388 и 392 при |y| ≤ 9,2, x < −2,6
let lip = 0; for (let y = -10; y < 10; y += .1) { let x = 0; while (Math.hypot(x, y) < r(Math.atan2(y, x), 384)) x -= .02; lip = Math.min(lip, x); } say('\nкрайний запад тела на 384, x', lip); say('срез дошёл бы там до z', G.rim(lip));
for (let i = 1; i <= 10; i++) { const x = -11.6 + .9 * (i - 1), z = 384 + .4 * i; let y = 0; while (Math.hypot(x, y) < Math.min(r(Math.atan2(y, x), z), r(Math.atan2(-y, x), z))) y += .05; console.log(`ступень ${i}: x ${x.toFixed(1)}…${(x + .9).toFixed(1)}, верх ${z.toFixed(1)}, до стекла ${(G.rim(x) - z).toFixed(1)}, контур |y| ${y.toFixed(1)}`); }
let V = 0; const cutA = { 388: 0, 392: 0 }; for (let x = -18; x < -1; x += .1) for (let y = -9.2; y < 9.2; y += .1) { const q = Math.hypot(x, y), a = Math.atan2(y, x), fl = 384 + .4 * Math.max(0, Math.min(10, Math.floor((x + 11.6) / .9) + 1)), tp = Math.min(396, G.rim(x)); if (q < r(a, 384) && tp > fl) V += (tp - fl) * .01; for (const z of [388, 392]) if (x < -2.6 && G.rim(x) > z && q < r(a, z)) cutA[z] += .01; }
say('амфитеатр: объём м3', V); say('вырезы плит, м2', JSON.stringify(cutA));
say('колонны кольца 0,68R на 384 (угол, x, y)', [120, 150, 180, 210, 240].map(d => `${d}°: ${(.68 * R(384) * Math.cos(rad(d))).toFixed(1)}, ${(.68 * R(384) * Math.sin(rad(d))).toFixed(1)}`).join('; '));
// эхо по Сэбину: объём / сумма площадь × поглощение
const sab = (n, V, L) => { const a = L.reduce((s, [q, k]) => s + q * k, 0); say(`эхо ${n}, с`, `${(.161 * V / a).toFixed(2)} (поглощение ${a.toFixed(0)} м2)`); };
sab('зала, голого', hall.V, [[844, .03], [744, .05], [2129, .05], [990, .03], [300, .05], [100, .4]]); sab('зала', hall.V, [[844, .03], [744, .8], [2129, .05], [990, .4], [300, .8], [100, .4]]);
sab('сада', noon.V, [[292, .08], [292, .7], [525, .05], [241, .4], [135, .8], [370, .1], [40, .4]]); sab('амфитеатра', V, [[160, .5], [90, .8], [150, .6], [260, .05], [120, .3], [100, .4]]);
// просветы: дерево до стекла, колонн и края сада
const cols = [...Array(12)].map((_, i) => i * 30), tree = (n, z0, h, q, a, cw, lim) => { let g = 99; for (let z = z0; z <= z0 + h; z += .5) for (let t = -8; t <= 8; t += 1) { const b = rad(a + t), w = r(b, z), c = [w * Math.cos(b), w * Math.sin(b)]; g = Math.min(g, Math.hypot(c[0] - q * Math.cos(rad(a)), c[1] - q * Math.sin(rad(a)))); }
  const rc = .68 * R(z0), k = Math.min(...cols.map(c => Math.hypot(rc * Math.cos(rad(c)) - q * Math.cos(rad(a)), rc * Math.sin(rad(c)) - q * Math.sin(rad(a))))), ed = q * Math.sin(rad(lim - Math.abs(wrap(a - phi(z0))))); console.log(`  ${n}: r ${q}, угол ${a}°, h ${h}, крона ${cw}; от ствола до стекла ${g.toFixed(1)}, до оси колонны ${k.toFixed(1)}, до края ${ed.toFixed(1)}`); };
for (const s of [-1, 1]) { tree('зал большое', 0, 9, 25, -45 + 34 * s, 4, 75); tree('зал малое', 0, 7, 26.5, -45 + 58 * s, 4, 75); tree('сад олива', 144, 7.5, 22, -90 + 32 * s, 4, 40); tree('сад лавр', 144, 5.5, 17, -90 + 15 * s, 3, 40); }
for (const [m, dec] of [['дек', -23.4], ['мар', 0], ['июн', 23.4]]) { let h = 12; while (sun(dec, h).al > 0) h += .02; say('закат ' + m, h.toFixed(2) + ' ч, азимут ' + sun(dec, h).az.toFixed(0)); }
let mx = 0, at; const nc = un([-48 / 32.5, 0, 1]); for (let h = 12; h < 20; h += .25) { const s = sun(23.4, h); if (s.al < 2) continue; const I = 1000 * Math.exp(-.14 / Math.sin(rad(s.al))) * Math.max(0, dot(nc, s.v)); if (I > mx) { mx = I; at = h; } } say('июнь: прямое солнце на срезе, Вт/м2 / час', mx.toFixed(0) + ' / ' + at); say('тепло через срез при g 0,25, кВт', mx * 1.1 * .25 * Acut / 1000);
