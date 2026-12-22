"""Overlay builders shared by both engines: seconds in, one event dict out.

The remotion engine gets the seconds from the plan's word indices (fx/effects.py)
and writes the dict into props.json. A hand-made Lemo-Opuscar page gets them
from its own film.json (film_time below) in its build.py, puts the dicts in
film["fx"], and draws them with fx/lemo/kit.js. All timing is worked out here;
the renderers only look values up by time.
"""
from __future__ import annotations

import math
import re

FPS = 30
HOLD = 1.2           # seconds a landed number stays up, so it can be read
MAX_LABEL = 24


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
