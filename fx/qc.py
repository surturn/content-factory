"""Checks on the finished render, before a video counts as built."""
from __future__ import annotations

from pathlib import Path

import numpy as np


def face_luma(frame_bgr: np.ndarray, box: tuple[int, int, int, int]) -> float:
    """Mean brightness (0-255) inside box (x, y, w, h), clipped to the frame."""
    x, y, w, h = box
    area = frame_bgr[max(0, y):max(0, y + h), max(0, x):max(0, x + w)]
    if area.size == 0:
        return 0.0
    return float((area.reshape(-1, 3) @ np.array([0.114, 0.587, 0.299])).mean())


def publish(candidate: Path, out: Path, dark: list, rejected: Path) -> Path:
    """Move a finished render into place. A rejected one goes to `rejected` and
    `out` is left as it was. Returns where the render ended up."""
    target = rejected if dark else out
    target.parent.mkdir(parents=True, exist_ok=True)
    candidate.replace(target)
    return target


def in_spans(t: float, spans) -> bool:
    return any(a <= t < b for a, b in spans)


def dark_faces(video: Path, floor: float, duration: float, step: float = 2.0,
               skip=(), low=(), low_floor: float = 55.0) -> list[tuple[float, float]]:
    """(time, brightness) of every sampled frame whose face is under the floor.
    Times in skip are not checked: a face there may belong to a stock clip.
    Inside a low span (a mood) the floor is low_floor, and its middle is always sampled."""
    import cv2

    from build_short import FaceFinder

    finder, cap, dark = FaceFinder(video), cv2.VideoCapture(str(video)), []
    try:
        times, t = [], min(1.0, duration / 2)
        while t < duration:
            times.append(t)
            t += step
        times += [m for m in ((a + b) / 2 for a, b in low) if m < duration]
        for t in sorted(times):
            face = None if in_spans(t, skip) else finder.at(t)
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, frame = cap.read()
            if face and ok:
                cx, cy, fh = face
                luma = face_luma(frame, (int(cx - 0.375 * fh), int(cy - fh / 2), int(0.75 * fh), int(fh)))
                if luma < (low_floor if in_spans(t, low) else floor):
                    dark.append((round(t, 1), round(luma, 1)))
    finally:
        finder.close()
        cap.release()
    return dark
