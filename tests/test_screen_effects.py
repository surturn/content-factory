import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_short import Seg
from fx.effects import (COVERS, NAMES, SECONDS, EffectError, FxEvent, check_effects,
                        missing_assets, resolve_effects)
from fx.looks import load_presets, needs_matte, resolve_look

WORDS = [{"word": f"w{i}", "start": i * 1.0, "end": i * 1.0 + 0.4} for i in range(30)]
SEGS = [Seg(0.0, 30.0, at=0.0, words=list(range(30)))]
SCREEN = ["photo-wall", "scroll-up", "collage", "phone-showcase", "room", "opening-arc", "old-tv",
          "size-variety", "phantom-hand", "gloomy-rewind", "retro-print", "tear-away", "tear-paper",
          "canvas-flip", "paper-scraps"]
PICTURES = {"photo-wall", "scroll-up", "collage", "phone-showcase", "room", "canvas-flip"}


def plan(name, first=5, last=5, **kw):
    fx = {"name": name, "intent": "pattern-break", "first": first, "last": last, **kw}
    if name in PICTURES:
        fx.setdefault("assets", ["photos/a.png"])
    if name == "retro-print":
        fx.setdefault("text", "BUILD\nSHIP IT")
    return {"effects": [fx]}


@pytest.mark.parametrize("name", SCREEN)
def test_every_kept_effect_is_known_and_lasts_its_natural_length(name):
    assert name in NAMES
    [e] = resolve_effects(plan(name), WORDS, SEGS)
    assert e.end - e.start == pytest.approx(SECONDS[name])


def test_held_scene_follows_the_words_a_transition_does_not():
    [scene] = resolve_effects(plan("photo-wall", first=5, last=9), WORDS, SEGS)
    [move] = resolve_effects(plan("tear-paper", first=5, last=9), WORDS, SEGS)
    assert scene.end == pytest.approx(9.4)
    assert move.end - move.start == pytest.approx(SECONDS["tear-paper"])


@pytest.mark.parametrize("name", sorted(PICTURES))
def test_picture_effects_need_pictures(name):
    with pytest.raises(EffectError, match="assets"):
        resolve_effects(plan(name, assets=[]), WORDS, SEGS)


def test_single_asset_is_read_as_a_list():
    p = plan("collage", assets=[], asset="photos/one.png")
    [e] = resolve_effects(p, WORDS, SEGS)
    assert e.assets == ("photos/one.png",)


def test_only_pictures_are_accepted():
    with pytest.raises(EffectError, match="clip.mp4"):
        resolve_effects(plan("collage", assets=["clip.mp4"]), WORDS, SEGS)


def test_retro_print_needs_words():
    with pytest.raises(EffectError, match="text"):
        resolve_effects(plan("retro-print", text=""), WORDS, SEGS)


def test_missing_pictures_are_listed_once(tmp_path):
    (tmp_path / "here.png").write_bytes(b"x")
    events = [FxEvent("collage", "proof", 0, 2, None, None, ("here.png", "gone.png")),
              FxEvent("room", "proof", 5, 7, None, None, ("gone.png",))]
    assert missing_assets(events, tmp_path) == ["gone.png"]


def test_speaker_hidden_more_than_a_fifth_is_reported():
    assert "photo-wall" in COVERS and "old-tv" not in COVERS
    events = [FxEvent("photo-wall", "proof", 1, 5, None, None, ("a.png",))]
    assert any("speaker" in p for p in check_effects(events, 10.0))
    assert not any("speaker" in p for p in check_effects(events, 30.0))


def test_overlapping_effects_are_reported():
    events = [FxEvent("old-tv", "proof", 1, 8, None, None),
              FxEvent("paper-scraps", "transition", 5, 6.8, None, None)]
    assert any("overlap" in p for p in check_effects(events, 12.0))


def test_retro_print_needs_the_cut_out():
    natural = resolve_look("natural", load_presets())
    assert needs_matte(natural, ["retro-print"]) is True
    assert needs_matte(natural, ["old-tv"]) is False


def test_a_tear_can_name_the_page_it_tears():
    [e] = resolve_effects(plan("tear-paper", page="work/page.jpg"), WORDS, SEGS)
    assert e.page == "work/page.jpg"
    assert missing_assets([e], Path("/nowhere")) == ["work/page.jpg"]


def test_page_is_only_for_tears_and_only_a_picture():
    with pytest.raises(EffectError, match="page"):
        resolve_effects(plan("old-tv", page="work/page.jpg"), WORDS, SEGS)
    with pytest.raises(EffectError, match="not a picture"):
        resolve_effects(plan("tear-away", page="work/page.mp4"), WORDS, SEGS)
