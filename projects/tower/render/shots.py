"""Шесть кадров. python shots.py <1..6> <ширина> <выборок> [финал]  Результат: $RENDER_WORK/exr/<кадр>.exr + json, проявка в post.py
Перед этим: node export.js, python sky.py (см. run.sh)."""
import sys, time
from core import *; import tower as tw, city, life
from mathutils import Matrix
n, width, spp = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); final = len(sys.argv) > 4; t0 = time.time(); s = reset(); J = tw.load(); M = tw.mats(); g = rng(100 + n); FAR = 30000.
def finish(name, SK):
    for o in bpy.data.objects:
        if 'lamp' in o.name: o.visible_diffuse = o.visible_shadow = False                    # светильник виден глазу и в отражении, а свет комнаты считается отдельно
    vl = s.view_layers[0]; vl.use_pass_mist = True; vl.cycles.denoising_store_passes = True; s.world.mist_settings.start = 0; s.world.mist_settings.depth = FAR; s.world.mist_settings.falloff = 'LINEAR'; c = s.cycles; c.samples = spp; c.adaptive_threshold = .015 if final else .05; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.filter_width = 1.5; s.render.film_transparent = True
    if os.environ.get('CROP'): x0, y0, x1, y1 = map(float, os.environ['CROP'].split(',')); s.render.use_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x0, x1, 1 - y1, 1 - y0
    if os.environ.get('PICK'):                                                                # что лежит под точкой кадра: PICK=x,y;x,y
        from mathutils import Vector; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cam = s.camera; w, h = s.render.resolution_x, s.render.resolution_y; big = max(w, h)
        for pt in os.environ['PICK'].split(';'):
            x, y = map(float, pt.split(',')); d = Vector((((x - .5) * w / big + cam.data.shift_x) * 36 / cam.data.lens, ((.5 - y) * h / big + cam.data.shift_y) * 36 / cam.data.lens, -1)); d = (cam.matrix_world.to_3x3() @ d).normalized(); o = cam.location.copy(); print('точка', pt)
            for _ in range(12):
                ok, p, nn, fi, ob, _m = s.ray_cast(dg, o, d)
                if not ok: break
                me = ob.data; mt = me.materials[me.polygons[fi].material_index].name if me.materials else '-'; print('   ', ob.name, mt, [round(v, 2) for v in p]); o = p + d * .002
        sys.exit()
    os.makedirs(f'{WORK}/exr', exist_ok=True); im = s.render.image_settings
    if hasattr(im, 'media_type'): im.media_type = 'MULTI_LAYER_IMAGE'
    im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '32'; f = f'{WORK}/exr/{name}.exr'; s.render.filepath = f; cam = s.camera; bpy.context.view_layer.update(); t1 = time.time(); bpy.ops.render.render(write_still=True); t2 = time.time()
    json.dump(dict(far=FAR, sky={k: v for k, v in SK.items() if k != 'obj'}, cam=dict(at=list(cam.location), mat=[list(r) for r in cam.matrix_world], lens=cam.data.lens, sx=cam.data.shift_x, sy=cam.data.shift_y, fit='auto'), build=t1 - t0, render=t2 - t1, spp=spp), open(f[:-4] + '.json', 'w')); print(f'КАДР {name}: сборка {t1 - t0:.0f} с, рендер {t2 - t1:.0f} с', flush=True)
def res(a, b): return (width, round(width * b / a / 2) * 2) if a >= b else (round(width * a / b / 2) * 2, width)

if n == 1:                                                                                  # вся башня на закате, с дальней крыши на юго-западе, за башней Чаткал
    SK = sky('sunset'); cam, to = np.array([-880., -735., 150.]), np.array([20., -28., 222.]); camera(cam, to, 74, True, res(4, 5)); M['green'] = m_plain('green', (.10, .13, .04), .95, var=.4)
    city.build(cam, to, 32, 9000 if final else 6000, 650, lit=.30, lamp=1.1, clear=34)
    tw.facade(M, lamp=.9, night=.42); tw.bones(M); tw.cap(M); tw.podium(M, 1.2); tw.canopy(M); import place as pl; pl.setup(M); pl.site(M); finish('1', SK)
import place as pl
if n > 1: pl.setup(M)
if n == 2:                                                                                  # с улицы к главному входу, равноденствие, 8:30: высота солнца 27°
    SK = sky('morning8'); cam = np.array([51., -74.5, 1.72]); to = np.array([13., -9., 24.]); camera(cam, to, 24, True, res(3, 2))
    city.build(cam, to, 78, 2600, 420, lit=.10, lamp=.5, park_dir=-35)
    tw.facade(M, lamp=.5, night=.35, zr=(0, 150), detail=lambda P: P[:, 0, 2] < 75); tw.bones(M, (0, 60)); tw.podium(M, 1.3); tw.canopy(M); pl.site(M); pl.hall(M); tr = [life.tree(12., 10.5, 210 + i, .30, .10, 110000, 'platan', f'near{i}') for i in range(2)]; put(tr[0], (43., -75.9, .12), 1.1, 1., 'tree'); put(tr[1], (59.5, -80., .12), 2.6, 1., 'tree')   # платаны на стороне зрителя: ветви сверху и тень на дороге
    lib = life.people_lib(['walk', 'stand', 'walk', 'phone', 'walk', 'cup', 'stand', 'walk', 'stand', 'walk'], 14, 0); P = pl.extras_points('lathe', 0, (.05, .2)); P[:, 2] = .12; d = np.hypot(P[:, 0] - cam[0], P[:, 1] - cam[1]); P = P[d > 9]; a = np.arctan2(-P[:, 1], -P[:, 0]); r = np.where(g.random(len(P)) < .6, a + g.normal(0, .5, len(P)), g.uniform(0, 6.28, len(P))); life.place_people(lib, P, r)
    H = pl.extras_points('lathe', 0, (-.1, .02)); H[:, 2] = .13; life.place_people(lib, H, g.uniform(0, 6.28, len(H)), 2); finish('2', SK)
