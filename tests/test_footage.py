import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fx.footage import FootageError, load_record, move, save_record, sync


def entry(**kw):
    return {"first": 1, "last": 3, "query": "busy cafe", "layout": "split", **kw}


def fresh():
    return sync([], {"footage": [entry()]})[0]


def approved():
    m = fresh()
    move(m, "approved", file="x.mp4", by_sydney=True)
    return m


def test_search_then_pick():
    m = fresh()
    move(m, "fetched", candidates=[{"letter": "a"}])
    move(m, "approved", file="raw/footage/x.mp4", by_sydney=True)
    assert (m["state"], m["file"]) == ("approved", "raw/footage/x.mp4")


def test_add_skips_search():
    assert approved()["state"] == "approved"


@pytest.mark.parametrize("to,kw", [("approved", {"file": "x.mp4"}),    # not by Sydney
                                   ("approved", {"by_sydney": True}),  # no file
                                   ("fetched", {"candidates": []}),    # nothing found
                                   ("wanted", {})])                    # not a move
def test_guards(to, kw):
    with pytest.raises(FootageError):
        move(fresh(), to, **kw)


@pytest.mark.parametrize("start", ["fetched", "approved"])
def test_back_to_wanted_clears(start):
    m = fresh()
    move(m, "fetched", candidates=[{"letter": "a"}])
    if start == "approved":
        move(m, "approved", file="x.mp4", by_sydney=True)
    move(m, "wanted")
    assert (m["state"], m["candidates"], m["file"]) == ("wanted", [], None)


@pytest.mark.parametrize("kw", [{"query": "empty cafe"}, {"first": 2}, {"last": 4}])
def test_changed_words_or_query_drops_approval(kw):
    [n] = sync([approved()], {"footage": [entry(**kw)]})
    assert n["state"] == "wanted"


def test_changed_layout_keeps_approval():
    [n] = sync([approved()], {"footage": [entry(layout="overlay")]})
    assert n["state"] == "approved"


def test_record_round_trip(tmp_path):
    assert load_record(tmp_path, "take1") == []
    save_record(tmp_path, "take1", [approved()])
    assert load_record(tmp_path, "take1")[0]["file"] == "x.mp4"
    assert (tmp_path / "work" / "footage" / "take1.json").is_file()


# ---- film time and pacing

from build_short import Seg
from fx.effects import EffectError, FxEvent, check_effects
from fx.footage import FootageEvent, resolve_footage

WORDS = [{"word": f"w{i}", "start": i * 1.0, "end": i * 1.0 + 0.4} for i in range(12)]
SEGS = [Seg(0.0, 4.0, at=0.0, words=[0, 1, 2, 3]), Seg(8.0, 12.0, at=4.0, words=[8, 9, 10, 11])]


def plan(*entries):
    return {"footage": [{"first": 8, "last": 10, "query": "q", "layout": "split", **e} for e in entries]}


def resolve(p):
    return resolve_footage(p, WORDS, SEGS, sync([], p))


def test_film_time():
    [e] = resolve(plan({}))
    assert (e.start, e.end, e.look, e.file, e.number) == (4.0, 6.4, "grey-dots", None, 1)


def test_approved_file_reaches_the_event():
    p = plan({})
    moments = sync([], p)
    move(moments[0], "approved", file="raw/footage/x.mp4", by_sydney=True)
    assert resolve_footage(p, WORDS, SEGS, moments)[0].file == "raw/footage/x.mp4"


def test_corners_alternate_and_can_be_set():
    p = plan({"layout": "overlay", "first": 0, "last": 0}, {"layout": "overlay", "first": 2, "last": 2},
             {"layout": "overlay", "first": 9, "last": 9, "corner": "bottom-right"})
    assert [e.corner for e in resolve(p)] == ["bottom-right", "top-left", "bottom-right"]


def test_only_overlay_has_a_corner():
    assert resolve(plan({}))[0].corner is None


def test_short_moment_is_held_and_clipped_to_the_film():
    [a] = resolve(plan({"first": 1, "last": 1}))
    [b] = resolve(plan({"first": 11, "last": 11}))
    assert (round(a.end - a.start, 3), b.end) == (1.2, 8.0)


@pytest.mark.parametrize("bad", [{"layout": "pip"}, {"corner": "top-right"}, {"look": "sepia"},
                                 {"query": ""}, {"first": 5}])
def test_refused(bad):
    with pytest.raises((FootageError, EffectError)):
        resolve(plan(bad))


def foot(a, b):
    return FootageEvent("footage", a, b, "split", None, "natural", "q", None, 1)


