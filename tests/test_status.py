import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fx.status import StatusError, move, read_status


@pytest.fixture
def project(tmp_path):
    for d in ("work/transcripts", "work/plans", "exports"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "work" / "transcripts" / "t.json").write_text("[]")
    return tmp_path


def put(project, state):
    (project / "work" / "status").mkdir(exist_ok=True)
    (project / "work" / "status" / "t.json").write_text(json.dumps({"state": state, "note": "keep me"}))


@pytest.mark.parametrize("start,to,kw", [
    ("transcribed", "planned", {}),
    ("planned", "reviewed", {}),
    ("reviewed", "waiting_assets", {}),
    ("reviewed", "built", {}),
    ("waiting_assets", "built", {}),
    ("built", "built", {}),
    ("built", "approved", {"by_sydney": True}),
    ("approved", "built", {}),
    ("approved", "planned", {}),
    ("waiting_assets", "planned", {}),
])
def test_allowed(project, start, to, kw):
    put(project, start)
    assert move(project, "t", to, **kw) == to
    assert read_status(project, "t") == to


@pytest.mark.parametrize("start,to,kw", [
    ("planned", "built", {}),
    ("reviewed", "built", {"missing": ["a.png"]}),
    ("built", "approved", {}),
    ("transcribed", "reviewed", {}),
])
def test_refused(project, start, to, kw):
    put(project, start)
    with pytest.raises(StatusError):
        move(project, "t", to, **kw)
    assert read_status(project, "t") == start


def test_skip_allows_missing_asset(project):
    put(project, "reviewed")
    assert move(project, "t", "built", missing=["a.png"], skipped=True) == "built"


def test_move_keeps_other_fields(project):
    put(project, "planned")
    move(project, "t", "reviewed")
    assert json.loads((project / "work" / "status" / "t.json").read_text())["note"] == "keep me"


def test_state_inferred_without_file(project):
    assert read_status(project, "t") == "transcribed"
    (project / "work" / "plans" / "t.json").write_text('{"reviewed": false}')
    assert read_status(project, "t") == "planned"
    (project / "work" / "plans" / "t.json").write_text('{"reviewed": true}')
    assert read_status(project, "t") == "reviewed"
    (project / "exports" / "t.mp4").write_bytes(b"x")
    assert read_status(project, "t") == "built"
