import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import vo_tighten as vt

SR = 48000


def track(*parts):
    """parts: ('s', sec) for a 300 Hz tone, ('z', sec) for silence."""
    out = []
    for kind, d in parts:
        n = int(d * SR)
        out.append(0.3 * np.sin(2 * np.pi * 300 * np.arange(n) / SR) if kind == "s" else np.zeros(n))
    return np.concatenate(out).astype(np.float32)


def test_long_silence_is_cut_to_max_gap_in_whole_frames():
    x = track(("s", 1.0), ("z", 0.6), ("s", 1.0))
    cuts = vt.plan(x, SR, max_gap=0.25)
    assert len(cuts) == 1
    a, b = cuts[0]
    assert abs((b - a) * 30 - round((b - a) * 30)) < 1e-6          # whole frames
    y = vt.cut(x, SR, cuts)
    gap = [d for s0, s1 in vt.silences(y, SR) for d in [s1 - s0]]
    assert len(gap) == 1 and 0.24 <= gap[0] <= 0.25 + 1 / 30 + 0.01


def test_short_silence_and_keep_window_are_left_alone():
    x = track(("s", 1.0), ("z", 0.2), ("s", 1.0), ("z", 0.8), ("s", 1.0))
    assert vt.plan(x, SR, max_gap=0.25, keep=[(2.3, 2.6)]) == []


def test_leading_and_trailing_silence_are_not_cut():
    x = track(("z", 1.0), ("s", 1.0), ("z", 2.0))
    assert vt.plan(x, SR) == []


def test_word_guard_keeps_quiet_word_endings():
    # silence by level from 1.0 to 2.0, but Whisper says the word ends at 1.1 and the next starts at 1.9
    x = track(("s", 1.0), ("z", 1.0), ("s", 1.0))
    cuts = vt.plan(x, SR, max_gap=0.25, words=[(0.2, 1.1), (1.9, 2.5)], tail=0.2, head=0.05)
    assert len(cuts) == 1
    a, b = cuts[0]
    assert a >= 1.3 - 1e-6 and b <= 1.85 + 1e-6


def test_tail_cap_limits_a_stretched_word():
    x = track(("s", 1.0), ("z", 1.0), ("s", 1.0))
    # Whisper stretched the word to 1.8; the cap lets the cut start 0.15 s into the silence
    cuts = vt.plan(x, SR, max_gap=0.25, words=[(0.2, 1.8), (2.0, 2.5)], tail=0.2, head=0.05, tail_cap=0.15)
    assert len(cuts) == 1 and abs(cuts[0][0] - 1.15) < 0.01


def test_warp_and_unwarp():
    cuts = [(1.0, 1.5), (3.0, 3.2)]
    assert vt.warp(0.5, cuts) == 0.5
    assert vt.warp(1.2, cuts) == 1.0                                 # inside a cut: the seam
    assert abs(vt.warp(4.0, cuts) - 3.3) < 1e-9
    assert abs(vt.unwarp(3.3, cuts) - 4.0) < 1e-9
    assert vt.unwarp(0.5, cuts) == 0.5


def test_warp_tree_moves_only_time_keys():
    film = {"dur": 5.0, "segs": [{"id": "a", "t0": 2.0, "t1": 4.0, "words": [{"w": "x", "s": 2.5, "e": 2.9}]}]}
    out = vt.warp_tree(film, [(1.0, 1.5)])
    assert out["dur"] == 5.0
    assert out["segs"][0]["t0"] == 1.5 and out["segs"][0]["words"][0]["s"] == 2.0
