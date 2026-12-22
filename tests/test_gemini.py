"""The shared Gemini client (issue #35): what may be sent on a free key, and uploads that are
always deleted. Gemini itself is faked; nothing here touches the network."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fx.gemini import GeminiError, check_sendable, uploaded  # noqa: E402

EP = Path("content/Making AI Personal/Ep7 agent email")


@pytest.mark.parametrize("path", [
    EP / "exports/ep7-v2.mp4",
    EP / "work/stock/clip.mp4",
    EP / "work/footage/take1.jpg",
    Path("docs/references/seo-bros.mp4"),
])
def test_posted_and_public_files_may_be_sent(path):
    assert check_sendable(path) == path


@pytest.mark.parametrize("path, why", [
    (EP / "20261212_203131.mp4", "raw take"),
    (Path("_captures/2026-w50/thu-17-agent-email/inbox.png"), "screen capture"),
    (EP / "work/lemo-v1/stills/t_1.0.jpg", "work"),
    (Path("stock/clip.mp4"), "stock outside work"),
])
def test_everything_else_is_refused(path, why):
    with pytest.raises(GeminiError, match="free tier"):
        check_sendable(path)


def test_public_overrides_the_folder_rule():
    raw = Path("Downloads/reference-reel.mp4")
    assert check_sendable(raw, public=True) == raw


def test_captures_are_refused_even_when_called_public():
    with pytest.raises(GeminiError, match="_captures"):
        check_sendable(Path("_captures/2026-w50/inbox.png"), public=True)


class FakeFiles:
    """client.files: uploads PROCESSING once, then a given end state."""
    def __init__(self, end="ACTIVE"):
        self.end, self.deleted, self.gets = end, [], 0

    def upload(self, file):
        return SimpleNamespace(name="files/1", state=SimpleNamespace(name="PROCESSING"), uri="u", mime_type="video/mp4")

    def get(self, name):
        self.gets += 1
        return SimpleNamespace(name=name, state=SimpleNamespace(name=self.end), uri="u", mime_type="video/mp4")

    def delete(self, name):
        self.deleted.append(name)


def test_upload_waits_until_active_and_is_deleted(tmp_path):
    files = FakeFiles()
    client = SimpleNamespace(files=files)
    with uploaded(client, tmp_path / "v.mp4", sleep=lambda _: None) as up:
        assert up.state.name == "ACTIVE" and files.gets == 1
        assert files.deleted == []
    assert files.deleted == ["files/1"]


def test_upload_is_deleted_when_the_work_fails(tmp_path):
    files = FakeFiles()
    with pytest.raises(RuntimeError):
        with uploaded(SimpleNamespace(files=files), tmp_path / "v.mp4", sleep=lambda _: None):
            raise RuntimeError("boom")
    assert files.deleted == ["files/1"]


def test_failed_upload_is_reported_and_deleted(tmp_path):
    files = FakeFiles(end="FAILED")
    with pytest.raises(GeminiError, match="FAILED"):
        with uploaded(SimpleNamespace(files=files), tmp_path / "v.mp4", sleep=lambda _: None):
            pass
    assert files.deleted == ["files/1"]
