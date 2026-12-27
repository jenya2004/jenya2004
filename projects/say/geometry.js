// Геометрия «Сая». x — восток, y — север, z — вверх, метры.
const N=22,BAY=6,L=N*BAY,FH=4.5,ROOF=1.2;
const yOf=i=>-L/2+(i+.5)*BAY;                       // 0 — южный торец, к горам
const smooth=t=>t*t*(3-2*t);
const Z=i=>4+12.6*(1-i/(N-1));                      // ступень кровли 0,6 м на раму
const f=u=>15*Math.pow(u/34,2.4),fi=z=>z<=0?0:34*Math.pow(z/15,1/2.4); // одна образцовая дуга
const xc=y=>6.5*Math.sin(y/L*Math.PI*1.7+.5);      // ось ущелья
const g=y=>4+6*Math.exp(-(((y+6)/21)**2));          // полуширина ущелья
const W=i=>fi(Z(i));                                // ширина корпуса: дуга до земли
const wAt=(i,z)=>fi(Z(i)-z-ROOF-2.7);               // где над полом остаётся 2,7 м
const CY=-7,CX=xc(-7),CA=6.4,CB=9.4;               // ступенчатая чаша
function stats(){let foot=0,gfa=0,roof=0,lv=[0,0,0],vol=0;
 for(let i=0;i<N;i++){foot+=2*W(i)*BAY;for(let k=0;k<3;k++){const w=wAt(i,k*FH);if(w>5){lv[k]+=2*w*BAY}}
  for(let j=0;j<200;j++){const u=W(i)*(j+.5)/200,d=W(i)/200;roof+=2*BAY*d*Math.hypot(1,15*2.4/34*Math.pow(u/34,1.4));vol+=2*BAY*d*Math.max(0,Z(i)-f(u)-ROOF)}}
 gfa=lv.reduce((a,b)=>a+b);let can=0;for(let i=0;i<N;i++)can+=2*g(yOf(i))*BAY;
 return{foot,gfa,lv,roof,vol,can,wmax:W(0),wmin:W(N-1),step:Z(0)-Z(1),clere:2*[...Array(N-1)].reduce((a,_,i)=>a+W(i+1)*(Z(i)-Z(i+1)),0),gmax:2*Math.max(...[...Array(N)].map((_,i)=>g(yOf(i)))),gmin:2*Math.min(...[...Array(N)].map((_,i)=>g(yOf(i))))}}
