#!/bin/sh
# Rebuild every Ep3 motion-graphics insert (Dark Tech Keynote, Lemo-Opuscar), one mp4 per beat,
# 1080x1920 at 30 fps, silent. Beat lengths and word times: beats/part<N>.json, written by
# ../tools/assemble.py <N> --plan. Usage: sh build.sh [part] [beat ...]
set -e
LIB=/c/Users/semutryr/lemo-opuscar
HERE=$(cd "$(dirname "$0")" && pwd)
PART=${1:-1}; [ $# -gt 0 ] && shift
sh "$HERE/tools/fonts.sh"
BEATS=${*:-$(python -c "import json;print(' '.join(b['beat'] for b in json.load(open(r'$(cygpath -w "$HERE")/beats/part$PART.json')) if b['type']=='mg'))")}
cd "$LIB"
for B in $BEATS; do
  node core/render/video.mjs "$HERE" --size 1080x1920 --fps 30 --workers 4 --q "part=$PART&beat=$B" --out "$HERE/out/part$PART/$B.mp4"
done
