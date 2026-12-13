import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from factory import ensure_layout, episode_name, episodes, raw_videos, resolve_episode, resolve_episodes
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
    assert dirs["episode"] == ep and dirs["exports"] == ep / "exports" and dirs["work"] == ep / "work"
    for key in ("transcripts", "plans", "status", "projects"):
        assert dirs[key] == ep / "work" / key and dirs[key].is_dir()
    assert not (ep / "raw").exists() and not (ep / "final").exists()


def test_takes_are_top_level_videos_only(content):
    ep = content / "Why ME" / "Reel1"
    for rel in ("a.mp4", "b.MOV", "n.png", "exports/x.mp4", "Part 1/y.mp4", "work/stock/z.mp4"):
        (ep / rel).parent.mkdir(parents=True, exist_ok=True)
        (ep / rel).write_bytes(b"x")
    assert [v.name for v in raw_videos(ep)] == ["a.mp4", "b.MOV"]


def test_new_episode_makes_the_drop_folders(tmp_path):
    (tmp_path / "Lucklotter").mkdir()
    ep = new_episode("lucklotter", "Ep2", tmp_path)
    assert ep.parent.name == "Lucklotter"
    assert all((ep / d).is_dir() for d in ("exports", "work")) and not (ep / "raw").exists()


@pytest.mark.parametrize("episode", ["Ep2", "a/b", "_x", ".x", "bad?", "dot.", ""])
def test_new_episode_refuses_bad_or_taken_names(tmp_path, episode):
    (tmp_path / "P" / "Ep2").mkdir(parents=True)
    with pytest.raises(SystemExit):
        new_episode("P", episode, tmp_path)
