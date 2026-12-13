"""Move every episode to the 2026-12-13 layout: takes at the top, one exports/ folder.

    python tools/move_episodes.py            show what would move (nothing changes)
    python tools/move_episodes.py --apply    move, then check every file by size and SHA-256
    python tools/move_episodes.py --undo     put everything back

Per episode: everything in raw/ goes up into the episode folder (raw/footage/ to
work/stock/), everything in final/ and work/exports/ goes into exports/. A file in the root
finished/ is removed only when it is a hardlink to a video now in exports/.

Renames only, nothing is copied or deleted. Before the move every file involved is
fingerprinted (size, SHA-256); afterwards each one must be found unchanged at its new
place, or the whole move is undone by itself. The journal is written before and after
every step through a temporary file, so a crash cannot lose or corrupt it.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from factory import episodes  # noqa: E402

JOURNAL = ROOT / "docs" / "superpowers" / "2026-12-13-episode-moves.json"
MANIFEST = ROOT / "docs" / "superpowers" / "2026-12-13-episode-manifest.json"
RESERVED = {"exports", "work"}


@dataclass
class Plan:
    moves: list[tuple[Path, Path]] = field(default_factory=list)    # (source, target)
    links: list[tuple[Path, Path]] = field(default_factory=list)    # (finished/ link, its twin's target)
    problems: list[str] = field(default_factory=list)               # any of these: nothing moves
    notes: list[str] = field(default_factory=list)                  # told, but no reason to stop
    emptied: list[Path] = field(default_factory=list)               # folders removed once empty


def _rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def plan(root: Path) -> Plan:
    p, targets = Plan(), set()
    for ep in episodes(root / "content"):
        sources = ((ep / "raw", ep), (ep / "final", ep / "exports"), (ep / "work" / "exports", ep / "exports"))
        for folder, into in sources:
            if not folder.is_dir():
                continue
            p.emptied.append(folder)
            for entry in sorted(folder.iterdir()):
                if into == ep and entry.name == "footage" and entry.is_dir():
                    target = ep / "work" / "stock"
                else:
                    target = into / entry.name
                if into == ep and entry.name.lower() in RESERVED:
                    p.problems.append(f"{_rel(root, entry)}: named like the layout folder {entry.name}/")
                if target.exists():
                    p.problems.append(f"already exists: {_rel(root, target)}")
                if str(target).lower() in targets:
                    p.problems.append(f"two moves to {_rel(root, target)}")
                targets.add(str(target).lower())
                p.moves.append((entry, target))

    finished = root / "finished"
    exported = [(s, t) for s, t in p.moves if t.parent.name == "exports" and s.is_file()]
    for listed in sorted(finished.glob("*/*")) if finished.is_dir() else []:
        twin = next((t for s, t in exported if listed.is_file() and listed.samefile(s)), None)
        if twin:
            p.links.append((listed, twin))
        else:
            p.notes.append(f"{_rel(root, listed)}: not a link to an exported video, kept")
    if finished.is_dir():
        p.emptied += [d for d in sorted(finished.iterdir()) if d.is_dir()] + [finished]
    return p


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(root: Path, p: Plan) -> dict[str, dict]:
    """Every file the move touches: its path now -> where it will be, size, SHA-256."""
    manifest = {}
    for src, dst in p.moves:
        files = [src] if src.is_file() else sorted(f for f in src.rglob("*") if f.is_file())
        for f in files:
            new = dst if f == src else dst / f.relative_to(src)
            manifest[_rel(root, f)] = {"new": _rel(root, new), "size": f.stat().st_size, "sha256": _sha256(f)}
    for listed, twin in p.links:
        manifest[_rel(root, listed)] = {"new": _rel(root, twin), "size": listed.stat().st_size,
                                        "sha256": _sha256(listed)}
    return manifest


def verify(root: Path, manifest: dict[str, dict], side: str = "new") -> list[str]:
    """Problems with any file of the manifest: missing, or not the same bytes."""
    problems = []
    for old, entry in manifest.items():
        f = root / (entry["new"] if side == "new" else old)
        if not f.is_file():
            problems.append(f"{_rel(root, f)}: missing")
        elif f.stat().st_size != entry["size"] or _sha256(f) != entry["sha256"]:
            problems.append(f"{_rel(root, f)}: changed")
    return problems


def _write(path: Path, data) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
    os.replace(tmp, path)


class Journal:
    """Each step is saved as planned before it runs and as done after."""

    def __init__(self, path: Path, root: Path):
        self.path, self.root, self.steps = path, root, []
        path.parent.mkdir(parents=True, exist_ok=True)
        _write(path, self.steps)

    def run(self, op: str, action, **paths: Path) -> None:
        step = {"op": op, **{k: _rel(self.root, v) for k, v in paths.items()}, "state": "planned"}
        self.steps.append(step)
        _write(self.path, self.steps)
        action()
        step["state"] = "done"
        _write(self.path, self.steps)

    def make(self, folder: Path) -> None:
        missing = []
        while not folder.exists():
            missing.append(folder)
            folder = folder.parent
        for m in reversed(missing):
            self.run("mkdir", m.mkdir, dst=m)


def _unlink(listed: Path, twin: Path) -> None:
    if not listed.samefile(twin):
        raise OSError(f"{listed} is no longer the same file as {twin}")
    listed.unlink()


def apply(root: Path, journal: Path, manifest_path: Path) -> None:
    if journal.exists():
        sys.exit(f"{journal.name} exists: already applied. Run --undo first.")
    p = plan(root)
    if p.problems:
        sys.exit("nothing moved:\n  " + "\n  ".join(p.problems))
    manifest = fingerprint(root, p)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    _write(manifest_path, manifest)

    j = Journal(journal, root)
    try:
        for src, dst in p.moves:
            j.make(dst.parent)
            j.run("move", lambda s=src, d=dst: os.rename(s, d), src=src, dst=dst)
        for listed, twin in p.links:
            j.run("unlink", lambda l=listed, t=twin: _unlink(l, t), src=twin, dst=listed)
        for folder in p.emptied:
            if folder.is_dir() and not any(folder.iterdir()):
                j.run("rmdir", folder.rmdir, dst=folder)
        problems = verify(root, manifest)
    except OSError as e:
        problems = [f"stopped: {e}"]
    if problems:
        back = undo(root, journal, manifest_path)
        sys.exit("put everything back, because:\n  " + "\n  ".join(problems)
                 + ("\nAND the check after putting back found:\n  " + "\n  ".join(back) if back else ""))


def undo(root: Path, journal: Path, manifest_path: Path) -> list[str]:
    """Reverse every step that ran. Returns problems found checking the manifest after."""
    if not journal.exists():
        sys.exit("nothing to undo: no journal")
    for step in reversed(json.loads(journal.read_text(encoding="utf-8"))):
        op, dst = step["op"], root / step["dst"]
        if op == "move":
            src = root / step["src"]
            if dst.exists() and not src.exists():     # a planned step that never ran has no dst
                src.parent.mkdir(parents=True, exist_ok=True)
                os.rename(dst, src)
        elif op == "unlink":
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                os.link(root / step["src"], dst)
        elif op == "rmdir":
            dst.mkdir(parents=True, exist_ok=True)
        elif op == "mkdir":
            try:
                dst.rmdir()
            except OSError:  # gone already, or something new is in it
                pass
    journal.replace(journal.with_name(f"{journal.stem}.undone.json"))
    if not manifest_path.exists():
        return []
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_path.replace(manifest_path.with_name(f"{manifest_path.stem}.undone.json"))
    return verify(root, manifest, side="old")


def main() -> int:
    flags = sys.argv[1:]
    if flags == ["--apply"]:
        apply(ROOT, JOURNAL, MANIFEST)
        n = len(json.loads(MANIFEST.read_text(encoding="utf-8")))
        print(f"moved and checked {n} files. journal: {_rel(ROOT, JOURNAL)}")
    elif flags == ["--undo"]:
        problems = undo(ROOT, JOURNAL, MANIFEST)
        print("put back" if not problems else "put back, but:\n  " + "\n  ".join(problems))
        return 1 if problems else 0
    elif not flags:
        p = plan(ROOT)
        for src, dst in p.moves:
            print(f"{_rel(ROOT, src)}  ->  {_rel(ROOT, dst)}")
        for listed, twin in p.links:
            print(f"{_rel(ROOT, listed)}  removed (same file as {_rel(ROOT, twin)})")
        for note in p.notes:
            print(f"  NOTE  {note}")
        print(f"{len(p.moves)} moves, {len(p.links)} links, {len(p.problems)} problems")
        for problem in p.problems:
            print(f"  PROBLEM  {problem}")
        return 1 if p.problems else 0
    else:
        sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
