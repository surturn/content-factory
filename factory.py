"""Shared layout for the short-form factory.

The root holds the shared tools (scripts, broll-library/, template-short/).
Every other folder in the root is a content project (Why ME, Assetflow, ...)
with its own working folders, created the first time a script uses them:

    <content project>/
        raw/          incoming 1080x1920 talking-head footage
        transcripts/  <raw stem>.json word timestamps
        plans/        <raw stem>.json content-aware edit plan (plan_edit.py, reviewed by Claude)
        projects/     one OpenFilm project per video
        output/       final NVENC renders
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SHARED = {"broll-library", "template-short", "tools", "__pycache__",
          "fx", "tests", "vendor", "remotion", "docs"}
VIDEO_EXTS = {".mp4", ".mov", ".mkv"}
WORK_DIRS = ("raw", "transcripts", "plans", "projects", "output")


def content_projects() -> list[Path]:
    return sorted(
        d for d in ROOT.iterdir()
        if d.is_dir() and not d.name.startswith((".", "_")) and d.name not in SHARED
    )


def resolve_project(arg: str) -> Path:
    """A content folder by name (case-insensitive) or path."""
    p = Path(arg)
    if not p.is_absolute():
        p = ROOT / arg
    if not p.is_dir():
        match = [d for d in content_projects() if d.name.lower() == arg.lower()]
        if not match:
            names = ", ".join(f'"{d.name}"' for d in content_projects())
            sys.exit(f'no content project "{arg}". Known: {names}')
        p = match[0]
    p = p.resolve()
    if p == ROOT or p.name in SHARED:
        sys.exit(f'"{arg}" is a shared factory folder, not a content project')
    return p


def ensure_layout(project: Path) -> dict[str, Path]:
    dirs = {name: project / name for name in WORK_DIRS}
    for d in dirs.values():
        d.mkdir(exist_ok=True)
    return dirs


def raw_videos(project: Path) -> list[Path]:
    raw = project / "raw"
    if not raw.is_dir():
        return []
    return sorted(p for p in raw.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS)
