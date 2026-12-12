import http.client
import io
import json
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import footage
from fx.footage import FootageError, load_record
from fx.stock import api_key, download, search


def hit(i, w, h):
    sizes = {"large": (0, 0, ""), "medium": (w, h, f"https://cdn.test/{i}.mp4"),
             "small": (w * 2 // 3, h * 2 // 3, f"https://cdn.test/{i}s.mp4")}
    return {"id": i, "pageURL": f"https://pixabay.test/v/{i}/", "user": f"user{i}", "duration": 2,
            "videos": {k: {"width": a, "height": b, "url": u} for k, (a, b, u) in sizes.items()}}


BODY = json.dumps({"hits": [hit(1, 1920, 1080), hit(2, 1080, 1920)]}).encode()


def fake(url):
    return BODY


def raising(code):
    def get(url):
        raise urllib.error.HTTPError(url, code, "no", {}, io.BytesIO(b""))
    return get


def test_portrait_first(tmp_path):
    assert [h["id"] for h in search("cafe", "K", tmp_path, fetch=fake)] == [2, 1]


def test_takes_the_smallest_size_with_a_1080_short_side(tmp_path):
    # the "small" sizes are 720 on the short side, so "medium" it is
    portrait, wide = search("cafe", "K", tmp_path, fetch=fake)
    assert (portrait["url"], wide["height"]) == ("https://cdn.test/2.mp4", 1080)


def test_cached_for_24_hours_without_the_key(tmp_path):
    calls = []

    def get(url):
        calls.append(url)
        return BODY

    for t in (0, 86_399, 86_401):
        search("cafe", "SECRET123", tmp_path, fetch=get, now=lambda: t)
    assert len(calls) == 2
    assert "safesearch=true" in calls[0] and "per_page=20" in calls[0]
    assert not any("SECRET123" in p.read_text() for p in tmp_path.iterdir())


def test_no_hits(tmp_path):
    assert search("zzz", "K", tmp_path, fetch=lambda u: b'{"hits": []}') == []


@pytest.mark.parametrize("code", [400, 429])
def test_error_never_shows_key(tmp_path, code):
    with pytest.raises(FootageError) as e:
        search("cafe", "SECRET123", tmp_path, fetch=raising(code))
    assert "SECRET123" not in str(e.value) and str(code) in str(e.value)
    assert e.value.__suppress_context__   # a traceback would print the URL


@pytest.mark.parametrize("line", ['PIXABAY_API_KEY="abc"', "PIXABAY_API_KEY=abc ",
                                  "export PIXABAY_API_KEY='abc'"])
def test_key_from_the_settings_file(tmp_path, monkeypatch, line):
    monkeypatch.delenv("PIXABAY_API_KEY", raising=False)
    (tmp_path / ".env").write_text("OTHER=1\n" + line + "\n", encoding="utf-8-sig")
    assert api_key(root=tmp_path) == "abc"


def test_no_key(tmp_path, monkeypatch):
    monkeypatch.delenv("PIXABAY_API_KEY", raising=False)
    assert api_key(root=tmp_path) is None


# ---- the command

@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    out = tmp_path_factory.mktemp("clip") / "c.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=1",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)], check=True)
    return out


@pytest.fixture
def episode(tmp_path, monkeypatch):
    monkeypatch.setenv("PIXABAY_API_KEY", "K")
    plans = tmp_path / "work" / "plans"
    plans.mkdir(parents=True)
    plans.joinpath("take1.json").write_text(json.dumps(
        {"reviewed": True, "footage": [{"first": 0, "last": 2, "query": "busy cafe", "layout": "split"}]}))
    return tmp_path


def web(clip):
    return lambda url: clip.read_bytes() if url.startswith("https://cdn.test/") else BODY


def run(episode, *args, fetch=fake):
    return footage.main(["P/E", "take1.mp4", *args], content=episode, fetch=fetch)


