#!/bin/sh
# Ep3 Part 3 paper-desk inserts and effects track. Run from ep3-paper/ (Git Bash):
#   sh tools/build.sh            then, from Ep3/work:  EP3_MG=ep3-paper python tools/assemble.py 3
# Needs: npm install (once), the Pexels clips hardlinked into public/ (see ../../raw/pexels/sources.txt),
# public/paper.png, and the remotion pieces built (their lengths set where the voiceover starts).
set -e
python tools/paper.py
python tools/timeline.py
python tools/spec.py
npx remotion bundle src/index.tsx --out-dir=build --log=error
npx remotion render build Paper out/paper_full.mp4 --concurrency=4 --crf=16 --muted --gl=angle --log=error
python tools/split.py
# reel length, voiceover start, then the bumper and outro tears and the hook's text landing (reel seconds)
python tools/sfx.py 91.6 11.867 ../cuts/part3_sfx.wav rip:4.967 rip:83.8 hit:2.387
