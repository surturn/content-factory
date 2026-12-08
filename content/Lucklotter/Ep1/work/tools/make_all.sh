#!/bin/sh
# Rebuild the Lucklotter Ep1 rough cut from scratch (run from anywhere, Git Bash).
# Needs: ffmpeg with h264_nvenc, Python 3.12 with numpy, opencv-python, pillow, edge-tts.
# src/ holds copies of the raw clips (F1, F3, F4, F5A, F7). The raw folder is never touched.
set -e
cd "$(dirname "$0")/.."
python tools/vo.py      # v6 narration (edge-tts Andrew, tone map), cues and time warp -> audio/vo/
python tools/audio.py   # music bed, SFX, mix at -14 LUFS -> VO_v7.wav, music_sfx_v7.wav, audio/mix_v7.wav
python tools/build.py   # picture, captions, SRT, graphics clips, final muxed MP4s
# Alternate hooks: HOOK=B python tools/build.py   (B: "Nobody cancels...", C: "KES 20,800 walked out...")
# Timing of sync points lives in tools/config.py.
