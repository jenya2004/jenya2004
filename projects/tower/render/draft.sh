#!/bin/bash
# черновик: ./draft.sh <кадр> <ширина> <выборок> <имя> [параметры проявки]
S=/tmp/claude-0/s/084188723586/scratchpad; cd "$(dirname "$0")"; export PYTHONWARNINGS=ignore; n=$1; w=$2; k=$3; o=$4; shift 4
$S/bl/bin/python shots.py $n $w $k 2>&1 | grep "КАДР\|город\|rror\|File\|line\|    " | grep -v "Fra:"; $S/bl/bin/python post.py $S/render/exr/$n.exr $S/render/d/$o "$@"
