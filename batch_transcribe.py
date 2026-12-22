"""Batch word-level transcription for the short-form factory.

For each episode (content/<Project>/<Episode>/), scans the takes (videos in the episode folder) for
.mp4 / .mov / .mkv, skips any file that already has
work/transcripts/<stem>.json, and transcribes the rest with
faster-whisper ("small", CUDA, float16, word_timestamps=True).

Output per file: content/<Project>/<Episode>/work/transcripts/<stem>.json
    [{"word": "hello", "start": 0.42, "end": 0.71}, ...]

Usage:
    python batch_transcribe.py                      every episode with takes, except hand-made ones
    python batch_transcribe.py "Why ME" ...         every episode of these projects
    python batch_transcribe.py "Why ME/Reel1" ...   only these episodes
    python batch_transcribe.py --dry-run         list what would be transcribed, load nothing
    python batch_transcribe.py --force           redo files that already have a transcript
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from factory import CONTENT, ROOT, ensure_layout, episode_name, episodes, raw_videos, resolve_episodes

MODEL_NAME = "small"
DEVICE = "cuda"
COMPUTE_TYPE = "float16"
# Names Whisper gets wrong: heard -> written. Whole words only.
NAMES = {"Sidney": "Sydney"}


def add_cuda_dll_dirs() -> None:
    """On Windows, CTranslate2 needs cuBLAS 12 and cuDNN 9 DLLs on the search
    path. The pip wheels (nvidia-cublas-cu12, nvidia-cudnn-cu12) ship them
    under site-packages/nvidia/*/bin, which Python does not add by itself."""
    if os.name != "nt":
        return
    try:
        import nvidia  # namespace package from the nvidia-* wheels
    except ImportError:
        return
    for base in getattr(nvidia, "__path__", []):
        for sub in ("cublas", "cudnn", "cuda_nvrtc", "cuda_runtime"):
            bin_dir = Path(base) / sub / "bin"
            if bin_dir.is_dir():
                os.add_dll_directory(str(bin_dir))
                os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")


def chosen(args: list[str], content: Path = CONTENT) -> list[Path]:
    """The episodes to work on. A bare run leaves out hand-made ones (marked with
    work/.handmade): their videos are b-roll, not takes. Naming one still runs it."""
    if args:
        return [e for a in args for e in resolve_episodes(a, content)]
    return [e for e in episodes(content)
            if raw_videos(e) and not (e / "work" / ".handmade").exists()]


def transcript_path(video: Path) -> Path:
    # <episode>/<take> -> <episode>/work/transcripts/<stem>.json
    return video.parent / "work" / "transcripts" / f"{video.stem}.json"


def pending_files(projects: list[Path], force: bool) -> list[Path]:
    files = [v for p in projects for v in raw_videos(p)]
    if force:
        return files
    return [v for v in files if not transcript_path(v).exists()]


def spell(word: str) -> str:
    for heard, written in NAMES.items():
        word = re.sub(rf"\b{heard}\b", written, word)
    return word


def transcribe(model, path: Path, language: str | None = "en") -> list[dict]:
    # Auto-detect hears Sydney's English as Swahili on some takes (Ep4, 2026-12-14)
    # and returns garbage, so English is fixed unless --language says otherwise.
    segments, info = model.transcribe(
        str(path),
        language=language,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 300},
    )
    words: list[dict] = []
    for seg in segments:  # generator: decoding happens while iterating
        for w in seg.words or []:
            text = spell(w.word.strip())
            if not text:
                continue
            words.append({
                "word": text,
                "start": round(float(w.start), 3),
                "end": round(float(w.end), 3),
            })
    print(f"    language={info.language} ({info.language_probability:.2f}) "
          f"audio={info.duration:.1f}s words={len(words)}")
    return words


def write_json(path: Path, data: list[dict]) -> None:
    # Write to a temp file first so a crash never leaves a partial .json
    # that would make the next run skip this video.
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("projects", nargs="*", help='"Project" or "Project/Episode" (default: every episode with takes)')
    ap.add_argument("--dry-run", action="store_true", help="list pending files only")
    ap.add_argument("--force", action="store_true", help="re-transcribe existing ones")
    ap.add_argument("--language", default="en", help="spoken language code, or 'auto' to detect (default: en)")
    args = ap.parse_args()

    projects = chosen(args.projects)
    if args.projects:
        for p in projects:
            ensure_layout(p)

    todo = pending_files(projects, args.force)
    if not todo:
        names = ", ".join(episode_name(p) for p in projects) or "no episode has takes yet"
        print(f"Nothing to do ({names}): no takes without a transcript.")
        return 0

    print(f"{len(todo)} file(s) to transcribe:")
    for p in todo:
        print(f"  - {p.relative_to(ROOT)}")
    if args.dry_run:
        return 0

    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    add_cuda_dll_dirs()
    from faster_whisper import WhisperModel  # imported late so --dry-run stays instant

    model = WhisperModel(MODEL_NAME, device=DEVICE, compute_type=COMPUTE_TYPE)
    failures = 0
    for p in todo:
        print(f"> {p.relative_to(ROOT)}")
        t0 = time.perf_counter()
        try:
            words = transcribe(model, p, None if args.language == "auto" else args.language)
        except Exception as exc:  # keep going with the rest of the batch
            failures += 1
            print(f"    FAILED: {exc}")
            continue
        out = transcript_path(p)
        out.parent.mkdir(parents=True, exist_ok=True)
        write_json(out, words)
        print(f"    -> {out.relative_to(ROOT)} in {time.perf_counter() - t0:.1f}s")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
