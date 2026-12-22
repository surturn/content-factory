import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_short import Seg
from fx.effects import EffectError, FxEvent, check_effects, resolve_effects

WORDS = [{"word": f"w{i}", "start": i * 1.0, "end": i * 1.0 + 0.4} for i in range(12)]
SEGS = [Seg(0.0, 4.0, at=0.0, words=[0, 1, 2, 3]), Seg(8.0, 12.0, at=4.0, words=[8, 9, 10, 11])]


def one(**kw):
    return {"effects": [{"name": "text-behind", "intent": "emphasis", "first": 8, "last": 10,
                         "text": "HI", **kw}]}


def ev(a, b):
    return FxEvent("text-behind", "emphasis", a, b, "x", None)


def test_words_map_to_film_time():
    [e] = resolve_effects(one(), WORDS, SEGS)
    assert (e.start, e.end) == (4.0, 6.4)


def test_cut_word_is_named():
    with pytest.raises(EffectError, match=r"text-behind.*word 5"):
        resolve_effects(one(first=5), WORDS, SEGS)


@pytest.mark.parametrize("kw", [{"name": "glitch"}, {"intent": "decoration"}, {"text": ""}])
def test_bad_effect_refused(kw):
    with pytest.raises(EffectError):
        resolve_effects(one(**kw), WORDS, SEGS)


def test_one_short_word_is_held_long_enough_to_read():
    [e] = resolve_effects(one(first=1, last=1), WORDS, SEGS)
    assert e.end - e.start == pytest.approx(1.2)


def test_zoom_through_stays_under_half_a_second():
    [e] = resolve_effects(one(name="zoom-through", intent="transition", text=None), WORDS, SEGS)
    assert e.end - e.start < 0.5


def test_gap_over_10s_reported():
    assert any("10" in p for p in check_effects([ev(0, 2), ev(15, 17)], 20.0))


def test_two_starts_within_3s_reported():
    assert check_effects([ev(0, 1), ev(2, 3)], 8.0)


def test_good_spacing_passes():
    assert check_effects([ev(1, 3), ev(9, 11)], 15.0) == []


def test_long_tail_without_effects_reported():
    assert check_effects([ev(1, 3)], 20.0)


# hook (words 4-5) played first, then everything, so the hook repeats
HOOKED = [Seg(4.0, 6.0, at=0.0, words=[4, 5]), Seg(0.0, 8.0, at=2.0, words=list(range(8)))]
# hook moved, not repeated
MOVED = [Seg(4.0, 6.0, at=0.0, words=[4, 5]), Seg(0.0, 4.0, at=2.0, words=[0, 1, 2, 3]),
         Seg(6.0, 8.0, at=6.0, words=[6, 7])]


def test_range_across_a_moved_hook_is_refused():
    for first, last in [(3, 4), (2, 5)]:
        with pytest.raises(EffectError, match="back to back"):
            resolve_effects(one(first=first, last=last), WORDS, MOVED)


def test_effect_can_target_the_repeat_of_the_hook():
    [cold] = resolve_effects(one(first=4, last=5), WORDS, HOOKED)
    [again] = resolve_effects(one(first=4, last=5, occurrence=2), WORDS, HOOKED)
    assert (cold.start, again.start) == (0.0, 6.0)


def test_range_that_spans_the_cold_open_uses_the_straight_run():
    [e] = resolve_effects(one(first=3, last=6), WORDS, HOOKED)
    assert (e.start, e.end) == (5.0, 8.4)


def test_missing_occurrence_is_refused():
    with pytest.raises(EffectError, match="back to back"):
        resolve_effects(one(first=0, last=1, occurrence=2), WORDS, HOOKED)


def test_words_that_become_neighbours_after_a_move_are_one_run():
    [e] = resolve_effects(one(first=3, last=6), WORDS, MOVED)
    assert (e.start, e.end) == (5.0, 6.4)


def counter(**kw):
    return {"effects": [{"name": "counter", "intent": "proof", "first": 8, "last": 10,
                         "from": 0, "to": 10000, "prefix": "+", **kw}]}


def test_counter_maps_words_to_film_time():
    [e] = resolve_effects(counter(), WORDS, SEGS)
    assert e.start == 4.0
    assert e.extra["steps"][0] == [4.0, "+0"]
    assert e.extra["steps"][-1] == [6.0, "+10,000"]
    assert e.end == pytest.approx(7.2)


@pytest.mark.parametrize("drop, kw", [("last", {}), ("from", {}), ("to", {}), (None, {"to": 0})])
def test_counter_needs_last_and_two_values(drop, kw):
    plan = counter(**kw)
    if drop:
        del plan["effects"][0][drop]
    with pytest.raises(EffectError, match="counter"):
        resolve_effects(plan, WORDS, SEGS)


