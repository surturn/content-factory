"""Run every cut-out variant on _proof/frames and write results, a hair sheet and a video.

    tools/venv-matte/Scripts/python tools/compare_mattes.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PROOF = ROOT / "_proof"
FPS = 30
VARIANTS = [("birefnet", "birefnet", 0.0), ("birefnet-smooth", "birefnet", 0.5),
            ("modnet", "modnet", 0.0), ("mediapipe", "mediapipe", 0.0), ("rvm", "rvm", 0.0)]
BG = (24, 28, 38)


def run_variant(name, model, smooth):
    # One process per variant so each frees the GPU.
    r = subprocess.run([sys.executable, "-m", "fx.matte", str(PROOF / "frames"),
                        str(PROOF / "mattes" / name), model, str(smooth)],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        return {"error": r.stderr.strip().splitlines()[-1]}
    return json.loads(r.stdout.strip().splitlines()[-1])


def over(name, stem):
    cut = Image.open(PROOF / "mattes" / name / f"{stem}.webp").convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", cut.size, BG + (255,)), cut).convert("RGB")


def label(im, text):
    ImageDraw.Draw(im).text((10, 10), text, fill=(255, 230, 0), font_size=28)
    return im


def main():
    total = len(list((PROOF / "frames").glob("*.jpg")))
    rows, ok = [], []
    for name, model, smooth in VARIANTS:
        s = run_variant(name, model, smooth)
        print(name, s, flush=True)
        if "error" in s:
            rows.append(f"| {name} | failed: {s['error']} | | |")
            continue
        ok.append(name)
        rows.append(f"| {name} | {s['seconds'] / (total / FPS):.1f} | {s['jitter']:.3f} | {s['empty']} |")
    (PROOF / "results.md").write_text(
        "| Variant | Processing seconds per video second | Edge jitter | Empty frames |\n"
        "|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")

    mid = f"{total // 2:06d}"
    # Head box from the first working matte, reused for all so crops match.
    a = np.asarray(Image.open(PROOF / "mattes" / ok[0] / f"{mid}.webp").convert("RGBA"))[..., 3] > 127
    top = int(np.where(a.any(axis=1))[0][0])
    xs = np.where(a[top:top + 200].any(axis=0))[0]
    cx = int(xs.mean())
    box = (max(0, cx - 180), max(0, top - 40), min(1080, cx + 180), max(0, top - 40) + 360)
    sheet = Image.new("RGB", (len(ok) * 720, 720))
    for i, name in enumerate(ok):
        sheet.paste(label(over(name, mid).crop(box).resize((720, 720)), name), (i * 720, 0))
    sheet.save(PROOF / "compare.jpg", quality=92)

    tmp = PROOF / "side"
    tmp.mkdir(exist_ok=True)
    for f in range(1, total + 1):
        row = Image.new("RGB", (len(ok) * 360, 640))
        for i, name in enumerate(ok):
            row.paste(label(over(name, f"{f:06d}").resize((360, 640)), name), (i * 360, 0))
        row.save(tmp / f"{f:06d}.jpg", quality=90)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(tmp / "%06d.jpg"),
                    "-c:v", "h264_nvenc", "-cq", "20", "-pix_fmt", "yuv420p",
                    str(PROOF / "compare.mp4")], check=True)
    print((PROOF / "results.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
