"""Have a Gemini model watch a finished short and write a viewer's review.

    python review.py path/to/video.mp4                 writes video.review.md and .review.json beside it
    python review.py video.mp4 --model gemini-x-flash  a model by name (default: newest Flash)
    python review.py video.mp4 --fps 4                 frames sampled per second (default 2)
    python review.py reel.mp4 --public                 a video outside exports/ that is public on purpose

The key is GOOGLE_API_KEY in .env (GEMINI_API_KEY also works); the script reads it itself.
On the free tier Google may use the upload to improve its products, so only a video in an
exports/ folder is sent (fx/gemini.py check_sendable), never raw takes, captures or client
footage. The upload is deleted after the review.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from fx.review import DEFAULT_FPS, ReviewError, check_sendable, find_key, markdown, prompt, watch

ROOT = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--model")
    ap.add_argument("--fps", type=float, default=DEFAULT_FPS)
    ap.add_argument("--public", action="store_true",
                    help="the video is outside exports/ but public on purpose (never _captures/)")
    args = ap.parse_args(argv)

    if not args.video.is_file():
        print(f"no such video: {args.video}")
        return 1
    try:
        check_sendable(args.video, args.public)     # before anything else: never upload a raw take
    except ReviewError as e:
        print(f"not sent: {e}")
        return 1
    key = find_key(ROOT)
    if not key:
        print("no GOOGLE_API_KEY: put it in .env")
        return 1
    template = json.loads((ROOT / "template-short" / "template.json").read_text(encoding="utf-8"))
    print(f"sending {args.video.name} to Gemini (free tier: Google may use it)", flush=True)
    t0 = time.time()

    def log(step: str) -> None:
        print(f"{time.time() - t0:5.0f}s  {step}", flush=True)
    try:
        review, model = watch(args.video, key, prompt(template), args.model, args.fps, args.public, log)
    except ReviewError as e:
        print(f"review failed: {e}")
        return 1
    base = args.video.with_suffix("")
    base.with_name(base.name + ".review.json").write_text(
        json.dumps({"model": model, **review}, indent=1, ensure_ascii=False), encoding="utf-8")
    page = base.with_name(base.name + ".review.md")
    page.write_text(markdown(review, args.video.name, model), encoding="utf-8")
    print(f"model  {model}\nnotes  {len(review['notes'])}\nreview {page}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