def test_counter_and_floating_card_may_not_overlap():
    a = FxEvent("counter", "proof", 1.0, 4.0, None, None)
    b = FxEvent("floating-card", "proof", 4.5, 6.0, "x", None)
    c = FxEvent("floating-card", "proof", 3.0, 5.0, "x", None)
    assert not any("overlap" in p for p in check_effects([a, b], 8.0))
    assert any("counter and floating-card overlap at 3.0s" in p for p in check_effects([a, c], 8.0))


# --- palette and tags (issue #18) --------------------------------------------------------

from fx.effects import resolve_tag_words  # noqa: E402


def test_tagged_card_gets_its_colour():
    plan = {"palette": {"skhynix": "#FF7A1A"},
            "effects": [{"name": "floating-card", "intent": "proof", "first": 8, "last": 10,
                         "text": "SK HYNIX", "tag": "skhynix"}]}
    [e] = resolve_effects(plan, WORDS, SEGS)
    assert e.extra["accent"] == "#ff7a1a"
    [plain] = resolve_effects(one(), WORDS, SEGS)
    assert "accent" not in plain.extra


def test_tag_on_photo_wall_is_refused():
    plan = {"palette": {"micron": "#4da3ff"},
            "effects": [{"name": "photo-wall", "intent": "proof", "first": 8, "last": 10,
                         "assets": ["a.png"], "tag": "micron"}]}
    with pytest.raises(EffectError, match="photo-wall.*tag"):
        resolve_effects(plan, WORDS, SEGS)


def test_tag_words_map_to_film_time():
    plan = {"palette": {"micron": "#4da3ff"}, "tag_words": [{"first": 8, "last": 10, "tag": "micron"}]}
    assert resolve_tag_words(plan, WORDS, SEGS) == [{"start": 4.0, "end": 6.4, "color": "#4da3ff"}]


# --- focus (issue #20) ---------------------------------------------------------------------

from fx.effects import focus_spans  # noqa: E402


def card(name="floating-card", **kw):
    return {"effects": [{"name": name, "intent": "proof", "first": 8, "last": 10, "text": "X",
                         **({"from": 0, "to": 9} if name == "counter" else {}), **kw}]}


@pytest.mark.parametrize("name", ["floating-card", "counter"])
def test_focus_only_on_cards_and_counters(name):
    [e] = resolve_effects(card(name, focus=True), WORDS, SEGS)
    assert e.extra["focus"] is True
    with pytest.raises(EffectError, match="text-behind.*focus"):
        resolve_effects(card("text-behind", focus=True), WORDS, SEGS)


def test_focus_spans_follow_the_card():
    events = resolve_effects(card(focus=True), WORDS, SEGS) + resolve_effects(card(), WORDS, SEGS)
    assert focus_spans(events) == [(4.0, 6.4)]


# --- caption arrow (issue #21) -------------------------------------------------------------

def arrow(first=10, **kw):
    return {"name": "caption-arrow", "intent": "transition", "first": first,
            "text": "SOURCES IN THE CAPTION", **kw}


def test_caption_arrow_holds_to_the_end():
    [e] = resolve_effects({"effects": [arrow()]}, WORDS, SEGS)
    assert (e.start, e.end) == (6.0, 8.0)
    assert e.extra["curve"][-1] == [238, 1536]


def test_caption_arrow_too_early_is_refused():
    with pytest.raises(EffectError, match="caption-arrow.*last"):
        resolve_effects({"effects": [arrow(first=1)]}, WORDS, SEGS)


def test_nothing_starts_after_caption_arrow():
    a = FxEvent("caption-arrow", "transition", 6.0, 8.0, "X", None)
    b = FxEvent("floating-card", "proof", 7.0, 8.0, "x", None)
    assert "nothing may start after caption-arrow at 6.0s" in check_effects([a, b], 8.0)


def test_only_one_caption_arrow():
    a = FxEvent("caption-arrow", "transition", 6.0, 8.0, "X", None)
    b = FxEvent("caption-arrow", "transition", 6.5, 8.0, "Y", None)
    assert any("one caption-arrow" in p for p in check_effects([a, b], 8.0))


# --- interjection (issue #19) --------------------------------------------------------------

def bubble(**kw):
    return {"name": "interjection", "intent": "pattern-break", "after": 8,
            "text": "wait, so build faster?", **kw}


def test_interjection_starts_after_its_word():
    [e] = resolve_effects({"effects": [bubble()]}, WORDS, SEGS)
    assert (e.start, e.end) == (4.45, 5.85)


@pytest.mark.parametrize("key", ["first", "last"])
def test_interjection_refuses_first(key):
    with pytest.raises(EffectError, match="interjection.*after"):
        resolve_effects({"effects": [bubble(**{key: 8})]}, WORDS, SEGS)


def test_interjection_needs_after():
    plan = bubble()
    del plan["after"]
    with pytest.raises(EffectError, match="interjection.*after"):
        resolve_effects({"effects": [plan]}, WORDS, SEGS)


def test_interjection_after_a_cut_word_is_named():
    with pytest.raises(EffectError, match="interjection.*word 5"):
        resolve_effects({"effects": [bubble(after=5)]}, WORDS, SEGS)


