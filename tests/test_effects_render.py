"""WebGL effects render headless on this PC: colour correction on a still, a LUT on video."""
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


def proof(d, kind):
    (d / "props.json").write_text(json.dumps({"kind": kind}))
    out = d / "still.png"
    subprocess.run([NPX, "remotion", "still", "fixtures/effects.tsx", "Proof", str(out), f"--public-dir={d}",
                    f"--props={d / 'props.json'}", "--frame=5", "--gl=angle", "--log=error"],
                   cwd=REMOTION, check=True)
    return Image.open(out).convert("RGB").getpixel((160, 160))


def test_color_correction_darkens_a_frame(tmp_path):
    Image.new("RGB", (320, 320), (128, 128, 128)).save(tmp_path / "grey.png")
    assert max(proof(tmp_path, "image")) < 100


def test_lut_inverts_a_video(tmp_path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=320x320:r=30:d=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(tmp_path / "red.mp4")], check=True)
    r, g, b = proof(tmp_path, "video")
    assert r < 60 and g > 200 and b > 200
