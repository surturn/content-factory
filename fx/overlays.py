"""Overlay builders shared by both engines: seconds in, one event dict out.

The remotion engine gets the seconds from the plan's word indices (fx/effects.py)
and writes the dict into props.json. A hand-made Lemo-Opuscar page gets them
from its own film.json (film_time below) in its build.py, puts the dicts in
film["fx"], and draws them with fx/lemo/kit.js. All timing is worked out here;
the renderers only look values up by time.
"""
from __future__ import annotations

import difflib
import json
import math
import re
from pathlib import Path

FPS = 30
HOLD = 1.2           # seconds a landed number stays up, so it can be read
MAX_LABEL = 24
MAX_COLOURS = 6
MIN_CONTRAST = 4.5   # WCAG AA for normal text
TEMPLATE = Path(__file__).resolve().parents[1] / "template-short" / "template.json"


class OverlayError(Exception):
    pass


def _norm(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


def film_time(film: dict, seg_id: str, word: str, n: int = 0, edge: str = "s") -> float:
    """Film time of the n-th `word` in segment `seg_id` of a Lemo film.json,
    matched like the pages' at(): lower case, letters and digits only.
    edge "s" is the word's start, "e" its end."""
    if edge not in ("s", "e"):
        raise OverlayError(f'edge must be "s" or "e", not {edge!r}')
    seg = next((s for s in film.get("segs", []) if s.get("id") == seg_id), None)
    hits = [w for w in (seg or {}).get("words", []) if _norm(w["w"]) == _norm(word)]
    if len(hits) <= n:
        raise OverlayError(f"no word {word!r} in segment {seg_id!r}"
                           + (f" (found {len(hits)}, wanted number {n + 1})" if hits else ""))
    return float(hits[n][edge])


def fmt_number(value: float, decimals: int = 0) -> str:
    """4921 -> "4,921". Not locale dependent: "," between thousands, "." for decimals."""
    text = f"{abs(value):,.{decimals}f}"
    return f"-{text}" if value < 0 and text.strip("0.,") else text


def counter_steps(start: float, land: float, frm: float, to: float, prefix: str = "",
                  suffix: str = "", decimals: int = 0, fps: int = FPS) -> list[list]:
    """[t, text] once a frame from start to land, easing out so the count slows
    into the spoken word. The last step is exactly [land, to]; repeats are dropped."""
    frames = max(1, round((land - start) * fps))
    steps: list[list] = []
    for i in range(frames + 1):
        p = i / frames
        t = land if i == frames else start + i / fps
        if i == frames:
            value = to
        else:
            # Round toward the start value, so the final number only shows on the word.
            raw, unit = frm + (to - frm) * (1 - (1 - p) ** 3), 10 ** decimals
            value = (math.floor if to > frm else math.ceil)(raw * unit) / unit
        text = f"{prefix}{fmt_number(value, decimals)}{suffix}"
        if not steps or steps[-1][1] != text:
            steps.append([round(t, 3), text])
    return steps


def counter_event(start: float, land: float, frm: float, to: float, end: float | None = None,
                  prefix: str = "", suffix: str = "", decimals: int = 0, label: str = "",
                  tag: str | None = None) -> dict:
    """A number that counts from `frm` at `start` and lands on `to` at `land`
    (the start of the word that says it), then holds until `end`."""
    end = land + HOLD if end is None else end
    if land <= start:
        raise OverlayError(f"lands at {land:.2f}s, before it starts at {start:.2f}s")
    if end < land:
        raise OverlayError(f"ends at {end:.2f}s, before it lands at {land:.2f}s")
    if frm == to:
        raise OverlayError(f"counts from {frm} to {to}: nothing to count")
    if decimals not in (0, 1, 2):
        raise OverlayError(f"decimals must be 0, 1 or 2, not {decimals!r}")
    if len(label) > MAX_LABEL:
        raise OverlayError(f"label is {len(label)} characters, at most {MAX_LABEL}")
    return {"name": "counter", "start": round(start, 3), "end": round(end, 3), "label": label,
            "tag": tag, "steps": counter_steps(start, land, frm, to, prefix, suffix, decimals)}


# --- palette (issue #18): one colour per source or section, the same all video long ----------

TAG_KEY = re.compile(r"^[a-z0-9][a-z0-9-]{0,23}$")
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def load_fx() -> dict:
    """template.json's fx block."""
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))["fx"]


def _hex6(colour: str) -> str:
    c = colour.lower().lstrip("#")
    return "#" + ("".join(ch * 2 for ch in c) if len(c) == 3 else c)


