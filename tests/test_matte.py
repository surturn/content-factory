import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fx.matte import edge_jitter, matte_frames


@pytest.fixture
def frames(tmp_path):
    d = tmp_path / "frames"
    d.mkdir()
    for i in range(1, 4):
        Image.new("RGB", (16, 24), "black").save(d / f"{i:06d}.jpg")
    return d


def nobody(im):
    return np.zeros(im.size[::-1])


def somebody(im):
    return np.ones(im.size[::-1])


def test_edge_jitter_zero_for_identical_frames():
    a = np.full((8, 8), 0.5)
    assert edge_jitter([a, a.copy()]) == 0.0


def test_edge_jitter_measures_change():
    assert edge_jitter([np.full((8, 8), 0.4), np.full((8, 8), 0.6)]) == pytest.approx(0.2)


def test_empty_matte_is_counted(frames, tmp_path):
    stats = matte_frames(frames, tmp_path / "out", nobody)
    assert (stats.frames, stats.empty) == (3, 3)


def test_resume_redoes_partial_frame(frames, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "000002.webp.tmp").write_bytes(b"half")
    stats = matte_frames(frames, out, somebody)
    assert len(list(out.glob("*.webp"))) == 3
    assert not list(out.glob("*.tmp"))
    assert stats.empty == 0


def test_resume_keeps_finished_frames(frames, tmp_path):
    out = tmp_path / "out"
    matte_frames(frames, out, somebody)
    calls = []
    matte_frames(frames, out, lambda im: calls.append(1) or somebody(im))
    assert calls == []


def test_choke_pulls_the_edge_in(frames, tmp_path):
    def square(im):
        a = np.zeros(im.size[::-1])
        a[6:18, 3:13] = 1.0
        return a

    matte_frames(frames, tmp_path / "out", square, choke=2)
    alpha = np.asarray(Image.open(tmp_path / "out" / "000001.webp").convert("RGBA"))[..., 3]
    assert alpha[12, 3] == 0 and alpha[12, 4] == 0
    assert alpha[12, 5] == 255


def test_smoothing_restarts_at_a_jump_cut(frames, tmp_path):
    seen = iter([1.0, 0.0, 0.0])
    stats = matte_frames(frames, tmp_path / "out", lambda im: np.full(im.size[::-1], next(seen)),
                         smooth=0.5, breaks={2})
    alpha = np.asarray(Image.open(tmp_path / "out" / "000002.webp").convert("RGBA"))[..., 3]
    assert alpha.max() == 0
    assert stats.jitter == 0.0


def test_smoothing_calms_shimmer_but_leaves_no_trail(frames, tmp_path):
    def alpha_of(a, b):
        out = np.zeros((24, 16))
        out[:, :8], out[:, 8:] = a, b
        return out

    seen = iter([alpha_of(0.5, 1.0), alpha_of(0.6, 0.0), alpha_of(0.6, 0.0)])
    matte_frames(frames, tmp_path / "out", lambda im: next(seen), smooth=0.5)
    alpha = np.asarray(Image.open(tmp_path / "out" / "000002.webp").convert("RGBA"))[..., 3] / 255
    assert alpha[12, 2] == pytest.approx(0.55, abs=0.01)   # small change: blended
    assert alpha[12, 12] == 0.0                            # the thing moved away: gone at once
