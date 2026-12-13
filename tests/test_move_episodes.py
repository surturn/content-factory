import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import move_episodes as me


def tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file() and "docs" not in p.parts}


def folders(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_dir() and "docs" not in p.parts}


@pytest.fixture
def root(tmp_path):
    ep = tmp_path / "content" / "P" / "E"
    for rel, data in {"raw/a.mp4": b"take", "raw/Part 1/b.mp4": b"part", "raw/note.md": b"md",
                      "final/v.mp4": b"final", "work/exports/d.mp4": b"draft",
                      "work/plans/a.json": b"{}"}.items():
        (ep / rel).parent.mkdir(parents=True, exist_ok=True)
        (ep / rel).write_bytes(data)
    loose = tmp_path / "content" / "P" / "E2" / "loose.mp4"
    loose.parent.mkdir(parents=True)
    loose.write_bytes(b"loose")
    (tmp_path / "finished" / "P").mkdir(parents=True)
    os.link(ep / "final" / "v.mp4", tmp_path / "finished" / "P" / "E_v.mp4")
    return tmp_path


def paths(root):
    return root / "docs" / "moves.json", root / "docs" / "manifest.json"


def test_plan_moves_raw_up_and_exports_together(root):
    p = me.plan(root)
    ep = root / "content" / "P" / "E"
    assert {d.relative_to(ep).as_posix() for _, d in p.moves} == {
        "a.mp4", "Part 1", "note.md", "exports/v.mp4", "exports/d.mp4"}
    assert [f.name for f, _ in p.links] == ["E_v.mp4"] and p.problems == []


def test_apply_keeps_every_byte(root):
    before = tree(root)
    me.apply(root, *paths(root))
    ep = "content/P/E/"
    after = tree(root)
    assert after == {
        ep + "a.mp4": b"take", ep + "Part 1/b.mp4": b"part", ep + "note.md": b"md",
        ep + "exports/v.mp4": b"final", ep + "exports/d.mp4": b"draft", ep + "work/plans/a.json": b"{}",
        "content/P/E2/loose.mp4": b"loose"}
    assert sorted(before.values()) == sorted([*after.values(), b"final"])    # the finished/ link
    for gone in ("content/P/E/raw", "content/P/E/final", "content/P/E/work/exports", "finished"):
        assert not (root / gone).exists()


def test_manifest_lists_every_file_with_its_new_place(root):
    me.apply(root, *paths(root))
    manifest = json.loads(paths(root)[1].read_text())
    assert manifest["content/P/E/raw/Part 1/b.mp4"]["new"] == "content/P/E/Part 1/b.mp4"
    assert manifest["finished/P/E_v.mp4"]["new"] == "content/P/E/exports/v.mp4"
    assert len(manifest) == 6


def test_name_clash_moves_nothing(root):
    (root / "content" / "P" / "E" / "a.mp4").write_bytes(b"other")
    before, dirs = tree(root), folders(root)
    with pytest.raises(SystemExit) as err:
        me.apply(root, *paths(root))
    assert "a.mp4" in str(err.value)
    assert tree(root) == before and folders(root) == dirs and not paths(root)[0].exists()


def test_a_raw_entry_named_like_a_layout_folder_is_refused(root):
    (root / "content" / "P" / "E" / "raw" / "work").mkdir()
    assert any("work" in p for p in me.plan(root).problems)


def test_finished_copy_that_is_not_a_link_is_kept(root):
    (root / "finished" / "P" / "only.mp4").write_bytes(b"only")
    p = me.plan(root)
    assert any("only.mp4" in n for n in p.notes)
    me.apply(root, *paths(root))
    assert (root / "finished" / "P" / "only.mp4").read_bytes() == b"only"


def test_undo_restores_everything(root):
    before, dirs = tree(root), folders(root)
    journal, manifest = paths(root)
    me.apply(root, journal, manifest)
    me.undo(root, journal, manifest)
    assert tree(root) == before and folders(root) == dirs
    assert (root / "finished" / "P" / "E_v.mp4").samefile(root / "content" / "P" / "E" / "final" / "v.mp4")
    assert not journal.exists() and journal.with_name("moves.undone.json").exists()


def test_mismatch_undoes_by_itself(root, monkeypatch):
    before, dirs = tree(root), folders(root)
    monkeypatch.setattr(me, "verify", lambda *a, **k: [] if k else ["content/P/E/a.mp4: changed"])
    with pytest.raises(SystemExit) as err:
        me.apply(root, *paths(root))
    assert "changed" in str(err.value)
    assert tree(root) == before and folders(root) == dirs


def test_a_failed_rename_undoes_by_itself(root, monkeypatch):
    before, dirs = tree(root), folders(root)
    real, calls = os.rename, []

    def locked(src, dst):
        calls.append(src)
        if len(calls) == 2:
            raise PermissionError("file is open")
        real(src, dst)

    monkeypatch.setattr(me.os, "rename", locked)
    with pytest.raises(SystemExit) as err:
        me.apply(root, *paths(root))
    assert "file is open" in str(err.value)
    monkeypatch.setattr(me.os, "rename", real)
    assert tree(root) == before and folders(root) == dirs


def test_undo_skips_a_step_that_was_only_planned(root):
    journal, manifest = paths(root)
    ep = root / "content" / "P" / "E"
    journal.parent.mkdir()
    os.rename(ep / "raw" / "a.mp4", ep / "a.mp4")
    journal.write_text(json.dumps([
        {"op": "move", "src": "content/P/E/raw/a.mp4", "dst": "content/P/E/a.mp4", "state": "done"},
        {"op": "move", "src": "content/P/E/raw/note.md", "dst": "content/P/E/note.md", "state": "planned"}]))
    me.undo(root, journal, manifest)
    assert (ep / "raw" / "a.mp4").read_bytes() == b"take" and (ep / "raw" / "note.md").exists()


def test_journal_write_is_atomic(tmp_path, monkeypatch):
    j = me.Journal(tmp_path / "j.json", tmp_path)
    j.run("mkdir", lambda: None, dst=tmp_path / "x")

    def crash(src, dst):
        raise OSError("power cut")

    monkeypatch.setattr(me.os, "replace", crash)
    with pytest.raises(OSError):
        j.run("mkdir", lambda: None, dst=tmp_path / "y")
    assert json.loads((tmp_path / "j.json").read_text()) == [
        {"op": "mkdir", "dst": "x", "state": "done"}]


def test_second_apply_is_refused(root):
    me.apply(root, *paths(root))
    with pytest.raises(SystemExit):
        me.apply(root, *paths(root))


def test_an_episode_without_raw_or_final_needs_nothing(root):
    assert not any("E2" in d.as_posix() for _, d in me.plan(root).moves)


def test_stock_clips_go_to_work_stock(root):
    clip = root / "content" / "P" / "E" / "raw" / "footage" / "c.mp4"
    clip.parent.mkdir()
    clip.write_bytes(b"stock")
    me.apply(root, *paths(root))
    assert (root / "content" / "P" / "E" / "work" / "stock" / "c.mp4").read_bytes() == b"stock"
