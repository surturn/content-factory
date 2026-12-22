"""Shorten dead air in a voice track: every silence longer than `max_gap` is cut down to `max_gap`.

Silence is found from the audio level, not from Whisper's word edges (Whisper often ends a word
before its last consonant, so cutting on word times clips speech). Each cut is a whole number of
frames, so a page timed on the 30 fps grid stays on it.

    cuts = plan(voice, sr, max_gap=0.25, keep=[(a, b), ...])   # keep: windows (s) left untouched
    voice = cut(voice, sr, cuts)
    film = warp_tree(film, cuts)                                # t0/t1/s/e/at fields moved to the new time
"""
from __future__ import annotations

import math

import numpy as np

TIME_KEYS = ("t0", "t1", "s", "e", "at", "start", "end")


def level_db(x: np.ndarray, sr: int, hop: float = 0.005) -> np.ndarray:
    """RMS level in dBFS per hop."""
    n = max(1, int(hop * sr))
    k = len(x) // n
    frames = x[:k * n].reshape(k, n).astype(np.float64)
    return 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-9)


def silences(x: np.ndarray, sr: int, thr_db: float = -45.0, hop: float = 0.005) -> list[tuple[float, float]]:
    """(start, end) in seconds of every stretch below thr_db that has sound on both sides."""
    loud = level_db(x, sr, hop) > thr_db
    idx = np.flatnonzero(loud)
    if len(idx) == 0:
        return []
    out = []
    for p, q in zip(idx, idx[1:]):
        if q - p > 1:
            out.append(((p + 1) * hop, q * hop))
    return out


def plan(x: np.ndarray, sr: int, max_gap: float = 0.25, keep=(), fps: int = 30,
         thr_db: float = -45.0, lead: float = 0.06, words=(), tail: float = 0.2,
         head: float | None = None, tail_cap: float | None = None) -> list[tuple[float, float]]:
    """Cuts (a, b) in seconds, sorted. A silence of length g > max_gap loses (g - max_gap) rounded down
    to whole frames, starting `lead` s after the sound ends. Silences that touch a keep window stay.

    words: (start, end) of every word on the same timeline (Whisper). A cut never starts before
    `tail` s after a word ends (and, if `head` is set, never ends later than `head` s before the next
    word starts): quiet word endings ("-s", "-ing") fall under a high threshold, and Whisper ends words
    early. `head` is off by default: Whisper often starts a word well before its sound after a pause,
    and word onsets are loud, so the level finds them. Whisper also
    sometimes stretches a word over the pause after it: tail_cap (s) limits how far past the start of
    the silence the guard may push a cut."""
    cuts = []
    ws = sorted(words)
    for s0, s1 in silences(x, sr, thr_db):
        g = s1 - s0
        if g <= max_gap or any(s0 < kb and s1 > ka for ka, kb in keep):
            continue
        a = s0 + min(lead, max_gap / 2)
        b = a + (g - max_gap)
        if ws:
            prev_end = max((e for s, e in ws if s < s0 + 1e-3), default=None)
            next_start = min((s for s, e in ws if s > s0 - 1e-3 and s >= (prev_end or -1)), default=None)
            if prev_end is not None:
                guard = prev_end + tail
                if tail_cap is not None:
                    guard = min(guard, s0 + tail_cap)
                a = max(a, guard)
            if head is not None and next_start is not None:
                b = min(b, next_start - head)
        n = math.floor((b - a) * fps + 1e-6) / fps
        if n > 0:
            a = round(a, 4)
            cuts.append((a, a + n))
    return cuts


def cut(x: np.ndarray, sr: int, cuts, xfade: float = 0.005) -> np.ndarray:
    """Remove the cut regions, joining each seam with a short equal-power crossfade."""
    parts, pos = [], 0
    for a, b in cuts:
        parts.append(x[pos:int(round(a * sr))])
        pos = int(round(b * sr))
    parts.append(x[pos:])
    n = max(1, int(xfade * sr))
    out = parts[0].astype(np.float32)
    ramp = np.sin(np.linspace(0, np.pi / 2, n)).astype(np.float32)
    for p in parts[1:]:
        p = p.astype(np.float32)
        m = min(n, len(out), len(p))
        if m:
            seam = out[-m:] * ramp[::-1][-m:] + p[:m] * ramp[:m]
            out = np.concatenate([out[:-m], seam, p[m:]])
        else:
            out = np.concatenate([out, p])
    return out


def warp(t: float, cuts) -> float:
    """Old time -> new time. A time inside a cut lands on the seam."""
    return t - sum(min(max(t - a, 0.0), b - a) for a, b in cuts)


def unwarp(t: float, cuts) -> float:
    """New time -> old time (a seam maps to the end of its cut)."""
    for a, b in sorted(cuts):
        if t >= warp(a, cuts):
            t += b - a
        else:
            break
    return t


def warp_tree(obj, cuts, keys=TIME_KEYS):
    """Copy of a JSON-like tree with every number under one of `keys` moved to the new time."""
    if isinstance(obj, dict):
        return {k: (round(warp(v, cuts), 3) if k in keys and isinstance(v, (int, float)) and not isinstance(v, bool)
                    else warp_tree(v, cuts, keys)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [warp_tree(v, cuts, keys) for v in obj]
    return obj


def gaps_report(x: np.ndarray, sr: int, thr_db: float = -45.0, over: float = 0.3) -> str:
    g = [(round(a, 2), round(b - a, 2)) for a, b in silences(x, sr, thr_db) if b - a > over]
    return f"{len(g)} silences over {over}s" + (f", longest {max(d for _, d in g)}s at {max(g, key=lambda p: p[1])[0]}s" if g else "")
