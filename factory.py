"""Shared layout for the short-form factory. The only place that knows the folders.

The root holds the shared code and assets. All content lives under content/:

    content/<Project>/<Episode>/
        raw/          everything Sydney gives: footage, screenshots, music
        final/        finished videos
        work/         everything else, including:
            transcripts/  <raw stem>.json word timestamps
            plans/        <raw stem>.json content-aware edit plan (plan_edit.py, reviewed by Claude)
            status/       <video>.json where the video is in the factory
            projects/     one OpenFilm project per video
    finished/<Project>/<Episode>_<video>   every video in every final/, as hardlinks

`python factory.py` refreshes finished/ after videos made outside the factory.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
FINISHED = ROOT / "finished"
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
    dirs = {name: episode / name for name in ("raw", "final", "work")}
    dirs |= {name: episode / "work" / name for name in WORK_DIRS}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return dirs


def raw_videos(episode: Path) -> list[Path]:
    raw = episode / "raw"
    if not raw.is_dir():
        return []
    return sorted(p for p in raw.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS)


def refresh_finished(content: Path = CONTENT, finished: Path = FINISHED) -> list[str]:
    """Hardlink every video in every final/ into finished/. Returns warnings.
    Never removes the last copy of a file."""
    wanted: dict[Path, tuple[Path, Path]] = {}
    warnings = []
    for ep in episodes(content):
        if not (ep / "final").is_dir():
            continue
        for video in sorted((ep / "final").iterdir()):
            if video.is_file() and video.suffix.lower() in VIDEO_EXTS:
                listed = finished / ep.parent.name / f"{ep.name}_{video.name}"
                if listed in wanted:
                    warnings.append(f"{episode_name(ep)}/final/{video.name}: not listed, another video "
                                    f"already uses the name {listed.name}")
                    continue
                wanted[listed] = (ep, video)

    for listed in sorted(finished.glob("*/*")):
        if listed.suffix.lower() not in VIDEO_EXTS or listed in wanted:
            continue
        try:
            if listed.stat().st_nlink > 1:
                listed.unlink()
            else:
                warnings.append(f"finished/{listed.parent.name}/{listed.name}: gone from final/, "
                                "kept because it is the only copy")
        except OSError as e:
            warnings.append(f"finished/{listed.parent.name}/{listed.name}: not removed ({e})")

    for listed, (ep, video) in wanted.items():
        try:
            if listed.exists():
                if listed.samefile(video):
                    continue
                if listed.stat().st_nlink > 1:
                    listed.unlink()
                else:  # an earlier render that lives only here
                    old = ep / "work" / "replaced" / f"{video.stem}_{listed.stat().st_mtime_ns}{video.suffix}"
                    old.parent.mkdir(parents=True, exist_ok=True)
                    listed.rename(old)
            listed.parent.mkdir(parents=True, exist_ok=True)
            os.link(video, listed)
        except OSError as e:
            warnings.append(f"finished/{listed.parent.name}/{listed.name}: not updated ({e})")
    return warnings


if __name__ == "__main__":
    for warning in refresh_finished():
        print(f"WARNING  {warning}")
    listed = [p for p in FINISHED.glob("*/*") if p.suffix.lower() in VIDEO_EXTS]
    print(f"{len(listed)} video(s) in finished/")
