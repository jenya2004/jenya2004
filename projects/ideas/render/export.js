// node export.js <папка>: шесть форм в подробном виде -> имя.bin (float32) + имя.json
const fs=require('fs'),path=require('path'),{F,build}=require('../page/forms.js'),d=process.argv[2];fs.mkdirSync(d,{recursive:true});
for(const id in F){const b=build(id,{},2),m={};let o=0;const fd=fs.openSync(path.join(d,id+'.bin'),'w');for(const k in b.parts){const a=b.parts[k];fs.writeSync(fd,Buffer.from(a.buffer));m[k]=[o,a.length];o+=a.length}fs.closeSync(fd);fs.writeFileSync(path.join(d,id+'.json'),JSON.stringify({m,p:b.p,rows:b.info.rows}));console.log(id,o/9|0)}
