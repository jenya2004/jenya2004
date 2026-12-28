"""Общие инструменты: быстрые сетки из numpy, процедурные материалы, свет, камера. Метры, z вверх."""
import bpy, math, json, os, numpy as np
D = math.pi / 180
WORK = os.environ.get('RENDER_WORK', '/tmp/claude-0/s/084188723586/scratchpad/render')
rng = np.random.default_rng

# ---------- сетка ----------
class MB:
    """Копилка граней. Атрибуты граней: rnd (случайное число детали), col (цвет), emi (свечение)."""
    def __init__(s): s.v, s.f, s.m, s.a, s.c, s.e, s.uv, s.n = [], [], [], [], [], [], [], 0
    def quads(s, P, mat, rnd=0., col=(.8, .8, .8), emi=(0, 0, 0), uv=None):
        """P: (N,4,3)"""
        P = np.asarray(P, np.float32).reshape(-1, 4, 3); k = len(P)
        if not k: return s
        s.v.append(P.reshape(-1, 3)); s.f.append(np.arange(k * 4).reshape(-1, 4) + s.n); s.n += k * 4
        s.m.append(np.broadcast_to(np.asarray(mat, np.int32), (k,))); s.a.append(np.broadcast_to(np.asarray(rnd, np.float32), (k,)))
        s.c.append(np.broadcast_to(np.asarray(col, np.float32), (k, 3))); s.e.append(np.broadcast_to(np.asarray(emi, np.float32), (k, 3)))
        s.uv.append(np.broadcast_to(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32) if uv is None else np.asarray(uv, np.float32), (k, 4, 2)).reshape(-1, 2)); return s
    def box(s, c, size, rot=0., mat=0, bev=0., **k):
        """Коробки с фаской: c (N,3) центр, size (N,3), rot угол вокруг z"""
        c = np.atleast_2d(np.asarray(c, float)); n = len(c); h = np.broadcast_to(np.asarray(size, float), (n, 3)) / 2; r = np.broadcast_to(np.asarray(rot, float), (n,)); b = np.minimum(bev, h.min(1) * .45)
        ax = np.stack([np.cos(r), np.sin(r), 0 * r], 1); ay = np.stack([-np.sin(r), np.cos(r), 0 * r], 1); az = np.tile([0., 0, 1], (n, 1)); A = [ax, ay, az]; o = []
        for i in range(3):
            j, l = (i + 1) % 3, (i + 2) % 3
            for sg in (1, -1):
                q = []
                for (x, y) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    if sg < 0: x = -x
                    q.append(c + A[i] * (sg * h[:, i])[:, None] + A[j] * (x * (h[:, j] - b))[:, None] + A[l] * (y * (h[:, l] - b))[:, None])
                o.append(np.stack(q, 1))
        if bev > 0:
            for i in range(3):                                                         # 12 рёбер вдоль оси i
                j, l = (i + 1) % 3, (i + 2) % 3
                for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                    p = lambda t, a_, b_: c + A[i] * (t * (h[:, i] - b))[:, None] + A[j] * (x * (h[:, j] - a_))[:, None] + A[l] * (y * (h[:, l] - b_))[:, None]
                    q = [p(-1, 0, b), p(1, 0, b), p(1, b, 0), p(-1, b, 0)]; o.append(np.stack(q if x * y < 0 else q[::-1], 1))
        k = {a: (np.tile(np.asarray(v), (len(o),) + (1,) * (np.ndim(v) - 1)) if np.ndim(v) and np.shape(v)[0] == n and (np.ndim(v) == 2 or a == 'rnd') else v) for a, v in k.items()}
        m = np.tile(mat, len(o)) if np.ndim(mat) else mat; return s.quads(np.concatenate(o), m, **k)
    def tube(s, a, b, r, n=10, mat=0, cap=True, r2=None, **k):
        a, b = np.atleast_2d(np.asarray(a, float)), np.atleast_2d(np.asarray(b, float)); N = len(a); d = b - a; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; up = np.where(np.abs(d[:, 2:]) > .9, [[1., 0, 0]], [[0., 0, 1]])
        u = np.cross(up, d); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(d, u); r = np.broadcast_to(np.asarray(r, float), (N,))[:, None]; r2 = r if r2 is None else np.broadcast_to(np.asarray(r2, float), (N,))[:, None]; t = np.arange(n + 1) / n * 2 * math.pi; o = []
        for i in range(n):
            e0, e1 = u * math.cos(t[i]) + w * math.sin(t[i]), u * math.cos(t[i + 1]) + w * math.sin(t[i + 1]); o.append(np.stack([a + e0 * r, a + e1 * r, b + e1 * r2, b + e0 * r2], 1))
            if cap and i % 2 == 0:
                e2 = u * math.cos(t[(i + 2) % n]) + w * math.sin(t[(i + 2) % n]); o.append(np.stack([b, b + e0 * r2, b + e1 * r2, b + e2 * r2], 1)); o.append(np.stack([a, a + e2 * r, a + e1 * r, a + e0 * r], 1))
        k = {q: (np.tile(np.asarray(v), (len(o),) + (1,) * (np.ndim(v) - 1)) if np.ndim(v) and np.shape(v)[0] == N and (np.ndim(v) == 2 or q == 'rnd') else v) for q, v in k.items()}
        return s.quads(np.concatenate(o), mat, **k)
    def strip(s, A, B, mat=0, close=False, vlen=None, **k):
        """Лента между кривыми A и B (N,3); uv в метрах"""
        A, B = np.asarray(A, float), np.asarray(B, float)
        if close: A, B = np.vstack([A, A[:1]]), np.vstack([B, B[:1]])
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((A + B) / 2, axis=0), axis=1))]); W = np.linalg.norm(B - A, axis=1); z = 0 * L
        uv = np.stack([np.stack([L[:-1], z[:-1]], 1), np.stack([L[1:], z[1:]], 1), np.stack([L[1:], W[1:]], 1), np.stack([L[:-1], W[:-1]], 1)], 1)
        return s.quads(np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1), mat, uv=uv, **k)
    def obj(s, name, mats, smooth=0, link=True, weld=False):
        V, F = np.concatenate(s.v), np.concatenate(s.f); M = np.concatenate(s.m)
        return mesh_obj(name, V, F, mats, M, dict(rnd=np.concatenate(s.a), col=np.concatenate(s.c), emi=np.concatenate(s.e)), np.concatenate(s.uv), smooth, link, weld)