def test_search_downloads_and_makes_the_sheet(episode, clip):
    assert run(episode, fetch=web(clip)) == 0
    [m] = load_record(episode, "take1")
    assert (m["state"], [c["letter"] for c in m["candidates"]]) == ("fetched", ["a", "b"])
    assert (episode / m["candidates"][0]["file"]).is_file()
    assert (episode / "work" / "footage" / "take1.jpg").is_file()


def test_pick_copies_clip_and_records_source(episode, clip):
    run(episode, fetch=web(clip))
    assert run(episode, "--pick", "1a") == 0
    [m] = load_record(episode, "take1")
    assert (m["state"], m["file"], m["creator"]) == ("approved", "raw/footage/1-1.mp4", "user1")
    assert m["source_url"] == "https://pixabay.test/v/1/" and (episode / m["file"]).is_file()
    assert run(episode, "--pick", "1b") == 0                      # a change of mind
    assert load_record(episode, "take1")[0]["file"] == "raw/footage/1-2.mp4"


def test_add_without_key(episode, clip, monkeypatch):
    monkeypatch.delenv("PIXABAY_API_KEY")
    monkeypatch.setattr(footage, "ROOT", episode)
    assert run(episode, "--add", "1", str(clip), "--source", "https://www.pexels.com/video/1/") == 0
    [m] = load_record(episode, "take1")
    assert (m["state"], m["source_url"]) == ("approved", "https://www.pexels.com/video/1/")


def test_no_key_says_what_to_set(episode, monkeypatch, capsys):
    monkeypatch.delenv("PIXABAY_API_KEY")
    monkeypatch.setattr(footage, "ROOT", episode)
    assert run(episode) == 1
    out = capsys.readouterr().out
    assert "PIXABAY_API_KEY" in out and "--add" in out


def test_no_hits_names_the_moment(episode, capsys):
    assert run(episode, fetch=lambda u: b'{"hits": []}') == 1
    assert load_record(episode, "take1")[0]["state"] == "wanted"
    assert "busy cafe" in capsys.readouterr().out


@pytest.mark.parametrize("args", [("--pick", "9a"), ("--pick", "1z"),
                                  ("--add", "1", "nope.mp4", "--source", "u")])
def test_bad_pick_or_add_is_refused(episode, clip, args):
    run(episode, fetch=web(clip))
    with pytest.raises(SystemExit):
        run(episode, *args)


# ---- a connection that drops

def dropping(times):
    calls = []

    def get(url):
        calls.append(url)
        if len(calls) <= times:
            raise http.client.IncompleteRead(b"half", 100)
        return BODY

    return get, calls


def test_dropped_download_is_tried_again():
    get, calls = dropping(2)
    assert (download("https://cdn.test/x", get), len(calls)) == (BODY, 3)


def test_download_that_keeps_dropping_is_a_clear_error():
    get, calls = dropping(9)
    with pytest.raises(FootageError, match="connection"):
        download("https://cdn.test/x?key=SECRET123", get)
    assert len(calls) == 3


# ---- the slot decides which clips come first and what the sheet shows

def test_wide_slots_get_wide_clips_first(tmp_path):
    assert [h["id"] for h in search("cafe", "K", tmp_path, fetch=fake, portrait_first=False)] == [1, 2]


@pytest.mark.parametrize("layout,first", [("overlay", 2), ("split", 1), ("background", 1)])
def test_search_orders_by_layout(episode, clip, layout, first):
    plan_file = episode / "work" / "plans" / "take1.json"
    plan_file.write_text(plan_file.read_text().replace('"split"', f'"{layout}"'))
    run(episode, fetch=web(clip))
    assert load_record(episode, "take1")[0]["candidates"][0]["id"] == first


@pytest.mark.parametrize("layout,size", [("overlay", (136, 240)), ("split", (240, 214)),
                                         ("background", (240, 134))])
def test_sheet_frames_are_cut_like_the_slot(layout, size):
    assert footage.thumb_size(layout) == size