def test_footage_may_change_fast():
    assert check_effects([foot(0, 2), foot(2, 4)], 10.0) == []


def test_footage_counts_as_a_change():
    assert check_effects([foot(9, 12)], 20.0) == []


@pytest.mark.parametrize("name", ["text-behind", "floating-card", "collage"])
def test_footage_never_overlaps_another_effect(name):
    other = FxEvent(name, "proof", 5.0, 7.0, "x", None)
    assert any("overlap" in p for p in check_effects([foot(1, 6), other], 12.0))


def test_two_footage_moments_cannot_overlap():
    assert any("overlap" in p for p in check_effects([foot(0, 3), foot(2, 5)], 10.0))


# ---- layouts, conforming and the build gate

import argparse
import json
import subprocess

import build_short as bs
from fx.footage import boxes, conform
from fx.looks import needs_matte
from fx.qc import in_spans


@pytest.mark.parametrize("layout,corner,footage,speaker,caption", [
    ("split", None, [0, 0, 1080, 960], [0, 960, 1080, 960], 1040),
    ("overlay", "bottom-right", [0, 0, 1080, 1920], [480, 960, 540, 960], 960),
    ("overlay", "top-left", [0, 0, 1080, 1920], [0, 120, 540, 960], 1382),
    ("background", None, [90, 1030, 900, 506], [0, 0, 1080, 1920], 1382)])
def test_boxes(layout, corner, footage, speaker, caption):
    b = boxes(layout, corner, 700)
    assert (b["footage"], b["speaker"], b["captionBottom"]) == (footage, speaker, caption)


@pytest.mark.parametrize("ay,crop", [(100, 0), (700, 316), (1800, 960)])
def test_split_crop_follows_the_face_and_stays_in_frame(ay, crop):
    assert boxes("split", None, ay)["cropY"] == crop


@pytest.mark.parametrize("ay,card", [(200, [90, 880, 900, 506]), (700, [90, 1030, 900, 506]),
                                     (900, [140, 1150, 800, 450]), (1000, [229, 1250, 622, 350])])
def test_background_card_stays_below_the_chin(ay, card):
    assert boxes("background", None, ay)["footage"] == card


def test_background_card_is_refused_when_there_is_no_room_under_the_face():
    with pytest.raises(FootageError, match="split or overlay"):
        boxes("background", None, 1200)


def test_conform_loops_resamples_and_scales_up(tmp_path):
    src, out = tmp_path / "s.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=1",
                    "-f", "lavfi", "-i", "sine=d=1", "-shortest", str(src)], check=True)
    conform(src, out, 1080, 960, 3.0)
    got = bs.probe(out)
    assert (got["width"], got["height"], got["has_audio"]) == (1080, 960, False)
    assert got["duration"] == pytest.approx(3.0, abs=0.05)


def test_overlay_needs_the_cutout():
    assert needs_matte({"backdrop": "original"}, ["footage:overlay"]) is True
    assert needs_matte({"backdrop": "original"}, ["footage:split"]) is False


def test_face_check_ignores_footage():
    assert in_spans(3.0, [(1.0, 4.0)]) and not in_spans(4.5, [(1.0, 4.0)])


def test_unapproved_clip_stops_the_build(tmp_path, capsys):
    content = tmp_path / "Proj" / "Ep"
    for d in ("raw", "work/transcripts", "work/plans"):
        (content / d).mkdir(parents=True)
    raw = content / "raw" / "take1.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=1080x1920:r=30:d=4",
                    "-f", "lavfi", "-i", "sine=d=4", "-shortest", str(raw)], check=True)
    words = [{"word": f"w{i}", "start": 0.2 + i * 0.5, "end": 0.6 + i * 0.5} for i in range(6)]
    (content / "work" / "transcripts" / "take1.json").write_text(json.dumps(words))
    (content / "work" / "plans" / "take1.json").write_text(json.dumps({
        "reviewed": True, "look": "natural", "sentences": [{"id": 0, "first": 0, "last": 5, "keep": True}],
        "footage": [{"first": 1, "last": 3, "query": "busy cafe", "layout": "split"}]}))
    args = argparse.Namespace(name=None, engine="remotion", no_plan=False, insert=[], draft_ok=False,
                              no_punch=True, look=None, music=None, beats=None)
    bs.build_one(content, bs.ensure_layout(content), raw, args)
    out = capsys.readouterr().out
    assert "waiting" in out and "footage 1" in out and "busy cafe" in out
    assert json.loads((content / "work" / "status" / "take1.json").read_text())["state"] == "waiting_assets"
    assert not (content / "final" / "take1.mp4").exists()
