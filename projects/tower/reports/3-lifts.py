"""Люди и лифты башни «Күн». Запуск: python3 3-lifts.py
Способ: время круга RTT = 2*езда + (S+1)*остановка + 2*P*посадка (классическая формула утреннего пика).
Все входные коэффициенты — допущения и ориентиры, помечены в таблицах отчёта."""
import json, math, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
JS = "const G=require(process.argv[1]);console.log(JSON.stringify(G.floors.map(f=>{let s=0,n=1440,g=0;for(let i=0;i<n;i++){const a=2*Math.PI*i/n,r=G.r(a,f.z);s+=r*r/2*2*Math.PI/n;const w=G.voidAt(f);if(w&&Math.abs(G.wrap(a/G.D-G.phi(f.z)))<w)g+=(r*r-(G.core(f.z)+2.5)**2)/2*2*Math.PI/n;}return {n:f.n,z:f.z,h:f.h,use:f.use,area:s,hole:g,core:G.core(f.z)}})))"
FL = {f['n']: f for f in json.loads(subprocess.check_output(['node', '-e', JS, os.path.join(HERE, '../page/geometry.js')]))}

def ring(n, corr):                      # площадь этажа вне ядра и кольцевого коридора, без вырезов
    f = FL[n]; return (f['area'] - math.pi * (f['core'] + corr) ** 2 - f['hole']) * .95   # 5 % стены и фасад
def people():
    off = lambda a, b: sum(ring(n, 1.8) / 12 for n in range(a, b))                 # 12 м² на рабочее место с переговорными
    res = lambda a, b: sum(ring(n, 1.6) / 105 * 2.7 for n in range(a, b))          # квартира 105 м² со стенами, 2,7 человека
    rooms = sum(30 if n >= 35 else 24 for n in range(32, 43))                      # 31 — лобби, 32–34 с вырезом сада
    return dict(off_lo=off(9, 19), off_hi=off(20, 30), rooms=rooms, hot=rooms * 1.5 * .85, res_lo=res(44, 69), res_hi=res(70, 95), top=600)

def rtt(cap, v, express, floors, h, dd=False, tp=1.0, ts=7.5, extra=0):
    """express — путь без остановок, м; floors — число остановок зоны; dd — двухэтажная кабина."""
    P = .8 * cap; N = floors
    S = N * (1 - (1 - 1 / N) ** (P if not dd else 1.6 * P)); H = N - sum((i / N) ** (P if not dd else 1.6 * P) for i in range(1, N))
    t = 2 * (express + (H - 1) * h) / v + (S + 1) * ts + v * 1.1 + 2 * P * tp * (1.1 if dd else 1) + extra
    return t, P * (1.8 if dd else 1)

def zones():
    p = people(); Z = []
    def add(name, pop, need, L, cap, v, express, floors, h, dd=False, ref=None):
        T, P = rtt(cap, v, express, floors, h, dd); I = T / L; hc = 300 * P / I
        Z.append(dict(zone=name, pop=round(pop), need=round(pop * need), L=L, cap=cap, v=v, rtt=round(T), interval=round(I), hc=round(hc), pct=round(100 * hc / pop, 1), ok=hc >= pop * need, ref=ref))
    add('Офисы низ, двухэтажные', p['off_lo'], .12, 4, 21, 5, 48, 5, 8.4, True, 30)
    add('Офисы верх, двухэтажные', p['off_hi'], .12, 4, 21, 7, 96, 5, 8.4, True, 30)
    add('Гостиница, прямые', p['hot'] * 1.3, .12, 4, 21, 6, 144, 12, 3.6, ref=45)       # +30 % гости ресторана и сада; первая остановка 31
    add('Жильё, экспресс 44 и 70', p['res_lo'] + p['res_hi'], .07, 3, 21, 8, 192, 2, 96, ref=60)
    add('Жильё низ, местные', p['res_lo'], .07, 4, 13, 3, 3.6, 24, 3.7, ref=60)
    add('Жильё верх, местные', p['res_hi'], .07, 4, 13, 3, 3.6, 24, 3.7, ref=60)
    add('Вершина, экспресс', p['top'], .07, 2, 21, 8, 384, 2, 8, ref=90)
    return p, Z
if __name__ == '__main__':
    p, Z = zones(); print({k: round(v) for k, v in p.items()})
    for z in Z: print(z)
    for n in (12, 31, 36, 60, 80, 96): print(n, {k: (round(v, 1) if isinstance(v, float) else v) for k, v in FL[n].items()})
