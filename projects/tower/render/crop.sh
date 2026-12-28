#!/bin/bash
# проба куска кадра в полном размере: ./crop.sh <кадр> <ширина> <выборок> x0,y0,x1,y1 <имя.png> [проявка]
S=/tmp/claude-0/s/084188723586/scratchpad; cd "$(dirname "$0")"; export PYTHONWARNINGS=ignore; n=$1; w=$2; k=$3; c=$4; o=$5; shift 5
CROP=$c $S/bl/bin/python shots.py $n $w $k 2>&1 | grep "КАДР\|rror\|  File"; $S/bl/bin/python post.py $S/render/exr/$n.exr $S/render/d/_c.png "$@"; $S/bl/bin/python -c "
from PIL import Image; im=Image.open('$S/render/d/_c.png'); w,h=im.size; a=[float(v) for v in '$c'.split(',')]; im.crop((int(a[0]*w),int(a[1]*h),int(a[2]*w),int(a[3]*h))).save('$S/render/d/$o')"
