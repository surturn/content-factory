import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from factory import ensure_layout, episode_name, episodes, resolve_episode, resolve_episodes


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
