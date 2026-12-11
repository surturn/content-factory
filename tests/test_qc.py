import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fx.qc import dark_faces, face_luma, publish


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


def dim_video(tmp_path, monkeypatch, level, seconds):
    import subprocess

    import build_short

    class Face:
        def __init__(self, path): pass
        def at(self, t): return (160, 160, 80)
        def close(self): pass

    monkeypatch.setattr(build_short, "FaceFinder", Face)
    out = tmp_path / "dim.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    f"color=c=0x{level:02x}{level:02x}{level:02x}:s=320x320:r=30:d={seconds}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)
    return out


def test_a_mood_lowers_the_face_floor_only_inside_it(tmp_path, monkeypatch):
    video = dim_video(tmp_path, monkeypatch, 65, 6)
    dark = dark_faces(video, 80, 6.0, low=[(0.0, 2.0)])
    assert [t for t, _ in dark] == [3.0, 5.0]


def test_a_short_mood_between_samples_is_still_checked(tmp_path, monkeypatch):
    video = dim_video(tmp_path, monkeypatch, 40, 6)
    assert 1.8 in [t for t, _ in dark_faces(video, 20, 6.0, low=[(1.4, 2.2)], low_floor=55)]
