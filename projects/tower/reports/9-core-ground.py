"""Ядро на этажах -1 и 1 для листа участка и подвала -> ../page/core-ground.json. Нужен shapely."""
import json, math, os
from shapely.geometry import Polygon, box
HERE = os.path.dirname(os.path.abspath(__file__)); D = math.pi / 180; DY = 2.65
pt = lambda r, a: (r * math.cos(a * D), r * math.sin(a * D)); arc = lambda r, a, b: [pt(r, a + (b - a) * i / max(1, round((b - a) / 2.5))) for i in range(max(1, round((b - a) / 2.5)) + 1)]
K0, K1, CI, CO = 9.2, 10.0, 12.6, 14.0; DISC = Polygon(arc(K0, 0, 357.5)); rnd = lambda q: [[round(x, 3), round(y, 3)] for x, y in q]
def B(x0, y0, x1, y1): return rnd(box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)).intersection(DISC).exterior.coords[:-1])
def A(a, b, r0=K1, r1=CI): return rnd(arc(r0, a, b) + arc(r1, a, b)[::-1])
cell = lambda i: -3 * DY + DY * (i - 2)
def door(id, x, y, w, to): return dict(id=id, x=round(x, 3), y=round(y, 3), w=w, to=to)
def ring(id, a, w, to, inner=True): return dict(id=id, a=a, w=w, r0=K0 if inner else CI, r1=CO, x=round(pt(CO, a)[0], 3), y=round(pt(CO, a)[1], 3), to=to)
NAME = dict(W2='Экспресс жильцов', E2='Экспресс жильцов', E3='Экспресс жильцов', W3='Пожарный лифт А', E6='Пожарный лифт Б', E4='Экспресс вершины, он же второй пожарный', E5='Экспресс вершины', E7='Служебный лифт', W4='Лифт гостиницы', W5='Лифт гостиницы', W6='Лифт гостиницы', W7='Лифт гостиницы')
PIT = dict(W2=-4.9, E2=-4.9, E3=-4.9, E4=-4.1, E5=-4.1, W4=-3.5, W5=-3.5, W6=-3.5, W7=-3.5, W3=-8.9, E6=-10.1, E7=-8.6)
def lifts(fl):
    o = []
    for sd, k in (('W', -1), ('E', 1)):
        for i in range(2, 8):
            t = sd + str(i); y = cell(i); low = t in ('W3', 'E6', 'E7'); out = t in ('W3', 'E6', 'E7')
            if fl < 0 and not low: o.append(dict(id=t, name=NAME[t] + ': приямок', kind='pit', z0=PIT[t], poly=B(k * 1.6, y, k * 4.4, y + DY), doors=[])); continue
            o.append(dict(id=t, name=NAME[t], kind='fire' if t in ('W3', 'E6', 'E4') else 'freight' if t == 'E7' else 'lift', z0=PIT[t], poly=B(k * 1.6, y, k * 4.4, y + DY), doors=[door(t, k * (4.4 if out else 1.6), y + DY / 2, 1.1, 'холл')]))
    o.append(dict(id='Г1', name='Грузовой лифт Г1', kind='freight', z0=-8.8, poly=B(-6.9, 3.55, -4.4, 6.05), doors=[door('Г1', -6.9, 4.8, 1.5, 'тамбур Г1')] if fl < 0 else []))
    o.append(dict(id='Г2', name='Грузовой лифт Г2', kind='freight', z0=-8.6, poly=B(4.4, -6.05, 6.9, -3.55), doors=[door('Г2', 6.9, -4.8, 1.5, 'тамбур Г2')] if fl < 0 else []))
    for g, pit, S in (('ОН', -3.4, (42.5, 60, 102.5, 120)), ('ОВ', -3.4, (222.5, 240, 282.5, 300))):
        for n, a in enumerate(S): o.append(dict(id=f'{g}{n + 1}', name=('Офисы 9–18' if g == 'ОН' else 'Офисы 20–28') + ', две палубы' + (': приямок' if fl < 0 else ''), kind='pit' if fl < 0 else 'lift', z0=pit, poly=A(a, a + 17.5), doors=[] if fl < 0 else [ring(f'{g}{n + 1}', a + 8.75, 1.2, 'зал, уровни 0 и +4,2', False)]))
    for n, a in enumerate((335, 360, 160, 177.5)): b = a + (17.5 if n else 17.5); o.append(dict(id=f'Го{n + 1}', name='Город 1–8' + (': приямок' if fl < 0 else ''), kind='pit' if fl < 0 else 'lift', z0=-2.6, poly=A(a, b), doors=[] if fl < 0 else [ring(f'Го{n + 1}', (a + b) / 2 % 360, 1.1, 'зал', False)]))
    return o
