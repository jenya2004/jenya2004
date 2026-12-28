#!/usr/bin/env python3
"""Расчёт концепции башни. Запуск: python3 2-concept.py  (нужен только numpy)
Оси: x на восток, y на север, z вверх от уровня входа, начало на оси башни, метры.
theta - от востока против часовой стрелки. Азимут = 90 - theta.
"""
import os, sys
import numpy as np

H = 432.0
TH = np.linspace(-180, 180, 7200, endpoint=False)
rad = np.radians


def wrap(a):
    return (np.asarray(a) + 180) % 360 - 180


# ---------- Рекомендованная форма ----------
R0, R1, P = 31.0, 18.0, 1.1          # радиус у земли, у острия, кривая сужения
TURN, START = 135.0, -45.0           # поворот, угол главной борозды у земли (юго-восток)
D_SUN, W_SUN = 0.26, 40.0            # глубина (доля R) и полуширина главной борозды
D_SIDE, W_SIDE = 0.14, 32.0          # то же для двух малых


def big_r(z, r0=R0, r1=R1):
    return r0 - (r0 - r1) * (np.asarray(z, float) / H) ** P


def phi(z, turn=TURN, start=START):
    return start - turn * np.asarray(z, float) / H


def r_sun(th, z, turn=TURN, start=START):
    s = np.clip((np.asarray(z, float) - 336) / 72, 0, 1)
    side = D_SIDE * (1 - s * s * (3 - 2 * s))      # малые борозды тают между 336 и 408 м
    out = 1.0
    for off, d, w in ((0, D_SUN, W_SUN), (120, side, W_SIDE), (-120, side, W_SIDE)):
        e = np.abs(wrap(th - phi(z, turn, start) - off))
        out = out - np.where(e < w, d * np.cos(rad(90 * np.minimum(e, w) / w)) ** 2, 0)
    return big_r(z) * out


def rim(x):
    """Плоский срез вершины, поднимается к востоку, не ниже 384 м. Оболочка есть только ниже него."""
    return np.maximum(384, 432 + 48 / 32.5 * (np.asarray(x, float) - 18))


# ---------- Другие формы ----------
def r_threads(th, z):                 # ставка Б, H = 420
    t = z / 420
    return (27 - 6 * t) - (6 - 10.5 * t) * np.sin(rad(3 * th))


