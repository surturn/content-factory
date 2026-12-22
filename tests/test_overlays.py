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
