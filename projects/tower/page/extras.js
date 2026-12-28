// Низ, сады, вершина, люди. Всё в тех же метрах: угол от востока против часовой, z вверх.
function buildExtras(api) {
  const { T, M, inst, mesh, box, cyl, ball, cone, lin, std, CP, line, V3, rnd } = api, D = G.D, ex = api.extra;
  const W = (deg, r, z) => V3(r * Math.cos(deg * D), z, -r * Math.sin(deg * D)), A = v => [v.x, v.y, v.z];
  const c = (col, o = {}) => std(col, { clippingPlanes: CP, side: T.DoubleSide, ...o });
  const glass = c('#cfe3e6', { transparent: true, opacity: .30, roughness: .08, metalness: .35, depthWrite: false });
  const shop = c('#2b3238', { roughness: .15, metalness: .5, emissive: lin('#ffb468'), emissiveIntensity: 0 }), roof = c('#5c7440'), shade = c('#dfe3e5', { metalness: .35, roughness: .45, side: T.DoubleSide }), pearl = c('#dfe3e5', { metalness: .35, roughness: .45 }), gold = c('#c58b3a', { metalness: .5, roughness: .4, emissive: lin('#ff9c3a'), emissiveIntensity: 0 }), wood = c('#a8713f'), pave = c('#cdc6b8'), bark = c('#5b4636'), leaf = c('#4f7a3a', { flatShading: true }), leaf2 = c('#7d9a3f', { flatShading: true }), soil = c('#4b3a2b');
  // лента между двумя кривыми
  const strip = (f, g, n, m, o) => { const v = [], ix = []; for (let i = 0; i <= n; i++) { const t = i / n, a = f(t), b = g(t); v.push(a.x, a.y, a.z, b.x, b.y, b.z); if (i) { const k = i * 2; ix.push(k - 2, k - 1, k, k, k - 1, k + 1); } } const q = new T.BufferGeometry(); q.setAttribute('position', new T.Float32BufferAttribute(v, 3)); q.setIndex(ix); q.computeVertexNormals(); return mesh(q, m, ex, o); };
  const bar = (l, m, p = ex) => { const x = new T.InstancedMesh(cyl, m, l.length), o = new T.Object3D(); l.forEach(([a, b, r], i) => { const d = b.clone().sub(a), n = d.length(); o.position.copy(a).addScaledVector(d, .5); o.scale.set(r, n, r); o.quaternion.setFromUnitVectors(V3(0, 1, 0), d.normalize()); o.updateMatrix(); x.setMatrixAt(i, o.matrix); }); x.castShadow = true; p.add(x); return x; };

  // ---------- площадь с часовыми линиями ----------
  const site = mesh(box, pave, ex, { at: [10, .04, 0], cast: false }); site.scale.set(120, .1, 120);
  const hours = []; for (let k = -4; k <= 4; k++) { const e = -45 + k * 10, L = Math.min(68 / Math.max(.01, Math.cos(e * D)), 58 / Math.max(.01, -Math.sin(e * D))); hours.push([W(e, 38, .1), W(e, L, .1), k ? .10 : .22]); } bar(hours, gold);

  // ---------- подиум: кольцо лавок и тёплая улица ----------
  const top = (deg, r) => 12 - 6 * (r * Math.cos(deg * D) - r * Math.sin(deg * D)) / 62.2, a0 = -5, a1 = 275, at = t => a0 + (a1 - a0) * t, N = 140;
  strip(t => W(at(t), 44, 0), t => W(at(t), 44, top(at(t), 44)), N, shop); strip(t => W(at(t), 36, 0), t => W(at(t), 36, top(at(t), 36)), N, shop);
  strip(t => W(at(t), 36, top(at(t), 36)), t => W(at(t), 44, top(at(t), 44)), N, roof);
  for (const e of [a0, a1]) strip(t => W(e, 36 + 8 * t, 0), t => W(e, 36 + 8 * t, top(e, 36 + 8 * t)), 2, pearl);
  const skin = (deg, z) => G.r(deg * D, z) + .05, zi = deg => top(deg, 36) + 3;
  strip(t => W(at(t), 36, top(at(t), 36)), t => W(at(t), skin(at(t), zi(at(t))), zi(at(t))), N, glass, { cast: false });
  for (const e of [a0, a1]) strip(t => W(e, skin(e, 0) + (36 - skin(e, 0)) * t, 0), t => W(e, skin(e, 0) + (36 - skin(e, 0)) * t, top(e, 36) + 3 * (1 - t)), 2, glass, { cast: false });
  const fins = [], ribs = []; for (let e = a0; e <= a1 + .01; e += 2) { const door = [195, 75].some(q => Math.abs(G.wrap(e - q)) < 5); fins.push([W(e, 44.25, door ? 4 : 0), W(e, 44.25, top(e, 44) + .5), .11]); if (Math.round(e - a0) % 4 === 0) ribs.push([W(e, 36, top(e, 36)), W(e, skin(e, zi(e)), zi(e)), .09]); } bar(fins, pearl); bar(ribs, pearl);
  for (const [e, L, w, m0] of [[195, 7, 7, wood], [75, 6, 12, pearl]]) { const m = mesh(box, m0, ex, { at: A(W(e, 44 + L / 2, 4.4)) }); m.scale.set(L, .4, w); m.rotation.y = e * D; const n = [1, -1].map(s => { const p = W(e, 44 + L - .6, 0), t = W(e + 90, s * (w / 2 - .5), 0); return [V3(p.x + t.x, 0, p.z + t.z), V3(p.x + t.x, 4.3, p.z + t.z), .15]; }); bar(n, pearl); }

  // ---------- главный вход: козырёк по лучу равноденственного утра ----------
  { const m = mesh(box, gold, ex, { at: A(W(-45, 29.5, 6.8)) }); m.scale.set(17, .5, 14); m.rotation.y = -45 * D; const q = []; for (const s of [-6, 6]) { const p = W(-45, 35.5, 0), n = W(45, s, 0); q.push([V3(p.x + n.x, 0, p.z + n.z), V3(p.x + n.x, 6.6, p.z + n.z), .22]); } bar(q, pearl); }

  // ---------- вершина: стекло среза ----------
  const capZ = x => Math.max(G.WALL, G.rim(x)), half = (x, z, s) => { let a = 0, b = 26; for (let i = 0; i < 24; i++) { const y = (a + b) / 2; if (Math.hypot(x, y) < G.r(Math.atan2(s * y, x), z)) a = y; else b = y; } return a; };
  let xa = 0, xb = 0; while (G.r(Math.PI, 384) > -xa) xa -= .05; while (xb < 30 && xb < G.r(0, Math.min(432, capZ(xb)))) xb += .05; xa += .1; xb -= .1;
  const X = t => xa + (xb - xa) * t, pt = (x, s) => { const z = capZ(x); return V3(x, z, -s * half(x, z, s)); };
  strip(t => pt(X(t), 1), t => pt(X(t), -1), 120, glass, { cast: false });
  const cap = []; for (let x = Math.ceil(xa / 1.6) * 1.6; x < xb; x += 1.6) cap.push([pt(x, 1), pt(x, -1), .10]);
  for (let y = -15; y <= 15; y += 3) { let p = null; for (let i = 0; i <= 80; i++) { const x = X(i / 80), z = capZ(x); if (Math.abs(y) < half(x, z, y < 0 ? -1 : 1) - .1) { const q = V3(x, z, -y); if (p) cap.push([p, q, .08]); p = q; } else p = null; } }
  bar(cap, pearl); const rimL = []; for (const s of [1, -1]) for (let i = 0; i < 90; i++) rimL.push([pt(X(i / 90), s), pt(X((i + 1) / 90), s), .28]); bar(rimL, gold);
  { let n = 0; for (let x = Math.ceil(xa / 1.6) * 1.6; x + 1.6 < xb; x += 1.6) if (capZ(x) >= 404) for (let k = 0; k < 3; k++) { const x0 = x + 1.6 * (k + .1) / 3, x1 = x + 1.6 * (k + .9) / 3, o = V3(-.083, .056, 0), S = t => x0 + (x1 - x0) * t; strip(t => pt(S(t), 1).add(o), t => pt(S(t), -1).add(o), 1, shade, { cast: false }); n++; } }   // тень среза выше 404 м, закрывает 80 %
  // амфитеатр заката: 7 рядов по 20 мест лицом на запад, за верхним рядом проход к ядру
  const seats = []; for (let i = 0; i < 7; i++) seats.push([-11.6 + .9 * i + .45, 384 + .25 * (i + 1), 0, .9, .5 * (i + 1), 16]); inst(box, wood, seats, ex);
  const glow = []; for (let i = 0; i < 7; i++) glow.push([-11.6 + .9 * i - .01, 384 + .5 * i + .05, 0, .03, .05, 15.8]); inst(box, M.glow, glow, ex, false);

  // ---------- сады: места деревьев, скамей и мостиков из reports/4-envelope-places.md ----------
  const trunk = [], crown = [], crown2 = [], beds = [], people = [], sit = []; let q = 0;
  const tree = (deg, r, y, h, w = h * .22) => { const p = W(deg, r, y), L = q++ % 3 ? crown : crown2, t = h * .017 + .04; trunk.push([p.x, y + h * .3, p.z, t, h * .6, t]); beds.push([p.x, y + .2, p.z, Math.min(1.3, w * .75), .4, Math.min(1.3, w * .75)]); for (let i = 0; i < 40; i++) { const a = i * 2.4 + q, k = i / 39, rr = w * .62 * Math.sqrt(Math.sin(Math.PI * (.12 + .8 * k))) * (.55 + .45 * rnd()), sz = w * (.21 + .12 * rnd()); L.push([p.x + rr * Math.cos(a), y + h * (.46 + .46 * k), p.z + rr * Math.sin(a), sz, sz * .82, sz, a]); } };
  const arc = (r1, r2, a, b, y, h, m) => { const n = Math.ceil((b - a) / 4), at = t => a + (b - a) * t; strip(t => W(at(t), r1, y + h), t => W(at(t), r2, y + h), n, m); strip(t => W(at(t), r2, y), t => W(at(t), r2, y + h), n, m); strip(t => W(at(t), r1, y), t => W(at(t), r1, y + h), n, m); };
  const rail = (r, a, b, y) => { const l = []; for (let e = a; e < b; e += 4) { l.push([W(e, r, y + 1.05), W(Math.min(b, e + 4), r, y + 1.05), .035]); l.push([W(e, r, y), W(e, r, y + 1.05), .02]); } bar(l, gold); };
  tree(-79, 25, 0, 9, 2); tree(-11, 25, 0, 9, 2); tree(-103, 26.5, 0, 7, 1.9); tree(13, 26.5, 0, 7, 1.9);
  arc(17.2, 17.8, -85, -57, 0, .46, wood); arc(17.2, 17.8, -33, -5, 0, .46, wood);
  { const m = mesh(box, pearl, ex, { at: A(W(-45, 18.55, 8.85)) }); m.scale.set(4.1, .3, 2.4); m.rotation.y = -45 * D; const l = []; for (const e of [-50, -40]) { const p = W(e, 22.6, 0); l.push([V3(p.x, .05, p.z), V3(p.x, 2.6, p.z), 1.45]); } const g = new T.InstancedMesh(cyl, glass, 2), o = new T.Object3D(); l.forEach(([a, b, r], i) => { o.position.set(a.x, 1.35, a.z); o.scale.set(r, 2.6, r); o.updateMatrix(); g.setMatrixAt(i, o.matrix); }); ex.add(g); }
  for (const z0 of [144, 288]) { const k = z0 === 144 ? 1 : .82, o = G.phi(z0) + 90, y = z0, R0 = G.core(z0) + .8; for (const [e, r, h, w] of [[-122, 22, 7.5, 2], [-58, 22, 7.5, 2], [-105, 17, 5.5, 1.5], [-75, 17, 5.5, 1.5], [-98, 18, 3, .8], [-82, 18, 3, .8]]) tree(e + o, r * k, y, h, w * k); arc(R0, R0 + .6, -115 + o, -65 + o, y, .46, wood); arc(R0 + 2.6, R0 + 4, -130 + o, -50 + o, y + 7.1, .2, pearl); rail(R0 + 4, -130 + o, -50 + o, y + 7.3); rail(R0 + 2.6, -130 + o, -50 + o, y + 7.3); }
  for (const z0 of [48, 96, 192, 240, 336]) { const o = G.phi(z0); for (const e of [-22, 22]) tree(o + e, (G.core(z0) + G.r((o + e) * D, z0 + 3)) / 2 + .8, z0, 4.4, 1.1); }
  for (const e of [-17, -27, -63, -73]) for (const r of [50, 59, 68]) { const p = W(e, r, 0); if (Math.abs(p.z) < 57 && p.x < 67) tree(e, r, .1, 9, 2.3); }
  // люди: силуэт вращения, сплюснутый спереди назад
  const crowd = (n, a, w, r1, r2, y) => { for (let i = 0; i < n; i++) { const e = a + (rnd() - .5) * 2 * w, p = W(e, r1 + (r2 - r1) * rnd(), y); if (r2 < 40 || (Math.abs(p.z) < 57 && p.x < 67)) people.push([p.x, y, p.z]); } };
  crowd(95, -45, 37, 40, 78, .1); crowd(9, 195, 6, 45, 52, .1);
  for (const s of seats) for (let y = -7.6; y < 8; y += .8) if (rnd() < .28) sit.push([s[0], s[1] + s[4] / 2, y]);
  const lathe = pts => new T.LatheGeometry(pts.map(([x, y]) => new T.Vector2(x, y)), 10), body = lathe([[.0, 0], [.11, .01], [.10, .45], [.15, .82], [.16, .95], [.14, 1.12], [.20, 1.38], [.17, 1.46], [.06, 1.50], [.055, 1.54]]), bust = lathe([[.24, 0], [.24, .12], [.17, .2], [.15, .36], [.20, .62], [.17, .70], [.06, .74], [.055, .78]]);
  const coat = ['#5e3530', '#2f3f52', '#b8a88c', '#3b3f43', '#5c6350', '#8a5d3a', '#cfcac0', '#23272c'].map(lin), white = c('#ffffff'), skinM = c('#b98d6d');
  inst(cyl, bark, trunk, ex); inst(ball, leaf, crown, ex); inst(ball, leaf2, crown2, ex); inst(cyl, soil, beds, ex);
  const size = i => .92 + (i * 37 % 11) / 70;
  inst(body, white, people.map(([x, y, z], i) => [x, y, z, 1.15 * size(i), size(i), .72 * size(i), i, coat[i * 5 % 8]]), ex); inst(ball, skinM, people.map(([x, y, z], i) => [x, y + 1.63 * size(i), z, .095, .125, .11]), ex, false);
  inst(bust, white, sit.map(([x, y, z], i) => [x, y, z, .75, 1, 1.1, 0, coat[(i * 5) % 8]]), ex); inst(ball, skinM, sit.map(([x, y, z]) => [x, y + .88, z, .11, .125, .095]), ex, false);
  api.onLight = n => { shop.emissiveIntensity = n * .9; gold.emissiveIntensity = n * .35; glass.opacity = .30 - .1 * n; };
  api.onSeason = w => { roof.color.copy(lin(w ? '#dfe6ec' : '#667f45')); pave.color.copy(lin(w ? '#d3d4d2' : '#cdc6b8')); };
}
