"""The look of one video: a preset from template.json, plus overrides.

There is no default. Each edit plan names its own ("look": "studio", or
{"preset": "studio", "accent": "#00e0ff"}), or --look does.
"""
from __future__ import annotations

import json
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "template-short" / "template.json"
BACKDROPS = ("original", "darken", "soft", "dim", "color", "image")


class LookError(Exception):
    pass


def load_presets() -> dict:
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))["fx"]["looks"]


def resolve_look(value: str | dict | None, presets: dict) -> dict:
    choices = ", ".join(presets)
    if not value:
        raise LookError(f'no look chosen: set "look" in the plan or pass --look ({choices})')
    overrides = {} if isinstance(value, str) else dict(value)
    name = value if isinstance(value, str) else overrides.pop("preset", None)
    if name not in presets:
        raise LookError(f"unknown look {name!r}; choose one of {choices}")
    known = {k for p in presets.values() for k in p}
    if unknown := set(overrides) - known:
        raise LookError(f"unknown look setting(s) {', '.join(sorted(unknown))}; "
                        f"known: {', '.join(sorted(known))}")
    look = {**presets[name], **overrides, "name": name}
    if look["backdrop"] not in BACKDROPS:
        raise LookError(f"backdrop must be one of {', '.join(BACKDROPS)}, not {look['backdrop']!r}")
    if look["backdrop"] == "image" and not look.get("image"):
        raise LookError('backdrop "image" needs "image": a file inside the episode folder')
    return look


def needs_matte(look: dict, effect_names: list[str]) -> bool:
    needs = {"text-behind", "retro-print", "footage:overlay", "mood"}
    return look["backdrop"] != "original" or bool(needs & set(effect_names))
