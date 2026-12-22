"""Vendor the Tabler outline icons the icon strip uses (issue #16), as data.

    python tools/make_icons.py

Fetches @tabler/icons (MIT) with `npm pack`, reads only the icons in WANTED from the tarball
and writes fx-assets/icons.json ({name: svg}), vendor/tabler-icons/LICENSE and VERSION.
The only step that touches the network; builds read the committed icons.json. To add an
icon, add its Tabler name to WANTED and run this again.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "fx-assets" / "icons.json"
VENDOR = ROOT / "vendor" / "tabler-icons"
WANTED = [
    "user", "users", "car", "plane", "building", "home", "phone", "mail", "inbox", "calendar", "clock",
    "cash", "credit-card", "chart-bar", "map-pin", "world", "robot", "cpu", "server", "lock", "key",
    "shield", "search", "file-text", "briefcase", "school", "shopping-cart", "truck", "heart", "diamond",
    "trophy", "bulb", "message", "camera",
]


def clean(svg: str) -> str:
    """Drop width, height and class; keep viewBox; draw in currentColor; one line."""
    svg = re.sub(r'\s(width|height|class)="[^"]*"', "", svg)
    # Tabler's invisible 24x24 bounding box: a path with stroke="none" and fill="none".
    svg = re.sub(r'<path stroke="none" d="M0 0h24v24H0z" fill="none"\s*/>', "", svg)
    svg = re.sub(r'stroke="(?!none")[^"]*"', 'stroke="currentColor"', svg)
    return re.sub(r">\s+<", "><", re.sub(r"\s+", " ", svg)).strip()


def main() -> None:
    npm = shutil.which("npm") or sys.exit("npm is not on PATH")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([npm, "pack", "@tabler/icons", "--pack-destination", tmp, "--silent"],
                       check=True, capture_output=True)
        [tgz] = Path(tmp).glob("*.tgz")
        with tarfile.open(tgz) as tar:
            names = tar.getnames()
            outline = next((str(Path(n).parent).replace("\\", "/") for n in names
                            if re.search(r"/outline/user\.svg$", n)), None)
            if outline is None:
                sys.exit("no outline/user.svg in the package; its layout changed")
            if outline != "package/icons/outline":
                print(f"note: outline icons are in {outline}")
            read = lambda n: tar.extractfile(n).read().decode("utf-8")  # noqa: E731
            icons = {}
            for name in WANTED:
                path = f"{outline}/{name}.svg"
                if path in names:
                    icons[name] = clean(read(path))
                else:
                    print(f"missing in the package, skipped: {name}")
            version = json.loads(read("package/package.json"))["version"]
            licence = read("package/LICENSE")
    OUT.write_text(json.dumps(icons, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    VENDOR.mkdir(parents=True, exist_ok=True)
    (VENDOR / "LICENSE").write_text(licence, encoding="utf-8")
    (VENDOR / "VERSION").write_text(f"@tabler/icons {version}\n", encoding="utf-8")
    print(f"{len(icons)} icons from @tabler/icons {version} -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