def _luminance(colour: str) -> float:
    def lin(v: int) -> float:
        s = v / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    c = _hex6(colour)
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: str, b: str) -> float:
    """WCAG 2 contrast ratio of two hex colours, 1 to 21."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def check_palette(palette: dict, ground: str) -> dict:
    """The plan's palette, checked: tag -> lowercase #rrggbb, readable on `ground`."""
    if len(palette) > MAX_COLOURS:
        raise OverlayError(f"palette has {len(palette)} colours; at most {MAX_COLOURS}, or no colour means anything")
    out = {}
    for tag, colour in palette.items():
        if not TAG_KEY.match(str(tag)):
            raise OverlayError(f"palette: {tag!r} is not a tag; use lowercase letters, digits and -, up to 24")
        if not isinstance(colour, str) or not HEX.match(colour):
            raise OverlayError(f"palette {tag!r}: {colour!r} is not a #rgb or #rrggbb colour")
        ratio = contrast(colour, ground)
        if ratio < MIN_CONTRAST:
            raise OverlayError(f"palette {tag!r}: {_hex6(colour)} is {ratio:.1f}:1 on {_hex6(ground)}, "
                               f"needs {MIN_CONTRAST}:1")
        out[tag] = _hex6(colour)
    return out


def tag_colour(tag: str | None, palette: dict, fallback: str) -> str:
    if tag is None:
        return fallback
    if tag not in palette:
        known = ", ".join(sorted(palette)) or "none, add a palette"
        raise OverlayError(f"tag {tag!r} is not in the palette; known: {known}")
    return palette[tag]


def tag_spans(spans: list[tuple[float, float, str]], palette: dict) -> list[dict]:
    """[(start, end, tag)] in seconds -> [{start, end, color}] sorted; spans may not overlap."""
    out = sorted(({"start": round(a, 3), "end": round(b, 3), "color": tag_colour(t, palette, "")}
                  for a, b, t in spans), key=lambda s: s["start"])
    for prev, cur in zip(out, out[1:]):
        if cur["start"] < prev["end"]:
            raise OverlayError(f"tagged words overlap at {cur['start']:.1f}s")
    return out


# --- focus (issue #20): dim and blur the picture behind a card, per moment ---------------

MAX_BLUR = 30
MAX_DIM = 0.8


def focus_keys(spans: list[tuple[float, float]], ramp: float) -> list[list[float]]:
    """[[t, amount], ...] that ramps 0 -> 1 into each span and back out, amount 0 to 1.
    Spans that overlap or touch merge; a short span ramps for half its length each way."""
    merged: list[list[float]] = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    keys: list[list[float]] = []
    for a, b in merged:
        r = min(ramp, (b - a) / 2)
        for t, k in ((a, 0), (a + r, 1), (b - r, 1), (b, 0)):
            point = [round(t, 3), k]
            # Times must rise strictly: remotion's interpolate() refuses a repeated time.
            if not keys or point[0] > keys[-1][0]:
                keys.append(point)
    return keys


def focus_event(spans: list[tuple[float, float]], blur: float = 12, dim: float = 0.45,
                ramp: float = 0.3) -> dict:
    """The picture behind the cards dims by `dim` and blurs by `blur` px inside `spans`."""
    if not 0 <= blur <= MAX_BLUR:
        raise OverlayError(f"focus blur is {blur}px; use 0 to {MAX_BLUR}")
    if not 0 <= dim <= MAX_DIM:
        raise OverlayError(f"focus dim is {dim}; use 0 to {MAX_DIM}, or the picture goes black")
    if not spans:
        raise OverlayError("focus needs at least one span")
    keys = focus_keys(spans, ramp)
    return {"name": "focus", "start": keys[0][0], "end": keys[-1][0], "keys": keys,
            "blur": blur, "dim": dim}


# --- caption arrow (issue #21): the outro points at the post caption ---------------------

MAX_ARROW_TEXT = 32
UI_BOTTOM = 0.88   # TikTok and Reels: the bottom bar starts about here
UI_RIGHT = 0.85    # and the right-hand buttons about here
HEAD = 46          # arrow head stroke length, px
HEAD_ANGLE = 28    # degrees either side of the shaft


