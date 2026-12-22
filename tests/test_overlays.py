"""Shared overlay builders: seconds in, one event dict out, for both engines."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_short import Seg
from fx.effects import resolve_effects
from fx.overlays import OverlayError, counter_event, counter_steps, film_time, fmt_number
from fx.pipeline import write_props


@pytest.mark.parametrize("value, decimals, text", [
    (4921, 0, "4,921"), (10000, 0, "10,000"), (-1500, 0, "-1,500"),
    (12.34, 1, "12.3"), (0, 0, "0"), (999, 0, "999"), (1234567.5, 2, "1,234,567.50"),
])
def test_fmt_number_groups_thousands(value, decimals, text):
    assert fmt_number(value, decimals) == text


def test_counter_lands_on_the_word():
    steps = counter_steps(1.0, 3.0, 0, 10000, prefix="+")
    assert steps[0] == [1.0, "+0"]
    assert steps[-1] == [3.0, "+10,000"]


def test_counter_eases_out():
    steps = counter_steps(0.0, 2.0, 0, 1000)
    half = [text for t, text in steps if t <= 1.0][-1]
    assert int(half.replace(",", "")) > 500


def test_counter_has_no_repeated_steps():
    steps = counter_steps(0.0, 2.0, 0, 10)
    texts = [text for _, text in steps]
    assert all(a != b for a, b in zip(texts, texts[1:]))
    assert len(steps) <= 2.0 * 30 + 1


@pytest.mark.parametrize("kw", [
    {"land": 0.5},                 # lands before it starts
    {"end": 1.5},                  # ends before it lands
    {"to": 0},                     # nothing to count
    {"decimals": 3},
    {"label": "x" * 25},
])
def test_counter_refuses_bad_input(kw):
    args = {"start": 1.0, "land": 2.0, "frm": 0, "to": 100, **kw}
    with pytest.raises(OverlayError):
        counter_event(**args)


def test_counter_event_holds_after_landing():
    ev = counter_event(1.0, 2.0, 0, 100, label="followers")
    assert (ev["name"], ev["start"], ev["end"], ev["label"]) == ("counter", 1.0, 3.2, "followers")


FILM = {"segs": [
    {"id": "hook", "words": [{"w": "You", "s": 0.1, "e": 0.5}, {"w": "can,", "s": 0.5, "e": 0.8},
                             {"w": "you", "s": 0.9, "e": 1.2}]},
    {"id": "body", "words": [{"w": "Fifteen", "s": 2.0, "e": 2.6}]},
]}


def test_film_time_finds_the_nth_word():
    assert film_time(FILM, "hook", "you") == 0.1
    assert film_time(FILM, "hook", "you", n=1) == 0.9
    assert film_time(FILM, "hook", "you", n=1, edge="e") == 1.2
    assert film_time(FILM, "hook", "CAN") == 0.5


@pytest.mark.parametrize("seg, word", [("hook", "fifteen"), ("nope", "you")])
def test_film_time_names_what_is_missing(seg, word):
    with pytest.raises(OverlayError, match=f"{word}.*{seg}"):
        film_time(FILM, seg, word)


WORDS = [{"word": f"w{i}", "start": i * 1.0, "end": i * 1.0 + 0.4} for i in range(12)]
SEGS = [Seg(0.0, 4.0, at=0.0, words=[0, 1, 2, 3]), Seg(8.0, 12.0, at=4.0, words=[8, 9, 10, 11])]


def test_props_carry_counter_steps(tmp_path):
    (tmp_path / ".fx").mkdir()
    plan = {"effects": [{"name": "counter", "intent": "proof", "first": 8, "last": 10,
                         "from": 0, "to": 50, "label": "views"}]}
    events = resolve_effects(plan, WORDS, SEGS)
    path = write_props(tmp_path, SEGS, [], events, {}, None, False)
    [fx] = json.loads(path.read_text())["effects"]
    assert fx["name"] == "counter" and fx["label"] == "views"
    assert fx["steps"][-1] == [6.0, "50"]


# --- palette (issue #18) ---------------------------------------------------------------

from build_short import Cue  # noqa: E402
from fx.overlays import check_palette, contrast, tag_colour, tag_spans  # noqa: E402

GROUND = "#10141f"


def test_contrast_black_on_white_is_21():
    assert contrast("#000000", "#ffffff") == pytest.approx(21.0)


def test_contrast_same_colour_is_1():
    assert contrast("#4da3ff", "#4DA3FF") == pytest.approx(1.0)


def test_palette_expands_and_lowercases():
    assert check_palette({"micron": "#4DF"}, GROUND) == {"micron": "#44ddff"}


def test_palette_refuses_low_contrast():
    with pytest.raises(OverlayError, match=r"palette 'micron': #1a2a3a is 1\.\d:1 on #10141f, needs 4\.5:1"):
        check_palette({"micron": "#1a2a3a"}, GROUND)


@pytest.mark.parametrize("palette", [
    {"Micron": "#ffffff"},
    {"a b": "#ffffff"},
    {f"s{i}": "#ffffff" for i in range(7)},
    {"micron": "blue"},
])
def test_palette_refuses_bad_key_and_too_many(palette):
    with pytest.raises(OverlayError):
        check_palette(palette, GROUND)


def test_unknown_tag_lists_known_tags():
    assert tag_colour(None, {"micron": "#4da3ff"}, "#ffd400") == "#ffd400"
    assert tag_colour("micron", {"micron": "#4da3ff"}, "#ffd400") == "#4da3ff"
    with pytest.raises(OverlayError, match="micron, skhynix"):
        tag_colour("nvidia", {"micron": "#4da3ff", "skhynix": "#ff7a1a"}, "#ffd400")


def test_tag_spans_may_not_overlap():
    palette = {"a": "#ffffff", "b": "#ff7a1a"}
    assert tag_spans([(5.0, 6.0, "b"), (1.0, 2.0, "a")], palette) == [
        {"start": 1.0, "end": 2.0, "color": "#ffffff"}, {"start": 5.0, "end": 6.0, "color": "#ff7a1a"}]
    with pytest.raises(OverlayError, match="overlap"):
        tag_spans([(1.0, 3.0, "a"), (2.5, 4.0, "b")], palette)


def test_props_colour_tagged_cue_words(tmp_path):
    (tmp_path / ".fx").mkdir()
    cues = [Cue(3.0, 5.0, [(3.0, "before", False), (4.0, "in", False)]),
            Cue(5.0, 7.0, [(6.0, "also", True), (6.5, "after", False)])]
    path = write_props(tmp_path, SEGS, cues, [], {}, None, False,
                       tagged=[{"start": 4.0, "end": 6.4, "color": "#4da3ff"}])
    words = [w for c in json.loads(path.read_text())["cues"] for w in c["words"]]
    assert [w.get("color") for w in words] == [None, "#4da3ff", "#4da3ff", None]


# --- focus (issue #20): dim and blur the picture behind a card ---------------------------

from fx.overlays import focus_event, focus_keys  # noqa: E402


def test_focus_keys_ramp_in_hold_ramp_out():
    assert focus_keys([(2, 5)], 0.3) == [[2, 0], [2.3, 1], [4.7, 1], [5, 0]]


def test_short_span_halves_the_ramp():
    assert focus_keys([(2, 2.4)], 0.3) == [[2, 0], [2.2, 1], [2.4, 0]]


def test_focus_key_times_always_rise():
    keys = focus_keys([(2, 2.0004), (5, 6), (6.0002, 7)], 0.3)
    assert all(a[0] < b[0] for a, b in zip(keys, keys[1:]))


def test_touching_spans_merge():
    assert focus_keys([(4, 6), (2, 4)], 0.3) == [[2, 0], [2.3, 1], [5.7, 1], [6, 0]]


@pytest.mark.parametrize("kw", [{"blur": 40}, {"dim": 0.9}, {"blur": -1}])
def test_focus_refuses_wild_settings(kw):
    with pytest.raises(OverlayError):
        focus_event([(2, 5)], **kw)


def test_focus_event_covers_its_spans():
    ev = focus_event([(2, 5), (8, 9)])
    assert (ev["name"], ev["start"], ev["end"], ev["blur"], ev["dim"]) == ("focus", 2, 9, 12, 0.45)


def test_props_carry_focus(tmp_path):
    (tmp_path / ".fx").mkdir()
    path = write_props(tmp_path, SEGS, [], [], {}, None, False, focus=[(2.0, 5.0)])
    focus = json.loads(path.read_text())["focus"]
    assert focus["keys"][:2] == [[2.0, 0], [2.3, 1]] and focus["blur"] == 12
    path = write_props(tmp_path, SEGS, [], [], {}, None, False)
    assert json.loads(path.read_text())["focus"] is None


# --- caption arrow (issue #21): the outro points at the post caption ---------------------

from fx.overlays import arrow_path, caption_arrow_event  # noqa: E402

ARROW = {"text_y": 0.60, "tip": [0.22, 0.80], "last_seconds": 4.0, "draw": 0.5, "size": 84}


def test_arrow_ends_on_the_tip():
    path = arrow_path("SOURCES IN THE CAPTION", ARROW)
    assert path["curve"][-1] == [round(0.22 * 1080), round(0.80 * 1920)]
    assert path["head"][1] == path["curve"][-1]
    x0, y0, x1, y1 = path["text_box"]
    assert path["curve"][0][1] > y1                     # starts below the text


@pytest.mark.parametrize("tip", [[0.22, 0.92], [0.90, 0.80]])
def test_arrow_refuses_tip_under_the_ui(tip):
    with pytest.raises(OverlayError, match="tip"):
        arrow_path("SOURCES", {**ARROW, "tip": tip})


def test_caption_arrow_must_be_in_the_last_seconds():
    assert caption_arrow_event(56.0, 60.0, "SOURCES", ARROW)["end"] == 60.0
    with pytest.raises(OverlayError, match="last 4"):
        caption_arrow_event(50.0, 60.0, "SOURCES", ARROW)
    with pytest.raises(OverlayError, match="1.0"):
        caption_arrow_event(59.5, 60.0, "SOURCES", ARROW)


@pytest.mark.parametrize("text", ["X" * 33, "SOURCES IN\nTHE CAPTION", ""])
def test_caption_arrow_text_limits(text):
    with pytest.raises(OverlayError):
        caption_arrow_event(56.0, 60.0, text, ARROW)


def test_props_stop_captions_at_the_arrow(tmp_path):
    (tmp_path / ".fx").mkdir()
    plan = {"effects": [{"name": "caption-arrow", "intent": "transition", "first": 10,
                         "text": "SOURCES IN THE CAPTION"}]}
    events = resolve_effects(plan, WORDS, SEGS)
    props = json.loads(write_props(tmp_path, SEGS, [], events, {}, None, False).read_text())
    assert props["captionsUntil"] == 6.0
    [fx] = props["effects"]
    assert fx["curve"][-1] == [238, 1536] and fx["end"] == 8.0
    empty = json.loads(write_props(tmp_path, SEGS, [], [], {}, None, False).read_text())
    assert empty["captionsUntil"] is None


# --- interjection (issue #19): a viewer's question pops up between spoken lines -----------

from fx.overlays import interjection_event, interjection_hold  # noqa: E402


def test_interjection_holds_long_enough_to_read():
    assert interjection_hold("wait, so build faster?") == 1.4
    assert interjection_hold("one two three four five six") == pytest.approx(1.8)


@pytest.mark.parametrize("text", ["", "one two three four five six seven eight", "x" * 41, "wait,\nwhat?"])
def test_interjection_text_limits(text):
    with pytest.raises(OverlayError):
        interjection_event(3.0, text)


def test_interjection_event_shape():
    ev = interjection_event(3.0, "wait, so build faster?", tag="micron")
    assert (ev["name"], ev["start"], ev["end"], ev["tag"]) == ("interjection", 3.0, 4.4, "micron")


# --- icon strip and open-loop ring (issue #16) ---------------------------------------------

from fx.overlays import load_icons, loop_event, loop_timeline, move_loop, strip_event  # noqa: E402


def test_hidden_to_opening_allowed():
    assert move_loop("hidden", "opening") == "opening"


def test_opening_to_spinning_allowed():
    assert move_loop("opening", "spinning") == "spinning"


def test_spinning_to_closing_allowed():
    assert move_loop("spinning", "closing") == "closing"


def test_closing_to_closed_allowed():
    assert move_loop("closing", "closed") == "closed"


def test_closed_to_gone_allowed():
    assert move_loop("closed", "gone") == "gone"


@pytest.mark.parametrize("state, to", [("spinning", "opening"), ("hidden", "spinning"), ("gone", "hidden"),
                                       ("closed", "spinning"), ("dizzy", "opening")])
def test_backward_and_skipped_moves_refused(state, to):
    with pytest.raises(OverlayError, match=f"loop: cannot go from {state} to {to}"):
        move_loop(state, to)


def test_loop_timeline_times():
    tl = loop_timeline(3.0, 10.0, 20.0)
    assert [(e["t"], e["state"]) for e in tl] == [(3.0, "opening"), (3.4, "spinning"), (10.0, "closing"),
                                                  (10.4, "closed"), (11.0, "gone")]


def test_loop_too_short_is_refused():
    with pytest.raises(OverlayError, match="closes 0.8 s after it opens"):
        loop_timeline(3.0, 3.8, 20.0)


def test_loop_near_the_end_drops_late_entries():
    tl = loop_timeline(3.0, 19.5, 20.0)
    assert "gone" not in [e["state"] for e in tl]
    assert loop_event(3.0, 19.5, 20.0)["end"] == 20.0


def test_loop_must_close_before_the_end():
    with pytest.raises(OverlayError):
        loop_timeline(3.0, 20.0, 20.0)


def test_unknown_icon_suggests_names():
    with pytest.raises(OverlayError, match="plane"):
        strip_event([(1.0, "plain", "vegas")], 5.0, load_icons())


@pytest.mark.parametrize("items", [
    [(float(i), "user", "x") for i in range(7)],
    [(1.0, "user", "elevenchars")],
    [(2.0, "user", "you"), (1.0, "car", "airport")],
])
def test_strip_limits(items):
    with pytest.raises(OverlayError):
        strip_event(items, 9.0, load_icons())


def test_strip_event_carries_only_the_icons_used():
    ev = strip_event([(1.0, "user", "you"), (2.0, "car", "airport")], 6.0, load_icons())
    assert ev["start"] == 1.0 and ev["end"] == 6.0
    assert [i["label"] for i in ev["items"]] == ["YOU", "AIRPORT"]
    assert sorted(ev["svgs"]) == ["car", "user"] and "currentColor" in ev["svgs"]["car"]


def test_props_carry_strip_and_loop(tmp_path):
    (tmp_path / ".fx").mkdir()
    strip = strip_event([(1.0, "user", "you")], 6.0, load_icons())
    loop = loop_event(0.5, 3.0, 8.0)
    props = json.loads(write_props(tmp_path, SEGS, [], [], {}, None, False, strip=strip, loop=loop).read_text())
    assert props["strip"]["items"][0]["icon"] == "user" and props["loop"]["timeline"][0]["state"] == "opening"
    props = json.loads(write_props(tmp_path, SEGS, [], [], {}, None, False).read_text())
    assert props["strip"] is None and props["loop"] is None


# --- verdict stamp (issue #23) ---------------------------------------------------------------

from fx.overlays import VERDICTS, contrast, verdict_event  # noqa: E402


def test_verdict_colours_are_readable():
    assert sorted(VERDICTS) == ["OPINION", "SATIRE", "UNVERIFIED", "VERIFIED"]
    for verdict, colour in VERDICTS.items():
        assert contrast(colour, "#0B0C0E") >= 4.5, verdict


def test_unknown_verdict_lists_the_four():
    with pytest.raises(OverlayError, match="VERIFIED, UNVERIFIED, SATIRE, OPINION"):
        verdict_event(0.0, 3.0, "FAKE")


def test_verdict_needs_time_to_read():
    with pytest.raises(OverlayError, match="1.5"):
        verdict_event(2.0, 3.0, "VERIFIED")
    assert verdict_event(2.0, 3.5, "VERIFIED")["end"] == 3.5


def test_verdict_note_limit():
    assert verdict_event(0.0, 2.0, "UNVERIFIED", "x" * 28)["note"] == "X" * 28
    with pytest.raises(OverlayError, match="28"):
        verdict_event(0.0, 2.0, "UNVERIFIED", "x" * 29)


def test_verdict_event_shape():
    ev = verdict_event(0.2, 3.8, "unverified", "demo only")
    assert ev == {"name": "verdict", "start": 0.2, "end": 3.8, "verdict": "UNVERIFIED",
                  "colour": "#FFB020", "note": "DEMO ONLY"}
