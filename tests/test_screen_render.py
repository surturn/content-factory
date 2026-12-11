"""One real still per full-screen effect, so a Remotion upgrade cannot break one unseen."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fx.effects import SCREEN
from fx.looks import load_presets, resolve_look

REMOTION = ROOT / "remotion"
NPX = shutil.which("npx") or "npx"
pytestmark = pytest.mark.skipif(not (REMOTION / "node_modules").is_dir(), reason="remotion not installed")


@pytest.fixture(scope="module")
def media(tmp_path_factory):
    d = tmp_path_factory.mktemp("screen")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=1080x1920:r=30:d=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / "base.mp4")], check=True)
    Image.new("RGB", (400, 400), "red").save(d / "pic.png")
    (d / "hand").mkdir()
    Image.new("RGB", (400, 400), "black").save(d / "hand" / "000001.jpg")
    return d


@pytest.mark.parametrize("name", sorted(SCREEN))
def test_every_screen_effect_still_renders(media, name):
    effect = {"name": name, "start": 0, "end": 2, "text": "NO\nGPU", "assets": ["pic.png"],
              "still": "pic.png", "hand": {"dir": "hand", "frames": 1}}
    props = media / f"{name}.json"
    props.write_text(json.dumps({"durationInFrames": 60, "base": "base.mp4", "cutDir": None, "matteOk": False,
                                 "look": resolve_look("natural", load_presets()), "effects": [effect],
                                 "cues": [], "framing": [{"start": 0, "zoom": 1, "punch": 1, "ax": 540, "ay": 700}]}))
    out = media / f"{name}.png"
    subprocess.run([NPX, "remotion", "still", "src/index.tsx", "Short", str(out), f"--public-dir={media}",
                    f"--props={props}", "--frame=30", "--gl=angle", "--log=error"], cwd=REMOTION, check=True)
    assert out.stat().st_size > 0
