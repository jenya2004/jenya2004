// Листы страницы: комнаты, разрез лифтов, участок и подвал. Всё рисуется из json, где эти же данные проверяли скрипты.
const SHEETS = (() => {
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), INK = '#22303a', BRZ = '#a86a1c', D = Math.PI / 180;
  const pts = P => P.map(p => p[0] + ',' + p[1]).join(' '), dark = (c, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(c.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
  const text = (x, y, t, s, o = '') => `<text x="${x}" y="${y}" font-size="${s}" text-anchor="middle" ${o}>${esc(t)}</text>`;

  const room = (r, n) => { const [x0, y0, x1, y1] = r.box, id = 'fl' + n, at = (d, q, t) => (d.x + q * Math.cos(t * D)).toFixed(3) + ' ' + (d.y + q * Math.sin(t * D)).toFixed(3);
    let s = `<svg viewBox="${x0 - .15} ${y0 - .35} ${x1 - x0 + .3} ${y1 - y0 + .75}" role="img" aria-label="${esc(r.title)}, план с мебелью"><clipPath id="${id}"><polygon points="${pts(r.floor)}"/></clipPath><polygon points="${pts(r.floor)}" fill="#f1e3cb"/><g clip-path="url(#${id})"><path stroke="#e4d1b2" stroke-width=".02" d="${[...Array(90).keys()].map(k => `M${(-7.2 + k * .16).toFixed(2)}-1V14`).join('')}"/>`;
    for (const i of [...r.items].sort((a, b) => a.z - b.z)) { const abr = i.name === 'абровый узор', o = Math.min(.13, .03 + .06 * i.h);
      if (!abr && (i.h > .1 || i.z > .3 && i.h > .02)) s += `<polygon points="${pts(i.poly)}" transform="translate(${o.toFixed(3)} ${o.toFixed(3)})" fill="#3a2a18" fill-opacity=".17"/>`;
      s += `<polygon points="${pts(i.poly)}" fill="${esc(i.color)}"${abr || i.h < .02 ? '' : ` stroke="${dark(i.color, .62)}" stroke-width=".018" stroke-linejoin="round"`}><title>${esc(i.name)}</title></polygon>`; }
    s += '</g>' + r.walls.map(w => `<polygon points="${pts(w.poly)}" fill="${w.glass ? '#7fb4c4' : INK}"/>`).join('') + `<polyline points="${pts(r.glass)}" fill="none" stroke="#5fa3b8" stroke-width=".14"/><polyline points="${pts(r.glass)}" fill="none" stroke="#ddeff3" stroke-width=".05"/>`;
    for (const d of r.doors) { const a = d.a, b = d.a + d.swing; s += d.swing ? `<path d="M${at(d, d.w, a)}A${d.w} ${d.w} 0 0 ${d.swing > 0 ? 1 : 0} ${at(d, d.w, b)}" fill="none" stroke="${INK}" stroke-width=".018"/><path d="M${at(d, 0, b)}L${at(d, d.w, b)}" stroke="${BRZ}" stroke-width=".07"/>` : `<path d="M${at(d, -.62 * d.w, a)}L${at(d, .3 * d.w, a)}" stroke="${BRZ}" stroke-width=".07"/><path d="M${at(d, .3 * d.w, a)}L${at(d, d.w, a)}" stroke="${BRZ}" stroke-width=".02" stroke-dasharray=".06 .05"/>`; }
    s += r.columns.map(c => `<circle cx="${c.x}" cy="${c.y}" r="${c.r}" fill="#707a80" stroke="${INK}" stroke-width=".03"/>`).join('') + r.circles.map(c => `<circle cx="${c.x}" cy="${c.y}" r="${c.r}" fill="none" stroke="#35607a" stroke-width=".025" stroke-dasharray=".1 .06"/>`).join('');
    return s + r.labels.map(l => { const w = l.text.length * .165 + .18; return `<rect x="${(l.x - w / 2).toFixed(2)}" y="${l.y - .2}" width="${w.toFixed(2)}" height=".4" rx=".07" fill="#fffdf8" fill-opacity=".86"/>` + text(l.x, l.y + .1, l.text, .29, 'font-weight="600"'); }).join('') + '</svg>'; };

  // лифты: по одной полосе на группу, высота настоящая
  const KC = { lift: '#3d7ea6', fire: '#b8483c', freight: '#7a6a58', stair: '#53646d' };
  const shafts = (d, G) => { const H = 432, X0 = 62, W = 15.5, y = z => (H - z).toFixed(1), L = [...d.shafts, ...d.stairs.filter(q => q.id !== 'A2').map(q => q.id === 'A' ? { ...q, to: 100, z1: 402.4, jog: 379.2 } : q)];
    let s = `<svg viewBox="-34 -8 ${X0 + L.length * W + 72} 462" role="img" aria-label="Разрез башни: до какого этажа идёт каждый лифт и лестница">`; const prof = [], back = []; for (let z = 0; z <= 384; z += 8) { prof.push([-G.R(z), y(z)]); back.unshift([G.R(z), y(z)]); }
    for (const f of G.floors) s += `<rect x="${(-G.R(f.z)).toFixed(1)}" y="${y(f.z + f.h)}" width="${(2 * G.R(f.z)).toFixed(1)}" height="${f.h - .5}" fill="${f.belt ? '#22303a' : G.uses[f.use].color}" fill-opacity="${f.belt ? .85 : .6}"/>`;
    s += `<path d="M${G.R(384) * -1} ${y(384)}L${18} ${y(432)}L${G.R(384)} ${y(384)}Z" fill="#9fc3cf" fill-opacity=".55"/>`;
    for (const b of d.belts) s += `<path d="M${G.R(b.z).toFixed(1)} ${y(b.z + b.h / 2)}H${X0 + L.length * W}" stroke="#22303a" stroke-opacity=".13" stroke-width="${b.h}"/>` + text(X0 + L.length * W + 16, (H - b.z).toFixed(1), b.floor + ' этаж', 7.2);
    L.forEach((q, i) => { const x = X0 + i * W; s += `<rect x="${x}" y="${y(q.z1)}" width="${W - 5}" height="${(q.z1 - q.z0).toFixed(1)}" fill="${KC[q.kind]}"><title>${esc(q.name)}: этажи ${q.from}–${q.to}${q.count ? ', ' + q.count + ' шт.' : ''}</title></rect><text transform="translate(${x + 7.9} ${(H - (q.z0 + q.z1) / 2).toFixed(1)}) rotate(-90)" font-size="7.6" text-anchor="middle" style="fill:#fff">${esc(q.z1 - q.z0 < 80 ? q.name.split(',')[0] : q.name)}${q.count > 1 ? ' ×' + q.count : ''}</text>`; });
    return s + `<path d="M-34 ${H}H${X0 + L.length * W + 4}" stroke="#22303a" stroke-width="1"/></svg>`; };
  return { room, shafts, esc };
})();
