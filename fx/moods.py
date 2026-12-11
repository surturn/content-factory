"""Mood moments: a plan's "moods" turned into film times. The settings live in template.json."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from fx.effects import EffectError, word_span

TEMPLATE = Path(__file__).resolve().parents[1] / "template-short" / "template.json"


class MoodError(Exception):
    pass


@dataclass(frozen=True)
class MoodEvent:
    name: str
    start: float
    end: float
    number: int


def load_moods() -> dict:
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))["fx"]["moods"]


def resolve_moods(plan: dict, words: list[dict], segs: list, presets: dict) -> list[MoodEvent]:
    events = []
    for number, entry in enumerate(plan.get("moods", []), 1):
        name = entry.get("name")
        if name not in presets:
            raise MoodError(f"mood {number}: unknown mood {name!r}; choose one of {', '.join(presets)}")
        label = f"mood {number} ({name})"
        if "first" not in entry:
            raise MoodError(f'{label}: needs "first", the word where it starts')
        try:
            start, end = word_span(label, entry, words, segs)
        except EffectError as e:
            raise MoodError(str(e)) from None
        events.append(MoodEvent(name, round(start, 3), round(end, 3), number))
    events.sort(key=lambda e: e.start)
    for a, b in zip(events, events[1:]):
        if b.start < a.end - 1e-3:
            raise MoodError(f"moods {a.number} and {b.number} overlap at {b.start:.1f}s")
    return events
