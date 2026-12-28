"""Небо для кадров: физическое ясное небо Cycles + объёмные облака, посчитанные лучом. Готовых фото и HDRI не берём.
python sky.py <папка> <имя> <высота солнца> <угол солнца от востока против часовой> <облачность 0..1> <зерно> [перистые 0..1]
Пишет <имя>.exr (панорама) и <имя>.json (направление и сила солнца)."""
import sys, json, math, os
import numpy as np, bpy, OpenImageIO as oiio
from numba import njit, prange
out, name, el, az, cov, seed = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]); cirrus = float(sys.argv[7]) if len(sys.argv) > 7 else .4
W, H = 4096, 2048
def pano(disc, w):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 4; s.cycles.use_denoising = False; s.cycles.use_adaptive_sampling = False
    wd = s.world = bpy.data.worlds.new('w'); wd.use_nodes = True; t = wd.node_tree; n = t.nodes.new('ShaderNodeTexSky'); n.sky_type = 'MULTIPLE_SCATTERING'; n.sun_disc = disc; n.sun_elevation = math.radians(el); n.altitude = 350; n.air_density = 1; n.aerosol_density = 1.6; n.ozone_density = 1.2; n.sun_size = math.radians(.545)
    t.links.new(n.outputs[0], [x for x in t.nodes if x.type == 'BACKGROUND'][0].inputs[0])
    c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; o = bpy.data.objects.new('c', c); o.rotation_euler = (math.pi / 2, 0, 0); s.collection.objects.link(o); s.camera = o
    s.render.resolution_x = w; s.render.resolution_y = w // 2; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '32'; f = f'{out}/_p.exr'; s.render.filepath = f; bpy.ops.render.render(write_still=True)
    return oiio.ImageBuf(f).get_pixels(oiio.FLOAT)[:, :, :3]