def mesh_obj(name, V, F, mats, M=None, attrs={}, uv=None, smooth=0, link=True, weld=False):
    me = bpy.data.meshes.new(name); F = np.asarray(F, np.int32); k = F.shape[1]; n = len(F)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, np.float32).ravel()); me.loops.add(n * k); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32) * k)
    for m in mats: me.materials.append(m)
    if M is not None: me.polygons.foreach_set('material_index', np.asarray(M, np.int32))
    for a, v in attrs.items():
        v = np.asarray(v, np.float32); dom = 'FACE' if len(v) == n else 'POINT'; t = me.attributes.new(a, 'FLOAT' if v.ndim == 1 else 'FLOAT_COLOR', dom)
        t.data.foreach_set('value' if v.ndim == 1 else 'color', v.ravel() if v.ndim == 1 else np.concatenate([v, np.ones((len(v), 1), np.float32)], 1).ravel())
    if uv is not None: me.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.full(n, bool(smooth))); me.update(calc_edges=True)
    if weld or smooth:
        import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); b.to_mesh(me); b.free()
        if smooth and smooth < 180: me.set_sharp_from_angle(angle=smooth * D)
    if not link: return me
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def put(me, at, rot=0., sc=1., name='i'):
    o = bpy.data.objects.new(name, me); o.location = at; o.rotation_euler = (0, 0, rot) if np.isscalar(rot) else rot; o.scale = (sc,) * 3 if np.isscalar(sc) else sc; bpy.context.scene.collection.objects.link(o); return o
