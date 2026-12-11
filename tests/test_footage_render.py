"""One real Remotion still per layout: red footage, blue speaker, no cut-out."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fx.footage import boxes
from fx.looks import load_presets, resolve_look

REMOTION = ROOT / "remotion"
NPX = shutil.which("npx") or "npx"
pytestmark = pytest.mark.skipif(not (REMOTION / "node_modules").is_dir(), reason="remotion not installed")


def solid(path, colour, w, h):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s={w}x{h}:r=30:d=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def still(d, layout, corner, look="natural"):
    slot = boxes(layout, corner, 700)
    solid(d / "base.mp4", "blue", 1080, 1920)
    solid(d / "clip.mp4", "red", *slot["footage"][2:])
    props = {"durationInFrames": 30, "base": "base.mp4", "cutDir": None, "matteOk": False,
             "look": resolve_look("natural", load_presets()), "effects": [], "cues": [],
             "framing": [{"start": 0, "zoom": 1, "punch": 1, "ax": 540, "ay": 700}],
             "footage": [{"start": 0, "end": 1, "layout": layout, "look": look, "src": "clip.mp4",
                          "boxes": slot}]}
    (d / "props.json").write_text(json.dumps(props))
    out = d / "still.png"
    subprocess.run([NPX, "remotion", "still", "src/index.tsx", "Short", str(out), f"--public-dir={d}",
                    f"--props={d / 'props.json'}", "--frame=10", "--gl=angle", "--log=error"], cwd=REMOTION, check=True)
    return Image.open(out).convert("RGB")


def colour(im, x, y):
    r, g, b = im.getpixel((x, y))
    return "red" if r > 200 and g < 60 and b < 60 else "blue" if b > 200 and r < 60 else (r, g, b)


@pytest.mark.parametrize("layout,corner,points", [
    ("split", None, {(540, 200): "red", (540, 1700): "blue"}),
    ("overlay", "bottom-right", {(100, 200): "red", (750, 1500): "blue", (100, 1500): "red"}),
    ("overlay", "top-left", {(270, 600): "blue", (900, 1500): "red"}),
    ("background", None, {(540, 200): "blue", (540, 1280): "red"})])
def test_layout(tmp_path, layout, corner, points):
    im = still(tmp_path, layout, corner)
    assert {p: colour(im, *p) for p in points} == points


def test_grey_dots_takes_the_colour_out(tmp_path):
    r, g, b = still(tmp_path, "split", None, look="grey-dots").getpixel((540, 200))
    assert max(r, g, b) - min(r, g, b) < 12
