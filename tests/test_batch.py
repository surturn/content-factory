import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_short import build_each


def test_one_failing_video_does_not_stop_the_batch():
    done = []

    def build(name):
        if name == "a":
            sys.exit("face too dark")
        if name == "b":
            raise subprocess.CalledProcessError(1, "npx")
        done.append(name)

    assert build_each([Path("a"), Path("b"), Path("c")], lambda p: build(p.name)) == ["a", "b"]
    assert done == ["c"]
