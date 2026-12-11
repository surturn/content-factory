"""The warm film look: a complete cube that leaves a mid grey warm and readable."""
import subprocess
from pathlib import Path

from PIL import Image

CUBE = Path(__file__).resolve().parents[1] / "vendor" / "ghost-editor" / "portra400.cube"


def test_cube_is_complete():
    lines = [x.split() for x in CUBE.read_text().splitlines()]
    assert ["LUT_3D_SIZE", "33"] in lines
    assert sum(1 for x in lines if len(x) == 3 and x[0][0] in "-0123456789") == 33 ** 3


def test_cube_keeps_grey_warm_and_readable(tmp_path):
    Image.new("RGB", (64, 64), (128, 128, 128)).save(tmp_path / "grey.png")
    cube = str(CUBE).replace("\\", "/").replace(":", "\:")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp_path / "grey.png"),
                    "-vf", f"lut3d='{cube}'", str(tmp_path / "out.png")], check=True)
    r, g, b = Image.open(tmp_path / "out.png").convert("RGB").getpixel((32, 32))
    assert r >= b
    assert 90 < 0.299 * r + 0.587 * g + 0.114 * b < 170