def test_interjection_eight_words_is_refused():
    with pytest.raises(EffectError, match="interjection"):
        resolve_effects({"effects": [bubble(text="one two three four five six seven eight")]}, WORDS, SEGS)


def test_interjection_counts_for_pacing():
    events = resolve_effects({"effects": [bubble()]}, WORDS, SEGS)
    card = FxEvent("floating-card", "proof", 3.45, 4.6, "x", None)
    assert any("within 3s" in p for p in check_effects(events + [card], 8.0))


# --- icon strip and open-loop ring (issue #16) ---------------------------------------------

from fx.effects import check_strip, resolve_strip  # noqa: E402

STRIP = {"icons": [{"first": 8, "icon": "user", "label": "you"}, {"first": 9, "icon": "car", "label": "airport"}],
         "loop": {"open": 1, "close": 10}}


def test_icons_map_to_word_starts():
    strip, loop, pacing = resolve_strip(STRIP, WORDS, SEGS, 8.0)
    assert [i["t"] for i in strip["items"]] == [4.0, 5.0]
    assert [e.name for e in pacing].count("icon") == 2 and [e.name for e in pacing].count("loop") == 2


def test_strip_end_waits_for_the_loop():
    strip, loop, _ = resolve_strip({"icons": STRIP["icons"][:1], "loop": {"open": 1, "close": 10}}, WORDS, SEGS, 20.0)
    assert loop["end"] == pytest.approx(7.4)
    assert strip["end"] == pytest.approx(8.0)          # last icon 4.0 + 4.0 beats the loop's 7.4
    strip, _, _ = resolve_strip({"icons": STRIP["icons"][:1]}, WORDS, SEGS, 6.0)
    assert strip["end"] == 6.0                         # capped at the end of the video


def test_no_icons_and_no_loop_is_nothing():
    assert resolve_strip({}, WORDS, SEGS, 8.0) == (None, None, [])


def test_icons_are_exempt_from_the_3s_rule():
    _, _, pacing = resolve_strip(STRIP, WORDS, SEGS, 8.0)
    assert not any("within" in p for p in check_effects(pacing, 8.0))


def test_strip_bad_icon_names_the_entry():
    with pytest.raises(EffectError, match="icons 1.*plane"):
        resolve_strip({"icons": [{"first": 8, "icon": "plain", "label": "x"}]}, WORDS, SEGS, 8.0)


def test_strip_may_not_overlap_footage():
    strip, loop, _ = resolve_strip(STRIP, WORDS, SEGS, 8.0)
    foot = FxEvent("footage", "proof", 6.0, 7.0, None, None)
    assert any("icon strip and footage overlap at 6.0s" in p for p in check_strip(strip, loop, [foot]))
    assert check_strip(strip, loop, []) == []


def test_strip_may_not_overlap_the_caption_arrow():
    strip, loop, _ = resolve_strip(STRIP, WORDS, SEGS, 8.0)
    arrow = FxEvent("caption-arrow", "transition", 6.5, 8.0, "X", None)
    assert any("caption-arrow" in p for p in check_strip(strip, loop, [arrow]))


# --- verdict stamp (issue #23) ---------------------------------------------------------------

def stamp(**kw):
    return {"name": "verdict", "intent": "proof", "first": 0, "last": 2, "verdict": "UNVERIFIED",
            "note": "demo only", **kw}


def test_verdict_maps_to_word_times():
    [ev] = resolve_effects({"effects": [stamp()]}, WORDS, SEGS)
    assert (ev.name, ev.start, ev.end) == ("verdict", 0.0, 2.4)
    assert ev.extra == {"verdict": "UNVERIFIED", "colour": "#FFB020", "note": "DEMO ONLY"}
    [ev] = resolve_effects({"effects": [stamp(last=0)]}, WORDS, SEGS)
    assert ev.end == 1.5                    # held long enough to read


def test_unknown_verdict_stops_the_build():
    with pytest.raises(EffectError, match="verdict.*VERIFIED, UNVERIFIED, SATIRE, OPINION"):
        resolve_effects({"effects": [stamp(verdict="FAKE")]}, WORDS, SEGS)
    with pytest.raises(EffectError, match="needs"):
        resolve_effects({"effects": [stamp(verdict=None)]}, WORDS, SEGS)


def test_verdicts_may_not_overlap():
    events = resolve_effects({"effects": [stamp(), stamp(first=2, last=8, verdict="SATIRE")]}, WORDS, SEGS)
    assert any("verdict and verdict overlap" in p for p in check_effects(events, 8.0))


def test_verdict_is_exempt_from_the_3s_rule():
    events = resolve_effects({"effects": [stamp()]}, WORDS, SEGS)
    card = FxEvent("floating-card", "proof", 1.0, 4.0, "x", None)
    assert not any("within 3s" in p for p in check_effects(events + [card], 8.0))
