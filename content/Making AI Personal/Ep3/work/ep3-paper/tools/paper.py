"""public/paper.png: warm off-white paper, fine grain, soft fibres, faint blotches (seeded)."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(7)
H, W = 1920, 1080
base = np.array([222, 219, 212], float)
grain = rng.normal(0, 1, (H, W))
blot = np.array(Image.fromarray(((rng.normal(0, 1, (H // 60, W // 60)) + 3) * 40).clip(0, 255).astype("uint8"))
                .resize((W, H), Image.BICUBIC), float) / 255 - 0.5
fib = np.array(Image.fromarray(((rng.normal(0, 1, (H, W)) + 3) * 40).clip(0, 255).astype("uint8"))
               .filter(ImageFilter.GaussianBlur(1.2)), float) / 255 - 0.5
v = grain * 3.2 + blot * 10 + fib * 9
Image.fromarray((base[None, None, :] + v[..., None]).clip(0, 255).astype("uint8")).save(HERE / "public" / "paper.png")
print("public/paper.png")
