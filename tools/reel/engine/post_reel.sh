#!/bin/bash
# usage: post_reel.sh NN plans/reelNN_slug_spec.json CLEAN_T v/YYYY-MM-DD_REELNN_slug.mp4
# after explain_short.py wrote /root/build/rNN/reelNN_noaudio.mp4: soundtrack (clean_audio) -> clean still for the cover
# -> cover (make_cover) -> final H.264 into the media repo
set -e
N=$1; SPEC=$2; CT=$3; OUT=$4
R=/root/build/r$N
cd /home/claude/voidsurvivors-media/tools/reel
python3 clean_audio.py plans/reel${N}_audio.json
python3 explain_short.py $SPEC $R/clean.mp4 --stills $CT --clean
cd /home/claude/voidsurvivors-media
python3 tools/reel/make_cover.py tools/reel/plans/reel${N}_cover.json
ffmpeg -v error -y -i $R/reel${N}_final.mp4 -c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -c:a copy -movflags +faststart $OUT
ls -la $OUT