def scatter(me, P, rot, sc, name='s'):
    """Много копий одной сетки: экземпляры на гранях невидимого родителя"""
    P = np.asarray(P, float); n = len(P)
    if not n: return
    r, k = np.broadcast_to(rot, (n,)), np.broadcast_to(sc, (n,)) / 2; a = np.stack([np.cos(r), np.sin(r), 0 * r], 1) * k[:, None]; b = np.stack([-np.sin(r), np.cos(r), 0 * r], 1) * k[:, None]
    m = MB().quads(np.stack([P - a - b, P + a - b, P + a + b, P - a + b], 1), 0); par = m.obj(name, []); ch = put(me, (0, 0, 0), name=name + '_c'); ch.parent = par; par.instance_type = 'FACES'; par.use_instance_faces_scale = True; par.show_instancer_for_render = False; return par

# ---------- материалы ----------
class T:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True; s.t = s.mat.node_tree; s.t.nodes.clear(); s.o = s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s, kind, *inp, out=0, **p):
        q = s.t.nodes.new('ShaderNode' + kind); sock = {k: v for k, v in p.items() if k[0] == '_'}
        for k, v in p.items():
            if k[0] != '_': setattr(q, k, v)
        for i, v in list(enumerate(inp)) + [(k[1:].replace('_', ' '), v) for k, v in sock.items()]:
            if v is None: continue
            x = q.inputs[i]
            if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, x)
            else:
                if hasattr(x.default_value, '__len__') and not np.isscalar(v): v = tuple(v) + ((1.,) if len(x.default_value) == 4 and len(v) == 3 else ())
                x.default_value = v
        return q.outputs[out]
    def m(s, op, *a, clamp=False): return s.n('Math', *a, operation=op, use_clamp=clamp)
    def vm(s, op, *a, out=0): return s.n('VectorMath', *a, operation=op, out=out)
    def scale(s, v, k): q = s.t.nodes.new('ShaderNodeVectorMath'); q.operation = 'SCALE'; s.t.links.new(v, q.inputs[0]); s.t.links.new(k, q.inputs[3]) if isinstance(k, bpy.types.NodeSocket) else setattr(q.inputs[3], 'default_value', k); return q.outputs[0]
    def mix(s, f, a, b):
        q = s.t.nodes.new('ShaderNodeMix'); q.data_type = 'RGBA'
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, q.inputs[i])
            else: q.inputs[i].default_value = v if i == 0 else tuple(v)[:3] + (1,)
        return q.outputs[2]
    def ramp(s, x, lo, hi, a=0., b=1., smooth=True): return s.n('MapRange', x, lo, hi, a, b, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
    def attr(s, name, out=0): return s.n('Attribute', attribute_name=name, out=out)                       # 0 цвет, 2 число
    def pos(s): return s.n('NewGeometry')
    def obj(s): return s.n('TexCoord', out=3)
    def noise(s, scale, detail=4., rough=.55, vec=None, out=0): return s.n('TexNoise', _Vector=vec or s.pos(), _Scale=scale, _Detail=detail, _Roughness=rough, out=out)
    def bump(s, h, dist, strength=1., normal=None): return s.n('Bump', _Strength=strength, _Distance=dist, _Height=h, _Normal=normal)
    def bsdf(s, col, rough=.5, metal=0., normal=None, spec=.5, emi=None, emis=0., **k): return s.n('BsdfPrincipled', _Base_Color=col, _Roughness=rough, _Metallic=metal, _Normal=normal, _Specular_IOR_Level=spec, _Emission_Color=emi, _Emission_Strength=emis, **k)
    def out(s, sh, nosample=True): s.t.links.new(sh, s.o.inputs[0]); s.mat.cycles.emission_sampling = 'NONE' if nosample else 'AUTO'; return s.mat
def rgb(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))

