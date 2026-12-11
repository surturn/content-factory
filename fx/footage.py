"""Stock footage moments: what a plan asks for and what Sydney approved.

One moment per plan["footage"] entry, stored in <episode>/work/footage/<stem>.json.
"""
from __future__ import annotations

import json
from pathlib import Path

STATES = ("wanted", "fetched", "approved")
MOVES = {"wanted": {"fetched", "approved"}, "fetched": {"approved", "wanted"}, "approved": {"wanted"}}
SAME = ("first", "last", "query")   # change one of these and the moment starts again


class FootageError(Exception):
    pass


def record_file(content: Path, stem: str) -> Path:
    return content / "work" / "footage" / f"{stem}.json"


def load_record(content: Path, stem: str) -> list[dict]:
    f = record_file(content, stem)
    return json.loads(f.read_text(encoding="utf-8"))["moments"] if f.exists() else []


def save_record(content: Path, stem: str, moments: list[dict]) -> None:
    f = record_file(content, stem)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"moments": moments}, indent=1, ensure_ascii=False), encoding="utf-8")


def _blank(entry: dict) -> dict:
    return {"state": "wanted", "first": entry.get("first"), "last": entry.get("last", entry.get("first")),
            "query": entry.get("query"), "candidates": [], "file": None, "source_url": None, "creator": None}


def sync(moments: list[dict], plan: dict) -> list[dict]:
    """One moment per plan entry, keeping what still asks for the same thing."""
    left = list(moments)
    out = []
    for entry in plan.get("footage", []):
        new = _blank(entry)
        old = next((m for m in left if all(m[k] == new[k] for k in SAME)), None)
        if old:
            left.remove(old)
        out.append(old or new)
    return out


def move(moment: dict, to: str, *, candidates: list | None = None, file: str | None = None,
         source_url: str | None = None, creator: str | None = None, by_sydney: bool = False) -> None:
    """The only way a moment changes state."""
    now = moment["state"]
    if to not in MOVES.get(now, set()):
        raise FootageError(f"{moment['query']!r}: cannot move from {now} to {to}")
    if to == "wanted":
        moment.update(candidates=[], file=None, source_url=None, creator=None)
    elif to == "fetched":
        if not candidates:
            raise FootageError(f"{moment['query']!r}: nothing found, try another query")
        moment["candidates"] = candidates
    else:
        if not by_sydney:
            raise FootageError(f"{moment['query']!r}: only Sydney approves a clip")
        if not file:
            raise FootageError(f"{moment['query']!r}: no file")
        moment.update(file=file, source_url=source_url, creator=creator)
    moment["state"] = to
