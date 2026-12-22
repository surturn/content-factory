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


def edge_step(im):
    """Brightness difference across a sharp edge of the demo's test pattern."""
    return abs(sum(im.getpixel((596, 1500))) - sum(im.getpixel((604, 1500))))


@pytest.mark.skipif(not LEMO, reason="LEMO_LIB is not set")
def test_demo_focus_blurs_the_pattern(tmp_path):
    sharp, soft = demo_still(tmp_path / "a", 0.1), demo_still(tmp_path / "b", 2.0)
    assert edge_step(soft) < edge_step(sharp) / 2
    assert sum(soft.getpixel((60, 1860))) < sum(sharp.getpixel((60, 1860)))   # darker too


@pytest.mark.skipif(not LEMO, reason="LEMO_LIB is not set")
def test_demo_draws_the_arrow(tmp_path):
    im = demo_still(tmp_path, 3.5)
    assert close(im.getpixel((244, 1516)), (0x4D, 0xA3, 0xFF), tol=60)   # just above the tip, tag colour


@pytest.mark.skipif(not LEMO, reason="LEMO_LIB is not set")
def test_demo_draws_the_bubble(tmp_path):
    im = demo_still(tmp_path, 1.5)
    assert close(im.getpixel((300, 858)), (0xE9, 0xE9, 0xEB), tol=16)


@pytest.mark.skipif(not LEMO, reason="LEMO_LIB is not set")
def test_demo_draws_strip_and_ring(tmp_path):
    im = demo_still(tmp_path / "a", 2.0)
    assert close(im.getpixel((468, 1028)), (0xF2, 0xF0, 0xEA), tol=16)   # the pill, above the icons
    im = demo_still(tmp_path / "b", 3.2)
    cx, cy = 846, 1095                                 # right of a 4-icon pill
    ring = [im.getpixel((cx - 57, cy)), im.getpixel((cx + 57, cy))]
    assert all(p[0] > 200 and p[1] < 120 and p[2] < 120 for p in ring), ring


@pytest.mark.skipif(not LEMO, reason="LEMO_LIB is not set")
def test_demo_draws_the_stamp(tmp_path):
    im = demo_still(tmp_path, 1.0)
    near = lambda p: abs(p[0] - 255) < 40 and abs(p[1] - 176) < 40 and p[2] < 90   # noqa: E731
    count = lambda x0, y0, x1, y1: sum(near(im.getpixel((x, y)))   # noqa: E731
                                       for x in range(x0, x1, 2) for y in range(y0, y1, 2))
    assert count(540, 258, 1080, 480) > 300
    assert count(0, 0, 1080, 258) == 0