def m_plain(name, col, rough=.5, metal=0., var=.12, scale=1.2, bump=0., attr=False, dirt=0., spec=.5, streak=0.):
    """Крашеная или каменная поверхность: пятна цвета и блеска, пыль, потёки"""
    t = T(name); c = t.attr('col') if attr else tuple(col); n = t.noise(scale, 6); f = t.ramp(n, .3, .7, 1 - var, 1 + var * .6); c = t.n('Mix', data_type='RGBA', blend_type='MULTIPLY', out=2, **{}) if False else t.vm('MULTIPLY', c, t.n('CombineXYZ', f, f, f))
    if dirt: g = t.noise(scale * 7, 5); c = t.mix(t.ramp(g, .52, .8, 0, dirt), c, (.10, .085, .07))
    if streak: g = t.n('TexNoise', _Vector=t.vm('MULTIPLY', t.pos(), (2.2, 2.2, .06)), _Scale=1., _Detail=4.); c = t.mix(t.ramp(g, .5, .75, 0, streak), c, (.12, .11, .10))
    r = t.ramp(t.noise(scale * 3.1, 4), .25, .75, max(.02, rough * .8), min(1, rough * 1.2)); nm = t.bump(t.noise(scale * 14, 5), bump) if bump else None
    return t.out(t.bsdf(c, r, metal, nm, spec))
def m_metal(name, col, rough=.35, aniso=0., var=.08, wave=.002, metal=1.):
    """Металл фасада: лёгкая волна листа, разнотон партий, разный блеск"""
    t = T(name); r = t.attr('rnd', 2); f = t.m('ADD', t.m('MULTIPLY', t.m('SUBTRACT', r, .5), var * 2), 1.); c = t.vm('MULTIPLY', tuple(col), t.n('CombineXYZ', f, f, f)); g = t.n('TexNoise', _Vector=t.vm('MULTIPLY', t.pos(), (1.3, 1.3, .25)), _Scale=1., _Detail=5.)
    c = t.mix(t.ramp(g, .5, .8, 0, .22), c, (.20, .18, .16)); ro = t.m('ADD', t.ramp(t.noise(2.3, 5), .3, .7, -.05, .07), t.m('ADD', rough, t.m('MULTIPLY', t.m('SUBTRACT', r, .5), .08)))
    return t.out(t.bsdf(c, ro, metal, t.bump(t.noise(1.1, 2), wave, 1.)))
def m_glass(name, r0=.13, tint=(.62, .70, .67), refl=(.96, .99, 1.), warp=.006, pillow=.010, rough=.0, dust=.05):
    """Стеклопакет без преломления: пропускание, отражение по Френелю, линза пакета и свой наклон у каждого стекла"""
    t = T(name); g = t.n('NewGeometry', out=1); v = t.n('SeparateXYZ', t.n('UVMap')); vy = t.n('SeparateXYZ', t.n('UVMap'), out=1); tg = t.vm('NORMALIZE', t.vm('CROSS_PRODUCT', (0, 0, 1), g)); r = t.attr('rnd', 2)
    lens = t.vm('ADD', t.scale(tg, t.m('MULTIPLY', t.m('SUBTRACT', v, .5), pillow)), t.n('CombineXYZ', 0, 0, t.m('MULTIPLY', t.m('SUBTRACT', vy, .5), pillow * .7)))
    wn = t.n('TexWhiteNoise', noise_dimensions='1D', _W=r, out=1); lens = t.vm('ADD', lens, t.scale(t.vm('SUBTRACT', wn, (.5, .5, .5)), warp)); lens = t.vm('ADD', lens, t.scale(t.vm('SUBTRACT', t.noise(.55, 2, out=1), (.5, .5, .5)), warp * .9))
    N = t.vm('NORMALIZE', t.vm('ADD', g, lens)); fc = t.n('LayerWeight', .5, N, out=1); F = t.m('ADD', r0, t.m('MULTIPLY', t.m('POWER', fc, 5.), 1 - r0))
    gl = t.n('BsdfAnisotropic', tuple(refl), rough, _Normal=N) if hasattr(bpy.types, 'ShaderNodeBsdfAnisotropic') else t.n('BsdfGlossy', tuple(refl), rough, _Normal=N)
    s = t.n('MixShader', F, t.n('BsdfTransparent', tuple(tint)), gl)
    if dust: s = t.n('MixShader', t.ramp(t.n('TexNoise', _Vector=t.vm('MULTIPLY', t.pos(), (1.2, 1.2, .2)), _Scale=1., _Detail=6.), .45, .8, dust * .15, dust), s, t.n('BsdfDiffuse', (.55, .52, .47)))
    return t.out(s)
