#!/bin/bash
# usage: render_tt.sh <tag> <W> <H> <fps> <pass> <t0> <t1> [motion]
set -e
TAG=$1; W=$2; H=$3; FPS=$4; PASS=$5; T0=$6; T1=$7; MOT=${8:-idle}
P=${PROJ:-/root/build/proj2}
OUT=/root/build/rec/tt_$TAG; mkdir -p $OUT; find $OUT -maxdepth 1 -name '*.png' -delete
cat > $P/override.cfg <<EOC
[display]
window/size/viewport_width=$W
window/size/viewport_height=$H
window/size/window_width_override=$W
window/size/window_height_override=$H
EOC
cd $P
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
xvfb-run -a -s "-screen 0 ${W}x${H}x24" /root/build/godot/Godot_v4.7.2-stable_linux.x86_64 --path . --rendering-driver vulkan \
  --write-movie $OUT/f.png --fixed-fps $FPS --script /root/build/rec/turntable.gd -- $OUT $TAG ${MODEL:-ufon} $PASS $T0 $T1 $MOT > $OUT/godot.log 2>&1 || true
rm -f $P/override.cfg
ls $OUT/*.png | wc -l
