"""Have a Gemini model watch a finished short and write a viewer's review.

    python review.py path/to/video.mp4                 writes video.review.md and .review.json beside it
    python review.py video.mp4 --model gemini-x-flash  a model by name (default: newest Flash)
    python review.py video.mp4 --fps 4                 frames sampled per second (default 2)

The key is GOOGLE_API_KEY in .env (GEMINI_API_KEY also works); the script reads it itself.
On the free tier Google may use the upload to improve its products: review only videos
that will be posted anyway, never client footage. The upload is deleted after the review.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fx.review import DEFAULT_FPS, ReviewError, find_key, markdown, prompt, watch

ROOT = Path(__file__).resolve().parent


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--model")
    ap.add_argument("--fps", type=float, default=DEFAULT_FPS)
    args = ap.parse_args(argv)

    if not args.video.is_file():
        print(f"no such video: {args.video}")
        return 1
    key = find_key(ROOT)
    if not key:
        print("no GOOGLE_API_KEY: put it in .env")
        return 1
    template = json.loads((ROOT / "template-short" / "template.json").read_text(encoding="utf-8"))
    print(f"uploading {args.video.name} to Gemini (free tier: Google may use it)")
    try:
        review, model = watch(args.video, key, prompt(template), args.model, args.fps)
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