def m_clear(name, tint=(.93, .96, .94), r0=.05): return m_glass(name, r0, tint, warp=.002, pillow=.0, dust=.012)
def m_emit(name, sample=False, k=1.): t = T(name); return t.out(t.n('Emission', t.attr('emi'), k), not sample)
def m_room(name='room'):
    """Комната за стеклом: цвет и свечение берутся из атрибутов грани, свет гуще у потолка"""
    t = T(name); n = t.ramp(t.noise(2.1, 3), .3, .7, .85, 1.1); return t.out(t.bsdf(t.vm('MULTIPLY', t.attr('col'), t.n('CombineXYZ', n, n, n)), .55, emi=t.attr('emi'), emis=1.))
def m_wood(name, col=(.33, .17, .075), rough=.38, axis=0, board=.14, scale=1.):
    """Доски: волокно вдоль, свой тон у каждой доски, шов"""
    t = T(name); p = t.vm('MULTIPLY', t.obj(), (scale,) * 3); x = t.n('SeparateXYZ', p, out=axis); y = t.n('SeparateXYZ', p, out=1 - axis); z = t.n('SeparateXYZ', p, out=2); b = t.m('FLOOR', t.m('DIVIDE', t.m('ADD', y, t.m('MULTIPLY', z, .37)), board)); wn = t.n('TexWhiteNoise', noise_dimensions='1D', _W=b)
    q = t.n('CombineXYZ', t.m('ADD', t.m('MULTIPLY', x, 1.3), t.m('MULTIPLY', wn, 37.)), t.m('MULTIPLY', y, 26.), t.m('MULTIPLY', z, 26.)); g = t.n('TexNoise', _Vector=q, _Scale=1., _Detail=7., _Distortion=.7)
    c = t.mix(t.ramp(g, .3, .72), tuple(np.array(col) * 1.25), tuple(np.array(col) * .5)); f = t.m('ADD', .78, t.m('MULTIPLY', wn, .45)); c = t.vm('MULTIPLY', c, t.n('CombineXYZ', f, f, f)); fr = t.m('FRACT', t.m('DIVIDE', t.m('ADD', y, t.m('MULTIPLY', z, .37)), board)); gap = t.m('LESS_THAN', t.m('ABSOLUTE', t.m('SUBTRACT', fr, .5)), .5 - .004 / board)
    c = t.mix(gap, (.02, .012, .008), c); return t.out(t.bsdf(c, t.ramp(g, .3, .7, rough * .85, rough * 1.25), 0, t.bump(t.m('ADD', t.m('MULTIPLY', g, .15), gap), .0015)))
