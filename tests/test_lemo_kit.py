"""The Lemo-Opuscar kit: its node tests, and a real still of the demo page."""
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LEMO = os.environ.get("LEMO_LIB")


def test_kit_node_tests_pass():
    res = subprocess.run(["node", "--test", "fx/lemo/kit.test.cjs"], cwd=ROOT, capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr


def demo_still(tmp_path, t):
    subprocess.run([sys.executable, "tools/lemo_kit.py", "--demo"], cwd=ROOT, check=True)
    subprocess.run(["node", "core/render/still.mjs", str(ROOT / "fx" / "lemo" / "demo"), str(t),
                    "--out", str(tmp_path), "--size", "1080x1920"], cwd=LEMO, check=True)
    return Image.open(tmp_path / f"t_{t}.jpg").convert("RGB")


def close(a, b, tol=40):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


@pytest.mark.skipif(not LEMO, reason="LEMO_LIB is not set")
def test_demo_renders_a_counter(tmp_path):
    im = demo_still(tmp_path, 3.0)
    assert im.size == (1080, 1920)
    assert max(im.getpixel((300, 600))) < 30           # inside the slab, above the digits
    assert close(im.getpixel((540, 806)), (0x4D, 0xA3, 0xFF))   # the underline, in the tag colour
