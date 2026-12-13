"""Where a video is in the factory. One status type, one function that moves it.

Stored in <episode>/work/status/<stem>.json; other keys in that file are kept.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

STATES = ("transcribed", "planned", "reviewed", "waiting_assets", "built", "approved")
MOVES = {
    "transcribed": {"planned"},
    "planned": {"reviewed"},
    "reviewed": {"waiting_assets", "built"},
    "waiting_assets": {"built"},
    "built": {"built", "approved"},
    "approved": {"built"},
}


class StatusError(Exception):
    pass


def status_file(project: Path, stem: str) -> Path:
    return project / "work" / "status" / f"{stem}.json"


def read_record(project: Path, stem: str) -> dict:
    f = status_file(project, stem)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def read_status(project: Path, stem: str) -> str:
    """The stored state, or the one the existing files imply."""
    state = read_record(project, stem).get("state")
    if state:
        return state
    if (project / "exports" / f"{stem}.mp4").exists():
        return "built"
    plan = project / "work" / "plans" / f"{stem}.json"
    if plan.exists():
        return "reviewed" if json.loads(plan.read_text(encoding="utf-8")).get("reviewed") else "planned"
    return "transcribed"


def update_record(project: Path, stem: str, **fields) -> None:
    f = status_file(project, stem)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({**read_record(project, stem), **fields}, indent=1), encoding="utf-8")


def move(project: Path, stem: str, to: str, *, missing: Sequence[str] = (),
         skipped: bool = False, by_sydney: bool = False) -> str:
    """Move to `to`, or raise StatusError. A redraft may always return to planned."""
    now = read_status(project, stem)
    if to != "planned" and to not in MOVES.get(now, set()):
        raise StatusError(f"{stem}: cannot move from {now} to {to}")
    if to == "built" and missing and not skipped:
        raise StatusError(f"{stem}: missing assets: {', '.join(missing)}")
    if to == "approved" and not by_sydney:
        raise StatusError(f"{stem}: only Sydney approves a video")
    update_record(project, stem, state=to)
    return to