def m_stone(name, col=(.62, .57, .49), tile=(1.2, .6), rough=.35, joint=.004, polar=None, var=.10, vein=.25, wet=0., dirt=.12, vertical=False):
    """Каменные плиты: свой тон у каждой, шов, прожилки, грязь у швов. polar=(cx,cy,r0): раскладка по кругу"""
    t = T(name); p = t.obj(); x, y, z = (t.n('SeparateXYZ', p, out=i) for i in range(3))
    if polar:
        dx, dy = t.m('SUBTRACT', x, polar[0]), t.m('SUBTRACT', y, polar[1]); a = t.m('ARCTAN2', dy, dx); u = t.m('MULTIPLY', a, polar[2]); v = z if vertical else t.m('SQRT', t.m('ADD', t.m('MULTIPLY', dx, dx), t.m('MULTIPLY', dy, dy)))
    else: u, v = x, y
    V = t.m('DIVIDE', v, tile[1]); row = t.m('FLOOR', V); U = t.m('ADD', t.m('DIVIDE', u, tile[0]), t.m('MULTIPLY', row, .0 if vertical else .5)); fu, fv = t.m('FRACT', U), t.m('FRACT', V); wn = t.n('TexWhiteNoise', noise_dimensions='2D', _Vector=t.n('CombineXYZ', t.m('FLOOR', U), row, 0))
    ex = t.m('MULTIPLY', t.m('SUBTRACT', .5, t.m('ABSOLUTE', t.m('SUBTRACT', fu, .5))), tile[0]); ey = t.m('MULTIPLY', t.m('SUBTRACT', .5, t.m('ABSOLUTE', t.m('SUBTRACT', fv, .5))), tile[1]); d = t.m('MINIMUM', ex, ey); jt = t.ramp(d, joint * .5, joint * 1.6)
    q = t.vm('ADD', p, t.scale(t.n('TexWhiteNoise', noise_dimensions='1D', _W=wn, out=1), 40.)); g = t.n('TexNoise', _Vector=q, _Scale=2.2, _Detail=8., _Roughness=.62, _Distortion=1.2); g2 = t.n('TexNoise', _Vector=q, _Scale=38., _Detail=4.)
    c = t.mix(t.ramp(g, .42, .64, 0, vein), tuple(col), tuple(np.array(col) * .55)); c = t.mix(t.ramp(g2, .5, .72, 0, .30), c, tuple(np.minimum(1, np.array(col) * 1.35))); f = t.m('ADD', 1 - var, t.m('MULTIPLY', wn, var * 2)); c = t.vm('MULTIPLY', c, t.n('CombineXYZ', f, f, f))
    c = t.mix(t.m('MULTIPLY', t.ramp(d, .0, .07, 1, 0), dirt), c, (.12, .10, .08)); c = t.mix(t.ramp(t.noise(.35, 6), .5, .75, 0, dirt * 1.4), c, (.20, .17, .14)); c = t.mix(jt, (.09, .08, .07), c)
    r = t.m('ADD', t.ramp(t.noise(1.4, 6), .3, .7, rough * .7, rough * 1.35), t.m('MULTIPLY', t.m('SUBTRACT', 1., jt), .4)); h = t.m('ADD', t.m('MULTIPLY', jt, 1.), t.m('MULTIPLY', g2, .06))
    tilt = t.scale(t.vm('SUBTRACT', t.n('TexWhiteNoise', noise_dimensions='1D', _W=wn, out=1), (.5, .5, .5)), .006); N = t.vm('NORMALIZE', t.vm('ADD', t.bump(h, .003), tilt)); return t.out(t.bsdf(c, r, 0, N))
def m_leaf(name, col, col2, rough=.42, trans=.35):
    t = T(name); r = t.attr('rnd', 2); inst = t.n('ObjectInfo', out=5); c = t.mix(r, tuple(col), tuple(col2)); f = t.m('ADD', .75, t.m('MULTIPLY', inst, .5)); c = t.vm('MULTIPLY', c, t.n('CombineXYZ', f, f, t.m('MULTIPLY', f, .9))); a = t.bsdf(c, rough, spec=.4)
    return t.out(t.n('MixShader', trans, a, t.n('BsdfTranslucent', t.vm('MULTIPLY', c, (1.5, 1.7, .7)))))
