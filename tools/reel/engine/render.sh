#!/bin/bash
# usage: render.sh <tag> <W> <H> <fps> <mode> <margin> <laps>
set -e
TAG=$1; W=$2; H=$3; FPS=$4; R=$5; LAPS=$6; ZOOM=$7
OUT=/root/build/rec/out_$TAG; mkdir -p $OUT; rm -f $OUT/*.png
cat > /root/build/proj/override.cfg <<EOC
[display]
window/size/viewport_width=$W
window/size/viewport_height=$H
window/size/window_width_override=$W
window/size/window_height_override=$H
EOC
cd /root/build/proj
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json
xvfb-run -a -s "-screen 0 ${W}x${H}x24" /root/build/godot/Godot_v4.7.2-stable_linux.x86_64 --path . --rendering-driver vulkan \
  --write-movie $OUT/f.png --fixed-fps $FPS --script /root/build/rec/sling_rec.gd -- $OUT $TAG $R $LAPS $ZOOM > $OUT/godot.log 2>&1 || true
ls $OUT/*.png | wc -l
