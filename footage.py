"""Stock footage for a short: search, look at the sheet, pick.

    python footage.py "P/E" take1.mp4                  search, download, make the sheet
    python footage.py "P/E" take1.mp4 --pick 1b 2a     record Sydney's choices
    python footage.py "P/E" take1.mp4 --add 2 clip.mp4 --source URL     a clip got by hand

The moments come from "footage" in work/plans/<stem>.json. build_short.py renders only
approved clips.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from factory import VIDEO_EXTS, resolve_episodes
from fx.footage import FootageError, load_record, move, save_record, sync
from fx.stock import api_key, download, get, search

ROOT = Path(__file__).resolve().parent
PER_MOMENT = 3          # downloads per moment
THUMB, LABEL = 240, 260
SLOTS = {"split": (1080, 960), "overlay": (1080, 1920), "background": (900, 506)}


def thumb_size(layout: str) -> tuple[int, int]:
    """A thumbnail in the shape of the slot, so the sheet shows what the video will."""
    w, h = SLOTS.get(layout, SLOTS["overlay"])
    scale = THUMB / max(w, h)
    return round(w * scale / 2) * 2 if w < h else THUMB, THUMB if h > w else round(h * scale / 2) * 2


def _episode(name: str) -> Path:
    hits = resolve_episodes(name)
    if len(hits) != 1:
        sys.exit(f'"{name}" is {len(hits)} episodes: name one, as Project/Episode')
    return hits[0]


def _approve(moment: dict, **fields) -> None:
    keep = moment["candidates"]
    if moment["state"] == "approved":                 # a change of mind
        move(moment, "wanted")
        if keep:
            move(moment, "fetched", candidates=keep)
    move(moment, "approved", by_sydney=True, **fields)


def _keep(content: Path, src: Path, name: str) -> str:
    dst = content / "raw" / "footage" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst.relative_to(content).as_posix()


def _moment(moments: list[dict], number: str) -> dict:
    if not number.isdigit() or not 1 <= int(number) <= len(moments):
        sys.exit(f"no moment {number}: the plan has {len(moments)}")
    return moments[int(number) - 1]


def pick(content: Path, moments: list[dict], choices: list[str]) -> None:
    for choice in choices:
        parts = re.fullmatch(r"(\d+)([a-z])", choice.lower())
        if not parts:
            sys.exit(f"--pick takes a moment and a letter, like 1b, not {choice!r}")
        number, letter = parts.groups()
        moment = _moment(moments, number)
        c = next((c for c in moment["candidates"] if c["letter"] == letter), None)
        if not c:
            sys.exit(f"moment {number} has no clip {letter}: search first")
        file = _keep(content, content / c["file"], f"{number}-{c['id']}.mp4")
        _approve(moment, file=file, source_url=c["page"], creator=c["creator"])
        print(f"moment {number}  approved  {file}  (by {c['creator']}, {c['page']})")


def add(content: Path, moments: list[dict], number: str, path: str, source: str) -> None:
    moment, src = _moment(moments, number), Path(path)
    if not src.is_file() or src.suffix.lower() not in VIDEO_EXTS | {".webm"}:
        sys.exit(f"not a video file: {path}")
    file = _keep(content, src, f"{number}-{src.name}")
    _approve(moment, file=file, source_url=source)
    print(f"moment {number}  approved  {file}  ({source})")


def fetch_moments(content: Path, stem: str, moments: list[dict], layouts: list, key: str, fetch) -> int:
    failed = 0
    for number, moment in enumerate(moments, 1):
        if moment["state"] != "wanted":
            continue
        try:
            w, h = SLOTS.get(layouts[number - 1], SLOTS["overlay"])
            hits = search(moment["query"], key, content / "work" / "footage" / "cache", fetch=fetch,
                          portrait_first=h > w)
            found = []
            for letter, h in zip("abc", hits[:PER_MOMENT]):
                dst = content / "raw" / "footage" / "candidates" / f"{number}{letter}-{h['id']}.mp4"
                if not dst.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    part = dst.with_suffix(".part")
                    part.write_bytes(download(h["url"], fetch))
                    part.replace(dst)
                found.append({**h, "letter": letter, "file": dst.relative_to(content).as_posix()})
            move(moment, "fetched", candidates=found)
            print(f"moment {number}  {len(found)} clips for {moment['query']!r}")
        except FootageError as e:
            failed += 1
            print(f"moment {number}  FAILED  {moment['query']!r}: {e}")
        save_record(content, stem, moments)
    return failed


def _frame(video: Path, at: float, out: Path, size: tuple[int, int]) -> Image.Image:
    w, h = size
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                    "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                           f"pad={THUMB}:{THUMB}:(ow-iw)/2:(oh-ih)/2", str(out)], check=True)
    with Image.open(out) as im:
        return im.convert("RGB")


def sheet(content: Path, stem: str, moments: list[dict], layouts: list) -> Path | None:
    """One picture: a row per candidate, three frames each."""
    rows = [(n, m, c) for n, m in enumerate(moments, 1) if m["state"] == "fetched" for c in m["candidates"]]
    if not rows:
        return None
    page = Image.new("RGB", (LABEL + 3 * THUMB, len(rows) * (THUMB + 8)), "white")
    draw = ImageDraw.Draw(page)
    with tempfile.TemporaryDirectory() as tmp:
        for row, (number, moment, c) in enumerate(rows):
            y = row * (THUMB + 8)
            text = (f"{number}{c['letter']}   {c['source']}\n{c['creator']}\n{c['width']}x{c['height']}"
                    f"   {c['duration']}s\n\n{moment['query']}")
            draw.multiline_text((12, y + 20), text, fill="black", font_size=20)
            for i, part in enumerate((0.2, 0.5, 0.8)):
                shot = _frame(content / c["file"], c["duration"] * part, Path(tmp) / "f.png",
                              thumb_size(layouts[number - 1]))
                page.paste(shot, (LABEL + i * THUMB, y))
    out = content / "work" / "footage" / f"{stem}.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out, quality=88)
    return out


def main(argv: list[str] | None = None, content: Path | None = None, fetch=get) -> int:
    ap = argparse.ArgumentParser(description="stock footage for a short")
    ap.add_argument("episode", help='"Project/Episode"')
    ap.add_argument("raw", help="video file name; its plan lists the moments")
    ap.add_argument("--pick", nargs="+", metavar="1b", help="Sydney's choices")
    ap.add_argument("--add", nargs=2, metavar=("N", "PATH"), help="approve a clip got by hand for moment N")
    ap.add_argument("--source", help="where an added clip came from")
    args = ap.parse_args(argv)
    if args.add and not args.source:
        ap.error("--add needs --source URL")

    content = content or _episode(args.episode)
    stem = Path(args.raw).stem
    plan_path = content / "work" / "plans" / f"{stem}.json"
    if not plan_path.is_file():
        sys.exit(f"no plan {plan_path}: run plan_edit.py first")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if not plan.get("footage"):
        sys.exit('the plan has no "footage" moments')
    moments = sync(load_record(content, stem), plan)
    save_record(content, stem, moments)
    layouts = [entry.get("layout") for entry in plan["footage"]]

    if args.pick or args.add:
        if args.pick:
            pick(content, moments, args.pick)
        if args.add:
            add(content, moments, args.add[0], args.add[1], args.source)
        save_record(content, stem, moments)
        return 0

    failed = 0
    if any(m["state"] == "wanted" for m in moments):
        key = api_key(root=ROOT)
        if not key:
            print("no PIXABAY_API_KEY: put it in .env, "
                  "or add clips by hand with --add N PATH --source URL")
            return 1
        failed = fetch_moments(content, stem, moments, layouts, key, fetch)
    if out := sheet(content, stem, moments, layouts):
        print(f"sheet  {out}")
        print("check: no logos or brands, and nobody recognisable shown badly. Then --pick 1a 2b")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
