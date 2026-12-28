// Сцена башни. Оси: x восток, y вверх, z юг (север = −z). Метры.
// Форма берётся только из geometry.js, поэтому картинка, чертежи и файлы для программ совпадают.
function makeScene(canvas, G, onFrame) {
  const T = THREE, coarse = matchMedia('(pointer:coarse)').matches;
  const ren = new T.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  ren.outputEncoding = T.sRGBEncoding; ren.toneMapping = T.ACESFilmicToneMapping;
  ren.shadowMap.enabled = true; ren.shadowMap.type = T.PCFSoftShadowMap; ren.shadowMap.autoUpdate = false; ren.localClippingEnabled = true;
  const scene = new T.Scene(), cam = new T.PerspectiveCamera(34, 1.6, 1, 9000);
  const cut = new T.Plane(new T.Vector3(0, -1, 0), 1e4), side = new T.Plane(new T.Vector3(0, 0, -1), 1e4), CP = [cut, side];
  const lin = c => new T.Color(c).convertSRGBToLinear(), V3 = (x, y, z) => new T.Vector3(x, y, z);
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const U = { sun: { value: V3(0, 1, 0) }, night: { value: 0 }, winter: { value: 1 }, eye: { value: cam.position }, mode: { value: 0 }, haze: { value: new T.Color() }, inside: { value: 0 } };

  // ---------- небо: одна формула для фона и для отражений в стекле ----------
  const SKY = `
  uniform vec3 sun; uniform float night,winter; uniform vec3 haze;
  float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
  float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
  float fb(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*n2(p);p=p*2.03+17.;a*=.5;}return s;}
  vec3 sky(vec3 d,float stars){
    float up=max(d.y,0.),day=smoothstep(-.12,.18,sun.y),low=1.-smoothstep(.02,.42,sun.y);
    vec3 zen=mix(vec3(.010,.016,.036),mix(vec3(.10,.27,.62),vec3(.13,.24,.50),winter*.5),day);
    vec3 hor=mix(vec3(.040,.050,.080),vec3(.62,.76,.92),day);
    vec3 c=mix(hor,zen,pow(up,.48));
    float s=max(dot(d,sun),0.),az=max(dot(normalize(d.xz+1e-4),normalize(sun.xz+1e-4)),0.);
    float tw=low*smoothstep(-.22,.03,sun.y);
    c=mix(c,vec3(1.,.47,.20),tw*pow(az,2.)*exp(-up*5.)*.85);
    c=mix(c,vec3(.62,.36,.50),tw*(1.-az*.6)*exp(-up*7.)*.35);
    c+=vec3(1.,.86,.62)*(pow(s,5200.)*30.+pow(s,420.)*.55+pow(s,24.)*.16)*smoothstep(-.03,.04,sun.y);
    if(d.y>.015){vec2 q=d.xz/(d.y+.12);float k=smoothstep(.50,.86,fb(q*1.15+vec2(3.1,1.7)))*smoothstep(.015,.16,d.y);
      vec3 cl=mix(vec3(.05,.06,.10),mix(vec3(.96,.97,1.),vec3(1.,.62,.42),tw*.8),max(day,tw*.5));c=mix(c,cl,k*.62);
      c+=stars*smoothstep(.75,1.,night)*step(.9985,h1(floor(d.xz/(d.y+.4)*190.)))*vec3(.8,.85,1.)*(1.-k);}
    return c;}`;
  const sky = new T.Mesh(new T.SphereGeometry(6000, 48, 24), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, uniforms: U,
    vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: SKY + 'varying vec3 d;void main(){vec3 k=normalize(d);vec3 c=sky(vec3(k.x,max(k.y,0.),k.z),1.);c=mix(c,haze,1.-smoothstep(-.01,.05,k.y));gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <encodings_fragment>\n}' }));
  scene.add(sky);

  // ---------- фасад: плоские панели по этажам ----------
  const NP = G.panels, pos = [], nor = [], uv = [], ex = [];
  const P = (j, q) => { const a = j / NP * 2 * Math.PI, z = G.zcap(a, q), r = G.r(a, z); return V3(r * Math.cos(a), z, -r * Math.sin(a)); };
  const quad = (a, b, c, d, u, v, e) => { // a,b низ; c,d верх (c над b)
    const n = b.clone().sub(a).cross(d.clone().sub(a)).normalize(), q = [[a, u, v], [b, u + 1, v], [c, u + 1, v + 1], [a, u, v], [c, u + 1, v + 1], [d, u, v + 1]];
    for (const [p, x, y] of q) { pos.push(p.x, p.y, p.z); nor.push(n.x, n.y, n.z); uv.push(x, y); ex.push(...e); } };
  const rows = [...G.floors]; for (let z = G.LAST, i = 100; z < G.H; z += 4, i++) rows.push({ i, z, h: 4, use: 'top', seg: 8, j: 9, belt: false });
  for (const f of rows) for (let j = 0; j < NP; j++) {
    const a = (j + .5) / NP * 2 * Math.PI, q = [P(j, f.z), P(j + 1, f.z), P(j + 1, f.z + f.h), P(j, f.z + f.h)];
    if (f.z >= G.WALL && q[2].y - q[1].y + q[3].y - q[0].y < .02) continue;                 // выше среза стены нет
    quad(...q, j, f.i, [G.uses[f.i < 100 && G.inGarden(a, f) ? 'gar' : f.use].id, f.belt ? 1 : 0, G.groove(a, f.z + f.h / 2)]); }
  const fg = new T.BufferGeometry(); fg.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); fg.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); fg.setAttribute('uv', new T.Float32BufferAttribute(uv, 2)); fg.setAttribute('ex', new T.Float32BufferAttribute(ex, 3));
  const useCol = Object.values(G.uses).sort((a, b) => a.id - b.id).map(u => { const c = lin(u.color); return `if(k<${u.id}.5)return vec3(${c.r.toFixed(3)},${c.g.toFixed(3)},${c.b.toFixed(3)});`; }).join('');
  const GLASS = new T.ShaderMaterial({ uniforms: U, clipping: true, clippingPlanes: CP, side: T.DoubleSide,
    vertexShader: `attribute vec3 ex;varying vec3 wp,wn,e;varying vec2 q;
    #include <clipping_planes_pars_vertex>
    void main(){e=ex;q=uv;wn=normal;wp=position;vec4 mvPosition=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*mvPosition;
    #include <clipping_planes_vertex>
    }`,
    fragmentShader: SKY + `uniform vec3 eye;uniform float mode,inside;varying vec3 wp,wn,e;varying vec2 q;
    #include <clipping_planes_pars_fragment>
    vec3 useC(float k){${useCol}return vec3(1.);}
    float ln(float x,float w){float f=max(fwidth(x),1e-4),d=abs(fract(x+.5)-.5);return mix(clamp((w+f*.5-d)/f,0.,1.)*min(1.,2.*w/f+.25),2.*w,smoothstep(.25,.7,f));}
    void main(){
    #include <clipping_planes_fragment>
      vec3 V=normalize(eye-wp),N=normalize(wn);bool back=dot(V,N)<0.;if(back)N=-N;
      float day=smoothstep(-.10,.16,sun.y),dist=length(eye-wp);
      vec2 id=floor(q),jit=vec2(h1(id+3.),h1(id+9.))-.5;
      vec3 N2=normalize(N+.013*vec3(jit.x,jit.y,-jit.x));           // стекло никогда не бывает идеально ровным
      vec3 R=reflect(-V,N2);
      vec3 rf=R.y>0.?sky(R,0.):mix(haze,mix(vec3(.16,.15,.14),vec3(.70,.74,.80),winter)*(.05+.75*day),smoothstep(0.,-.22,R.y));
      float grain=smoothstep(.56,.62,fb(vec2(atan(R.z,R.x)*18.,R.y*30.)))*smoothstep(.10,.0,R.y)*smoothstep(-.10,-.02,R.y);
      rf=mix(rf,rf*.55,grain*.6);
      // комната за стеклом: луч идёт внутрь коробки
      vec3 up=normalize(vec3(0.,1.,0.)-N*N.y),tg=normalize(cross(up,N));vec3 d=vec3(dot(-V,tg),dot(-V,up),max(dot(-V,-N),.02));
      float rw=3.;vec2 cell=vec2(floor(q.x/rw),floor(q.y));vec3 p=vec3(fract(q.x/rw),fract(q.y),0.),dd=d/vec3(4.6,4.1,7.);
      vec3 tt=(step(0.,dd)-p)/(dd+sign(dd)*1e-5);float t=min(min(tt.x,tt.y),tt.z);vec3 hit=p+dd*t;
      float k=h1(cell+e.x*7.),k2=h1(cell+31.);
      vec3 wall=mix(vec3(.62,.55,.46),vec3(.42,.46,.50),k2);if(tt.y<=t+1e-4)wall=dd.y>0.?vec3(.80,.78,.74):vec3(.30,.23,.17);
      wall*=.55+.45*(1.-hit.z);
      float furn=step(hit.y,.22+.2*h1(cell+floor(hit.x*4.)))*step(tt.z,t+1e-4);wall=mix(wall,vec3(.13,.11,.10),furn*.7);
      float on=step(e.x<1.5?.46:.40,k)*smoothstep(.35,-.02,sun.y);
      on=mix(on,.52*smoothstep(.35,-.02,sun.y),smoothstep(.35,1.1,fwidth(q.x)));vec3 lamp=mix(vec3(1.,.72,.42),vec3(.92,.92,.95),step(.72,k2)*step(e.x,1.5));
      vec3 inn=wall*(day*.16+on*lamp*(1.05+.7*step(.82,hit.y)))+e.z*vec3(1.,.55,.22)*.10*night;
      float gd=step(3.5,e.x)*step(e.x,4.5),top=step(4.5,e.x)*step(e.x,5.5);
      if(top>.5){inn=vec3(.30,.24,.17)*(day*.45)+vec3(1.,.62,.28)*night*.55;}
      if(gd>.5){vec3 gr=mix(vec3(.10,.20,.07),vec3(.30,.40,.14),fb(q*vec2(.9,2.3)));inn=gr*(day*.55+night*.75)+vec3(1.,.68,.34)*night*.30;}
      float gold=smoothstep(.27,.29,e.z);
      float F=.10+.90*pow(1.-max(dot(V,N),0.),4.);F=mix(F,F*.75+.12,day);
      F=mix(F,F*.72,gd);vec3 c=mix(inn*vec3(.90,.98,.96),rf*mix(vec3(.95,.99,1.),vec3(.98,.92,.84),gold*.8),clamp(F+day*mix(.17,.10,gd),0.,1.));
      float dl=max(dot(N,sun),0.)*day,am=.10+.42*day;
      vec3 metal=mix(vec3(.80,.82,.84),vec3(.52,.32,.15),gold);           // жемчужный алюминий, в борозде золотистая бронза
      vec3 ml=metal*(am*.8+dl*1.35+pow(max(dot(R,sun),0.),18.)*1.3*day)+metal*night*.05;
      float fade=1.-smoothstep(700.,2600.,dist);
      float sp=max(step(fract(q.y),.11),step(.955,fract(q.y)));       // край перекрытия
      float vf=fwidth(q.y);sp=mix(sp,.16,smoothstep(.3,.8,vf));c=mix(c,vec3(.36,.40,.43)*(am*.55+dl*.8)+rf*.22,sp*.78);
      { float west=step(.62,-N.x),per=mix(3.,2.,west),sol=step(per-1.5,mod(id.x,per)),av=1./per;sol=mix(sol,av,smoothstep(.35,1.,fwidth(q.x)));
        sol*=(1.-gd)*(1.-top)*(1.-step(.5,e.y))*(1.-step(.005,e.z));c=mix(c,ml*vec3(.93,.95,.98)+rf*.10,sol*.92); }   // глухие кассеты: каждая третья, на западе вторая
      c=mix(c,ml,ln(q.x,mix(.026,.115,gold))*mix(.75,.97,gold));
      if(e.y>.5){float s=.5+.5*sin(q.y*6.2831*7.);vec3 gp=mix(vec3(.10,.11,.125),metal,gold);c=gp*(am*.8+dl*1.2)*(.55+.45*mix(1.,s,fade))+rf*.10+night*mix(vec3(.10,.11,.14),vec3(1.,.60,.24)*.55,gold)*(1.-s*.5);}
      c*=1.-.16*e.z*day;
      c+=gold*vec3(1.,.58,.22)*(.10+.42*e.z*e.z)*night;
      if(mode>.5){vec3 u=useC(e.x);c=u*(.34+.55*am+.5*dl)*(1.-.35*sp)*(1.-.25*e.z)+rf*.06;}
      if(back){if(inside>.5){float fr=max(ln(q.x/2.,.022),max(step(fract(q.y),.05),step(.97,fract(q.y))));if(fr<.5)discard;c=metal*(.10+.5*day+.9*max(dot(-N,sun),0.)*day)+night*metal*.35;}else c=mix(vec3(.16,.16,.17),inn,.5);}
      c=mix(c,haze,1.-exp(-dist*dist*2.2e-8));
      gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <encodings_fragment>
    }` });
  const facade = new T.Mesh(fg, GLASS); facade.castShadow = true;
  facade.customDepthMaterial = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, side: T.DoubleSide });
  const tower = new T.Group(), bones = new T.Group(); scene.add(tower, bones); tower.add(facade);

  // ---------- решётка борозды: рёбра на стойках и полки, тень для летнего солнца ----------
  const lv = [], li = [], tri = (...p) => { const n = lv.length / 3; for (const v of p) lv.push(v[0], v[2], -v[1]); li.push(n, n + 1, n + 2, n, n + 2, n + 3); };
  const LP = (j, z, d) => { const a = j / NP * 2 * Math.PI, r = G.r(a, z), e = .004, x = (G.r(a + e, z) - G.r(a - e, z)) / (2 * e), l = Math.hypot(r, x), c = Math.cos(a), s = Math.sin(a), nx = (r * c + x * s) / l, ny = (r * s - x * c) / l; return [r * c + nx * d, r * s + ny * d, z]; };
  for (const f of G.floors) { if (f.z >= G.WALL) continue; const zb = f.z < 9 ? 7 : f.z + .03, lv0 = G.shelves(f);
    for (let j = 0; j < NP; j++) { const a = j / NP * 2 * Math.PI, d = G.lattice(a, f.z + f.h / 2), d2 = G.lattice((j + 1) / NP * 2 * Math.PI, f.z + f.h / 2); if (d < .02 && d2 < .02) continue; const t = .035 / G.R(f.z) * NP / 2 / Math.PI;
      if (d > .02) { tri(LP(j - t, zb, .02), LP(j - t, zb, d), LP(j - t, f.z + f.h, d), LP(j - t, f.z + f.h, .02)); tri(LP(j + t, zb, .02), LP(j + t, zb, d), LP(j + t, f.z + f.h, d), LP(j + t, f.z + f.h, .02)); tri(LP(j - t, zb, d), LP(j + t, zb, d), LP(j + t, f.z + f.h, d), LP(j - t, f.z + f.h, d)); }
      for (const z of lv0) { const u = d * .97, w = d2 * .97; for (const q of [0, -.05]) tri(LP(j, z + q, .02), LP(j + 1, z + q, .02), LP(j + 1, z + q, w), LP(j, z + q, u)); tri(LP(j, z - .05, u), LP(j + 1, z - .05, w), LP(j + 1, z, w), LP(j, z, u)); } } }
  let lg = new T.BufferGeometry(); lg.setAttribute('position', new T.Float32BufferAttribute(lv, 3)); lg.setIndex(li); lg = lg.toNonIndexed(); lg.computeVertexNormals();
  const LATM = new T.MeshStandardMaterial({ color: lin('#a06a3a'), metalness: .35, roughness: .6, side: T.DoubleSide, clippingPlanes: CP, emissive: lin('#ff9c3a'), emissiveIntensity: 0 }), lattice = new T.Mesh(lg, LATM); lattice.castShadow = true; tower.add(lattice);

  // ---------- обычные материалы ----------
  const std = (c, o = {}) => new T.MeshStandardMaterial({ color: lin(c), roughness: .85, metalness: 0, ...o });
  const M = { damp: std('#ffd23f', { emissive: lin('#ffb000'), emissiveIntensity: .35, clippingPlanes: CP }), conc: std('#b9b4aa', { side: T.DoubleSide, clippingPlanes: CP }), slab: std('#ffffff', { vertexColors: true, side: T.DoubleSide, clippingPlanes: CP }), steel: std('#3f6f96', { metalness: .25, roughness: .5, clippingPlanes: CP }), post: std('#dfe3e6', { metalness: .3, roughness: .5, clippingPlanes: CP }), brace: std('#c4582c', { metalness: .25, roughness: .5, clippingPlanes: CP }), core: std('#8d9298', { side: T.DoubleSide, clippingPlanes: CP }), stone: std('#cfc8ba'), bronze: std('#b9812f', { metalness: .55, roughness: .42, side: T.DoubleSide }), wood: std('#a86f3f'), leaf: std('#4d6a37', { flatShading: true }), pine: std('#2f4a35', { flatShading: true }), bark: std('#5b4636'), dark: std('#22262b'), water: std('#5f8fa3', { roughness: .12, metalness: .2 }), glow: new T.MeshBasicMaterial({ color: lin('#ffc98a') }) };
  const api0 = {};
  const mesh = (g, m, p, o = {}) => { const x = new T.Mesh(g, m); if (o.at) x.position.set(...o.at); x.castShadow = o.cast !== false; x.receiveShadow = true; p.add(x); return x; };
  const inst = (g, m, list, p, cast = true) => { const x = new T.InstancedMesh(g, m, list.length), o = new T.Object3D(); list.forEach((l, i) => { o.position.set(l[0], l[1], l[2]); o.scale.set(l[3], l[4], l[5]); o.rotation.set(0, l[6] || 0, 0); o.updateMatrix(); x.setMatrixAt(i, o.matrix); if (l[7]) x.setColorAt(i, l[7]); }); x.castShadow = cast; x.receiveShadow = true; p.add(x); return x; };

  // ---------- перекрытия, ядро, колонны, пояса ----------
  { const v = [], c = [], idx = [], K = 180, tint = Object.fromEntries(Object.entries(G.uses).map(([k, u]) => [k, lin('#e6dfd2').lerp(lin(u.color), .42)]));
    const edge = (f, z, k) => { const a = k / K * 2 * Math.PI; let r = G.r(a, z) - .3; const w = f ? G.voidAt(f) : 0; if (w && Math.abs(G.wrap(a / G.D - G.phi(f.z))) < w) r = Math.min(r, G.core(z) + 2.5);
      if (f && (f.z === 388 || f.z === 392) && Math.cos(a) < 0 && Math.abs(5.3 * Math.tan(a)) < 9.2) r = Math.min(r, -5.3 / Math.cos(a)); if (z > G.WALL) { const lim = G.rimX(z + (f ? f.h : 0)); if (r * Math.cos(a) < lim) r = Math.cos(a) < 0 && lim < 0 ? lim / Math.cos(a) : Math.max(0, .1); } return [Math.max(.1, r) * Math.cos(a), -Math.max(.1, r) * Math.sin(a)]; };
    for (const f of [...G.floors, null]) { const z = f ? f.z : G.LAST, col = tint[f ? f.use : 'top'], S = []; for (const y of [0, -.42]) { S.push(v.length / 3); v.push(0, z + y, 0); c.push(col.r, col.g, col.b); for (let k = 0; k <= K; k++) { const p = edge(f, z, k); v.push(p[0], z + y, p[1]); c.push(col.r, col.g, col.b); } }
      for (let k = 1; k <= K; k++) { const [t, u] = S; idx.push(t, t + k, t + k + 1, u, u + k + 1, u + k, t + k, u + k, u + k + 1, t + k, u + k + 1, t + k + 1); } }
    let g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(v, 3)); g.setAttribute('color', new T.Float32BufferAttribute(c, 3)); g.setIndex(idx); g = g.toNonIndexed(); g.computeVertexNormals(); api0.slabs = mesh(g, M.slab, bones); }
  const cyl = new T.CylinderGeometry(1, 1, 1, 14), box = new T.BoxGeometry(1, 1, 1);
  const line = (a, b, r, m, p) => { const d = b.clone().sub(a), x = new T.Mesh(cyl, m); x.position.copy(a).addScaledVector(d, .5); x.scale.set(r, d.length(), r); x.quaternion.setFromUnitVectors(V3(0, 1, 0), d.normalize()); x.castShadow = true; p.add(x); return x; };
  for (const k of STRUCT.core) { const sh = new T.Shape(); sh.absarc(k.cx, k.cy, k.r, 0, 2 * Math.PI); const h = new T.Path(); h.absarc(k.cx, k.cy, k.r - k.t, 0, 2 * Math.PI, true); sh.holes.push(h); const m = mesh(new T.ExtrudeGeometry(sh, { depth: k.z1 - k.z0, bevelEnabled: false, curveSegments: 40 }), M.core, bones); m.rotation.x = -Math.PI / 2; m.position.y = k.z0; }
  { const all = (l, m) => { const x = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 10), m, l.length), o = new T.Object3D(); l.forEach((e, i) => { const a = V3(e.a[0], e.a[2], -e.a[1]), d = V3(e.b[0], e.b[2], -e.b[1]).sub(a), n = d.length(); o.position.copy(a).addScaledVector(d, .5); o.scale.set(e.r, n, e.r); o.quaternion.setFromUnitVectors(V3(0, 1, 0), d.normalize()); o.updateMatrix(); x.setMatrixAt(i, o.matrix); }); x.castShadow = x.receiveShadow = true; bones.add(x); return x; };
    all(STRUCT.columns.flatMap(c => c.segs), M.steel); api0.posts = all(STRUCT.posts.flatMap(c => c.segs), M.post); all(STRUCT.braces, M.brace); if (STRUCT.dampers) all(STRUCT.dampers.map(d => ({ ...d, r: d.r * 1.6 })), M.damp); }

  // ---------- город: условные кварталы, река, снег ----------
  const patch = (m, body) => { m.onBeforeCompile = s => { s.uniforms.night = U.night; s.uniforms.winter = U.winter; s.uniforms.sunv = U.sun;
    s.vertexShader = 'varying vec3 wP,wN;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      vec4 k4=vec4(transformed,1.);vec3 n3=objectNormal;
      #ifdef USE_INSTANCING
      k4=instanceMatrix*k4;n3=mat3(instanceMatrix)*(n3/vec3(dot(instanceMatrix[0],instanceMatrix[0]),dot(instanceMatrix[1],instanceMatrix[1]),dot(instanceMatrix[2],instanceMatrix[2])));
      #endif
      wP=(modelMatrix*k4).xyz;wN=normalize(mat3(modelMatrix)*n3);`);
    s.fragmentShader = `varying vec3 wP,wN;uniform float night,winter;uniform vec3 sunv;
      float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
      float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}\n` + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n' + body[0]).replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + (body[1] || '')); }; return m; };
  const winDef = `float up=step(.7,wN.y);float ax=abs(wN.x)>abs(wN.z)?wP.z:wP.x;vec2 wq=vec2(ax/3.4,wP.y/3.3);vec2 wf=fract(wq);float df=fwidth(wq.y)*1.5;float wn_=(1.-up)*smoothstep(.16,.2,wf.x)*smoothstep(.84,.8,wf.x)*smoothstep(.24,.3,wf.y)*smoothstep(.86,.8,wf.y)*step(3.,wP.y)*(1.-smoothstep(.5,1.4,df));`;
  const cityM = patch(std('#ffffff'), [winDef + `diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.10,.14,.18),wn_*.8);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.86,.90,.95),up*winter*.95);`,
    winDef.replace(/float up/, 'float up').length ? `totalEmissiveRadiance+=wn_*step(.60,h1(floor(wq)+floor(wN.xz*3.)))*night*vec3(1.,.66,.34)*.85;` : '']);
  const city = new T.Group(); scene.add(city);
  const blocks = [], greens = [], trees = [], PITCH = 330, pal = ['#c9bda8', '#d9d2c4', '#b48a6a', '#8f9aa3', '#cfc6b8', '#a7a39b', '#e2dccf'].map(lin);
  const river = x => 825 + 60 * Math.sin(x / 330) + 25 * Math.sin(x / 140 + 1);      // река к югу
  const LOT = PITCH - 38, NB = Math.ceil(1500 / PITCH);                                    // лот 310 м: улица, тротуар, застройка
  for (let i = -NB; i <= NB; i++) for (let j = -NB; j <= NB; j++) { const x = i * PITCH, z = j * PITCH, D = Math.hypot(x, z);
    if (!i && !j) { for (let k = 0; k < 230; k++) { const a = rnd() * 2 * Math.PI, r = 78 + 125 * rnd(), px = r * Math.cos(a), pz = r * Math.sin(a), out = Math.max(Math.abs(px), Math.abs(pz)); if (out < 64 || out > 143 || (px > 0 && pz > 0 && Math.abs(px - pz) < 22) || Math.abs(pz) < 5) continue; trees.push([px, pz]); } continue; }   // парк вокруг башни, ось входа свободна
    for (let k = -140; k <= 140; k += 20) for (const s of [-1, 1]) trees.push([x + k, z + s * (LOT / 2 + 2)], [x + s * (LOT / 2 + 2), z + k]);
    if (D > 1650 || Math.abs(z - river(x)) < 120) continue;
    if (rnd() < .16) { greens.push([x, z]); for (let k = 0; k < 110; k++) trees.push([x + (rnd() - .5) * 280, z + (rnd() - .5) * 280]); continue; }
    const tall = Math.max(0, 1 - D / 1500), n = 4 + (rnd() * 3 | 0);
    for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) { const s = LOT / n, cx = x - LOT / 2 + s * (a + .5), cz = z - LOT / 2 + s * (b + .5); if (rnd() < .3) { for (let k = 0; k < 7; k++) trees.push([cx + (rnd() - .5) * s * .9, cz + (rnd() - .5) * s * .9]); continue; }
      const w = s * (.45 + rnd() * .27), d = s * (.45 + rnd() * .27), h = Math.min(x > 0 && z > 0 && D < 700 ? 20 : 110, 13 + Math.pow(rnd(), 2.8) * (26 + 110 * tall)), c = pal[rnd() * pal.length | 0].clone().multiplyScalar(.62 + rnd() * .34);
      blocks.push([cx, h / 2, cz, w, h, d, 0, c]); if (h > 45 && rnd() < .7) blocks.push([cx, h + 2.5, cz, w * .5, 5, d * .5, 0, c]); } }
  inst(box, cityM, blocks, city);
  const gm = patch(std('#8b8576', { roughness: .95 }), [`vec2 g=abs(fract(wP.xz/${PITCH}.+.5)-.5)*${PITCH}.;float rd=${PITCH / 2}.-max(g.x,g.y);float D=length(wP.xz);
    float inC=1.-smoothstep(1700.,1800.,D),park=1.-step(150.,max(abs(wP.x),abs(wP.z))),road=(1.-smoothstep(11.,12.5,rd))*inC,walk=(1.-smoothstep(15.5,16.5,rd))*inC;
    vec3 land=mix(vec3(.17,.20,.08),vec3(.27,.25,.13),n2(wP.xz*.02)),snow=vec3(.80,.85,.92)*(.90+.1*n2(wP.xz*.05));
    vec3 lot=mix(vec3(.30,.31,.17),vec3(.17,.25,.09),max(park,step(.5,n2(wP.xz*.03))));land=mix(land,lot,inC);vec3 c=mix(land,snow,winter);c=mix(c,mix(vec3(.34,.32,.29),vec3(.60,.63,.67),winter),walk);c=mix(c,mix(vec3(.075,.078,.085),vec3(.16,.17,.19),winter),road);
    float dash=step(.55,fract((g.x>g.y?wP.z:wP.x)/9.))*(1.-smoothstep(.2,.5,rd))*inC;c=mix(c,vec3(.7),dash*.6);diffuseColor.rgb=c;`,
    `float lm=pow(max(0.,1.-length(vec2(rd-10.,(fract((g.x>g.y?wP.z:wP.x)/26.)-.5)*26.))/13.),2.);totalEmissiveRadiance+=night*inC*lm*vec3(1.,.58,.25)*.55*step(rd,24.);`]);
  const gr = mesh(new T.CircleGeometry(5200, 96), gm, scene, { cast: false }); gr.rotation.x = -Math.PI / 2; gr.position.y = -.05;
  { const v = [], ix = []; for (let i = 0; i <= 160; i++) { const x = -3600 + i * 45, z = river(x); v.push(x, .12, z - 62, x, .12, z + 62); if (i) { const k = i * 2; ix.push(k - 2, k - 1, k, k, k - 1, k + 1); } } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(v, 3)); g.setIndex(ix); g.computeVertexNormals(); mesh(g, M.water, scene, { cast: false });
    for (const x of [-PITCH * 1.5, PITCH * 1.5]) { const z = river(x); mesh(box, M.stone, scene, { at: [x, 3.2, z] }).scale.set(22, 1.6, 170); for (const s of [-40, 0, 40]) mesh(box, M.stone, scene, { at: [x, 1.2, z + s] }).scale.set(16, 3, 3); } }
  // деревья: ствол и крона двух видов
  const cone = new T.ConeGeometry(1, 1, 7), ball = new T.IcosahedronGeometry(1, 1);
  const plant = (list, pine, p) => { inst(cyl, M.bark, list.map(([x, z, s = 1, y = 0]) => [x, y + 1.6 * s, z, .16 * s, 3.2 * s, .16 * s]), p, false); if (pine) { inst(cone, M.pine, list.flatMap(([x, z, s = 1, y = 0], i) => [0, 1, 2].map(k => [x, y + (3 + k * 2.1) * s, z, (2.5 - k * .65) * s, 3.6 * s, (2.5 - k * .65) * s, i + k])), p); } else return inst(ball, M.leaf, list.map(([x, z, s = 1, y = 0], i) => [x, y + 4.8 * s, z, 2.2 * s, 2.7 * s, 2.2 * s, i]), p); };
  const cityTrees = trees.map((t, i) => [t[0], t[1], .9 + (i * 37 % 10) / 14]); plant(cityTrees.filter((_, i) => i % 2), true, city); const leafy = [plant(cityTrees.filter((_, i) => !(i % 2)), false, city)];
  const api = { T, M, U, G, scene, cam, ren, mesh, inst, line, plant, leafy, lin, rnd, box, cyl, cone, ball, bones, tower, city, facade, std, patch, V3, CP, SKY };
  Object.assign(api, api0); api.extra = new T.Group(); scene.add(api.extra); buildExtras(api);

  // ---------- свет ----------
  const key = new T.DirectionalLight(0xffffff, 3), hemi = new T.HemisphereLight(0xffffff, 0x888888, 1), fill = new T.DirectionalLight(0xaecbff, .25);
  key.castShadow = true; key.shadow.mapSize.set(coarse ? 2048 : 4096, coarse ? 2048 : 4096); key.shadow.bias = -.0006; key.shadow.normalBias = .6; const sc = key.shadow.camera; sc.left = sc.bottom = -760; sc.right = sc.top = 760; sc.near = 50; sc.far = 3400; scene.add(key, key.target, hemi, fill); fill.position.set(-1, .6, -1); scene.fog = new T.FogExp2(0xffffff, .000155);
  const mix = (a, b, t) => a + (b - a) * Math.min(1, Math.max(0, t));
  api.light = (dec, hour) => { api.sunArg = [dec, hour]; const L = G.lat * Math.PI / 180, H = (hour - 12) * Math.PI / 12, d = dec * Math.PI / 180;
    const y = Math.sin(L) * Math.sin(d) + Math.cos(L) * Math.cos(d) * Math.cos(H), x = -Math.cos(d) * Math.sin(H), n = Math.cos(L) * Math.sin(d) - Math.sin(L) * Math.cos(d) * Math.cos(H);
    const s = V3(x, y, -n); U.sun.value.copy(s); const day = mix(0, 1, (y + .10) / .26), low = 1 - mix(0, 1, (y - .02) / .4); U.night.value = 1 - mix(0, 1, (y + .12) / .16);
    const c = new T.Color(1, mix(.95, .56, low), mix(.86, .28, low)); key.color.copy(c); key.intensity = 3.3 * mix(0, 1, (y + .01) / .12); key.position.copy(s).multiplyScalar(1700); if (api.focus) key.target.position.set(...api.focus); else key.target.position.set(0, 60, -120 * (y < .5 ? 1 : .3)); key.position.add(key.target.position); key.target.updateMatrixWorld();
    hemi.color.setRGB(mix(.075, .62, day), mix(.085, .74, day), mix(.125, .95, day)); hemi.groundColor.setRGB(mix(.05, .42, day), mix(.04, .40, day), mix(.04, .38, day)); hemi.intensity = mix(.55, .62, day) * (api.inside ? 2.1 : 1); fill.intensity = .25 * day;
    const tw = low * mix(0, 1, (y + .2) / .22); U.haze.value.setRGB(mix(mix(.035, .60, day), .72, tw * .55), mix(mix(.045, .71, day), .50, tw * .55), mix(mix(.085, .84, day), .46, tw * .55)); scene.fog.color.copy(U.haze.value);
    ren.toneMappingExposure = mix(1.25, .74, day); if (api.onLight) api.onLight(U.night.value); ren.shadowMap.needsUpdate = true; api.draw(); return { alt: Math.asin(y) * 180 / Math.PI, az: (Math.atan2(x, n) * 180 / Math.PI + 360) % 360 }; };
  api.season = w => { U.winter.value = w; M.leaf.color.copy(lin(w ? '#8b8378' : '#54733a')); M.water.color.copy(lin(w ? '#c3d3de' : '#4b8096')); M.water.roughness = w ? .55 : .1; for (const l of leafy) l.visible = true; if (api.onSeason) api.onSeason(w); ren.shadowMap.needsUpdate = true; api.draw(); };

  // ---------- камера: свои жесты, чтобы страница прокручивалась на телефоне ----------
  const S = { a: .6, p: .12, d: 900, t: V3(0, 190, 0), fov: 34 }, goal = { ...S, t: S.t.clone() }; let raf = 0, moving = false, spin = 0;
  const place = () => { cam.fov = S.fov; cam.position.set(S.t.x + S.d * Math.cos(S.p) * Math.sin(S.a), S.t.y + S.d * Math.sin(S.p), S.t.z + S.d * Math.cos(S.p) * Math.cos(S.a)); if (S.d > 60 && cam.position.y < 2) cam.position.y = 2; cam.lookAt(S.t); cam.near = S.d < 60 ? .15 : 2; cam.updateProjectionMatrix(); };
  const frame = () => { raf = 0; if (spin) goal.a += spin; let e = 0; for (const k of ['a', 'p', 'd', 'fov']) { const x = goal[k] - S[k]; S[k] += x * .12; e += Math.abs(x) / (k === 'd' ? 300 : k === 'fov' ? 30 : 1); } e += goal.t.distanceTo(S.t) / 300; S.t.lerp(goal.t, .12); place(); sky.position.copy(cam.position); ren.render(scene, cam); if (onFrame) onFrame(api); if (e > .0006 || spin) raf = requestAnimationFrame(frame); };
  api.draw = () => { if (!raf) raf = requestAnimationFrame(frame); }; api.S = S; api.goal = goal;
  const still = matchMedia('(prefers-reduced-motion:reduce)').matches;
  api.go = (v, now) => { for (const k of ['p', 'd', 'fov']) if (v[k] !== undefined) goal[k] = v[k]; if (v.a !== undefined) { const t = 2 * Math.PI; goal.a = S.a + ((v.a - S.a + Math.PI) % t + t) % t - Math.PI; } if (v.t) goal.t.set(...v.t); if (now || still) { Object.assign(S, { a: goal.a, p: goal.p, d: goal.d, fov: goal.fov }); S.t.copy(goal.t); } api.draw(); };
  api.spin = v => { spin = still ? 0 : v; api.draw(); };
  api.zoom = k => { if (api.inside) goal.fov = Math.min(85, Math.max(28, goal.fov * k)); else goal.d = Math.min(2600, Math.max(45, goal.d * k)); api.draw(); };
  const pts = new Map(); let pinch = 0;
  canvas.addEventListener('pointerdown', e => { pts.set(e.pointerId, [e.clientX, e.clientY]); if (e.pointerType === 'mouse') canvas.setPointerCapture(e.pointerId); api.spin(0); if (api.onTouch) api.onTouch(); });
  canvas.addEventListener('pointermove', e => { const o = pts.get(e.pointerId); if (!o) return; const dx = e.clientX - o[0], dy = e.clientY - o[1]; pts.set(e.pointerId, [e.clientX, e.clientY]); if (pts.size > 1) { const [a, b] = [...pts.values()], q = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) api.zoom(pinch / q); pinch = q; return; } const k = api.inside ? .0025 : .005; goal.a -= dx * k * (api.inside ? -1 : 1); goal.p = Math.min(1.45, Math.max(api.inside ? -.9 : -.12, goal.p + dy * k * (api.inside ? -1 : 1))); api.draw(); });
  for (const n of ['pointerup', 'pointercancel', 'pointerleave']) canvas.addEventListener(n, e => { pts.delete(e.pointerId); pinch = 0; });
  canvas.addEventListener('wheel', e => { if (!e.ctrlKey && !canvas.matches(':focus')) return; e.preventDefault(); api.zoom(Math.exp(e.deltaY * .0012)); }, { passive: false });
  canvas.addEventListener('keydown', e => { const k = { ArrowLeft: () => goal.a -= .12, ArrowRight: () => goal.a += .12, ArrowUp: () => goal.p = Math.min(1.45, goal.p + .08), ArrowDown: () => goal.p = Math.max(-.12, goal.p - .08), '+': () => api.zoom(.85), '-': () => api.zoom(1.18) }[e.key]; if (k) { e.preventDefault(); k(); api.draw(); } });
  api.size = () => { const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return; ren.setPixelRatio(Math.min(devicePixelRatio || 1, coarse ? 1.6 : 2)); ren.setSize(w, h, false); cam.aspect = w / h; api.draw(); };
  const roCanvas = new ResizeObserver(api.size); roCanvas.observe(canvas);
  // ---------- слои ----------
  api.state = { facade: true, bones: false };
  api.layers = (f, b) => { tower.visible = !!f; bones.visible = !!b; facade.castShadow = !!f; ren.shadowMap.needsUpdate = true; api.draw(); };
  api.build = z => { cut.constant = z; ren.shadowMap.needsUpdate = true; api.draw(); };
  api.slice = on => { side.normal.set(0, 0, -1); side.constant = on ? .01 : 1e4; api.draw(); };
  api.setInside = (on, c) => { api.inside = !!on; U.inside.value = on ? 1 : 0; const w = on ? 55 : 760; sc.left = sc.bottom = -w; sc.right = sc.top = w; sc.updateProjectionMatrix(); api.focus = on ? c : null; facade.castShadow = !on && api.tower.visible; if (on) { tower.visible = bones.visible = true; } M.steel.color.copy(lin(on ? '#cfc8bb' : '#3f6f96')); M.core.color.copy(lin(on ? '#d9cdb8' : '#8d9298')); M.brace.color.copy(lin(on ? '#dfe3e5' : '#c4582c')); if (api.sunArg) api.light(...api.sunArg); };
  // встать в точку и смотреть: угол места, радиус, высота глаз, куда (градусы от востока), наклон
  api.stand = (deg, r, y, head, pitch = 0, fov = 68, now) => { const D = G.D, h = head * D, d = .5, cp = Math.cos(pitch), x = r * Math.cos(deg * D), z = -r * Math.sin(deg * D); api.setInside(1, [x, y, z]); api.go({ a: Math.atan2(-Math.cos(h), Math.sin(h)), p: -pitch, d, fov, t: [x + cp * Math.cos(h) * d, y + Math.sin(pitch) * d, z - cp * Math.sin(h) * d] }, now); };
  api.uses = on => { U.mode.value = on ? 1 : 0; lattice.visible = !on; api.draw(); };
  bones.visible = false; api.size(); return api;
}
