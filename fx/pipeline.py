"""The remotion engine: base.mp4 -> cut-out frames -> Remotion -> audio.

Everything lives in <episode>/work/projects/<name>/.fx, which survives a rebuild
(make_project keeps dot folders), so a stopped cut-out run resumes.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import build_short as bs
from fx.footage import FootageError, boxes, conform
from fx.looks import needs_matte
from fx.matte import VERSION as MATTE_VERSION
from fx.moods import load_moods
from fx.overlays import focus_event, load_fx

REMOTION = bs.ROOT / "remotion"
VENV_PY = bs.ROOT / "tools" / "venv-matte" / "Scripts" / "python.exe"
# Generated once in Google Flow, reused by every video (hand on a black background).
HAND = bs.ROOT / "fx-assets" / "phantom-hand.mp4"


def cover(seg, info: dict) -> tuple[int, int, int, int]:
    """(crop_x, crop_y, anchor_x, anchor_y) to fill 1080x1920. seg.ax/ay are in
    the padded view; the crop follows them and never leaves the picture."""
    W, H, sw, sh = bs.W, bs.H, info["width"], info["height"]
    fit, fill = min(W / sw, H / sh), max(W / sw, H / sh)
    fx = (seg.ax - (W - sw * fit) / 2) / fit * fill
    fy = (seg.ay - (H - sh * fit) / 2) / fit * fill
    cx = min(max(0, fx - W / 2), max(0, sw * fill - W))
    cy = min(max(0, fy - H / 2), max(0, sh * fill - H))
    ax, ay = min(max(0, fx - cx), W), min(max(0, fy - cy), H)
    return round(cx), round(cy), round(ax), round(ay)


# HDR phone footage (PQ or HLG) is tone mapped to normal colour first, as kajisho5/ffmpeg-skill does.
HDR_TRANSFERS = ("smpte2084", "arib-std-b67")
TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def hdr_filter(info: dict) -> str:
    return TONEMAP if info.get("transfer") in HDR_TRANSFERS else ""


def make_base(raw: Path, segs: list, dst: Path) -> None:
    """The kept segments, back to back: silent, upright, 1080x1920, 30 fps.
    Cropped only when the source is not 9:16."""
    W, H, FPS = bs.W, bs.H, bs.FPS
    info = bs.probe(raw)
    inputs, graph = [], []
    for i, s in enumerate(segs):
        frames = round(s.length * FPS)
        x, y, *_ = cover(s, info)
        inputs += ["-ss", f"{s.src_in}", "-t", f"{s.length + 0.5:.3f}", "-i", str(raw)]
        graph.append(f"[{i}:v]{hdr_filter(info)}scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:{x}:{y},"
                     f"setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=1,"
                     f"trim=end_frame={frames},setpts=PTS-STARTPTS[v{i}]")
    graph.append("".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[v]")
    dst.parent.mkdir(parents=True, exist_ok=True)
    script = dst.with_suffix(".graph")
    script.write_text(";\n".join(graph), encoding="utf-8")
    bs.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs,
            "-/filter_complex", script.name, "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "14", "-pix_fmt", "yuv420p",
            *(["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"] if hdr_filter(info) else []),
            str(dst.resolve())], cwd=dst.parent)


def frame_ids(segs: list, info: dict) -> list[str]:
    """One id per film frame: the source frame it shows and how it is cropped."""
    ids = []
    for s in segs:
        x, y, *_ = cover(s, info)
        first = round(s.src_in * bs.FPS)
        ids += [f"{first + k}:{x}:{y}" for k in range(round(s.length * bs.FPS))]
    return ids


def reuse_frames(old: Path, new: Path, settings: str, ids: list[str]) -> int:
    """Hardlink frames of an earlier cut-out that show the same source frame."""
    index = old / "index.json"
    if not index.exists():
        return 0
    meta = json.loads(index.read_text(encoding="utf-8"))
    if meta["settings"] != settings:
        return 0
    have = {i: old / f"{n:06d}.webp" for n, i in enumerate(meta["ids"], 1)}
    linked = 0
    for n, i in enumerate(ids, 1):
        src, dst = have.get(i), new / f"{n:06d}.webp"
        if src and src.exists() and not dst.exists():
            bs.link_or_copy(src, dst)
            linked += 1
    return linked


def cutout_verdict(stats: dict, limit: float) -> tuple[bool, str]:
    if stats["empty"] == 0 and stats["jitter"] <= limit:
        return True, "used"
    return False, (f"fallback: {stats['empty']} empty frames, edge jitter {stats['jitter']:.3f} "
                   f"(limit {limit})")


def cut_speaker(raw: Path, segs: list, work: Path) -> tuple[str, dict]:
    """Matte base.mp4 into work/cut-<key>/. Returns (folder name, stats).
    A recut reuses every frame already matted; old folders go only after the
    new one is complete."""
    cfg, stat = bs.CFG["fx"], raw.stat()
    ids = frame_ids(segs, bs.probe(raw))
    settings = json.dumps([raw.name, stat.st_size, stat.st_mtime_ns,
                           cfg["matte_model"], cfg["smooth"], cfg["choke"], MATTE_VERSION])
    cut = work / f"cut-{hashlib.sha1(json.dumps([settings, ids]).encode()).hexdigest()[:12]}"
    done = cut / "stats.json"
    if done.exists():
        return cut.name, json.loads(done.read_text(encoding="utf-8"))
    cut.mkdir(parents=True, exist_ok=True)
    older = [d for d in work.glob("cut-*") if d != cut]
    reused = sum(reuse_frames(d, cut, settings, ids) for d in older)
    (cut / "index.json").write_text(json.dumps({"settings": settings, "ids": ids}), encoding="utf-8")
    frames = work / "frames"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir(parents=True)
    bs.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(work / "base.mp4"),
            "-q:v", "2", str(frames / "%06d.jpg")])
    count = len(list(frames.glob("*.jpg")))
    todo = count - len(list(cut.glob("*.webp")))
    print(f"  cut-out  {todo} of {count} frames with {cfg['matte_model']} "
          f"({reused} reused, about {todo / bs.FPS * 23 / 60:.0f} min)", flush=True)
    breaks, at = [], 1
    for s in segs[:-1]:
        at += round(s.length * bs.FPS)
        breaks.append(str(at))
    res = subprocess.run([str(VENV_PY), "-m", "fx.matte", str(frames), str(cut), cfg["matte_model"],
                          str(cfg["smooth"]), str(cfg["choke"]), ",".join(breaks)],
                         cwd=bs.ROOT, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"cut-out failed (rerun to resume):\n{res.stderr[-1500:]}")
    stats = json.loads(res.stdout.strip().splitlines()[-1])
    done.write_text(json.dumps(stats), encoding="utf-8")
    shutil.rmtree(frames)
    for old in older:
        shutil.rmtree(old)
    return cut.name, stats


def head_top(cut_dir: Path, first: int, last: int) -> float:
    """Where the head starts (0 = top of frame), from the middle of the picture."""
    tops = []
    for n in sorted({first, (first + last) // 2, last}):
        f = cut_dir / f"{n:06d}.webp"
        if not f.exists():
            continue
        with Image.open(f) as im:
            alpha = np.asarray(im.convert("RGBA"))[..., 3]
        h, w = alpha.shape
        rows = np.flatnonzero((alpha[:, int(w * 0.3):int(w * 0.7)] > 127).any(axis=1))
        if rows.size:
            tops.append(rows[0] / h)
    return float(np.median(tops)) if tops else 0.24


def stage_effects(content: Path, work: Path, events: list) -> list[dict]:
    """Put what the effects read into the render folder. One dict per event:
    its pictures, the still a torn page is made of, the hand frames."""
    staged = work / "fx"
    shutil.rmtree(staged, ignore_errors=True)
    staged.mkdir(parents=True)
    names: dict[str, str] = {}
    extras = []
    for e in events:
        extra: dict = {"assets": []}
        for a in e.assets:
            if a not in names:
                names[a] = f"fx/{len(names)}{Path(a).suffix.lower()}"
                bs.link_or_copy(content / a, work / names[a])
            extra["assets"].append(names[a])
        if e.name in ("tear-away", "tear-paper") and e.page:
            # the page is a picture from the plan (what the viewer saw before this piece)
            extra["still"] = f"fx/page{Path(e.page).suffix.lower()}"
            extra["page"] = True
            bs.link_or_copy(content / e.page, work / extra["still"])
        elif e.name in ("tear-away", "tear-paper"):
            frame = max(0, round(e.start * bs.FPS) - 1)   # the last frame before the tear
            extra["still"] = f"fx/still-{frame}.jpg"
            bs.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(work / "base.mp4"),
                    "-vf", f"select=eq(n\\,{frame})", "-frames:v", "1", "-q:v", "2",
                    str(work / extra["still"])])
        if e.name == "phantom-hand":
            if not HAND.is_file():
                sys.exit(f"phantom-hand needs {HAND.relative_to(bs.ROOT)} (a Google Flow clip on black)")
            hand = staged / "hand"
            if not hand.exists():
                hand.mkdir()
                bs.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(HAND),
                        "-vf", "fps=24", "-q:v", "3", str(hand / "%06d.jpg")])
            extra["hand"] = {"dir": "fx/hand", "frames": len(list(hand.glob("*.jpg")))}
        extras.append(extra)
    return extras


def stage_footage(content: Path, work: Path, segs: list, foot: list) -> list[dict]:
    """Put each approved clip into the render folder, sized for its slot."""
    (work / "fx").mkdir(parents=True, exist_ok=True)
    out = []
    for e in foot:
        under = [s.ay for s in segs if s.at < e.end and s.at + s.length > e.start]
        # A card must clear the face in every cut it covers, so it follows the lowest one.
        ay = max(under) if e.layout == "background" else float(np.median(under))
        try:
            slot = boxes(e.layout, e.corner, float(ay))
        except FootageError as err:
            sys.exit(f"footage {e.number}: {err}")
        name = f"fx/footage-{e.number}.mp4"
        frames = max(1, round(e.end * bs.FPS) - round(e.start * bs.FPS))
        conform(content / e.file, work / name, slot["footage"][2], slot["footage"][3], frames / bs.FPS)
        out.append({"start": e.start, "end": e.end, "layout": e.layout, "look": e.look,
                    "src": name, "boxes": slot})
    return out


def bare_props(props: dict) -> dict:
    """The picture alone, for the page a tear is made of: no text, but the same colour."""
    return {**props, "cues": [], "effects": [], "footage": []}


def write_props(proj: Path, segs: list, cues: list, events: list, look: dict,
                cut: str | None, matte_ok: bool, extras: list[dict] | None = None,
                footage: list[dict] | None = None, moods: list = (), tagged: list[dict] = (),
                focus: list[tuple[float, float]] | None = None,
                strip: dict | None = None, loop: dict | None = None) -> Path:
    FPS, work = bs.FPS, proj / ".fx"
    info_frames = sum(round(s.length * FPS) for s in segs)
    effects = []
    for e, extra in zip(events, extras or [{} for _ in events]):
        fx = {"name": e.name, "start": e.start, "end": e.end, "text": e.text, **extra,
              **getattr(e, "extra", {})}
        if e.name == "text-behind" and cut and matte_ok:
            fx["headTop"] = round(head_top(work / cut, int(e.start * FPS) + 1, int(e.end * FPS)), 3)
        effects.append(fx)
    props = {
        "durationInFrames": info_frames, "base": "base.mp4", "cutDir": cut, "matteOk": matte_ok,
        "look": look, "effects": effects, "footage": footage or [],
        "moods": [{"start": m.start, "end": m.end, "name": m.name, **load_moods()[m.name]} for m in moods],
        "framing": [{"start": s.at, "zoom": s.zoom, "punch": s.punch, "ax": s.ax, "ay": s.ay}
                    for s in segs],
        "cues": [{"start": c.start, "end": c.end,
                  "words": [_tagged({"t": t, "text": w, "em": em}, tagged) for t, w, em in c.words]}
                 for c in cues],
        "focus": focus_event(focus, **load_fx()["focus"]) if focus else None,
        # Captions stop where the outro line starts: it repeats what is said (issue #21).
        "captionsUntil": next((e.start for e in events if e.name == "caption-arrow"), None),
        # The icon strip and the open-loop ring (issue #16), drawn above the captions.
        "strip": strip,
        "loop": loop,
    }
    path = work / "props.json"
    path.write_text(json.dumps(props, indent=1, ensure_ascii=False), encoding="utf-8")
    return path


def _tagged(word: dict, spans) -> dict:
    """A caption word inside a tagged span (issue #18) carries that span's colour."""
    for s in spans:
        if s["start"] <= word["t"] < s["end"]:
            return {**word, "color": s["color"]}
    return word


def render_remotion(content: Path, proj: Path, raw: Path, segs: list, cues: list, events: list,
                    look: dict, music: Path | None, out: Path, foot: list = (), moods: list = (),
                    tagged: list[dict] = (), focus: list[tuple[float, float]] = (),
                    strip: dict | None = None, loop: dict | None = None) -> str:
    """Render to `out`. Returns what happened to the cut-out."""
    work = proj / ".fx"
    work.mkdir(exist_ok=True)
    info = bs.probe(raw)
    make_base(raw, segs, work / "base.mp4")
    # framing anchors move with the crop
    framed = []
    for s in segs:
        *_, ax, ay = cover(s, info)
        framed.append(bs.Seg(s.src_in, s.src_out, at=s.at, words=s.words, zoom=s.zoom,
                             punch=s.punch, ax=ax, ay=ay, face=s.face))
    if look["backdrop"] == "image":
        picture = content / look["image"]
        bs.link_or_copy(picture, work / f"backdrop{picture.suffix}")
        look = {**look, "image": f"backdrop{picture.suffix}"}
    cut, ok, note = None, False, "not needed"
    if needs_matte(look, [e.name for e in events] + [f"footage:{f.layout}" for f in foot]
                   + ["mood"] * len(moods)):
        cut, stats = cut_speaker(raw, segs, work)
        ok, note = cutout_verdict(stats, bs.CFG["fx"]["jitter_limit"])
        if not ok:
            print(f"  WARNING  cut-out not used with the {look['name']} look: the room is not dimmed or "
                  f"blurred, text is in front, and a mood darkens the face too. {note}")
    extras = stage_effects(content, work, events)
    if look.get("lut"):
        cube = bs.ROOT / look["lut"]
        if not cube.is_file():
            sys.exit(f"the {look['name']} look needs {look['lut']}")
        (work / "fx").mkdir(exist_ok=True)
        shutil.copyfile(cube, work / "fx" / "look.cube")
        look = {**look, "lut": "fx/look.cube"}
    props = write_props(proj, framed, cues, events, look, cut, ok, extras,
                        stage_footage(content, work, framed, foot), moods, tagged, list(focus), strip, loop)
    silent = work / "silent.mp4"
    npx = shutil.which("npx") or "npx"
    stills = {x["still"] for x in extras if "still" in x and not x.get("page")}
    if stills:
        # The torn page is the finished picture (look and camera included), without text.
        bare = work / "props-bare.json"
        bare.write_text(json.dumps(bare_props(json.loads(props.read_text(encoding="utf-8")))), encoding="utf-8")
        for still in sorted(stills):
            frame = int(Path(still).stem.split("-")[1])
            bs.run([npx, "remotion", "still", "src/index.tsx", "Short", str(work / still),
                    f"--public-dir={work}", f"--props={bare}", f"--frame={frame}",
                    "--image-format=jpeg", "--gl=angle", "--log=error"], cwd=REMOTION)
    bs.run([npx, "remotion", "render", "src/index.tsx", "Short", str(silent),
            f"--public-dir={work}", f"--props={props}", "--concurrency=4", "--crf=16",
            "--muted", "--gl=angle", "--log=error"], cwd=REMOTION)
    bs.mux_audio(proj, silent, segs, music, out)
    return note
