import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import batch_transcribe as bt


def episode(root, name, handmade):
    ep = root / "P" / name
    (ep / "raw").mkdir(parents=True)
    (ep / "raw" / "clip.mp4").write_bytes(b"x")
    if handmade:
        (ep / "work").mkdir()
        (ep / "work" / ".handmade").write_text("")
    return ep


def test_a_bare_run_skips_handmade_episodes(tmp_path):
    normal = episode(tmp_path, "A", False)
    episode(tmp_path, "B", True)
    assert bt.chosen([], tmp_path) == [normal]


def test_naming_a_handmade_episode_still_runs_it(tmp_path):
    made = episode(tmp_path, "B", True)
    assert bt.chosen(["P/B"], tmp_path) == [made.resolve()]
