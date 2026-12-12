"""Search Pixabay for stock clips.

Search approach as in app/services/material.py of harry0703/MoneyPrinterTurbo (MIT).
Pixabay's API terms: cache a search for 24 hours, no mass downloads, show the source.
https://pixabay.com/api/docs/
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

from fx.footage import FootageError

ROOT = Path(__file__).resolve().parents[1]
API = "https://pixabay.com/api/videos/"
CACHE_SECONDS = 24 * 60 * 60
SHORT_SIDE = 1080
TRIES = 3


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "content-factory"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def api_key(name: str = "PIXABAY_API_KEY", root: Path = ROOT) -> str | None:
    """From the environment, else the NAME=value line in the settings file."""
    if os.environ.get(name):
        return os.environ[name].strip()
    settings = root / ".env"
    if settings.is_file():
        for line in settings.read_text(encoding="utf-8-sig").splitlines():
            left, _, value = line.strip().removeprefix("export ").partition("=")
            if left.strip() == name:
                return value.strip().strip("\"'") or None
    return None


def download(url: str, fetch: Callable[[str], bytes] = get) -> bytes:
    """fetch(url), tried again if the connection drops. Errors never carry the URL (it holds the key)."""
    for attempt in range(1, TRIES + 1):
        try:
            return fetch(url)
        except urllib.error.HTTPError as e:           # an answer, so asking again will not help
            raise FootageError(f"pixabay answered {e.code}") from None
        except (OSError, http.client.HTTPException) as e:
            if attempt == TRIES:
                raise FootageError(f"connection to pixabay failed: "
                                   f"{getattr(e, 'reason', type(e).__name__)}") from None


def _rendition(videos: dict) -> dict | None:
    """The smallest size that is 1080 on its short side, else the largest."""
    sizes = sorted((v for v in videos.values() if v.get("url")), key=lambda v: v["width"] * v["height"])
    if not sizes:
        return None
    return next((v for v in sizes if min(v["width"], v["height"]) >= SHORT_SIDE), sizes[-1])


def search(query: str, key: str, cache: Path, *, fetch: Callable[[str], bytes] = get,
           now: Callable[[], float] = time.time, portrait_first: bool = True) -> list[dict]:
    """Clips shaped like the slot first; Pixabay's popularity order within each group."""
    saved = cache / f"{hashlib.sha1(query.encode()).hexdigest()[:16]}.json"
    data = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else None
    if data is None or now() - data["at"] >= CACHE_SECONDS:
        url = API + "?" + urllib.parse.urlencode(
            {"key": key, "q": query[:100], "per_page": 20, "safesearch": "true"})
        data = {"at": now(), "hits": json.loads(download(url, fetch))["hits"]}
        cache.mkdir(parents=True, exist_ok=True)
        saved.write_text(json.dumps(data), encoding="utf-8")
    hits = []
    for h in data["hits"]:
        if size := _rendition(h.get("videos", {})):
            hits.append({"source": "pixabay", "id": h["id"], "page": h["pageURL"], "creator": h["user"],
                         "url": size["url"], "width": size["width"], "height": size["height"],
                         "duration": h.get("duration", 0)})
    return sorted(hits, key=lambda h: (h["width"] >= h["height"]) == portrait_first)
