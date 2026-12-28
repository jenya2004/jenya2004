"""Наружная решётка борозды: какая доля прямого летнего солнца проходит к стеклу. Рёбра на каждой стойке и полки.
Без затенения самой вмятиной, соседями и облаками. Доля взвешена по энергии на стекле, июнь–август, 41,3° с. ш."""
import numpy as np
OPAQUE=.7                                     # полка из прутков, просвет 30 %
D=np.pi/180; R=lambda z:31-13*(z/432)**1.1; phi=lambda z:-45-135*z/432
wrap=lambda d:(d+180)%360-180
def r(a,z):
    e=np.abs(wrap(a-phi(z))); return R(z)*(1-np.where(e<40,.26*np.cos(np.pi/2*e/40)**2,0))
sun=[]
for n in range(152,244,7):
    dec=23.45*np.sin(2*np.pi*(284+n)/365)*D
    for t in np.arange(-7.5,7.51,.25):
        H=15*t*D; s=np.sin(41.3*D)*np.sin(dec)+np.cos(41.3*D)*np.cos(dec)*np.cos(H); h=np.arcsin(s)
        if h<3*D: continue
        S=np.arctan2(np.sin(H),np.cos(H)*np.sin(41.3*D)-np.tan(dec)*np.cos(41.3*D)); az=np.degrees(S)+180    # азимут от севера
        sun.append((90-az,h,.88*np.exp(-.16/np.sin(h)**.75)))                                               # угол от востока, высота, кВт/м²
sun=np.array(sun)
def run(z,fin,shelf,gap):
    a=phi(z)+np.arange(-27,28,3.); d=.5; p=lambda b:np.stack([r(b,z)*np.cos(b*D),r(b,z)*np.sin(b*D)]); t=p(a+d)-p(a-d); nrm=np.degrees(np.arctan2(-t[0],t[1])); w=2*np.pi*R(z)/156
    q=0;T=0
    for A,h,I in sun:
        x=wrap(A-nrm); c=np.cos(x*D); on=c>.02; e=np.where(on,I*np.cos(h)*c,0); v=np.minimum(1,fin*np.abs(np.tan(x*D))/w); u=OPAQUE*np.minimum(1,shelf*np.tan(h)/np.maximum(c,.02)/gap)
        q+=e.sum(); T+=(e*(1-v)*(1-u)).sum()
    return T/q, q/len(a)*.25*7/92
if __name__=='__main__':
    print("высота | кВт·ч/м² в день | доля прямого солнца за решёткой | вместе со стеклом g 0,25")
    for z in range(30,384,30): print(z, round(run(z,0,0,1)[1],2), f"{run(z,.4,.4,.6 if z<288 else .5 if z<331 else .4)[0]:.2f}", f"{.25*run(z,.4,.4,.6 if z<288 else .5 if z<331 else .4)[0]:.2f}")
