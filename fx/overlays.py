"""Overlay builders shared by both engines: seconds in, one event dict out.

The remotion engine gets the seconds from the plan's word indices (fx/effects.py)
and writes the dict into props.json. A hand-made Lemo-Opuscar page gets them
from its own film.json (film_time below) in its build.py, puts the dicts in
film["fx"], and draws them with fx/lemo/kit.js. All timing is worked out here;
the renderers only look values up by time.
"""
from __future__ import annotations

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