def arrow_path(text: str, cfg: dict, W: int = 1080, H: int = 1920) -> dict:
    """The outro line, centred at cfg["text_y"], and one curved stroke from under it to
    cfg["tip"] (fractions of the frame), where the post caption sits."""
    tx, ty = cfg["tip"]
    if ty > UI_BOTTOM:
        raise OverlayError(f"arrow tip at {ty:.0%} of the height is under the app's bottom bar "
                           f"(keep it above {UI_BOTTOM:.0%})")
    if tx > UI_RIGHT:
        raise OverlayError(f"arrow tip at {tx:.0%} of the width is under the app's side buttons "
                           f"(keep it left of {UI_RIGHT:.0%})")
    size = cfg["size"]
    w, h = min(900, 0.62 * size * len(text)), 1.2 * size
    cy = cfg["text_y"] * H
    x0, y0, x1, y1 = W / 2 - w / 2, cy - h / 2, W / 2 + w / 2, cy + h / 2
    start = (x0 + 0.25 * w, y1 + 24)
    tip = (tx * W, ty * H)
    c1 = (start[0] - 120, start[1] + 140)
    c2 = (tip[0] + 60, tip[1] - 180)
    # The head's two strokes point back up the shaft, either side of its last direction.
    back = math.atan2(c2[1] - tip[1], c2[0] - tip[0])
    wing = [(tip[0] + HEAD * math.cos(back + s * math.radians(HEAD_ANGLE)),
             tip[1] + HEAD * math.sin(back + s * math.radians(HEAD_ANGLE))) for s in (1, -1)]
    pt = lambda p: [round(p[0]), round(p[1])]  # noqa: E731
    return {"curve": [pt(start), pt(c1), pt(c2), pt(tip)], "head": [pt(wing[0]), pt(tip), pt(wing[1])],
            "text_box": [round(x0), round(y0), round(x1), round(y1)]}


def caption_arrow_event(start: float, total: float, text: str, cfg: dict, tag: str | None = None) -> dict:
    """The video's last seconds: `text` with an arrow down to the post caption, held to the end."""
    if not text or len(text) > MAX_ARROW_TEXT or "\n" in text:
        raise OverlayError(f"caption-arrow text must be one line of 1 to {MAX_ARROW_TEXT} characters, "
                           f"not {text!r}")
    if start < total - cfg["last_seconds"]:
        raise OverlayError(f"starts at {start:.1f}s; it belongs in the last {cfg['last_seconds']:g} s "
                           f"(from {total - cfg['last_seconds']:.1f}s)")
    if total - start < 1.0:
        raise OverlayError(f"starts at {start:.1f}s, {total - start:.1f}s before the end; needs 1.0 s to be read")
    return {"name": "caption-arrow", "start": round(start, 3), "end": round(total, 3), "text": text,
            "tag": tag, "draw": cfg["draw"], "size": cfg["size"], "text_y": cfg["text_y"],
            **arrow_path(text, cfg)}


# --- interjection (issue #19): a viewer's question pops up between spoken lines -----------

MAX_BUBBLE_WORDS = 7
MAX_BUBBLE_CHARS = 40


def interjection_hold(text: str) -> float:
    """Seconds the bubble stays up: long enough to read, at least 1.4 s."""
    return round(max(1.4, 0.3 * len(text.split())), 3)


def interjection_event(start: float, text: str, tag: str | None = None) -> dict:
    """A grey "viewer" chat bubble with `text`, from `start` for interjection_hold(text)."""
    words = len(text.split())
    if not text.strip() or "\n" in text:
        raise OverlayError(f"interjection text must be one line, not {text!r}")
    if words > MAX_BUBBLE_WORDS:
        raise OverlayError(f"interjection has {words} words; at most {MAX_BUBBLE_WORDS}, or it is not read in time")
    if len(text) > MAX_BUBBLE_CHARS:
        raise OverlayError(f"interjection is {len(text)} characters; at most {MAX_BUBBLE_CHARS}")
    return {"name": "interjection", "start": round(start, 3), "end": round(start + interjection_hold(text), 3),
            "text": text, "tag": tag}


# --- icon strip and open-loop ring (issue #16) ---------------------------------------------

ICONS = Path(__file__).resolve().parents[1] / "fx-assets" / "icons.json"   # tools/make_icons.py
MAX_ICONS = 6
MAX_ICON_LABEL = 10


def load_icons() -> dict:
    """{name: svg} of the vendored Tabler outline icons."""
    return json.loads(ICONS.read_text(encoding="utf-8"))