if n == 3:                                                                                  # борозда вблизи, 187–240 м, солнце низко с запада, кадр с дрона или люльки соседа
    SK = sky('evening'); a_ = -78.; cam = tw.W(a_, 62, 212.); to = tw.W(-114, 21, 208.); camera(cam, to, 45, True, res(3, 2)); city.build(cam, to, 60, 6000, 500, lit=.25, lamp=.8)
    tw.facade(M, lamp=1.1, night=.40, zr=(170, 260), detail=lambda P: np.abs(P[:, 0, 2] - 210) < 40); tw.bones(M, (170, 260)); finish('3', SK)
if n == 4:                                                                                  # Утренний зал, равноденствие, 9:45: солнце на оси −45°, высота 38°
    SK = sky('morning'); cam = tw.W(-104, 19.0, 1.70); to = tw.W(-38, 15.9, 9.); camera(cam, to, 20, True, res(4, 5)); city.build(cam, to, 100, 1500, 400, lit=.1, lamp=.4, park_dir=-45); tw.facade(M, lamp=.6, night=.3, zr=(0, 60), detail=lambda P: P[:, 0, 2] < 5); tw.bones(M, (0, 30)); tw.podium(M, 1.); tw.canopy(M); pl.site(M); pl.hall(M)
    lib = life.people_lib(['walk', 'stand', 'phone', 'walk', 'cup', 'stand', 'walk'], 14, 0); H = pl.extras_points('lathe', 0, (-.1, .02)); H[:, 2] = .13; H = H[np.hypot(H[:, 0] - cam[0], H[:, 1] - cam[1]) > 5]; life.place_people(lib, H, g.uniform(0, 6.28, len(H)), 2); O = pl.extras_points('lathe', 0, (.05, .2)); O[:, 2] = .12; life.place_people(lib, O, g.uniform(0, 6.28, len(O)), 3)
    sl = life.people_lib(['sit'], 4, 30); [put(sl[k], tw.W(q, 17.5, .13), (q) * D, 1., 'man') for k, q in enumerate((-78., -76.4, -62.))]; finish('4', SK)
if n == 5:                                                                                  # Полуденный сад, равноденствие, солнечный полдень, высота солнца 48,3°
    SK = sky('noon'); cam = tw.W(-126, 16.6, 144 + 1.62); to = tw.W(-78, 16.2, 147.6); camera(cam, to, 22, True, res(3, 2)); city.build(cam, to, 110, 8000, 500, lit=.05, lamp=.3); tw.facade(M, lamp=.5, night=.3, zr=(138, 163), ar=(-90, 80), detail=lambda P: P[:, 0, 2] < 5, rooms=False); tw.bones(M, (143, 159)); pl.garden(M)
    sl = life.people_lib(['sit'], 5, 30); [put(sl[k], tw.W(q, 13.1, 144.05), q * D, 1., 'man') for k, q in enumerate((-101., -82., -80.2))]; lib = life.people_lib(['stand', 'walk', 'cup', 'phone'], 8, 2); [put(lib[k], tw.W(q, r, z), t, 1., 'man') for k, (q, r, z, t) in enumerate(((-72, 19.2, 144.05, -1.2), (-95, 16.1, 151.22, -1.4), (-69, 16.1, 151.22, .4), (-62, 15.4, 144.05, 2.)))]; finish('5', SK)
if n == 6:                                                                                  # амфитеатр, закат, город внизу
    SK = sky('sunset'); cam = np.array([-4.95, 8.5, 389.9]); to = cam + np.array([-.766, -.643, -.19]) * 10; camera(cam, to, 20, True, res(3, 2)); city.build(cam, to, 88, 9000, 700, lit=.38, lamp=1.4); tw.facade(M, lamp=1., night=.5, zr=(378, 440), rooms=False); tw.bones(M, (383.5, 440)); tw.cap(M); pl.amphi(M)
    sl = life.people_lib(['sit'], 14, 30); P = pl.extras_points('lathe', 1, (380, 400)); [put(sl[int(g.integers(14))], (p[0] - .22, p[1], p[2] + .05 - .5 + .0), math.pi + g.normal(0, .15), 1., 'man') for p in P]; lib = life.people_lib(['stand', 'phone'], 6, 2); [put(lib[k], p, math.pi + r, 1., 'man') for k, (p, r) in enumerate((((-13.4, -4.6, 384.03), .3), ((-13.1, -5.4, 384.03), -.2), ((-12.7, 6.2, 384.03), .1)))]; finish('6', SK)
