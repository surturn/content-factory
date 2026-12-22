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


def test_arrow_is_drawn_at_the_tip(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT))
    from fx.overlays import caption_arrow_event, load_fx
    ev = caption_arrow_event(1.0, 3.0, "SOURCES IN THE CAPTION", load_fx()["caption_arrow"])
    im = still(tmp_path, {"effects": [{**ev, "accent": "#ff2020"}]}, 89)
    tx, ty = ev["curve"][-1]
    r, g, b = im.getpixel((tx + 6, ty - 20))           # on the shaft, just above the tip
    assert r > 180 and g < 110 and b < 110, (r, g, b)


def test_bubble_renders(tmp_path):
    ev = {"name": "interjection", "start": 0.0, "end": 2.0, "text": "wait, so build faster?", "tag": None}
    im = still(tmp_path, {"effects": [ev]}, 30)
    r, g, b = im.getpixel((300, 858))                    # top padding of the bubble
    assert all(abs(c - v) < 12 for c, v in zip((r, g, b), (0xE9, 0xE9, 0xEB))), (r, g, b)


def test_ring_is_red_while_spinning(tmp_path):
    loop = {"name": "loop", "start": 0.0, "end": 3.0,
            "timeline": [{"t": 0.0, "state": "opening"}, {"t": 0.4, "state": "spinning"}]}
    im = still(tmp_path, {"effects": [], "loop": loop}, 45)
    cx, cy, r = 540, 1095, 53                          # alone, the ring is centred in the strip's band
    ring = [im.getpixel(p) for p in ((cx, cy - r), (cx, cy + r), (cx - r, cy), (cx + r, cy))]
    red = [p for p in ring if p[0] > 200 and p[1] < 110 and p[2] < 110]
    assert len(red) >= 3, ring                         # the 60-degree gap hides at most one


def amber(im, box):
    """Pixels close to the UNVERIFIED amber (#FFB020) inside box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    return sum(1 for x in range(x0, x1, 2) for y in range(y0, y1, 2)
               if (lambda p: abs(p[0] - 255) < 40 and abs(p[1] - 176) < 40 and p[2] < 90)(im.getpixel((x, y))))


def test_stamp_renders(tmp_path):
    ev = {"name": "verdict", "start": 0.0, "end": 3.0, "verdict": "UNVERIFIED", "colour": "#FFB020", "note": "DEMO ONLY"}
    im = still(tmp_path, {"effects": [ev]}, 30)
    assert amber(im, (540, 258, 1080, 480)) > 300       # border and words, top right
    assert amber(im, (0, 0, 1080, 258)) == 0            # clear of the top bar
    assert amber(im, (1046, 0, 1080, 1920)) == 0        # inside the frame on the right
