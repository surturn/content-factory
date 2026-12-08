import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import move_content as mc

RULES = [("old/edit", "content/P/E/work"), ("old/raw/Cut_*", "content/P/E/work/copies/"),
         ("old/raw/*", "content/P/E/raw/")]
LINKS = [("content/P/E/work/v7.mp4", "content/P/E/final/v7.mp4")]


@pytest.fixture
def root(tmp_path):
    for f, data in {"old/edit/v7.mp4": b"v7", "old/raw/clip.mp4": b"c", "old/raw/Cut_v7.mp4": b"v7"}.items():
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / f).write_bytes(data)
    (tmp_path / "old" / "plans").mkdir()
    return tmp_path


def tree(root):
    return sorted((p.relative_to(root).as_posix(), p.read_bytes() if p.is_file() else None)
                  for p in root.rglob("*") if "journal" not in p.name)


def go(root):
    mc.apply(root, RULES, LINKS, ["content/P/E"], ["old"], root / "journal.json")


def test_apply_moves_everything(root):
    go(root)
    ep = root / "content" / "P" / "E"
    assert (ep / "raw" / "clip.mp4").is_file() and (ep / "work" / "copies" / "Cut_v7.mp4").is_file()
    assert (ep / "final" / "v7.mp4").samefile(ep / "work" / "v7.mp4")
    assert not (root / "old").exists()


def test_undo_restores_the_tree(root):
    before = tree(root)
    go(root)
    mc.undo(root, root / "journal.json")
    assert tree(root) == before


@pytest.mark.parametrize("spoil", [
    lambda r: (r / "old" / "edit" / "v7.mp4").unlink() or (r / "old" / "edit").rmdir(),
    lambda r: (r / "content" / "P" / "E" / "work").mkdir(parents=True),
])
def test_nothing_moves_when_something_is_wrong(root, spoil):
    spoil(root)
    before = tree(root)
    with pytest.raises(SystemExit):
        go(root)
    assert tree(root) == before


def test_a_second_apply_is_refused(root):
    go(root)
    with pytest.raises(SystemExit):
        go(root)


def fail_on_call(monkeypatch, n):
    real, calls = os.rename, []

    def flaky(a, b):
        calls.append(a)
        if len(calls) == n:
            raise PermissionError("file is open")
        real(a, b)

    monkeypatch.setattr(mc.os, "rename", flaky)


def test_a_failure_halfway_can_be_undone(root, monkeypatch):
    before = tree(root)
    fail_on_call(monkeypatch, 2)
    with pytest.raises(PermissionError):
        go(root)
    monkeypatch.undo()
    mc.undo(root, root / "journal.json")
    assert tree(root) == before


def test_an_interrupted_undo_can_be_run_again(root, monkeypatch):
    before = tree(root)
    go(root)
    fail_on_call(monkeypatch, 2)
    with pytest.raises(PermissionError):
        mc.undo(root, root / "journal.json")
    monkeypatch.undo()
    mc.undo(root, root / "journal.json")
    assert tree(root) == before


def test_undo_never_removes_the_last_copy(root):
    go(root)
    (root / "content" / "P" / "E" / "work" / "v7.mp4").unlink()
    mc.undo(root, root / "journal.json")
    assert (root / "content" / "P" / "E" / "final" / "v7.mp4").read_bytes() == b"v7"
