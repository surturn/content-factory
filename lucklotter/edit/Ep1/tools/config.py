"""Shared timing for the Lucklotter Ep1 rough cut (video and audio builders read this).

Every time constant below is in v5 film time. Since v6 the voice leads: tools/vo.py writes
audio/vo/warp.json, and WARP / UNWARP map between v6 film time (what plays) and v5 time.
build.py renders frame t from v5 time WARP(t); audio.py places SFX at UNWARP(v5 time).
"""
import json as _json, os as _os
import numpy as _np
VERSION = "v7"
FPS = 24
COLD = 3.5             # v5 cold open: "You'd notice if your best regular stopped coming. Right?" on the empty chair
INS_AT = 21.0           # the number beat is narrated from here (v4: "Otis visited twenty-six times a year...")
INS = 4.5              # seconds added at INS_AT; every v1 time at or after it moves by INS
F4_END = COLD + 22.5   # F4 holds on the empty chair until here, then the book (F5A) runs to S(25)
DUR_V5 = 40.0 + COLD + INS

_wp = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "audio", "vo", "warp.json")
_w = _json.load(open(_wp)) if _os.path.exists(_wp) else {"dur": DUR_V5, "knots": [[0, 0], [DUR_V5, DUR_V5]]}
_K5 = _np.array([k[0] for k in _w["knots"]], float)
_K6 = _np.array([k[1] for k in _w["knots"]], float)
DUR = float(_w["dur"])          # v6 film length, set by the voice


def WARP(t):
    """v6 film time -> v5 film time (linear between paragraph anchors)."""
    return float(_np.interp(t, _K6, _K5))


def UNWARP(t):
    """v5 film time -> v6 film time."""
    return float(_np.interp(t, _K5, _K6))


def S(t):
    """v1 film time -> current film time (cold open in front, number beat inserted at INS_AT)."""
    return t + COLD + (INS if t >= INS_AT else 0)


def OLD(t):
    """new film time -> v1 film time for overlays; the inserted stretch holds just before INS_AT."""
    u = t - COLD
    if u < 0:
        return -1.0                                                  # cold open: no v1 overlays
    return u if u < INS_AT else (u - INS if u >= INS_AT + INS else INS_AT - 0.001)

# Shot boundaries in film seconds (section 5 of the edit plan)
_V1 = [("F1", 0, 9), ("F3", 9, 16), ("F4", 16, 21), ("F5A", 21, 25),
       ("F5B", 25, 27), ("F6L", 27, 29.4), ("F6", 29.4, 32), ("F7", 32, 36), ("F8", 36, 40)]
SEGS = [("HOOK", 0, COLD)] + [(n, {"F5A": F4_END}.get(n, S(a)), F4_END if n == "F4" else S(b)) for n, a, b in _V1]
F5A_SPEED = (7.9 - 1.2) / (S(25) - F4_END)                         # book source 1.2 to 7.9 s over its slot

# Sound design hit points (film seconds)
FLIP_TS = [F4_END + (x - 21.0) * 1.2 / F5A_SPEED for x in (21.10, 21.45, 21.80, 22.15, 22.55, 22.95, 23.35, 23.80, 24.30)]
PING_T = S(27.33)          # phone on Brian's counter lights up (F6L source 1.08 s)
SENT_T = S(30.40)          # "Delivered to Otis", sent automatically (F6 UI local 1.0 s), no tap
BELL_T = S(35.45)          # Otis's hand meets the door (F7 source 7.0 s)

# Music bed: drops out for the number, back for the relief
MUSIC_OUT = (COLD + 20.6, COLD + 21.4)   # music leaves as the numbers start
MUSIC_START = (COLD - 0.15, COLD + 0.35)   # dry cold open, music enters with the story
MUSIC_IN = (S(27.0), S(27.6))
MUSIC_END = (S(39.0), S(40.0))

# Loudness target (edit plan section 8)
TARGET_LUFS = -14.0
LIMIT_DB = -1.5
