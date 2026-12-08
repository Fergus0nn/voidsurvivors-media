#!/bin/bash
# usage: render_scene.sh <tag> <W> <H> <fps> <mode> [p1] [p2]
set -e
TAG=$1; W=$2; H=$3; FPS=$4; MODE=$5; P1=${6:-0}; P2=${7:-0}
OUT=/root/build/rec/out_$TAG; mkdir -p $OUT; rm -f $OUT/*.png
cat > ${PROJ:-/root/build/proj}/override.cfg <<EOC
[display]
window/size/viewport_width=$W
window/size/viewport_height=$H
window/size/window_width_override=$W
window/size/window_height_override=$H
EOC
cd ${PROJ:-/root/build/proj}
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
xvfb-run -a -s "-screen 0 ${W}x${H}x24" /root/build/godot/Godot_v4.7.2-stable_linux.x86_64 --path . --rendering-driver vulkan \
  --write-movie $OUT/f.png --fixed-fps $FPS --script /root/build/rec/scene_rec.gd -- $OUT $TAG $MODE $P1 $P2 > $OUT/godot.log 2>&1 || true
rm -f ${PROJ:-/root/build/proj}/override.cfg
ls $OUT/*.png | wc -l
