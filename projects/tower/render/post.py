"""Проявка: дымка по глубине и высоте, засветка объектива, плёночная кривая, виньетка, зерно. python post.py <exr> <jpg> [ключ=значение ...]"""
import sys, json, math, numpy as np, OpenImageIO as oiio
from scipy.ndimage import gaussian_filter as gf, zoom
from PIL import Image
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from tone import tone
def develop(exr, jpg, ev=0., vis=36000., Hs=700., bloom=.05, wb=(1, 1, 1), contrast=1.12, sat=1.15, gamma=1., vig=.18, grain=.0035, sharp=.35, ca=.35, noisy=0., haze=1., hazecol=(1, 1, 1), lift=0., q=90, maxkb=900, crop=None, seed=1, disc=1.):
    ch, px = [], []
    for i in range(oiio.ImageBuf(exr).nsubimages): b = oiio.ImageBuf(exr, i, 0); ch += list(b.spec().channelnames); px.append(np.atleast_3d(b.get_pixels(oiio.FLOAT)))
    px = np.concatenate(px, -1); J = json.load(open(exr[:-4] + '.json')); g = lambda n: np.stack([px[..., [i for i, c in enumerate(ch) if c.endswith(f'{n}.{k}')][0]] for k in 'RGB'], -1) if [c for c in ch if c.endswith(f'{n}.R')] else None
    I = g('Combined'); Nz = g('Noisy Image'); mist = [px[..., i] for i, c in enumerate(ch) if 'Mist' in c or 'mist' in c]
    if Nz is not None and noisy: I = I * (1 - noisy) + np.clip(Nz, 0, I * 4 + .05) * noisy
    h, w = I.shape[:2]; c = J['cam']
    if True:
        al = px[..., [i for i, q in enumerate(ch) if q.endswith('Combined.A')][0]].clip(0, 1); dep = px[..., [i for i, q in enumerate(ch) if q.endswith('Depth.Z')][0]]; M = np.array(c['mat']); big = max(w, h) if c['fit'] == 'auto' else w; X, Y = np.meshgrid((np.arange(w) + .5 - w / 2) / big + c['sx'], (h / 2 - np.arange(h) - .5) / big + c['sy']); d = np.stack([X * 36 / c['lens'], Y * 36 / c['lens'], -np.ones_like(X)], -1); L_ = np.linalg.norm(d, axis=-1, keepdims=True); d /= L_; dist = ((dep - (1 - al) * 60000. * L_[..., 0]) / np.maximum(al, .03)).clip(0, 40000); from scipy.ndimage import distance_transform_edt as edt; bad = (al > 0) & (al < .97); dd, ii = edt(al < .97, return_indices=True); dist = np.where(bad, np.where(dd < 2.6, dist[tuple(ii)], np.minimum(dist, 12000)), dist);   # на краях берём глубину ближайшего сплошного пикселя
        al = al[..., None]; d = d @ M[:3, :3].T; z0 = c['at'][2]; dz = d[..., 2] * dist; u = dz / Hs; f = np.where(np.abs(u) < 1e-4, 1., -np.expm1(-u) / np.where(np.abs(u) < 1e-4, 1, u)); tau = 3.0 / vis * math.exp(-z0 / Hs) * dist * f * haze; T_ = np.exp(-tau[..., None] * np.array([.92, 1., 1.14])) * np.where(dist > 9000, 1 - np.exp(-np.abs(d[..., 2]) / .004), 1.)[..., None]; hz = np.array(J['sky']['hz']); az = (np.degrees(np.arctan2(d[..., 1], d[..., 0])) % 360) / 5; i = np.floor(az).astype(int) % 72; t = (az - np.floor(az))[..., None]; L = (hz[i] * (1 - t) + hz[(i + 1) % 72] * t) * np.array(hazecol); I = I * T_ + L * (1 - T_) * al; import sky as sk_; P = sk_.plate(J['sky']['name'], exr.rsplit('/', 2)[0] + '/sky', d); hzf = np.exp(-np.clip(d[..., 2:], 0, 1) * vis * haze ** -1 / 1500.) if haze else 0; P = P * (1 - hzf) + L * hzf; P = np.where(d[..., 2:] < .002, L, P); mu = (d @ np.array(J['sky']['dir'])).clip(-1, 1); P = P + (np.clip((math.cos(.0048) * 0 + .0052 - np.arccos(mu)) / .0012, 0, 1) * disc)[..., None] * np.array(J['sky']['sunE']) / 6.8e-5 * .02; I = I + P * (1 - al)
    I = I * np.array(wb); k = max(w, h) / 1920
    if bloom:
        S = np.minimum(I, np.percentile(I, 99.5) * 60 + 1); s2 = S[::2, ::2]; B = sum(np.stack([gf(s2[..., e], r * k / 2) for e in range(3)], -1) * a for r, a in ((3, .5), (14, .3), (60, .2))); B = np.stack([zoom(B[..., e], (h / B.shape[0], w / B.shape[1]), order=1) for e in range(3)], -1); I = I * (1 - bloom) + B * bloom
    Y, X = np.mgrid[:h, :w]; r2 = ((X - w / 2) ** 2 + (Y - h / 2) ** 2) / (w * w / 4 + h * h / 4); I = I * (1 - vig * r2[..., None]) + lift
    if ca:                                                                                # лёгкая хроматика к краям кадра
        from scipy.ndimage import map_coordinates as mc; e = ca * k * 1.2 / max(w, h) * 2
        for j, s in ((0, 1), (2, -1)): I[..., j] = mc(I[..., j], [Y + (Y - h / 2) * e * s, X + (X - w / 2) * e * s], order=1, mode='nearest')
    o = tone(I, ev, contrast, sat, gamma)
    if sharp: o = np.clip(o + sharp * (o - np.stack([gf(o[..., e], .9 * k) for e in range(3)], -1)), 0, 1)
    if grain: g_ = np.random.default_rng(seed).normal(0, 1, (h, w)); g_ = gf(g_, .6); g_ /= g_.std(); l = o.mean(-1, keepdims=True); o = np.clip(o + g_[..., None] * grain * (.35 + 1.3 * np.sqrt(np.clip(l * (1 - l), 0, 1))), 0, 1)
    im = Image.fromarray((o * 255 + .5).astype(np.uint8)); im = im.crop(crop) if crop else im
    if jpg.endswith('png'): im.save(jpg); return im
    im.save(jpg, quality=q, optimize=True, progressive=True, subsampling=2); import os; print(jpg, im.size, os.path.getsize(jpg) // 1024, 'КБ', 'средняя', round(float(o.mean()), 3), 'доля чёрного/белого', round(float((o.max(-1) < .02).mean()), 4), round(float((o.min(-1) > .985).mean()), 4)); return im
if __name__ == '__main__':
    kw = {}
    for a in sys.argv[3:]: k, v = a.split('='); kw[k] = tuple(map(float, v.split(','))) if ',' in v else float(v) if k not in ('q', 'maxkb', 'seed') else int(v)
    develop(sys.argv[1], sys.argv[2], **kw)
