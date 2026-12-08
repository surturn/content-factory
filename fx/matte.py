"""Cut the speaker out of a folder of frames.

    tools/venv-matte/Scripts/python -m fx.matte <frames_dir> <out_dir> [model] [smooth] [choke_px] [break,frames]

A model is any callable: PIL RGB image -> HxW float array in 0..1.
BiRefNet loading is adapted from vendor/effects-skill (MIT).
"""
from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
BIREFNET = "ZhengPeng7/BiRefNet-portrait"
BIREFNET_REVISION = "b6561965a70070d9143fd9e558f6ca3c481510db"

Model = Callable[[Image.Image], np.ndarray]
VERSION = 2          # bump when the same model gives different frames
MOVED = 0.3          # a bigger alpha change than this is movement, not shimmer


@dataclass
class MatteStats:
    frames: int
    empty: int
    seconds: float
    jitter: float


def edge_jitter(alphas: list[np.ndarray]) -> float:
    """Mean frame-to-frame change over soft-edge pixels (0.05..0.95 in either frame)."""
    total, count = 0.0, 0
    for a, b in zip(alphas, alphas[1:]):
        edge = ((a > 0.05) & (a < 0.95)) | ((b > 0.05) & (b < 0.95))
        total += float(np.abs(b - a)[edge].sum())
        count += int(edge.sum())
    return total / count if count else 0.0


def _read_alpha(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGBA"), dtype=np.float32)[..., 3] / 255.0


def matte_frames(frames: Path, out: Path, model: Model, smooth: float = 0.0,
                 choke: int = 0, breaks: frozenset[int] | set[int] = frozenset()) -> MatteStats:
    """Write out/<stem>.webp (RGBA) for every frame. Finished frames are kept,
    so a stopped run resumes. `smooth` is the weight of the previous alpha;
    `choke` pulls the edge in by that many pixels to drop the background rim;
    `breaks` are the frame numbers (from 1) that follow a jump cut."""
    out.mkdir(parents=True, exist_ok=True)
    for stale in out.glob("*.tmp"):
        stale.unlink()
    files = sorted(p for p in frames.iterdir() if p.suffix.lower() in (".jpg", ".png"))
    prev = None
    empty, jitter_sum, pairs = 0, 0.0, 0
    started = time.time()
    for number, src in enumerate(files, 1):
        if number in breaks:
            prev = None
        dst = out / f"{src.stem}.webp"
        if dst.exists():
            alpha = _read_alpha(dst)
        else:
            with Image.open(src) as im:
                rgb = im.convert("RGB")
            alpha = np.clip(np.asarray(model(rgb), dtype=np.float32), 0.0, 1.0)
            if smooth and prev is not None:
                blend = smooth * prev + (1.0 - smooth) * alpha
                alpha = np.where(np.abs(alpha - prev) > MOVED, alpha, blend)
            mask = Image.fromarray((alpha * 255).round().astype(np.uint8))
            if choke:
                mask = mask.filter(ImageFilter.MinFilter(2 * choke + 1))
            cut = rgb.copy()
            cut.putalpha(mask)
            tmp = out / f"{src.stem}.webp.tmp"
            cut.save(tmp, "WEBP", quality=92, method=0, exact=True)
            os.replace(tmp, dst)
        empty += int(alpha.max() < 0.5)
        if prev is not None:
            j = edge_jitter([prev, alpha])
            if j:
                jitter_sum, pairs = jitter_sum + j, pairs + 1
        prev = alpha
    return MatteStats(len(files), empty, time.time() - started, jitter_sum / pairs if pairs else 0.0)


def _birefnet() -> Model:
    import torch
    from torchvision import transforms
    from transformers import AutoModelForImageSegmentation

    net = AutoModelForImageSegmentation.from_pretrained(
        BIREFNET, revision=BIREFNET_REVISION, trust_remote_code=True).to("cuda").eval().half()
    prep = transforms.Compose([
        transforms.Resize((1024, 1024)), transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])

    def run(im: Image.Image) -> np.ndarray:
        with torch.no_grad():
            pred = net(prep(im).unsqueeze(0).to("cuda").half())[-1].sigmoid().float().cpu()[0, 0].numpy()
        mask = Image.fromarray((pred * 255).astype(np.uint8)).resize(im.size, Image.BILINEAR)
        return np.asarray(mask, dtype=np.float32) / 255.0

    return run


CACHE = Path.home() / ".cache" / "factory-matte"


def _modnet() -> Model:
    """Weights and code stay in CACHE (Apache-2.0), see vendor/REGISTRY.md."""
    import torch
    import torch.nn.functional as F

    sys.path.insert(0, str(CACHE / "MODNet"))
    from src.models.modnet import MODNet

    net = torch.nn.DataParallel(MODNet(backbone_pretrained=False))
    net.load_state_dict(torch.load(CACHE / "MODNet" / "modnet_photographic_portrait_matting.ckpt",
                                   map_location="cpu", weights_only=True))
    net = net.module.to("cuda").eval()

    def run(im: Image.Image) -> np.ndarray:
        x = torch.from_numpy(np.asarray(im, dtype=np.float32) / 127.5 - 1.0).permute(2, 0, 1)[None].cuda()
        h, w = x.shape[-2:]
        small = F.interpolate(x, size=(896, 512), mode="area")
        with torch.no_grad():
            matte = net(small, True)[2]
        return F.interpolate(matte, size=(h, w), mode="bilinear")[0, 0].cpu().numpy()

    return run


def _mediapipe() -> Model:
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_buffer=(CACHE / "selfie_segmenter.tflite").read_bytes()),
        output_confidence_masks=True, output_category_mask=False))

    def run(im: Image.Image) -> np.ndarray:
        res = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(im)))
        return np.squeeze(res.confidence_masks[0].numpy_view()).copy()

    return run


def _rvm() -> Model:
    """GPL-3.0: comparison only. Its code is never copied into the factory."""
    import torch

    sys.path.insert(0, str(CACHE / "RVM"))
    from model import MattingNetwork

    net = MattingNetwork("mobilenetv3").eval().cuda()
    net.load_state_dict(torch.load(CACHE / "rvm_mobilenetv3.pth", map_location="cpu", weights_only=True))
    memory = [None] * 4

    def run(im: Image.Image) -> np.ndarray:
        x = torch.from_numpy(np.asarray(im, dtype=np.float32) / 255.0).permute(2, 0, 1)[None].cuda()
        with torch.no_grad():
            _, alpha, *rec = net(x, *memory, downsample_ratio=0.25)
        memory[:] = rec
        return alpha[0, 0].cpu().numpy()

    return run


LOADERS: dict[str, Callable[[], Model]] = {
    "birefnet": _birefnet, "modnet": _modnet, "mediapipe": _mediapipe, "rvm": _rvm}


def load_model(name: str) -> Model:
    if name not in LOADERS:
        raise ValueError(f"unknown matte model {name!r}; known: {', '.join(LOADERS)}")
    return LOADERS[name]()


def main() -> int:
    frames, out = Path(sys.argv[1]), Path(sys.argv[2])
    name = sys.argv[3] if len(sys.argv) > 3 else "birefnet"
    smooth = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    choke = int(sys.argv[5]) if len(sys.argv) > 5 else 0
    breaks = {int(n) for n in sys.argv[6].split(",") if n} if len(sys.argv) > 6 else set()
    print(json.dumps(asdict(matte_frames(frames, out, load_model(name), smooth, choke, breaks))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