def m_asphalt(name='asphalt', mark=True):
    """Дорога: uv в метрах (вдоль, поперёк), зерно, заплаты, колеи, разметка со стёртыми местами"""
    t = T(name); u, v = t.n('SeparateXYZ', t.n('UVMap')), t.n('SeparateXYZ', t.n('UVMap'), out=1); w = t.attr('rnd', 2); c = t.mix(t.ramp(t.noise(.08, 6), .35, .7), (.052, .052, .054), (.10, .098, .094)); c = t.mix(t.ramp(t.noise(60, 2), .4, .7, 0, .5), c, (.14, .135, .13))
    lane = t.m('ABSOLUTE', t.m('SUBTRACT', t.m('FRACT', t.m('DIVIDE', t.m('SUBTRACT', v, t.m('MULTIPLY', w, .5)), 3.5)), .5)); c = t.mix(t.ramp(lane, .12, .3, .28, 0), c, (.03, .03, .031))
    if mark:
        ln = t.m('GREATER_THAN', lane, .479); dash = t.m('LESS_THAN', t.m('FRACT', t.m('DIVIDE', u, 9.)), .36); mid = t.m('LESS_THAN', t.m('ABSOLUTE', t.m('SUBTRACT', v, t.m('MULTIPLY', w, .5))), .22); ins = t.m('LESS_THAN', t.m('ABSOLUTE', t.m('SUBTRACT', v, t.m('MULTIPLY', w, .5))), t.m('SUBTRACT', t.m('MULTIPLY', w, .5), .6))
        mk = t.m('MULTIPLY', t.m('MULTIPLY', ln, ins), t.m('MAXIMUM', dash, mid)); mk = t.m('MULTIPLY', mk, t.ramp(t.noise(3.5, 5), .3, .5, .25, .9)); c = t.mix(mk, c, (.62, .61, .57))
    return t.out(t.bsdf(c, t.ramp(t.noise(.5, 5), .3, .7, .62, .9), 0, t.bump(t.noise(90, 2), .004)))

# ---------- сцена ----------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.use_denoising = False; c.use_adaptive_sampling = True; c.max_bounces = 10; c.diffuse_bounces = 4; c.glossy_bounces = 5; c.transmission_bounces = 6; c.transparent_max_bounces = 24
    c.sample_clamp_indirect = 10; c.blur_glossy = .6; c.caustics_reflective = False; c.caustics_refractive = False; c.use_light_tree = True; c.seed = 7; s.render.use_persistent_data = False; s.render.threads_mode = 'FIXED'; s.render.threads = 4; return s
def sky(name, sun=1., size=.6):
    s = bpy.context.scene; J = json.load(open(f'{WORK}/sky/{name}.json')); w = s.world = bpy.data.worlds.new('w'); w.use_nodes = True; t = w.node_tree; e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f'{WORK}/sky/{name}.exr'); e.image.colorspace_settings.name = 'Linear Rec.709' if 'Linear Rec.709' in [i.identifier for i in e.image.colorspace_settings.bl_rna.properties['name'].enum_items] else e.image.colorspace_settings.name
    t.links.new(e.outputs[0], [n for n in t.nodes if n.type == 'BACKGROUND'][0].inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 2048
    E = np.array(J['sunE']) * sun; l = bpy.data.lights.new('sun', 'SUN'); l.energy = float(E.max()); l.color = tuple(E / E.max()); l.angle = size * D; o = bpy.data.objects.new('sun', l); from mathutils import Vector; o.rotation_euler = Vector(J['dir']).to_track_quat('Z', 'Y').to_euler(); s.collection.objects.link(o); J['obj'] = o; return J
def camera(at, to, lens=35, shift=True, res=(1920, 1280), up=0., dof=None, sx=0.):
    """Вертикали держим сдвигом объектива: камера смотрит горизонтально, кадр поднимает shift_y"""
    s = bpy.context.scene; c = bpy.data.cameras.new('cam'); o = s.camera = bpy.data.objects.new('cam', c); s.collection.objects.link(o); c.sensor_width = 36; c.sensor_fit = 'HORIZONTAL' if res[0] >= res[1] else 'VERTICAL'; c.sensor_height = 36; c.lens = lens; c.clip_start = .05; c.clip_end = 60000; o.location = at
    d = np.array(to, float) - np.array(at, float); h = math.hypot(d[0], d[1]); yaw = math.atan2(d[1], d[0]) - math.pi / 2; pitch = math.atan2(d[2], h); o.rotation_euler = (math.pi / 2 + (0 if shift else pitch), 0, yaw)
    if shift: c.shift_y = math.tan(pitch) * lens / 36
    c.shift_y += up; c.shift_x = sx
    if dof: c.dof.use_dof = True; c.dof.focus_distance, c.dof.aperture_fstop = dof
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100; return o
