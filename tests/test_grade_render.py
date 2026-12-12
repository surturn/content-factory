"""Real stills: the warm look grades the video and the cut-out, natural changes nothing."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fx.looks import load_presets, resolve_look

REMOTION = ROOT / "remotion"
NPX = shutil.which("npx") or "npx"
CUBE = ROOT / "vendor" / "ghost-editor" / "portra400.cube"
pytestmark = pytest.mark.skipif(not (REMOTION / "node_modules").is_dir(), reason="remotion not installed")


def still(d, look, cut=False, frame=10, grey="0x808080", **extra):
    """The frame's pixel at the centre (the speaker's place) and near a side (the room)."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={grey}:s=1080x1920:r=30:d=3",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / "base.mp4")], check=True)
    shutil.copy(CUBE, d / "look.cube")
    if cut:  # a grey square for a speaker in the middle of a clear frame
        (d / "cut").mkdir(exist_ok=True)
        speaker = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
        speaker.paste((128, 128, 128, 255), (340, 760, 740, 1160))
        speaker.save(d / "cut" / f"{frame + 1:06d}.webp", lossless=True)
    settings = resolve_look(look, load_presets())
    if settings["lut"]:
        settings["lut"] = "look.cube"
    props = {"durationInFrames": 90, "base": "base.mp4", "cutDir": "cut" if cut else None, "matteOk": cut,
             "look": {**settings, "vignette": 0, "drift": 0}, "effects": [], "cues": [],
             "framing": [{"start": 0, "zoom": 1, "punch": 1, "ax": 540, "ay": 700}], **extra}
    (d / "props.json").write_text(json.dumps(props))
    out = d / "still.png"
    subprocess.run([NPX, "remotion", "still", "src/index.tsx", "Short", str(out), f"--public-dir={d}",
                    f"--props={d / 'props.json'}", f"--frame={frame}", "--gl=angle", "--log=error"],
                   cwd=REMOTION, check=True)
    im = Image.open(out).convert("RGB")
    return im.getpixel((540, 960)), im.getpixel((100, 960))


def test_natural_leaves_the_picture_alone(tmp_path):
    face, _ = still(tmp_path, "natural")
    assert all(abs(v - 128) <= 3 for v in face)


def test_warm_is_warmer_than_natural(tmp_path):
    (r, g, b), _ = still(tmp_path, "warm")
    assert r - b > 8


def test_warm_grades_the_cut_out_and_dims_the_room(tmp_path):
    (r, g, b), room = still(tmp_path, "warm", cut=True)
    assert r - b > 8
    assert sum((r, g, b)) - sum(room) > 45
