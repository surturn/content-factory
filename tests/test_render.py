import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_short import render_into


@pytest.fixture
def video(tmp_path):
    (tmp_path / "work").mkdir()
    (tmp_path / "final").mkdir()
    out = tmp_path / "final" / "a.mp4"
    out.write_bytes(b"old")
    os.link(out, tmp_path / "listed.mp4")  # its copy in finished/
    return out, tmp_path / "work", tmp_path / "listed.mp4"


def test_a_failed_render_leaves_the_finished_video_alone(video):
    out, work, listed = video

    def render(target):
        target.write_bytes(b"half")
        raise subprocess.CalledProcessError(1, "ffmpeg")

    with pytest.raises(subprocess.CalledProcessError):
        render_into(out, work, render)
    assert out.read_bytes() == b"old" and listed.read_bytes() == b"old"


def test_a_new_render_does_not_overwrite_the_earlier_one(video):
    out, work, listed = video
    render_into(out, work, lambda target: target.write_bytes(b"new"))
    assert out.read_bytes() == b"new" and listed.read_bytes() == b"old"
    assert list(work.iterdir()) == []


def test_a_video_open_elsewhere_keeps_the_new_render_and_says_where(video, monkeypatch):
    out, work, _ = video

    def locked(self, target):
        raise PermissionError("file is open")

    monkeypatch.setattr(Path, "replace", locked)
    with pytest.raises(SystemExit) as err:
        render_into(out, work, lambda target: target.write_bytes(b"new"))
    kept = work / "a.rendering.mp4"
    assert kept.read_bytes() == b"new" and str(kept) in str(err.value) and out.read_bytes() == b"old"
