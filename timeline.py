"""The shared timeline: an OpenFilm project the factory drafts, Sydney and Claude
edit in Studio, and the final video is exported from.

Design: docs/superpowers/specs/2026-12-08-shared-timeline-design.md
"""
from __future__ import annotations

OPENFILM = "openfilm@0.5.4"  # pinned: a new release changed the render command
CAPTIONS = "captions/captions.vtt"
SPEECH_NOTE = "NOTE Captions of what is said in the film, made again of it after cuts."


def speech_print(lines: list[str]) -> str:
    """Studio's fingerprint of a caption file's words (FNV-1a over UTF-16 units).
    While it matches, Studio rebuilds the captions after a cut and keeps their look."""
    h = 0x811C9DC5
    for line in lines:
        data = (line + "\n").encode("utf-16-le")
        for i in range(0, len(data), 2):
            h = ((h ^ (data[i] | data[i + 1] << 8)) * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"
