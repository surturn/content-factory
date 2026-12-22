"""Put the overlay kit into a hand-made Lemo-Opuscar page, or build the kit's demo page.

    python tools/lemo_kit.py <page folder>    copy fx/lemo/kit.js into the page folder
    python tools/lemo_kit.py --demo           refresh fx/lemo/demo (kit.js and events.js)

A page then loads <script src="kit.js"></script>, builds its events in build.py with
fx.overlays (seconds from film.json via film_time) and draws them with KIT.draw<Name>.
The copy is per page on purpose: an old episode keeps rebuilding with the kit it was made with.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fx.overlays import (caption_arrow_event, counter_event, focus_event, interjection_event, load_fx,  # noqa: E402
                         load_icons, loop_event, strip_event, verdict_event)

KIT = ROOT / "fx" / "lemo" / "kit.js"
DEMO = ROOT / "fx" / "lemo" / "demo"


def demo_events() -> list[dict]:
    """One event per effect, at fixed seconds, for the demo page and its render tests."""
    return [
        focus_event([(0.5, 3.5)]),   # first: it dims what is drawn before it, not the counter
        counter_event(0.5, 2.0, 0, 10000, prefix="+", label="followers", tag="micron"),
        interjection_event(1.0, "wait, so build faster?"),
        verdict_event(0.2, 3.8, "UNVERIFIED", "demo only"),
        caption_arrow_event(2.0, 4.0, "SOURCES IN THE CAPTION", load_fx()["caption_arrow"], tag="micron"),
    ]


def demo_strip() -> tuple[dict, dict]:
    """The demo's icon strip and ring (top-level, like props.json's strip and loop)."""
    strip = strip_event([(0.3, "user", "you"), (0.8, "car", "airport"), (1.3, "plane", "vegas"),
                         (1.8, "diamond", "ring")], 4.0, load_icons())
    return strip, loop_event(0.2, 3.0, 4.0)


def copy_kit(folder: Path) -> Path:
    """kit.js and icons.js (window.ICONS, every vendored icon) into a page folder."""
    if not folder.is_dir():
        sys.exit(f"not a folder: {folder}")
    dst = folder / "kit.js"
    shutil.copyfile(KIT, dst)
    icons = json.dumps(load_icons(), ensure_ascii=False)
    (folder / "icons.js").write_text(f"window.ICONS = {icons};\n", encoding="utf-8")
    return dst


def write_demo() -> None:
    copy_kit(DEMO)
    events = json.dumps(demo_events(), ensure_ascii=False)
    strip, loop = demo_strip()
    (DEMO / "events.js").write_text(f"window.EVENTS = {events};\n"
                                    f"window.STRIP = {json.dumps(strip, ensure_ascii=False)};\n"
                                    f"window.LOOP = {json.dumps(loop)};\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", type=Path, help="the page folder (holds index.html)")
    ap.add_argument("--demo", action="store_true", help="refresh fx/lemo/demo instead")
    args = ap.parse_args()
    if args.demo:
        write_demo()
        print(f"demo ready: {DEMO}")
    elif args.folder:
        print(f"copied {copy_kit(args.folder)}")
    else:
        ap.error("give a page folder or --demo")


if __name__ == "__main__":
    main()