clear = pano(False, 1024); disc = pano(True, 4096); big = np.repeat(np.repeat(clear, 4, 0), 4, 1)
h, w = disc.shape[:2]; lat = (0.5 - (np.arange(h) + .5) / h) * math.pi; dw = (2 * math.pi / w) * (math.pi / h) * np.cos(lat)[:, None]
lum = disc.sum(2); y, x = np.unravel_index(lum.argmax(), lum.shape); d = np.clip(disc - big, 0, None); Y, X = np.ogrid[:h, :w]; near = (np.abs(Y - y) < 12) & (np.abs((X - x + w // 2) % w - w // 2) < 12 / max(.2, math.cos(math.radians(el)))); near = near & (d.sum(2) > .2 * d.sum(2).max())
sunE = (d * dw[..., None])[near].sum(0)                                                     # освещённость от диска, поперёк луча
sx = (x / w) * 1024; u_t = (0.5 - az / 360) % 1; clear = np.roll(clear, int(round(u_t * 1024 - sx)), 1)   # направление u = 0,5 − угол/360

@njit(fastmath=True)
def h3(i, j, k, s): n = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 69069) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
@njit(fastmath=True)
def vn(x, y, z, s):
    i, j, k = math.floor(x), math.floor(y), math.floor(z); a, b, c = x - i, y - j, z - k; a = a * a * a * (a * (a * 6 - 15) + 10); b = b * b * b * (b * (b * 6 - 15) + 10); c = c * c * (3 - 2 * c); r = 0.
    for q in range(8): r += h3(i + (q & 1), j + (q >> 1 & 1), k + (q >> 2), s) * (a if q & 1 else 1 - a) * (b if q >> 1 & 1 else 1 - b) * (c if q >> 2 else 1 - c)
    return r
@njit(fastmath=True)
def fbm(x, y, z, s, n):
    a, r = .5, 0.
    for o in range(n): r += a * vn(x, y, z, s + o); x, y, z = x * 2.03 + z * .31 + 7.1, y * 2.05 + 3.3, z * 2.01 - x * .31 + 1.7; a *= .5
    return r
B0, B1 = 1500., 2500.
@njit(fastmath=True)
def dens(x, y, z, s, cov, n):
    t = (z - B0) / (B1 - B0)
    if t <= 0 or t >= 1: return 0.
    big = fbm(x / 9000., y / 6500., .3, s + 40, 3); m = fbm(x / 1700., y / 1300., z / 900., s, n); thr = .70 - .42 * cov - .5 * (big - .45); prof = min(1., t * 7) * (1 - t) ** .6
    return max(0., m * (.55 + .45 * prof) - thr + .02) * 5. * prof
@njit(parallel=True, fastmath=True)
def clouds(W, H, sx, sy, sz, s, cov, cir):
    A = np.zeros((H, W, 5), np.float32)
    for j in prange(H // 2 + 8):
        la = (0.5 - (j + .5) / H) * math.pi; dz = math.sin(la)
        if dz < .008: continue
        cz = math.cos(la)
        for i in range(W):
            lo = (0.5 - (i + .5) / W) * 2 * math.pi; dx, dy = math.cos(lo) * cz, math.sin(lo) * cz; mu = dx * sx + dy * sy + dz * sz
            ph = .75 * .56 / (1 + .44 * .44 - .88 * mu) ** 1.5 * .8 + .25 * .9 + (.10 * (1 - .92 ** 2) / (1 + .92 ** 2 - 1.84 * mu) ** 1.5)
            t0, t1 = B0 / dz, B1 / dz; n = 26; T, Ls, La = 1., 0., 0.; far = t0; dt = (t1 - t0) / n; j0 = h3(i, j, 1, 5)
            octs = 5 if t0 < 25000 else 4
            for k in range(n):
                t = t0 + (k + j0) * dt; x, y, z = dx * t, dy * t, dz * t; q = dens(x, y, z, s, cov, octs)
                if q <= 0: continue
                od = 0.; st = 90.
                for m in range(5): x2, y2, z2 = x + sx * st, y + sy * st, z + max(sz, .05) * st; od += dens(x2, y2, z2, s, cov, 3) * st * .9; st *= 1.9
                ex = q * .010 * min(dt, 260.); a = 1 - math.exp(-ex); sun = .75 * math.exp(-od * .010) + .25 * math.exp(-od * .0025); hh = (z - B0) / (B1 - B0)
                Ls += T * a * sun * (1 - .5 * math.exp(-q * 8)); La += T * a * (.45 + .55 * hh); T *= 1 - a
                if T < .02: break
            # перистые: тонкий слой на 8 км, вытянутый ветром
            tc = 8000. / dz; cx, cy = dx * tc, dy * tc; w0 = fbm(cx / 26000., cy / 26000., 2., s + 90, 3); st1 = fbm((cx + 5000 * w0) / 2600., (cy + 9000 * w0) / 14000., 5., s + 70, 6)
            ci = min(.85, max(0., st1 - .60 + .30 * cir + .5 * (w0 - .5)) * 2.2 * cir) * math.exp(-tc / 160000.)
            fade = math.exp(-t0 / 55000.); A[j, i, 0] = Ls * ph * fade; A[j, i, 1] = La * fade; A[j, i, 2] = (1 - T) * fade; A[j, i, 3] = ci; A[j, i, 4] = ci * ph
    return A
e, a = math.radians(el), math.radians(az); S = (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))
A = clouds(W, H, *S, int(seed), cov, cirrus)
from scipy.ndimage import zoom, gaussian_filter
sky = np.stack([zoom(np.clip(clear[..., c], 0, None), 4, order=1, mode='grid-wrap', grid_mode=True) for c in range(3)], -1)
la = ((0.5 - (np.arange(H) + .5) / H) * math.pi); up = la > 0; amb = (sky[up] * np.cos(la[up])[:, None, None]).sum((0, 1)) / (np.cos(la[up]).sum() * W)
boost = np.array([1.15, 1.5, 2.1]) if el < 12 else np.ones(3)                             # на высоте облаков солнце меньше покраснело
Ec = sunE * boost / math.pi
sky = sky * (1 - A[..., 3:4]) + A[..., 4:5] * Ec * 1.0 + A[..., 3:4] * amb * .7
sky = sky * (1 - A[..., 2:3]) + A[..., 0:1] * Ec * 2.2 + A[..., 1:2] * amb * 1.15
hz = sky[(la > .004) & (la < .02)].mean(0); hz = gaussian_filter(hz, (80, 0), mode='wrap'); dn = la <= .004; k = np.exp(la[dn] / .05)[:, None, None]
Eg = (sunE * S[2] + amb * math.pi) / math.pi * np.array([.17, .165, .155]); sky[dn] = hz[None] * k + Eg * (1 - k)
im = oiio.ImageBuf(oiio.ImageSpec(W, H, 3, oiio.HALF)); im.set_pixels(oiio.ROI(0, W, 0, H, 0, 1, 0, 3), sky.astype(np.float32)); im.write(f'{out}/{name}.exr')
hz8 = [hz[int(((0.5 - q / 360) % 1) * W) % W].tolist() for q in range(0, 360, 5)]
json.dump(dict(el=el, az=az, dir=S, sunE=sunE.tolist(), amb=amb.tolist(), hz=hz8), open(f'{out}/{name}.json', 'w')); print(name, 'E солнца', sunE.round(2), 'небо', amb.round(3), 'горизонт', hz.mean(0).round(3), 'облака', round(float(A[:H // 2, :, 2].mean()), 2))