def r_houses(th, z):                  # ставка В, пять домов по 80 м, H = 420
    i = min(int(z // 80), 4)
    a = 26 - 2 * i
    if z - 80 * i >= 72:
        a *= 0.65
    b = rad(th - 18 * i)
    return a / (np.cos(b) ** 4 + np.sin(b) ** 4) ** 0.25


def r_seed(th, z):                    # семя изобретателя, H = 420
    t = z / 420
    R = 29 - 8 * t
    out = R
    for k in range(3):
        d = np.abs(wrap(th - (-13 - 360 * t + 120 * k)))
        out = out - np.where(d < 22, 0.2 * R * np.cos(rad(90 * np.minimum(d, 22) / 22)) ** 2, 0)
    return out


def area(r):
    return 0.5 * np.sum(r ** 2) * rad(360 / len(r))


def cen(r):
    a, dt = area(r), rad(360 / len(r))
    return np.array([np.sum(r ** 3 * np.cos(rad(TH))), np.sum(r ** 3 * np.sin(rad(TH)))]) * dt / 3 / a


def one_note(f, h):
    """Наибольшая доля высоты выше 0,4h, где z^0,2/D(z) почти одно (±5 %). Среднее по 12 ветрам."""
    zs = np.linspace(0.4 * h, 0.93 * h, 120)
    res = []
    for w in range(0, 180, 15):
        D = []
        for z in zs:
            u = f(TH, z) * np.sin(rad(TH - w))
            D.append(u.max() - u.min())
        fr = zs ** 0.2 / np.array(D)
        res.append(max(np.mean(np.abs(fr / c - 1) < 0.05) for c in fr))
    return 100 * np.mean(res)


# ---------- Этажи ----------
def floors():
    """(номер, функция, высота, низ). Каждые 48 м цепочка сходится."""
    seg = [[("город", 9.0)] + [("город", 6.0)] * 3 + [("встречи", 5.0)] * 3 + [("пояс", 6.0)]]
    seg += [[("офисы", 4.2)] * 10 + [("пояс", 6.0)] for _ in range(2)]
    seg += [[("гостиница", 3.6)] * 12 + [("пояс", 4.8)]]
    seg += [[("жильё", 3.6)] * 12 + [("пояс", 4.8)] for _ in range(4)]
    seg += [[("вершина", 4.0)] * 5]
    out, z = [], 0.0
    for s in seg:
        for f, h in s:
            out.append((len(out) + 1, f, h, z))
            z = round(z + h, 3)
        assert abs(z % 48) < 1e-6 or s is seg[-1], z
    return out, z


def core(z):
    return 14.0 if z < 144 else 12.0 if z < 288 else 10.0 if z < 384 else 6.5


def garden(z):
    """Сад у подошвы каждых 48 м: (полуширина, градусы; число вырезанных плит над полом)."""
    base = 48 * int((z + 1e-6) // 48)
    return (75, 3) if base == 0 else (40, 3) if base in (144, 288) else (30, 1)


SHARE = {"город": .85, "встречи": .85, "офисы": .90, "гостиница": .82, "жильё": .84, "вершина": .80, "пояс": 0}


def main():
    fl, top = floors()
    assert len(fl) == 100 and abs(top - 404) < 1e-6
    print(f"Этажей {len(fl)}, пол крыши {top:.1f} м, острие {rim(18):.1f} м")
    print("Пояса, м:", [f"эт.{n}: {z:.1f}-{z + h:.1f}" for n, f, h, z in fl if f == "пояс"])

    tot, zones = dict(gross=0, core=0, net=0, cut=0, smooth=0), {}
    idx = 0
    for n, f, h, z in fl:
        idx = 0 if abs(z % 48) < 1e-6 else idx + 1
        r = r_sun(TH, z)
        x = r * np.cos(rad(TH))
        if f == "вершина":            # плита не выходит за плоскость среза
            lim = 18 + (z + h - 432) * 32.5 / 48
            r = np.where(x < lim, lim / np.minimum(np.cos(rad(TH)), -1e-9), r)
        a, c = area(r), np.pi * core(z) ** 2
        w, k = garden(z)
        m = np.abs(wrap(TH - phi(z))) < w
        cut = 0.5 * np.sum(np.maximum(r[m] ** 2 - (core(z) + 2.5) ** 2, 0)) * rad(360 / len(TH)) if 1 <= idx <= k else 0
        g = a - cut
        u = (g - c) * SHARE[f]
        for key, v in zip(tot, (g, c, u, cut, np.pi * big_r(z) ** 2)):
            tot[key] += v
        q = zones.setdefault((int((z + 1e-6) // 48), f), [n, n, z, 0, 0, 0])
        q[1] = n; q[3] += g; q[4] += u; q[5] = z + h
    print("\nотсек функция       этажи    отметки       надземная  полезная, м2")
    for (s, f), q in zones.items():
        print(f"{s + 1:>3}   {f:<12} {q[0]:>3}-{q[1]:<3} {q[2]:6.1f}-{q[5]:<6.1f} {q[3]:9.0f} {q[4]:9.0f}")
    fs = {}
    for (s, f), q in zones.items():
        v = fs.setdefault(f, [0, 0]); v[0] += q[3]; v[1] += q[4]
    print("По функциям:", {k: (round(v[0]), round(v[1])) for k, v in fs.items()})
    print(f"Надземная {tot['gross']:.0f}; вырезано садами {tot['cut']:.0f}; ядро {100 * tot['core'] / tot['gross']:.0f} %; "
          f"полезная {tot['net']:.0f} = {100 * tot['net'] / tot['gross']:.0f} %")
    print(f"Борозды забирают у гладкого тела {100 * (1 - (tot['gross'] + tot['cut']) / tot['smooth']):.1f} %")

    print("\n   z   R    гл.борозда: аз. глубина дно  площадь  ядро% глубина лепестка  смещ.центра")
    for z in (0, 48, 96, 144, 192, 240, 288, 336, 384, 400):
        r = r_sun(TH, z); R = float(big_r(z)); b = float(r_sun(np.array([phi(z)]), z)[0]); a = area(r)
        print(f"{z:4} {R:5.1f}      {90 - float(phi(z)):5.0f}  {R - b:5.1f} {b:5.1f}  {a:7.0f}  "
              f"{100 * np.pi * core(z) ** 2 / a:4.0f}  {R - core(z):8.1f}   {np.linalg.norm(cen(r)):8.2f}")

    tilt, ztilt = 0, 0
    for z in np.arange(1, 398, 3.0):
        q = np.degrees(np.arctan(np.abs((r_sun(TH, z + .5) - r_sun(TH, z - .5))) /
                                 np.sqrt(1 + (np.gradient(r_sun(TH, z), rad(TH[1] - TH[0])) / r_sun(TH, z)) ** 2)))
        if q.max() > tilt:
            tilt, ztilt = q.max(), z
    print(f"Наибольший наклон стены от вертикали {tilt:.1f}° на {ztilt:.0f} м")

    print("\nПоворот: наклон оси борозды на R=25; диагоналей на одном фасаде; 'одна нота'")
    for t in (135, 240, 300, 360):
        print(f"{t}°: {np.degrees(np.arctan(25 * rad(t) / H)):.0f}°; {3 * (t + 180) / 360:.1f}; "
              f"{one_note(lambda a, z: r_sun(a, z, turn=t), H):.0f} %")
    print("Без борозд, то же сужение:", round(one_note(lambda a, z: np.full_like(a, big_r(z)), H)), "%")

    # Опоры: сколько из 12 на окружности 0,92R окажутся снаружи стекла хотя бы раз
    hit = {q: sum(any(q * float(big_r(z)) > float(r_sun(np.array([a]), z)[0]) for z in np.arange(0, 384, 2))
                  for a in range(0, 360, 30)) for q in (.92, .70)}
    print("Опор из 12 снаружи стекла: на 0,92R", hit[.92], "; на 0,70R", hit[.70])

    print("\nСравнение ставок, площадь по контуру на 100 этажах, тыс. м2")
    zs4 = np.arange(100) * 4.0
    for name, f, h in (("Б Нити", r_threads, 420), ("В Пять домов", r_houses, 420), ("семя 360°", r_seed, 420)):
        print(f"{name}: {sum(area(f(TH, z)) for z in zs4) / 1000:.0f}; макс. радиус {max(f(TH, z).max() for z in zs4):.1f}; "
              f"одна нота {one_note(f, h):.0f} %")
    print("А:", f"{(tot['gross'] + tot['cut']) / 1000:.0f} по контуру")

    # Подиум
    s = (360 - 80) / 360
    print(f"\nПодиум: пятно с башней {np.pi * 44 ** 2 * s + np.pi * R0 ** 2 * (1 - s):.0f} м2; улица {np.pi * (36 ** 2 - 31 ** 2) * s:.0f}; "
          f"лавки {np.pi * (44 ** 2 - 36 ** 2) * s:.0f} на уровень")
    m = np.abs(wrap(TH - START)) < 75
    print(f"Утренний зал: {0.5 * np.sum(r_sun(TH, 0)[m] ** 2 - 16.5 ** 2) * rad(360 / len(TH)):.0f} м2, высота 27 м")
    m = np.abs(wrap(TH - phi(144))) < 40
    print(f"Полуденный сад: {0.5 * np.sum(r_sun(TH, 144)[m] ** 2 - 14.5 ** 2) * rad(360 / len(TH)):.0f} м2, высота 14,4 м")

    # Солнце против главной борозды
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../arch-buro/scripts"))
    sys.dont_write_bytecode = True
    from sun import sun
    for name, day in (("21 марта", 80), ("21 декабря", 355)):
        print(name, "- солнечное время и высота солнца, когда оно прямо против борозды; тень соседа 100 м в 100 м")
        for z in (0, 96, 144, 288, 336, 384, 404):
            az = 90 - float(phi(z))
            best = min(np.arange(5, 19, .02), key=lambda t: abs(sun(51.1, day, t)[1] - az))
            al, a2 = sun(51.1, day, best)
            ok = al > 0 and abs(a2 - az) < 1
            print(f"  {z:4} м, аз. {az:5.1f}:", f"{int(best)}:{int(best % 1 * 60):02d}, {al:.1f}°, чисто выше {max(0, 100 - 100 * np.tan(rad(al))):.0f} м"
                  if ok else "солнце уже под горизонтом")


if __name__ == "__main__":
    main()
