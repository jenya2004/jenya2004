#!/bin/bash
# Всё с нуля: экспорт формы, небо для Ташкента (41,3° с. ш., равноденствие), кадры. Нужны node + three@0.128 и python с bpy, numpy, scipy, scikit-image, numba, OpenImageIO, pillow.
cd "$(dirname "$0")"; export RENDER_WORK=${RENDER_WORK:-/tmp/claude-0/s/084188723586/scratchpad/render} PYTHONWARNINGS=ignore NODE_PATH=${THREE_PATH:-/tmp/claude-0/s/084188723586/scratchpad/three/node_modules}; PY=${PY:-/tmp/claude-0/s/084188723586/scratchpad/bl/bin/python}
if [ "$1" = prep ]; then mkdir -p $RENDER_WORK/{sky,exr,d,cache}; node export.js $RENDER_WORK/tower.json
  # имя, высота солнца, угол от востока против часовой, облачность, зерно, перистые
  $PY sky.py $RENDER_WORK/sky sunset 4.2 -175.7 .12 23 .30; $PY sky.py $RENDER_WORK/sky morning8 26.9 -27.2 .10 5 .22; $PY sky.py $RENDER_WORK/sky morning 38.3 -44.9 .12 5 .25; $PY sky.py $RENDER_WORK/sky noon 48.3 -90 .12 8 .3; $PY sky.py $RENDER_WORK/sky evening 10.9 -169.7 .12 31 .28; fi
# ./run.sh final 1 2 3 : чистовые кадры по очереди; ./run.sh dev 1 : только проявка
declare -A W=([1]=2000 [2]=1920 [3]=1920 [4]=2000 [5]=1920 [6]=1920) N=([1]=1-vsya-bashnya-zakat [2]=2-alleya-glavnyi-vhod-utro [3]=3-borozda-vblizi [4]=4-utrennii-zal [5]=5-poludennyi-sad-144m [6]=6-amfiteatr-zakat)
declare -A P=([1]="ev=-2.75 contrast=1.34 sat=1.06 wb=.94,1,1.12 hazecol=1.14,1.12,1.08" [2]="ev=-3.75 contrast=1.3 sat=1.0" [3]="ev=-3.4 contrast=1.34 sat=1.05" [4]="ev=-3.25 contrast=1.26 sat=1.05" [5]="ev=-2.8 contrast=1.24 sat=1.03" [6]="ev=-3.0 contrast=1.32 sat=1.0 wb=.90,1,1.18")
m=$1; shift || true
if [ "$m" = final ] || [ "$m" = dev ]; then for i in "$@"; do
  if [ $m = final ]; then $PY shots.py $i ${W[$i]} ${SPP:-170} final 2>&1 | grep "КАДР\|город:\|rror" | grep -v CUEW; cp $RENDER_WORK/exr/$i.exr $RENDER_WORK/exr/f$i.exr; cp $RENDER_WORK/exr/$i.json $RENDER_WORK/exr/f$i.json; fi
  $PY post.py $RENDER_WORK/exr/f$i.exr ${OUT:-out}/${N[$i]}.jpg ${P[$i]}; done; fi
