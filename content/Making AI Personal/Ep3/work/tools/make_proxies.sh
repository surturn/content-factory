#!/usr/bin/env bash
# Ep3 step 1: autorotated H.264 proxies (1080x1920, 30 fps) + 48 kHz WAV audio.
# Originals are only read. Outputs go to proxies/ and audio/.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p proxies audio
slug() { echo "$1" | tr 'A-Z ' 'a-z_' | tr -d '()' ; }
for f in "../raw/Part 1"/*.mp4 "../raw/part 2"/*.mp4 "../raw/part 3"/*.mp4; do
  part=$(slug "$(basename "$(dirname "$f")")"); name=$(slug "$(basename "$f" .mp4)")
  out="proxies/${part}__${name}.mp4"; wav="audio/${part}__${name}.wav"
  [ -f "$wav" ] || ffmpeg -nostdin -v error -y -i "$f" -vn -ac 1 -ar 48000 -c:a pcm_s16le "$wav"
  [ -f "$out" ] && continue
  # ffmpeg autorotates from the display matrix by default; lanczos scale + light sharpen; pad, never crop.
  vf="scale=1080:1920:flags=lanczos:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=30"
  case "$name" in screen_recording*) ;; *) vf="$vf,unsharp=5:5:0.6:5:5:0.0";; esac
  ffmpeg -nostdin -v error -y -i "$f" -vf "$vf" -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p \
    -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$out"
  echo "ok $out"
done
