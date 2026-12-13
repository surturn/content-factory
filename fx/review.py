"""A viewer's review of a rendered short, by a Gemini model that watches it.

Everything here except `watch` works without the network, so it is tested offline.
The free tier of the Gemini API may use what is uploaded to improve Google's
products: send only videos that will be posted anyway, never client footage on a
free key.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from fx.stock import api_key

KEY_NAMES = ("GOOGLE_API_KEY", "google_api_key", "GEMINI_API_KEY")
KINDS = ("hook", "pacing", "delivery", "script", "captions", "safe-zone",
         "b-roll", "graphics", "sound", "picture", "call-to-action")
DEFAULT_FPS = 2          # frames Gemini samples per second of video (its own default is 1)
UPLOAD_WAIT = 300        # seconds to wait for an upload to become usable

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


class ReviewError(Exception):
    pass


def find_key(root: Path) -> str | None:
    """The Gemini key from the environment or .env, under any of its usual names."""
    for name in KEY_NAMES:
        if key := api_key(name, root=root):
            return key
    return None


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


def candidates(names: list[str], wanted: str | None = None) -> list[str]:
    """Models to try in order: the one asked for alone, else the Flash models that are not
    lite, image, audio or speech variants, newest first. Names come from client.models.list()."""
    names = [n.removeprefix("models/") for n in names]
    if wanted:
        if wanted.removeprefix("models/") in names:
            return [wanted.removeprefix("models/")]
        raise ReviewError(f"model {wanted} is not available to this key")
    skip = ("lite", "image", "audio", "tts", "live", "embedding", "exp")
    flash = [n for n in names if n.startswith("gemini-") and "flash" in n
             and not any(s in n for s in skip)]
    if not flash:
        raise ReviewError("no Gemini Flash model is available to this key")

    def rank(n: str) -> tuple:
        try:
            v = tuple(int(x) for x in n.removeprefix("gemini-").split("-")[0].split("."))
        except ValueError:
            v = (0,)
        return (v, "preview" not in n, "latest" not in n, n)
    return sorted(flash, key=rank, reverse=True)


def pick_model(names: list[str], wanted: str | None = None) -> str:
    """The first model `candidates` would try."""
    return candidates(names, wanted)[0]


BUSY = (429, 503)        # Gemini is overloaded or the free quota is spent: wait, then another model
TRIES = 3                # per model
MODELS_TRIED = 3         # Flash models tried before giving up


def ask(call, models: list[str], sleep=time.sleep, log=print) -> tuple[Any, str]:
    """call(model) until one answers. A busy answer (429, 503) is retried with a growing
    wait, then the next model is tried. Any other error stops at once."""
    from google.genai import errors

    last = None
    for model in models[:MODELS_TRIED]:
        for attempt in range(1, TRIES + 1):
            try:
                return call(model), model
            except errors.APIError as e:
                if e.code not in BUSY:
                    raise ReviewError(f"{model} answered {e.code}: {e.message}") from None
                last = f"{model} answered {e.code}: {e.message}"
                log(f"{model} busy ({e.code}), try {attempt} of {TRIES}")
                if attempt < TRIES:
                    sleep(10 * attempt)
    raise ReviewError(f"every model was busy; last: {last}")


def watch(video: Path, key: str, brief: str, model: str | None = None,
          fps: float = DEFAULT_FPS) -> tuple[dict, str]:
    """Upload the video, have Gemini watch it, delete the upload. Returns (review, model)."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=key)
    models = candidates([m.name for m in client.models.list()], model)
    upload = client.files.upload(file=str(video))
    try:
        waited = 0
        while upload.state and upload.state.name == "PROCESSING":
            if waited >= UPLOAD_WAIT:
                raise ReviewError(f"the upload was still processing after {UPLOAD_WAIT} s")
            time.sleep(5)
            waited += 5
            upload = client.files.get(name=upload.name)
        if upload.state and upload.state.name != "ACTIVE":
            raise ReviewError(f"the upload ended as {upload.state.name}")
        clip = types.Part(file_data=types.FileData(file_uri=upload.uri, mime_type=upload.mime_type),
                          video_metadata=types.VideoMetadata(fps=fps))
        answer, name = ask(lambda m: client.models.generate_content(
            model=m,
            contents=types.Content(role="user", parts=[clip, types.Part(text=brief)]),
            config=types.GenerateContentConfig(response_mime_type="application/json",
                                               response_schema=SCHEMA, temperature=0.2),
        ), models)
    finally:
        try:
            client.files.delete(name=upload.name)
        except Exception:      # an upload expires by itself after 48 hours
            pass
    if not answer.text:
        raise ReviewError("Gemini gave no answer (blocked or empty)")
    return parse(answer.text), name
