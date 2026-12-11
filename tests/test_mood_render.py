"""Real stills: a gloomy moment darkens the picture, fades in, and leaves captions alone."""
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_grade_render import REMOTION, still

from fx.footage import boxes
from fx.moods import load_moods

pytestmark = pytest.mark.skipif(not (REMOTION / "node_modules").is_dir(), reason="remotion not installed")


def gloom(start=1.0, end=2.0):
    return [{"name": "gloomy", "start": start, "end": end, **load_moods()["gloomy"]}]


@pytest.mark.parametrize("look,cut", [("natural", False), ("natural", True), ("warm", False)])
def test_the_middle_of_a_mood_is_darker(tmp_path, look, cut):
    before, room_before = still(tmp_path, look, cut=cut, frame=10, moods=gloom())
    during, room_during = still(tmp_path, look, cut=cut, frame=45, moods=gloom())
    face = sum(before) / 3 - sum(during) / 3
    room = sum(room_before) / 3 - sum(room_during) / 3
    assert room > 30
    # A cut-out speaker gets no film, so they stay brighter than the room.
    assert face > 20 and (face < room if cut else face > 30)


def test_a_mood_starts_from_the_ungraded_picture(tmp_path):
    first, _ = still(tmp_path, "natural", frame=30, moods=gloom())
    assert all(abs(v - 128) <= 5 for v in first)


def test_a_half_second_mood_renders(tmp_path):
    face, _ = still(tmp_path, "natural", frame=37, moods=gloom(1.0, 1.5))
    assert sum(face) / 3 < 120


def test_captions_are_not_tinted(tmp_path):
    cues = [{"start": 0, "end": 3, "words": [{"t": 0, "text": "mmmm", "em": False},
                                             {"t": 2.9, "text": "mmmm", "em": False}]}]

    def brightest(frame):
        still(tmp_path, "natural", frame=frame, moods=gloom(), cues=cues)
        band = Image.open(tmp_path / "still.png").convert("RGB").crop((108, 1200, 972, 1390))
        return max(band.getdata(), key=sum)

    assert all(abs(a - b) <= 5 for a, b in zip(brightest(10), brightest(45)))


def test_a_stock_clip_darkens_too(tmp_path):
    slot = boxes("split", None, 700)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=1080x960:r=30:d=3",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(tmp_path / "clip.mp4")], check=True)
    footage = [{"start": 0, "end": 3, "layout": "split", "look": "natural", "src": "clip.mp4", "boxes": slot}]

    def red(frame):
        still(tmp_path, "natural", frame=frame, moods=gloom(), footage=footage)
        return Image.open(tmp_path / "still.png").convert("RGB").getpixel((540, 200))[0]

    assert red(10) - red(45) > 40


def test_warm_turns_cold_in_a_mood(tmp_path):
    _, (r0, _, b0) = still(tmp_path, "warm", cut=True, frame=10, moods=gloom())
    _, (r1, _, b1) = still(tmp_path, "warm", cut=True, frame=45, moods=gloom())
    assert (r1 - b1) < (r0 - b0) / 4


def test_without_a_cut_out_a_face_that_passes_normally_passes_in_a_mood(tmp_path):
    # A face at the normal floor (80) must stay above the mood floor (55).
    face, _ = still(tmp_path, "natural", frame=45, moods=gloom(), grey="0x505050")
    assert sum(face) / 3 >= 55
