"""Make the folders for a new video.

    python new_episode.py <Project> <Episode>     e.g. python new_episode.py Lucklotter Ep2
"""
from __future__ import annotations

import sys
from pathlib import Path

from factory import CONTENT, ensure_layout, episode_name

BAD = '<>:"/\\|?*'


def _check(kind: str, name: str) -> None:
    if not name or name.startswith((".", "_")) or name.endswith((".", " ")) or any(c in BAD for c in name):
        sys.exit(f'bad {kind} name "{name}": no {BAD}, no leading . or _, no trailing . or space')


def new_episode(project: str, episode: str, content: Path = CONTENT) -> Path:
    _check("project", project)
    _check("episode", episode)
    known = content.iterdir() if content.is_dir() else []
    parent = next((p for p in known if p.is_dir() and p.name.lower() == project.lower()), content / project)
    path = parent / episode
    if path.exists():
        sys.exit(f"{episode_name(path)} already exists")
    ensure_layout(path)
    return path


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    made = new_episode(sys.argv[1], sys.argv[2])
    print(f"drop your files in {made / 'raw'}")