def strip_event(items: list[tuple[float, str, str]], end: float, icons: dict) -> dict:
    """A light pill of black icons that tells the example story beat by beat. items are
    (t, icon, label): each icon pops in at t and stays until `end`."""
    if len(items) > MAX_ICONS:
        raise OverlayError(f"{len(items)} icons; at most {MAX_ICONS} fit across the frame")
    for (a, *_), (b, *_) in zip(items, items[1:]):
        if b < a:
            raise OverlayError(f"icons out of time order: one at {b:.1f}s comes after one at {a:.1f}s")
    for _, icon, label in items:
        if icon not in icons:
            close = difflib.get_close_matches(icon, icons, n=5, cutoff=0.4)
            hint = f"close: {', '.join(close)}" if close else "see fx-assets/icons.json"
            raise OverlayError(f"unknown icon {icon!r}; {hint} (add one with tools/make_icons.py)")
        if len(label) > MAX_ICON_LABEL:
            raise OverlayError(f"icon label {label!r} is {len(label)} characters; at most {MAX_ICON_LABEL}")
    return {"name": "icon-strip", "start": round(items[0][0], 3), "end": round(end, 3),
            "items": [{"t": round(t, 3), "icon": icon, "label": label.upper()} for t, icon, label in items],
            "svgs": {icon: icons[icon] for _, icon, _ in items}}


# The ring: one status type, one function that moves it (copied from fx/status.py).
LOOP_STATES = ("hidden", "opening", "spinning", "closing", "closed", "gone")
LOOP_MOVES = {
    "hidden": {"opening"},
    "opening": {"spinning"},
    "spinning": {"closing"},
    "closing": {"closed"},
    "closed": {"gone"},
    "gone": set(),
}
LOOP_DRAW = 0.4    # s to draw the ring in, and to close it
LOOP_HOLD = 1.0    # s from the close until it fades
LOOP_FADE = 0.4    # s it takes to go
MIN_OPEN = 1.4     # s from open to close: draw-in plus at least 1 s of spinning


def move_loop(state: str, to: str) -> str:
    """The ring's next state; refuses any move not in LOOP_MOVES. No state moves back."""
    if to not in LOOP_MOVES.get(state, set()):
        raise OverlayError(f"loop: cannot go from {state} to {to}")
    return to


def loop_timeline(open_t: float, close_t: float, total: float) -> list[dict]:
    """[{t, state}] from hidden to gone, built only through move_loop. Entries past the end
    of the video are left out."""
    if open_t < 0 or close_t >= total:
        raise OverlayError(f"loop opens at {open_t:.1f}s and closes at {close_t:.1f}s; "
                           f"both must be inside the video (0 to {total:.1f}s)")
    if close_t < open_t + MIN_OPEN:
        raise OverlayError(f"loop closes {close_t - open_t:.1f} s after it opens; "
                           f"it must stay open at least {MIN_OPEN} s")
    state, timeline = "hidden", []
    for t, to in ((open_t, "opening"), (open_t + LOOP_DRAW, "spinning"), (close_t, "closing"),
                  (close_t + LOOP_DRAW, "closed"), (close_t + LOOP_HOLD, "gone")):
        state = move_loop(state, to)
        if t < total:
            timeline.append({"t": round(t, 3), "state": state})
    return timeline


def loop_event(open_t: float, close_t: float, total: float) -> dict:
    """A red ring that spins while a question is open and closes on its payoff."""
    return {"name": "loop", "start": round(open_t, 3),
            "end": round(min(total, close_t + LOOP_HOLD + LOOP_FADE), 3),
            "timeline": loop_timeline(open_t, close_t, total)}


# --- verdict stamp (issue #23) ---------------------------------------------------------------

# How far a demo or claim on screen was checked. Each colour is at least 4.5:1 on #0B0C0E.
VERDICTS = {"VERIFIED": "#2EC27E", "UNVERIFIED": "#FFB020", "SATIRE": "#B57BFF", "OPINION": "#4DA3FF"}
MIN_VERDICT = 1.5        # s on screen, to be read
MAX_VERDICT_NOTE = 28    # characters in the small line under the stamp


def verdict_event(start: float, end: float, verdict: str, note: str = "") -> dict:
    """A stamp at the top right that says how far the demo or claim under it was checked."""
    key = (verdict or "").upper()
    if key not in VERDICTS:
        raise OverlayError(f"unknown verdict {verdict!r}; use one of {', '.join(VERDICTS)}")
    if end - start < MIN_VERDICT:
        raise OverlayError(f"verdict shows {end - start:.1f} s; it needs at least {MIN_VERDICT} s to be read")
    if len(note) > MAX_VERDICT_NOTE:
        raise OverlayError(f"verdict note {note!r} is {len(note)} characters; at most {MAX_VERDICT_NOTE}")
    return {"name": "verdict", "start": round(start, 3), "end": round(end, 3), "verdict": key,
            "colour": VERDICTS[key], "note": note.upper()}
