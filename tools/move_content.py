"""One-off move of the old content folders into content/<Project>/<Episode>/ (2026-12-08).

    python tools/move_content.py            show what would move
    python tools/move_content.py --apply    move
    python tools/move_content.py --undo     put everything back

Every single operation is written to the journal, so a stopped run can be undone.
Nothing is deleted except folders that are empty.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOURNAL = ROOT / "docs" / "superpowers" / "2026-12-08-moves.json"

LL, MAP, WHY = "content/Lucklotter/Ep1", "content/Making AI Personal", "content/Why ME/Reel1"
M = "Making ai personal/raw"
# (source, destination). A source may be a glob; the first rule to match a path
# claims it. A destination ending "/" means "into this folder".
RULES = [
    ("lucklotter/edit/Ep1", f"{LL}/work"),
    ("lucklotter/raw/Ep1/Lucklotter_Ep1_RoughCut_*", f"{LL}/work/raw-copies/"),
    ("lucklotter/raw/Ep1/*", f"{LL}/raw/"),
    (f"{M}/Ep1/run_mashup.py", f"{MAP}/Ep1/work/"),
    (f"{M}/Ep1/*.mp4", f"{MAP}/Ep1/raw/"),
    (f"{M}/Ep3/Part 1", f"{MAP}/Ep3/raw/"),
    (f"{M}/Ep3/part 2", f"{MAP}/Ep3/raw/"),
    (f"{M}/Ep3/part 3", f"{MAP}/Ep3/raw/"),
    (f"{M}/Ep3", f"{MAP}/Ep3/work"),
    ("Why ME/WhyMe_Reel_v1.mp4", f"{WHY}/final/"),
    ("Why ME/*.mp4", f"{WHY}/raw/"),
    ("Why ME/*.png", f"{WHY}/raw/"),
    ("Why ME/build", f"{WHY}/work/"),
    ("Why ME/ai-salon", f"{WHY}/work/"),
    ("Assetflow/assetflow1.wav", "content/Assetflow/Ep1/raw/"),
]
LINKS = [(f"{LL}/work/Lucklotter_Ep1_RoughCut_v7{s}.mp4", f"{LL}/final/Lucklotter_Ep1_RoughCut_v7{s}.mp4")
         for s in ("", "_nocaptions")]
EPISODES = [LL, f"{MAP}/Ep1", f"{MAP}/Ep3", WHY, "content/Assetflow/Ep1"]
OLD_ROOTS = ["lucklotter", "Making ai personal", "Why ME", "Assetflow"]


def expand(root: Path, rules: list[tuple[str, str]]) -> tuple[list[tuple[Path, Path]], list[str]]:
    moves, problems, claimed, targets = [], [], set(), set()
    for source, destination in rules:
        found = root.glob(source) if "*" in source else [p for p in [root / source] if p.exists()]
        found = sorted(p for p in found if p not in claimed)
        if not found:
            problems.append(f"nothing matches {source}")
        for path in found:
            claimed.add(path)
            target = root / destination / path.name if destination.endswith("/") else root / destination
            if target.exists():
                problems.append(f"already exists: {target.relative_to(root).as_posix()}")
            if target in targets:
                problems.append(f"two moves to {target.relative_to(root).as_posix()}")
            targets.add(target)
            moves.append((path, target))
    return moves, problems


def save(journal: Path, steps: list[dict]) -> None:
    """Write through a temporary file, so the journal on disk is always whole (issue #5)."""
    tmp = journal.with_name(journal.name + ".tmp")
    tmp.write_text(json.dumps(steps, indent=1), encoding="utf-8")
    os.replace(tmp, journal)


def apply(root: Path, rules, links: list[tuple[str, str]], episode_dirs: list[str],
          old_roots: list[str], journal: Path) -> None:
    if journal.exists():
        sys.exit(f"{journal.name} exists: already applied. Run --undo first.")
    moves, problems = expand(root, rules)
    problems += [f"already exists: {dst}" for _, dst in links if (root / dst).exists()]
    if problems:
        sys.exit("nothing moved:\n  " + "\n  ".join(problems))

    done: list[dict] = []
    journal.parent.mkdir(parents=True, exist_ok=True)
    save(journal, done)

    def note(op: str, **paths: Path) -> None:
        """Called BEFORE the step runs, so a crash never leaves a step unrecorded.
        undo() skips a recorded step that never ran: its destination does not exist."""
        done.append({"op": op, **{k: v.relative_to(root).as_posix() for k, v in paths.items()}})
        save(journal, done)

    def make(folder: Path) -> None:
        missing = []
        while not folder.exists():
            missing.append(folder)
            folder = folder.parent
        for m in reversed(missing):
            note("mkdir", dst=m)
            m.mkdir()

    for src, dst in moves:
        make(dst.parent)
        note("move", src=src, dst=dst)
        os.rename(src, dst)
    for episode in episode_dirs:
        for name in ("raw", "final", "work"):
            make(root / episode / name)
    for src, dst in links:
        make((root / dst).parent)
        note("link", src=root / src, dst=root / dst)
        os.link(root / src, root / dst)
    for old in old_roots:
        for folder, _, _ in os.walk(root / old, topdown=False):
            if any(os.scandir(folder)):  # not empty: leave it
                continue
            note("rmdir", dst=Path(folder))
            os.rmdir(folder)


def undo(root: Path, journal: Path) -> None:
    if not journal.exists():
        sys.exit("nothing to undo: no journal")
    for step in reversed(json.loads(journal.read_text(encoding="utf-8"))):
        op, dst = step["op"], root / step["dst"]
        if op == "rmdir":
            dst.mkdir(parents=True, exist_ok=True)
        elif op == "link":
            if dst.exists() and dst.stat().st_nlink > 1:
                dst.unlink()
        elif op == "move":
            if dst.exists():  # already moved back by an earlier, stopped undo otherwise
                (root / step["src"]).parent.mkdir(parents=True, exist_ok=True)
                os.rename(dst, root / step["src"])
        elif op == "mkdir":
            try:
                dst.rmdir()
            except OSError:  # gone already, or something new is in it
                pass
    journal.replace(journal.with_name(f"{journal.stem}.undone.json"))


def main() -> int:
    flags = sys.argv[1:]
    if flags == ["--apply"]:
        apply(ROOT, RULES, LINKS, EPISODES, OLD_ROOTS, JOURNAL)
        left = [r for r in OLD_ROOTS if (ROOT / r).exists()]
        print(f"moved. journal: {JOURNAL.relative_to(ROOT)}"
              + (f"\nNOT empty, left in place: {', '.join(left)}" if left else ""))
    elif flags == ["--undo"]:
        undo(ROOT, JOURNAL)
        print("put back")
    elif not flags:
        moves, problems = expand(ROOT, RULES)
        for src, dst in moves:
            print(f"{src.relative_to(ROOT).as_posix()}  ->  {dst.relative_to(ROOT).as_posix()}")
        print(f"{len(moves)} moves, {len(problems)} problems")
        for p in problems:
            print(f"  PROBLEM  {p}")
        return 1 if problems else 0
    else:
        sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
