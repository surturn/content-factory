"""The shared timeline: an OpenFilm project the factory drafts, Sydney and Claude
edit in Studio, and the final video is exported from.

A timeline is in one of three states. Moves: none -> draft (finish_draft),
draft -> edited (any hand change), edited -> draft (start_draft with redraft only).

Design: docs/superpowers/specs/2026-12-08-shared-timeline-design.md
"""
from __future__ import annotations

import hashlib
import html
import re
import shutil
import time
from enum import Enum
from pathlib import Path

OPENFILM = "openfilm@0.5.4"  # pinned: a new release changed the render command
CAPTIONS = "captions/captions.vtt"
SPEECH_NOTE = "NOTE Captions of what is said in the film, made again of it after cuts."
MARK = ".factory-draft"  # dot files belong to the tools: Studio leaves them alone


class Timeline(Enum):
    NONE = "none"
    DRAFT = "draft"
    EDITED = "edited"


class TimelineEdited(Exception):
    pass


def speech_print(lines: list[str]) -> str:
    """Studio's fingerprint of a caption file's words (FNV-1a over UTF-16 units).
    While it matches, Studio rebuilds the captions after a cut and keeps their look."""
    h = 0x811C9DC5
    for line in lines:
        data = (line + "\n").encode("utf-16-le")
        for i in range(0, len(data), 2):
            h = ((h ^ (data[i] | data[i + 1] << 8)) * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def _captions_identity(text: str) -> str:
    """What a person can change in a caption file. While the words still match their
    fingerprint the lines are the factory's or Studio's, so only the look counts."""
    blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
    look, settings, lines = [], set(), []
    for block in blocks:
        rows = block.split("\n")
        timing = next((i for i, r in enumerate(rows) if "-->" in r), None)
        if timing is not None:
            settings.add(" ".join(rows[timing].split()[3:]))
            body = "\n".join(rows[timing + 1:])
            lines.append(html.unescape(re.sub(r"<[^>]*>", "", body)))
        elif block.startswith(("STYLE", "REGION")):
            look.append(block)
    if f"{SPEECH_NOTE} {speech_print(lines)}" not in text:
        return text  # words changed by hand
    return "\n".join(look + sorted(settings))


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""  # universal newlines


def _fingerprint(proj: Path) -> str:
    both = _read(proj / "film.html") + "\0" + _captions_identity(_read(proj / CAPTIONS))
    return hashlib.sha256(both.encode("utf-8")).hexdigest()


def state(proj: Path) -> Timeline:
    if not (proj / "film.html").is_file():
        return Timeline.NONE
    if (proj / MARK).is_file() and _read(proj / MARK) == _fingerprint(proj):
        return Timeline.DRAFT
    return Timeline.EDITED


def start_draft(proj: Path, replaced: Path, redraft: bool) -> None:
    """Call before writing a new draft over `proj`."""
    if state(proj) is Timeline.EDITED:
        if not redraft:
            raise TimelineEdited(f"{proj.name}: the timeline has hand edits")
        saved = replaced / f"{proj.name}-timeline-{time.strftime('%Y%m%d-%H%M%S')}"
        saved.mkdir(parents=True)
        shutil.copy2(proj / "film.html", saved / "film.html")
        if (proj / CAPTIONS).parent.is_dir():
            shutil.copytree((proj / CAPTIONS).parent, saved / Path(CAPTIONS).parent)
    (proj / MARK).unlink(missing_ok=True)


def finish_draft(proj: Path) -> None:
    (proj / MARK).write_text(_fingerprint(proj), encoding="utf-8")
