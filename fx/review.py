"""A viewer's review of a rendered short, by a Gemini model that watches it.

Everything here except `watch` works without the network, so it is tested offline.
The key, model choice, retries, uploads and the rule on what may be sent live in
fx/gemini.py: on the free tier only videos that will be posted anyway are sent.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fx.gemini import GeminiError as ReviewError
from fx.gemini import ask, candidates, check_sendable, client, find_key, pick_model, uploaded  # noqa: F401

KINDS = ("hook", "pacing", "delivery", "script", "captions", "safe-zone",
         "b-roll", "graphics", "sound", "picture", "call-to-action")
DEFAULT_FPS = 2          # frames Gemini samples per second of video (its own default is 1)

SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "summary": {"type": "STRING"},
        "hook": {"type": "STRING"},
        "notes": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "time": {"type": "STRING"},
                    "kind": {"type": "STRING", "enum": list(KINDS)},
                    "severity": {"type": "INTEGER"},
                    "note": {"type": "STRING"},
                    "fix": {"type": "STRING"},
                },
                "required": ["time", "kind", "severity", "note", "fix"],
            },
        },
    },
    "required": ["summary", "hook", "notes"],
}


def prompt(template: dict) -> str:
    """The brief Gemini watches with, its numbers taken from template.json."""
    spec, safe = template["spec"], template["captions"]["safe_zone"]
    h = spec["height"]
    return f"""You are a senior short-form video editor reviewing a vertical {spec['width']}x{h} video \
before it is posted on TikTok, Instagram Reels and YouTube Shorts. Watch it the way a viewer \
scrolling a feed would, sound on, and give notes the editor can act on.

Check, with the time of each problem as MM:SS:
- hook: does the first 3 seconds give a reason to keep watching? Is the first frame strong?
- pacing: any stretch over 10 seconds where nothing changes on screen; dead air; a cut that \
clips a word; a beat that drags.
- delivery: flat or rushed lines, stumbles, a line that does not land.
- script: unclear ideas, a missing step in the argument, words that are wrong or misheard in captions.
- captions: spelling, timing against the voice, words that are hard to read.
- safe-zone: text or a key face placed where the app covers it. The top bar covers about \
the top {round(0.09 * h)} px, the right-hand buttons the right 15%, and the caption and \
username area the bottom {round(0.2 * h)} px. Captions should sit between {safe['top']:.0%} \
and {safe['bottom']:.0%} of the height.
- b-roll and graphics: shots or cards that do not match what is being said at that moment, \
or that arrive late or early against the word they illustrate.
- sound: music too loud under the voice, clicks, sudden jumps in level.
- picture: a face that is too dark, soft focus, frozen or black frames.
- call-to-action: is it clear what the viewer should do, and is it readable?

Severity is 1 to 10: 10 means a viewer will scroll away or the post looks broken, 1 is polish. \
Only real problems: no praise, no notes you are unsure of. If something is good, say so once in \
the summary. In "hook" give a one-line verdict on the first 3 seconds."""


def mmss(t: str) -> float:
    """'01:05' or '1:05.5' -> seconds, for sorting. Unreadable times sort last."""
    try:
        parts = [float(p) for p in t.strip().split(":")]
    except ValueError:
        return float("inf")
    secs = 0.0
    for p in parts:
        secs = secs * 60 + p
    return secs


def parse(text: str) -> dict:
    """Gemini's JSON answer, notes sorted by time, severity clamped to 1..10."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ReviewError(f"the answer was not JSON: {e}") from None
    if not isinstance(data, dict) or not isinstance(data.get("notes"), list):
        raise ReviewError("the answer has no notes list")
    notes = []
    for n in data["notes"]:
        try:
            sev = int(n.get("severity", 1))
        except (TypeError, ValueError):
            sev = 1
        notes.append({**n, "severity": min(10, max(1, sev))})
    data["notes"] = sorted(notes, key=lambda n: mmss(str(n.get("time", ""))))
    return data


def _cell(value: Any) -> str:
    return str(value).replace("|", "/").replace("\n", " ").strip()


def markdown(review: dict, video: str, model: str) -> str:
    """The review as a page Sydney can read."""
    lines = [f"# Review: {video}", "",
             f"Model: {model}. Read by a machine: check each note by eye before acting on it.", "",
             "## Summary", "", review.get("summary", "").strip(), "",
             "## Hook", "", review.get("hook", "").strip(), "", "## Notes", ""]
    notes = review["notes"]
    if not notes:
        return "\n".join(lines + ["None."]) + "\n"
    lines += ["| Time | Kind | Sev | Note | Fix |", "|---|---|---|---|---|"]
    for n in notes:
        lines.append("| " + " | ".join(_cell(n.get(k, "")) for k in ("time", "kind", "severity", "note", "fix")) + " |")
    worst = max(notes, key=lambda n: n["severity"])
    lines += ["", f"Worst: {worst['time']} {worst['kind']} (severity {worst['severity']})."]
    return "\n".join(lines) + "\n"


def watch(video: Path, key: str, brief: str, model: str | None = None,
          fps: float = DEFAULT_FPS, public: bool = False, log=lambda _: None) -> tuple[dict, str]:
    """Upload the video, have Gemini watch it, delete the upload. Returns (review, model).
    Only a video fx.gemini.check_sendable allows is uploaded."""
    from google.genai import types

    check_sendable(video, public)
    gc = client(key)
    models = candidates([m.name for m in gc.models.list()], model)
    with uploaded(gc, video, log=log) as upload:
        log(f"asking {models[0]} (it watches at {fps:g} frames a second; a minute or two)")
        clip = types.Part(file_data=types.FileData(file_uri=upload.uri, mime_type=upload.mime_type),
                          video_metadata=types.VideoMetadata(fps=fps))
        answer, name = ask(lambda m: gc.models.generate_content(
            model=m,
            contents=types.Content(role="user", parts=[clip, types.Part(text=brief)]),
            config=types.GenerateContentConfig(response_mime_type="application/json",
                                               response_schema=SCHEMA, temperature=0.2),
        ), models, log=log)
    if not answer.text:
        raise ReviewError("Gemini gave no answer (blocked or empty)")
    return parse(answer.text), name
