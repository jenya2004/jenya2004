// Страница башни: тексты из content.js, модель из scene.js, листы из sheets.js, данные из json рядом.
{
const $ = id => document.getElementById(id), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const get = f => fetch(f).then(r => { if (!r.ok) throw new Error(f); return r.json(); });
$('facts').innerHTML = CONTENT.facts.map(([v, t]) => `<div><dt>${esc(t)}</dt><dd>${esc(v)}</dd></div>`).join('');
$('rest').innerHTML = CONTENT.html;
$('gal').innerHTML = CONTENT.shots.map(([n, t, w, h]) => `<figure style="--r:${w / h}"><a href="img/${n}.jpg" target="_blank"><img src="img/${n}.jpg" alt="Рендер: ${esc(t)}" width="${w}" height="${h}" loading="lazy"></a><figcaption>${esc(t)}</figcaption></figure>`).join('');

// ---------- планы: рисуются из тех же данных, по которым проверяли двери и коридоры ----------
const KIND = { corridor: '#fdf6e6', hall: '#f6ead0', lift: '#b9cdd6', stair: '#6d7a80', shaft: '#dde3e5', service: '#d6cfe2', wc: '#cfdfe6', room: '#f3dcae', work: '#c9dfe8', flat: '#efc3a8', garden: '#bcd4a1' };
const planSvg = (p, st) => {
  const P = q => q.map(([x, y]) => x.toFixed(2) + ',' + (-y).toFixed(2)).join(' '), z = G.floors[p.floor - 1].z + .5;
  const mid = r => { let a = 0, x = 0, y = 0; r.forEach(([x0, y0], i) => { const [x1, y1] = r[(i + 1) % r.length], c = x0 * y1 - x1 * y0; a += c; x += (x0 + x1) * c; y += (y0 + y1) * c; }); return [x / 3 / a, y / 3 / a, Math.abs(a / 2)]; };
  const at = l => l.flatMap(c => c.segs || [c]).filter(s => Math.min(s.a[2], s.b[2]) <= z && Math.max(s.a[2], s.b[2]) >= z).map(s => { const t = (z - s.a[2]) / (s.b[2] - s.a[2] || 1); return `<circle cx="${(s.a[0] + (s.b[0] - s.a[0]) * t).toFixed(2)}" cy="${(-(s.a[1] + (s.b[1] - s.a[1]) * t)).toFixed(2)}" r="${s.r}" fill="#14232b"/>`; }).join('');
  return `<svg viewBox="-32 -32 64 64" role="img" aria-label="План, этаж ${p.floor}: ${esc(p.title)}">` + p.rooms.map(r => `<polygon points="${P(r.poly)}" fill="${KIND[r.kind] || '#eee'}"/>`).join('') +
    `<g stroke="#14232b" stroke-width=".14">` + p.walls.map(w => `<path d="M${P(w).replace(/ /g, 'L')}"/>`).join('') + '</g>' + at(st.columns) + at(st.posts) +
    p.rooms.filter(r => !['shaft', 'lift', 'service', 'wc', 'stair', 'corridor'].includes(r.kind)).map(r => { const [x, y, a] = mid(r.poly); if (a < 34 || Math.hypot(x, y) < 6) return ''; const w = r.name.split(/[,(]/)[0].replace(/\d+\s*м².*/, '').trim().split(' '), L = []; for (const k of w) if (L.length && (L[L.length - 1] + k).length < 15) L[L.length - 1] += ' ' + k; else L.push(k); L.push((r.name.match(/\d+(?=\s*м²)/) || [Math.round(a)])[0] + ' м²'); return `<text font-size="1.05" text-anchor="middle" paint-order="stroke" stroke="#fff" stroke-opacity=".75" stroke-width=".28">${L.map((s, i) => `<tspan x="${x.toFixed(2)}" y="${(-y + (i - L.length / 2 + .8) * 1.25).toFixed(2)}">${esc(s)}</tspan>`).join('')}</text>`; }).join('') +
    '<g transform="translate(28,-27)"><path d="M0-3L1.2 1 0 .2-1.2 1Z" fill="#14232b"/><text y="3" font-size="1.4" text-anchor="middle">С</text></g><path d="M-30 30h10M-30 29.5v1M-20 29.5v1" stroke="#14232b" stroke-width=".15" fill="none"/><text x="-19" y="30.5" font-size="1.3">10 м</text></svg>'; };

const boot = async () => {
  const [st, plans, rooms, sec, court, leg] = await Promise.all(['structure.json', 'plans.json', 'interiors.json', 'section.json', 'court.json', 'sheets.json'].map(get)); window.STRUCT = st;
  const names = plans.plans.sort((a, b) => a.floor - b.floor); let cur = 3;
  const showPlan = i => { cur = i; $('plan').innerHTML = planSvg(names[i], st); $('planN').textContent = names[i].note; for (const b of $('planB').children) b.setAttribute('aria-pressed', b.dataset.i == i); };
  $('planB').innerHTML = names.map((p, i) => `<button data-i="${i}">${p.floor}. ${esc(p.title)}</button>`).join(''); $('planB').onclick = e => e.target.dataset.i && showPlan(+e.target.dataset.i); showPlan(cur);
  $('rooms').innerHTML = rooms.rooms.map((r, i) => `<figure class="room" style="--w:${Math.round((r.box[2] - r.box[0]) * 34)}px">${SHEETS.room(r, i)}<figcaption><b>${esc(r.title)}</b><br>${esc(r.note || '')}</figcaption></figure>`).join('');
  $('shafts').innerHTML = SHEETS.shafts(sec, G); $('score').textContent = court.score;
  $('cases').innerHTML = court.cases.map(c => `<article class="case"><h3>${esc(c.title)}</h3><p><b>Против:</b> ${esc(c.against)}</p><p><b>За:</b> ${esc(c.for)}</p><p class="win">${esc(c.win.replace(/^Обвинение/, "Выиграло обвинение").replace(/^Проект$/, "Выиграл проект"))}</p><p>${esc(c.change)}</p></article>`).join('');
  const LS = [['ground-site', 'Участок и парк'], ['ground-1', 'Первый этаж'], ['ground-b1', 'Подвал, разгрузка'], ['ground-b2', 'Подвал, стоянка'], ['ground-start', 'Открыть низ раньше']];
  const showSheet = i => { const [f, t] = LS[i], d = leg[f]; $('sheet').innerHTML = `<a href="img/${f}.svg" target="_blank" title="Открыть чертёж крупно"><img src="img/${f}.svg" alt="Чертёж: ${esc(t)}" width="1650" height="${{ 'ground-b1': 1205 }[f] || 1650}"></a>`;
    $('sheetL').innerHTML = `<h3>${esc(d.title)}</h3>${d.notes.map(n => `<p>${esc(n)}</p>`).join('')}<details ${innerWidth > 860 ? 'open' : ''}><summary>Что под номерами</summary><ol class="leg">${d.rows.map(r => `<li style="--c:${r[3]}"><b>${r[0]}</b><span>${esc(r[1])}</span><i>${r[2].toLocaleString('ru')} м²</i></li>`).join('')}</ol></details>${d.paths.some(q => q[2]) ? `<h3>Путь пешком</h3><ol class="leg way">${d.paths.filter(q => q[2]).map(q => `<li style="--c:${q[2]}"><b></b><span>${esc(q[0])}</span><i>${q[1]} м</i></li>`).join('')}</ol>` : ''}`;
    for (const b of $('sheetB').children) b.setAttribute('aria-pressed', b.dataset.i == i); };
  $('sheetB').innerHTML = LS.map((l, i) => `<button data-i="${i}">${l[1]}</button>`).join(''); $('sheetB').onclick = e => e.target.dataset.i && showSheet(+e.target.dataset.i); showSheet(1);

  let A; try { A = makeScene($('cv'), G); } catch (e) { $('msg').textContent = 'Этот браузер не показывает трёхмерную графику. Рендеры и планы ниже работают.'; return; }
  $('msg').remove(); window.A = A; A.season(0);
  const DAY = [[-23.4, '21 декабря'], [-11.7, 'середина февраля'], [0, 'равноденствие'], [12, 'конец апреля'], [23.4, '21 июня']], t = h => `${Math.floor(h)}:${String(Math.round(h % 1 * 60)).padStart(2, '0')}`;
  const sun = () => { const h = +$('hour').value, d = DAY[+$('day').value], s = A.light(d[0], h); $('hourT').textContent = t(h); $('dayT').textContent = d[1]; 
    const math = 90 - s.az, z = G.wrap(-45 - math) / 135 * 432; $('sunT').textContent = s.alt < -1 ? 'Солнце под горизонтом, борозда светится сама.' : `Солнце на высоте ${Math.round(Math.max(0, s.alt))}°. ` + (z >= 0 && z <= 432 ? `Борозда смотрит прямо на него на отметке ${Math.round(z)} м.` : 'Сейчас оно светит мимо борозды.'); };
  $('hour').oninput = $('day').oninput = sun;
  const cutTo = () => { const n = +$('cutz').value; A.build(n >= 100 ? 1e4 : (G.floors[n] || { z: 0 }).z + .6); $('cutT').textContent = n >= 100 ? 'верха, 432 м' : `этажа ${n}, ${Math.round((G.floors[n] || { z: 0 }).z)} м`; }; $('cutz').oninput = () => { cutTo(); if (!A.inside) lay(); };
  const stand = (...v) => { $('cutz').value = 100; cutTo(); A.slabs.visible = true; A.stand(...v); };
  const VIEW = [['Вся башня', () => { A.setInside(0); lay(); A.go({ a: -.1, p: .05, d: 900, t: [0, 205, 0], fov: 34 }); }], ['Вход', () => { A.setInside(0); lay(); A.go({ a: .8, p: .08, d: 130, t: [14, 17, 14], fov: 34 }); }], ['Вершина', () => { A.setInside(0); lay(); A.go({ a: -1.5, p: .32, d: 120, t: [0, 400, 0], fov: 34 }); }], ['Холл', () => stand(-82, 19, 1.7, -25, .22, 75)], ['Сад, 31 этаж', () => stand(-125, 14.6, 145.7, -62, .06, 72)], ['Амфитеатр', () => stand(-141, 6.3, 389.4, 176, -.10, 72)]];
  const LAY = [['Фасад', 1, 0, 0], ['Каркас', 0, 1, 0], ['Что где', 1, 0, 1]]; let L = 0;
  const lay = () => { const half = +$('cutz').value < 100; A.layers(LAY[L][1], LAY[L][2] || half); A.slabs.visible = L !== 1 || half; A.uses(LAY[L][3]); };
  const press = (el, i) => [...el.children].forEach((b, k) => b.setAttribute('aria-pressed', k === i));
  $('views').innerHTML = VIEW.map((v, i) => `<button data-i="${i}">${v[0]}</button>`).join(''); $('views').onclick = e => { const i = e.target.dataset.i; if (i === undefined) return; press($('views'), +i); VIEW[i][1](); sun(); };
  $('layers').innerHTML = LAY.map((v, i) => `<button data-i="${i}">${v[0]}</button>`).join(''); $('layers').onclick = e => { const i = e.target.dataset.i; if (i === undefined) return; L = +i; press($('layers'), L); if (A.inside) { press($('views'), 0); VIEW[0][1](); } else lay(); sun(); };
  press($('views'), 0); press($('layers'), 0); A.go({ a: -.1, p: .05, d: 900, t: [0, 205, 0], fov: 34 }, 1); cutTo(); sun();
};
boot().catch(() => { const m = $('msg'); if (m) m.textContent = 'Модель не загрузилась. Обновите страницу.'; });
}
