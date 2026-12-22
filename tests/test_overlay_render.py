"""Overlay effects render headless: the Overlay fixture draws resolved events on grey."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REMOTION = ROOT / "remotion"
NPX = shutil.which("npx") or "npx"
pytestmark = pytest.mark.skipif(not (REMOTION / "node_modules").is_dir(), reason="remotion not installed")


def still(tmp_path, props, frame):
    (tmp_path / "props.json").write_text(json.dumps(props))
    out = tmp_path / "still.png"
    subprocess.run([NPX, "remotion", "still", "fixtures/effects.tsx", "Overlay", str(out),
                    f"--props={tmp_path / 'props.json'}", f"--frame={frame}", "--gl=angle", "--log=error"],
                   cwd=REMOTION, check=True)
    return Image.open(out).convert("RGB")


def test_counter_card_renders(tmp_path):
    ev = {"name": "counter", "start": 0.0, "end": 3.0, "label": "followers",
          "steps": [[0.0, "+0"], [1.0, "+5,000"], [2.0, "+10,000"]]}
    im = still(tmp_path, {"effects": [ev]}, 75)
    assert max(im.getpixel((200, 320))) < 110         # the card, darker than the #808080 background
    assert max(im.getpixel((1000, 1800))) in range(120, 140)   # background untouched


def test_focus_darkens_the_background(tmp_path):
    focus = {"keys": [[0, 0], [0.3, 1], [2.7, 1], [3, 0]], "blur": 12, "dim": 0.45}
    im = still(tmp_path, {"effects": [], "focus": focus}, 45)
    assert max(im.getpixel((540, 960))) < 0.6 * 128
