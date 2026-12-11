"""Stock footage moments: what a plan asks for and what Sydney approved.

One moment per plan["footage"] entry, stored in <episode>/work/footage/<stem>.json.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from fx.effects import MIN_HOLD, word_span

STATES = ("wanted", "fetched", "approved")
MOVES = {"wanted": {"fetched", "approved"}, "fetched": {"approved", "wanted"}, "approved": {"wanted"}}
SAME = ("first", "last", "query")   # change one of these and the moment starts again
LAYOUTS = ("split", "overlay", "background")
CORNERS = ("bottom-right", "top-left")    # overlay moments take these in turn
LOOKS = ("grey-dots", "natural")
W, H, FPS = 1080, 1920, 30
CARD_BOTTOM, CARD_MIN = 1600, 300     # below this the app's own text sits; smaller is unreadable


class FootageError(Exception):
    pass


def record_file(content: Path, stem: str) -> Path:
    return content / "work" / "footage" / f"{stem}.json"


def load_record(content: Path, stem: str) -> list[dict]:
    f = record_file(content, stem)
    return json.loads(f.read_text(encoding="utf-8"))["moments"] if f.exists() else []


def save_record(content: Path, stem: str, moments: list[dict]) -> None:
    f = record_file(content, stem)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"moments": moments}, indent=1, ensure_ascii=False), encoding="utf-8")


def _blank(entry: dict) -> dict:
    return {"state": "wanted", "first": entry.get("first"), "last": entry.get("last", entry.get("first")),
            "query": entry.get("query"), "candidates": [], "file": None, "source_url": None, "creator": None}


def sync(moments: list[dict], plan: dict) -> list[dict]:
    """One moment per plan entry, keeping what still asks for the same thing."""
    left = list(moments)
    out = []
    for entry in plan.get("footage", []):
        new = _blank(entry)
        old = next((m for m in left if all(m[k] == new[k] for k in SAME)), None)
        if old:
            left.remove(old)
        out.append(old or new)
    return out


def move(moment: dict, to: str, *, candidates: list | None = None, file: str | None = None,
         source_url: str | None = None, creator: str | None = None, by_sydney: bool = False) -> None:
    """The only way a moment changes state."""
    now = moment["state"]
    if to not in MOVES.get(now, set()):
        raise FootageError(f"{moment['query']!r}: cannot move from {now} to {to}")
    if to == "wanted":
        moment.update(candidates=[], file=None, source_url=None, creator=None)
    elif to == "fetched":
        if not candidates:
            raise FootageError(f"{moment['query']!r}: nothing found, try another query")
        moment["candidates"] = candidates
    else:
        if not by_sydney:
            raise FootageError(f"{moment['query']!r}: only Sydney approves a clip")
        if not file:
            raise FootageError(f"{moment['query']!r}: no file")
        moment.update(file=file, source_url=source_url, creator=creator)
    moment["state"] = to


@dataclass(frozen=True)
class FootageEvent:
    name: str            # always "footage", so the pacing check can read it like an effect
    start: float
    end: float
    layout: str
    corner: str | None
    look: str
    query: str
    file: str | None     # set once Sydney approved a clip
    number: int          # 1-based place in the plan


def _one_of(value: str, known: tuple, number: int, what: str) -> str:
    if value not in known:
        raise FootageError(f"footage {number}: {what} must be one of {', '.join(known)}, not {value!r}")
    return value


def resolve_footage(plan: dict, words: list[dict], segs: list, moments: list[dict]) -> list[FootageEvent]:
    total = segs[-1].at + segs[-1].length if segs else 0.0
    events, overlays = [], 0
    for number, (entry, moment) in enumerate(zip(plan.get("footage", []), moments), 1):
        label = f"footage {number}"
        if not entry.get("query"):
            raise FootageError(f"{label}: needs a query")
        layout = _one_of(entry.get("layout"), LAYOUTS, number, "layout")
        look = _one_of(entry.get("look", LOOKS[0]), LOOKS, number, "look")
        corner = None
        if layout == "overlay":
            corner = _one_of(entry.get("corner", CORNERS[overlays % 2]), CORNERS, number, "corner")
            overlays += 1
        elif "corner" in entry:
            raise FootageError(f"{label}: only the overlay layout has a corner")
        start, end = word_span(label, entry, words, segs)
        end = min(max(end, start + MIN_HOLD), total)
        events.append(FootageEvent("footage", round(start, 3), round(end, 3), layout, corner, look,
                                   entry["query"], moment["file"], number))
    return events


def boxes(layout: str, corner: str | None, ay: float) -> dict:
    """Where footage and speaker go (x, y, w, h), and how low captions may sit.
    ay is the height of the face in the 1080x1920 shot."""
    full = [0, 0, W, H]
    b = {"footage": full, "speaker": full, "cropY": 0, "captionBottom": 1382}    # 72% of the height
    if layout == "split":
        b.update(footage=[0, 0, W, H // 2], speaker=[0, H // 2, W, H // 2],
                 cropY=round(min(max(ay - 384, 0), H // 2)), captionBottom=1040)
    elif layout == "overlay" and corner == "bottom-right":
        b.update(speaker=[480, 960, 540, 960], captionBottom=960)      # inset from the app buttons
    elif layout == "overlay":
        b.update(speaker=[0, 120, 540, 960])
    else:                                                              # a card below the chin
        top = round(max(min(max(ay + 330, 880), 1060), ay + 250))      # the chin is about ay + 250
        h = min(506, CARD_BOTTOM - top) // 2 * 2
        if h < CARD_MIN:
            raise FootageError("no room for a card under the face: use split or overlay")
        w = round(h * 16 / 9) // 2 * 2 if h < 506 else 900
        b.update(footage=[(W - w) // 2, top, w, h])
    return b


def conform(src: Path, dst: Path, w: int, h: int, seconds: float) -> None:
    """The clip as its slot needs it: filled, 30 fps, silent, looped if short."""
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1", "-i", str(src),
                    "-t", f"{seconds:.3f}", "-an",
                    "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={FPS}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", str(dst)],
                   check=True)
