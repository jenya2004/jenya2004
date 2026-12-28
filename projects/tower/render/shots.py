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
    city.build(cam, to, 32, 9000 if final else 6000, 650, lit=.30, lamp=1.1, clear=10)
    tw.facade(M, lamp=.9, night=.42); tw.bones(M); tw.cap(M); tw.podium(M, 1.2); tw.canopy(M); import place as pl; pl.setup(M); pl.site(M); pl.park(M); finish('1', SK)
import place as pl
if n > 1: pl.setup(M)
if n == 2:                                                                                  # с аллеи парка к главному входу, равноденствие, 8:30: высота солнца 27°
    SK = sky('morning8'); ax = lambda x, y: np.array([.70711 * (x + y), .70711 * (y - x)]); cam = np.array([*ax(116., -2.9), 1.62]); to = np.array([*ax(0., -1.), 36.]); camera(cam, to, 26, True, res(3, 2))
    city.build(cam, to, 78, 3000, 420, lit=.10, lamp=.5, park_dir=-35)
    tw.facade(M, lamp=.5, night=.35, zr=(0, 175), detail=lambda P: P[:, 0, 2] < 60); tw.bones(M, (0, 60)); tw.podium(M, 1.3); tw.canopy(M); pl.site(M); pl.hall(M); pl.park(M, cam)
    lib = life.people_lib(['walk', 'stand', 'walk', 'phone', 'walk', 'cup', 'stand', 'walk'], 12, 0); P = pl.extras_points('lathe', 0, (.05, .2)); P[:, 2] = .12; P = P[np.hypot(P[:, 0] - cam[0], P[:, 1] - cam[1]) > 50]; P = P[g.permutation(len(P))[:12]]; a = np.arctan2(-P[:, 1], -P[:, 0]); life.place_people(lib, P, a + g.normal(0, .7, len(P))); finish('2', SK)      # люди только дальше 50 м
if n == 3:                                                                                  # борозда вблизи, 187–240 м, солнце низко с запада, кадр с дрона или люльки соседа
    SK = sky('evening'); a_ = -78.; cam = tw.W(a_, 62, 212.); to = tw.W(-114, 21, 208.); camera(cam, to, 45, True, res(3, 2)); city.build(cam, to, 60, 6000, 500, lit=.25, lamp=.8)
    tw.facade(M, lamp=1.1, night=.40, zr=(170, 260), detail=lambda P: np.abs(P[:, 0, 2] - 210) < 40); tw.bones(M, (170, 260)); finish('3', SK)
if n == 4:                                                                                  # Утренний зал, равноденствие, 9:45: солнце на оси −45°, высота 38°
    SK = sky('morning'); cam = tw.W(-104, 19.0, 1.70); to = tw.W(-38, 15.9, 9.); camera(cam, to, 20, True, res(4, 5)); city.build(cam, to, 100, 1500, 400, lit=.1, lamp=.4, park_dir=-45); tw.facade(M, lamp=.6, night=.3, zr=(0, 60), detail=lambda P: P[:, 0, 2] < 5); tw.bones(M, (0, 30)); tw.podium(M, 1.); tw.canopy(M); pl.site(M); pl.hall(M); pl.park(M)
    lib = life.people_lib(['walk', 'stand', 'walk', 'cup'], 8, 0); O = pl.extras_points('lathe', 0, (.05, .2)); O[:, 2] = .12; O = O[np.hypot(O[:, 0] - cam[0], O[:, 1] - cam[1]) > 42][:14]; life.place_people(lib, O, g.uniform(0, 6.28, len(O)), 3); finish('4', SK)
if n == 5:                                                                                  # Полуденный сад, равноденствие, солнечный полдень, высота солнца 48,3°
    SK = sky('noon'); cam = tw.W(-126, 16.6, 144 + 1.62); to = tw.W(-78, 16.2, 147.6); camera(cam, to, 22, True, res(3, 2)); city.build(cam, to, 110, 8000, 500, lit=.05, lamp=.3); tw.facade(M, lamp=.5, night=.3, zr=(138, 163), ar=(-90, 80), detail=lambda P: P[:, 0, 2] < 5, rooms=False); tw.bones(M, (143, 159)); pl.garden(M)
    finish('5', SK)
if n == 6:                                                                                  # амфитеатр, закат, город внизу
    SK = sky('sunset'); cam = np.array([-4.95, 8.5, 389.9]); to = cam + np.array([-.766, -.643, -.19]) * 10; camera(cam, to, 20, True, res(3, 2)); city.build(cam, to, 88, 9000, 700, lit=.38, lamp=1.4); tw.facade(M, lamp=1., night=.5, zr=(378, 440), rooms=False); tw.bones(M, (383.5, 440)); tw.cap(M); pl.amphi(M)
    finish('6', SK)
