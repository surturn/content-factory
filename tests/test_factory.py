import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from factory import (ensure_layout, episode_name, episodes, refresh_finished, resolve_episode,
                     resolve_episodes)
from new_episode import new_episode


@pytest.fixture
def content(tmp_path):
    for p in ("Why ME/Reel1", "Lucklotter/Ep1", "Lucklotter/Ep2", "_old/Ep1", "Lucklotter/_scrap"):
        (tmp_path / p).mkdir(parents=True)
    return tmp_path


def test_episodes_skip_hidden_folders(content):
    assert [episode_name(e) for e in episodes(content)] == ["Lucklotter/Ep1", "Lucklotter/Ep2", "Why ME/Reel1"]


@pytest.mark.parametrize("arg", ["Why ME/Reel1", "why me/reel1", "Why ME\\Reel1\\", "WHY ME/Reel1/"])
def test_an_episode_resolves_however_it_is_typed(content, arg):
    assert resolve_episode(arg, content) == (content / "Why ME" / "Reel1").resolve()


def test_a_full_path_to_an_episode_resolves(content):
    assert resolve_episode(str(content / "Why ME" / "Reel1"), content).name == "Reel1"


def test_a_project_gives_all_its_episodes(content):
    assert [e.name for e in resolve_episodes("lucklotter", content)] == ["Ep1", "Ep2"]


def test_a_project_with_one_episode_is_still_not_an_episode(content):
    with pytest.raises(SystemExit):
        resolve_episode("Why ME", content)


def test_a_project_is_not_one_episode(content):
    with pytest.raises(SystemExit) as err:
        resolve_episode("Lucklotter", content)
    assert "Lucklotter/Ep1" in str(err.value) and "Lucklotter/Ep2" in str(err.value)


@pytest.mark.parametrize("arg", ["Nope", "Lucklotter/Ep9", "_old/Ep1", ".", ".."])
def test_unknown_names_are_refused(content, arg):
    with pytest.raises(SystemExit):
        resolve_episodes(arg, content)


def test_layout(content):
    ep = content / "Why ME" / "Reel1"
    dirs = ensure_layout(ep)
    assert dirs["raw"] == ep / "raw" and dirs["final"] == ep / "final"
    for key in ("transcripts", "plans", "status", "projects"):
        assert dirs[key] == ep / "work" / key and dirs[key].is_dir()


def final(tmp_path, data=b"one"):
    f = tmp_path / "content" / "Why ME" / "Reel1" / "final" / "a.mp4"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data)
    return f


def run(tmp_path):
    return refresh_finished(tmp_path / "content", tmp_path / "finished")


def linked(tmp_path):
    return tmp_path / "finished" / "Why ME" / "Reel1_a.mp4"


def test_a_final_video_is_listed_without_a_copy(tmp_path):
    src = final(tmp_path)
    assert run(tmp_path) == [] and run(tmp_path) == []
    assert linked(tmp_path).samefile(src)


def test_a_replaced_render_updates_the_list_and_keeps_the_old_one(tmp_path):
    src = final(tmp_path)
    run(tmp_path)
    new = tmp_path / "new.mp4"
    new.write_bytes(b"two")
    new.replace(src)
    run(tmp_path)
    assert linked(tmp_path).read_bytes() == b"two"
    old = list((src.parent.parent / "work" / "replaced").iterdir())
    assert [o.read_bytes() for o in old] == [b"one"]


def test_the_last_copy_is_never_removed(tmp_path):
    src = final(tmp_path)
    run(tmp_path)
    src.unlink()
    warnings = run(tmp_path)
    assert linked(tmp_path).read_bytes() == b"one" and "Reel1_a.mp4" in warnings[0]


def test_a_listing_with_another_copy_is_removed(tmp_path):
    src = final(tmp_path)
    run(tmp_path)
    work = src.parent.parent / "work"
    work.mkdir(exist_ok=True)
    src.rename(work / "a.mp4")
    assert run(tmp_path) == [] and not linked(tmp_path).exists()


def test_a_video_that_cannot_be_listed_is_a_warning_not_a_crash(tmp_path, monkeypatch):
    final(tmp_path)

    def locked(src, dst):
        raise PermissionError("file is open")

    monkeypatch.setattr("factory.os.link", locked)
    warnings = run(tmp_path)
    assert "Reel1_a.mp4" in warnings[0] and "file is open" in warnings[0]


def test_new_episode_makes_the_drop_folders(tmp_path):
    (tmp_path / "Lucklotter").mkdir()
    ep = new_episode("lucklotter", "Ep2", tmp_path)
    assert ep.parent.name == "Lucklotter"
    assert all((ep / d).is_dir() for d in ("raw", "final", "work"))


@pytest.mark.parametrize("episode", ["Ep2", "a/b", "_x", ".x", "bad?", "dot.", ""])
def test_new_episode_refuses_bad_or_taken_names(tmp_path, episode):
    (tmp_path / "P" / "Ep2").mkdir(parents=True)
    with pytest.raises(SystemExit):
        new_episode("P", episode, tmp_path)


def test_a_stale_listing_that_is_open_is_a_warning_not_a_crash(tmp_path, monkeypatch):
    src = final(tmp_path)
    run(tmp_path)
    work = src.parent.parent / "work"
    work.mkdir(exist_ok=True)
    src.rename(work / "a.mp4")

    def locked(self, missing_ok=False):
        raise PermissionError("file is open")

    monkeypatch.setattr(Path, "unlink", locked)
    assert "file is open" in run(tmp_path)[0]


def test_two_videos_with_one_listed_name_are_reported(tmp_path):
    for episode, name, data in (("Ep1", "x_y.mp4", b"first"), ("Ep1_x", "y.mp4", b"second")):
        f = tmp_path / "content" / "P" / episode / "final" / name
        f.parent.mkdir(parents=True)
        f.write_bytes(data)
    warnings = run(tmp_path)
    assert len(warnings) == 1 and "Ep1_x/final/y.mp4" in warnings[0] and "Ep1_x_y.mp4" in warnings[0]
    assert (tmp_path / "finished" / "P" / "Ep1_x_y.mp4").read_bytes() == b"first"
    assert run(tmp_path) == warnings
