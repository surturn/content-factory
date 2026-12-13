"""Shared layout for the short-form factory. The only place that knows the folders.

The root holds the shared code and assets. All content lives under content/:

    content/<Project>/<Episode>/
        <takes>       drop footage, screenshots and music straight in (folders like "Part 1" too)
        exports/      every video worth watching: factory renders and hand-made drafts
        work/         everything else, including:
            transcripts/  <take stem>.json word timestamps
            plans/        <take stem>.json content-aware edit plan (plan_edit.py, reviewed by Claude)
            status/       <video>.json where the video is in the factory
            projects/     one project per video
            stock/        approved stock clips (footage.py), candidates/ for the contact sheet

A take is a video file directly in the episode folder; subfolders are never read as takes.
Layout since 2026-12-13 (tools/move_episodes.py; --undo puts the old one back).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
VIDEO_EXTS = {".mp4", ".mov", ".mkv"}
WORK_DIRS = ("transcripts", "plans", "status", "projects")


def _hidden(name: str) -> bool:
    return name.startswith((".", "_"))


def episodes(content: Path = CONTENT) -> list[Path]:
    """Every content/<Project>/<Episode> folder."""
    if not content.is_dir():
        return []
    return [e for p in sorted(content.iterdir()) if p.is_dir() and not _hidden(p.name)
            for e in sorted(p.iterdir()) if e.is_dir() and not _hidden(e.name)]


def episode_name(episode: Path) -> str:
    return f"{episode.parent.name}/{episode.name}"


def _typed(arg: str) -> str:
    return arg.replace("\\", "/").strip("/").lower()


def resolve_episodes(arg: str, content: Path = CONTENT) -> list[Path]:
    """A project name (all its episodes), Project/Episode, or a path to an episode folder."""
    known = episodes(content)
    wanted = _typed(arg)
    hits = [e for e in known if wanted in (e.parent.name.lower(), episode_name(e).lower())]
    if not hits and Path(arg).is_dir():
        hits = [e for e in known if e.samefile(arg)]
    if not hits:
        names = ", ".join(f'"{episode_name(e)}"' for e in known) or "none yet"
        sys.exit(f'no episode "{arg}". Known: {names}\nNew one: python new_episode.py <Project> <Episode>')
    return [e.resolve() for e in hits]


def resolve_episode(arg: str, content: Path = CONTENT) -> Path:
    """Exactly one episode: a bare project name is refused, even with only one episode."""
    hits = resolve_episodes(arg, content)
    if _typed(arg) == hits[0].parent.name.lower():
        names = ", ".join(f'"{episode_name(e)}"' for e in hits)
        sys.exit(f'"{arg}" is a project. Name one episode: {names}')
    return hits[0]


def ensure_layout(episode: Path) -> dict[str, Path]:
    dirs = {"exports": episode / "exports", "work": episode / "work"}
    dirs |= {name: episode / "work" / name for name in WORK_DIRS}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return {"episode": episode, **dirs}


def raw_videos(episode: Path) -> list[Path]:
    """The takes: video files directly in the episode folder."""
    if not episode.is_dir():
        return []
    return sorted(p for p in episode.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS)
