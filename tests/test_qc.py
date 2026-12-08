import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fx.qc import face_luma, publish


def test_grey_frame_reads_its_grey():
    assert face_luma(np.full((100, 100, 3), 128, np.uint8), (10, 10, 20, 20)) == pytest.approx(128, abs=1)


def test_box_partly_outside_is_clipped():
    assert face_luma(np.full((100, 100, 3), 64, np.uint8), (-30, 80, 60, 60)) == pytest.approx(64, abs=1)


def test_a_rejected_render_leaves_the_earlier_video_alone(tmp_path):
    out, new = tmp_path / "final" / "clip.mp4", tmp_path / "render.mp4"
    bad = tmp_path / "work" / "clip.rejected.mp4"
    out.parent.mkdir()
    out.write_bytes(b"good")
    new.write_bytes(b"dark")
    assert publish(new, out, dark=[(1.0, 40.0)], rejected=bad) == bad
    assert out.read_bytes() == b"good" and bad.read_bytes() == b"dark"
    assert list(out.parent.iterdir()) == [out]


def test_a_passing_render_replaces_the_video(tmp_path):
    out, new = tmp_path / "clip.mp4", tmp_path / "final.mp4"
    out.write_bytes(b"old")
    new.write_bytes(b"new")
    assert publish(new, out, dark=[], rejected=tmp_path / "bad.mp4") == out and out.read_bytes() == b"new"
