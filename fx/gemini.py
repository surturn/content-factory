"""The shared Gemini client (issue #35): key, model choice, retries, uploads, and what may be sent.

The key is on Google's free tier, which may use whatever is uploaded to improve Google's
products. So only material that is public or will be posted anyway may go: an episode's
exports/, the stock in work/stock/ and work/footage/, and public reference reels in
docs/references/. Raw takes, screen captures (_captures/) and client footage never go.
A file outside those folders may be sent only when the caller says it is public on purpose,
and never one from _captures/, which can hold private inboxes and numbers.

Everything here but `client` works without the network and is tested offline.
"""
from __future__ import annotations

import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from fx.stock import api_key

KEY_NAMES = ("GOOGLE_API_KEY", "google_api_key", "GEMINI_API_KEY")
UPLOAD_WAIT = 300        # seconds to wait for an upload to become usable
HTTP_TIMEOUT = 300       # seconds one request may take; a 41 MB upload took 106 s on 22 Dec.
                         # Without it a stalled connection hangs forever (issue #42).
BUSY = (429, 503)        # Gemini is overloaded or the free quota is spent: wait, then another model
TRIES = 3                # per model
MODELS_TRIED = 3         # Flash models tried before giving up

# Folder names (as consecutive path parts) whose files may be sent on the free tier.
SENDABLE = (("exports",), ("work", "stock"), ("work", "footage"), ("docs", "references"))
NEVER = "_captures"


class GeminiError(Exception):
    pass


def find_key(root: Path) -> str | None:
    """The Gemini key from the environment or .env, under any of its usual names."""
    for name in KEY_NAMES:
        if key := api_key(name, root=root):
            return key
    return None


def check_sendable(path: Path, public: bool = False) -> Path:
    """The path, if the free tier may see it; otherwise GeminiError with the reason."""
    parts = tuple(p.lower() for p in Path(path).parts[:-1])
    if NEVER in parts:
        raise GeminiError(f"{path}: screen captures in {NEVER}/ can hold private data and never go "
                          f"to Gemini's free tier, which may train on uploads")
    if public:
        return path
    for folder in SENDABLE:
        n = len(folder)
        if any(parts[i:i + n] == folder for i in range(len(parts) - n + 1)):
            return path
    allowed = ", ".join("/".join(f) + "/" for f in SENDABLE)
    raise GeminiError(f"{path}: the free tier may train on uploads, so only files in {allowed} are "
                      f"sent (raw takes, work files and client footage are not). Use public=True "
                      f"(review.py --public) only for something public on purpose, such as a downloaded "
                      f"reference reel")


def candidates(names: list[str], wanted: str | None = None) -> list[str]:
    """Models to try in order: the one asked for alone, else the Flash models that are not
    lite, image, audio or speech variants, newest first. Names come from client.models.list()."""
    names = [n.removeprefix("models/") for n in names]
    if wanted:
        if wanted.removeprefix("models/") in names:
            return [wanted.removeprefix("models/")]
        raise GeminiError(f"model {wanted} is not available to this key")
    skip = ("lite", "image", "audio", "tts", "live", "embedding", "exp")
    flash = [n for n in names if n.startswith("gemini-") and "flash" in n
             and not any(s in n for s in skip)]
    if not flash:
        raise GeminiError("no Gemini Flash model is available to this key")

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


def transient() -> tuple[type[Exception], ...]:
    """Network errors worth retrying: a request that timed out or could not connect.
    google-genai 3.9 talks through httpx2 (a fork with its own classes); httpx is an option."""
    import importlib
    found = []
    for name in ("httpx2", "httpx"):
        try:
            lib = importlib.import_module(name)
        except ImportError:
            continue
        found += [lib.TimeoutException, lib.ConnectError]
    return tuple(found)


def ask(call, models: list[str], sleep=time.sleep, log=print) -> tuple[Any, str]:
    """call(model) until one answers. A busy answer (429, 503) or a timeout is retried with
    a growing wait, then the next model is tried. Any other error stops at once."""
    from google.genai import errors

    last = None
    for model in models[:MODELS_TRIED]:
        for attempt in range(1, TRIES + 1):
            try:
                return call(model), model
            except errors.APIError as e:
                if e.code not in BUSY:
                    raise GeminiError(f"{model} answered {e.code}: {e.message}") from None
                last = f"{model} answered {e.code}: {e.message}"
                log(f"{model} busy ({e.code}), try {attempt} of {TRIES}")
            except transient() as e:
                last = f"{model} did not answer: {type(e).__name__}"
                log(f"{model} did not answer ({type(e).__name__}), try {attempt} of {TRIES}")
            if attempt < TRIES:
                sleep(10 * attempt)
    raise GeminiError(f"every model was busy; last: {last}")


def client(key: str):
    """A google-genai client for the key, whose requests give up after HTTP_TIMEOUT seconds."""
    from google import genai
    from google.genai import types
    return genai.Client(api_key=key, http_options=types.HttpOptions(timeout=HTTP_TIMEOUT * 1000))


@contextmanager
def uploaded(gclient, path: Path, sleep=time.sleep, log=lambda _: None) -> Iterator[Any]:
    """Upload a file, wait until Gemini can use it, and delete it afterwards, whatever happens.
    Callers check_sendable() first; an upload expires by itself after 48 hours anyway."""
    log(f"uploading {Path(path).name} ({Path(path).stat().st_size / 1e6:.1f} MB)"
        if Path(path).exists() else f"uploading {Path(path).name}")
    upload = gclient.files.upload(file=str(path))
    log("uploaded, waiting for Gemini to process it")
    try:
        waited = 0
        while upload.state and upload.state.name == "PROCESSING":
            if waited >= UPLOAD_WAIT:
                raise GeminiError(f"the upload was still processing after {UPLOAD_WAIT} s")
            sleep(5)
            waited += 5
            upload = gclient.files.get(name=upload.name)
        if upload.state and upload.state.name != "ACTIVE":
            raise GeminiError(f"the upload ended as {upload.state.name}")
        yield upload
    finally:
        try:
            gclient.files.delete(name=upload.name)
        except Exception:
            pass
