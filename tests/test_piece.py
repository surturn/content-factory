"""--piece builds one part of a hand-made reel with the remotion engine only."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "build_short.py"), *args],
                          capture_output=True, text=True, cwd=ROOT)


def test_piece_refuses_other_engines():
    r = run("Test/Nothing", "x.mp4", "--piece")
    assert r.returncode != 0
    assert "--piece needs --engine remotion" in r.stderr


def test_piece_is_listed_in_help():
    r = run("--help")
    assert "--piece" in r.stdout