def stairs(fl): return [dict(id='Б', name='Лестница Б', kind='stair', poly=B(5.6, -3.55, 8.4, DY), doors=[door('Б', 7.55, DY, 1.0, 'пожарный холл Б')]), dict(id='А', name='Лестница А', kind='stair', poly=B(-8.4, -DY, -5.6, 3.55), doors=[door('А', -7.55, -DY, 1.0, 'пожарный холл А')])]
def halls(fl):
    h = [dict(name='Пожарный холл Б', poly=B(4.4, DY, 14, 2 * DY)), dict(name='Пожарный холл А', poly=B(-14, -2 * DY, -4.4, -DY)), dict(name='Служебный холл лифта E7', poly=B(4.4, 2 * DY, 14, 3 * DY)), dict(name='Тамбур Г1', poly=B(-14, 3.55, -6.9, 6.05)), dict(name='Тамбур Г2', poly=B(6.9, -6.05, 14, -3.55)), dict(name='Проход к лестнице Б', poly=A(17.5, 30)), dict(name='Проход к лестнице А', poly=A(197.5, 210)), dict(name='Проход служебный', poly=A(30, 42.5)), dict(name='Проход Г1', poly=A(142.5, 155)), dict(name='Проход Г2', poly=A(322.5, 335))]
    if fl > 0: h += [dict(name='Холл гостиницы и вершины', poly=B(-1.6, -DY, 1.6, 14)), dict(name='Холл жильцов', poly=B(-1.6, -14, 1.6, -DY)), dict(name='Проход холла север', poly=A(82.5, 97.5)), dict(name='Проход холла юг', poly=A(262.5, 277.5))]
    return h
def ringdoors(fl):
    r = [ring('Б', 23.75, 1.2, 'лестница Б и лифт E6; на 1 — закрытый ход наружу, r 14→44, ширина 2,4 м'), ring('А', 203.75, 1.2, 'лестница А и лифт W3; на 1 — закрытый ход наружу, r 14→44, ширина 2,4 м')]
    if fl < 0: r += [ring('E7', 38.75, 1.5, 'служебный лифт'), ring('Г1', 148, 1.5, 'грузовой Г1'), ring('Г2', 328, 1.5, 'грузовой Г2')]
    else: r += [ring('E7', 38.75, 1.1, 'служебный лифт, дверь персонала'), ring('север', 90, 1.8, 'гостиница и вершина'), ring('юг', 270, 1.8, 'жильцы')]
    return r
if __name__ == '__main__':
    J = dict(units='м, x восток, y север, z вверх, 0 = пол этажа 1', rings=[dict(r=CO, t=1.4), dict(r=K1, t=.8)], minus1=dict(z=-6.0, clear=4.5, note='Отметка −6,0 — допущение: 4,5 м в свету под разгрузку'),
        mezzanine=dict(z=4.2, sectors=[[42.5, 137.5], [222.5, 317.5]], doors=[a + 8.75 for a in (42.5, 60, 102.5, 120, 222.5, 240, 282.5, 300)], note='Вторая палуба офисных лифтов грузится с антресоли +4,2: балкон от r 14 наружу, двери шахт те же, что на 0'),
        floors=[dict(floor=f, z=z, shafts=lifts(f), stairs=stairs(f), halls=halls(f), ringDoors=ringdoors(f)) for f, z in ((-1, -6.0), (1, 0.0))],
        notes=['На 1-м у Г1 и Г2 дверей нет: груз входит и выходит только на −1.', 'Перегородка холла y = −2,65: север — гостиница и вершина, юг — жильцы.', 'Марши −1…1 и 1…2 разделены огнестойкой стенкой: сверху нельзя пробежать в подвал.', 'Приямки под этажом 1 заходят в −1: под ними не ходить, комнат не ставить.'])
    json.dump(J, open(os.path.join(HERE, '../page/core-ground.json'), 'w'), ensure_ascii=False, separators=(',', ':')); print([(len(f['shafts']), len(f['ringDoors'])) for f in J['floors']])
